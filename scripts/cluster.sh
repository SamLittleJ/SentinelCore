#!/usr/bin/env bash
# `make up` / `make down`: SentinelCore on a local kind cluster.
#
#   up    the cluster if missing, Kyverno and the admission policies, Falco,
#         the images loaded into it, the secrets if missing, the Collector,
#         Tempo, Prometheus and Grafana, PostgreSQL, then
#         the application (its migrations run first), then the first owner
#         if missing. Safe to run again.
#   down  deletes the cluster and its data, after a typed confirmation.
#   grafana  forwards 127.0.0.1:3001 to Grafana, until stopped (3000 is
#            Docker Compose's).
#   prepare  the namespaces and the Secrets only, on a cluster that exists:
#            what scripts/gitops.sh needs before Argo CD installs the rest.
#   owner    the first owner, if missing (scripts/gitops.sh, after Argo CD).
#
# CLUSTER, STATE and URL default to `make up`'s cluster; scripts/gitops.sh
# sets them for the GitOps one. OWNER_IMAGE overrides the owner Job's image.
#
# Uses the pinned tools of scripts/tools.sh and its own kubeconfig in .kind/,
# so ~/.kube/config is left alone. `make up` builds the images first and
# passes their tag as REVISION; `make up FROM=registry` instead runs the
# commit's signed GHCR images, by the digests scripts/verify-images.sh
# checked, and Kyverno checks their signature again before each pod starts. Generated passwords and keys go straight to
# Kubernetes Secrets; the owner's password to .kind/owner.txt only. None is
# printed or passed on a command line.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLUSTER="${CLUSTER:-sentinelcore}"
NAMESPACE=sentinelcore
STATE="${STATE:-$ROOT/.kind}"
FROM="${FROM:-}"
URL="${URL:-http://localhost:8080}"
OWNER_EMAIL="${OWNER_EMAIL:-owner@example.com}"
OWNER_USERNAME="${OWNER_USERNAME:-owner}"

PATH="$("$ROOT/scripts/tools.sh"):$PATH"
export KUBECONFIG="$STATE/kubeconfig"

say() { printf '==> %s\n' "$*"; }

# A random value of 32 bytes, as hex: safe inside a URL or an env file.
random() { openssl rand -hex 32; }

cluster_exists() { kind get clusters 2>/dev/null | grep -qx "$CLUSTER"; }

create_cluster() {
  mkdir -p "$STATE"
  chmod 700 "$STATE"
  if cluster_exists; then
    kind export kubeconfig --name "$CLUSTER" --kubeconfig "$KUBECONFIG" >/dev/null
  else
    say "Creating the kind cluster $CLUSTER"
    kind create cluster --config "$ROOT/kind/kind-config.yaml" --kubeconfig "$KUBECONFIG" --wait 2m
  fi
  chmod 600 "$KUBECONFIG"
  create_namespaces
}

# The namespaces and their Pod Security Standards, then the network
# policies, before any pod of them starts.
create_namespaces() {
  kubectl get namespace "$NAMESPACE" >/dev/null 2>&1 || kubectl create namespace "$NAMESPACE"
  # Falco reads the node's system calls, which only a privileged pod may.
  kubectl get namespace falco >/dev/null 2>&1 || kubectl create namespace falco
  kubectl label namespace falco --overwrite \
    pod-security.kubernetes.io/enforce=privileged >/dev/null
  # Tracing and metrics (observability/), under the same standard as the
  # application.
  kubectl get namespace observability >/dev/null 2>&1 || kubectl create namespace observability
  kubectl label namespace observability --overwrite \
    pod-security.kubernetes.io/enforce=restricted \
    pod-security.kubernetes.io/enforce-version=v1.35 >/dev/null
  # Kubernetes' own "restricted" Pod Security Standard: no root, no
  # privilege escalation, no added capabilities.
  kubectl label namespace "$NAMESPACE" --overwrite \
    pod-security.kubernetes.io/enforce=restricted \
    pod-security.kubernetes.io/enforce-version=v1.35 >/dev/null
  # Only the flows the application needs, before any of its pods starts.
  kubectl apply -f "$ROOT/network-policies/" >/dev/null
}

# Kyverno refuses, at admission, a pod in the namespace that breaks
# kyverno/pod-rules.yaml, and in registry mode one whose image is not
# signed and attested by images-ci.yml (kyverno/signatures.yaml).
install_policies() {
  say "Installing Kyverno and the admission policies"
  helm upgrade --install kyverno "$ROOT/.tools/kyverno.tgz" \
    --namespace kyverno --create-namespace --wait --timeout 5m \
    --values "$ROOT/kyverno/values.yaml"
  # --wait sees Kyverno's pod ready before its Service routes to it, and
  # until then the policy webhook refuses the apply: retry for a minute.
  for _ in $(seq 1 30); do
    kubectl apply -f "$ROOT/kyverno/pod-rules.yaml" >/dev/null 2>&1 && break
    sleep 2
  done
  kubectl apply -f "$ROOT/kyverno/pod-rules.yaml" >/dev/null
  if [[ $FROM == registry ]]; then
    kubectl apply -f "$ROOT/kyverno/signatures.yaml" >/dev/null
  else
    kubectl delete -f "$ROOT/kyverno/signatures.yaml" --ignore-not-found >/dev/null
  fi
  kubectl wait validatingpolicies,imagevalidatingpolicies --all \
    --for=jsonpath='{.status.conditionStatus.ready}'=true --timeout=2m >/dev/null
}

# The token falcosidekick sends to the API, in a Secret in each namespace.
# Nothing is kept with it, so a missing half is replaced by a new pair.
create_falco_token() {
  if kubectl get secret sentinelcore-falco --namespace "$NAMESPACE" >/dev/null 2>&1 &&
    kubectl get secret falcosidekick-webhook --namespace falco >/dev/null 2>&1; then
    return
  fi
  local token
  token="$(random)"
  kubectl delete secret sentinelcore-falco --namespace "$NAMESPACE" --ignore-not-found >/dev/null
  printf 'FALCO_INGEST_TOKEN=%s\n' "$token" | secret sentinelcore-falco
  kubectl delete secret falcosidekick-webhook --namespace falco --ignore-not-found >/dev/null
  printf 'WEBHOOK_CUSTOMHEADERS=Authorization:Bearer %s\n' "$token" |
    kubectl create secret generic falcosidekick-webhook --namespace falco --from-env-file=/dev/stdin >/dev/null
  # Running pods read the Secrets only when they start.
  local deployment
  for deployment in "$NAMESPACE/sentinelcore-backend" falco/falco-falcosidekick; do
    if kubectl get deployment --namespace "${deployment%/*}" "${deployment#*/}" >/dev/null 2>&1; then
      kubectl rollout restart deployment --namespace "${deployment%/*}" "${deployment#*/}" >/dev/null
    fi
  done
}

# Falco and falcosidekick, which sends its alerts to the API.
install_falco() {
  say "Installing Falco"
  helm upgrade --install falco "$ROOT/.tools/falco.tgz" \
    --namespace falco --wait --timeout 5m --values "$ROOT/falco/values.yaml"
}

# The Collector, Tempo, Prometheus and Grafana (observability/). Prometheus
# reads the API's METRICS_TOKEN from a copy in its namespace; Grafana's
# password is generated once and kept in .kind/grafana.txt only.
# Prometheus' copy of the API's METRICS_TOKEN, and Grafana's password,
# generated once and kept in $STATE/grafana.txt only.
create_observability_secrets() {
  kubectl get secret sentinelcore-api --namespace "$NAMESPACE" -o jsonpath='{.data.METRICS_TOKEN}' |
    base64 -d |
    kubectl create secret generic prometheus-metrics-token --namespace observability \
      --from-file=token=/dev/stdin --dry-run=client -o yaml |
    kubectl apply -f - >/dev/null
  if ! kubectl get secret grafana-admin --namespace observability >/dev/null 2>&1; then
    local password
    password="$(random)"
    printf 'admin-user=admin\nadmin-password=%s\n' "$password" |
      kubectl create secret generic grafana-admin --namespace observability --from-env-file=/dev/stdin >/dev/null
    (umask 077 && printf '%s\n' "$password" >"$STATE/grafana.txt")
  fi
}

install_observability() {
  say "Installing the Collector, Tempo, Prometheus and Grafana"
  create_observability_secrets
  # The SLO rules and the dashboards, as ConfigMaps (charts/observability-config),
  # the same way Argo CD installs them. Clusters from before it have the
  # dashboards' ConfigMap made by kubectl, which Helm would not take over.
  if kubectl get configmap grafana-dashboards --namespace observability >/dev/null 2>&1 &&
    [[ -z "$(kubectl get configmap grafana-dashboards --namespace observability \
      -o jsonpath='{.metadata.annotations.meta\.helm\.sh/release-name}')" ]]; then
    kubectl delete configmap grafana-dashboards --namespace observability >/dev/null
  fi
  helm upgrade --install observability-config "$ROOT/charts/observability-config" \
    --namespace observability --wait --timeout 2m
  kubectl apply -f "$ROOT/observability/rbac.yaml" >/dev/null
  observability_chart tempo tempo tempo
  observability_chart otel otel-collector collector
  # Its config reloader picks up a change of the scrape configuration or of
  # the SLO rules, so nothing needs to restart it.
  observability_chart prometheus prometheus prometheus
  observability_chart grafana grafana grafana
}

# observability_chart <release> <chart in .tools/> <values in observability/> [helm options]
observability_chart() {
  helm upgrade --install "$1" "$ROOT/.tools/$2.tgz" --namespace observability \
    --wait --timeout 5m --values "$ROOT/observability/$3.yaml" "${@:4}"
}

# image <name>: what the pods run, as the chart and the owner Job name it.
image() {
  if [[ $FROM == registry ]]; then
    verified "$1"
  else
    echo "sentinelcore-$1:$REVISION"
  fi
}

# verified <name>: the digest scripts/verify-images.sh recorded for this
# revision; anything else stops.
verified() {
  local file="$STATE/verified-images"
  if ! grep -qx "revision=$REVISION" "$file" 2>/dev/null; then
    echo "No verified images for $REVISION; run \`make up FROM=registry\`." >&2
    exit 1
  fi
  sed -n "s/^$1=//p" "$file"
}

load_images() {
  # Registry images are pulled by the node, by digest.
  [[ $FROM == registry ]] && return
  say "Loading the images tagged $REVISION"
  kind load docker-image --name "$CLUSTER" \
    "sentinelcore-backend:$REVISION" "sentinelcore-console:$REVISION"
}

# secret <name> <key=value lines on stdin>: created from a file descriptor,
# so the values never reach a command line or the disk.
secret() {
  kubectl create secret generic "$1" --namespace "$NAMESPACE" --from-env-file=/dev/stdin >/dev/null
  kubectl label secret "$1" --namespace "$NAMESPACE" app.kubernetes.io/part-of=sentinelcore >/dev/null
}

# A cluster from before the second factor lacks its key, and the API does not
# start without it. Nothing is encrypted with it yet, so it can be added.
add_mfa_key() {
  # Read first, on its own line: a failed read must stop here, never replace
  # a key that accounts already depend on.
  local keys
  # shellcheck disable=SC2016 # a Go template, not the shell's variables
  keys="$(kubectl get secret sentinelcore-api --namespace "$NAMESPACE" \
    -o go-template='{{range $key, $_ := .data}}{{$key}} {{end}}')"
  [[ " $keys" == *" MFA_ENCRYPTION_KEY "* ]] && return
  say "Adding MFA_ENCRYPTION_KEY to the API's secret"
  # Through stdin, so the key is in no command line.
  printf '{"stringData":{"MFA_ENCRYPTION_KEY":"%s"}}' "$(random)" |
    kubectl patch secret sentinelcore-api --namespace "$NAMESPACE" --patch-file /dev/stdin >/dev/null
}

create_secrets() {
  local names=(sentinelcore-postgresql sentinelcore-api sentinelcore-migrations) present=0 name
  for name in "${names[@]}"; do
    kubectl get secret "$name" --namespace "$NAMESPACE" >/dev/null 2>&1 && present=$((present + 1))
  done
  if ((present == ${#names[@]})); then
    add_mfa_key
    return
  fi
  # The audit history is sealed with AUDIT_CHAIN_KEY and the database holds
  # the passwords: a partial set cannot be completed with new values.
  if ((present > 0)); then
    echo "Only some of the secrets exist; run \`make down\`, then \`make up\`." >&2
    exit 1
  fi

  say "Generating the secrets"
  local owner_password app_password database
  owner_password="$(random)"
  app_password="$(random)"
  database="sentinelcore-postgresql:5432/sentinelcore"
  printf 'password=%s\n' "$owner_password" | secret sentinelcore-postgresql
  printf 'MIGRATIONS_DATABASE_URL=postgresql+psycopg://sentinelcore:%s@%s\n' \
    "$owner_password" "$database" | secret sentinelcore-migrations
  printf 'SECRET_KEY=%s\nAUDIT_CHAIN_KEY=%s\nMFA_ENCRYPTION_KEY=%s\nMETRICS_TOKEN=%s\nDATABASE_URL=postgresql+psycopg://sentinelcore_app:%s@%s\n' \
    "$(random)" "$(random)" "$(random)" "$(random)" "$app_password" "$database" | secret sentinelcore-api
}

image_id() { docker image inspect --format '{{.Id}}' "$1:$REVISION"; }

install_charts() {
  say "Installing PostgreSQL"
  # Not `--wait`: Helm would wait for the backups' volume too, which kind's
  # local-path binds only once the first backup uses it. The database is
  # what must be ready.
  helm upgrade --install postgresql "$ROOT/charts/postgresql" --namespace "$NAMESPACE"
  kubectl rollout status statefulset/sentinelcore-postgresql --namespace "$NAMESPACE" --timeout 3m
  say "Installing SentinelCore (migrations first)"
  local images=(--set-string image.tag="$REVISION") name reference
  for name in backend console; do
    if [[ $FROM == registry ]]; then
      reference="$(verified "$name")"
      images+=(--set-string "image.$name=${reference%@*}" --set-string "image.digests.$name=${reference#*@}")
    else
      images+=(--set-string "image.ids.$name=$(image_id "sentinelcore-$name")")
    fi
  done
  helm upgrade --install sentinelcore "$ROOT/charts/sentinelcore" \
    --namespace "$NAMESPACE" --wait --timeout 5m "${images[@]}"
}

# The first owner, once: the password passes through a Secret that lives
# only while the Job runs, and is kept only if the Job created the owner.
owner_log=""
remove_owner_job() {
  rm -f "$owner_log"
  kubectl delete job,secret sentinelcore-owner --namespace "$NAMESPACE" --ignore-not-found >/dev/null
}

create_owner() {
  local password
  password="$(random)"
  owner_log="$(mktemp)"
  # Also when the Job fails and the script stops.
  trap remove_owner_job EXIT
  printf 'SENTINELCORE_OWNER_PASSWORD=%s\n' "$password" | secret sentinelcore-owner

  kubectl apply --namespace "$NAMESPACE" -f - >/dev/null <<EOF
apiVersion: batch/v1
kind: Job
metadata:
  name: sentinelcore-owner
  labels:
    app.kubernetes.io/name: sentinelcore-owner
    app.kubernetes.io/part-of: sentinelcore
spec:
  backoffLimit: 0
  activeDeadlineSeconds: 120
  template:
    metadata:
      labels:
        app.kubernetes.io/name: sentinelcore-owner
    spec:
      restartPolicy: Never
      serviceAccountName: sentinelcore-backend
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: owner
          image: ${OWNER_IMAGE:-$(image backend)}
          imagePullPolicy: IfNotPresent
          args: ["python", "-m", "app.cli", "create-owner", "--email", "$OWNER_EMAIL",
                 "--username", "$OWNER_USERNAME", "--if-missing"]
          envFrom:
            - secretRef:
                name: sentinelcore-api
            - secretRef:
                name: sentinelcore-owner
          resources:
            requests: {cpu: 100m, memory: 256Mi}
            limits: {cpu: 500m, memory: 512Mi}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          volumeMounts:
            - name: tmp
              mountPath: /tmp
      volumes:
        - name: tmp
          emptyDir: {}
EOF

  if ! kubectl wait --namespace "$NAMESPACE" --for=condition=complete job/sentinelcore-owner --timeout=120s >/dev/null; then
    kubectl logs --namespace "$NAMESPACE" job/sentinelcore-owner >&2 || true
    echo "The owner could not be created." >&2
    exit 1
  fi
  kubectl logs --namespace "$NAMESPACE" job/sentinelcore-owner >"$owner_log"
  if grep -q '^Created the owner' "$owner_log"; then
    (umask 077 && printf '%s\n' "$password" >"$STATE/owner.txt")
    say "Created the owner $OWNER_EMAIL; the password is in ${STATE#"$ROOT/"}/owner.txt"
    say "The first sign-in sets up its authenticator app; keep the recovery codes"
  else
    say "An owner already exists; ${STATE#"$ROOT/"}/owner.txt is unchanged"
  fi
  remove_owner_job
  trap - EXIT
}

up() {
  : "${REVISION:?run through make up, which builds the images}"
  create_cluster
  install_policies
  create_falco_token
  install_falco
  load_images
  create_secrets
  install_observability
  install_charts
  create_owner
  say "SentinelCore is at $URL"
  say "For kubectl: export KUBECONFIG=$KUBECONFIG"
}

down() {
  if ! cluster_exists; then
    rm -rf "$STATE"
    say "No cluster $CLUSTER"
    return
  fi
  local answer
  read -r -p "This deletes the cluster $CLUSTER and all its data. Type $CLUSTER to go on: " answer
  if [[ "$answer" != "$CLUSTER" ]]; then
    echo "Nothing was deleted." >&2
    exit 1
  fi
  kind delete cluster --name "$CLUSTER" --kubeconfig "$KUBECONFIG"
  rm -rf "$STATE"
}

# Grafana on this machine only, not on the network.
grafana() {
  if ! cluster_exists; then
    echo "No cluster: run \`make up\` first." >&2
    exit 1
  fi
  say "Grafana is at http://127.0.0.1:3001 (user admin, password in .kind/grafana.txt)"
  kubectl port-forward --namespace observability --address 127.0.0.1 service/grafana 3001:80
}

case "${1:-}" in
  up) up ;;
  down) down ;;
  prepare)
    create_namespaces
    create_falco_token
    create_secrets
    create_observability_secrets
    ;;
  owner) create_owner ;;
  grafana) grafana ;;
  *)
    echo "usage: $0 up|down|grafana|prepare|owner" >&2
    exit 2
    ;;
esac

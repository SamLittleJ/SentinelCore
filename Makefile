.PHONY: help demo demo-clean evaluate-rba evaluate-rba-offline screenshots demo-code images lock lock-scanners verify tools up down grafana incident cluster-check deploy-lint scan scan-images verify-images backup backup-check gitops-up gitops-down argocd preview deploy-pr

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "} {printf "  %-14s %s\n", $$1, $$2}'

demo: ## A fresh demo database with 90 days of three synthetic organizations, then the app on it
	@./scripts/demo.sh

ACCOUNT ?= owner
demo-code: ## The second factor code now of a `make demo` account: ACCOUNT=owner (default), acme-admin, globex-admin
	@cd backend && .venv/bin/python -m simulator.demo_code ../.demo/$(ACCOUNT).txt

screenshots: ## The README's pictures (docs/images/), from a running `make demo`
	@backend/.venv/bin/python scripts/screenshots.py

# The commit the images are built from (12 characters, the same everywhere,
# as GHCR tags them), marked when the tree has changes or new files.
REVISION := $(shell git rev-parse --short=12 HEAD)$(shell test -z "$$(git status --porcelain)" || echo -dirty)

verify: ## Every check before a commit, one line each (logs in .verify/)
	@./scripts/verify.sh

images: ## Build the backend and console images, tagged with the commit
	docker build --build-arg REVISION=$(REVISION) -t sentinelcore-backend:$(REVISION) backend
	docker build --build-arg REVISION=$(REVISION) -t sentinelcore-console:$(REVISION) frontend

lock: ## Pin the backend's runtime dependencies, with hashes, for the image
	cd backend && .venv/bin/uv pip compile pyproject.toml --generate-hashes \
		--python-version 3.12 --python-platform x86_64-manylinux_2_28 \
		--no-header --quiet -o requirements.lock

lock-scanners: ## Pin the scanners of `make scan` (security/scanners.in), with hashes
	backend/.venv/bin/uv pip compile security/scanners.in --universal --generate-hashes \
		--python-version 3.12 --no-header --quiet -o security/scanners.lock

tools: ## Download the cluster's and the checks' tools, pinned and checked, into .tools/
	@./scripts/tools.sh >/dev/null

# `make up` builds the images; `make up FROM=registry` takes this commit's
# published ones instead, only once their signature and attestations check
# out (scripts/verify-images.sh).
ifeq ($(FROM),registry)
UP_IMAGES := verify-images
else ifeq ($(FROM),)
UP_IMAGES := images
else
$(error FROM can only be empty or registry, not '$(FROM)')
endif

up: $(UP_IMAGES) ## SentinelCore on a local kind cluster, at http://localhost:8080 (FROM=registry: the signed GHCR images)
	@REVISION=$(REVISION) FROM=$(FROM) ./scripts/cluster.sh up

verify-images: ## Check the signature and attestations of this commit's GHCR images, and record their digests
	@./scripts/verify-images.sh $(REVISION)

grafana: ## Grafana of the kind cluster at http://127.0.0.1:3001 (user admin, password in .kind/grafana.txt); Ctrl-C stops it
	@./scripts/cluster.sh grafana

down: ## Delete the kind cluster and its data (asks first)
	@./scripts/cluster.sh down

deploy-lint: ## Lint the charts, manifests, Dockerfiles and scripts, without a cluster
	@./scripts/deploy-lint.sh

scan: ## Scan dependencies and deployment files; open findings fail (security/exceptions.yaml)
	@./scripts/scan.sh

scan-images: images ## Build the images, then an SBOM of each and its known vulnerabilities (.scan/)
	@REVISION=$(REVISION) ./scripts/scan-images.sh

incident: ## The incident drill on make up's cluster: a password spray, then a shell in the API's container (docs/postmortems/)
	@./scripts/incident.sh

cluster-check: ## Check the running cluster's security properties, one line each
	@./scripts/cluster-check.sh

gitops-up: ## The GitOps cluster: Terraform and Argo CD, then everything from Git, at http://localhost:8081 (docs/07-gitops.md)
	@./scripts/gitops.sh up

gitops-down: ## Delete the GitOps cluster and its state (asks first)
	@./scripts/gitops.sh down

deploy-pr: ## Open a pull request deploying REVISION (a commit of main) to the GitOps cluster, its images checked first
	@REVISION=$(REVISION) ./scripts/deploy-pr.sh

preview: ## The preview of pull request PR (labelled preview) on the GitOps cluster at http://127.0.0.1:8090; SEED=1 loads the demo's data first (docs/07-gitops.md)
	@PR=$(PR) SEED=$(SEED) ./scripts/preview.sh

argocd: ## Argo CD of the GitOps cluster at http://127.0.0.1:3002 (user admin, password in .kind/gitops/argocd.txt); Ctrl-C stops it
	@./scripts/gitops.sh argocd

backup: ## A database dump now, from the cluster's nightly backup (docs/06-backups.md)
	@./scripts/backup.sh backup

backup-check: ## Restore the newest dump into a database of its own and compare it with the live one
	@./scripts/backup.sh check

evaluate-rba: ## The detection rules on the RBA login data set (docs/evaluation/independent-rba.md); about an hour
	@./scripts/evaluate-rba.sh

evaluate-rba-offline: ## B2 and other thresholds on the same sample, replayed without the API (independent-rba-baselines.md); about 10 minutes
	@./scripts/evaluate-rba-offline.sh

demo-clean: ## Remove the demo database and .demo/
	@docker exec sentinelcore-postgres psql -q -U sentinelcore -d postgres \
		-c "DROP DATABASE IF EXISTS sentinelcore_demo WITH (FORCE)"
	@rm -rf .demo

"""Command line: python -m simulator.demo_code .demo/owner.txt

Prints the second factor code an authenticator app would show now for one of
the demo's accounts, from the file `make demo` wrote for it, so a
presentation needs no phone (`make demo-code`). It only makes sense for the
demo: a real account's secret must not sit in a file next to its password.
"""

import sys
import time
from base64 import b32decode
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from app.core import totp


def secret_of(otpauth_uri: str) -> bytes:
    (secret,) = parse_qs(urlsplit(otpauth_uri).query)["secret"]
    return b32decode(secret)


def current_code(otpauth_uri: str) -> str:
    return totp.code_for(secret_of(otpauth_uri), totp.step_at(time.time()))


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not Path(argv[0]).exists():
        print("Give an account file of a running `make demo`.", file=sys.stderr)
        return 2
    for line in Path(argv[0]).read_text().splitlines():
        if line.startswith("authenticator: "):
            print(current_code(line.removeprefix("authenticator: ")))
            return 0
    print("This account file has no authenticator.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Time-based one-time passwords (RFC 6238), the codes an authenticator app
shows: HMAC-SHA1 over the number of the current 30-second step, cut to six
digits (RFC 4226). These are the values every authenticator app supports.

SHA-1's collisions do not matter here: HMAC does not rely on collision
resistance.
"""

import base64
import hashlib
import hmac
import secrets
from urllib.parse import quote, urlencode

DIGITS = 6
STEP_SECONDS = 30
# Codes of the step before and after are accepted too, for a phone's clock
# that is a little off and for the time it takes to type.
WINDOW = 1
# As long as SHA-1's output, as RFC 4226 recommends.
SECRET_BYTES = 20
ISSUER = "SentinelCore"


def new_secret() -> bytes:
    return secrets.token_bytes(SECRET_BYTES)


def step_at(timestamp: float) -> int:
    return int(timestamp) // STEP_SECONDS


def code_for(secret: bytes, step: int, digits: int = DIGITS) -> str:
    digest = hmac.new(secret, step.to_bytes(8, "big"), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = int.from_bytes(digest[offset : offset + 4], "big") & 0x7FFFFFFF
    return str(number % 10**digits).zfill(digits)


def matching_step(
    secret: bytes, code: str, timestamp: float, last_step: int | None
) -> int | None:
    """The step `code` belongs to, within WINDOW of `timestamp`'s, or None.

    A step up to `last_step`, the last one accepted, never matches, so a code
    seen while it was typed cannot be used again. Every step is compared, each
    in constant time.
    """
    current = step_at(timestamp)
    found = None
    for step in range(current - WINDOW, current + WINDOW + 1):
        matches = hmac.compare_digest(code_for(secret, step).encode(), code.encode())
        if matches and (last_step is None or step > last_step):
            found = step
    return found


def base32(secret: bytes) -> str:
    """The secret as authenticator apps take it, typed by hand."""
    return base64.b32encode(secret).decode().rstrip("=")


def provisioning_uri(secret: bytes, account: str) -> str:
    """What the QR code holds, in the format authenticator apps read."""
    label = quote(f"{ISSUER}:{account}", safe="")
    parameters = urlencode(
        {
            "secret": base32(secret),
            "issuer": ISSUER,
            "algorithm": "SHA1",
            "digits": DIGITS,
            "period": STEP_SECONDS,
        }
    )
    return f"otpauth://totp/{label}?{parameters}"

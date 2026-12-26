"""Encryption of the authenticator secrets kept in the database.

A password is only ever compared, so a hash is enough; a TOTP secret is needed
in the clear for every code, so it is encrypted instead, with a key the
database does not hold: a copy of the database gives no one the codes.

AES-256-GCM also authenticates: a value that was changed, or moved to another
account's row (`context`), fails to decrypt instead of giving a wrong secret.

shortcut: one key and no rotation; add a key id to the stored value once the
key must be replaced without everyone enrolling again.
"""

import base64
import hashlib
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings

NONCE_BYTES = 12


def _cipher() -> AESGCM:
    # The setting is random and at least 32 bytes long, in any alphabet;
    # SHA-256 only brings it to the size AES-256 takes.
    key = settings.mfa_encryption_key.get_secret_value().encode()
    return AESGCM(hashlib.sha256(key).digest())


def encrypt(value: bytes, context: str) -> str:
    nonce = secrets.token_bytes(NONCE_BYTES)
    sealed = _cipher().encrypt(nonce, value, context.encode())
    return base64.b64encode(nonce + sealed).decode()


def decrypt(stored: str, context: str) -> bytes:
    """Raises cryptography.exceptions.InvalidTag for a value that `encrypt`
    did not make with this key and `context`."""
    raw = base64.b64decode(stored)
    return _cipher().decrypt(raw[:NONCE_BYTES], raw[NONCE_BYTES:], context.encode())

"""Password hashing and API-token generation.

PBKDF2-HMAC-SHA256 with a per-user salt — not a bespoke scheme, and never plaintext. Tokens are
URL-safe random strings; the one shown at register/login time is the credential for every chat call.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

_ITERATIONS = 100_000


def hash_password(password: str, salt: str | None = None) -> str:
    """Return ``salt$hash``. A fresh salt is generated when none is given."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), _ITERATIONS)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt, _ = stored.split("$", 1)
    return hmac.compare_digest(hash_password(password, salt), stored)


def new_token() -> str:
    return "sk-" + secrets.token_urlsafe(24)

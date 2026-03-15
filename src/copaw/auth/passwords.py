from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from typing import Tuple


_PBKDF2_ITERS = 200_000
_SALT_BYTES = 16


def hash_password(password: str, salt_b64: str | None = None) -> Tuple[str, str]:
    if salt_b64:
        salt = base64.b64decode(salt_b64.encode("utf-8"))
    else:
        salt = secrets.token_bytes(_SALT_BYTES)
        salt_b64 = base64.b64encode(salt).decode("utf-8")

    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PBKDF2_ITERS,
    )
    digest_b64 = base64.b64encode(dk).decode("utf-8")
    return salt_b64, digest_b64


def verify_password(password: str, salt_b64: str, digest_b64: str) -> bool:
    _, candidate = hash_password(password, salt_b64=salt_b64)
    return hmac.compare_digest(candidate, digest_b64)

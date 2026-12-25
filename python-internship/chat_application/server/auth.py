"""Password hashing and verification for chat users.

Uses PBKDF2-HMAC-SHA256 with a random per-user salt.
No plaintext passwords are stored or logged.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass

PBKDF2_ITERATIONS = 200_000
SALT_BYTES = 16
HASH_NAME = "sha256"


@dataclass(frozen=True)
class PasswordHash:
    salt: bytes
    password_hash: bytes
    iterations: int = PBKDF2_ITERATIONS


def hash_password(password: str) -> PasswordHash:
    if not isinstance(password, str) or not password:
        raise ValueError("Password is required.")
    salt = os.urandom(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(HASH_NAME, password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return PasswordHash(salt=salt, password_hash=digest, iterations=PBKDF2_ITERATIONS)


def verify_password(password: str, salt: bytes, expected_hash: bytes, iterations: int = PBKDF2_ITERATIONS) -> bool:
    if not isinstance(password, str):
        return False
    if not isinstance(salt, bytes) or not isinstance(expected_hash, bytes):
        return False
    candidate = hashlib.pbkdf2_hmac(HASH_NAME, password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(candidate, expected_hash)

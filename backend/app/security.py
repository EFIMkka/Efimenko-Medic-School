from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

PASSWORD_ITERATIONS = 600_000
PASSWORD_ALGORITHM = "pbkdf2_sha256"
_DUMMY_SALT = b"medic-school-dummy"
_DUMMY_DIGEST = hashlib.pbkdf2_hmac("sha256", b"unusable-account-password", _DUMMY_SALT, PASSWORD_ITERATIONS)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return "$".join(
        (
            PASSWORD_ALGORITHM,
            str(PASSWORD_ITERATIONS),
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
    )


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt_text, expected_text = password_hash.split("$")
        if algorithm != PASSWORD_ALGORITHM:
            return False
        iterations = int(iterations_text)
        if not 100_000 <= iterations <= 2_000_000:
            return False
        salt = base64.urlsafe_b64decode(salt_text)
        expected = base64.urlsafe_b64decode(expected_text)
    except (ValueError, TypeError):
        dummy = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), _DUMMY_SALT, PASSWORD_ITERATIONS)
        hmac.compare_digest(dummy, _DUMMY_DIGEST)
        return False

    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)

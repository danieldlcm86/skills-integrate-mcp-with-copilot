import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import time


PASSWORD_HASH_ITERATIONS = 600_000


def hash_password(password: str, salt: bytes | None = None) -> dict[str, str]:
    salt = salt or os.urandom(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return {"salt": salt.hex(), "password_hash": password_hash.hex()}


def verify_password(password: str, stored_credentials: dict[str, str]) -> bool:
    try:
        salt = bytes.fromhex(stored_credentials["salt"])
        expected_hash = bytes.fromhex(stored_credentials["password_hash"])
    except (KeyError, ValueError):
        return False

    actual_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return hmac.compare_digest(actual_hash, expected_hash)


def load_teacher_credentials(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}

    with path.open(encoding="utf-8") as credentials_file:
        credentials = json.load(credentials_file)

    if not isinstance(credentials, dict):
        raise ValueError(f"Invalid teacher credentials file: {path}")

    for username, record in credentials.items():
        if not isinstance(username, str) or not username or not isinstance(record, dict):
            raise ValueError(f"Invalid teacher credentials file: {path}")
        try:
            salt = bytes.fromhex(record["salt"])
            password_hash = bytes.fromhex(record["password_hash"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid teacher credentials file: {path}") from error
        if len(salt) < 16 or len(password_hash) != 32:
            raise ValueError(f"Invalid teacher credentials file: {path}")

    return credentials


def create_session_token(username: str, expires_at: int, secret: bytes) -> str:
    payload = base64.urlsafe_b64encode(
        json.dumps({"username": username, "expires_at": expires_at}).encode("utf-8")
    ).decode("ascii").rstrip("=")
    signature = hmac.new(secret, payload.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def verify_session_token(token: str, secret: bytes) -> str | None:
    try:
        payload, signature = token.rsplit(".", 1)
        expected_signature = hmac.new(
            secret, payload.encode("ascii"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_signature):
            return None

        payload_bytes = base64.urlsafe_b64decode(
            payload + "=" * (-len(payload) % 4)
        )
        session = json.loads(payload_bytes)
        if (
            not isinstance(session, dict)
            or not isinstance(session.get("username"), str)
            or not isinstance(session.get("expires_at"), int)
            or session["expires_at"] <= time.time()
        ):
            return None
        return session["username"]
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
        return None

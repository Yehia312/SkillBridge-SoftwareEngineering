"""Small JWT/password utility module for the MVP."""
import secrets
import hashlib
import hmac
import os
import time
import base64
import json

SECRET_KEY = os.getenv("SKILLBRIDGE_SECRET_KEY", secrets.token_urlsafe(48))
TOKEN_TTL_SECONDS = 60 * 60 * 24


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 180_000)
    return base64.b64encode(salt + digest).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        raw = base64.b64decode(stored.encode())
        salt, expected = raw[:16], raw[16:]
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 180_000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def create_access_token(user_id: int, token_version: int = 0) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64(
        json.dumps(
            {
                "sub": str(user_id),
                "exp": int(time.time()) + TOKEN_TTL_SECONDS,
                "jti": secrets.token_hex(16),
                "ver": int(token_version),
            },
            separators=(",", ":"),
        ).encode()
    )
    signing_input = f"{header}.{payload}".encode()
    signature = hmac.new(SECRET_KEY.encode(), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64(signature)}"


def decode_access_token_payload(token: str) -> dict:
    try:
        header, payload, signature = token.split(".")
        header_data = json.loads(base64.urlsafe_b64decode(header + "=" * (-len(header) % 4)))
        if header_data.get("alg") != "HS256":
            raise ValueError("Unsupported token algorithm")
        signing_input = f"{header}.{payload}".encode()
        expected = _b64(hmac.new(SECRET_KEY.encode(), signing_input, hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid token signature")
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        exp = int(data["exp"])
        if exp < int(time.time()):
            raise ValueError("Token expired")
        return {
            "user_id": int(data["sub"]),
            "exp": exp,
            "jti": data.get("jti"),
            "ver": int(data.get("ver", 0)),
        }
    except Exception as exc:
        raise ValueError("Invalid or expired access token") from exc


def decode_access_token(token: str) -> int:
    return decode_access_token_payload(token)["user_id"]

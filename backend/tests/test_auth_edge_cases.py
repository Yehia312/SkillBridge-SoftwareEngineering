import pytest
from backend import auth


def test_invalid_password_hash():
    assert auth.verify_password("password123", "a") is False


def test_unsupported_token_algorithm():
    token = auth.create_access_token(1)
    _, payload, signature = token.split(".")

    header = auth._b64(b'{"alg":"none","typ":"JWT"}')
    invalid_token = f"{header}.{payload}.{signature}"

    with pytest.raises(ValueError):
        auth.decode_access_token_payload(invalid_token)


def test_invalid_token_signature():
    token = auth.create_access_token(1)
    header, payload, _ = token.split(".")

    invalid_token = f"{header}.{payload}.invalid"

    with pytest.raises(ValueError):
        auth.decode_access_token_payload(invalid_token)


def test_expired_token(monkeypatch):
    monkeypatch.setattr(auth, "TOKEN_TTL_SECONDS", -60)
    token = auth.create_access_token(1)

    with pytest.raises(ValueError):
        auth.decode_access_token_payload(token)


def test_malformed_token():
    with pytest.raises(ValueError):
        auth.decode_access_token_payload("invalid-token")


def test_decode_access_token():
    token = auth.create_access_token(15)

    assert auth.decode_access_token(token) == 15


def test_token_version():
    token = auth.create_access_token(10, token_version=3)
    payload = auth.decode_access_token_payload(token)

    assert payload["user_id"] == 10
    assert payload["ver"] == 3
    assert payload["jti"] is not None
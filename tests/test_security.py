import pytest
from pydantic import SecretStr

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_verifies_without_storing_plaintext():
    password = "Barranquilla-Previene-2026!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("incorrecta", hashed)


def test_passwords_longer_than_bcrypt_limit_are_rejected():
    with pytest.raises(ValueError, match="72 bytes"):
        hash_password("á" * 37)
    assert not verify_password("á" * 37, "not-a-valid-hash")


def test_jwt_has_subject_role_and_expiration(monkeypatch):
    monkeypatch.setattr(
        settings,
        "jwt_secret",
        SecretStr("unit-test-signing-key-at-least-32-bytes-long"),
    )
    token = create_access_token(12, "campo")

    payload = decode_access_token(token)

    assert payload["sub"] == "12"
    assert payload["rol"] == "campo"
    assert "exp" in payload

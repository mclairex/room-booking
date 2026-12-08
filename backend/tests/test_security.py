from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import jwt
import pytest

from app.core import security
from app.core.config import Settings
from app.core.security import (
    InvalidAccessTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

def test_hash_password_uses_argon2id():
    password = "Example123!"

    password_hash = hash_password(password)

    assert password_hash != password
    assert password_hash.startswith("$argon2id$")

def test_verify_password_accepts_correct_password():
    password = "Example123!"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True

def test_verify_password_rejects_incorrect_password():
    password_hash = hash_password("Example123!")

    assert verify_password("WrongPassword!", password_hash) is False

def test_same_password_produces_different_valid_hashes():
    password = "Example123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash) is True
    assert verify_password(password, second_hash) is True

def test_password_spaces_are_significant():
    password_hash = hash_password("  Example123!  ")

    assert verify_password("  Example123!  ", password_hash) is True
    assert verify_password("Example123!", password_hash) is False


@pytest.fixture
def token_settings(monkeypatch):
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/test",
        jwt_secret_key="test-only-signing-key-at-least-32-characters",
        jwt_algorithm="HS256",
        access_token_expire_minutes=15,
    )
    monkeypatch.setattr(security, "settings", settings)
    return settings


def test_create_access_token_contains_only_identity_and_timestamps(token_settings):
    before = int(datetime.now(UTC).timestamp())
    token = create_access_token(user_id=42)
    after = int(datetime.now(UTC).timestamp())

    payload = jwt.decode(
        token,
        token_settings.jwt_secret_key.get_secret_value(),
        algorithms=["HS256"],
        options={"require": ["sub", "iat", "exp"]},
    )

    assert set(payload) == {"sub", "iat", "exp"}
    assert payload["sub"] == "42"
    assert before <= payload["iat"] <= after
    assert payload["exp"] - payload["iat"] == 15 * 60


def test_create_access_token_cannot_be_verified_with_another_key(token_settings):
    token = create_access_token(user_id=42)

    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(
            token,
            "different-test-key-at-least-32-characters",
            algorithms=["HS256"],
        )


def test_create_access_token_uses_hs256(token_settings):
    token = create_access_token(user_id=42)

    assert jwt.get_unverified_header(token)["alg"] == "HS256"

    with pytest.raises(jwt.InvalidAlgorithmError):
        jwt.decode(
            token,
            token_settings.jwt_secret_key.get_secret_value(),
            algorithms=["HS512"],
        )


def test_created_token_is_rejected_after_expiration(token_settings):
    issued_at = datetime.now(UTC) - timedelta(minutes=16)
    with patch("app.core.security.datetime") as mocked_datetime:
        mocked_datetime.now.return_value = issued_at
        token = create_access_token(user_id=42)

    with pytest.raises(jwt.ExpiredSignatureError):
        jwt.decode(
            token,
            token_settings.jwt_secret_key.get_secret_value(),
            algorithms=["HS256"],
        )


@pytest.fixture
def valid_token_payload():
    now = datetime.now(UTC)
    return {"sub": "42", "iat": now, "exp": now + timedelta(minutes=15)}


def test_decode_access_token_returns_user_id(token_settings):
    token = create_access_token(user_id=42)

    assert decode_access_token(token) == 42


@pytest.mark.parametrize("claim", ["sub", "iat", "exp"])
def test_decode_access_token_requires_claims(token_settings, valid_token_payload, claim):
    del valid_token_payload[claim]
    token = jwt.encode(
        valid_token_payload,
        token_settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


@pytest.mark.parametrize("subject", [None, 42, "joao@example.com", "1.5", "", "042", "0", "-1", "2147483648", "9" * 100])
def test_decode_access_token_rejects_invalid_subject(
    token_settings, valid_token_payload, subject
):
    valid_token_payload["sub"] = subject
    token = jwt.encode(
        valid_token_payload,
        token_settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


@pytest.mark.parametrize("failure", ["signature", "algorithm", "expired", "future", "malformed"])
def test_decode_access_token_rejects_invalid_tokens(
    token_settings, valid_token_payload, failure
):
    key = token_settings.jwt_secret_key.get_secret_value()
    algorithm = "HS256"
    if failure == "signature":
        key = "different-test-key-at-least-32-characters"
    elif failure == "algorithm":
        algorithm = "HS512"
        key = "different-test-key-with-at-least-64-characters-for-hs512-signatures"
    elif failure == "expired":
        valid_token_payload["iat"] = datetime.now(UTC) - timedelta(minutes=30)
        valid_token_payload["exp"] = datetime.now(UTC) - timedelta(minutes=15)
    elif failure == "future":
        valid_token_payload["iat"] = datetime.now(UTC) + timedelta(minutes=5)

    token = jwt.encode(valid_token_payload, key, algorithm=algorithm)
    if failure == "malformed":
        token = "not-a-jwt"

    with pytest.raises(InvalidAccessTokenError) as error:
        decode_access_token(token)

    assert str(error.value) == "Token inválido ou expirado."

import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.fixture
def settings_data(monkeypatch):
    for variable in (
        "JWT_SECRET_KEY",
        "JWT_ALGORITHM",
        "ACCESS_TOKEN_EXPIRE_MINUTES",
    ):
        monkeypatch.delenv(variable, raising=False)

    return {
        "database_url": "postgresql+psycopg://localhost/test",
        "jwt_secret_key": "test-only-key-with-at-least-32-characters",
    }


def test_jwt_settings_defaults_and_hidden_secret(settings_data):
    settings = Settings(_env_file=None, **settings_data)

    assert settings.jwt_algorithm == "HS256"
    assert settings.access_token_expire_minutes == 30
    assert settings.jwt_secret_key.get_secret_value() == settings_data["jwt_secret_key"]
    assert settings_data["jwt_secret_key"] not in repr(settings)
    assert settings_data["jwt_secret_key"] not in settings.model_dump_json()


def test_jwt_secret_is_required(settings_data):
    del settings_data["jwt_secret_key"]

    with pytest.raises(ValidationError):
        Settings(_env_file=None, **settings_data)


@pytest.mark.parametrize(
    "field,value",
    [
        ("jwt_secret_key", ""),
        ("jwt_secret_key", "a" * 31),
        ("jwt_algorithm", "none"),
        ("jwt_algorithm", "HS512"),
        ("access_token_expire_minutes", 0),
        ("access_token_expire_minutes", -1),
    ],
)
def test_rejects_invalid_jwt_settings(settings_data, field, value):
    settings_data[field] = value

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, **settings_data)

    assert any(item["loc"] == (field,) for item in error.value.errors())


def test_access_token_expiration_can_be_configured(settings_data):
    settings = Settings(
        _env_file=None,
        **settings_data,
        access_token_expire_minutes=15,
    )

    assert settings.access_token_expire_minutes == 15

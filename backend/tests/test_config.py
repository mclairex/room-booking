import pytest
from pydantic import ValidationError
from sqlalchemy.engine import URL

from app.core.config import Settings


@pytest.fixture
def settings_data(monkeypatch):
    for variable in (
        "JWT_SECRET_KEY",
        "JWT_SECRET_KEY_FILE",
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


@pytest.mark.parametrize("direct_value", [None, ""])
def test_jwt_secret_can_be_read_from_file(settings_data, tmp_path, direct_value):
    secret_file = tmp_path / "jwt_secret_key"
    secret_file.write_text("file-only-key-with-at-least-32-characters\n", encoding="utf-8")
    settings_data["jwt_secret_key"] = direct_value
    if direct_value is None:
        del settings_data["jwt_secret_key"]

    settings = Settings(_env_file=None, jwt_secret_key_file=secret_file, **settings_data)

    assert settings.jwt_secret_key.get_secret_value() == "file-only-key-with-at-least-32-characters"
    assert "file-only-key" not in repr(settings)


def test_direct_jwt_secret_takes_precedence_over_file(settings_data, tmp_path):
    secret_file = tmp_path / "jwt_secret_key"
    secret_file.write_text("file-only-key-with-at-least-32-characters", encoding="utf-8")

    settings = Settings(_env_file=None, jwt_secret_key_file=secret_file, **settings_data)

    assert settings.jwt_secret_key.get_secret_value() == settings_data["jwt_secret_key"]


@pytest.mark.parametrize("content", [None, "short"])
def test_rejects_missing_or_invalid_jwt_secret_file(settings_data, tmp_path, content):
    secret_file = tmp_path / "jwt_secret_key"
    if content is not None:
        secret_file.write_text(content, encoding="utf-8")
    del settings_data["jwt_secret_key"]

    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_secret_key_file=secret_file, **settings_data)


def test_access_token_expiration_can_be_configured(settings_data):
    settings = Settings(
        _env_file=None,
        **settings_data,
        access_token_expire_minutes=15,
    )

    assert settings.access_token_expire_minutes == 15


def test_database_credentials_are_hidden_and_container_override_preserves_password(settings_data):
    original = URL.create(
        "postgresql+psycopg", username="test", password="p@ss:/%word",
        host="localhost", port=55439, database="testdb",
    )
    settings_data["database_url"] = original.render_as_string(hide_password=False)
    settings = Settings(_env_file=None, **settings_data, database_host="db", database_port=5432)
    assert settings.database_connection_url.host == "db"
    assert settings.database_connection_url.port == 5432
    assert settings.database_connection_url.password == original.password
    assert settings.database_url == settings_data["database_url"]
    assert settings_data["database_url"] not in repr(settings)
    assert settings_data["database_url"] not in settings.model_dump_json()
    assert "database_url" not in settings.model_dump()


@pytest.mark.parametrize("field,value", [
    ("database_port", 0), ("database_port", 65536),
    ("database_connect_timeout_seconds", 0), ("database_connect_timeout_seconds", 61),
    ("database_lock_timeout_ms", 0), ("database_lock_timeout_ms", 60001),
])
def test_rejects_invalid_database_runtime_settings(settings_data, field, value):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **settings_data, **{field: value})

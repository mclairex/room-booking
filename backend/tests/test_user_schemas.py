from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserRoleUpdate


@pytest.fixture
def valid_payload():
    return {
        "name": "João da Silva",
        "email": "joao@example.com",
        "password": "Example123!",
    }


def test_normalizes_name_and_email(valid_payload):
    valid_payload["name"] = "  João da Silva  "
    valid_payload["email"] = "  JOAO@EXAMPLE.COM  "

    user = UserCreate.model_validate(valid_payload)

    assert user.name == "João da Silva"
    assert user.email == "joao@example.com"


def test_preserves_password_exactly(valid_payload):
    valid_payload["password"] = "  Example123!  "

    user = UserCreate.model_validate(valid_payload)

    assert user.password == "  Example123!  "
    assert user.password not in repr(user)


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", "   "),
        ("name", "a" * 151),
        ("name", None),
        ("email", "invalid-email"),
        ("email", None),
        ("password", "1234567"),
        ("password", None),
    ],
)
def test_rejects_invalid_fields(valid_payload, field, value):
    valid_payload[field] = value

    with pytest.raises(ValidationError) as error:
        UserCreate.model_validate(valid_payload)

    assert any(
        item["loc"] == (field,)
        for item in error.value.errors()
    )


@pytest.mark.parametrize("field", ["name", "email", "password"])
def test_requires_registration_fields(valid_payload, field):
    del valid_payload[field]

    with pytest.raises(ValidationError):
        UserCreate.model_validate(valid_payload)


@pytest.mark.parametrize("field", ["role", "unexpected"])
def test_rejects_extra_fields(valid_payload, field):
    valid_payload[field] = "admin"

    with pytest.raises(ValidationError) as error:
        UserCreate.model_validate(valid_payload)

    assert any(
        item["loc"] == (field,)
        and item["type"] == "extra_forbidden"
        for item in error.value.errors()
    )


def test_accepts_name_and_password_boundaries(valid_payload):
    valid_payload["name"] = "a" * 150
    valid_payload["password"] = "12345678"

    user = UserCreate.model_validate(valid_payload)

    assert len(user.name) == 150
    assert len(user.password) == 8


def test_response_exposes_only_public_fields():
    created_at = datetime(
        2030, 1, 1, 9,
        tzinfo=ZoneInfo("America/Fortaleza"),
    )
    user = User(
        id=1,
        name="João da Silva",
        email="joao@example.com",
        password_hash="test-only-placeholder",
        role="user",
        created_at=created_at,
    )

    response = UserResponse.model_validate(user)
    data = response.model_dump()

    assert data == {
        "id": 1,
        "name": "João da Silva",
        "email": "joao@example.com",
        "role": "user",
        "created_at": created_at,
    }
    assert "-03:00" in response.model_dump_json()


@pytest.mark.parametrize("role", ["user", "admin"])
def test_role_update_accepts_known_roles(role):
    update = UserRoleUpdate.model_validate({"role": role})

    assert update.role == role


@pytest.mark.parametrize("role", ["owner", "", None])
def test_role_update_rejects_unknown_roles(role):
    with pytest.raises(ValidationError):
        UserRoleUpdate.model_validate({"role": role})


def test_role_update_rejects_extra_fields():
    with pytest.raises(ValidationError) as error:
        UserRoleUpdate.model_validate({"role": "admin", "id": 1})

    assert any(
        item["loc"] == ("id",) and item["type"] == "extra_forbidden"
        for item in error.value.errors()
    )
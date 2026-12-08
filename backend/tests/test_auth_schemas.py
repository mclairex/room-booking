import pytest
from pydantic import ValidationError

from app.schemas.auth import UserLogin


def test_login_normalizes_email_without_altering_or_revealing_password():
    data = UserLogin(email="  PESSOA@EXAMPLE.COM  ", password="  Example123!  ")
    assert data.email == "pessoa@example.com"
    assert data.password == "  Example123!  "
    assert data.password not in repr(data)


@pytest.mark.parametrize("changes", [
    {"email": "invalid"}, {"email": None}, {"password": ""}, {"password": None},
    {"role": "admin"},
])
def test_login_rejects_invalid_or_extra_input(changes):
    with pytest.raises(ValidationError):
        UserLogin(**{"email": "pessoa@example.com", "password": "Example123!", **changes})


@pytest.mark.parametrize("field", ["email", "password"])
def test_login_requires_both_fields(field):
    data = {"email": "pessoa@example.com", "password": "Example123!"}
    del data[field]
    with pytest.raises(ValidationError):
        UserLogin(**data)

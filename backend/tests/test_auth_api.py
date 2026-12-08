from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, decode_access_token
from app.db.session import get_db
from app.main import app
from app.models.user import User


@pytest.fixture
def client(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()

    def override_get_db():
        with Session(connection) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        del app.dependency_overrides[get_db]


def test_register_returns_created_user(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "João Silva",
            "email": "joao@example.com",
            "password": "Example123!",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert set(data) == {
        "id",
        "name",
        "email",
        "role",
        "created_at",
    }
    assert isinstance(data["id"], int)
    assert data["id"] > 0
    assert data["name"] == "João Silva"
    assert data["email"] == "joao@example.com"
    assert data["role"] == "user"
    assert data["created_at"] is not None


def test_register_returns_conflict_for_duplicate_email(client):
    payload = {
        "name": "Maria Clara",
        "email": "maria@example.com",
        "password": "Example123!",
    }

    first_response = client.post("/auth/register", json=payload)
    second_response = client.post("/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json() == {
        "detail": (
            "Esse e-mail já foi cadastrado anteriormente. "
            "Tente outro."
        ),
    }

@pytest.mark.parametrize(
    "field,value",
    [
        ("email", "email-invalido"),
        ("password", "1234567"),
        ("role", "admin"),
    ],
)
def test_register_rejects_invalid_payload(client, field, value):
    payload = {
        "name": "João Silva",
        "email": "joao@example.com",
        "password": "Example123!",
    }
    payload[field] = value

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", field]
        for error in errors
    )


@pytest.fixture
def registered_user(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "João Silva",
            "email": "joao@example.com",
            "password": "  Example123!  ",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_login_returns_access_token(client, registered_user):
    response = client.post(
        "/auth/login",
        json={"email": "  JOAO@EXAMPLE.COM  ", "password": "  Example123!  "},
    )

    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"access_token", "token_type"}
    assert data["token_type"] == "bearer"
    assert decode_access_token(data["access_token"]) == registered_user["id"]
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Pragma"] == "no-cache"


@pytest.mark.parametrize(
    "email,password",
    [
        ("joao@example.com", "Example123!"),
        ("inexistente@example.com", "  Example123!  "),
    ],
)
def test_login_rejects_invalid_credentials(client, registered_user, email, password):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "E-mail ou senha inválidos."}
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "invalid", "password": "Example123!"},
        {"email": "joao@example.com", "password": ""},
        {"email": "joao@example.com", "password": "Example123!", "role": "admin"},
    ],
)
def test_login_rejects_invalid_payload(client, payload):
    response = client.post("/auth/login", json=payload)

    assert response.status_code == 422
    assert "access_token" not in response.json()


@pytest.fixture
def access_token(client, registered_user):
    response = client.post(
        "/auth/login",
        json={"email": "joao@example.com", "password": "  Example123!  "},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_me_returns_only_authenticated_user_public_fields(client, registered_user, access_token):
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})

    assert response.status_code == 200
    assert response.json() == registered_user


@pytest.mark.parametrize(
    "authorization",
    [None, "Basic invalid", "Bearer", "Bearer not-a-jwt"],
)
def test_me_rejects_missing_or_invalid_credentials(client, authorization):
    headers = {} if authorization is None else {"Authorization": authorization}

    response = client.get("/auth/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Não foi possível validar as credenciais."}


def test_me_rejects_tampered_signature(client, access_token):
    content, signature = access_token.rsplit(".", 1)
    replacement = "A" if signature[0] != "A" else "B"
    token = content + "." + replacement + signature[1:]

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_me_rejects_expired_token(client, registered_user):
    with patch("app.core.security.datetime") as mocked_datetime:
        mocked_datetime.now.return_value = datetime.now(UTC) - timedelta(days=1)
        token = create_access_token(registered_user["id"])

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_me_rejects_token_for_nonexistent_user(client):
    token = create_access_token(user_id=42)

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_me_rejects_token_after_user_is_deleted(client, database, registered_user, access_token):
    connection, _ = database
    with Session(connection) as session:
        user = session.get(User, registered_user["id"])
        session.delete(user)
        session.commit()

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})

    assert response.status_code == 401

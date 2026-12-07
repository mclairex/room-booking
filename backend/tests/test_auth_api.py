import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.main import app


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

from datetime import datetime

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app
from app.models.room import Room
from app.schemas.user import UserCreate
from app.services.auth import create_admin_user


@pytest.fixture
def room_client(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()

    def override_get_db():
        with Session(connection) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        del app.dependency_overrides[get_db]


def login_headers(client):
    response = client.post(
        "/auth/login",
        json={"email": "joao@example.com", "password": "Example123!"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(room_client, database):
    connection, _ = database
    with Session(connection) as session:
        create_admin_user(
            session,
            UserCreate(name="João Silva", email="joao@example.com", password="Example123!"),
        )
    return login_headers(room_client)


@pytest.fixture
def room_payload():
    return {"name": "Sala de reunião", "capacity": 8, "location": "Primeiro andar"}


@pytest.mark.parametrize("number", [None, "001"])
def test_admin_can_create_active_room(
    room_client, database, admin_headers, room_payload, number
):
    if number is not None:
        room_payload["number"] = number

    response = room_client.post("/rooms", json=room_payload, headers=admin_headers)

    assert response.status_code == 201
    data = response.json()
    assert set(data) == {
        "id", "name", "number", "capacity", "location", "is_active", "created_at", "updated_at"
    }
    assert data["name"] == room_payload["name"]
    assert data["capacity"] == 8
    assert data["location"] == room_payload["location"]
    assert data["number"] == number
    assert data["is_active"] is True
    assert datetime.fromisoformat(data["created_at"]).tzinfo is not None
    assert datetime.fromisoformat(data["updated_at"]).tzinfo is not None

    connection, _ = database
    with Session(connection) as session:
        room = session.get(Room, data["id"])
        assert room is not None
        assert room.name == room_payload["name"]
        assert room.number == number
        assert room.is_active is True


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_create_room_requires_authentication(room_client, database, room_payload, headers):
    response = room_client.post("/rooms", json=room_payload, headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    connection, _ = database
    with Session(connection) as session:
        assert session.scalar(select(func.count()).select_from(Room)) == 0


def test_regular_user_cannot_create_room(room_client, database, room_payload):
    registration = room_client.post(
        "/auth/register",
        json={"name": "João Silva", "email": "joao@example.com", "password": "Example123!"},
    )
    assert registration.status_code == 201

    response = room_client.post("/rooms", json=room_payload, headers=login_headers(room_client))

    assert response.status_code == 403
    assert response.json() == {"detail": "Acesso restrito a administradores."}
    connection, _ = database
    with Session(connection) as session:
        assert session.scalar(select(func.count()).select_from(Room)) == 0


@pytest.mark.parametrize(
    "field,value",
    [("capacity", 0), ("name", "   "), ("location", None), ("is_active", False)],
)
def test_create_room_rejects_invalid_input(
    room_client, database, admin_headers, room_payload, field, value
):
    room_payload[field] = value

    response = room_client.post("/rooms", json=room_payload, headers=admin_headers)

    assert response.status_code == 422
    assert any(error["loc"] == ["body", field] for error in response.json()["detail"])
    connection, _ = database
    with Session(connection) as session:
        assert session.scalar(select(func.count()).select_from(Room)) == 0


def test_create_room_allows_repeated_numbers(room_client, admin_headers, room_payload):
    room_payload["number"] = "001"

    first = room_client.post("/rooms", json=room_payload, headers=admin_headers)
    second = room_client.post("/rooms", json=room_payload, headers=admin_headers)

    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]


def test_create_room_openapi_documents_bearer_and_responses():
    operation = app.openapi()["paths"]["/rooms"]["post"]

    assert {"201", "401", "403", "422"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]
    assert "application/json" in operation["requestBody"]["content"]

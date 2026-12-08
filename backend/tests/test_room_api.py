from datetime import datetime, timedelta, timezone

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app
from app.models.reservation import Reservation
from app.models.room import Room
from app.models.user import User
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


@pytest.fixture(params=["user", "admin"])
def authenticated_headers(request, room_client, database):
    data = {"name": "João Silva", "email": "joao@example.com", "password": "Example123!"}
    if request.param == "admin":
        connection, _ = database
        with Session(connection) as session:
            create_admin_user(session, UserCreate(**data))
    else:
        assert room_client.post("/auth/register", json=data).status_code == 201
    return login_headers(room_client)


def test_authenticated_users_can_list_all_rooms(
    room_client, database, authenticated_headers
):
    connection, _ = database
    with Session(connection) as session:
        # Inserção fora da ordem dos IDs para verificar a ordenação da consulta.
        session.add_all([
            Room(id=20, name="Sala inativa", number=None, capacity=4,
                 location="Térreo", is_active=False),
            Room(id=10, name="Sala ativa", number="001", capacity=8,
                 location="Primeiro andar", is_active=True),
        ])
        session.commit()

    response = room_client.get("/rooms", headers=authenticated_headers)

    assert response.status_code == 200
    data = response.json()
    assert [room["id"] for room in data] == [10, 20]
    assert [room["is_active"] for room in data] == [True, False]
    assert [room["number"] for room in data] == ["001", None]
    assert [room["name"] for room in data] == ["Sala ativa", "Sala inativa"]
    assert [room["capacity"] for room in data] == [8, 4]
    assert [room["location"] for room in data] == ["Primeiro andar", "Térreo"]
    for room in data:
        assert set(room) == {
            "id", "name", "number", "capacity", "location", "is_active",
            "created_at", "updated_at",
        }
        assert datetime.fromisoformat(room["created_at"]).tzinfo is not None
        assert datetime.fromisoformat(room["updated_at"]).tzinfo is not None


def test_list_rooms_returns_empty_list(room_client, authenticated_headers):
    response = room_client.get("/rooms", headers=authenticated_headers)

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_list_rooms_requires_authentication(room_client, headers):
    response = room_client.get("/rooms", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Não foi possível validar as credenciais."}


def test_list_rooms_openapi_documents_bearer_and_response_schema():
    operation = app.openapi()["paths"]["/rooms"]["get"]

    assert {"200", "401"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]
    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema["type"] == "array"
    assert schema["items"] == {"$ref": "#/components/schemas/RoomResponse"}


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


@pytest.fixture
def existing_room(database, room_client, room_payload):
    connection, _ = database
    with Session(connection) as session:
        room = Room(**room_payload, number="001")
        session.add(room)
        session.commit()
        return room.id


@pytest.mark.parametrize("is_active", [True, False])
@pytest.mark.parametrize("number", ["002", None, "omitted"])
def test_admin_can_edit_room(
    room_client, database, admin_headers, existing_room, is_active, number
):
    connection, _ = database
    with Session(connection) as session:
        room = session.get(Room, existing_room)
        room.is_active = is_active
        session.commit()
        created_at = room.created_at
        updated_at = room.updated_at

    payload = {"name": "  Sala editada  ", "capacity": 12, "location": "  Segundo andar  "}
    if number != "omitted":
        payload["number"] = number

    response = room_client.put(f"/rooms/{existing_room}", json=payload, headers=admin_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == existing_room
    assert data["name"] == "Sala editada"
    assert data["capacity"] == 12
    assert data["location"] == "Segundo andar"
    assert data["number"] == (None if number == "omitted" else number)
    assert data["is_active"] is is_active
    assert datetime.fromisoformat(data["created_at"]) == created_at
    assert datetime.fromisoformat(data["updated_at"]) > updated_at
    with Session(connection) as session:
        room = session.get(Room, existing_room)
        assert room.name == data["name"]
        assert room.number == data["number"]
        assert room.capacity == 12
        assert room.location == data["location"]
        assert room.is_active is is_active
        assert session.scalar(select(func.count()).select_from(Room)) == 1


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_edit_room_requires_authentication(room_client, existing_room, room_payload, headers):
    response = room_client.put(f"/rooms/{existing_room}", json=room_payload, headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_regular_user_cannot_edit_room(room_client, database, existing_room, room_payload):
    assert room_client.post(
        "/auth/register",
        json={"name": "João Silva", "email": "joao@example.com", "password": "Example123!"},
    ).status_code == 201
    response = room_client.put(
        f"/rooms/{existing_room}",
        json={**room_payload, "name": "Alteração indevida"},
        headers=login_headers(room_client),
    )

    assert response.status_code == 403
    connection, _ = database
    with Session(connection) as session:
        assert session.get(Room, existing_room).name == room_payload["name"]


def test_edit_room_returns_not_found(room_client, admin_headers, room_payload):
    response = room_client.put("/rooms/123", json=room_payload, headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Sala não encontrada."}


@pytest.mark.parametrize("room_id", ["0", "-1", "2147483648", "invalid"])
def test_edit_room_rejects_invalid_id(room_client, admin_headers, room_payload, room_id):
    response = room_client.put(f"/rooms/{room_id}", json=room_payload, headers=admin_headers)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field,value",
    [("capacity", 0), ("name", "  "), ("location", None), ("is_active", False)],
)
def test_edit_room_rejects_invalid_input_without_changes(
    room_client, database, admin_headers, existing_room, room_payload, field, value
):
    payload = {**room_payload, field: value}
    response = room_client.put(f"/rooms/{existing_room}", json=payload, headers=admin_headers)

    assert response.status_code == 422
    connection, _ = database
    with Session(connection) as session:
        room = session.get(Room, existing_room)
        assert room.name == room_payload["name"]
        assert room.capacity == room_payload["capacity"]
        assert room.location == room_payload["location"]
        assert room.number == "001"
        assert room.is_active is True


def test_edit_room_requires_complete_payload(room_client, admin_headers, existing_room):
    response = room_client.put(
        f"/rooms/{existing_room}", json={"name": "Outro nome"}, headers=admin_headers
    )

    assert response.status_code == 422
    assert {tuple(error["loc"]) for error in response.json()["detail"]} == {
        ("body", "capacity"), ("body", "location"),
    }


def test_edit_room_openapi_documents_contract():
    operation = app.openapi()["paths"]["/rooms/{room_id}"]["put"]

    assert {"200", "401", "403", "404", "422"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]
    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema == {"$ref": "#/components/schemas/RoomResponse"}


def test_admin_can_deactivate_room(room_client, database, admin_headers, existing_room):
    before = next(
        room for room in room_client.get("/rooms", headers=admin_headers).json()
        if room["id"] == existing_room
    )

    response = room_client.patch(f"/rooms/{existing_room}/deactivate", headers=admin_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is False
    assert datetime.fromisoformat(data["updated_at"]) > datetime.fromisoformat(before["updated_at"])
    assert {key: value for key, value in data.items() if key not in {"is_active", "updated_at"}} == {
        key: value for key, value in before.items() if key not in {"is_active", "updated_at"}
    }
    connection, _ = database
    with Session(connection) as session:
        assert session.get(Room, existing_room).is_active is False
        assert session.scalar(select(func.count()).select_from(Room)) == 1
    assert room_client.get("/rooms", headers=admin_headers).json() == [data]

    repeated = room_client.patch(f"/rooms/{existing_room}/deactivate", headers=admin_headers)
    assert repeated.status_code == 200
    assert repeated.json() == data


@pytest.mark.parametrize("reservation_status", ["active", "cancelled"])
def test_deactivation_preserves_existing_reservations(
    room_client, database, admin_headers, existing_room, reservation_status
):
    connection, _ = database
    with Session(connection) as session:
        owner = User(name="Usuário", email="owner@example.com", password_hash="test-only-placeholder")
        session.add(owner)
        session.flush()
        start_at = datetime(2030, 1, 2, 12, tzinfo=timezone.utc)
        session.add(Reservation(
            room_id=existing_room,
            user_id=owner.id,
            start_at=start_at,
            end_at=start_at + timedelta(hours=1),
            status=reservation_status,
            cancelled_at=start_at - timedelta(days=1) if reservation_status == "cancelled" else None,
            cancelled_by=owner.id if reservation_status == "cancelled" else None,
        ))
        session.commit()
        before = list(session.execute(select(Reservation.__table__)).mappings().all())

    for _ in range(2):
        response = room_client.patch(f"/rooms/{existing_room}/deactivate", headers=admin_headers)
        assert response.status_code == 200
        assert response.json()["is_active"] is False

    with Session(connection) as session:
        after = list(session.execute(select(Reservation.__table__)).mappings().all())
        assert len(after) == 1
        assert after == before


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_deactivate_room_requires_authentication(room_client, database, existing_room, headers):
    response = room_client.patch(f"/rooms/{existing_room}/deactivate", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    connection, _ = database
    with Session(connection) as session:
        assert session.get(Room, existing_room).is_active is True


def test_regular_user_cannot_deactivate_room(room_client, database, existing_room):
    assert room_client.post(
        "/auth/register",
        json={"name": "João Silva", "email": "joao@example.com", "password": "Example123!"},
    ).status_code == 201

    response = room_client.patch(
        f"/rooms/{existing_room}/deactivate", headers=login_headers(room_client)
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Acesso restrito a administradores."}
    connection, _ = database
    with Session(connection) as session:
        assert session.get(Room, existing_room).is_active is True


def test_deactivate_room_returns_not_found(room_client, admin_headers):
    response = room_client.patch("/rooms/123/deactivate", headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Sala não encontrada."}


@pytest.mark.parametrize("room_id", ["0", "-1", "2147483648", "invalid"])
def test_deactivate_room_rejects_invalid_id(room_client, admin_headers, room_id):
    response = room_client.patch(f"/rooms/{room_id}/deactivate", headers=admin_headers)

    assert response.status_code == 422


def test_deactivate_room_openapi_documents_contract():
    operation = app.openapi()["paths"]["/rooms/{room_id}/deactivate"]["patch"]

    assert {"200", "401", "403", "404", "422"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]
    assert "requestBody" not in operation
    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema == {"$ref": "#/components/schemas/RoomResponse"}

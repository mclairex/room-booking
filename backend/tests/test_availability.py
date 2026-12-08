from datetime import datetime, timedelta

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Reservation, Room, User
from app.services.availability import calculate_free_intervals


def local(hour, minute=0, day=2):
    return datetime(2030, 1, day, hour, minute, tzinfo=settings.business_timezone)


def pairs(intervals):
    return [(item.start_at, item.end_at) for item in intervals]


@pytest.mark.parametrize("occupied,expected", [
    ([], [(local(7), local(20))]),
    ([(local(9), local(10))], [(local(7), local(9)), (local(10), local(20))]),
    ([(local(7), local(9)), (local(18), local(20))], [(local(9), local(18))]),
    ([(local(9), local(10)), (local(10), local(11))], [(local(7), local(9)), (local(11), local(20))]),
    ([(local(12), local(13)), (local(9), local(10))],
     [(local(7), local(9)), (local(10), local(12)), (local(13), local(20))]),
    ([(local(7), local(20))], []),
    ([(local(6), local(8)), (local(19), local(21))], [(local(8), local(19))]),
    ([(local(5), local(7)), (local(20), local(22))], [(local(7), local(20))]),
    ([(local(9), local(11)), (local(10), local(12)), (local(10), local(11))],
     [(local(7), local(9)), (local(12), local(20))]),
    ([(local(7), local(9)), (local(9, 15), local(13)), (local(13), local(17)), (local(17), local(20))],
     [(local(9), local(9, 15))]),
])
def test_calculates_free_intervals(occupied, expected):
    assert pairs(calculate_free_intervals(local(7), local(20), occupied)) == expected


@pytest.fixture
def availability_context(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()
    with Session(connection) as session:
        users = [User(name="Usuário", email=f"u{i}@example.test", password_hash="test-only", role=role)
                 for i, role in enumerate(["user", "admin"])]
        rooms = [Room(name=f"Sala {i}", capacity=8, location="Térreo") for i in range(2)]
        session.add_all([*users, *rooms])
        session.commit()
        user_ids = [user.id for user in users]
        room_ids = [room.id for room in rooms]

    def override_get_db():
        with Session(connection) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, connection, user_ids, room_ids
    finally:
        del app.dependency_overrides[get_db]


def headers(user_id):
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


def add_reservation(session, user_id, room_id, start, end, cancelled=False):
    session.add(Reservation(
        room_id=room_id, user_id=user_id, start_at=start, end_at=end,
        status="cancelled" if cancelled else "active",
        cancelled_at=start - timedelta(days=1) if cancelled else None,
        cancelled_by=user_id if cancelled else None,
    ))


def get_availability(client, user_id, room_id, **params):
    return client.get(
        f"/rooms/{room_id}/availability", params={"date": "2030-01-02", **params},
        headers=headers(user_id),
    )


def json_pairs(response):
    return [(datetime.fromisoformat(item["start_at"]), datetime.fromisoformat(item["end_at"]))
            for item in response.json()["free_intervals"]]


@pytest.mark.parametrize("user_index", [0, 1])
def test_both_roles_can_consult_empty_day(availability_context, user_index):
    client, _, users, rooms = availability_context
    response = get_availability(client, users[user_index], rooms[0])
    assert response.status_code == 200
    result = response.json()
    assert set(result) == {"room_id", "date", "timezone", "is_active", "free_intervals"}
    assert result["room_id"] == rooms[0]
    assert result["date"] == "2030-01-02"
    assert result["timezone"] == "America/Fortaleza"
    assert result["is_active"] is True
    assert json_pairs(response) == [(local(7), local(20))]
    assert result["free_intervals"] == [{"start_at": "2030-01-02T10:00:00Z", "end_at": "2030-01-02T23:00:00Z"}]


def test_only_active_reservations_of_selected_room_and_day_block(availability_context):
    client, connection, users, rooms = availability_context
    with Session(connection) as session:
        # A ocupação de outro usuário bloqueia horários sem expor seus dados.
        add_reservation(session, users[1], rooms[0], local(9), local(10))
        add_reservation(session, users[1], rooms[0], local(10), local(11))
        add_reservation(session, users[0], rooms[0], local(12), local(13), cancelled=True)
        add_reservation(session, users[1], rooms[1], local(14), local(15))
        add_reservation(session, users[1], rooms[0], local(14, day=1), local(15, day=1))
        add_reservation(session, users[1], rooms[0], local(14, day=3), local(15, day=3))
        session.commit()
    response = get_availability(client, users[0], rooms[0])
    assert response.status_code == 200
    assert json_pairs(response) == [(local(7), local(9)), (local(11), local(20))]
    assert all(set(item) == {"start_at", "end_at"} for item in response.json()["free_intervals"])


def test_full_day_and_inactive_room_have_no_free_intervals(availability_context):
    client, connection, users, rooms = availability_context
    with Session(connection) as session:
        for start, end in [(7, 11), (11, 15), (15, 19), (19, 20)]:
            add_reservation(session, users[0], rooms[0], local(start), local(end))
        session.get(Room, rooms[1]).is_active = False
        session.commit()
    full = get_availability(client, users[0], rooms[0])
    inactive = get_availability(client, users[0], rooms[1])
    assert full.status_code == inactive.status_code == 200
    assert full.json()["free_intervals"] == inactive.json()["free_intervals"] == []
    assert full.json()["is_active"] is True
    assert inactive.json()["is_active"] is False


def test_inactive_room_preserves_existing_reservations(availability_context):
    client, connection, users, rooms = availability_context
    with Session(connection) as session:
        add_reservation(session, users[0], rooms[0], local(9), local(10))
        session.get(Room, rooms[0]).is_active = False
        session.commit()
        before = list(session.execute(select(Reservation.__table__)).mappings().all())
    assert get_availability(client, users[0], rooms[0]).json()["free_intervals"] == []
    with Session(connection) as session:
        assert list(session.execute(select(Reservation.__table__)).mappings().all()) == before


def test_clips_imported_reservations_to_business_hours(availability_context):
    client, connection, users, rooms = availability_context
    with Session(connection) as session:
        # Dados diretos fora do contrato de criação exercitam o recorte defensivo.
        add_reservation(session, users[0], rooms[0], local(6), local(8))
        add_reservation(session, users[0], rooms[0], local(19), local(21))
        session.commit()
    assert json_pairs(get_availability(client, users[0], rooms[0])) == [(local(8), local(19))]


def test_short_free_gaps_are_not_hidden(availability_context):
    client, connection, users, rooms = availability_context
    with Session(connection) as session:
        for start, end in [(local(7), local(9)), (local(9, 15), local(13)),
                           (local(13), local(17)), (local(17), local(20))]:
            add_reservation(session, users[0], rooms[0], start, end)
        session.commit()
    assert json_pairs(get_availability(client, users[0], rooms[0])) == [(local(9), local(9, 15))]


@pytest.mark.parametrize("day", ["2020-01-01", "9999-12-31", "0001-01-01"])
def test_calendar_consultation_does_not_apply_creation_deadlines(availability_context, day):
    client, _, users, rooms = availability_context
    response = get_availability(client, users[0], rooms[0], date=day)
    assert response.status_code == 200
    assert response.json()["date"] == day
    assert len(response.json()["free_intervals"]) == 1


@pytest.mark.parametrize("params", [
    {}, {"date": "2030-02-30"}, {"date": "02/01/2030"}, {"date": "0"},
    {"date": "2030-01-02T00:00:00Z"}, {"date": "2030-01-02", "unexpected": "value"},
])
def test_rejects_invalid_or_missing_date(availability_context, params):
    client, _, users, rooms = availability_context
    response = client.get(f"/rooms/{rooms[0]}/availability", params=params, headers=headers(users[0]))
    assert response.status_code == 422
    if params.get("date") == "02/01/2030":
        assert response.json()["detail"][0]["msg"] == (
            "Informe uma data válida no formato AAAA-MM-DD. Exemplo: 2030-01-02."
        )


@pytest.mark.parametrize("room_id,status_code", [(2147483647, 404), (0, 422), (-1, 422), (2147483648, 422), ("invalid", 422)])
def test_missing_room_and_invalid_ids(availability_context, room_id, status_code):
    client, _, users, _ = availability_context
    response = get_availability(client, users[0], room_id)
    assert response.status_code == status_code
    if status_code == 404:
        assert response.json() == {"detail": "Sala não encontrada."}


@pytest.mark.parametrize("auth", [{}, {"Authorization": "Bearer invalid"}])
def test_requires_authentication(availability_context, auth):
    client, _, _, rooms = availability_context
    response = client.get(f"/rooms/{rooms[0]}/availability", params={"date": "2030-01-02"}, headers=auth)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_concurrent_change_does_not_mix_room_status_and_occupancy_snapshots(availability_context):
    client, connection, users, rooms = availability_context
    schema = connection.scalar(text("SELECT current_schema()"))
    connection.commit()
    writer_engine = create_engine(
        connection.engine.url,
        connect_args={"options": f"-c search_path={schema} -c timezone=America/Fortaleza"},
    )
    changed = []

    def change_after_snapshot(connection, cursor, statement, parameters, context, executemany):
        if "FROM rooms" not in statement or changed:
            return
        changed.append(True)
        with writer_engine.begin() as writer:
            writer.execute(Reservation.__table__.insert().values(
                room_id=rooms[0], user_id=users[0], start_at=local(9), end_at=local(10),
            ))
            writer.execute(Room.__table__.update().where(Room.id == rooms[0]).values(is_active=False))

    event.listen(connection, "after_cursor_execute", change_after_snapshot)
    try:
        response = get_availability(client, users[0], rooms[0])
    finally:
        event.remove(connection, "after_cursor_execute", change_after_snapshot)
        writer_engine.dispose()
    assert response.status_code == 200
    assert changed == [True]
    assert response.json()["is_active"] is True
    assert json_pairs(response) == [(local(7), local(20))]
    # A consulta em andamento mantém o snapshot antigo completo; a próxima vê o novo.
    next_response = get_availability(client, users[0], rooms[0])
    assert next_response.json()["is_active"] is False
    assert next_response.json()["free_intervals"] == []


def test_availability_reflects_committed_creation_cancellation_and_deactivation(availability_context):
    client, _, users, rooms = availability_context
    assert json_pairs(get_availability(client, users[0], rooms[0])) == [(local(7), local(20))]
    created = client.post(
        "/reservations", headers=headers(users[0]), json={
            "room_id": rooms[0], "start_at": local(9).isoformat(), "end_at": local(10).isoformat(),
        },
    )
    assert created.status_code == 201
    assert json_pairs(get_availability(client, users[0], rooms[0])) == [
        (local(7), local(9)), (local(10), local(20)),
    ]
    assert client.patch(
        f"/reservations/{created.json()['id']}/cancel", headers=headers(users[0])
    ).status_code == 200
    assert json_pairs(get_availability(client, users[0], rooms[0])) == [(local(7), local(20))]
    assert client.patch(f"/rooms/{rooms[0]}/deactivate", headers=headers(users[1])).status_code == 200
    response = get_availability(client, users[0], rooms[0])
    assert response.json()["is_active"] is False
    assert response.json()["free_intervals"] == []


def test_openapi_documents_availability_contract():
    operation = app.openapi()["paths"]["/rooms/{room_id}/availability"]["get"]
    assert {"200", "401", "404", "422"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]
    assert {parameter["name"] for parameter in operation["parameters"]} == {"room_id", "date"}
    assert operation["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/AvailabilityResponse"
    }

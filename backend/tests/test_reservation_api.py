from datetime import datetime, timedelta, timezone

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Reservation, Room, User
from app.schemas.reservation import ReservationCreate
from app.services.reservation import ReservationConflictError, create_reservation


@pytest.fixture
def reservation_context(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()
    with Session(connection) as session:
        users = [User(name="Usuário", email=f"u{i}@example.test", password_hash="test-only-hash",
                      role=role) for i, role in enumerate(["user", "admin"])]
        rooms = [Room(name=f"Sala {i}", capacity=4, location="Térreo") for i in range(3)]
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


def payload(room_id, day=1, hour=12):
    start = (datetime.now(timezone.utc) + timedelta(days=day)).replace(
        hour=hour, minute=0, second=0, microsecond=0
    )
    return {"room_id": room_id, "start_at": start.isoformat(),
            "end_at": (start + timedelta(hours=1)).isoformat()}


@pytest.mark.parametrize("user_index", [0, 1])
def test_authenticated_user_can_create_own_reservation(reservation_context, user_index):
    client, connection, users, rooms = reservation_context
    data = payload(rooms[0])
    response = client.post("/reservations", json=data, headers=headers(users[user_index]))
    assert response.status_code == 201
    result = response.json()
    assert set(result) == {"id", "room_id", "user_id", "start_at", "end_at", "status", "created_at"}
    assert result["user_id"] == users[user_index]
    assert result["room_id"] == rooms[0]
    assert result["status"] == "active"
    assert all(result[field].endswith("Z") for field in ("start_at", "end_at", "created_at"))
    with Session(connection) as session:
        row = session.get(Reservation, result["id"])
        assert row.start_at == datetime.fromisoformat(data["start_at"])
        assert row.user_id == users[user_index]


@pytest.mark.parametrize("auth", [{}, {"Authorization": "Bearer invalid"}])
def test_creation_requires_authentication(reservation_context, auth):
    client, connection, _, rooms = reservation_context
    response = client.post("/reservations", json=payload(rooms[0]), headers=auth)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    with Session(connection) as session:
        assert session.scalar(select(func.count()).select_from(Reservation)) == 0


@pytest.mark.parametrize("case,status_code", [
    ("missing", 404), ("inactive", 409), ("past", 422), ("owner", 422),
    ("duration", 422), ("hours", 422), ("naive", 422),
])
def test_creation_rejects_invalid_request_without_writes(reservation_context, case, status_code):
    client, connection, users, rooms = reservation_context
    data = payload(rooms[0])
    if case == "missing":
        data["room_id"] = 2147483647
    elif case == "inactive":
        with Session(connection) as session:
            session.get(Room, rooms[0]).is_active = False
            session.commit()
    elif case == "past":
        data = payload(rooms[0], day=-1)
    elif case == "owner":
        data["user_id"] = users[1]
    elif case == "duration":
        data["end_at"] = data["start_at"]
    elif case == "hours":
        data = payload(rooms[0], hour=9)  # 06:00 no fuso do negócio.
    elif case == "naive":
        data["start_at"] = data["start_at"][:19]
    response = client.post("/reservations", json=data, headers=headers(users[0]))
    assert response.status_code == status_code
    with Session(connection) as session:
        assert session.scalar(select(func.count()).select_from(Reservation)) == 0


@pytest.mark.parametrize("user_index", [0, 1])
def test_future_reservation_limit_applies_to_all_roles(reservation_context, user_index):
    client, connection, users, rooms = reservation_context
    auth = headers(users[user_index])
    for day in range(1, 4):
        assert client.post("/reservations", json=payload(rooms[0], day), headers=auth).status_code == 201
    response = client.post("/reservations", json=payload(rooms[1], 4), headers=auth)
    assert response.status_code == 409
    assert "três" in response.json()["detail"]
    with Session(connection) as session:
        assert session.scalar(select(func.count()).select_from(Reservation)) == 3


def test_overlap_conflicts_but_adjacent_and_other_rooms_are_allowed(reservation_context):
    client, _, users, rooms = reservation_context
    data = payload(rooms[0])
    assert client.post("/reservations", json=data, headers=headers(users[0])).status_code == 201
    assert client.post("/reservations", json=data, headers=headers(users[1])).status_code == 409
    adjacent = {**data, "start_at": data["end_at"],
                "end_at": (datetime.fromisoformat(data["end_at"]) + timedelta(hours=1)).isoformat()}
    assert client.post("/reservations", json=adjacent, headers=headers(users[1])).status_code == 201
    assert client.post("/reservations", json={**data, "room_id": rooms[1]},
                       headers=headers(users[1])).status_code == 201


def test_cancelled_past_and_ongoing_reservations_do_not_consume_future_limit(reservation_context):
    client, connection, users, rooms = reservation_context
    now = datetime.now(timezone.utc)
    data = payload(rooms[0])
    with Session(connection) as session:
        for start, state in [(now - timedelta(days=1), "active"),
                             (now - timedelta(minutes=30), "active"),
                             (datetime.fromisoformat(data["start_at"]), "cancelled")]:
            session.add(Reservation(
                user_id=users[0], room_id=rooms[0], start_at=start,
                end_at=start + timedelta(hours=1), status=state,
                cancelled_at=now if state == "cancelled" else None,
                cancelled_by=users[0] if state == "cancelled" else None,
            ))
        session.commit()
    for day in range(1, 4):
        assert client.post("/reservations", json=payload(rooms[0], day),
                           headers=headers(users[0])).status_code == 201


def test_conflict_rolls_back_and_session_can_be_reused(reservation_context):
    _, connection, users, rooms = reservation_context
    data = ReservationCreate(**payload(rooms[0]))
    with Session(connection) as session:
        create_reservation(session, users[0], data)
        with pytest.raises(ReservationConflictError):
            create_reservation(session, users[1], data)
        assert session.in_transaction() is False
        created = create_reservation(session, users[1], ReservationCreate(**payload(rooms[1])))
        assert created.room_id == rooms[1]


def test_openapi_documents_reservation_contract():
    operation = app.openapi()["paths"]["/reservations"]["post"]
    assert {"201", "401", "404", "409", "422", "503"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]


def test_unrelated_integrity_error_is_not_reported_as_overlap(reservation_context):
    _, connection, users, rooms = reservation_context
    with Session(connection) as session:
        session.add(Room(name="Inválida", capacity=0, location="Térreo"))
        with pytest.raises(IntegrityError) as error:
            create_reservation(session, users[0], ReservationCreate(**payload(rooms[0])))
        assert error.value.orig.diag.constraint_name == "ck_rooms_capacity_positive"
        assert session.in_transaction() is False
        assert create_reservation(session, users[0], ReservationCreate(**payload(rooms[0]))).id


@pytest.mark.parametrize("invalid_value,expected_message", [
    ("amanhã de manhã", "Informe uma data e um horário válidos. Exemplo: 2030-01-02T09:00:00-03:00."),
    ("2030-01-02T09:00:00", "Inclua o fuso horário na data informada. Exemplo: 2030-01-02T09:00:00-03:00."),
    (None, "Informe uma data e um horário válidos. Exemplo: 2030-01-02T09:00:00-03:00."),
])
def test_date_validation_returns_clear_portuguese_message(
    reservation_context, invalid_value, expected_message
):
    client, _, users, rooms = reservation_context
    response = client.post(
        "/reservations", json={**payload(rooms[0]), "start_at": invalid_value},
        headers=headers(users[0]),
    )
    assert response.status_code == 422
    error = next(item for item in response.json()["detail"] if item["loc"] == ["body", "start_at"])
    assert error["msg"] == expected_message


@pytest.fixture
def listed_reservations(reservation_context):
    _, connection, users, rooms = reservation_context
    instant = datetime(2030, 1, 2, 12, tzinfo=timezone.utc)
    with Session(connection) as session:
        rows = [
            Reservation(id=50, user_id=users[0], room_id=rooms[0], start_at=instant,
                        end_at=instant + timedelta(hours=1)),
            Reservation(id=20, user_id=users[0], room_id=rooms[1], start_at=instant,
                        end_at=instant + timedelta(hours=1)),
            Reservation(id=30, user_id=users[1], room_id=rooms[2],
                        start_at=instant + timedelta(days=1), end_at=instant + timedelta(days=1, hours=1)),
            Reservation(id=40, user_id=users[0], room_id=rooms[0],
                        start_at=instant - timedelta(days=1), end_at=instant - timedelta(days=1) + timedelta(hours=1),
                        status="cancelled", cancelled_at=instant - timedelta(days=2), cancelled_by=users[0]),
            Reservation(id=60, user_id=users[1], room_id=rooms[1],
                        start_at=instant - timedelta(days=3650), end_at=instant - timedelta(days=3650) + timedelta(hours=1)),
        ]
        session.add_all(rows)
        session.commit()


@pytest.mark.parametrize("user_index,expected_ids", [(0, [40, 20, 50]), (1, [60, 40, 20, 50, 30])])
def test_list_scope_order_and_total(reservation_context, listed_reservations, user_index, expected_ids):
    client, _, users, _ = reservation_context
    response = client.get("/reservations", headers=headers(users[user_index]))
    assert response.status_code == 200
    result = response.json()
    assert set(result) == {"items", "total", "page", "page_size"}
    assert result["total"] == len(expected_ids)
    assert result["page"] == 1
    assert result["page_size"] == 20
    assert [item["id"] for item in result["items"]] == expected_ids
    assert all(item["start_at"].endswith("Z") for item in result["items"])
    if user_index == 0:
        assert all(item["user_id"] == users[0] for item in result["items"])


@pytest.mark.parametrize("page,expected_ids", [(1, [40, 20]), (2, [50]), (3, [])])
def test_pagination_applies_after_visibility_scope(
    reservation_context, listed_reservations, page, expected_ids
):
    client, _, users, _ = reservation_context
    response = client.get(
        "/reservations", params={"page": page, "page_size": 2}, headers=headers(users[0])
    )
    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert response.json()["page"] == page
    assert response.json()["page_size"] == 2
    assert [row["id"] for row in response.json()["items"]] == expected_ids


@pytest.mark.parametrize("user_index", [0, 1])
def test_empty_list_has_pagination_metadata(reservation_context, user_index):
    client, _, users, _ = reservation_context
    response = client.get("/reservations", headers=headers(users[user_index]))
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 20}


@pytest.mark.parametrize("filter_name,expected_ids", [
    ("room_id", [40, 50]), ("user_id", [40, 20, 50]),
    ("date_from", [20, 50, 30]), ("date_to", [60, 40, 20, 50]),
    ("combined", [50]), ("missing", []),
])
def test_admin_filters_are_applied_to_items_and_total(
    reservation_context, listed_reservations, filter_name, expected_ids
):
    client, _, users, rooms = reservation_context
    cases = {
        "room_id": {"room_id": rooms[0]}, "user_id": {"user_id": users[0]},
        "date_from": {"date_from": "2030-01-02"}, "date_to": {"date_to": "2030-01-02"},
        "combined": {"room_id": rooms[0], "user_id": users[0],
                     "date_from": "2030-01-02", "date_to": "2030-01-02"},
        "missing": {"room_id": 2147483647},
    }
    response = client.get("/reservations", params=cases[filter_name], headers=headers(users[1]))
    assert response.status_code == 200
    assert response.json()["total"] == len(expected_ids)
    assert [item["id"] for item in response.json()["items"]] == expected_ids


@pytest.mark.parametrize("filter_name", ["room_id", "user_id", "date_from", "date_to"])
def test_regular_user_cannot_use_admin_filters(reservation_context, listed_reservations, filter_name):
    client, _, users, rooms = reservation_context
    values = {"room_id": rooms[0], "user_id": users[1], "date_from": "2030-01-02", "date_to": "2030-01-02"}
    response = client.get(
        "/reservations", params={filter_name: values[filter_name]}, headers=headers(users[0])
    )
    assert response.status_code == 403
    assert "items" not in response.json()


@pytest.mark.parametrize("params", [
    {"page": 0}, {"page": "invalid"}, {"page": 2147483648},
    {"page_size": 0}, {"page_size": 101}, {"room_id": 0}, {"user_id": -1},
    {"date_from": "2030-02-30"}, {"date_to": "2030-01-02T12:00:00Z"},
    {"date_from": "0"}, {"date_to": "9999-12-31"},
    {"date_from": "2030-01-03", "date_to": "2030-01-02"}, {"unexpected": "value"},
])
def test_list_rejects_invalid_parameters(reservation_context, params):
    client, _, users, _ = reservation_context
    response = client.get("/reservations", params=params, headers=headers(users[1]))
    assert response.status_code == 422


@pytest.mark.parametrize("auth", [{}, {"Authorization": "Bearer invalid"}])
def test_list_requires_authentication(reservation_context, auth):
    client, _, _, _ = reservation_context
    response = client.get("/reservations", headers=auth)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_date_filters_cover_local_day_and_overlapping_intervals(reservation_context):
    client, connection, users, rooms = reservation_context
    # Dados diretos que atravessam a meia-noite exercitam a semântica da consulta.
    # O cadastro HTTP continua restrito ao horário de funcionamento.
    midnight = datetime(2030, 1, 2, 3, tzinfo=timezone.utc)
    with Session(connection) as session:
        for row_id, start, end in [
            (10, midnight - timedelta(hours=1), midnight),
            (20, midnight - timedelta(minutes=30), midnight + timedelta(minutes=30)),
            (30, midnight + timedelta(days=1) - timedelta(minutes=30), midnight + timedelta(days=1, minutes=30)),
            (40, midnight + timedelta(days=1), midnight + timedelta(days=1, hours=1)),
        ]:
            session.add(Reservation(
                id=row_id, user_id=users[0], room_id=rooms[0], start_at=start, end_at=end,
                status="cancelled", cancelled_at=midnight - timedelta(days=1), cancelled_by=users[0],
            ))
        session.commit()
    response = client.get(
        "/reservations", params={"date_from": "2030-01-02", "date_to": "2030-01-02"},
        headers=headers(users[1]),
    )
    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert [item["id"] for item in response.json()["items"]] == [20, 30]


def test_list_openapi_documents_query_and_page_schema():
    operation = app.openapi()["paths"]["/reservations"]["get"]
    assert {"200", "401", "403", "422"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]
    assert {param["name"] for param in operation["parameters"]} == {
        "page", "page_size", "room_id", "user_id", "date_from", "date_to"
    }
    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema == {"$ref": "#/components/schemas/ReservationPage"}


def test_list_uses_current_role_after_admin_is_demoted(reservation_context, listed_reservations):
    client, connection, users, rooms = reservation_context
    auth = headers(users[1])
    assert client.get("/reservations", headers=auth).json()["total"] == 5
    with Session(connection) as session:
        session.get(User, users[1]).role = "user"
        session.commit()

    response = client.get("/reservations", headers=auth)
    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert all(item["user_id"] == users[1] for item in response.json()["items"])
    assert client.get("/reservations", params={"room_id": rooms[0]}, headers=auth).status_code == 403


@pytest.fixture
def cancellable_reservation(reservation_context):
    _, connection, users, rooms = reservation_context
    with Session(connection) as session:
        row = Reservation(
            user_id=users[0], **ReservationCreate(**payload(rooms[0])).model_dump()
        )
        session.add(row)
        session.commit()
        return row.id


@pytest.mark.parametrize("actor_index", [0, 1])
def test_owner_or_admin_can_cancel_and_preserve_history(
    reservation_context, cancellable_reservation, actor_index
):
    client, connection, users, _ = reservation_context
    with Session(connection) as session:
        row = session.get(Reservation, cancellable_reservation)
        before = {key: getattr(row, key) for key in ("id", "user_id", "room_id", "start_at", "end_at", "created_at")}
        earliest = session.scalar(select(func.clock_timestamp()))

    response = client.patch(
        f"/reservations/{cancellable_reservation}/cancel", headers=headers(users[actor_index])
    )

    assert response.status_code == 200
    result = response.json()
    assert set(result) == {*before, "status", "cancelled_at", "cancelled_by"}
    assert result["status"] == "cancelled"
    assert result["cancelled_by"] == users[actor_index]
    assert result["cancelled_at"].endswith("Z")
    with Session(connection) as session:
        row = session.get(Reservation, cancellable_reservation)
        assert row.status == "cancelled"
        assert row.cancelled_by == users[actor_index]
        assert earliest <= row.cancelled_at <= session.scalar(select(func.clock_timestamp()))
        assert all(getattr(row, key) == value for key, value in before.items())
        assert session.scalar(select(func.count()).select_from(Reservation)) == 1

    # Outra pessoa autorizada não substitui o responsável ou o instante originais.
    repeated = client.patch(
        f"/reservations/{cancellable_reservation}/cancel", headers=headers(users[1 - actor_index])
    )
    assert repeated.status_code == 200
    assert repeated.json() == result
    own_list = client.get("/reservations", headers=headers(users[0])).json()
    assert own_list["items"][0]["status"] == "cancelled"


@pytest.mark.parametrize("actor_index", [0, 1])
@pytest.mark.parametrize("minutes", [59, 0, -60])
def test_cancellation_deadline_applies_to_owner_and_admin(
    reservation_context, cancellable_reservation, actor_index, minutes
):
    client, connection, users, _ = reservation_context
    with Session(connection) as session:
        row = session.get(Reservation, cancellable_reservation)
        row.start_at = session.scalar(select(func.clock_timestamp())) + timedelta(minutes=minutes)
        row.end_at = row.start_at + timedelta(hours=1)
        session.commit()
    response = client.patch(
        f"/reservations/{cancellable_reservation}/cancel", headers=headers(users[actor_index])
    )
    assert response.status_code == 409
    assert "uma hora" in response.json()["detail"]
    with Session(connection) as session:
        row = session.get(Reservation, cancellable_reservation)
        assert row.status == "active"
        assert row.cancelled_at is None
        assert row.cancelled_by is None


def test_user_cannot_cancel_another_users_reservation_even_if_already_cancelled(
    reservation_context, cancellable_reservation
):
    client, connection, users, _ = reservation_context
    with Session(connection) as session:
        session.get(User, users[1]).role = "user"
        session.commit()
    auth = headers(users[1])
    assert client.patch(f"/reservations/{cancellable_reservation}/cancel", headers=auth).status_code == 403
    assert client.patch(f"/reservations/{cancellable_reservation}/cancel", headers=headers(users[0])).status_code == 200
    assert client.patch(f"/reservations/{cancellable_reservation}/cancel", headers=auth).status_code == 403


@pytest.mark.parametrize("auth", [{}, {"Authorization": "Bearer invalid"}])
def test_cancellation_requires_authentication(reservation_context, cancellable_reservation, auth):
    client, connection, _, _ = reservation_context
    response = client.patch(f"/reservations/{cancellable_reservation}/cancel", headers=auth)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    with Session(connection) as session:
        assert session.get(Reservation, cancellable_reservation).status == "active"


@pytest.mark.parametrize("reservation_id,code", [(123, 404), (0, 422), (-1, 422), (2147483648, 422), ("invalid", 422)])
def test_cancellation_rejects_missing_or_invalid_id(reservation_context, reservation_id, code):
    client, _, users, _ = reservation_context
    assert client.patch(f"/reservations/{reservation_id}/cancel", headers=headers(users[0])).status_code == code


def test_inactive_room_does_not_prevent_cancellation(reservation_context, cancellable_reservation):
    client, connection, users, rooms = reservation_context
    with Session(connection) as session:
        session.get(Room, rooms[0]).is_active = False
        session.commit()
    assert client.patch(f"/reservations/{cancellable_reservation}/cancel", headers=headers(users[0])).status_code == 200


def test_repeated_cancellation_after_start_preserves_original_audit(reservation_context, cancellable_reservation):
    client, connection, users, _ = reservation_context
    with Session(connection) as session:
        row = session.get(Reservation, cancellable_reservation)
        row.start_at = datetime.now(timezone.utc) - timedelta(hours=1)
        row.end_at = row.start_at + timedelta(hours=1)
        row.status = "cancelled"
        row.cancelled_at = row.start_at - timedelta(hours=2)
        row.cancelled_by = users[1]
        session.commit()
        original_time = row.cancelled_at
    response = client.patch(f"/reservations/{cancellable_reservation}/cancel", headers=headers(users[0]))
    assert response.status_code == 200
    assert response.json()["cancelled_by"] == users[1]
    assert datetime.fromisoformat(response.json()["cancelled_at"]) == original_time


def test_cancellation_releases_quota_and_interval(reservation_context):
    client, _, users, rooms = reservation_context
    auth = headers(users[0])
    first = client.post("/reservations", json=payload(rooms[0], 1), headers=auth).json()
    for day in (2, 3):
        assert client.post("/reservations", json=payload(rooms[0], day), headers=auth).status_code == 201
    assert client.patch(f"/reservations/{first['id']}/cancel", headers=auth).status_code == 200
    replacement = client.post("/reservations", json=payload(rooms[0], 1), headers=auth)
    assert replacement.status_code == 201
    assert replacement.json()["id"] != first["id"]
    assert client.get("/reservations", headers=auth).json()["total"] == 4


def test_cancellation_openapi_documents_contract():
    operation = app.openapi()["paths"]["/reservations/{reservation_id}/cancel"]["patch"]
    assert {"200", "401", "403", "404", "409", "422", "503"} <= set(operation["responses"])
    assert operation["security"] == [{"HTTPBearer": []}]
    assert "requestBody" not in operation
    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema == {"$ref": "#/components/schemas/ReservationCancellationResponse"}

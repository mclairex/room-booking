from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.reservation import ReservationCreate, ReservationResponse


def payload(**changes):
    return {
        "room_id": 1, "start_at": "2030-01-02T09:00:00-03:00",
        "end_at": "2030-01-02T10:00:00-03:00", **changes,
    }


@pytest.mark.parametrize("changes", [
    {"room_id": 0}, {"room_id": True}, {"room_id": "1"}, {"room_id": 2147483648},
    {"start_at": "2030-01-02T09:00:00"}, {"end_at": "2030-01-02"},
    {"start_at": 1893585600}, {"start_at": "1893585600"},
    {"end_at": None}, {"user_id": 2}, {"status": "active"},
    {"end_at": "2030-01-02T09:29:59-03:00"},
    {"end_at": "2030-01-02T13:00:01-03:00"},
    {"end_at": "2030-01-02T09:00:00-03:00"},
    {"end_at": "2030-01-02T08:00:00-03:00"},
    {"start_at": "2030-01-02T06:59:59-03:00"},
    {"start_at": "2030-01-02T19:00:00-03:00", "end_at": "2030-01-02T20:00:00.000001-03:00"},
    {"start_at": "2030-01-02T23:00:00-03:00", "end_at": "2030-01-03T01:00:00-03:00"},
])
def test_rejects_invalid_reservation(changes):
    with pytest.raises(ValidationError):
        ReservationCreate(**payload(**changes))


@pytest.mark.parametrize("start,end", [
    ("07:00:00", "07:30:00"), ("09:00:00", "13:00:00"), ("19:30:00", "20:00:00"),
])
def test_accepts_boundaries(start, end):
    data = ReservationCreate(**payload(
        start_at=f"2030-01-02T{start}-03:00", end_at=f"2030-01-02T{end}-03:00"
    ))
    assert data.start_at.utcoffset().total_seconds() == 0


def test_equivalent_offsets_are_compared_as_instants_and_business_day():
    first = ReservationCreate(**payload())
    second = ReservationCreate(**payload(
        start_at="2030-01-02T12:00:00Z", end_at="2030-01-02T14:00:00+01:00"
    ))
    assert first == second
    # A data do offset de entrada pode mudar; o calendário usado é o de Fortaleza.
    data = ReservationCreate(**payload(
        start_at="2030-01-02T23:30:00+04:00", end_at="2030-01-03T00:00:00+04:00"
    ))
    assert data.end_at.date() == datetime(2030, 1, 2).date()


def test_response_contains_only_public_fields_in_utc():
    instant = datetime(2030, 1, 2, 12, tzinfo=timezone.utc)
    result = ReservationResponse.model_validate({
        "id": 1, "room_id": 2, "user_id": 3, "start_at": instant,
        "end_at": instant, "status": "active", "created_at": instant,
        "password_hash": "must-not-be-exposed",
    }).model_dump(mode="json")
    assert set(result) == {"id", "room_id", "user_id", "start_at", "end_at", "status", "created_at"}
    assert result["created_at"].endswith("Z")

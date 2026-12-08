from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.models.room import Room
from app.schemas.room import RoomCreate, RoomResponse


@pytest.fixture
def valid_payload():
    return {
        "name": "Sala de reunião",
        "number": "001",
        "capacity": 8,
        "location": "Primeiro andar",
    }


def test_normalizes_text_and_preserves_room_number(valid_payload):
    valid_payload["name"] = "  Sala de reunião  "
    valid_payload["location"] = "  Primeiro andar  "

    room = RoomCreate.model_validate(valid_payload)

    assert room.name == "Sala de reunião"
    assert room.location == "Primeiro andar"
    assert room.number == "001"


@pytest.mark.parametrize("include_number", [True, False])
def test_room_number_is_optional(valid_payload, include_number):
    if include_number:
        valid_payload["number"] = None
    else:
        del valid_payload["number"]

    assert RoomCreate.model_validate(valid_payload).number is None


@pytest.mark.parametrize("field", ["name", "capacity", "location"])
def test_requires_room_fields(valid_payload, field):
    del valid_payload[field]

    with pytest.raises(ValidationError) as error:
        RoomCreate.model_validate(valid_payload)

    assert any(item["loc"] == (field,) for item in error.value.errors())


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", "   "),
        ("name", "a" * 151),
        ("name", None),
        ("location", ""),
        ("location", "   "),
        ("location", "a" * 256),
        ("location", None),
        ("number", "a" * 21),
        ("number", 101),
        ("capacity", 0),
        ("capacity", -1),
        ("capacity", 1.5),
        ("capacity", True),
        ("capacity", "8"),
        ("capacity", None),
        ("capacity", 2_147_483_648),
    ],
)
def test_rejects_invalid_room_fields(valid_payload, field, value):
    valid_payload[field] = value

    with pytest.raises(ValidationError) as error:
        RoomCreate.model_validate(valid_payload)

    assert any(item["loc"] == (field,) for item in error.value.errors())


@pytest.mark.parametrize("field,value", [("is_active", False), ("id", 42)])
def test_rejects_fields_managed_by_application(valid_payload, field, value):
    valid_payload[field] = value

    with pytest.raises(ValidationError) as error:
        RoomCreate.model_validate(valid_payload)

    assert any(
        item["loc"] == (field,) and item["type"] == "extra_forbidden"
        for item in error.value.errors()
    )


@pytest.mark.parametrize("capacity", [1, 2_147_483_647])
def test_accepts_field_boundaries(valid_payload, capacity):
    valid_payload.update(
        name="a" * 150,
        number="a" * 20,
        location="a" * 255,
        capacity=capacity,
    )

    room = RoomCreate.model_validate(valid_payload)

    assert room.model_dump() == valid_payload


def test_response_reads_room_model_attributes(valid_payload):
    now = datetime.now(UTC)
    room = Room(
        id=42,
        **valid_payload,
        is_active=True,
        created_at=now,
        updated_at=now,
    )

    response = RoomResponse.model_validate(room)

    assert response.model_dump() == {
        "id": 42,
        **valid_payload,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }

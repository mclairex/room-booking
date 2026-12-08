import pytest
from alembic import command
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.room import Room
from app.models.user import User
from app.schemas.room import RoomCreate
from app.services.room import create_room


@pytest.fixture
def room_database(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()
    return connection


@pytest.fixture
def room_data():
    return RoomCreate(
        name="Sala de reunião",
        number="001",
        capacity=8,
        location="Primeiro andar",
    )


@pytest.mark.parametrize("number", [None, "001"])
def test_create_room_persists_active_room(room_database, room_data, number):
    room_data.number = number
    with Session(room_database) as session:
        room = create_room(session, room_data)
        room_id = room.id
        assert room.is_active is True
        assert room.created_at.tzinfo is not None
        assert room.updated_at.tzinfo is not None

    with Session(room_database) as session:
        persisted = session.get(Room, room_id)
        assert persisted is not None
        assert persisted.name == room_data.name
        assert persisted.number == number
        assert persisted.capacity == room_data.capacity
        assert persisted.location == room_data.location
        assert persisted.is_active is True


def test_create_room_allows_repeated_room_number(room_database, room_data):
    with Session(room_database) as session:
        first = create_room(session, room_data)
        second = create_room(session, room_data)

        assert first.id != second.id
        assert first.number == second.number == "001"

    with Session(room_database) as session:
        assert session.scalar(select(func.count()).select_from(Room)) == 2


def test_create_room_works_after_authentication_query(room_database, room_data):
    with Session(room_database) as session:
        session.add(
            User(
                name="João Silva",
                email="joao@example.com",
                password_hash="test-only-placeholder",
                role="admin",
            )
        )
        session.commit()

        admin = session.scalar(select(User).where(User.email == "joao@example.com"))
        assert admin.role == "admin"
        assert session.in_transaction() is True

        room_id = create_room(session, room_data).id

    with Session(room_database) as session:
        assert session.get(Room, room_id) is not None


def test_create_room_rolls_back_database_failure_and_recovers(room_database, room_data):
    # Bypass the HTTP schema deliberately to exercise the database constraint.
    invalid_data = RoomCreate.model_construct(
        name="Sala inválida",
        number=None,
        capacity=0,
        location="Primeiro andar",
    )
    with Session(room_database) as session:
        with pytest.raises(IntegrityError) as error:
            create_room(session, invalid_data)

        assert error.value.orig.diag.constraint_name == "ck_rooms_capacity_positive"
        assert session.in_transaction() is False

        create_room(session, room_data)

    with Session(room_database) as session:
        rooms = session.scalars(select(Room)).all()
        assert len(rooms) == 1
        assert rooms[0].name == room_data.name

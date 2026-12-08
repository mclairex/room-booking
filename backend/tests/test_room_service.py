import pytest
from alembic import command
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.room import Room
from app.models.user import User
from app.schemas.room import RoomCreate
from app.services.room import RoomNotFoundError, create_room, deactivate_room, update_room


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


def test_update_room_rolls_back_database_failure_and_recovers(room_database, room_data):
    with Session(room_database) as session:
        room_id = create_room(session, room_data).id
        invalid_data = RoomCreate.model_construct(
            name="Nome inválido", number=None, capacity=0, location="Outro andar"
        )

        with pytest.raises(IntegrityError):
            update_room(session, room_id, invalid_data)

        assert session.in_transaction() is False
        persisted = session.get(Room, room_id)
        assert persisted.name == room_data.name
        assert persisted.capacity == room_data.capacity
        assert persisted.number == room_data.number
        assert persisted.location == room_data.location

        updated = update_room(session, room_id, RoomCreate(
            name="Sala editada", capacity=10, location="Segundo andar"
        ))
        assert updated.name == "Sala editada"
        assert updated.number is None

    with Session(room_database) as session:
        assert session.get(Room, room_id).capacity == 10


def test_update_room_does_not_create_missing_room(room_database, room_data):
    with Session(room_database) as session:
        with pytest.raises(RoomNotFoundError):
            update_room(session, 123, room_data)
        assert session.scalar(select(func.count()).select_from(Room)) == 0


def test_deactivate_room_rolls_back_database_failure_and_recovers(room_database, room_data):
    with Session(room_database) as session:
        room = create_room(session, room_data)
        room_id = room.id
        # Uma escrita pendente inválida força falha no commit da transação compartilhada.
        session.add(Room(name="Sala inválida", capacity=0, location="Térreo"))

        with pytest.raises(IntegrityError):
            deactivate_room(session, room_id)

        assert session.in_transaction() is False
        assert session.get(Room, room_id).is_active is True
        assert session.scalar(select(func.count()).select_from(Room)) == 1
        assert deactivate_room(session, room_id).is_active is False

    with Session(room_database) as session:
        assert session.get(Room, room_id).is_active is False


def test_deactivate_room_does_not_create_missing_room(room_database):
    with Session(room_database) as session:
        with pytest.raises(RoomNotFoundError):
            deactivate_room(session, 123)
        assert session.scalar(select(func.count()).select_from(Room)) == 0

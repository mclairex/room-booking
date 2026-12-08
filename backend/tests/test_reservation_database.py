from datetime import datetime, timedelta, timezone

import pytest
from alembic import command
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Reservation, Room, User


def seed(connection):
    with Session(connection) as session:
        user = User(name="Usuário", email="user@example.test", password_hash="test-only")
        rooms = [Room(name=f"Sala {i}", capacity=4, location="Térreo") for i in range(2)]
        session.add_all([user, *rooms])
        session.commit()
        return user.id, [room.id for room in rooms]


def reservation(user_id, room_id, **changes):
    start = datetime(2030, 1, 2, 12, tzinfo=timezone.utc)
    return Reservation(user_id=user_id, room_id=room_id, start_at=start,
                       end_at=start + timedelta(hours=1), **changes)


def test_constraint_blocks_direct_overlapping_writes_and_allows_other_cases(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()
    user_id, rooms = seed(connection)
    with Session(connection) as session:
        session.add(reservation(user_id, rooms[0]))
        session.commit()
        session.add(reservation(user_id, rooms[0]))
        with pytest.raises(IntegrityError) as error:
            session.commit()
        assert error.value.orig.diag.constraint_name == "ex_reservations_no_overlap"
        session.rollback()

        cancelled = reservation(
            user_id, rooms[0], status="cancelled",
            cancelled_at=datetime(2029, 1, 1, tzinfo=timezone.utc), cancelled_by=user_id,
        )
        adjacent = reservation(user_id, rooms[0])
        adjacent.start_at += timedelta(hours=1)
        adjacent.end_at += timedelta(hours=1)
        session.add_all([cancelled, adjacent, reservation(user_id, rooms[1])])
        session.commit()
        assert len(session.scalars(select(Reservation)).all()) == 4


def test_migration_downgrade_preserves_data_and_shared_extension(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()
    user_id, rooms = seed(connection)
    with Session(connection) as session:
        row = reservation(user_id, rooms[0])
        session.add(row)
        session.commit()
        row_id = row.id
    command.downgrade(config, "0002")
    connection.commit()
    assert connection.scalar(text("SELECT count(*) FROM pg_extension WHERE extname = 'btree_gist'")) == 1
    assert "ix_reservations_user_future" not in {
        index["name"] for index in inspect(connection).get_indexes("reservations")
    }
    assert connection.scalar(text("SELECT count(*) FROM pg_constraint WHERE conname = 'ex_reservations_no_overlap' AND conrelid = 'reservations'::regclass")) == 0
    connection.commit()
    command.upgrade(config, "head")
    connection.commit()
    with Session(connection) as session:
        assert session.get(Reservation, row_id).status == "active"


def test_migration_refuses_existing_overlaps_without_deleting_data(database):
    connection, config = database
    command.upgrade(config, "0002")
    connection.commit()
    user_id, rooms = seed(connection)
    with Session(connection) as session:
        session.add_all([reservation(user_id, rooms[0]), reservation(user_id, rooms[0])])
        session.commit()
    with pytest.raises(IntegrityError):
        command.upgrade(config, "head")
    connection.rollback()
    assert connection.scalar(text("SELECT version_num FROM alembic_version")) == "0002"
    assert connection.scalar(text("SELECT count(*) FROM reservations")) == 2

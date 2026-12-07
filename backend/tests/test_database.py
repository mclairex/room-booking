"""PostgreSQL integration checks; each test owns a temporary, isolated schema."""

import os
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Base, Reservation, Room, User


@pytest.fixture
def database():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run PostgreSQL integration tests")
    engine = sa.create_engine(url, connect_args={"options": "-c timezone=America/Fortaleza"})
    schema = "test_sala_livre_" + uuid4().hex
    with engine.begin() as connection:
        connection.execute(sa.text(f'CREATE SCHEMA "{schema}"'))
    try:
        with engine.connect() as connection:
            connection.execute(sa.text(f'SET search_path TO "{schema}"'))
            connection.commit()
            config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
            config.attributes["connection"] = connection
            yield connection, config
            connection.rollback()
    finally:
        # Only this fixture's randomly named schema is removed.
        with engine.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()


def test_migration_round_trip_and_schema(database):
    connection, config = database
    command.upgrade(config, "head")
    context = MigrationContext.configure(connection, opts={"compare_server_default": True})
    assert compare_metadata(context, Base.metadata) == []
    connection.commit()
    command.downgrade(config, "base")
    assert sa.inspect(connection).get_table_names() == ["alembic_version"]
    connection.commit()
    command.upgrade(config, "head")


def test_upgrade_previously_edited_revision_preserves_records(database):
    connection, config = database
    command.upgrade(config, "0001")
    connection.execute(sa.text("ALTER TABLE rooms ADD COLUMN number VARCHAR(20) NOT NULL UNIQUE"))
    connection.execute(sa.text("ALTER TABLE rooms ADD COLUMN updated_at TIMESTAMPTZ DEFAULT now()"))
    connection.execute(sa.text(
        "ALTER TABLE reservations ADD COLUMN cancelled_by_id INTEGER REFERENCES users(id)"
    ))
    connection.execute(sa.text(
        "INSERT INTO users (id, name, email, password_hash) "
        "VALUES (40, 'Existing', 'existing@example.test', 'test-only-hash')"
    ))
    connection.execute(sa.text(
        "INSERT INTO rooms (id, number, name, capacity, location) "
        "VALUES (50, '001', 'Existing', 2, 'First floor')"
    ))
    connection.commit()
    command.upgrade(config, "head")
    assert connection.scalar(sa.text("SELECT number FROM rooms WHERE id = 50")) == "001"
    assert connection.scalar(sa.text(
        "INSERT INTO users (name, email, password_hash) "
        "VALUES ('Next', 'next@example.test', 'test-only-hash') RETURNING id"
    )) > 40
    context = MigrationContext.configure(connection, opts={"compare_server_default": True})
    assert compare_metadata(context, Base.metadata) == []


def test_defaults_timezone_and_optional_room_number(database):
    connection, config = database
    command.upgrade(config, "head")
    with Session(connection) as session:
        room = Room(name="Room", capacity=2, location="Floor")
        user = User(name="User", email="user@example.test", password_hash="test-only-hash")
        session.add_all([room, user])
        session.flush()
        assert room.number is None
        assert user.role == "user"
        assert room.is_active is True
        assert room.created_at.utcoffset() == timedelta(hours=-3)
        assert room.created_at.tzinfo is not None
        assert connection.scalar(sa.text("SHOW timezone")) == "America/Fortaleza"
        session.commit()
        previous = room.updated_at
        connection.execute(sa.text("SELECT pg_sleep(0.01)"))
        room.name = "Updated"
        session.flush()
        session.refresh(room)
        assert room.updated_at > previous


@pytest.mark.parametrize("minutes", [29, 241])
def test_rejects_invalid_duration(database, minutes):
    connection, config = database
    command.upgrade(config, "head")
    with Session(connection) as session:
        user = User(name="User", email="user@example.test", password_hash="test-only-hash")
        room = Room(name="Room", capacity=2, location="Floor")
        session.add_all([user, room])
        session.flush()
        start = datetime(2030, 1, 1, 9, tzinfo=Settings().business_timezone)
        session.add(Reservation(user_id=user.id, room_id=room.id, start_at=start,
                                end_at=start + timedelta(minutes=minutes)))
        with pytest.raises(IntegrityError) as error:
            session.flush()
        assert error.value.orig.diag.constraint_name == "ck_reservations_duration"


@pytest.mark.parametrize("minutes", [30, 240])
def test_accepts_duration_boundaries(database, minutes):
    connection, config = database
    command.upgrade(config, "head")
    with Session(connection) as session:
        user = User(name="User", email="user@example.test", password_hash="test-only-hash")
        room = Room(name="Room", capacity=2, location="Floor")
        session.add_all([user, room])
        session.flush()
        start = datetime(2030, 1, 1, 9, tzinfo=Settings().business_timezone)
        session.add(Reservation(user_id=user.id, room_id=room.id, start_at=start,
                                end_at=start + timedelta(minutes=minutes)))
        session.flush()


@pytest.mark.parametrize("status,has_time,has_actor", [
    ("active", True, False), ("active", False, True), ("active", True, True),
    ("cancelled", False, False), ("cancelled", True, False), ("cancelled", False, True),
])
def test_rejects_inconsistent_cancellation(database, status, has_time, has_actor):
    connection, config = database
    command.upgrade(config, "head")
    with Session(connection) as session:
        user = User(name="User", email="user@example.test", password_hash="test-only-hash")
        room = Room(name="Room", capacity=2, location="Floor")
        session.add_all([user, room])
        session.flush()
        start = datetime(2030, 1, 1, 9, tzinfo=Settings().business_timezone)
        session.add(Reservation(
            user_id=user.id, room_id=room.id, start_at=start,
            end_at=start + timedelta(hours=1), status=status,
            cancelled_at=start if has_time else None,
            cancelled_by=user.id if has_actor else None,
        ))
        with pytest.raises(IntegrityError) as error:
            session.flush()
        assert error.value.orig.diag.constraint_name == "ck_reservations_cancellation"


def test_settings_env_path_does_not_depend_on_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert Settings.model_config["env_file"] == Path(__file__).resolve().parents[2] / ".env"
    assert Settings().business_timezone.key == "America/Fortaleza"

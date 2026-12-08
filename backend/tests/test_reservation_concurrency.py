"""Real PostgreSQL races, coordinated by events and observed database locks."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Event
from time import monotonic

import pytest
from alembic import command
from sqlalchemy import create_engine, event, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Reservation, Room, User
from app.schemas.reservation import ReservationCreate
from app.services.reservation import (
    ReservationConflictError,
    ReservationPeriodError,
    ReservationTemporarilyUnavailableError,
    cancel_reservation,
    create_reservation,
)
from app.services.room import deactivate_room


@pytest.fixture
def concurrency_context(database):
    connection, config = database
    command.upgrade(config, "head")
    schema = connection.scalar(text("SELECT current_schema()"))
    connection.commit()
    engine = create_engine(
        connection.engine.url,
        isolation_level="READ COMMITTED",
        connect_args={"options": f"-c search_path={schema} -c timezone=America/Fortaleza -c lock_timeout=8000"},
    )
    with Session(engine) as session:
        users = [User(name="Usuário", email=f"u{i}@example.test", password_hash="test-only")
                 for i in range(2)]
        rooms = [Room(name=f"Sala {i}", capacity=4, location="Térreo") for i in range(3)]
        session.add_all([*users, *rooms])
        session.commit()
        ids = [user.id for user in users], [room.id for room in rooms]
    try:
        yield engine, connection, *ids
    finally:
        engine.dispose()


def data(room_id, day=1):
    start = (datetime.now(timezone.utc) + timedelta(days=day)).replace(
        hour=12, minute=0, second=0, microsecond=0
    )
    return ReservationCreate(room_id=room_id, start_at=start, end_at=start + timedelta(hours=1))


def wait_until_blocked(observer, pid):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        if observer.scalar(select(func.cardinality(func.pg_blocking_pids(pid)))) > 0:
            return
        Event().wait(0.01)
    pytest.fail("A segunda operação não esperou pelo bloqueio PostgreSQL esperado")


def run_contended_pair(engine, observer, first_operation, second_operation):
    first_flushed = Event()
    release_first = Event()
    second_started = Event()
    second_pid = []

    def hold_after_flush(session, context):
        first_flushed.set()
        assert release_first.wait(10), "A primeira operação não foi liberada"

    def run(operation, first):
        with Session(engine) as session:
            pid = session.scalar(select(func.pg_backend_pid()))
            session.commit()
            if first:
                event.listen(session, "after_flush", hold_after_flush, once=True)
            else:
                second_pid.append(pid)
                second_started.set()
            try:
                row = operation(session)
                return "ok", row.id
            except ReservationConflictError:
                return "conflict", None

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(run, first_operation, True)
        try:
            assert first_flushed.wait(5), "A primeira operação não chegou ao flush"
            second = pool.submit(run, second_operation, False)
            assert second_started.wait(5)
            wait_until_blocked(observer, second_pid[0])
        finally:
            release_first.set()
        return first.result(timeout=10), second.result(timeout=10)


def test_two_users_cannot_confirm_overlapping_reservations(concurrency_context):
    engine, observer, users, rooms = concurrency_context
    request = data(rooms[0])
    first, second = run_contended_pair(
        engine, observer,
        lambda session: create_reservation(session, users[0], request),
        lambda session: create_reservation(session, users[1], request),
    )
    assert first[0] == "ok"
    assert second[0] == "conflict"
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Reservation)) == 1


def test_exclusion_constraint_also_serializes_direct_concurrent_inserts(concurrency_context):
    engine, observer, users, rooms = concurrency_context

    def insert_directly(session, user_id):
        row = Reservation(user_id=user_id, **data(rooms[0]).model_dump())
        session.add(row)
        try:
            session.commit()
        except IntegrityError as error:
            session.rollback()
            assert error.orig.diag.constraint_name == "ex_reservations_no_overlap"
            raise ReservationConflictError from None
        return row

    first, second = run_contended_pair(
        engine, observer,
        lambda session: insert_directly(session, users[0]),
        lambda session: insert_directly(session, users[1]),
    )
    assert first[0] == "ok"
    assert second[0] == "conflict"
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Reservation)) == 1


def test_user_with_two_future_reservations_cannot_create_two_more(concurrency_context):
    engine, observer, users, rooms = concurrency_context
    with Session(engine) as session:
        for day in (3, 4):
            session.add(Reservation(user_id=users[0], **data(rooms[2], day).model_dump()))
        session.commit()
    first, second = run_contended_pair(
        engine, observer,
        lambda session: create_reservation(session, users[0], data(rooms[0])),
        lambda session: create_reservation(session, users[0], data(rooms[1], 2)),
    )
    assert first[0] == "ok"
    assert second[0] == "conflict"
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Reservation)) == 3


@pytest.mark.parametrize("deactivation_first", [True, False])
def test_reservation_and_deactivation_obey_commit_order(concurrency_context, deactivation_first):
    engine, observer, users, rooms = concurrency_context
    reserve = lambda session: create_reservation(session, users[0], data(rooms[0]))
    deactivate = lambda session: deactivate_room(session, rooms[0])
    first, second = run_contended_pair(
        engine, observer,
        deactivate if deactivation_first else reserve,
        reserve if deactivation_first else deactivate,
    )
    assert first[0] == "ok"
    assert second[0] == ("conflict" if deactivation_first else "ok")
    with Session(engine) as session:
        assert session.get(Room, rooms[0]).is_active is False
        assert session.scalar(select(func.count()).select_from(Reservation)) == (
            0 if deactivation_first else 1
        )


def test_locked_read_refreshes_cached_room_state(concurrency_context):
    engine, _, users, rooms = concurrency_context
    with Session(engine) as stale, Session(engine) as writer:
        cached_room = stale.get(Room, rooms[0])
        assert cached_room.is_active is True
        deactivate_room(writer, rooms[0])
        with pytest.raises(ReservationConflictError, match="inativa"):
            create_reservation(stale, users[0], data(rooms[0]))
        assert stale.in_transaction() is False


def test_waiting_request_rechecks_time_after_acquiring_lock(concurrency_context):
    engine, observer, users, rooms = concurrency_context
    waiting = Event()
    pid_holder = []
    # A data passa a ser passada enquanto a operação espera um bloqueio real.
    # A conversão de calendário é controlada apenas neste teste de serviço;
    # schemas de entrada possuem sua própria cobertura sem mocks.
    with Session(engine) as blocker:
        blocker.scalar(select(User).where(User.id == users[0]).with_for_update())
        now = blocker.scalar(select(func.clock_timestamp()))
        start = now + timedelta(milliseconds=500)
        request = ReservationCreate.model_construct(
            room_id=rooms[0], start_at=start, end_at=start + timedelta(hours=1)
        )

        def reserve():
            with Session(engine) as session:
                pid_holder.append(session.scalar(select(func.pg_backend_pid())))
                session.commit()
                waiting.set()
                with pytest.raises(ReservationPeriodError):
                    create_reservation(session, users[0], request)
                assert session.in_transaction() is False

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(reserve)
            try:
                assert waiting.wait(5)
                wait_until_blocked(observer, pid_holder[0])
                # Espera condicional no relógio do banco, após comprovar a contenção.
                deadline = monotonic() + 5
                while observer.scalar(select(func.clock_timestamp())) <= start:
                    assert monotonic() < deadline
                    Event().wait(0.01)
            finally:
                blocker.rollback()
            future.result(timeout=10)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Reservation)) == 0


def test_lock_timeout_rolls_back_and_is_reported_as_temporary(concurrency_context):
    engine, _, users, rooms = concurrency_context
    with Session(engine) as blocker, Session(engine) as waiting:
        blocker.scalar(select(User).where(User.id == users[0]).with_for_update())
        waiting.execute(text("SET LOCAL lock_timeout = '100ms'"))
        with pytest.raises(ReservationTemporarilyUnavailableError):
            create_reservation(waiting, users[0], data(rooms[0]))
        assert waiting.in_transaction() is False
        assert waiting.scalar(select(func.count()).select_from(Reservation)) == 0


def test_concurrent_cancellations_keep_first_audit_record(concurrency_context):
    engine, observer, users, rooms = concurrency_context
    with Session(engine) as session:
        session.get(User, users[1]).role = "admin"
        row = Reservation(user_id=users[0], **data(rooms[0]).model_dump())
        session.add(row)
        session.commit()
        reservation_id = row.id

    first, second = run_contended_pair(
        engine, observer,
        lambda session: cancel_reservation(session, users[0], reservation_id),
        lambda session: cancel_reservation(session, users[1], reservation_id),
    )
    assert first == second == ("ok", reservation_id)
    with Session(engine) as session:
        row = session.get(Reservation, reservation_id)
        assert row.status == "cancelled"
        assert row.cancelled_by == users[0]
        assert row.cancelled_at is not None
        assert session.scalar(select(func.count()).select_from(Reservation)) == 1


@pytest.mark.parametrize("cancellation_first", [True, False])
def test_cancellation_and_creation_follow_same_lock_order(concurrency_context, cancellation_first):
    engine, observer, users, rooms = concurrency_context
    request = data(rooms[0])
    with Session(engine) as session:
        session.get(User, users[1]).role = "admin"
        row = Reservation(user_id=users[0], **request.model_dump())
        session.add(row)
        session.commit()
        reservation_id = row.id
    cancel = lambda session: cancel_reservation(session, users[1], reservation_id)
    reserve = lambda session: create_reservation(
        session, users[0], request if cancellation_first else data(rooms[0], 2)
    )
    first, second = run_contended_pair(
        engine, observer, cancel if cancellation_first else reserve,
        reserve if cancellation_first else cancel,
    )
    assert first[0] == second[0] == "ok"
    with Session(engine) as session:
        assert session.get(Reservation, reservation_id).status == "cancelled"
        assert session.scalar(select(func.count()).select_from(Reservation)) == 2
        assert session.scalar(select(func.count()).select_from(Reservation).where(Reservation.status == "active")) == 1


def test_waiting_cancellation_rechecks_one_hour_deadline(concurrency_context):
    engine, observer, users, rooms = concurrency_context
    with Session(engine) as session:
        row = Reservation(user_id=users[0], **data(rooms[0]).model_dump())
        session.add(row)
        session.commit()
        reservation_id = row.id
    waiting = Event()
    pid_holder = []
    with Session(engine) as blocker:
        blocker.scalar(select(User).where(User.id == users[0]).with_for_update())
        now = blocker.scalar(select(func.clock_timestamp()))
        deadline = now + timedelta(milliseconds=500)
        row = blocker.get(Reservation, reservation_id)
        row.start_at = deadline + timedelta(hours=1)
        row.end_at = row.start_at + timedelta(hours=1)
        blocker.flush()

        def cancel():
            with Session(engine) as session:
                pid_holder.append(session.scalar(select(func.pg_backend_pid())))
                session.commit()
                waiting.set()
                with pytest.raises(ReservationConflictError, match="uma hora"):
                    cancel_reservation(session, users[0], reservation_id)
                assert session.in_transaction() is False

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(cancel)
            try:
                assert waiting.wait(5)
                wait_until_blocked(observer, pid_holder[0])
                timeout = monotonic() + 5
                while observer.scalar(select(func.clock_timestamp())) <= deadline:
                    assert monotonic() < timeout
                    Event().wait(0.01)
            finally:
                blocker.commit()
            future.result(timeout=10)
    with Session(engine) as session:
        row = session.get(Reservation, reservation_id)
        assert row.status == "active"
        assert row.cancelled_at is None
        assert row.cancelled_by is None


def test_cancellation_timeout_rolls_back_and_session_recovers(concurrency_context):
    engine, _, users, rooms = concurrency_context
    with Session(engine) as session:
        row = Reservation(user_id=users[0], **data(rooms[0]).model_dump())
        session.add(row)
        session.commit()
        reservation_id = row.id
    with Session(engine) as blocker, Session(engine) as waiting:
        blocker.scalar(select(Room).where(Room.id == rooms[0]).with_for_update())
        waiting.execute(text("SET LOCAL lock_timeout = '100ms'"))
        with pytest.raises(ReservationTemporarilyUnavailableError):
            cancel_reservation(waiting, users[0], reservation_id)
        assert waiting.in_transaction() is False
        assert waiting.get(Reservation, reservation_id).status == "active"
        blocker.rollback()
        assert cancel_reservation(waiting, users[0], reservation_id).status == "cancelled"


def test_cancellation_refreshes_cached_status_and_preserves_audit(concurrency_context):
    engine, _, users, rooms = concurrency_context
    with Session(engine) as session:
        row = Reservation(user_id=users[0], **data(rooms[0]).model_dump())
        session.add(row)
        session.commit()
        reservation_id = row.id
    with Session(engine) as stale, Session(engine) as writer:
        cached = stale.get(Reservation, reservation_id)
        assert cached.status == "active"
        original = cancel_reservation(writer, users[0], reservation_id)
        original_time = original.cancelled_at
        result = cancel_reservation(stale, users[0], reservation_id)
        assert result.cancelled_at == original_time
        assert result.cancelled_by == users[0]


def test_cancellation_database_failure_does_not_persist_partial_audit(concurrency_context):
    engine, _, users, rooms = concurrency_context
    with Session(engine) as session:
        row = Reservation(user_id=users[0], **data(rooms[0]).model_dump())
        session.add(row)
        session.commit()
        reservation_id = row.id

        def invalidate_audit(session, flush_context, instances):
            for changed in session.dirty:
                if isinstance(changed, Reservation):
                    changed.cancelled_by = None

        # Força uma violação real da constraint durante a gravação do cancelamento.
        event.listen(session, "before_flush", invalidate_audit, once=True)
        with pytest.raises(IntegrityError) as error:
            cancel_reservation(session, users[0], reservation_id)
        assert error.value.orig.diag.constraint_name == "ck_reservations_cancellation"
        assert session.in_transaction() is False
        persisted = session.get(Reservation, reservation_id)
        assert persisted.status == "active"
        assert persisted.cancelled_at is None
        assert persisted.cancelled_by is None
        assert cancel_reservation(session, users[0], reservation_id).status == "cancelled"

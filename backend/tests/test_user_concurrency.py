from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic

import pytest
from alembic import command
from sqlalchemy import create_engine, event, func, select, text
from sqlalchemy.orm import Session

from app.models.user import User
from app.services.user import LastAdminError, update_user_role


@pytest.fixture
def concurrency_context(database):
    connection, config = database
    command.upgrade(config, "head")
    schema = connection.scalar(text("SELECT current_schema()"))
    connection.commit()
    engine = create_engine(
        connection.engine.url,
        isolation_level="READ COMMITTED",
        connect_args={"options": f"-c search_path={schema} -c lock_timeout=8000"},
    )
    with Session(engine) as session:
        admins = [
            User(name=f"Admin {i}", email=f"admin{i}@example.test",
                 password_hash="test-only", role="admin")
            for i in range(2)
        ]
        session.add_all(admins)
        session.commit()
        ids = [admin.id for admin in admins]
    try:
        yield engine, connection, ids
    finally:
        engine.dispose()


def wait_until_blocked(observer, pid):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        if observer.scalar(select(func.cardinality(func.pg_blocking_pids(pid)))) > 0:
            return
        Event().wait(0.01)
    pytest.fail("A segunda operação não esperou pelo bloqueio PostgreSQL esperado")


def test_two_admins_demoting_each_other_keep_one_admin(concurrency_context):
    engine, observer, (admin_a, admin_b) = concurrency_context
    first_flushed = Event()
    release_first = Event()
    second_started = Event()
    second_pid = []

    def hold_after_flush(session, context):
        first_flushed.set()
        assert release_first.wait(10), "A primeira operação não foi liberada"

    def run(target_id, acting_admin_id, first):
        with Session(engine) as session:
            pid = session.scalar(select(func.pg_backend_pid()))
            session.commit()
            if first:
                event.listen(session, "after_flush", hold_after_flush, once=True)
            else:
                second_pid.append(pid)
                second_started.set()
            acting_admin = session.get(User, acting_admin_id)
            try:
                row = update_user_role(session, target_id, "user", acting_admin)
                return "ok", row.id
            except LastAdminError:
                return "conflict", None

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(run, admin_b, admin_a, True)
        try:
            assert first_flushed.wait(5), "A primeira operação não chegou ao flush"
            second = pool.submit(run, admin_a, admin_b, False)
            assert second_started.wait(5)
            wait_until_blocked(observer, second_pid[0])
        finally:
            release_first.set()
        first_result, second_result = first.result(timeout=10), second.result(timeout=10)

    assert sorted([first_result[0], second_result[0]]) == ["conflict", "ok"]
    with Session(engine) as session:
        remaining_admins = session.scalars(
            select(User).where(User.role == "admin")
        ).all()
        assert len(remaining_admins) == 1

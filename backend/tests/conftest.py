import os
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic.config import Config


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    if config.option.basetemp is None:
        config.option.basetemp = str(config.rootpath / ".pytest" / "tmp")


@pytest.fixture
def database():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip(
            "Set TEST_DATABASE_URL to run PostgreSQL integration tests"
        )

    engine = sa.create_engine(
        url,
        connect_args={"options": "-c timezone=America/Fortaleza"},
    )
    schema = "test_sala_livre_" + uuid4().hex

    with engine.begin() as connection:
        connection.execute(sa.text(f'CREATE SCHEMA "{schema}"'))

    try:
        with engine.connect() as connection:
            connection.execute(
                sa.text(f'SET search_path TO "{schema}"')
            )
            connection.commit()

            config = Config(
                str(
                    Path(__file__).resolve().parents[1]
                    / "alembic.ini"
                )
            )
            config.attributes["connection"] = connection

            yield connection, config

            connection.rollback()
    finally:
        with engine.begin() as connection:
            connection.execute(
                sa.text(f'DROP SCHEMA "{schema}" CASCADE')
            )

        engine.dispose()

import pytest
from alembic import command
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.user import User
from app.schemas.auth import UserLogin
from app.schemas.user import UserCreate
from app.services.auth import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    authenticate_user,
    register_user,
)


def test_register_user_persists_user_with_hashed_password(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()

    data = UserCreate(
        name="João Silva",
        email="joao@example.com",
        password="Example123!",
    )

    with Session(connection) as session:
        user = register_user(session, data)
        user_id = user.id

    with Session(connection) as session:
        persisted_user = session.get(User, user_id)

        assert persisted_user is not None
        assert persisted_user.name == data.name
        assert persisted_user.email == str(data.email)
        assert persisted_user.role == "user"
        assert persisted_user.password_hash != data.password
        assert persisted_user.password_hash.startswith("$argon2id$")
        assert verify_password(
            data.password,
            persisted_user.password_hash,
        ) is True


def test_register_user_rejects_duplicate_email_and_recovers_session(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()

    original_data = UserCreate(
        name="Maria Clara",
        email="maria@example.com",
        password="Example123!",
    )
    duplicate_data = UserCreate(
        name="Outro cadastro",
        email="maria@example.com",
        password="AnotherPassword123!",
    )
    other_data = UserCreate(
        name="João Silva",
        email="joao@example.com",
        password="Example456!",
    )

    with Session(connection) as session:
        register_user(session, original_data)

        with pytest.raises(EmailAlreadyRegisteredError):
            register_user(session, duplicate_data)

        assert session.in_transaction() is False

        register_user(session, other_data)

    with Session(connection) as session:
        users = session.scalars(
            select(User).order_by(User.email)
        ).all()

        assert len(users) == 2

        users_by_email = {user.email: user for user in users}

        assert set(users_by_email) == {
            "maria@example.com",
            "joao@example.com",
        }
        assert users_by_email["maria@example.com"].name == "Maria Clara"


@pytest.fixture
def registered_user_database(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()

    with Session(connection) as session:
        user = register_user(
            session,
            UserCreate(
                name="João Silva",
                email="joao@example.com",
                password="  Example123!  ",
            ),
        )
        user_id = user.id

    return connection, user_id


def test_authenticate_user_returns_user_for_valid_credentials(registered_user_database):
    connection, user_id = registered_user_database
    data = UserLogin(
        email="  JOAO@EXAMPLE.COM  ",
        password="  Example123!  ",
    )

    with Session(connection) as session:
        user = authenticate_user(session, data)

        assert user.id == user_id
        assert user.email == "joao@example.com"
        assert user.role == "user"


@pytest.mark.parametrize(
    "email,password",
    [
        ("joao@example.com", "Example123!"),
        ("inexistente@example.com", "  Example123!  "),
    ],
)
def test_authenticate_user_rejects_invalid_credentials(
    registered_user_database, email, password
):
    connection, _ = registered_user_database
    data = UserLogin(email=email, password=password)

    with Session(connection) as session:
        with pytest.raises(InvalidCredentialsError) as error:
            authenticate_user(session, data)

        assert str(error.value) == "E-mail ou senha inválidos."

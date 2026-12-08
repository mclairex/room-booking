from getpass import GetPassWarning

import pytest
from alembic import command
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import cli
from app.core.security import verify_password
from app.models.user import User
from app.schemas.auth import UserLogin
from app.schemas.user import UserCreate
from app.services.auth import authenticate_user, register_user


@pytest.fixture
def cli_database(database, monkeypatch):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()
    monkeypatch.setattr(cli, "SessionLocal", lambda: Session(connection))
    return connection


@pytest.fixture
def admin_arguments():
    return ["create-admin", "--name", "João Silva", "--email", "joao@example.com"]


def test_create_admin_persists_hashed_password_and_can_login(
    cli_database, admin_arguments, monkeypatch, capsys
):
    password = "  Example123!  "
    monkeypatch.setattr(cli, "getpass", lambda prompt: password)

    assert cli.main(admin_arguments) == 0

    output = capsys.readouterr()
    assert "Administrador criado com sucesso." in output.out
    assert password not in output.out + output.err
    with Session(cli_database) as session:
        user = session.scalar(select(User).where(User.email == "joao@example.com"))
        assert user.name == "João Silva"
        assert user.role == "admin"
        assert user.password_hash.startswith("$argon2id$")
        assert verify_password(password, user.password_hash)
        assert authenticate_user(
            session, UserLogin(email="joao@example.com", password=password)
        ).id == user.id


def test_create_admin_rejects_mismatched_passwords(
    cli_database, admin_arguments, monkeypatch, capsys
):
    passwords = iter(["Example123!", "Different123!"])
    monkeypatch.setattr(cli, "getpass", lambda prompt: next(passwords))

    assert cli.main(admin_arguments) == 1
    assert "As senhas não coincidem." in capsys.readouterr().err
    with Session(cli_database) as session:
        assert session.scalar(select(func.count()).select_from(User)) == 0


@pytest.mark.parametrize(
    "email,password",
    [("invalid", "Example123!"), ("joao@example.com", "1234567")],
)
def test_create_admin_rejects_invalid_data(
    cli_database, monkeypatch, capsys, email, password
):
    monkeypatch.setattr(cli, "getpass", lambda prompt: password)

    assert cli.main(["create-admin", "--name", "João Silva", "--email", email]) == 1

    output = capsys.readouterr()
    assert "Dados inválidos." in output.err
    assert password not in output.out + output.err
    with Session(cli_database) as session:
        assert session.scalar(select(func.count()).select_from(User)) == 0


def test_create_admin_does_not_promote_existing_user(
    cli_database, admin_arguments, monkeypatch, capsys
):
    with Session(cli_database) as session:
        register_user(
            session,
            UserCreate(name="João Silva", email="joao@example.com", password="Original123!"),
        )

    monkeypatch.setattr(cli, "getpass", lambda prompt: "NewPassword123!")

    assert cli.main(admin_arguments) == 1
    assert "Nenhum usuário existente foi alterado." in capsys.readouterr().err
    with Session(cli_database) as session:
        users = session.scalars(select(User)).all()
        assert len(users) == 1
        assert users[0].role == "user"
        assert verify_password("Original123!", users[0].password_hash)


@pytest.mark.parametrize("exception", [GetPassWarning, EOFError, KeyboardInterrupt])
def test_create_admin_cancels_when_password_cannot_be_read(
    admin_arguments, monkeypatch, capsys, exception
):
    def interrupted_input(prompt):
        raise exception

    def unexpected_database_access():
        pytest.fail("The database must not be accessed after cancelled input")

    monkeypatch.setattr(cli, "getpass", interrupted_input)
    monkeypatch.setattr(cli, "SessionLocal", unexpected_database_access)

    assert cli.main(admin_arguments) == 1
    assert "Operação cancelada." in capsys.readouterr().err


def test_create_admin_hides_database_error_details(admin_arguments, monkeypatch, capsys):
    monkeypatch.setattr(cli, "getpass", lambda prompt: "Example123!")

    def failed_database_access():
        raise SQLAlchemyError("private-connection-details")

    monkeypatch.setattr(cli, "SessionLocal", failed_database_access)

    assert cli.main(admin_arguments) == 1
    output = capsys.readouterr()
    assert "Confira o banco e as migrations." in output.err
    assert "private-connection-details" not in output.out + output.err

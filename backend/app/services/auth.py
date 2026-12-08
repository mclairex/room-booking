from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import UserLogin
from app.schemas.user import UserCreate


_DUMMY_PASSWORD_HASH = hash_password("dummy-password-for-timing")


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def authenticate_user(db: Session, data: UserLogin) -> User:
    user = db.scalar(select(User).where(User.email == str(data.email)))
    password_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
    password_is_valid = verify_password(data.password, password_hash)

    if user is None or not password_is_valid:
        raise InvalidCredentialsError("E-mail ou senha inválidos.")

    return user


def register_user(db: Session, data: UserCreate) -> User:
    return _create_user(db, data, UserRole.user)


def create_admin_user(db: Session, data: UserCreate) -> User:
    return _create_user(db, data, UserRole.admin)


def _create_user(db: Session, data: UserCreate, role: UserRole) -> User:
    user = User(
        name=data.name,
        email=str(data.email),
        password_hash=hash_password(data.password),
        role=role.value,
    )

    try:
        with db.begin():
            db.add(user)
    except IntegrityError as error:
        if (
            isinstance(error.orig, UniqueViolation)
            and error.orig.diag.constraint_name == "users_email_key"
        ):
            raise EmailAlreadyRegisteredError(
                "Esse e-mail já foi cadastrado anteriormente. Tente outro."
            ) from None

        raise

    return user

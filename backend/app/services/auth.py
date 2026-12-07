from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole
from app.schemas.user import UserCreate


class EmailAlreadyRegisteredError(Exception):
    pass

def register_user(db: Session, data: UserCreate) -> User:
    user = User(
        name=data.name,
        email=str(data.email),
        password_hash=hash_password(data.password),
        role=UserRole.user.value,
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
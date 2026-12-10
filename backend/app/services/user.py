from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.user import User, UserRole


class UserNotFoundError(Exception):
    pass


class SelfRoleChangeError(Exception):
    pass


class LastAdminError(Exception):
    pass


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.name)).all())


def update_user_role(
    db: Session, user_id: int, role: str, current_admin: User
) -> User:
    if user_id == current_admin.id and role != UserRole.admin.value:
        raise SelfRoleChangeError

    try:
        rows = db.scalars(
            select(User)
            .where((User.id == user_id) | (User.role == UserRole.admin.value))
            .order_by(User.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).all()

        user = next((item for item in rows if item.id == user_id), None)
        if user is None:
            raise UserNotFoundError

        if user.role == UserRole.admin.value and role != UserRole.admin.value:
            remaining_admins = [item for item in rows if item.role == UserRole.admin.value]
            if len(remaining_admins) <= 1:
                raise LastAdminError

        user.role = role
        db.commit()
    except (UserNotFoundError, SelfRoleChangeError, LastAdminError, SQLAlchemyError):
        db.rollback()
        raise

    db.refresh(user)
    return user

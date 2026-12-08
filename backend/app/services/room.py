from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.room import Room
from app.schemas.room import RoomCreate


def create_room(db: Session, data: RoomCreate) -> Room:
    room = Room(**data.model_dump())

    try:
        db.add(room)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(room)
    return room

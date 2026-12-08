from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.room import Room
from app.schemas.room import RoomCreate


class RoomNotFoundError(Exception):
    pass


def list_rooms(db: Session) -> list[Room]:
    return list(db.scalars(select(Room).order_by(Room.id)).all())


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


def update_room(db: Session, room_id: int, data: RoomCreate) -> Room:
    room = db.get(Room, room_id)
    if room is None:
        raise RoomNotFoundError

    try:
        for field, value in data.model_dump().items():
            setattr(room, field, value)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(room)
    return room


def deactivate_room(db: Session, room_id: int) -> Room:
    room = db.get(Room, room_id)
    if room is None:
        raise RoomNotFoundError

    try:
        room.is_active = False
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(room)
    return room

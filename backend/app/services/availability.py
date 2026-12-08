from datetime import date, datetime, time

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.reservation import Reservation
from app.models.room import Room
from app.schemas.availability import AvailabilityResponse, FreeInterval
from app.services.room import RoomNotFoundError


def calculate_free_intervals(
    opening: datetime, closing: datetime, occupied: list[tuple[datetime, datetime]]
) -> list[FreeInterval]:
    cursor = opening
    free = []
    for start, end in sorted(occupied):
        start, end = max(start, opening), min(end, closing)
        if end <= cursor or start >= closing:
            continue
        if start > cursor:
            free.append(FreeInterval(start_at=cursor, end_at=start))
        cursor = max(cursor, end)
    if cursor < closing:
        free.append(FreeInterval(start_at=cursor, end_at=closing))
    return free


def get_room_availability(db: Session, room_id: int, day: date) -> AvailabilityResponse:
    opening = datetime.combine(day, time(7), tzinfo=settings.business_timezone)
    closing = datetime.combine(day, time(20), tzinfo=settings.business_timezone)
    # Um SELECT fornece um snapshot consistente do status e da ocupação da sala.
    rows = db.execute(
        select(Room.is_active, Reservation.start_at, Reservation.end_at)
        .select_from(Room)
        .outerjoin(Reservation, and_(
            Reservation.room_id == Room.id,
            Reservation.status == "active",
            Reservation.start_at < closing,
            Reservation.end_at > opening,
        ))
        .where(Room.id == room_id)
    ).all()
    if not rows:
        raise RoomNotFoundError
    is_active = rows[0].is_active
    occupied = [(row.start_at, row.end_at) for row in rows if row.start_at is not None]
    return AvailabilityResponse(
        room_id=room_id, date=day, timezone=settings.timezone, is_active=is_active,
        free_intervals=calculate_free_intervals(opening, closing, occupied) if is_active else [],
    )

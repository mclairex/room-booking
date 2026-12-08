from datetime import datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.reservation import Reservation
from app.models.room import Room
from app.models.user import User
from app.schemas.reservation import ReservationCreate, ReservationListQuery, ReservationPage
from app.services.room import RoomNotFoundError


class ReservationConflictError(Exception):
    pass


class ReservationPeriodError(Exception):
    pass


class ReservationTemporarilyUnavailableError(Exception):
    pass


class ReservationFilterForbiddenError(Exception):
    pass


class ReservationNotFoundError(Exception):
    pass


class ReservationCancellationForbiddenError(Exception):
    pass


class ReservationCancellationDeadlineError(ReservationConflictError):
    pass


class ReservationStaleStateError(ReservationConflictError):
    pass


def validate_cancellation_deadline(start_at: datetime, now: datetime) -> None:
    if start_at - now < timedelta(hours=1):
        raise ReservationCancellationDeadlineError(
            "A reserva só pode ser cancelada com pelo menos uma hora de antecedência."
        )


def cancel_reservation(db: Session, user_id: int, reservation_id: int) -> Reservation:
    try:
        actor = db.scalar(
            select(User).where(User.id == user_id).with_for_update()
            .execution_options(populate_existing=True)
        )
        if actor is None:
            raise ReservationStaleStateError("O usuário não está mais disponível.")

        # A sala permite coordenar cancelamento e criação sem inverter os bloqueios.
        room_id = db.scalar(select(Reservation.room_id).where(Reservation.id == reservation_id))
        if room_id is None:
            raise ReservationNotFoundError
        db.scalar(select(Room).where(Room.id == room_id).with_for_update())
        reservation = db.scalar(
            select(Reservation).where(Reservation.id == reservation_id).with_for_update()
            .execution_options(populate_existing=True)
        )
        if reservation is None:
            raise ReservationNotFoundError
        if actor.role != "admin" and reservation.user_id != actor.id:
            raise ReservationCancellationForbiddenError
        if reservation.room_id != room_id:
            raise ReservationStaleStateError("A reserva foi alterada. Consulte os dados e tente novamente.")
        if reservation.status != "cancelled":
            now = db.scalar(select(func.clock_timestamp()))
            validate_cancellation_deadline(reservation.start_at, now)
            reservation.status = "cancelled"
            reservation.cancelled_at = now
            reservation.cancelled_by = actor.id
        db.commit()
    except DBAPIError as error:
        db.rollback()
        if getattr(error.orig, "sqlstate", None) in {"40P01", "55P03", "40001", "57014"}:
            raise ReservationTemporarilyUnavailableError from None
        raise
    except (
        ReservationNotFoundError, ReservationCancellationForbiddenError,
        ReservationConflictError, SQLAlchemyError,
    ):
        db.rollback()
        raise

    db.refresh(reservation)
    return reservation


def list_reservations(db: Session, current_user: User, query: ReservationListQuery) -> ReservationPage:
    filters = []
    if current_user.role != "admin":
        if any(value is not None for value in (
            query.room_id, query.user_id, query.date_from, query.date_to
        )):
            raise ReservationFilterForbiddenError
        filters.append(Reservation.user_id == current_user.id)
    else:
        if query.room_id is not None:
            filters.append(Reservation.room_id == query.room_id)
        if query.user_id is not None:
            filters.append(Reservation.user_id == query.user_id)
        if query.date_from is not None:
            lower = datetime.combine(query.date_from, time.min, tzinfo=settings.business_timezone)
            filters.append(Reservation.end_at > lower)
        if query.date_to is not None:
            upper = datetime.combine(
                query.date_to + timedelta(days=1), time.min, tzinfo=settings.business_timezone
            )
            filters.append(Reservation.start_at < upper)

    total = db.scalar(select(func.count()).select_from(Reservation).where(*filters))
    items = db.scalars(
        select(Reservation).where(*filters)
        .order_by(Reservation.start_at, Reservation.id)
        .offset((query.page - 1) * query.page_size)
        .limit(query.page_size)
    ).all()
    return ReservationPage(items=items, total=total, page=query.page, page_size=query.page_size)


def create_reservation(db: Session, user_id: int, data: ReservationCreate) -> Reservation:
    try:
        # A autenticação já pode ter iniciado a transação e carregado o usuário.
        user = db.scalar(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if user is None:
            raise ReservationConflictError("O usuário não está mais disponível.")
        room = db.scalar(
            select(Room)
            .where(Room.id == data.room_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if room is None:
            raise RoomNotFoundError
        if not room.is_active:
            raise ReservationConflictError("A sala está inativa.")

        # now() preserva o início da transação; o relógio deve avançar durante esperas.
        now = db.scalar(select(func.clock_timestamp()))
        if data.start_at < now:
            raise ReservationPeriodError("Não é permitido reservar horários passados.")
        count = db.scalar(
            select(func.count()).select_from(Reservation).where(
                Reservation.user_id == user_id,
                Reservation.status == "active",
                Reservation.start_at > now,
            )
        )
        if count >= 3:
            raise ReservationConflictError("O limite de três reservas ativas futuras foi atingido.")

        reservation = Reservation(user_id=user_id, **data.model_dump())
        db.add(reservation)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        diagnostic = getattr(error.orig, "diag", None)
        if getattr(diagnostic, "constraint_name", None) == "ex_reservations_no_overlap":
            raise ReservationConflictError("A sala já possui reserva nesse intervalo.") from None
        raise
    except DBAPIError as error:
        db.rollback()
        if getattr(error.orig, "sqlstate", None) in {"40P01", "55P03", "40001", "57014"}:
            raise ReservationTemporarilyUnavailableError from None
        raise
    except (RoomNotFoundError, ReservationConflictError, ReservationPeriodError, SQLAlchemyError):
        db.rollback()
        raise

    db.refresh(reservation)
    return reservation

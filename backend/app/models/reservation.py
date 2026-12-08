import enum
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, Index, String, func, text
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

class ReservationStatus(str, enum.Enum):
    active = "active"
    cancelled = "cancelled"

class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("end_at > start_at", name="ck_reservations_end_after_start"),
        CheckConstraint(
            "end_at - start_at >= INTERVAL '30 minutes' "
            "AND end_at - start_at <= INTERVAL '4 hours'",
            name="ck_reservations_duration",
        ),
        CheckConstraint("status IN ('active', 'cancelled')", name="ck_reservations_status"),
        CheckConstraint(
            "(status = 'active' AND cancelled_at IS NULL AND cancelled_by IS NULL) OR "
            "(status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_by IS NOT NULL)",
            name="ck_reservations_cancellation",
        ),
        Index("ix_reservations_room_period", "room_id", "start_at", "end_at"),
        Index(
            "ix_reservations_user_future", "user_id", "start_at",
            postgresql_where=text("status = 'active'"),
        ),
        ExcludeConstraint(
            ("room_id", "="),
            (func.tstzrange(text("start_at"), text("end_at"), "[)"), "&&"),
            name="ex_reservations_no_overlap",
            where=text("status = 'active'"),
            ops={"room_id": "public.gist_int4_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(Identity(always=False), primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ReservationStatus.active.value,
        server_default="active",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

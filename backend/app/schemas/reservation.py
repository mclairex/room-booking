from datetime import date, datetime, time, timedelta, timezone

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.core.config import settings


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    room_id: int = Field(gt=0, le=2_147_483_647, strict=True)
    start_at: AwareDatetime
    end_at: AwareDatetime

    @field_validator("start_at", "end_at", mode="before")
    @classmethod
    def require_datetime_input(cls, value: object) -> object:
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value)
            except ValueError:
                value = None
        if not isinstance(value, datetime):
            raise PydanticCustomError(
                "reservation_datetime",
                "Informe uma data e um horário válidos. Exemplo: 2030-01-02T09:00:00-03:00.",
            )
        if value.tzinfo is None or value.utcoffset() is None:
            raise PydanticCustomError(
                "reservation_timezone",
                "Inclua o fuso horário na data informada. Exemplo: 2030-01-02T09:00:00-03:00.",
            )
        return value

    @field_validator("start_at", "end_at")
    @classmethod
    def normalize_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def validate_period(self) -> "ReservationCreate":
        duration = self.end_at - self.start_at
        if not timedelta(minutes=30) <= duration <= timedelta(hours=4):
            raise ValueError("A reserva deve durar entre 30 minutos e 4 horas.")
        start = self.start_at.astimezone(settings.business_timezone)
        end = self.end_at.astimezone(settings.business_timezone)
        if start.date() != end.date():
            raise ValueError("A reserva deve iniciar e terminar no mesmo dia.")
        if start.time() < time(7) or end.time() > time(20):
            raise ValueError("A reserva deve ocorrer entre 07:00 e 20:00.")
        return self


class ReservationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    user_id: int
    start_at: AwareDatetime
    end_at: AwareDatetime
    status: str
    created_at: AwareDatetime

    @field_serializer("start_at", "end_at", "created_at")
    def serialize_utc(self, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)


class ReservationCancellationResponse(ReservationResponse):
    cancelled_at: AwareDatetime
    cancelled_by: int

    @field_serializer("cancelled_at")
    def serialize_cancellation_utc(self, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)


class ReservationListQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1, le=2_147_483_647)
    page_size: int = Field(default=20, ge=1, le=100)
    room_id: int | None = Field(default=None, gt=0, le=2_147_483_647)
    user_id: int | None = Field(default=None, gt=0, le=2_147_483_647)
    date_from: date | None = None
    date_to: date | None = None

    @field_validator("date_from", "date_to", mode="before")
    @classmethod
    def validate_date_input(cls, value: object) -> object:
        if value is None or type(value) is date:
            return value
        if isinstance(value, str) and len(value) == 10:
            try:
                return date.fromisoformat(value)
            except ValueError:
                pass
        raise PydanticCustomError(
            "reservation_filter_date",
            "Informe uma data válida no formato AAAA-MM-DD. Exemplo: 2030-01-02.",
        )

    @model_validator(mode="after")
    def validate_dates(self) -> "ReservationListQuery":
        if self.date_from and self.date_to and self.date_to < self.date_from:
            raise ValueError("A data final deve ser igual ou posterior à data inicial.")
        # O limite superior será o início do dia seguinte.
        if self.date_to == date.max:
            raise ValueError("Informe uma data final anterior a 31/12/9999.")
        return self


class ReservationPage(BaseModel):
    items: list[ReservationResponse]
    total: int
    page: int
    page_size: int

from datetime import date as CalendarDate, datetime, timezone

from pydantic import AwareDatetime, BaseModel, ConfigDict, field_serializer, field_validator
from pydantic_core import PydanticCustomError


class AvailabilityQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: CalendarDate

    @field_validator("date", mode="before")
    @classmethod
    def validate_date(cls, value: object) -> CalendarDate:
        if type(value) is CalendarDate:
            return value
        if isinstance(value, str) and len(value) == 10:
            try:
                return CalendarDate.fromisoformat(value)
            except ValueError:
                pass
        raise PydanticCustomError(
            "availability_date",
            "Informe uma data válida no formato AAAA-MM-DD. Exemplo: 2030-01-02.",
        )


class FreeInterval(BaseModel):
    start_at: AwareDatetime
    end_at: AwareDatetime

    @field_serializer("start_at", "end_at")
    def serialize_utc(self, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)


class AvailabilityResponse(BaseModel):
    room_id: int
    date: CalendarDate
    timezone: str
    is_active: bool
    free_intervals: list[FreeInterval]

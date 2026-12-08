from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RoomCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    number: str | None = Field(default=None, max_length=20)
    capacity: int = Field(gt=0, le=2_147_483_647, strict=True)
    location: str = Field(min_length=1, max_length=255)

    @field_validator("name", "location", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class RoomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    number: str | None
    capacity: int
    location: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: str
    timezone: Literal["America/Fortaleza"] = "America/Fortaleza"

    @property
    def business_timezone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


settings = Settings()

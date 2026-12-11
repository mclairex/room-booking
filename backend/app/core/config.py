from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: str = Field(repr=False, exclude=True)
    database_host: str | None = None
    database_port: int | None = Field(default=None, gt=0, le=65535)
    database_connect_timeout_seconds: int = Field(default=5, ge=1, le=60)
    database_lock_timeout_ms: int = Field(default=5000, ge=1, le=60000)
    timezone: Literal["America/Fortaleza"] = "America/Fortaleza"
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_secret_key_file: Path | None = None
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)

    @model_validator(mode="before")
    @classmethod
    def read_jwt_secret_key_file(cls, data: object) -> object:
        # No Docker, a chave pode vir de um arquivo gerado na primeira inicialização.
        if isinstance(data, dict) and not data.get("jwt_secret_key") and data.get("jwt_secret_key_file"):
            try:
                key = Path(data["jwt_secret_key_file"]).read_text(encoding="utf-8").strip()
            except OSError:
                raise ValueError("Não foi possível ler o arquivo de JWT_SECRET_KEY_FILE.") from None
            data = {**data, "jwt_secret_key": key}
        return data

    @property
    def business_timezone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    @property
    def database_connection_url(self) -> URL:
        url = make_url(self.database_url)
        if self.database_host is not None:
            url = url.set(host=self.database_host)
        if self.database_port is not None:
            url = url.set(port=self.database_port)
        return url


settings = Settings()

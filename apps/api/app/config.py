from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parents[3]


EngineVersion = Literal[
    "1.0.0", "2.0.0", "3.0.0", "3.1.0", "3.1.1", "3.1.2", "3.1.3", "3.1.4", "3.1.5"
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore", env_ignore_empty=True)
    vercel: bool = False
    auth_required: bool = True
    privy_app_id: str = Field(default="cmxp4seth003l0hjohl2h436a", pattern=r"^[a-zA-Z0-9_-]+$")
    judge_code_hash: SecretStr | None = None
    database_url: SecretStr | None = None
    postgres_password: SecretStr | None = None
    coingecko_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(default="gemini-3.5-flash-lite", pattern=r"^[a-z0-9][a-z0-9.-]*$")
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    max_history_days: int = Field(default=1461, ge=1, le=1461)
    backtest_timeout_seconds: float = Field(default=30, gt=0, le=300)
    max_concurrent_runs: int = Field(default=2, ge=1, le=16)
    matching_engine_version: EngineVersion = "2.0.0"
    algorithm: Literal["mae", "dtw"] = "dtw"

    @property
    def origins(self):
        return [x.strip().rstrip("/") for x in self.allowed_origins.split(",") if x.strip()]

    @property
    def db_url(self):
        if self.database_url:
            from sqlalchemy.engine import make_url

            url = make_url(self.database_url.get_secret_value())
            return url.set(drivername="postgresql+psycopg")
        return URL.create(
            "postgresql+psycopg",
            username="backsketch",
            password=self.postgres_password.get_secret_value() if self.postgres_password else None,
            host="127.0.0.1",
            port=55432,
            database="backsketch",
        )

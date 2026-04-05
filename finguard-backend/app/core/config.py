"""Application configuration loaded from environment.

Database connectivity uses only ``DB_*`` fields below. A raw ``DATABASE_URL`` env var
is not read — the URL is always built from ``DB_*`` with proper encoding.
"""

from functools import lru_cache
from urllib.parse import quote, quote_plus

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    DB_HOST: str = Field(..., min_length=1)
    DB_PORT: int = Field(default=5432, ge=1, le=65535)
    DB_USER: str = Field(..., min_length=1)
    DB_PASSWORD: str = Field(
        ..., min_length=0
    )  # may be empty in dev; special chars OK via quote_plus
    DB_NAME: str = Field(default="postgres", min_length=1)
    DB_SSLMODE: str = Field(default="require", min_length=1)

    SECRET_KEY: str = Field(
        ...,
        min_length=32,
        description="JWT signing secret; use a long random value in production",
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    ALLOW_START_WITHOUT_DB: bool = False

    @computed_field
    @property
    def database_url(self) -> str:
        # Userinfo: quote_plus handles @, :, /, spaces, Unicode in passwords.
        user = quote_plus(self.DB_USER)
        password = quote_plus(self.DB_PASSWORD)
        # Path segment: quote (not + for spaces) per RFC 3986 path rules.
        db_path = quote(self.DB_NAME, safe="")
        sslmode = quote_plus(self.DB_SSLMODE)
        return (
            f"postgresql+psycopg2://{user}:{password}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{db_path}?sslmode={sslmode}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()

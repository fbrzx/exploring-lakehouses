from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_TODO_SCHEMA_PATH = BASE_DIR / "schemas" / "todo.schema.json"
DEFAULT_CUSTOMER_SCHEMA_PATH = BASE_DIR / "schemas" / "customer.schema.json"


def _default_allowed_origins() -> List[str]:
    return [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="APP_",
        extra="ignore",
    )

    app_name: str = "Lakehouse API"
    spark_master: str = "local[*]"
    todo_data_path: str = "/lakehouse/todos"
    customer_data_path: str = "/lakehouse/customers"
    todo_schema_path: Path = DEFAULT_TODO_SCHEMA_PATH
    customer_schema_path: Path = DEFAULT_CUSTOMER_SCHEMA_PATH
    todo_storage_backend: str = "spark"
    customer_storage_backend: str = "spark"
    allowed_origins: list[str] = Field(default_factory=_default_allowed_origins)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _parse_allowed_origins(cls, value: object) -> object:
        if isinstance(value, str):
            # Allow comma or space separated origins from env variables
            parts = [item.strip() for item in value.replace(";", ",").split(",")]
            return [part for part in parts if part]
        return value

    @property
    def resolved_todo_data_path(self) -> Path:
        return Path(self.todo_data_path)

    @property
    def resolved_customer_data_path(self) -> Path:
        return Path(self.customer_data_path)


@lru_cache
def get_settings() -> Settings:
    return Settings()

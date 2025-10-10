from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA_PATH = BASE_DIR / "schemas" / "todo.schema.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="TODO_", extra="ignore")

    app_name: str = "Lakehouse TODO API"
    spark_master: str = "local[*]"
    data_path: str = "/lakehouse/todos"
    schema_path: Path = DEFAULT_SCHEMA_PATH

    @property
    def resolved_data_path(self) -> Path:
        return Path(self.data_path)


@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy.engine import make_url
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_FILE = BASE_DIR / "config.yaml"
ENV_FILE = BASE_DIR / ".env"

# Maps each "section.key" in config.yaml to the Settings field it fills.
_YAML_KEYS = {
    "app.name": "app_name",
    "app.cors_origins": "cors_origins",
    "app.seed_demo_data": "seed_demo_data",
    "database.url": "database_url",
    "database.upload_dir": "upload_dir",
    "llm.provider": "llm_provider",
    "llm.gemini_model": "gemini_model",
    "llm.gemini_embedding_model": "gemini_embedding_model",
    "llm.embedding_dim": "embedding_dim",
    "rag.chunk_size": "chunk_size",
    "rag.chunk_overlap": "chunk_overlap",
}

_SQLITE_PREFIX = "sqlite:///"


def load_yaml_config(path: Path) -> dict[str, Any]:
    """Read config.yaml and flatten its sections into Settings field names."""
    if not path.exists():
        return {}
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(document, dict):
        raise ValueError(f"{path.name} must contain sections such as 'app:' and 'llm:'")

    values: dict[str, Any] = {}
    for section, entries in document.items():
        if not isinstance(entries, dict):
            raise ValueError(f"{path.name}: '{section}' must be a section with settings under it")
        for key, value in entries.items():
            name = f"{section}.{key}"
            if name == "llm.gemini_api_key":
                raise ValueError(f"{path.name}: keep the API key out of this file; put GEMINI_API_KEY in backend/.env")
            if name not in _YAML_KEYS:
                raise ValueError(f"{path.name}: unknown setting '{name}'. Known settings: {', '.join(_YAML_KEYS)}")
            if value is not None:
                values[_YAML_KEYS[name]] = value
    return values


class YamlSource(PydanticBaseSettingsSource):
    """Feeds config.yaml into Settings, below environment variables in priority."""

    def get_field_value(self, field, field_name):  # required by the base class, unused because __call__ is overridden
        return None, field_name, False

    def __call__(self) -> dict[str, Any]:
        return load_yaml_config(CONFIG_FILE)


class Settings(BaseSettings):
    """Runtime settings: config.yaml for ordinary values, .env for secrets, environment variables override both."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    app_name: str = "FlowForge"
    database_url: str = f"{_SQLITE_PREFIX}data/flowforge.db"
    # Kept apart from the URL so config.yaml can be committed without a password in it.
    database_password: str = ""
    upload_dir: Path = Path("data/uploads")
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    seed_demo_data: bool = True

    # "auto" uses Gemini when a key is set and the offline mock otherwise.
    llm_provider: str = "auto"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dim: int = 768

    chunk_size: int = 900
    chunk_overlap: int = 150

    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings):
        # Earlier sources win: real environment variables, then .env, then config.yaml, then the defaults above.
        return init_settings, env_settings, dotenv_settings, YamlSource(settings_cls)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _join_origins(cls, value: Any) -> Any:
        """Accept a YAML list as well as a comma-separated string."""
        return ",".join(str(item) for item in value) if isinstance(value, list) else value

    @field_validator("database_url")
    @classmethod
    def _anchor_sqlite_path(cls, value: str) -> str:
        """Resolve a relative SQLite file against the backend folder, so it does not depend on where you start the server."""
        if not value.startswith(_SQLITE_PREFIX) or value == f"{_SQLITE_PREFIX}:memory:":
            return value
        path = Path(value[len(_SQLITE_PREFIX) :])
        return value if path.is_absolute() else f"{_SQLITE_PREFIX}{(BASE_DIR / path).as_posix()}"

    @model_validator(mode="after")
    def _apply_database_password(self) -> "Settings":
        """Insert DATABASE_PASSWORD into a server database URL that was written without one."""
        if self.database_password and not self.database_url.startswith("sqlite"):
            url = make_url(self.database_url)
            if url.password is None:
                self.database_url = url.set(password=self.database_password).render_as_string(hide_password=False)
        return self

    @field_validator("upload_dir")
    @classmethod
    def _anchor_upload_dir(cls, value: Path) -> Path:
        return value if value.is_absolute() else BASE_DIR / value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def sqlite_file(self) -> Path | None:
        """The database file when SQLite is in use, so its folder can be created before connecting."""
        if not self.database_url.startswith(_SQLITE_PREFIX) or self.database_url.endswith(":memory:"):
            return None
        return Path(self.database_url[len(_SQLITE_PREFIX) :])


@lru_cache
def get_settings() -> Settings:
    return Settings()

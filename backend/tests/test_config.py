import pytest

from app.core import config
from app.core.config import BASE_DIR, CONFIG_FILE, Settings, load_yaml_config

SAMPLE = """
app:
  cors_origins: [http://localhost:5173, http://127.0.0.1:5173]
database:
  url: sqlite:///data/flowforge.db
  upload_dir: data/uploads
rag:
  chunk_size: 900
"""


def test_shipped_config_yaml_is_valid():
    values = load_yaml_config(CONFIG_FILE)
    assert "database_url" in values and "gemini_api_key" not in values


def _use_yaml(tmp_path, monkeypatch, text):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_FILE", path)
    for name in ("DATABASE_URL", "DATABASE_PASSWORD", "UPLOAD_DIR", "LLM_PROVIDER", "SEED_DEMO_DATA"):
        monkeypatch.delenv(name, raising=False)


def test_database_password_is_added_from_the_environment(tmp_path, monkeypatch):
    _use_yaml(tmp_path, monkeypatch, "database:\n  url: mysql+pymysql://root@localhost:3306/flow_forge\n")
    assert Settings(_env_file=None).database_url == "mysql+pymysql://root@localhost:3306/flow_forge"
    monkeypatch.setenv("DATABASE_PASSWORD", "p@ss/word")
    url = Settings(_env_file=None).database_url
    assert url == "mysql+pymysql://root:p%40ss%2Fword@localhost:3306/flow_forge"


def test_yaml_values_load_and_environment_wins(tmp_path, monkeypatch):
    _use_yaml(tmp_path, monkeypatch, SAMPLE)
    settings = Settings(_env_file=None)
    assert settings.database_url == f"sqlite:///{(BASE_DIR / 'data' / 'flowforge.db').as_posix()}"
    assert settings.upload_dir == BASE_DIR / "data" / "uploads"
    assert settings.cors_origin_list == ["http://localhost:5173", "http://127.0.0.1:5173"]

    monkeypatch.setenv("CHUNK_SIZE", "400")
    assert Settings(_env_file=None).chunk_size == 400


def test_bad_yaml_is_reported_clearly(tmp_path):
    typo = tmp_path / "config.yaml"
    typo.write_text("llm:\n  modle: x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown setting 'llm.modle'"):
        load_yaml_config(typo)
    secret = tmp_path / "secret.yaml"
    secret.write_text("llm:\n  gemini_api_key: abc\n", encoding="utf-8")
    with pytest.raises(ValueError, match="backend/.env"):
        load_yaml_config(secret)

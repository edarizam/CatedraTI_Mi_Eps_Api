from pathlib import Path

import pytest

from app.config import Config


@pytest.fixture
def dir_datos(tmp_path: Path) -> Path:
    (tmp_path / "meta.json").write_text(
        '{"hasta": "2026-06", "desde": "2025-01"}', encoding="utf-8"
    )
    return tmp_path


@pytest.fixture
def config_prueba(dir_datos: Path) -> Config:
    return Config(
        _env_file=None,
        datos_dir=dir_datos,
        cors_origin="https://front.example.com,http://localhost:3000",
        google_api_key=None,
        llm_model=None,
    )

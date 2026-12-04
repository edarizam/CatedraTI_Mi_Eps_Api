from pathlib import Path

import pytest
from datos_prueba import datos_minimos, escribir

from app.config import Config


@pytest.fixture
def dir_datos(tmp_path: Path) -> Path:
    return escribir(tmp_path, datos_minimos())


@pytest.fixture
def config_prueba(dir_datos: Path) -> Config:
    return Config(
        _env_file=None,
        datos_dir=dir_datos,
        cors_origin="https://front.example.com,http://localhost:3000",
        google_api_key=None,
        llm_model=None,
    )

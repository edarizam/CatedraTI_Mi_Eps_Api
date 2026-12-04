import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from rutas_prueba import router_prueba

from app.config import Config
from app.http.errores import registrar_errores
from app.main import crear_app


@pytest.fixture
def cliente_errores() -> TestClient:
    app = FastAPI()
    registrar_errores(app)
    app.include_router(router_prueba)
    return TestClient(app)


@pytest.fixture
def cliente(config_prueba: Config) -> TestClient:
    return TestClient(crear_app(config_prueba))


@pytest.fixture
def cliente_completo(config_prueba: Config) -> TestClient:
    app = crear_app(config_prueba)
    app.include_router(router_prueba)
    return TestClient(app)

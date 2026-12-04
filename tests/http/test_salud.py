import json
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Config
from app.infrastructure.datos.meta import ErrorDatos
from app.main import crear_app


def test_salud_responde_ok(cliente: TestClient):
    r = cliente.get("/api/v1/salud")
    assert r.status_code == 200
    assert r.json() == {
        "data": {"estado": "ok", "version": "2026-06"},
        "meta": {"datosHasta": "2026-06"},
    }


def test_salud_no_store(cliente: TestClient):
    r = cliente.get("/api/v1/salud")
    assert r.headers["cache-control"] == "no-store"


def test_salud_usa_campo_hasta(tmp_path: Path):
    (tmp_path / "meta.json").write_text('{"hasta": "2030-01"}', encoding="utf-8")
    cliente = TestClient(crear_app(Config(_env_file=None, datos_dir=tmp_path)))
    r = cliente.get("/api/v1/salud")
    assert r.json()["data"]["version"] == "2030-01"
    assert r.json()["meta"]["datosHasta"] == "2030-01"


def test_salud_con_datos_reales():
    cliente = TestClient(crear_app(Config(_env_file=None, datos_dir=Path("data/processed"))))
    assert cliente.get("/api/v1/salud").json()["data"]["version"] == "2026-06"


def test_salud_no_vuelve_a_leer_meta(config_prueba: Config, dir_datos: Path):
    app = crear_app(config_prueba)
    (dir_datos / "meta.json").unlink()
    r = TestClient(app).get("/api/v1/salud")
    assert r.status_code == 200
    assert r.json()["data"]["version"] == "2026-06"


def test_arranca_sin_clave_ni_modelo(config_prueba: Config, cliente: TestClient):
    assert config_prueba.google_api_key is None
    assert config_prueba.llm_model is None
    assert cliente.get("/api/v1/salud").status_code == 200


def test_no_arranca_sin_meta(tmp_path: Path, caplog):
    with pytest.raises(ErrorDatos):
        crear_app(Config(_env_file=None, datos_dir=tmp_path))
    assert str(tmp_path / "meta.json") in caplog.text


def test_no_arranca_sin_hasta(tmp_path: Path, caplog):
    (tmp_path / "meta.json").write_text('{"desde": "2025-01"}', encoding="utf-8")
    with pytest.raises(ErrorDatos):
        crear_app(Config(_env_file=None, datos_dir=tmp_path))
    assert "falta el campo 'hasta'" in caplog.text


def test_post_salud_es_405(cliente: TestClient):
    r = cliente.post("/api/v1/salud")
    assert r.status_code == 405
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["instance"] == "/api/v1/salud"


def test_clave_no_se_expone(dir_datos: Path, caplog):
    caplog.set_level(logging.DEBUG)
    config = Config(
        _env_file=None,
        datos_dir=dir_datos,
        google_api_key="clave-secreta-123",
        llm_model="modelo-x",
    )
    app = crear_app(config)
    r = TestClient(app).get("/api/v1/salud")
    assert "clave-secreta-123" not in r.text
    assert "clave-secreta-123" not in json.dumps(app.openapi())
    assert "clave-secreta-123" not in caplog.text

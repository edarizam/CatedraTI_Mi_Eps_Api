"""Contrato OpenAPI: problem+json en errores, exportador y /docs (RF-22 a RF-24, RNF-6, RNF-7)."""

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app as app_principal

RAIZ = Path(__file__).resolve().parents[2]


def _contrato() -> dict:
    return json.loads((RAIZ / "openapi.json").read_text(encoding="utf-8"))


def test_salud_200_documentada():
    esquema = app_principal.openapi()
    respuesta = esquema["paths"]["/api/v1/salud"]["get"]["responses"]["200"]
    assert respuesta["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/RespuestaSalud"
    }


def test_salud_500_es_problem_json():
    responses = app_principal.openapi()["paths"]["/api/v1/salud"]["get"]["responses"]
    assert list(responses["500"]["content"]) == ["application/problem+json"]
    assert responses["500"]["content"]["application/problem+json"]["schema"] == {
        "$ref": "#/components/schemas/ProblemaDto"
    }


def test_problema_en_componentes():
    schemas = app_principal.openapi()["components"]["schemas"]
    problema = schemas["ProblemaDto"]
    for campo in ("type", "title", "status", "detail", "instance", "errores"):
        assert campo in problema["properties"]
    assert "errores" not in problema.get("required", [])
    assert "ErrorCampoDto" in schemas


def test_meta_en_camel():
    schemas = app_principal.openapi()["components"]["schemas"]
    assert "datosHasta" in schemas["Meta"]["properties"]


def test_sin_rutas_de_prueba():
    rutas = _contrato()["paths"]
    assert not [ruta for ruta in rutas if ruta.startswith("/prueba")]


def test_exportar_es_determinista_y_al_dia(tmp_path):
    for nombre in ("a.json", "b.json"):
        subprocess.run(
            [sys.executable, "scripts/exportar_openapi.py", str(tmp_path / nombre)],
            cwd=RAIZ,
            check=True,
        )
    a = (tmp_path / "a.json").read_bytes()
    b = (tmp_path / "b.json").read_bytes()
    assert a == b == (RAIZ / "openapi.json").read_bytes()


def test_openapi_json_coincide_con_app():
    assert _contrato() == app_principal.openapi()


def test_docs_activa():
    assert TestClient(app_principal).get("/docs").status_code == 200

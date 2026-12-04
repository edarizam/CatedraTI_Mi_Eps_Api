from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Config
from app.main import crear_app

PERMITIDO = "https://front.example.com"
OTRO = "https://otro.example.com"
SALUD = "/api/v1/salud"


def acao(r) -> str | None:
    return r.headers.get("access-control-allow-origin")


def es_problema(r) -> bool:
    return r.headers["content-type"].startswith("application/problem+json")


def test_cors_origen_permitido(cliente_completo: TestClient):
    r = cliente_completo.get(SALUD, headers={"Origin": PERMITIDO})
    assert r.status_code == 200
    assert acao(r) == PERMITIDO


def test_cors_segundo_origen_de_la_lista(cliente_completo: TestClient):
    r = cliente_completo.get(SALUD, headers={"Origin": "http://localhost:3000"})
    assert acao(r) == "http://localhost:3000"


def test_cors_barra_final_en_config(dir_datos: Path):
    config = Config(
        _env_file=None,
        datos_dir=dir_datos,
        cors_origin="https://front.example.com/",
    )
    cliente = TestClient(crear_app(config))
    r = cliente.get(SALUD, headers={"Origin": PERMITIDO})
    assert acao(r) == PERMITIDO


def test_cors_origen_no_permitido(cliente_completo: TestClient):
    r = cliente_completo.get(SALUD, headers={"Origin": OTRO})
    assert r.status_code == 200
    assert acao(r) is None


def test_preflight_permitido(cliente_completo: TestClient):
    r = cliente_completo.options(
        SALUD,
        headers={
            "Origin": PERMITIDO,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert r.status_code == 200
    assert acao(r) == PERMITIDO
    assert "POST" in r.headers["access-control-allow-methods"]
    assert "content-type" in r.headers["access-control-allow-headers"].lower()


def test_preflight_origen_no_permitido(cliente_completo: TestClient):
    r = cliente_completo.options(
        SALUD,
        headers={
            "Origin": OTRO,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert r.status_code == 400
    assert acao(r) is None
    # excepción declarada en RF-15: respuesta por defecto del framework
    assert not r.headers["content-type"].startswith("application/problem+json")


def test_cors_en_404(cliente_completo: TestClient):
    r = cliente_completo.get("/no-existe", headers={"Origin": PERMITIDO})
    assert r.status_code == 404
    assert es_problema(r)
    assert acao(r) == PERMITIDO


def test_cors_en_400(cliente_completo: TestClient):
    r = cliente_completo.get(
        "/prueba/numero", params={"numero": "abc"}, headers={"Origin": PERMITIDO}
    )
    assert r.status_code == 400
    assert acao(r) == PERMITIDO


def test_cors_en_500(cliente_completo: TestClient):
    r = cliente_completo.get("/prueba/error", headers={"Origin": PERMITIDO})
    assert r.status_code == 500
    assert es_problema(r)
    assert acao(r) == PERMITIDO


def test_gzip_mayor_a_1000(cliente_completo: TestClient):
    r = cliente_completo.get("/prueba/texto/1001", headers={"Accept-Encoding": "gzip"})
    assert r.headers.get("content-encoding") == "gzip"
    assert r.text == "a" * 1001


def test_gzip_igual_a_1000_sin_comprimir(cliente_completo: TestClient):
    r = cliente_completo.get("/prueba/texto/1000", headers={"Accept-Encoding": "gzip"})
    assert "content-encoding" not in r.headers


def test_salud_sin_comprimir(cliente_completo: TestClient):
    r = cliente_completo.get(SALUD, headers={"Accept-Encoding": "gzip"})
    assert "content-encoding" not in r.headers


def test_esquema_camel_por_http(cliente_completo: TestClient):
    r = cliente_completo.get("/prueba/esquema")
    assert r.json() == {"tasa10k": 1.5, "datosHasta": "2026-06"}

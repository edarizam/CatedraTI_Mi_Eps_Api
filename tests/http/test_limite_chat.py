"""Límite de peticiones a POST /api/v1/chat por IP y respuesta 429 (spec 008, T7)."""

import logging
import time

from fakes_chat import ModeloFalso, paso_texto
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Config
from app.http.errores import registrar_errores
from app.http.limite import MiddlewareLimiteChat
from app.main import crear_app

CHAT = "/api/v1/chat"
VALIDO = {"mensajes": [{"rol": "usuario", "texto": "Hola"}]}


def _preparar(cliente: TestClient, respuestas: int = 10) -> ModeloFalso:
    modelo = ModeloFalso([paso_texto("Ok") for _ in range(respuestas)])
    cliente.app.state.modelo_chat = modelo
    return modelo


def test_diez_y_la_once_429(cliente: TestClient):
    modelo = _preparar(cliente)
    for _ in range(10):
        assert cliente.post(CHAT, json=VALIDO).status_code == 200
    r = cliente.post(CHAT, json=VALIDO)
    assert r.status_code == 429
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.headers["retry-after"] == "60"
    assert r.headers["cache-control"] == "no-store"
    assert r.json() == {
        "type": "about:blank",
        "title": "Demasiadas solicitudes",
        "status": 429,
        "detail": "Hiciste muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo.",
        "instance": "/api/v1/chat",
    }
    assert len(modelo.recibido) == 10


def test_once_mal_formada_429(cliente: TestClient):
    _preparar(cliente)
    for _ in range(10):
        assert cliente.post(CHAT, json=VALIDO).status_code == 200
    r = cliente.post(CHAT, content=b'{"mensajes": [', headers={"content-type": "application/json"})
    assert r.status_code == 429


def test_los_400_cuentan(cliente: TestClient):
    _preparar(cliente)
    for _ in range(10):
        assert cliente.post(CHAT, json={"mensajes": []}).status_code == 400
    assert cliente.post(CHAT, json=VALIDO).status_code == 429


def test_otra_ip_sigue(cliente: TestClient):
    _preparar(cliente, 11)
    for _ in range(10):
        r = cliente.post(CHAT, json=VALIDO, headers={"x-forwarded-for": "198.51.100.1"})
        assert r.status_code == 200
    r = cliente.post(CHAT, json=VALIDO, headers={"x-forwarded-for": "198.51.100.2"})
    assert r.status_code == 200


def test_xff_falsificado_no_salta(cliente: TestClient):
    _preparar(cliente, 11)
    for _ in range(10):
        r = cliente.post(CHAT, json=VALIDO, headers={"x-forwarded-for": "1.1.1.1, 203.0.113.9"})
        assert r.status_code == 200
    r = cliente.post(CHAT, json=VALIDO, headers={"x-forwarded-for": "9.9.9.9, 203.0.113.9"})
    assert r.status_code == 429


def test_proxies_cero(config_prueba: Config):
    app = crear_app(config_prueba.model_copy(update={"proxies_confianza": 0}))
    c = TestClient(app)
    app.state.modelo_chat = ModeloFalso([paso_texto("Ok") for _ in range(11)])
    for i in range(10):
        r = c.post(CHAT, json=VALIDO, headers={"x-forwarded-for": f"203.0.113.{i}"})
        assert r.status_code == 200
    r = c.post(CHAT, json=VALIDO, headers={"x-forwarded-for": "203.0.113.99"})
    assert r.status_code == 429


def test_salud_sin_limite(cliente: TestClient):
    for _ in range(20):
        assert cliente.get("/api/v1/salud").status_code == 200


def test_options_no_cuenta(cliente: TestClient):
    _preparar(cliente)
    for _ in range(15):
        assert cliente.options(CHAT).status_code != 429
    assert cliente.post(CHAT, json=VALIDO).status_code == 200


def test_429_con_cors(cliente: TestClient):
    _preparar(cliente)
    for _ in range(10):
        assert cliente.post(CHAT, json=VALIDO).status_code == 200
    r = cliente.post(CHAT, json=VALIDO, headers={"origin": "https://front.example.com"})
    assert r.status_code == 429
    assert r.headers["access-control-allow-origin"] == "https://front.example.com"


def test_logs_sin_ip(cliente: TestClient, caplog):
    _preparar(cliente, 11)
    with caplog.at_level(logging.DEBUG):
        for _ in range(11):
            cliente.post(CHAT, json=VALIDO, headers={"x-forwarded-for": "203.0.113.9"})
    textos = [r.getMessage() for r in caplog.records if r.name.split(".")[0] in ("app", "limits")]
    assert all("203.0.113.9" not in t and "testclient" not in t for t in textos)


def test_ventana_nueva():
    app = FastAPI()
    registrar_errores(app)

    @app.post(CHAT)
    async def ruta_prueba() -> dict[str, bool]:
        return {"ok": True}

    app.add_middleware(MiddlewareLimiteChat, proxies_confianza=1, ventana_segundos=1)
    c = TestClient(app)
    for _ in range(10):
        assert c.post(CHAT, json={}).status_code == 200
    r = c.post(CHAT, json={})
    assert r.status_code == 429
    assert r.headers["retry-after"] == "1"
    time.sleep(1.1)
    assert c.post(CHAT, json={}).status_code == 200

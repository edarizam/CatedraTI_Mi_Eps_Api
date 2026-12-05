"""Logs de la aplicación visibles con uvicorn (spec 008, RF-20, RF-21)."""

import logging

from fastapi.testclient import TestClient

from app.logs import ManejadorErrorEstandar, configurar_logs
from app.main import crear_app


def test_linea_del_turno_una_vez(config_prueba, capsys):
    crear_app(config_prueba)
    app = crear_app(config_prueba)
    capsys.readouterr()

    TestClient(app).post(
        "/api/v1/chat",
        json={"mensajes": [{"rol": "usuario", "texto": "Hola"}]},
    )

    err = capsys.readouterr().err
    assert err.count("chat generadoPor=respaldo causa=sin-clave") == 1
    assert "Hola" not in err


def test_configurar_logs_no_duplica():
    configurar_logs()
    configurar_logs()

    logger_app = logging.getLogger("app")
    assert sum(isinstance(h, ManejadorErrorEstandar) for h in logger_app.handlers) == 1
    assert logger_app.level == logging.INFO


def test_no_toca_raiz_ni_bibliotecas():
    raiz = logging.getLogger()
    antes_handlers = list(raiz.handlers)
    antes_nivel_raiz = raiz.level
    antes_nivel_httpx = logging.getLogger("httpx").level

    configurar_logs()

    assert list(raiz.handlers) == antes_handlers
    assert raiz.level == antes_nivel_raiz
    assert logging.getLogger("httpx").level == antes_nivel_httpx

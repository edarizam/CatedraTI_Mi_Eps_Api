"""Errores de la ruta del chat: JSON inválido, UTF-8 y logs del 500 (spec 007, RF-12, RF-37)."""

import logging

from app.http.dependencias import obtener_servicio_chat

PROBLEMA_400 = {
    "type": "about:blank",
    "title": "Solicitud inválida",
    "status": 400,
    "detail": "La solicitud tiene datos inválidos.",
    "instance": "/api/v1/chat",
}

ENCABEZADOS_JSON = {"content-type": "application/json"}


class ServicioQueFalla:
    async def responder(self, mensajes, eps):
        raise RuntimeError("secreto-123")


def test_json_mal_formado(cliente):
    r = cliente.post(
        "/api/v1/chat",
        content=b'{"mensajes": [',
        headers=ENCABEZADOS_JSON,
    )
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json() == PROBLEMA_400


def test_cuerpo_no_utf8(cliente):
    r = cliente.post(
        "/api/v1/chat",
        content=b'{"mensajes": [{"rol": "usuario", "texto": "caf\xe9"}]}',
        headers=ENCABEZADOS_JSON,
    )
    assert r.status_code == 400
    assert r.json() == PROBLEMA_400
    assert "There was" not in r.text


def test_500_del_chat_sin_texto_en_log(cliente, caplog):
    cliente.app.dependency_overrides[obtener_servicio_chat] = lambda: ServicioQueFalla()
    with caplog.at_level(logging.DEBUG):
        r = cliente.post(
            "/api/v1/chat",
            json={"mensajes": [{"rol": "usuario", "texto": "Hola"}]},
        )
    assert r.status_code == 500
    assert "secreto-123" not in caplog.text
    assert "secreto-123" not in r.text
    assert "Traceback" not in caplog.text
    assert "RuntimeError" in caplog.text


def test_otras_rutas_conservan_traza(cliente_completo, caplog):
    with caplog.at_level(logging.ERROR):
        r = cliente_completo.get("/prueba/error")
    assert r.status_code == 500
    assert "Traceback" in caplog.text

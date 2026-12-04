"""Ruta POST /api/v1/chat: validación, respaldo sin clave, respuesta de IA y errores (spec 007)."""

import pytest
from fakes_chat import ModeloFalso, paso_llamadas, paso_texto
from fastapi.testclient import TestClient

from app.application.puertos import MensajeConversacion
from app.application.respuesta_chat import SUGERENCIAS_RESPALDO, TEXTO_RESPALDO
from app.config import Config
from app.main import crear_app

CHAT = "/api/v1/chat"
ERR_ULTIMO = "El último mensaje debe ser una pregunta del usuario."


def cuerpo(*mensajes: tuple[str, str], **extra) -> dict:
    return {"mensajes": [{"rol": r, "texto": t} for r, t in mensajes], **extra}


def test_respaldo_sin_clave(cliente: TestClient):
    r = cliente.post(CHAT, json=cuerpo(("usuario", "Hola")))
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store"
    assert r.json() == {
        "data": {
            "respuesta": TEXTO_RESPALDO,
            "fuentes": [],
            "sugerencias": list(SUGERENCIAS_RESPALDO),
            "accion": None,
            "generadoPor": "respaldo",
        },
        "meta": {"datosHasta": "2026-06"},
    }


def test_app_sin_clave_no_construye_modelo(config_prueba: Config):
    assert crear_app(config_prueba).state.modelo_chat is None


def test_respuesta_ia_completa(cliente: TestClient):
    m = ModeloFalso(
        [
            paso_llamadas(("ficha_eps", {"eps": "savia"})),
            paso_texto("Savia Salud en 2026-S1."),
        ]
    )
    cliente.app.state.modelo_chat = m
    r = cliente.post(CHAT, json=cuerpo(("usuario", "¿Cómo va Savia?")))
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store"
    assert r.json()["data"] == {
        "respuesta": "Savia Salud en 2026-S1.",
        "fuentes": [{"herramienta": "ficha_eps", "semestre": "2026-S1"}],
        "sugerencias": [
            "¿Cómo se compara Savia Salud con las demás EPS?",
            "¿En qué se concentran los reclamos de Savia Salud?",
            "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?",
        ],
        "accion": {
            "tipo": "ver-ficha",
            "eps": ["savia"],
            "texto": "Ver la ficha de Savia Salud",
        },
        "generadoPor": "ia",
    }


def test_linea_de_contexto_y_orden(cliente: TestClient):
    m = ModeloFalso([paso_texto("Ok")])
    cliente.app.state.modelo_chat = m
    r = cliente.post(
        CHAT,
        json=cuerpo(
            ("usuario", "Primera"),
            ("asistente", "Respuesta"),
            ("usuario", "Segunda"),
            epsSeleccionadas=["savia", "sura"],
        ),
    )
    assert r.status_code == 200
    assert m.recibido[0][1] == MensajeConversacion(
        "sistema",
        "EPS seleccionadas en el panel: Savia Salud (savia), EPS Sura (sura).",
    )
    assert m.recibido[0][2:] == [
        MensajeConversacion("usuario", "Primera"),
        MensajeConversacion("asistente", "Respuesta"),
        MensajeConversacion("usuario", "Segunda"),
    ]


@pytest.mark.parametrize(
    "cuerpo_prueba",
    [
        cuerpo(("usuario", "Hola"), epsSeleccionadas=[]),
        cuerpo(("usuario", "Hola")),
    ],
)
def test_eps_vacia_u_omitida(cliente: TestClient, cuerpo_prueba: dict):
    m = ModeloFalso([paso_texto("Ok")])
    cliente.app.state.modelo_chat = m
    r = cliente.post(CHAT, json=cuerpo_prueba)
    assert r.status_code == 200
    assert len([e for e in m.recibido[0] if getattr(e, "rol", "") == "sistema"]) == 1


@pytest.mark.parametrize(
    "cuerpo_prueba",
    [{"mensajes": []}, cuerpo(*[("usuario", "Hola")] * 13)],
)
def test_mensajes_vacia_o_trece(cliente: TestClient, cuerpo_prueba: dict):
    r = cliente.post(CHAT, json=cuerpo_prueba)
    assert r.status_code == 400
    assert all(e["campo"].startswith("body.mensajes") for e in r.json()["errores"])


def test_sin_mensajes(cliente: TestClient):
    r = cliente.post(CHAT, json={})
    assert r.status_code == 400
    assert all(e["campo"].startswith("body.mensajes") for e in r.json()["errores"])


def test_texto_mil_y_mil_uno(cliente: TestClient):
    cliente.app.state.modelo_chat = ModeloFalso([paso_texto("Ok")])
    assert cliente.post(CHAT, json=cuerpo(("usuario", "a" * 1000))).status_code == 200
    r = cliente.post(CHAT, json=cuerpo(("usuario", "a" * 1001)))
    assert r.status_code == 400
    assert any(e["campo"] == "body.mensajes.0.texto" for e in r.json()["errores"])


def test_rol_invalido(cliente: TestClient):
    r = cliente.post(CHAT, json=cuerpo(("sistema", "Hola")))
    assert r.status_code == 400
    assert all(e["campo"].startswith("body.mensajes.0") for e in r.json()["errores"])


@pytest.mark.parametrize(
    "cuerpo_prueba",
    [cuerpo(("usuario", "Hola"), ("asistente", "Hola")), cuerpo(("usuario", "   "))],
)
def test_ultimo_no_es_usuario(cliente: TestClient, cuerpo_prueba: dict):
    r = cliente.post(CHAT, json=cuerpo_prueba)
    assert r.status_code == 400
    assert r.json()["errores"] == [{"campo": "body.mensajes", "mensaje": ERR_ULTIMO}]


def test_anterior_vacio_no_llega_al_modelo(cliente: TestClient):
    m = ModeloFalso([paso_texto("Ok")])
    cliente.app.state.modelo_chat = m
    r = cliente.post(CHAT, json=cuerpo(("usuario", ""), ("usuario", "Hola")))
    assert r.status_code == 200
    assert m.recibido[0][1:] == [MensajeConversacion("usuario", "Hola")]


def test_asistente_largo_en_historial(cliente: TestClient):
    cliente.app.state.modelo_chat = ModeloFalso([paso_texto("Ok")])
    r = cliente.post(CHAT, json=cuerpo(("asistente", "a" * 1001), ("usuario", "Hola")))
    assert r.status_code == 400


def test_eps_null(cliente: TestClient):
    r = cliente.post(CHAT, json=cuerpo(("usuario", "Hola"), epsSeleccionadas=None))
    assert r.status_code == 400
    assert all(e["campo"].startswith("body.epsSeleccionadas") for e in r.json()["errores"])


@pytest.mark.parametrize("valor", [None, ["sura"]])
def test_clave_snake_fuera_de_contrato_ignorada(cliente: TestClient, valor):
    m = ModeloFalso([paso_texto("Ok")])
    cliente.app.state.modelo_chat = m
    r = cliente.post(CHAT, json=cuerpo(("usuario", "Hola"), eps_seleccionadas=valor))
    assert r.status_code == 200
    assert len([e for e in m.recibido[0] if getattr(e, "rol", "") == "sistema"]) == 1
    assert not any("EPS seleccionadas" in getattr(e, "texto", "") for e in m.recibido[0])


def test_eps_desconocida(cliente: TestClient):
    r = cliente.post(CHAT, json=cuerpo(("usuario", "Hola"), epsSeleccionadas=["savia", "otra"]))
    assert r.status_code == 400
    assert r.json()["errores"] == [
        {"campo": "body.epsSeleccionadas", "mensaje": "Hay una EPS que no existe."}
    ]


def test_eps_repetida(cliente: TestClient):
    r = cliente.post(CHAT, json=cuerpo(("usuario", "Hola"), epsSeleccionadas=["sura", "sura"]))
    assert r.status_code == 400
    assert r.json()["errores"] == [
        {"campo": "body.epsSeleccionadas", "mensaje": "Hay EPS repetidas."}
    ]


def test_campo_extra_ignorado(cliente: TestClient):
    cliente.app.state.modelo_chat = ModeloFalso([paso_texto("Ok")])
    r = cliente.post(CHAT, json=cuerpo(("usuario", "Hola"), claveRara=1))
    assert r.status_code == 200


def test_400_no_llama_ni_repite(cliente: TestClient):
    m = ModeloFalso([paso_texto("Ok")])
    cliente.app.state.modelo_chat = m
    r = cliente.post(CHAT, json=cuerpo(("valor-secreto", "Hola")))
    assert r.status_code == 400
    assert m.recibido == []
    assert "valor-secreto" not in r.text

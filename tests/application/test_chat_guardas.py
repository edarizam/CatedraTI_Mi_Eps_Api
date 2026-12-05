"""Pruebas de las guardas del servicio del chat: ocultar datos y verificar cifras (spec 008, T3)."""

import asyncio
import json
import logging

import pytest
from fakes import RepositorioFalso
from fakes_chat import ModeloFalso, paso_llamadas, paso_texto

from app.application.chat import ServicioChat
from app.application.ficha import ServicioFicha
from app.application.herramientas_chat import HerramientasChat
from app.application.panorama import ServicioPanorama
from app.application.puertos import MensajeConversacion
from app.application.respuesta_chat import respaldo


@pytest.fixture
def repo():
    return RepositorioFalso()


@pytest.fixture
def herramientas(repo):
    return HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo))


def u(texto):
    return MensajeConversacion("usuario", texto)


def a(texto):
    return MensajeConversacion("asistente", texto)


def correr(servicio, mensajes, eps=()):
    return asyncio.run(servicio.responder(mensajes, eps))


def test_oculta_en_todos_los_mensajes(herramientas):
    m = ModeloFalso([paso_texto("Listo")])
    correr(
        ServicioChat(m, herramientas),
        (u("mi correo es ana@x.com"), a("Tu cédula 1036123456"), u("cédula 1.036.123.456")),
    )
    assert m.recibido[0][1:] == [
        u("mi correo es [oculto]"),
        a("Tu cédula [oculto]"),
        u("cédula [oculto]"),
    ]


def test_cifra_inventada_es_respaldo(herramientas):
    m = ModeloFalso([paso_texto("La tasa es 512,7 en 2026-S1.")])
    resultado = correr(ServicioChat(m, herramientas), (u("¿Tasa de Savia?"),))
    assert resultado == respaldo()


def test_cifra_de_herramienta_pasa(herramientas):
    contenido = herramientas.ejecutar("ranking", {}).contenido
    datos = json.loads(contenido)
    tasa = next(p["texto"] for p in datos["ranking"] if any(c.isdigit() for c in p["texto"]))
    m = ModeloFalso(
        [
            paso_llamadas(("ranking", {})),
            paso_texto(f"La tasa más alta es {tasa} en {datos['semestre']}."),
        ]
    )
    resultado = correr(ServicioChat(m, herramientas), (u("¿Ranking?"),))
    assert resultado.generado_por == "ia"


def test_numero_del_usuario_pasa(herramientas):
    m = ModeloFalso([paso_texto("Tu hijo de 15 años puede reclamar.")])
    resultado = correr(
        ServicioChat(m, herramientas),
        (u("A mi hijo de 15 años le negaron un medicamento"),),
    )
    assert resultado.generado_por == "ia"


def test_numero_ocultado_no_cuenta(herramientas):
    m = ModeloFalso([paso_texto("Tu cédula 1036123456 quedó registrada.")])
    resultado = correr(ServicioChat(m, herramientas), (u("mi cédula es 1036123456"),))
    assert resultado == respaldo()


def test_cifra_de_turno_anterior_no_cuenta(herramientas):
    m = ModeloFalso([paso_texto("Sí, 512,7 es alta.")])
    resultado = correr(
        ServicioChat(m, herramientas),
        (u("¿Tasa de Savia?"), a("La tasa es 512,7 en 2026-S1."), u("¿Y eso es mucho?")),
    )
    assert resultado == respaldo()


def test_cifra_mixta_del_usuario_no_rompe(herramientas):
    m = ModeloFalso([paso_texto("Claro.")])
    resultado = correr(ServicioChat(m, herramientas), (u("me cobraron $1,200.5"),))
    assert resultado.generado_por == "ia"


def test_cifra_mixta_del_modelo_es_respaldo(herramientas, caplog):
    m = ModeloFalso([paso_texto("Son 2,892.394 afiliados")])
    with caplog.at_level(logging.DEBUG):
        resultado = correr(ServicioChat(m, herramientas), (u("¿Cuántos afiliados?"),))
    assert resultado == respaldo()
    assert "causa=cifra-no-verificada" in caplog.text


def test_logs_cifra_no_verificada(herramientas, caplog):
    m = ModeloFalso([paso_texto("Son 987,6 reclamos.")])
    with caplog.at_level(logging.DEBUG):
        resultado = correr(
            ServicioChat(m, herramientas),
            (u("mi correo es ana@x.com y mi cédula 1036123456"),),
        )
    assert resultado == respaldo()
    assert "causa=cifra-no-verificada" in caplog.text
    assert "ana@x.com" not in caplog.text
    assert "1036123456" not in caplog.text
    assert "[oculto]" not in caplog.text
    assert "987,6" not in caplog.text
    assert "Son " not in caplog.text

import asyncio
import dataclasses

import pytest
from fakes_chat import ModeloFalso, paso_llamadas, paso_texto

from app.application.puertos import (
    LlamadaHerramienta,
    MensajeConversacion,
    ModeloChat,
    PasoModelo,
)


def test_modelo_falso_cumple_el_puerto():
    assert isinstance(ModeloFalso(), ModeloChat)
    assert not isinstance(object(), ModeloChat)


def test_paso_sin_crudo_es_none():
    assert PasoModelo(texto="hola", llamadas=()).crudo is None


def test_mensaje_inmutable():
    mensaje = MensajeConversacion("usuario", "hola")
    with pytest.raises(dataclasses.FrozenInstanceError):
        mensaje.texto = "otro"  # type: ignore[misc]


def test_modelo_falso_devuelve_y_guarda():
    m = ModeloFalso([paso_texto("x")])
    resultado = asyncio.run(m.paso([MensajeConversacion("usuario", "hola")]))
    assert resultado == paso_texto("x")
    assert m.recibido == [[MensajeConversacion("usuario", "hola")]]


def test_modelo_falso_lanza_excepcion():
    m = ModeloFalso([RuntimeError("x")])
    with pytest.raises(RuntimeError):
        asyncio.run(m.paso([]))


def test_paso_llamadas():
    paso = paso_llamadas(("ranking", {}))
    assert paso.llamadas == (LlamadaHerramienta("ranking-0", "ranking", {}),)
    assert paso.texto == ""

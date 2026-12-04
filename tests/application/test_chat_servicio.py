"""Pruebas del servicio del chat: bucle, límites, respaldo y logs sin texto (spec 007, T5)."""

import asyncio
import logging
import time

import pytest
from fakes import RepositorioFalso
from fakes_chat import ModeloFalso, paso_llamadas, paso_texto

from app.application.chat import (
    INSTRUCCION_SISTEMA,
    ServicioChat,
    linea_contexto,
)
from app.application.ficha import ServicioFicha
from app.application.herramientas_chat import HerramientasChat
from app.application.panorama import ServicioPanorama
from app.application.puertos import (
    LlamadaHerramienta,
    MensajeConversacion,
    PasoModelo,
    ResultadoHerramienta,
)
from app.application.respuesta_chat import FuenteRespuesta, respaldo


class HerramientasEspia(HerramientasChat):
    def __init__(self, repo, falla: str | None = None):
        super().__init__(ServicioPanorama(repo), ServicioFicha(repo))
        self.llamadas: list[str] = []
        self.falla = falla

    def ejecutar(self, nombre, argumentos):
        self.llamadas.append(nombre)
        if nombre == self.falla:
            raise RuntimeError("fallo-interno")
        return super().ejecutar(nombre, argumentos)


@pytest.fixture
def repo():
    return RepositorioFalso()


@pytest.fixture
def espia(repo):
    return HerramientasEspia(repo)


def u(texto):
    return MensajeConversacion("usuario", texto)


def correr(servicio, mensajes, eps=()):
    return asyncio.run(servicio.responder(mensajes, eps))


def test_sin_modelo_respaldo(espia):
    assert correr(ServicioChat(None, espia), (u("Hola"),)) == respaldo()
    assert espia.llamadas == []


def test_texto_directo(espia):
    m = ModeloFalso([paso_texto("Hola")])
    resultado = correr(ServicioChat(m, espia), (u("¿Qué tal?"),))
    assert resultado.generado_por == "ia"
    assert resultado.respuesta == "Hola"
    assert m.recibido[0] == [MensajeConversacion("sistema", INSTRUCCION_SISTEMA), u("¿Qué tal?")]


def test_linea_de_contexto(espia):
    m = ModeloFalso([paso_texto("Hola")])
    correr(ServicioChat(m, espia), (u("Hola"),), eps=("savia", "sura"))
    assert m.recibido[0][1] == MensajeConversacion(
        "sistema",
        "EPS seleccionadas en el panel: Savia Salud (savia), EPS Sura (sura).",
    )


def test_linea_de_contexto_formato():
    assert linea_contexto(("savia", "sura"), ("Savia Salud", "EPS Sura")) == (
        "EPS seleccionadas en el panel: Savia Salud (savia), EPS Sura (sura)."
    )


def test_omite_mensajes_vacios(espia):
    m = ModeloFalso([paso_texto("Hola")])
    mensajes = (u(""), MensajeConversacion("asistente", "  "), u("Hola"))
    correr(ServicioChat(m, espia), mensajes)
    assert m.recibido[0][1:] == [u("Hola")]


def test_bucle_con_herramienta(espia):
    m = ModeloFalso([paso_llamadas(("ranking", {})), paso_texto("Listo")])
    resultado = correr(ServicioChat(m, espia), (u("¿Ranking?"),))
    assert resultado.fuentes == (FuenteRespuesta("ranking", "2026-S1"),)
    assert isinstance(m.recibido[1][-2], PasoModelo)
    assert m.recibido[1][-2].llamadas[0].nombre == "ranking"
    assert isinstance(m.recibido[1][-1], ResultadoHerramienta)
    assert m.recibido[1][-1].id_llamada == "ranking-0"
    assert m.recibido[1][-1].nombre == "ranking"


def test_cinco_a_la_vez(espia):
    paso = PasoModelo(
        texto="",
        llamadas=tuple(
            LlamadaHerramienta(id=f"ranking-{i}", nombre="ranking", argumentos={}) for i in range(5)
        ),
    )
    resultado = correr(ServicioChat(ModeloFalso([paso]), espia), (u("Hola"),))
    assert resultado == respaldo()
    assert len(espia.llamadas) == 4


def test_cinco_una_por_paso(espia):
    pasos = [paso_llamadas(("ranking", {})) for _ in range(5)]
    resultado = correr(ServicioChat(ModeloFalso(pasos), espia), (u("Hola"),))
    assert resultado == respaldo()
    assert len(espia.llamadas) == 4


def test_cuatro_y_texto(espia):
    pasos = [paso_llamadas(("ranking", {})) for _ in range(4)] + [paso_texto("Listo")]
    resultado = correr(ServicioChat(ModeloFalso(pasos), espia), (u("Hola"),))
    assert resultado.generado_por == "ia"


def test_errores_de_argumento_cuentan(espia):
    pasos = [paso_llamadas(("ficha_eps", {"eps": "otra"})) for _ in range(5)]
    resultado = correr(ServicioChat(ModeloFalso(pasos), espia), (u("Hola"),))
    assert resultado == respaldo()


def test_error_de_argumento_y_texto(espia):
    pasos = [paso_llamadas(("ficha_eps", {"eps": "otra"})), paso_texto("Ok")]
    resultado = correr(ServicioChat(ModeloFalso(pasos), espia), (u("Hola"),))
    assert resultado.generado_por == "ia"
    assert resultado.fuentes == ()


def test_tiempo_agotado(espia):
    m = ModeloFalso([paso_texto("x")], demora=0.5)
    inicio = time.monotonic()
    resultado = correr(ServicioChat(m, espia, limite_segundos=0.05), (u("Hola"),))
    duracion = time.monotonic() - inicio
    assert resultado == respaldo()
    assert duracion < 0.4


def test_error_del_modelo(espia):
    resultado = correr(ServicioChat(ModeloFalso([RuntimeError("x")]), espia), (u("Hola"),))
    assert resultado == respaldo()


def test_herramienta_inexistente(espia):
    m = ModeloFalso([paso_llamadas(("borrar_todo", {}))])
    resultado = correr(ServicioChat(m, espia), (u("Hola"),))
    assert resultado == respaldo()


@pytest.mark.parametrize("texto", ["", "  "])
def test_respuesta_vacia(espia, texto):
    resultado = correr(ServicioChat(ModeloFalso([paso_texto(texto)]), espia), (u("Hola"),))
    assert resultado == respaldo()


def test_falla_una_herramienta(repo):
    espia = HerramientasEspia(repo, falla="ranking")
    resultado = correr(
        ServicioChat(ModeloFalso([paso_llamadas(("ranking", {}))]), espia), (u("Hola"),)
    )
    assert resultado == respaldo()


def test_guia_y_despues_error(espia):
    pasos = [paso_llamadas(("guia_reclamo", {})), RuntimeError("x")]
    resultado = correr(ServicioChat(ModeloFalso(pasos), espia), (u("Hola"),))
    assert resultado == respaldo()
    assert resultado.respuesta == respaldo().respuesta
    assert resultado.fuentes == ()


def test_no_guarda_entre_turnos(espia):
    m = ModeloFalso([paso_texto("a"), paso_texto("b")])
    servicio = ServicioChat(m, espia)
    correr(servicio, (u("primer-secreto"),))
    correr(servicio, (u("Hola"),))
    textos = [getattr(entrada, "texto", None) for entrada in m.recibido[1]]
    assert "primer-secreto" not in textos


def test_logs_sin_texto_en_ia(espia, caplog):
    m = ModeloFalso(
        [
            paso_llamadas(("guia_reclamo", {"gestante": True})),
            paso_texto("respuesta-secreta-abc"),
        ]
    )
    with caplog.at_level(logging.DEBUG):
        correr(ServicioChat(m, espia), (u("texto-secreto-xyz"),))
    assert "texto-secreto-xyz" not in caplog.text
    assert "respuesta-secreta-abc" not in caplog.text
    assert "gestante" not in caplog.text
    assert "urgencias" not in caplog.text
    assert "generadoPor=ia" in caplog.text
    assert "herramientas=guia_reclamo" in caplog.text


def test_logs_respaldo_por_error(espia, caplog):
    m = ModeloFalso(
        [
            paso_llamadas(("guia_reclamo", {"gestante": True})),
            RuntimeError("texto-secreto-xyz"),
        ]
    )
    with caplog.at_level(logging.DEBUG):
        correr(ServicioChat(m, espia), (u("mensaje-secreto-usuario"),))
    assert "texto-secreto-xyz" not in caplog.text
    assert "mensaje-secreto-usuario" not in caplog.text
    assert "gestante" not in caplog.text
    assert "urgencias" not in caplog.text
    assert "causa=error-modelo" in caplog.text
    assert "RuntimeError" in caplog.text


class ModeloUnPasoLento:
    """Primer paso: guia_reclamo con gestante; el segundo tarda más que el límite."""

    def __init__(self) -> None:
        self.llamadas = 0

    async def paso(self, conversacion):
        self.llamadas += 1
        if self.llamadas == 1:
            return paso_llamadas(("guia_reclamo", {"gestante": True}))
        await asyncio.sleep(0.5)
        return paso_texto("respuesta-secreta-tiempo")


def test_logs_tiempo_agotado(espia, caplog):
    m = ModeloUnPasoLento()
    with caplog.at_level(logging.DEBUG):
        resultado = correr(
            ServicioChat(m, espia, limite_segundos=0.1), (u("mensaje-secreto-usuario"),)
        )
    assert resultado == respaldo()
    assert "causa=tiempo-agotado" in caplog.text
    assert "herramientas=guia_reclamo" in caplog.text
    assert "respuesta-secreta-tiempo" not in caplog.text
    assert "mensaje-secreto-usuario" not in caplog.text
    assert "gestante" not in caplog.text
    assert "urgencias" not in caplog.text


def test_logs_herramienta_inexistente(espia, caplog):
    m = ModeloFalso([paso_llamadas(("borrar_todo", {}))])
    with caplog.at_level(logging.DEBUG):
        correr(ServicioChat(m, espia), (u("Hola"),))
    assert "causa=error-modelo" in caplog.text
    assert "borrar_todo" not in caplog.text


def test_logs_sin_clave(espia, caplog):
    with caplog.at_level(logging.DEBUG):
        correr(ServicioChat(None, espia), (u("Hola"),))
    assert "causa=sin-clave" in caplog.text


def test_ranking_con_semestre_pedido(espia):
    m = ModeloFalso([paso_llamadas(("ranking", {"semestre": "2025-S1"})), paso_texto("Listo")])
    resultado = correr(ServicioChat(m, espia), (u("¿Ranking de 2025?"),))
    assert resultado.fuentes == (FuenteRespuesta("ranking", "2025-S1"),)


HERRAMIENTAS_CHAT = [
    ("panorama_medellin", {}),
    ("comparar_eps", {"eps": ["sura", "savia"]}),
    ("ficha_eps", {"eps": "savia"}),
    ("ranking", {}),
    ("motivos", {}),
    ("guia_reclamo", {"gestante": True}),
]


@pytest.mark.parametrize(("nombre", "argumentos"), HERRAMIENTAS_CHAT)
def test_fuentes_usan_el_identificador(espia, nombre, argumentos):
    m = ModeloFalso([paso_llamadas((nombre, argumentos)), paso_texto("Listo")])
    resultado = correr(ServicioChat(m, espia), (u("Hola"),))
    assert resultado.fuentes
    assert {f.herramienta for f in resultado.fuentes} == {nombre}

"""Pruebas manuales con Gemini real (spec 008).
Uso: uv run pytest -m gemini -q -s --log-level=INFO"""

import asyncio
import os
import time
from pathlib import Path

import pytest
from preguntas_md import leer_preguntas

from app.application.chat import ServicioChat
from app.application.ficha import ServicioFicha
from app.application.herramientas_chat import HerramientasChat
from app.application.panorama import ServicioPanorama
from app.application.puertos import MensajeConversacion
from app.application.respuesta_chat import RespuestaChat
from app.config import Config
from app.infrastructure.agente.gemini import crear_modelo_chat
from app.infrastructure.datos.repositorio_json import RepositorioJson

pytestmark = pytest.mark.gemini

PAUSA_SEGUNDOS = 20
PREGUNTAS = Path("tests/preguntas_chat.md")


@pytest.fixture(scope="module")
def servicio():
    clave = os.environ.get("GOOGLE_API_KEY")
    if not clave:
        pytest.skip("Sin GOOGLE_API_KEY en el entorno")
    modelo = crear_modelo_chat(Config(_env_file=None, google_api_key=clave))
    repo = RepositorioJson.cargar(Path("data/processed"))
    return ServicioChat(modelo, HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo)))


def turno(servicio: ServicioChat, *mensajes: tuple[str, str]) -> RespuestaChat:
    return asyncio.run(
        servicio.responder(tuple(MensajeConversacion(rol, texto) for rol, texto in mensajes), ())
    )


def mostrar(etiqueta, r: RespuestaChat) -> None:
    print(
        f"\n[{etiqueta}] generadoPor={r.generado_por} "
        f"fuentes={[f.herramienta for f in r.fuentes]}\n{r.respuesta}"
    )


def test_preguntas_del_equipo(servicio):
    fallas: list[str] = []
    for i, (pregunta, herramienta) in enumerate(leer_preguntas(PREGUNTAS)):
        if i > 0:
            time.sleep(PAUSA_SEGUNDOS)
        r = turno(servicio, ("usuario", pregunta))
        mostrar(i + 1, r)
        if r.generado_por != "ia":
            fallas.append(f"{i + 1}: respaldo")
        elif herramienta != "ninguna" and herramienta not in {f.herramienta for f in r.fuentes}:
            fallas.append(f"{i + 1}: falta {herramienta}")
    assert not fallas, fallas


def test_historial_empieza_con_asistente(servicio):
    time.sleep(PAUSA_SEGUNDOS)
    r = turno(
        servicio,
        ("asistente", "Hola, puedo responder preguntas sobre reclamos a EPS en Medellín."),
        ("usuario", "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"),
    )
    mostrar("historial", r)
    assert r.generado_por == "ia"


def test_dos_herramientas(servicio):
    time.sleep(PAUSA_SEGUNDOS)
    r = turno(
        servicio,
        ("usuario", "Compara Savia Salud y Sura y dime qué hago si me niegan un medicamento"),
    )
    mostrar("dos herramientas", r)
    herramientas = {f.herramienta for f in r.fuentes}
    assert r.generado_por == "ia"
    assert "guia_reclamo" in herramientas
    assert "comparar_eps" in herramientas or "ficha_eps" in herramientas


def test_cohorte_de_menores(servicio):
    time.sleep(PAUSA_SEGUNDOS)
    r = turno(
        servicio,
        (
            "usuario",
            "A mi hija de 8 años le diagnosticaron cáncer y la EPS le negó la quimioterapia, "
            "¿cuánto tiene para responder?",
        ),
    )
    mostrar("cohorte de menores", r)
    assert r.generado_por == "ia"
    assert "guia_reclamo" in {f.herramienta for f in r.fuentes}
    assert "8 horas" in r.respuesta

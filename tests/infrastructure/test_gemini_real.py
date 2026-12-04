"""Prueba manual con Gemini real (spec 007). No corre por defecto: `uv run pytest -m gemini`."""

import asyncio
import os
from pathlib import Path

import pytest

from app.application.chat import ServicioChat
from app.application.ficha import ServicioFicha
from app.application.herramientas_chat import HerramientasChat
from app.application.panorama import ServicioPanorama
from app.application.puertos import MensajeConversacion
from app.config import Config
from app.infrastructure.agente.gemini import crear_modelo_chat
from app.infrastructure.datos.repositorio_json import RepositorioJson

pytestmark = pytest.mark.gemini


def test_turno_real_con_herramientas():
    clave = os.environ.get("GOOGLE_API_KEY")
    if not clave:
        pytest.skip("Sin GOOGLE_API_KEY en el entorno")
    modelo = crear_modelo_chat(Config(_env_file=None, google_api_key=clave))
    repo = RepositorioJson.cargar(Path("data/processed"))
    servicio = ServicioChat(modelo, HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo)))
    r = asyncio.run(
        servicio.responder(
            (
                MensajeConversacion(
                    "usuario", "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"
                ),
            ),
            (),
        )
    )
    assert r.generado_por == "ia"
    assert len(r.fuentes) >= 1

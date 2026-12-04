"""Pruebas sin red del adaptador de Gemini (spec 007). Ninguna llama a Google ni lee .env."""

import ast
import asyncio
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from app.application.puertos import (
    LlamadaHerramienta,
    MensajeConversacion,
    PasoModelo,
    ResultadoHerramienta,
)
from app.config import Config
from app.infrastructure.agente.gemini import (
    ModeloGemini,
    a_mensajes,
    crear_modelo_chat,
    texto_de,
)

MODULO = Path(__file__).resolve().parents[2] / "app" / "infrastructure" / "agente" / "gemini.py"


def _modulos(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            modulos.add(nodo.module or "")
    return modulos


def _config(clave: str | None, llm_model: str | None = None) -> Config:
    return Config(_env_file=None, google_api_key=clave, llm_model=llm_model)


def test_sin_clave_no_construye():
    assert crear_modelo_chat(_config(None)) is None
    assert crear_modelo_chat(_config("")) is None


def test_modelo_por_defecto_y_razonamiento_low():
    m = crear_modelo_chat(_config("clave-falsa", llm_model=None))
    assert isinstance(m, ModeloGemini)
    assert m.llm.model.endswith("gemini-3.5-flash-lite")
    assert m.llm.thinking_level == "low"
    assert m.llm.max_retries == 1


def test_modelo_de_llm_model():
    m = crear_modelo_chat(_config("clave-falsa", llm_model="modelo-x"))
    assert m.llm.model.endswith("modelo-x")


def test_texto_de():
    assert texto_de("hola") == "hola"
    contenido = [
        {"type": "thinking", "thinking": "x"},
        {"type": "text", "text": "Hola"},
        {"type": "text", "text": " mundo"},
    ]
    assert texto_de(contenido) == "Hola mundo"
    assert texto_de(["a", {"type": "text", "text": "b"}]) == "ab"
    assert texto_de(None) == ""


def test_a_mensajes():
    crudo = AIMessage(content="", tool_calls=[{"name": "ranking", "args": {}, "id": "c1"}])
    entrada = [
        MensajeConversacion("sistema", "A"),
        MensajeConversacion("sistema", "B"),
        MensajeConversacion("usuario", "Hola"),
        MensajeConversacion("asistente", "Antes"),
        PasoModelo("", (), crudo),
        ResultadoHerramienta("c1", "ranking", "{}"),
    ]
    salida = a_mensajes(entrada)
    assert [type(m) for m in salida] == [
        SystemMessage,
        HumanMessage,
        AIMessage,
        AIMessage,
        ToolMessage,
    ]
    assert salida[0].content == "A\n\nB"
    assert salida[3] is crudo
    assert salida[4].tool_call_id == "c1"
    assert salida[4].content == "{}"


def test_paso_traduce_el_mensaje():
    m = crear_modelo_chat(_config("clave-falsa"))

    class _Falso:
        async def ainvoke(self, mensajes):
            return AIMessage(
                content=[{"type": "text", "text": "Hola"}],
                tool_calls=[{"name": "ranking", "args": {"semestre": "2026-S1"}, "id": "c1"}],
            )

    m._con_herramientas = _Falso()
    p = asyncio.run(m.paso([MensajeConversacion("usuario", "x")]))
    assert p.texto == "Hola"
    assert p.llamadas == (LlamadaHerramienta("c1", "ranking", {"semestre": "2026-S1"}),)
    assert isinstance(p.crudo, AIMessage)


def test_infraestructura_no_importa_http():
    assert not any(m.startswith("app.http") for m in _modulos(MODULO))

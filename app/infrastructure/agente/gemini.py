"""Adaptador del puerto ModeloChat con LangChain y Gemini (spec 007)."""

from collections.abc import Mapping, Sequence
from typing import Any

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_google_genai import ChatGoogleGenerativeAI

from app.application.herramientas_chat import ESQUEMAS_HERRAMIENTAS
from app.application.puertos import (
    EntradaConversacion,
    LlamadaHerramienta,
    MensajeConversacion,
    PasoModelo,
    ResultadoHerramienta,
)
from app.config import Config

MODELO_POR_DEFECTO = "gemini-3.5-flash-lite"
NIVEL_RAZONAMIENTO = "low"
REINTENTOS = 1


def texto_de(contenido: object) -> str:
    """Extrae el texto visible del contenido de un mensaje de Gemini."""
    if isinstance(contenido, str):
        return contenido
    if isinstance(contenido, list):
        partes: list[str] = []
        for bloque in contenido:
            if isinstance(bloque, str):
                partes.append(bloque)
            elif isinstance(bloque, dict) and bloque.get("type") == "text":
                partes.append(str(bloque.get("text", "")))
        return "".join(partes)
    return ""


def a_mensajes(conversacion: Sequence[EntradaConversacion]) -> list[BaseMessage]:
    """Traduce la conversación del puerto a mensajes de LangChain, en orden."""
    sistema = [
        e.texto for e in conversacion if isinstance(e, MensajeConversacion) and e.rol == "sistema"
    ]
    salida: list[BaseMessage] = []
    if sistema:
        salida.append(SystemMessage(content="\n\n".join(sistema)))
    for entrada in conversacion:
        if isinstance(entrada, MensajeConversacion):
            if entrada.rol == "usuario":
                salida.append(HumanMessage(content=entrada.texto))
            elif entrada.rol == "asistente":
                salida.append(AIMessage(content=entrada.texto))
        elif isinstance(entrada, PasoModelo):
            salida.append(entrada.crudo)  # type: ignore[arg-type]
        elif isinstance(entrada, ResultadoHerramienta):
            salida.append(
                ToolMessage(
                    content=entrada.contenido,
                    tool_call_id=entrada.id_llamada,
                    name=entrada.nombre,
                )
            )
    return salida


class ModeloGemini:
    """Un paso del modelo con Gemini y herramientas ya enlazadas."""

    def __init__(
        self, llm: ChatGoogleGenerativeAI, herramientas: Sequence[Mapping[str, Any]]
    ) -> None:
        self.llm = llm
        self._con_herramientas = llm.bind_tools([dict(h) for h in herramientas])

    async def paso(self, conversacion: Sequence[EntradaConversacion]) -> PasoModelo:
        mensaje = await self._con_herramientas.ainvoke(a_mensajes(conversacion))
        llamadas = tuple(
            LlamadaHerramienta(str(c.get("id") or ""), str(c["name"]), dict(c.get("args") or {}))
            for c in mensaje.tool_calls
        )
        return PasoModelo(texto_de(mensaje.content), llamadas, crudo=mensaje)


def crear_modelo_chat(config: Config) -> ModeloGemini | None:
    """Devuelve el modelo, o None si no hay clave (RF-14): no se construye nada."""
    clave = config.google_api_key.get_secret_value() if config.google_api_key else ""
    if clave.strip() == "":
        return None
    llm = ChatGoogleGenerativeAI(
        model=config.llm_model or MODELO_POR_DEFECTO,
        google_api_key=clave,
        thinking_level=NIVEL_RAZONAMIENTO,
        max_retries=REINTENTOS,
    )
    return ModeloGemini(llm, ESQUEMAS_HERRAMIENTAS)

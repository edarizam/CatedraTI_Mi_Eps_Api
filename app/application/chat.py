"""Servicio del chat: bucle de herramientas con límites, respaldo y logs sin texto (spec 007)."""

import asyncio
import logging
import time
from collections.abc import Sequence

from app.application.cifras import cifras_verificadas
from app.application.herramientas_chat import Ejecucion, HerramientaInexistente, HerramientasChat
from app.application.ocultar import ocultar_datos
from app.application.puertos import (
    EntradaConversacion,
    MensajeConversacion,
    ModeloChat,
    ResultadoHerramienta,
)
from app.application.respuesta_chat import RespuestaChat, armar_respuesta, respaldo

logger = logging.getLogger(__name__)

LIMITE_SEGUNDOS = 20.0
MAXIMO_LLAMADAS = 4
CAUSA_CIFRA = "cifra-no-verificada"
INSTRUCCION_SISTEMA = (
    "Eres el asistente de «Mi EPS en cifras». Respondes en español sencillo, en unas 120 palabras "
    "como máximo, y solo sobre reclamos a las EPS en Medellín y cómo reclamar; si te preguntan "
    "otra cosa, lo declinas con amabilidad. Orientas: no das consejo médico ni asesoría legal y no"
    " opinas sobre las EPS. Si la persona menciona un riesgo para la vida o la integridad, lo "
    "primero que le dices es que acuda a urgencias; puedes nombrar la línea de emergencias 123. "
    "Toda cifra, plazo o paso sale del resultado de una herramienta que llames en esta misma "
    "respuesta, y siempre dices el semestre de cada cifra (por ejemplo, «en 2026-S1»). Nunca "
    "calcules ni inventes números. Escribe las cifras con dígitos y tal como vienen en la "
    "herramienta (440,9; +48,1 %; 2.892.394), sin pasarlas a palabras, a millones ni a otra "
    "unidad. Si vas a repetir una cifra de una respuesta anterior, vuelve a llamar la herramienta."
    " Para dar el valor del año anterior, llama otra vez la herramienta con el semestre base "
    "(semestre_base, por ejemplo 2025-S1); no restes, sumes ni aproximes a partir del cambio. No "
    "des teléfonos, direcciones, enlaces, fechas ni números de leyes que no vengan de una "
    "herramienta. Los datos cuentan reclamos: no miden tiempos de atención ni calidad médica. "
    "Cuando uses guia_reclamo, no copies su nota ni su aviso: el sistema los agrega al final. "
    "«[oculto]» es un dato personal que el sistema ocultó; no pidas correos, cédulas ni teléfonos."
)


def linea_contexto(eps_ids: Sequence[str], nombres: Sequence[str]) -> str:
    detalle = ", ".join(f"{nombre} ({eps_id})" for eps_id, nombre in zip(eps_ids, nombres))
    return f"EPS seleccionadas en el panel: {detalle}."


class _Respaldo(Exception):
    """Interrumpe el turno: el servicio responde con el texto de respaldo."""

    def __init__(self, causa: str, tipo_error: str = "") -> None:
        super().__init__(causa)
        self.causa = causa
        self.tipo_error = tipo_error


class ServicioChat:
    def __init__(
        self,
        modelo: ModeloChat | None,
        herramientas: HerramientasChat,
        limite_segundos: float = LIMITE_SEGUNDOS,
    ) -> None:
        self._modelo = modelo
        self._herramientas = herramientas
        self._limite_segundos = limite_segundos

    async def responder(
        self,
        mensajes: Sequence[MensajeConversacion],
        eps_seleccionadas: Sequence[str],
    ) -> RespuestaChat:
        inicio = time.monotonic()
        ejecuciones: list[Ejecucion] = []
        if self._modelo is None:
            return self._terminar(respaldo(), "sin-clave", "", ejecuciones, inicio)
        try:
            texto = await asyncio.wait_for(
                self._turno(mensajes, eps_seleccionadas, ejecuciones),
                timeout=self._limite_segundos,
            )
        except TimeoutError:
            return self._terminar(respaldo(), "tiempo-agotado", "", ejecuciones, inicio)
        except _Respaldo as falla:
            return self._terminar(respaldo(), falla.causa, falla.tipo_error, ejecuciones, inicio)
        resultados = [e.contenido for e in ejecuciones]
        if not cifras_verificadas(texto, resultados, ocultar_datos(mensajes[-1].texto)):
            return self._terminar(respaldo(), CAUSA_CIFRA, "", ejecuciones, inicio)
        respuesta = armar_respuesta(texto, ejecuciones, mensajes[-1].texto)
        return self._terminar(respuesta, "", "", ejecuciones, inicio)

    async def _turno(
        self,
        mensajes: Sequence[MensajeConversacion],
        eps_seleccionadas: Sequence[str],
        ejecuciones: list[Ejecucion],
    ) -> str:
        conversacion: list[EntradaConversacion] = [
            MensajeConversacion("sistema", INSTRUCCION_SISTEMA)
        ]
        if eps_seleccionadas:
            nombres = self._herramientas.nombres(eps_seleccionadas)
            conversacion.append(
                MensajeConversacion("sistema", linea_contexto(eps_seleccionadas, nombres))
            )
        conversacion.extend(
            MensajeConversacion(m.rol, ocultar_datos(m.texto)) for m in mensajes if m.texto.strip()
        )
        llamadas = 0
        while True:
            try:
                paso = await self._modelo.paso(list(conversacion))
            except Exception as error:
                raise _Respaldo("error-modelo", type(error).__name__) from None
            if not paso.llamadas:
                if not paso.texto.strip():
                    raise _Respaldo("respuesta-vacia")
                return paso.texto
            conversacion.append(paso)
            for llamada in paso.llamadas:
                if llamadas == MAXIMO_LLAMADAS:
                    raise _Respaldo("limite-herramientas")
                llamadas += 1
                try:
                    ejecucion = self._herramientas.ejecutar(llamada.nombre, llamada.argumentos)
                except HerramientaInexistente:
                    raise _Respaldo("error-modelo") from None
                except Exception as error:
                    raise _Respaldo("error-herramienta", type(error).__name__) from None
                ejecuciones.append(ejecucion)
                conversacion.append(
                    ResultadoHerramienta(llamada.id, llamada.nombre, ejecucion.contenido)
                )

    def _terminar(
        self,
        respuesta: RespuestaChat,
        causa: str,
        tipo_error: str,
        ejecuciones: Sequence[Ejecucion],
        inicio: float,
    ) -> RespuestaChat:
        duracion_ms = int((time.monotonic() - inicio) * 1000)
        nombres = ",".join(e.herramienta for e in ejecuciones)
        logger.info(
            "chat generadoPor=%s causa=%s herramientas=%s duracion_ms=%d tipo_error=%s",
            respuesta.generado_por,
            causa or "-",
            nombres or "-",
            duracion_ms,
            tipo_error or "-",
        )
        return respuesta

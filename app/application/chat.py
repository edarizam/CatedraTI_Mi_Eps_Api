"""Servicio del chat: bucle de herramientas con límites, respaldo y logs sin texto (spec 007)."""

import asyncio
import logging
import time
from collections.abc import Sequence

from app.application.herramientas_chat import Ejecucion, HerramientaInexistente, HerramientasChat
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
INSTRUCCION_SISTEMA = (
    "Eres el asistente de «Mi EPS en cifras». Respondes en español sencillo y solo sobre "
    "reclamos a las EPS en Medellín y cómo reclamar; si te preguntan otra cosa, lo declinas "
    "con amabilidad. Toda cifra, plazo o paso sale del resultado de una herramienta: nunca "
    "calcules ni inventes números y di siempre el semestre de cada cifra. No das consejo "
    "médico ni asesoría legal. Si la persona menciona un riesgo para la vida o la integridad, "
    "primero indícale acudir a urgencias. Cuando uses guia_reclamo, no copies su nota ni su "
    "aviso: el sistema los agrega al final. Responde en pocas frases."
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
        conversacion.extend(m for m in mensajes if m.texto.strip())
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

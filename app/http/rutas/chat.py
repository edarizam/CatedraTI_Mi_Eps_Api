"""Ruta del chat: valida el cuerpo, llama al servicio y traduce la respuesta."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.application.chat import ServicioChat
from app.application.puertos import MensajeConversacion
from app.domain.entidades import EPS_INCLUIDAS
from app.http.dependencias import obtener_servicio_chat
from app.http.errores import respuesta_problema
from app.http.esquemas import ChatDto, ChatRequest, ChatResponse, ErrorCampoDto, Meta, ProblemaDto
from app.http.parametros import MENSAJE_EPS_DESCONOCIDA, MENSAJE_EPS_REPETIDA

router = APIRouter(prefix="/api/v1", tags=["chat"])

MENSAJE_ULTIMO = "El último mensaje debe ser una pregunta del usuario."
CACHE_CHAT = "no-store"
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemaDto, "description": "Solicitud inválida"},
    429: {"model": ProblemaDto, "description": "Demasiadas solicitudes"},
    500: {"model": ProblemaDto, "description": "Error interno"},
}


def validar_chat(cuerpo: ChatRequest) -> list[ErrorCampoDto]:
    errores: list[ErrorCampoDto] = []
    ultimo = cuerpo.mensajes[-1]
    if ultimo.rol != "usuario" or ultimo.texto.strip() == "":
        errores.append(ErrorCampoDto(campo="body.mensajes", mensaje=MENSAJE_ULTIMO))
    ids = cuerpo.eps_seleccionadas
    if any(eps_id not in EPS_INCLUIDAS for eps_id in ids):
        errores.append(
            ErrorCampoDto(campo="body.epsSeleccionadas", mensaje=MENSAJE_EPS_DESCONOCIDA)
        )
    elif len(set(ids)) != len(ids):
        errores.append(ErrorCampoDto(campo="body.epsSeleccionadas", mensaje=MENSAJE_EPS_REPETIDA))
    return errores


@router.post("/chat", response_model=ChatResponse, responses=RESPUESTAS_ERROR)
async def enviar_chat(
    cuerpo: ChatRequest,
    request: Request,
    response: Response,
    servicio: ServicioChat = Depends(obtener_servicio_chat),
) -> Any:
    errores = validar_chat(cuerpo)
    if errores:
        return respuesta_problema(400, request.url.path, errores=errores)
    resultado = await servicio.responder(
        tuple(MensajeConversacion(m.rol, m.texto) for m in cuerpo.mensajes),
        tuple(cuerpo.eps_seleccionadas),
    )
    response.headers["Cache-Control"] = CACHE_CHAT
    return ChatResponse(
        data=ChatDto.model_validate(asdict(resultado)),
        meta=Meta(datos_hasta=request.app.state.datos_hasta),
    )

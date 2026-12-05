"""Errores de la API como application/problem+json (RFC 9457)."""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.http.esquemas import ErrorCampoDto, ProblemaDto

logger = logging.getLogger(__name__)

TIPO_PROBLEMA = "application/problem+json"
TITULOS: dict[int, str] = {
    400: "Solicitud inválida",
    404: "No encontrado",
    405: "Método no permitido",
    429: "Demasiadas solicitudes",
    500: "Error interno",
}
TITULO_GENERICO = "Error"
DETALLES: dict[int, str] = {
    400: "La solicitud tiene datos inválidos.",
    404: "La ruta pedida no existe.",
    405: "El método no está permitido en esta ruta.",
    429: "Hiciste muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo.",
    500: "Ocurrió un error interno. Intenta de nuevo más tarde.",
}
DETALLE_GENERICO = "No se pudo procesar la solicitud."
MENSAJE_VALOR_OCULTO = "Valor no válido."
DETALLE_CUERPO_FRAMEWORK = "There was an error parsing the body"
RUTA_CHAT = "/api/v1/chat"


def respuesta_problema(
    status: int,
    instance: str,
    detail: str | None = None,
    errores: list[ErrorCampoDto] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    problema = ProblemaDto(
        title=TITULOS.get(status, TITULO_GENERICO),
        status=status,
        detail=detail or DETALLES.get(status, DETALLE_GENERICO),
        instance=instance,
        errores=errores,
    )
    return JSONResponse(
        problema.model_dump(by_alias=True, exclude_none=True),
        status_code=status,
        media_type=TIPO_PROBLEMA,
        headers=headers,
    )


def valores_escalares(valor: object) -> list[str]:
    """Textos de los valores escalares recibidos, recorriendo objetos y listas."""
    if valor is None:
        return []
    if isinstance(valor, dict):
        return [texto for v in valor.values() for texto in valores_escalares(v)]
    if isinstance(valor, (list, tuple)):
        return [texto for x in valor for texto in valores_escalares(x)]
    texto = str(valor)
    return [texto] if texto != "" else []


def errores_de_validacion(error: RequestValidationError) -> list[ErrorCampoDto]:
    resultado: list[ErrorCampoDto] = []
    for e in error.errors():
        campo = ".".join(str(parte) for parte in e["loc"])
        mensaje = e["msg"]
        # Nunca devolver el valor recibido (ni anidado) dentro del mensaje.
        if any(texto in mensaje for texto in valores_escalares(e.get("input"))):
            mensaje = MENSAJE_VALOR_OCULTO
        resultado.append(ErrorCampoDto(campo=campo, mensaje=mensaje))
    return resultado


async def manejar_validacion(request: Request, error: RequestValidationError) -> JSONResponse:
    if any(e.get("type") == "json_invalid" for e in error.errors()):
        return respuesta_problema(400, request.url.path)
    return respuesta_problema(400, request.url.path, errores=errores_de_validacion(error))


def _frase(status: int) -> str | None:
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return None


async def manejar_http(request: Request, error: StarletteHTTPException) -> JSONResponse:
    detalle = error.detail if isinstance(error.detail, str) else None
    if detalle is not None and detalle == _frase(error.status_code):
        detalle = None
    if detalle == DETALLE_CUERPO_FRAMEWORK:
        detalle = None
    return respuesta_problema(
        error.status_code,
        request.url.path,
        detail=detalle,
        headers=error.headers,
    )


class MiddlewareErrores(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            return await call_next(request)
        except Exception as error:
            if request.url.path == RUTA_CHAT:
                # Spec 007, RF-37: solo método, ruta y tipo; nunca el mensaje ni la traza del chat.
                logger.error(
                    "Error no controlado en %s %s: %s",
                    request.method,
                    request.url.path,
                    type(error).__name__,
                )
            else:
                logger.exception("Error no controlado en %s %s", request.method, request.url.path)
            return respuesta_problema(500, request.url.path)


def registrar_errores(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, manejar_validacion)
    app.add_exception_handler(StarletteHTTPException, manejar_http)
    app.add_middleware(MiddlewareErrores)

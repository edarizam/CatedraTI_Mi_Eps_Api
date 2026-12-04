"""Ruta de la ficha de una EPS: lee parámetros, llama al servicio y traduce la respuesta."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.application.ficha import ServicioFicha
from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.panorama import UNIDAD
from app.http.dependencias import obtener_servicio_ficha
from app.http.errores import respuesta_problema
from app.http.esquemas import FichaDto, MetaPanorama, ProblemaDto, RespuestaFicha
from app.http.parametros import DETALLE_SEMESTRE_NO_DISPONIBLE, leer_semestre
from app.http.rutas.panorama import PARAMETRO_SEMESTRE

router = APIRouter(prefix="/api/v1/eps", tags=["ficha"])

CACHE_FICHA = "public, max-age=600"
DETALLE_EPS_NO_EXISTE = "La EPS pedida no existe."
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemaDto, "description": "Solicitud inválida"},
    404: {"model": ProblemaDto, "description": "EPS o semestre no encontrado"},
    500: {"model": ProblemaDto, "description": "Error interno"},
}
PARAMETRO_EPS_ID: dict[str, Any] = {
    "name": "epsId",
    "in": "path",
    "required": True,
    "description": "Identificador de la EPS, por ejemplo savia.",
    "schema": {"type": "string"},
}


@router.get(
    "/{epsId}",
    response_model=RespuestaFicha,
    responses=RESPUESTAS_ERROR,
    openapi_extra={"parameters": [PARAMETRO_EPS_ID, PARAMETRO_SEMESTRE]},
)
def ficha_eps(
    request: Request,
    response: Response,
    servicio: ServicioFicha = Depends(obtener_servicio_ficha),
) -> Any:
    semestre, errores = leer_semestre(request.query_params.get("semestre"))
    if errores:  # RF-4 va antes que RF-3 y RF-5 (RF-6)
        return respuesta_problema(400, request.url.path, errores=errores)
    try:
        ficha = servicio.obtener(request.path_params["epsId"], semestre)
    except EpsDesconocida:
        return respuesta_problema(404, request.url.path, detail=DETALLE_EPS_NO_EXISTE)
    except SemestreNoDisponible:
        return respuesta_problema(404, request.url.path, detail=DETALLE_SEMESTRE_NO_DISPONIBLE)
    response.headers["Cache-Control"] = CACHE_FICHA
    return RespuestaFicha(
        data=FichaDto.model_validate(asdict(ficha)),
        meta=MetaPanorama(datos_hasta=request.app.state.datos_hasta, unidad=UNIDAD),
    )

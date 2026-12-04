"""Rutas del panorama: leen parámetros, llaman al servicio y traducen la respuesta."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.application.modelos_panorama import Panorama
from app.application.panorama import ServicioPanorama
from app.application.puertos import SemestreNoDisponible
from app.domain.panorama import UNIDAD
from app.http.dependencias import obtener_servicio_panorama
from app.http.errores import respuesta_problema
from app.http.esquemas import MetaPanorama, PanoramaDto, ProblemaDto, RespuestaPanorama
from app.http.parametros import DETALLE_SEMESTRE_NO_DISPONIBLE, leer_eps, leer_semestre

router = APIRouter(prefix="/api/v1/panorama", tags=["panorama"])

CACHE_MEDELLIN = "public, max-age=3600"
CACHE_COMPARACION = "public, max-age=600"
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemaDto, "description": "Solicitud inválida"},
    404: {"model": ProblemaDto, "description": "Semestre no disponible"},
    500: {"model": ProblemaDto, "description": "Error interno"},
}
PARAMETRO_SEMESTRE: dict[str, Any] = {
    "name": "semestre",
    "in": "query",
    "required": False,
    "description": "Semestre AAAA-S1 o AAAA-S2; por defecto, el último disponible.",
    "schema": {"type": "string"},
}
PARAMETRO_EPS: dict[str, Any] = {
    "name": "eps",
    "in": "query",
    "required": True,
    "description": "De 1 a 6 EPS separadas por coma, por ejemplo savia,sura.",
    "schema": {"type": "string"},
}


def _respuesta(panorama: Panorama, request: Request) -> RespuestaPanorama:
    return RespuestaPanorama(
        data=PanoramaDto.model_validate(asdict(panorama)),
        meta=MetaPanorama(datos_hasta=request.app.state.datos_hasta, unidad=UNIDAD),
    )


@router.get(
    "/medellin",
    response_model=RespuestaPanorama,
    responses=RESPUESTAS_ERROR,
    openapi_extra={"parameters": [PARAMETRO_SEMESTRE]},
)
def panorama_medellin(
    request: Request,
    response: Response,
    servicio: ServicioPanorama = Depends(obtener_servicio_panorama),
) -> Any:
    semestre, errores = leer_semestre(request.query_params.get("semestre"))
    if errores:
        return respuesta_problema(400, request.url.path, errores=errores)
    try:
        panorama = servicio.medellin(semestre)
    except SemestreNoDisponible:
        return respuesta_problema(404, request.url.path, detail=DETALLE_SEMESTRE_NO_DISPONIBLE)
    response.headers["Cache-Control"] = CACHE_MEDELLIN
    return _respuesta(panorama, request)


@router.get(
    "/comparacion",
    response_model=RespuestaPanorama,
    responses=RESPUESTAS_ERROR,
    openapi_extra={"parameters": [PARAMETRO_EPS, PARAMETRO_SEMESTRE]},
)
def panorama_comparacion(
    request: Request,
    response: Response,
    servicio: ServicioPanorama = Depends(obtener_servicio_panorama),
) -> Any:
    eps_ids, errores_eps = leer_eps(request.query_params.get("eps"))
    semestre, errores_semestre = leer_semestre(request.query_params.get("semestre"))
    errores = errores_eps + errores_semestre
    if errores:
        return respuesta_problema(400, request.url.path, errores=errores)
    try:
        panorama = servicio.comparar(eps_ids, semestre)
    except SemestreNoDisponible:
        return respuesta_problema(404, request.url.path, detail=DETALLE_SEMESTRE_NO_DISPONIBLE)
    response.headers["Cache-Control"] = CACHE_COMPARACION
    return _respuesta(panorama, request)

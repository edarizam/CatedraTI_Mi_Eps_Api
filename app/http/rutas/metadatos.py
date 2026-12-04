"""Ruta de metadatos: fuentes, licencias, periodo, EPS incluidas y límites."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.application.metadatos import armar_metadatos
from app.application.puertos import RepositorioDatos
from app.http.dependencias import obtener_repositorio
from app.http.esquemas import Meta, MetadatosDto, ProblemaDto, RespuestaMetadatos

router = APIRouter(prefix="/api/v1", tags=["metadatos"])

CACHE_METADATOS = "public, max-age=3600"
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    500: {"model": ProblemaDto, "description": "Error interno"},
}


@router.get("/metadatos", response_model=RespuestaMetadatos, responses=RESPUESTAS_ERROR)
def obtener_metadatos(
    request: Request,
    response: Response,
    repositorio: RepositorioDatos = Depends(obtener_repositorio),
) -> Any:
    info = armar_metadatos(repositorio)
    response.headers["Cache-Control"] = CACHE_METADATOS
    return RespuestaMetadatos(
        data=MetadatosDto.model_validate(asdict(info)),
        meta=Meta(datos_hasta=request.app.state.datos_hasta),
    )

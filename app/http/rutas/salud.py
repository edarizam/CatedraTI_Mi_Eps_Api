"""GET /api/v1/salud: estado de la API y fecha de corte de los datos."""

from typing import Any

from fastapi import APIRouter, Request, Response

from app.http.esquemas import Meta, ProblemaDto, RespuestaSalud, SaludDto

router = APIRouter(prefix="/api/v1", tags=["salud"])

RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    500: {"model": ProblemaDto, "description": "Error interno"},
}


@router.get("/salud", response_model=RespuestaSalud, responses=RESPUESTAS_ERROR)
def obtener_salud(request: Request, response: Response) -> RespuestaSalud:
    datos_hasta: str = request.app.state.datos_hasta
    response.headers["Cache-Control"] = "no-store"
    return RespuestaSalud(
        data=SaludDto(estado="ok", version=datos_hasta),
        meta=Meta(datos_hasta=datos_hasta),
    )

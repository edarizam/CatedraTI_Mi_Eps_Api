"""OpenAPI de la app con los errores publicados como application/problem+json (RF-22)."""

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.http.errores import TIPO_PROBLEMA


def openapi_con_problemas(app: FastAPI) -> dict[str, Any]:
    if app.openapi_schema is None:
        esquema = get_openapi(title=app.title, version=app.version, routes=app.routes)
        for operaciones in esquema.get("paths", {}).values():
            for operacion in operaciones.values():
                operacion.get("responses", {}).pop("422", None)  # el 422 se responde como 400
                for codigo, respuesta in operacion.get("responses", {}).items():
                    contenido = respuesta.get("content", {})
                    if codigo[:1] in ("4", "5") and "application/json" in contenido:
                        contenido[TIPO_PROBLEMA] = contenido.pop("application/json")
        # Sin el 422, FastAPI deja sin uso sus esquemas de validación: el front no los tiene.
        esquemas = esquema.get("components", {}).get("schemas", {})
        for huerfano in ("HTTPValidationError", "ValidationError"):
            esquemas.pop(huerfano, None)
        app.openapi_schema = esquema
    return app.openapi_schema

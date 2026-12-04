"""Contrato de la API: esquemas Pydantic con alias camelCase."""

import re
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


def _alias(nombre: str) -> str:
    # to_camel y luego minúscula toda letra que sigue a un dígito: tasa_10k -> tasa10K -> tasa10k
    return re.sub(r"(?<=\d)[A-Z]", lambda m: m.group(0).lower(), to_camel(nombre))


class Esquema(BaseModel):
    model_config = ConfigDict(
        alias_generator=_alias, validate_by_name=True, validate_by_alias=True, frozen=True
    )


class Meta(Esquema):
    datos_hasta: str


T = TypeVar("T")


class Respuesta(Esquema, Generic[T]):
    data: T
    meta: Meta


class SaludDto(Esquema):
    estado: Literal["ok"]
    version: str


class RespuestaSalud(Respuesta[SaludDto]):
    """Respuesta de GET /api/v1/salud."""


class ErrorCampoDto(Esquema):
    campo: str
    mensaje: str


class ProblemaDto(Esquema):
    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str
    errores: list[ErrorCampoDto] | None = None

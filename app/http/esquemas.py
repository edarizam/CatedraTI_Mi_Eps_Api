"""Contrato de la API: esquemas Pydantic con alias camelCase."""

import re
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field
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


class VariacionDto(Esquema):
    porcentaje: float
    texto: str
    tendencia: Literal["sube", "baja", "estable"]


class AlcanceDto(Esquema):
    tipo: Literal["medellin", "comparacion"]
    eps: list[str]


class OpcionSemestreDto(Esquema):
    codigo: str
    etiqueta: str


class IndicadorDto(Esquema):
    serie_id: str
    etiqueta: str
    valor: float | None
    texto: str
    reclamos: int | None
    reclamos_texto: str
    afiliados: int
    afiliados_texto: str
    variacion: VariacionDto | None


class PuestoRankingDto(Esquema):
    eps_id: str
    nombre: str
    posicion: int | None
    valor: float | None
    texto: str
    variacion: VariacionDto | None
    elegida: bool


class PuntoDto(Esquema):
    periodo: str
    etiqueta: str
    semestre: str
    valor: float | None
    texto: str


class SerieDto(Esquema):
    serie_id: str
    etiqueta: str
    puntos: list[PuntoDto]


class MotivoPrincipalDto(Esquema):
    codigo: str
    etiqueta: str
    reclamos: int
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


class SerieMotivosDto(Esquema):
    serie_id: str
    etiqueta: str
    principales: list[MotivoPrincipalDto]
    nota: str | None


class ClasificacionRiesgoDto(Esquema):
    clasificacion: Literal["simple", "priorizado", "vital"]
    etiqueta: str
    reclamos: int | None
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


class SerieRiesgoDto(Esquema):
    serie_id: str
    etiqueta: str
    clasificaciones: list[ClasificacionRiesgoDto]
    nota: str | None


class PanoramaDto(Esquema):
    alcance: AlcanceDto
    titulo: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: list[OpcionSemestreDto]
    indicadores: list[IndicadorDto]
    ranking: list[PuestoRankingDto]
    series: list[SerieDto]
    motivos: list[SerieMotivosDto]
    riesgo: list[SerieRiesgoDto]


class MetaPanorama(Meta):
    unidad: str


class RespuestaPanorama(Esquema):
    """Respuesta de GET /api/v1/panorama/medellin y /api/v1/panorama/comparacion."""

    data: PanoramaDto
    meta: MetaPanorama


class FichaDto(Esquema):
    eps_id: str
    nombre: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: list[OpcionSemestreDto]
    indicador: IndicadorDto
    serie: SerieDto
    motivos: SerieMotivosDto
    motivos_especificos: SerieMotivosDto
    riesgo: SerieRiesgoDto


class RespuestaFicha(Esquema):
    """Respuesta de GET /api/v1/eps/{epsId}."""

    data: FichaDto
    meta: MetaPanorama


class PeriodoDto(Esquema):
    desde: str
    hasta: str
    texto: str


class FuenteDto(Esquema):
    nombre: str
    licencia: str


class EpsIncluidaDto(Esquema):
    eps_id: str
    nombre: str
    afiliados: int
    afiliados_texto: str


class MetadatosDto(Esquema):
    territorio: str
    periodo: PeriodoDto
    semestres: list[OpcionSemestreDto]
    afiliados_descargados: str
    afiliados_descargados_texto: str
    filas_leidas: int
    filas_leidas_texto: str
    fuentes: list[FuenteDto]
    eps: list[EpsIncluidaDto]
    limites: list[str]


class RespuestaMetadatos(Esquema):
    """Respuesta de GET /api/v1/metadatos."""

    data: MetadatosDto
    meta: Meta


class MensajeChat(Esquema):
    rol: Literal["usuario", "asistente"]
    texto: str = Field(max_length=1000)


class ChatRequest(Esquema):
    model_config = ConfigDict(validate_by_name=False)

    mensajes: list[MensajeChat] = Field(min_length=1, max_length=12)
    eps_seleccionadas: list[str] = Field(default_factory=list)


class FuenteChat(Esquema):
    herramienta: str
    semestre: str


class AccionChat(Esquema):
    tipo: Literal["ver-ficha", "comparar"]
    eps: list[str]
    texto: str


class ChatDto(Esquema):
    respuesta: str
    fuentes: list[FuenteChat]
    sugerencias: list[str] = Field(max_length=3)
    accion: AccionChat | None
    generado_por: Literal["ia", "respaldo"]


class ChatResponse(Esquema):
    """Respuesta de POST /api/v1/chat."""

    data: ChatDto
    meta: Meta

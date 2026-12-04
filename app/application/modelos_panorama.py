"""Resultado del servicio de panorama: dataclasses con la misma forma que el contrato."""

from dataclasses import dataclass
from typing import Literal

from app.domain.reglas import Variacion

TipoAlcance = Literal["medellin", "comparacion"]


@dataclass(frozen=True)
class Alcance:
    tipo: TipoAlcance
    eps: tuple[str, ...]


@dataclass(frozen=True)
class OpcionSemestre:
    codigo: str
    etiqueta: str


@dataclass(frozen=True)
class Indicador:
    serie_id: str
    etiqueta: str
    valor: float | None
    texto: str
    reclamos: int | None
    reclamos_texto: str
    afiliados: int
    afiliados_texto: str
    variacion: Variacion | None


@dataclass(frozen=True)
class PuestoRanking:
    eps_id: str
    nombre: str
    posicion: int | None
    valor: float | None
    texto: str
    variacion: Variacion | None
    elegida: bool


@dataclass(frozen=True)
class Punto:
    periodo: str
    etiqueta: str
    semestre: str
    valor: float | None
    texto: str


@dataclass(frozen=True)
class Serie:
    serie_id: str
    etiqueta: str
    puntos: tuple[Punto, ...]


@dataclass(frozen=True)
class MotivoPrincipal:
    codigo: str
    etiqueta: str
    reclamos: int
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


@dataclass(frozen=True)
class SerieMotivos:
    serie_id: str
    etiqueta: str
    principales: tuple[MotivoPrincipal, ...]
    nota: str | None


@dataclass(frozen=True)
class ClasificacionRiesgo:
    clasificacion: str
    etiqueta: str
    reclamos: int | None
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


@dataclass(frozen=True)
class SerieRiesgo:
    serie_id: str
    etiqueta: str
    clasificaciones: tuple[ClasificacionRiesgo, ...]
    nota: str | None


@dataclass(frozen=True)
class Panorama:
    alcance: Alcance
    titulo: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: tuple[OpcionSemestre, ...]
    indicadores: tuple[Indicador, ...]
    ranking: tuple[PuestoRanking, ...]
    series: tuple[Serie, ...]
    motivos: tuple[SerieMotivos, ...]
    riesgo: tuple[SerieRiesgo, ...]

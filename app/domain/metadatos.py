"""Metadatos de los datos publicados: territorio, periodo y fuentes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Fuente:
    nombre: str
    licencia: str


@dataclass(frozen=True)
class Metadatos:
    territorio: str
    desde: str
    hasta: str
    filas_leidas: int
    afiliados_descargados: str
    fuentes: tuple[Fuente, ...]

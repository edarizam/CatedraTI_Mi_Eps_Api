"""Metadatos públicos para "Sobre el proyecto" (spec 005)."""

from dataclasses import dataclass

from app.application.modelos_panorama import OpcionSemestre
from app.application.panorama import opciones_semestre
from app.application.puertos import RepositorioDatos
from app.domain.formato import formatear_entero
from app.domain.metadatos import (
    LIMITES,
    Fuente,
    ordenar_por_nombre,
    texto_fecha,
    texto_periodo,
)


@dataclass(frozen=True)
class Periodo:
    desde: str
    hasta: str
    texto: str


@dataclass(frozen=True)
class EpsIncluida:
    eps_id: str
    nombre: str
    afiliados: int
    afiliados_texto: str


@dataclass(frozen=True)
class MetadatosPublicos:
    territorio: str
    periodo: Periodo
    semestres: tuple[OpcionSemestre, ...]
    afiliados_descargados: str
    afiliados_descargados_texto: str
    filas_leidas: int
    filas_leidas_texto: str
    fuentes: tuple[Fuente, ...]
    eps: tuple[EpsIncluida, ...]
    limites: tuple[str, ...]


def armar_metadatos(repositorio: RepositorioDatos) -> MetadatosPublicos:
    meta = repositorio.metadatos()
    disponibles = repositorio.semestres()
    eps = ordenar_por_nombre(repositorio.eps(disponibles[-1]))
    return MetadatosPublicos(
        territorio=meta.territorio,
        periodo=Periodo(meta.desde, meta.hasta, texto_periodo(meta.desde, meta.hasta)),
        semestres=opciones_semestre(disponibles),
        afiliados_descargados=meta.afiliados_descargados,
        afiliados_descargados_texto=texto_fecha(meta.afiliados_descargados),
        filas_leidas=meta.filas_leidas,
        filas_leidas_texto=formatear_entero(meta.filas_leidas),
        fuentes=meta.fuentes,
        eps=tuple(
            EpsIncluida(e.id, e.nombre, e.afiliados, formatear_entero(e.afiliados)) for e in eps
        ),
        limites=LIMITES,
    )

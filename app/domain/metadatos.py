"""Metadatos de los datos publicados: territorio, periodo, fuentes y límites."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.domain.conteos import semestre_de_periodo
from app.domain.entidades import Eps

MESES_COMPLETOS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
# [0-9] y no \d: \d acepta dígitos de otros alfabetos.
_PATRON_FECHA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
LIMITES: tuple[str, ...] = (
    "Solo incluye reclamos de residentes de Medellín a las seis EPS con 1.000 afiliados "
    "o más, en los regímenes contributivo y subsidiado.",
    "Los afiliados son una foto de noviembre de 2026 y se usan para todos los semestres. "
    "Si una EPS ganó o perdió afiliados, el cambio de su tasa se distorsiona.",
    "Los afiliados superan la población que proyecta el DANE para 2026; las tasas sirven "
    "para comparar EPS, no como porcentaje de la población.",
    "Más reclamos puede reflejar peor servicio o más uso del canal de Supersalud.",
    "No se publican conteos de reclamos entre 1 y 4.",
)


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


def _mes_y_anio(periodo: str) -> str:
    semestre_de_periodo(periodo)  # valida AAAA-MM; lanza ErrorDominio
    return f"{MESES_COMPLETOS[int(periodo[5:]) - 1]} de {periodo[:4]}"


def texto_periodo(desde: str, hasta: str) -> str:
    """'Enero de 2025 a junio de 2026' (005 RF-26)."""
    inicio = _mes_y_anio(desde)
    return f"{inicio[:1].upper()}{inicio[1:]} a {_mes_y_anio(hasta)}"


def texto_fecha(valor: str) -> str:
    """'1 de diciembre de 2026' si es AAAA-MM-DD del calendario; si no, el valor (RF-28)."""
    if _PATRON_FECHA.fullmatch(valor) is None:
        return valor
    try:
        fecha = date.fromisoformat(valor)
    except ValueError:
        return valor
    return f"{fecha.day} de {MESES_COMPLETOS[fecha.month - 1]} de {fecha.year}"


def ordenar_por_nombre(eps: Sequence[Eps]) -> tuple[Eps, ...]:
    """Por nombre ascendente sin distinguir mayúsculas (005 RF-31)."""
    return tuple(sorted(eps, key=lambda e: e.nombre.casefold()))

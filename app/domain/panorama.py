"""Reglas del panorama: Medellín, ranking, motivos principales, riesgo y etiquetas."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TypeVar

from app.domain.conteos import (
    ORDEN_CLASIFICACION,
    ConteoMotivo,
    ConteoMotivoEspecifico,
    ConteoRiesgo,
    MesEps,
    Motivo,
    semestre_de_periodo,
)
from app.domain.entidades import IndicadorEps, Semestre
from app.domain.formato import redondear
from app.domain.reglas import tasa_10k

UNIDAD = "reclamos por cada 10.000 afiliados"
MAXIMO_PRINCIPALES = 5
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
ConteoDeMotivo = TypeVar("ConteoDeMotivo", ConteoMotivo, ConteoMotivoEspecifico)


@dataclass(frozen=True)
class TotalMedellin:
    """Las seis EPS juntas: reclamos (None si alguna es None) y afiliados."""

    reclamos: int | None
    afiliados: int

    @property
    def tasa(self) -> float | None:
        return tasa_10k(self.reclamos, self.afiliados)


def _suma_o_none(valores: Sequence[int | None]) -> int | None:
    if any(v is None for v in valores):
        return None
    return sum(v for v in valores if v is not None)


def total_medellin(indicadores: Sequence[IndicadorEps]) -> TotalMedellin:
    reclamos = _suma_o_none([i.reclamos for i in indicadores])
    return TotalMedellin(reclamos, sum(i.eps.afiliados for i in indicadores))


def meses_medellin(
    meses_por_eps: Sequence[Sequence[MesEps]], afiliados: Mapping[str, int]
) -> list[tuple[str, float | None]]:
    """(periodo, tasa) de las seis EPS juntas; afiliados por código de semestre (RF-25)."""
    por_periodo: dict[str, list[int | None]] = {}
    for meses in meses_por_eps:
        for mes in meses:
            por_periodo.setdefault(mes.periodo, []).append(mes.reclamos)
    resultado: list[tuple[str, float | None]] = []
    for periodo in sorted(por_periodo):
        codigo = semestre_de_periodo(periodo).codigo
        total = TotalMedellin(_suma_o_none(por_periodo[periodo]), afiliados[codigo])
        resultado.append((periodo, total.tasa))
    return resultado


def redondear_tasa(tasa: float | None) -> float | None:
    return None if tasa is None else float(redondear(tasa, 1))


def porcentaje(parte: int | None, total: int | None) -> float | None:
    """Parte sobre el total del semestre, a 1 decimal; None si falta o el total es 0."""
    if parte is None or total is None or total == 0:
        return None
    return float(redondear(parte / total * 100, 1))


def ordenar_ranking(
    indicadores: Sequence[IndicadorEps],
) -> list[tuple[IndicadorEps, int | None]]:
    """Mayor tasa primero; empate por nombre sin mayúsculas; sin tasa al final."""
    con_tasa = [i for i in indicadores if i.tasa is not None]
    sin_tasa = [i for i in indicadores if i.tasa is None]
    con_tasa.sort(key=lambda i: (-(i.tasa or 0.0), i.eps.nombre.casefold()))
    sin_tasa.sort(key=lambda i: i.eps.nombre.casefold())
    puestos: list[tuple[IndicadorEps, int | None]] = [
        (indicador, n) for n, indicador in enumerate(con_tasa, start=1)
    ]
    return puestos + [(indicador, None) for indicador in sin_tasa]


def sumar_motivos(grupos: Sequence[Sequence[ConteoMotivo]]) -> tuple[ConteoMotivo, ...]:
    """Suma por código solo las cifras conocidas; None y ausentes no suman (RF-40)."""
    motivos: dict[str, Motivo] = {}
    sumas: dict[str, int] = {}
    for conteos in grupos:
        for conteo in conteos:
            if conteo.reclamos is None:
                continue
            codigo = conteo.motivo.codigo
            motivos.setdefault(codigo, conteo.motivo)
            sumas[codigo] = sumas.get(codigo, 0) + conteo.reclamos
    return tuple(ConteoMotivo(motivos[codigo], suma) for codigo, suma in sumas.items())


def principales(conteos: Sequence[ConteoDeMotivo]) -> tuple[ConteoDeMotivo, ...]:
    """Hasta 5 motivos con cifra conocida > 0, de más a menos; empate por código (RF-39)."""
    conocidos = [c for c in conteos if c.reclamos is not None and c.reclamos > 0]
    conocidos.sort(key=lambda c: (-(c.reclamos or 0), c.motivo.codigo))
    return tuple(conocidos[:MAXIMO_PRINCIPALES])


def motivos_incompletos(conteos: Sequence[ConteoMotivo], total: int | None) -> bool:
    """True si hay un motivo None o los conocidos suman menos que el total (RF-43a)."""
    if total is None or any(c.reclamos is None for c in conteos):
        return True
    return sum(c.reclamos or 0 for c in conteos) < total


def sumar_riesgo(grupos: Sequence[Sequence[ConteoRiesgo]]) -> tuple[ConteoRiesgo, ...]:
    """Suma por clasificación las cifras conocidas; solo las que tienen alguna (RF-47)."""
    sumas: dict[str, int] = {}
    for conteos in grupos:
        for conteo in conteos:
            if conteo.reclamos is not None:
                clave = conteo.clasificacion
                sumas[clave] = sumas.get(clave, 0) + conteo.reclamos
    return tuple(ConteoRiesgo(c, sumas[c]) for c in ORDEN_CLASIFICACION if c in sumas)


def riesgo_incompleto(conteos: Sequence[ConteoRiesgo]) -> bool:
    """True si alguna de las tres clasificaciones falta o es None (RF-49, RF-49a)."""
    publicadas = {c.clasificacion for c in conteos if c.reclamos is not None}
    return len(publicadas) < len(ORDEN_CLASIFICACION)


def etiqueta_mes(periodo: str) -> str:
    semestre_de_periodo(periodo)  # valida AAAA-MM; lanza ErrorDominio
    return f"{MESES[int(periodo[5:]) - 1]} {periodo[:4]}"


def etiqueta_semestre(semestre: Semestre) -> str:
    nombre = semestre.nombre
    return nombre[:1].upper() + nombre[1:]

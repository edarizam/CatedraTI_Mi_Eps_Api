"""Conteos del dominio: meses, motivos y clasificación de riesgo."""

import re
from dataclasses import dataclass
from typing import Literal

from app.domain.entidades import Eps, Semestre
from app.domain.errores import ErrorDominio
from app.domain.reglas import suprimir, tasa_10k

Clasificacion = Literal["simple", "priorizado", "vital"]
ORDEN_CLASIFICACION: tuple[Clasificacion, ...] = ("simple", "priorizado", "vital")

# [0-9] y no \d: \d acepta dígitos de otros alfabetos.
_PATRON_PERIODO = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")


def semestre_de_periodo(periodo: str) -> Semestre:
    if not isinstance(periodo, str) or _PATRON_PERIODO.fullmatch(periodo) is None:
        raise ErrorDominio("El periodo debe tener la forma AAAA-MM.")
    numero = 1 if int(periodo[5:]) <= 6 else 2
    return Semestre(f"{periodo[:4]}-S{numero}")


@dataclass(frozen=True)
class MesEps:
    eps: Eps
    periodo: str
    reclamos: int | None

    def __post_init__(self) -> None:
        semestre_de_periodo(self.periodo)  # valida la forma
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))

    @property
    def semestre(self) -> Semestre:
        return semestre_de_periodo(self.periodo)

    @property
    def tasa(self) -> float | None:
        return tasa_10k(self.reclamos, self.eps.afiliados)


@dataclass(frozen=True)
class Motivo:
    codigo: str
    etiqueta: str
    texto: str


@dataclass(frozen=True)
class MotivoEspecifico:
    codigo: str
    codigo_general: str
    etiqueta: str
    texto: str


@dataclass(frozen=True)
class ConteoMotivo:
    motivo: Motivo
    reclamos: int | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))


@dataclass(frozen=True)
class ConteoMotivoEspecifico:
    motivo: MotivoEspecifico
    reclamos: int | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))


@dataclass(frozen=True)
class ConteoRiesgo:
    clasificacion: Clasificacion
    reclamos: int | None

    def __post_init__(self) -> None:
        if self.clasificacion not in ORDEN_CLASIFICACION:
            raise ErrorDominio("La clasificación debe ser simple, priorizado o vital.")
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))

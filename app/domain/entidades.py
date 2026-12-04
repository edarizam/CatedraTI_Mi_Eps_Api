"""Entidades del dominio: semestre, EPS e indicador."""

import re
from dataclasses import dataclass

from app.domain.errores import ErrorDominio
from app.domain.reglas import suprimir, tasa_10k

EPS_INCLUIDAS: tuple[str, ...] = (
    "sura",
    "savia",
    "salud-total",
    "nueva-eps",
    "sanitas",
    "coosalud",
)
AFILIADOS_MINIMOS = 1000

# [0-9] y no \d: \d acepta dígitos de otros alfabetos.
_PATRON_SEMESTRE = re.compile(r"[0-9]{4}-S[12]")


@dataclass(frozen=True)
class Semestre:
    codigo: str

    def __post_init__(self) -> None:
        if not isinstance(self.codigo, str) or _PATRON_SEMESTRE.fullmatch(self.codigo) is None:
            raise ErrorDominio("El semestre debe tener la forma AAAA-S1 o AAAA-S2.")

    @property
    def anio(self) -> int:
        return int(self.codigo[:4])

    @property
    def numero(self) -> int:
        return int(self.codigo[-1])

    @property
    def base(self) -> "Semestre":
        return Semestre(f"{self.anio - 1:04d}-S{self.numero}")

    @property
    def nombre(self) -> str:
        orden = "primer" if self.numero == 1 else "segundo"
        return f"{orden} semestre de {self.anio}"

    def __str__(self) -> str:
        return self.codigo


def semestre_base(codigo: str) -> str:
    return Semestre(codigo).base.codigo


@dataclass(frozen=True)
class Eps:
    id: str
    nombre: str
    afiliados: int

    def __post_init__(self) -> None:
        if self.id not in EPS_INCLUIDAS:
            raise ErrorDominio("La EPS no está entre las seis incluidas.")
        if self.afiliados < AFILIADOS_MINIMOS:
            raise ErrorDominio("La EPS debe tener 1.000 afiliados o más.")


@dataclass(frozen=True)
class IndicadorEps:
    eps: Eps
    semestre: Semestre
    reclamos: int | None

    def __post_init__(self) -> None:
        # frozen=True impide self.reclamos = ...; por eso object.__setattr__ (RF-27a)
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))

    @property
    def tasa(self) -> float | None:
        return tasa_10k(self.reclamos, self.eps.afiliados)

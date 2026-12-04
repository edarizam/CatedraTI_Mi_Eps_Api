"""Reglas de cálculo: tasa por 10.000, supresión y variación."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.domain.errores import ErrorDominio
from app.domain.formato import decimal_a_texto, redondear

Tendencia = Literal["sube", "baja", "estable"]
UMBRAL_ESTABLE = Decimal("5.0")


def tasa_10k(reclamos: int | None, afiliados: int) -> float | None:
    if afiliados <= 0:
        raise ErrorDominio("Los afiliados deben ser mayores que 0.")
    if reclamos is None:
        return None
    return reclamos / afiliados * 10_000


def suprimir(conteo: int | None) -> int | None:
    if conteo is None:
        return None
    if conteo < 0:
        raise ErrorDominio("Un conteo no puede ser negativo.")
    if 1 <= conteo <= 4:
        return None
    return conteo


@dataclass(frozen=True)
class Variacion:
    porcentaje: float
    texto: str
    tendencia: Tendencia


def _tendencia(redondeada: Decimal) -> Tendencia:
    if redondeada > UMBRAL_ESTABLE:
        return "sube"
    if redondeada < -UMBRAL_ESTABLE:
        return "baja"
    return "estable"


def variacion(actual: float | None, base: float | None) -> Variacion | None:
    if actual is None or base is None or base == 0:
        return None
    exacta = (actual - base) / base * 100
    redondeada = redondear(exacta, 1)
    signo = "+" if redondeada > 0 else ""
    return Variacion(
        porcentaje=float(redondeada),
        texto=f"{signo}{decimal_a_texto(redondeada)} %",
        tendencia=_tendencia(redondeada),
    )

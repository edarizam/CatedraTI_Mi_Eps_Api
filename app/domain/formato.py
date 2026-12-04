"""Redondeo y textos en formato es-CO."""

from decimal import ROUND_HALF_UP, Decimal


def redondear(valor: float | int, decimales: int) -> Decimal:
    # str(float) da la representación decimal más corta: str(0.35) == "0.35".
    # Decimal(0.35) daría 0.34999999999999997779... y redondearía mal.
    numero = Decimal(str(valor))
    resultado = numero.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
    if resultado == 0:
        resultado = abs(resultado)  # quita el signo de -0.0
    return resultado


def formatear_entero(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def decimal_a_texto(valor: Decimal) -> str:
    signo = "-" if valor < 0 else ""
    entero, fraccion = f"{abs(valor):.1f}".split(".")
    return f"{signo}{formatear_entero(int(entero))},{fraccion}"


def formatear_decimal(valor: float | int) -> str:
    return decimal_a_texto(redondear(valor, 1))


def formatear_conteo(valor: int | None) -> str:
    return "menos de 5" if valor is None else formatear_entero(valor)


def formatear_tasa(valor: float | None) -> str:
    return "sin dato" if valor is None else formatear_decimal(valor)


def formatear_porcentaje(valor: float | None) -> str:
    return "sin dato" if valor is None else f"{formatear_decimal(valor)} %"


def minuscula_inicial(texto: str) -> str:
    return texto[:1].lower() + texto[1:]

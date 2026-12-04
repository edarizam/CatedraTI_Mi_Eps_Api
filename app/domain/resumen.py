"""Frases de resumen del panorama con plantillas fijas."""

from collections.abc import Sequence
from decimal import Decimal

from app.domain.entidades import EPS_INCLUIDAS, IndicadorEps, Semestre
from app.domain.errores import ErrorDominio
from app.domain.formato import (
    formatear_decimal,
    formatear_entero,
    minuscula_inicial,
    redondear,
)
from app.domain.reglas import Variacion

_UNIDAD = "reclamos por cada 10.000 afiliados"
_BANDA = Decimal("5.0")


def resumen_medellin(
    semestre: Semestre, tasa_medellin: float | None, variacion_medellin: Variacion | None
) -> str:
    if tasa_medellin is None:  # RF-31b de 002
        return f"No hay dato de las seis EPS juntas en el {semestre.nombre}."
    inicio = (
        f"En el {semestre.nombre}, las seis EPS juntas tuvieron "
        f"{formatear_decimal(tasa_medellin)} {_UNIDAD}"
    )
    if variacion_medellin is None:
        return f"{inicio}."
    base = semestre.base.nombre
    if variacion_medellin.porcentaje == 0:
        return f"{inicio}, igual que en el {base}."
    palabra = "más" if variacion_medellin.porcentaje > 0 else "menos"
    cifra = variacion_medellin.texto.lstrip("+-")
    return f"{inicio}, {cifra} {palabra} que en el {base}."


def _frase_una_eps(nombre: str, tasa: float, tasa_medellin: float) -> str:
    diferencia = (tasa - tasa_medellin) / tasa_medellin * 100
    banda = redondear(diferencia, 1)  # solo decide la banda
    entero = formatear_entero(int(abs(redondear(diferencia, 0))))  # un solo redondeo (RF-32a)
    if banda > _BANDA:
        return f"{nombre} está {entero} % por encima del total de Medellín."
    if banda < -_BANDA:
        return f"{nombre} está {entero} % por debajo del total de Medellín."
    return f"{nombre} está en línea con el total de Medellín."


def _frase_sin_medellin(nombre: str, tasa: float, semestre: Semestre) -> str:
    # RF-32b de 002: sin tasa de Medellín (None o 0) no se divide
    return f"{nombre} tuvo {formatear_decimal(tasa)} {_UNIDAD} en el {semestre.nombre}."


def resumen_comparacion(
    semestre: Semestre, tasa_medellin: float | None, indicadores: Sequence[IndicadorEps]
) -> str:
    if not 1 <= len(indicadores) <= len(EPS_INCLUIDAS):
        raise ErrorDominio("La comparación necesita de 1 a 6 EPS.")
    ids = [indicador.eps.id for indicador in indicadores]
    if len(set(ids)) != len(ids):
        raise ErrorDominio("La comparación no admite EPS repetidas.")
    con_tasa = [(i, i.tasa) for i in indicadores if i.tasa is not None]
    if not con_tasa:
        if len(indicadores) == 1:
            return f"No hay dato de {indicadores[0].eps.nombre} en el {semestre.nombre}."
        return f"No hay dato de las EPS elegidas en el {semestre.nombre}."
    if len(con_tasa) == 1:
        indicador, tasa = con_tasa[0]
        if tasa_medellin is None or tasa_medellin == 0:
            return _frase_sin_medellin(indicador.eps.nombre, tasa, semestre)
        return _frase_una_eps(indicador.eps.nombre, tasa, tasa_medellin)
    mayor, tasa_mayor = con_tasa[0]
    for indicador, tasa in con_tasa[1:]:
        if tasa > tasa_mayor:  # ">" estricto: en empate se queda la primera (RF-35)
            mayor, tasa_mayor = indicador, tasa
    return (
        f"De las {len(con_tasa)} EPS elegidas, {mayor.eps.nombre} tiene la tasa más alta: "
        f"{formatear_decimal(tasa_mayor)} {_UNIDAD}."
    )


def resumen_ficha(
    semestre: Semestre, nombre: str, total: int | None, motivos: Sequence[tuple[str, str]]
) -> str:
    """Frase de la ficha (005 RF-19 a RF-22); motivos: (etiqueta, porcentaje_texto)."""
    if total is None:  # RF-21 manda sobre RF-22
        return f"No hay dato de {nombre} en el {semestre.nombre}."
    if total == 0 or not motivos:
        return f"No hay motivos con cifra publicada de {nombre} en el {semestre.nombre}."
    etiqueta, texto = motivos[0]
    frase = (
        f"En el {semestre.nombre}, el {texto} de los reclamos a {nombre} "
        f"fueron por {minuscula_inicial(etiqueta)}"
    )
    if len(motivos) == 1:
        return f"{frase}."
    etiqueta_2, texto_2 = motivos[1]
    return f"{frase} y el {texto_2} por {minuscula_inicial(etiqueta_2)}."

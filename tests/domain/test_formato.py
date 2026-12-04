from decimal import Decimal

import pytest

from app.domain.formato import (
    decimal_a_texto,
    formatear_conteo,
    formatear_decimal,
    formatear_entero,
    formatear_porcentaje,
    formatear_tasa,
    minuscula_inicial,
    redondear,
)


def test_redondear_empate_se_aleja_de_cero():
    assert redondear(0.25, 1) == Decimal("0.3")


def test_redondear_usa_representacion_decimal_corta():
    assert redondear(0.35, 1) == Decimal("0.4")
    assert redondear(2.675, 2) == Decimal("2.68")


def test_redondear_empate_negativo():
    assert redondear(-0.25, 1) == Decimal("-0.3")


def test_redondear_a_entero():
    assert redondear(37.5, 0) == Decimal("38")
    assert redondear(37.46, 0) == Decimal("37")


def test_redondear_quita_signo_de_cero():
    assert str(redondear(-0.04, 1)) == "0.0"


def test_redondear_entero_de_entrada():
    assert redondear(246, 1) == Decimal("246.0")


def test_formatear_entero_con_punto_de_miles():
    assert formatear_entero(2892394) == "2.892.394"
    assert formatear_entero(1000) == "1.000"
    assert formatear_entero(999) == "999"
    assert formatear_entero(0) == "0"


def test_formatear_decimal_con_coma():
    assert formatear_decimal(440.876) == "440,9"
    assert formatear_decimal(246) == "246,0"
    assert formatear_decimal(1234.56) == "1.234,6"
    assert formatear_decimal(1234567.89) == "1.234.567,9"


def test_formatear_decimal_empates():
    assert formatear_decimal(0.25) == "0,3"
    assert formatear_decimal(0.35) == "0,4"


def test_formatear_decimal_negativos():
    assert formatear_decimal(-0.7) == "-0,7"
    assert formatear_decimal(-0.04) == "0,0"


def test_decimal_a_texto():
    assert decimal_a_texto(Decimal("-0.7")) == "-0,7"
    assert decimal_a_texto(Decimal("1234.6")) == "1.234,6"
    assert decimal_a_texto(Decimal("0.0")) == "0,0"


def test_formatear_conteo():
    assert formatear_conteo(None) == "menos de 5"
    assert formatear_conteo(2892394) == "2.892.394"


def test_formatear_tasa():
    assert formatear_tasa(None) == "sin dato"
    assert formatear_tasa(440.876) == "440,9"


@pytest.mark.parametrize(
    ("valor", "texto"),
    [(71.5, "71,5 %"), (100.0, "100,0 %"), (0.0, "0,0 %"), (None, "sin dato")],
)
def test_formatear_porcentaje(valor, texto):
    assert formatear_porcentaje(valor) == texto


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Demora en servicios o entregas", "demora en servicios o entregas"),
        ("Otro motivo", "otro motivo"),
        ("", ""),
    ],
)
def test_minuscula_inicial(texto, esperado):
    assert minuscula_inicial(texto) == esperado

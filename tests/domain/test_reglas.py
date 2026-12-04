import math

import pytest

from app.domain.errores import ErrorDominio
from app.domain.reglas import Variacion, suprimir, tasa_10k, variacion


def test_tasa_sin_redondear():
    assert tasa_10k(14672, 493017) == pytest.approx(297.596, abs=1e-3)
    assert tasa_10k(14672, 493017) != 297.6


def test_tasa_con_reclamos_suprimidos():
    assert tasa_10k(None, 493017) is None


def test_tasa_con_afiliados_cero_falla():
    with pytest.raises(ErrorDominio):
        tasa_10k(12, 0)


def test_tasa_con_afiliados_negativos_falla():
    with pytest.raises(ErrorDominio):
        tasa_10k(12, -5)


def test_tasa_sin_reclamos_y_sin_afiliados_falla():
    with pytest.raises(ErrorDominio):
        tasa_10k(None, 0)


@pytest.mark.parametrize("conteo", [1, 2, 3, 4])
def test_suprimir_de_1_a_4(conteo):
    assert suprimir(conteo) is None


@pytest.mark.parametrize("conteo", [0, 5, 2892394])
def test_suprimir_deja_cero_y_cinco_o_mas(conteo):
    assert suprimir(conteo) == conteo


def test_suprimir_null_sigue_null():
    assert suprimir(None) is None


def test_suprimir_negativo_falla():
    with pytest.raises(ErrorDominio):
        suprimir(-3)


def _assert_variacion(resultado, porcentaje, texto, tendencia):
    assert isinstance(resultado, Variacion)
    assert resultado.porcentaje == porcentaje
    assert resultado.texto == texto
    assert resultado.tendencia == tendencia


def test_variacion_savia_sin_redondear_tasas():
    resultado = variacion(tasa_10k(21736, 493017), tasa_10k(14672, 493017))
    _assert_variacion(resultado, 48.1, "+48,1 %", "sube")


def test_variacion_nueva_eps_baja():
    resultado = variacion(tasa_10k(11790, 241341), tasa_10k(16590, 241341))
    assert resultado is not None
    assert resultado.texto == "-28,9 %"
    assert resultado.tendencia == "baja"


def test_variacion_sura_sube():
    resultado = variacion(tasa_10k(41403, 1683162), tasa_10k(37401, 1683162))
    assert resultado is not None
    assert resultado.texto == "+10,7 %"
    assert resultado.tendencia == "sube"


def test_variacion_coosalud_estable():
    resultado = variacion(tasa_10k(1459, 28096), tasa_10k(1392, 28096))
    assert resultado is not None
    assert resultado.texto == "+4,8 %"
    assert resultado.tendencia == "estable"


def test_variacion_salud_total_estable():
    resultado = variacion(tasa_10k(11829, 343465), tasa_10k(11918, 343465))
    assert resultado is not None
    assert resultado.texto == "-0,7 %"
    assert resultado.tendencia == "estable"


def test_variacion_cinco_exacto_es_estable():
    _assert_variacion(variacion(105.0, 100.0), 5.0, "+5,0 %", "estable")
    _assert_variacion(variacion(95.0, 100.0), -5.0, "-5,0 %", "estable")


@pytest.mark.parametrize(
    ("actual", "porcentaje", "texto", "tendencia"),
    [
        (105.04, 5.0, "+5,0 %", "estable"),
        (105.06, 5.1, "+5,1 %", "sube"),
        (94.96, -5.0, "-5,0 %", "estable"),
        (94.94, -5.1, "-5,1 %", "baja"),
    ],
)
def test_tendencia_usa_valor_redondeado(actual, porcentaje, texto, tendencia):
    _assert_variacion(variacion(actual, 100.0), porcentaje, texto, tendencia)


@pytest.mark.parametrize("actual", [99.96, 100.04])
def test_variacion_que_redondea_a_cero(actual):
    resultado = variacion(actual, 100.0)
    assert resultado is not None
    assert resultado.porcentaje == 0.0
    assert math.copysign(1.0, resultado.porcentaje) == 1.0
    assert resultado.texto == "0,0 %"
    assert resultado.tendencia == "estable"


def test_variacion_porcentaje_es_float():
    assert isinstance(variacion(105.0, 100.0).porcentaje, float)


@pytest.mark.parametrize(
    ("actual", "base"),
    [(None, 100.0), (100.0, None), (30.0, 0.0), (0.0, 0.0)],
)
def test_variacion_sin_dato(actual, base):
    assert variacion(actual, base) is None

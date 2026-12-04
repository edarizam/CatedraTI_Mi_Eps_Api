import pytest

from app.domain.entidades import EPS_INCLUIDAS, Eps, IndicadorEps, Semestre
from app.domain.errores import ErrorDominio
from app.domain.reglas import tasa_10k, variacion
from app.domain.resumen import resumen_comparacion, resumen_ficha, resumen_medellin

S1 = Semestre("2026-S1")
TASA_MED = tasa_10k(92396, 2892394)
TASA_MED_BASE = tasa_10k(85238, 2892394)


def test_medellin_sube():
    assert resumen_medellin(S1, TASA_MED, variacion(TASA_MED, TASA_MED_BASE)) == (
        "En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos "
        "por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."
    )


def test_medellin_baja():
    assert resumen_medellin(S1, TASA_MED, variacion(90.0, 100.0)) == (
        "En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos "
        "por cada 10.000 afiliados, 10,0 % menos que en el primer semestre de 2025."
    )


def test_medellin_igual():
    assert resumen_medellin(S1, TASA_MED, variacion(100.02, 100.0)) == (
        "En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos "
        "por cada 10.000 afiliados, igual que en el primer semestre de 2025."
    )


def test_medellin_sin_base():
    assert resumen_medellin(Semestre("2025-S2"), 264.5, None) == (
        "En el segundo semestre de 2025, las seis EPS juntas tuvieron 264,5 reclamos "
        "por cada 10.000 afiliados."
    )


SAVIA = Eps("savia", "Savia Salud", 493017)
NUEVA = Eps("nueva-eps", "Nueva EPS", 241341)
COOSALUD = Eps("coosalud", "Coosalud", 28096)
SANITAS = Eps("sanitas", "Sanitas", 103313)
SURA_MILLON = Eps("sura", "EPS Sura", 1_000_000)


def test_una_eps_por_encima():
    assert resumen_comparacion(S1, TASA_MED, [IndicadorEps(SAVIA, S1, 21736)]) == (
        "Savia Salud está 38 % por encima del total de Medellín."
    )


@pytest.mark.parametrize(
    ("reclamos", "esperado"),
    [
        (13746, "EPS Sura está 37 % por encima del total de Medellín."),
        (10530, "EPS Sura está 5 % por encima del total de Medellín."),
        (10504, "EPS Sura está en línea con el total de Medellín."),
        (10500, "EPS Sura está en línea con el total de Medellín."),
        (9500, "EPS Sura está en línea con el total de Medellín."),
        (9400, "EPS Sura está 6 % por debajo del total de Medellín."),
    ],
)
def test_una_eps_bandas(reclamos, esperado):
    indicador = IndicadorEps(SURA_MILLON, S1, reclamos)
    assert resumen_comparacion(S1, 100.0, [indicador]) == esperado


def test_varias_eps_la_mas_alta():
    indicadores = [IndicadorEps(SAVIA, S1, 21736), IndicadorEps(NUEVA, S1, 11790)]
    assert resumen_comparacion(S1, TASA_MED, indicadores) == (
        "De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: "
        "488,5 reclamos por cada 10.000 afiliados."
    )


def test_varias_eps_ignora_sin_dato():
    indicadores = [
        IndicadorEps(SAVIA, S1, 21736),
        IndicadorEps(NUEVA, S1, 11790),
        IndicadorEps(COOSALUD, S1, None),
    ]
    assert resumen_comparacion(S1, TASA_MED, indicadores) == (
        "De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: "
        "488,5 reclamos por cada 10.000 afiliados."
    )


def test_dos_eps_una_sin_dato_usa_plantilla_de_una():
    indicadores = [IndicadorEps(SAVIA, S1, 21736), IndicadorEps(COOSALUD, S1, None)]
    assert resumen_comparacion(S1, TASA_MED, indicadores) == (
        "Savia Salud está 38 % por encima del total de Medellín."
    )


def test_empate_nombra_la_primera():
    a = Eps("sura", "EPS Sura", 1000)
    b = Eps("savia", "Savia Salud", 1000)
    assert resumen_comparacion(
        S1, TASA_MED, [IndicadorEps(a, S1, 50), IndicadorEps(b, S1, 50)]
    ) == (
        "De las 2 EPS elegidas, EPS Sura tiene la tasa más alta: "
        "500,0 reclamos por cada 10.000 afiliados."
    )
    assert resumen_comparacion(
        S1, TASA_MED, [IndicadorEps(b, S1, 50), IndicadorEps(a, S1, 50)]
    ) == (
        "De las 2 EPS elegidas, Savia Salud tiene la tasa más alta: "
        "500,0 reclamos por cada 10.000 afiliados."
    )


def test_una_eps_sin_dato():
    assert resumen_comparacion(S1, TASA_MED, [IndicadorEps(COOSALUD, S1, None)]) == (
        "No hay dato de Coosalud en el primer semestre de 2026."
    )


def test_una_eps_suprimida_sin_dato():
    assert resumen_comparacion(S1, TASA_MED, [IndicadorEps(COOSALUD, S1, 3)]) == (
        "No hay dato de Coosalud en el primer semestre de 2026."
    )


def test_varias_eps_sin_dato():
    indicadores = [IndicadorEps(COOSALUD, S1, None), IndicadorEps(SANITAS, S1, None)]
    assert resumen_comparacion(S1, TASA_MED, indicadores) == (
        "No hay dato de las EPS elegidas en el primer semestre de 2026."
    )


def test_comparacion_sin_eps_falla():
    with pytest.raises(ErrorDominio):
        resumen_comparacion(S1, TASA_MED, [])


def test_comparacion_mas_de_seis_falla():
    siete = [IndicadorEps(Eps(i, i, 1000), S1, 50) for i in EPS_INCLUIDAS] + [
        IndicadorEps(SAVIA, S1, 50)
    ]
    with pytest.raises(ErrorDominio):
        resumen_comparacion(S1, TASA_MED, siete)


def test_comparacion_repetidas_falla():
    indicadores = [IndicadorEps(SAVIA, S1, 21736), IndicadorEps(SAVIA, S1, 21736)]
    with pytest.raises(ErrorDominio):
        resumen_comparacion(S1, TASA_MED, indicadores)


def test_medellin_sin_tasa():
    assert resumen_medellin(S1, None, None) == (
        "No hay dato de las seis EPS juntas en el primer semestre de 2026."
    )


def test_una_eps_medellin_cero():
    assert resumen_comparacion(S1, 0.0, [IndicadorEps(SAVIA, S1, 21736)]) == (
        "Savia Salud tuvo 440,9 reclamos por cada 10.000 afiliados en el primer semestre de 2026."
    )


def test_una_eps_medellin_none():
    assert resumen_comparacion(S1, None, [IndicadorEps(SAVIA, S1, 21736)]) == (
        "Savia Salud tuvo 440,9 reclamos por cada 10.000 afiliados en el primer semestre de 2026."
    )


def test_varias_eps_medellin_cero():
    indicadores = [IndicadorEps(SAVIA, S1, 21736), IndicadorEps(NUEVA, S1, 11790)]
    assert resumen_comparacion(S1, 0.0, indicadores) == (
        "De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: "
        "488,5 reclamos por cada 10.000 afiliados."
    )


D101 = ("Demora en servicios o entregas", "45,0 %")
D102 = ("Negación de servicios o medicamentos", "42,1 %")
FRASE_DOS = (
    "En el primer semestre de 2026, el 45,0 % de los reclamos a Savia Salud fueron por "
    "demora en servicios o entregas y el 42,1 % por negación de servicios o medicamentos."
)


def test_ficha_dos_motivos():
    assert resumen_ficha(S1, "Savia Salud", 21736, [D101, D102]) == FRASE_DOS


def test_ficha_tres_motivos_usa_dos():
    assert resumen_ficha(S1, "Savia Salud", 21736, [D101, D102, ("Otro motivo", "1,0 %")]) == (
        FRASE_DOS
    )


def test_ficha_un_motivo():
    assert resumen_ficha(S1, "Savia Salud", 21736, [D101]) == (
        "En el primer semestre de 2026, el 45,0 % de los reclamos a Savia Salud fueron por "
        "demora en servicios o entregas."
    )


@pytest.mark.parametrize("motivos", [[D101], []])
def test_ficha_total_none(motivos):
    assert resumen_ficha(S1, "Savia Salud", None, motivos) == (
        "No hay dato de Savia Salud en el primer semestre de 2026."
    )


def test_ficha_total_cero():
    assert resumen_ficha(S1, "Savia Salud", 0, [D101]) == (
        "No hay motivos con cifra publicada de Savia Salud en el primer semestre de 2026."
    )


def test_ficha_sin_motivos():
    assert resumen_ficha(S1, "Savia Salud", 600, []) == (
        "No hay motivos con cifra publicada de Savia Salud en el primer semestre de 2026."
    )


def test_ficha_segundo_semestre():
    assert resumen_ficha(
        Semestre("2025-S2"), "Coosalud", 100, [("Demora en servicios o entregas", "50,0 %")]
    ) == (
        "En el segundo semestre de 2025, el 50,0 % de los reclamos a Coosalud fueron por "
        "demora en servicios o entregas."
    )

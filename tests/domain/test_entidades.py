import pytest

from app.domain.entidades import (
    EPS_INCLUIDAS,
    Eps,
    IndicadorEps,
    Semestre,
    semestre_base,
)
from app.domain.errores import ErrorDominio

SAVIA = Eps("savia", "Savia Salud", 493017)
S1 = Semestre("2026-S1")


@pytest.mark.parametrize("codigo", ["2026-S1", "2025-S2"])
def test_semestre_valido(codigo):
    assert str(Semestre(codigo)) == codigo


@pytest.mark.parametrize("codigo", ["2026-S3", "2026S1", "26-S1", "", " 2026-S1", "2026-s1"])
def test_semestre_invalido(codigo):
    with pytest.raises(ErrorDominio):
        Semestre(codigo)


def test_semestre_base_mismo_semestre_anio_anterior():
    assert semestre_base("2026-S1") == "2025-S1"
    assert semestre_base("2025-S2") == "2024-S2"
    assert Semestre("2026-S1").base == Semestre("2025-S1")


def test_semestre_base_invalido_falla():
    with pytest.raises(ErrorDominio):
        semestre_base("2026-S3")


def test_semestre_nombre():
    assert Semestre("2026-S1").nombre == "primer semestre de 2026"
    assert Semestre("2025-S2").nombre == "segundo semestre de 2025"


def test_semestre_anio_y_numero():
    assert Semestre("2025-S2").anio == 2025
    assert Semestre("2025-S2").numero == 2


def test_eps_incluidas():
    assert EPS_INCLUIDAS == ("sura", "savia", "salud-total", "nueva-eps", "sanitas", "coosalud")


def test_eps_con_mil_afiliados_es_valida():
    assert Eps("savia", "Savia Salud", 1000).afiliados == 1000


def test_eps_fuera_de_las_seis_falla():
    with pytest.raises(ErrorDominio):
        Eps("epm", "EPM", 50000)


def test_eps_con_menos_de_mil_falla():
    with pytest.raises(ErrorDominio):
        Eps("savia", "Savia Salud", 999)


def test_indicador_tasa_sin_redondear():
    assert IndicadorEps(SAVIA, S1, 21736).tasa == pytest.approx(440.877, abs=1e-3)


def test_indicador_suprime_al_crearse():
    indicador = IndicadorEps(SAVIA, S1, 3)
    assert indicador.reclamos is None
    assert indicador.tasa is None


def test_indicador_cinco_se_publica():
    indicador = IndicadorEps(SAVIA, S1, 5)
    assert indicador.reclamos == 5
    assert indicador.tasa == pytest.approx(0.1014, abs=1e-4)


def test_indicador_cero():
    indicador = IndicadorEps(SAVIA, S1, 0)
    assert indicador.reclamos == 0
    assert indicador.tasa == 0.0


def test_indicador_sin_dato():
    indicador = IndicadorEps(SAVIA, S1, None)
    assert indicador.reclamos is None
    assert indicador.tasa is None


def test_indicador_negativo_falla():
    with pytest.raises(ErrorDominio):
        IndicadorEps(SAVIA, S1, -3)

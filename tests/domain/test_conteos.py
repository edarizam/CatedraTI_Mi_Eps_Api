import dataclasses

import pytest

from app.domain.conteos import (
    ORDEN_CLASIFICACION,
    ConteoMotivo,
    ConteoMotivoEspecifico,
    ConteoRiesgo,
    MesEps,
    Motivo,
    MotivoEspecifico,
    semestre_de_periodo,
)
from app.domain.entidades import Eps, Semestre
from app.domain.errores import ErrorDominio
from app.domain.metadatos import Fuente, Metadatos

SAVIA = Eps("savia", "Savia Salud", 100000)


@pytest.mark.parametrize(
    ("periodo", "semestre"),
    [
        ("2025-01", "2025-S1"),
        ("2025-06", "2025-S1"),
        ("2025-07", "2025-S2"),
        ("2026-12", "2026-S2"),
    ],
)
def test_semestre_de_periodo(periodo, semestre):
    assert semestre_de_periodo(periodo) == Semestre(semestre)


@pytest.mark.parametrize("periodo", ["2026-13", "2026-00", "2026-1", "26-01", "2026/01", ""])
def test_periodo_invalido(periodo):
    with pytest.raises(ErrorDominio) as info:
        semestre_de_periodo(periodo)
    assert "AAAA-MM" in str(info.value)


def test_mes_semestre_y_tasa():
    m = MesEps(SAVIA, "2026-01", 100)
    assert m.semestre == Semestre("2026-S1")
    assert m.tasa == pytest.approx(10.0)


def test_mes_suprime():
    assert MesEps(SAVIA, "2026-01", 3).reclamos is None
    assert MesEps(SAVIA, "2026-01", 3).tasa is None
    assert MesEps(SAVIA, "2026-01", None).reclamos is None
    assert MesEps(SAVIA, "2026-01", 0).reclamos == 0


def test_mes_invalido():
    with pytest.raises(ErrorDominio):
        MesEps(SAVIA, "2026-13", 100)
    with pytest.raises(ErrorDominio):
        MesEps(SAVIA, "2026-01", -1)


def test_conteo_motivo_suprime():
    m = Motivo("101", "Demora en servicios o entregas", "TEXTO")
    assert ConteoMotivo(m, 4).reclamos is None
    assert ConteoMotivo(m, 5).reclamos == 5


def test_conteo_especifico_suprime():
    e = MotivoEspecifico("10101", "101", "Falta de oportunidad", "TEXTO")
    assert ConteoMotivoEspecifico(e, 1).reclamos is None
    assert ConteoMotivoEspecifico(e, 120).reclamos == 120
    assert e.codigo_general == "101"


def test_conteo_riesgo():
    assert ConteoRiesgo("vital", 30).reclamos == 30
    assert ConteoRiesgo("simple", 2).reclamos is None
    with pytest.raises(ErrorDominio):
        ConteoRiesgo("VITAL", 30)


def test_orden_clasificacion():
    assert ORDEN_CLASIFICACION == ("simple", "priorizado", "vital")


def test_metadatos_inmutables():
    md = Metadatos(
        "Medellín (05001)",
        "2025-01",
        "2026-06",
        1000,
        "2026-12-01",
        (Fuente("Supersalud", "CC BY 4.0"),),
    )
    assert md.fuentes[0].licencia == "CC BY 4.0"
    with pytest.raises(dataclasses.FrozenInstanceError):
        md.hasta = "x"

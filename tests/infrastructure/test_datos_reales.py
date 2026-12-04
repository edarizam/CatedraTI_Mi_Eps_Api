from pathlib import Path

import pytest

from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.infrastructure.datos.repositorio_json import RepositorioJson


@pytest.fixture(scope="module")
def repo():
    return RepositorioJson.cargar(Path("data/processed"))


def test_semestres_reales(repo):
    assert [s.codigo for s in repo.semestres()] == ["2025-S1", "2025-S2", "2026-S1"]


def test_suma_mensual_igual_al_semestre(repo):
    for semestre in repo.semestres():
        for ind in repo.indicadores(semestre):
            meses = [m for m in repo.meses(ind.eps.id) if m.semestre == semestre]
            assert len(meses) == 6
            assert sum(m.reclamos for m in meses) == ind.reclamos


def test_todo_motivo_tiene_etiqueta(repo):
    for semestre in repo.semestres():
        for eps_id in EPS_INCLUIDAS:
            for c in repo.motivos(eps_id, semestre):
                assert c.motivo.etiqueta != "Otro motivo"
            for c in repo.motivos_especificos(eps_id, semestre):
                assert c.motivo.etiqueta != "Otro motivo"


def test_savia_2026_s1(repo):
    indicadores = repo.indicadores(Semestre("2026-S1"))
    savia = [i for i in indicadores if i.eps.id == "savia"]
    assert len(savia) == 1
    assert savia[0].reclamos == 21736


def test_riesgo_real(repo):
    riesgo = repo.riesgo("nueva-eps", Semestre("2025-S1"))
    assert [(c.clasificacion, c.reclamos) for c in riesgo] == [
        ("simple", 10554),
        ("priorizado", 6006),
        ("vital", 30),
    ]
    coos = repo.riesgo("coosalud", Semestre("2025-S1"))
    assert [(c.clasificacion, c.reclamos) for c in coos] == [("simple", 995)]


def test_metadatos_reales(repo):
    m = repo.metadatos()
    assert m.territorio == "Medellín (05001)"
    assert m.desde == "2025-01"
    assert m.hasta == "2026-06"
    assert m.filas_leidas == 3293183
    assert m.afiliados_descargados == "2026-12-01"
    assert tuple(f.licencia for f in m.fuentes) == ("CC BY 4.0", "CC BY-SA 4.0")

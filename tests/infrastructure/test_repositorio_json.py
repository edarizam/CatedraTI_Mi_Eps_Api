import logging

import pytest
from datos_prueba import datos_minimos, escribir

from app.application.puertos import EpsDesconocida, RepositorioDatos, SemestreNoDisponible
from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.metadatos import Fuente, Metadatos
from app.infrastructure.datos.repositorio_json import RepositorioJson

S = Semestre("2026-S1")


def _repo(tmp_path, datos=None):
    return RepositorioJson.cargar(escribir(tmp_path, datos or datos_minimos()))


def test_cumple_el_puerto(tmp_path):
    assert isinstance(_repo(tmp_path), RepositorioDatos)


def test_semestres_ordenados(tmp_path):
    repo = _repo(tmp_path, datos_minimos(("2026-S1", "2025-S1", "2025-S2")))
    assert [s.codigo for s in repo.semestres()] == ["2025-S1", "2025-S2", "2026-S1"]


def test_eps_en_orden(tmp_path):
    repo = _repo(tmp_path)
    assert [e.id for e in repo.eps(S)] == list(EPS_INCLUIDAS)
    assert repo.eps(S)[1].nombre == "Savia Salud"


def test_afiliados_del_semestre(tmp_path):
    datos = datos_minimos(("2025-S2", "2026-S1"))
    datos["eps_semestre.json"][7]["afiliados"] = 200000
    repo = _repo(tmp_path, datos)
    assert repo.eps(Semestre("2025-S2"))[1].afiliados == 100000
    assert repo.eps(S)[1].afiliados == 200000
    meses = repo.meses("savia")
    assert meses[0].periodo == "2025-07"
    assert meses[0].semestre == Semestre("2025-S2")
    assert meses[0].tasa == pytest.approx(10.0)
    assert meses[-1].periodo == "2026-06"
    assert meses[-1].tasa == pytest.approx(5.0)


def test_tasa_calculada_y_no_leida(tmp_path):
    datos = datos_minimos()
    datos["eps_semestre.json"][1]["tasa_10k"] = 999.9
    indicador = _repo(tmp_path, datos).indicadores(S)[1]
    assert indicador.reclamos == 600
    assert indicador.tasa == pytest.approx(60.0)


def test_indicador_null(tmp_path):
    datos = datos_minimos()
    datos["eps_semestre.json"][1]["reclamos"] = None
    indicador = _repo(tmp_path, datos).indicadores(S)[1]
    assert indicador.reclamos is None
    assert indicador.tasa is None


def test_meses_en_orden(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"].reverse()
    meses = _repo(tmp_path, datos).meses("savia")
    assert [m.periodo for m in meses] == [
        "2026-01",
        "2026-02",
        "2026-03",
        "2026-04",
        "2026-05",
        "2026-06",
    ]
    assert all(m.reclamos == 100 for m in meses)
    assert all(m.semestre == S for m in meses)


def test_mes_null(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = None
    primero = _repo(tmp_path, datos).meses("savia")[0]
    assert primero.reclamos is None
    assert primero.tasa is None


def test_mes_de_1_a_4_se_oculta_con_aviso(tmp_path, caplog):
    caplog.set_level(logging.WARNING)
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = 3
    datos["eps_mes.json"][7]["reclamos"] = 197
    repo = _repo(tmp_path, datos)
    assert repo.meses("savia")[0].reclamos is None
    mensajes = [r.getMessage() for r in caplog.records]
    assert "eps_mes.json, fila 1, campo 'reclamos': conteo de 1 a 4 guardado como null" in mensajes


def test_errores_de_consulta(tmp_path):
    repo = _repo(tmp_path)
    with pytest.raises(EpsDesconocida) as info:
        repo.meses("epm")
    assert info.value.eps_id == "epm"
    with pytest.raises(SemestreNoDisponible) as info:
        repo.indicadores(Semestre("2024-S1"))
    assert info.value.semestre == "2024-S1"
    with pytest.raises(SemestreNoDisponible) as info:
        repo.eps(Semestre("2024-S1"))
    assert info.value.semestre == "2024-S1"


def test_metadatos(tmp_path):
    repo = _repo(tmp_path)
    assert repo.metadatos() == Metadatos(
        "Medellín (05001)",
        "2026-01",
        "2026-06",
        1000,
        "2026-12-01",
        (Fuente("Supersalud", "CC BY 4.0"), Fuente("ADRES", "CC BY-SA 4.0")),
    )


def test_consulta_tras_borrar_archivos(tmp_path):
    repo = _repo(tmp_path)
    antes = (repo.indicadores(S), repo.meses("savia"), repo.metadatos())
    for f in tmp_path.iterdir():
        f.unlink()
    despues = (repo.indicadores(S), repo.meses("savia"), repo.metadatos())
    assert despues == antes

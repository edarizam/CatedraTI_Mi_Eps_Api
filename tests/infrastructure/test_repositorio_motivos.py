import logging

import pytest
from datos_prueba import TEXTO_101, datos_minimos, escribir

from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.conteos import Motivo
from app.domain.entidades import Semestre
from app.infrastructure.datos.repositorio_json import RepositorioJson

S = Semestre("2026-S1")


def _repo(tmp_path, datos=None):
    return RepositorioJson.cargar(escribir(tmp_path, datos or datos_minimos()))


def filas(conteos):
    return [(x.motivo.codigo, x.motivo.etiqueta, x.reclamos) for x in conteos]


def test_motivos_ordenados_con_etiqueta(tmp_path):
    repo = _repo(tmp_path)
    assert filas(repo.motivos("savia", S)) == [
        ("101", "Demora en servicios o entregas", 300),
        ("102", "Negación de servicios o medicamentos", 200),
    ]
    assert repo.motivos("savia", S)[0].motivo.texto == TEXTO_101


def test_motivos_empate_por_codigo(tmp_path):
    datos = datos_minimos()
    datos["motivos.json"][0]["reclamos"] = 300
    repo = _repo(tmp_path, datos)
    assert [x.motivo.codigo for x in repo.motivos("savia", S)] == ["101", "102"]


def test_motivo_null_al_final(tmp_path):
    datos = datos_minimos()
    datos["motivos.json"][1]["reclamos"] = None
    repo = _repo(tmp_path, datos)
    motivos = repo.motivos("savia", S)
    assert [x.motivo.codigo for x in motivos] == ["102", "101"]
    assert motivos[-1].reclamos is None


def test_motivo_de_1_a_4_se_oculta_con_aviso(tmp_path, caplog):
    caplog.set_level(logging.WARNING)
    datos = datos_minimos()
    datos["motivos.json"].append(
        {
            "semestre": "2026-S1",
            "eps_id": "savia",
            "cod_motgen": "202",
            "motivo": "X",
            "reclamos": 3,
        }
    )
    repo = _repo(tmp_path, datos)
    assert filas(repo.motivos("savia", S))[-1] == ("202", "Trato del personal de salud", None)
    mensajes = [r.getMessage() for r in caplog.records]
    assert "motivos.json, fila 2, campo 'reclamos': conteo de 1 a 4 guardado como null" in mensajes


def test_codigo_desconocido_un_solo_aviso(tmp_path, caplog):
    caplog.set_level(logging.WARNING)
    datos = datos_minimos()
    for eps_id in ("sura", "sanitas", "coosalud"):
        datos["motivos.json"].append(
            {
                "semestre": "2026-S1",
                "eps_id": eps_id,
                "cod_motgen": "999",
                "motivo": "MOTIVO NUEVO",
                "reclamos": 10,
            }
        )
    repo = _repo(tmp_path, datos)
    assert repo.motivos("sura", S)[0].motivo == Motivo("999", "Otro motivo", "MOTIVO NUEVO")
    mensajes = [r.getMessage() for r in caplog.records]
    aviso = "motivos.json: el código 999 no tiene etiqueta; se usa 'Otro motivo'"
    assert mensajes.count(aviso) == 1


def test_especificos(tmp_path):
    repo = _repo(tmp_path)
    assert [
        (x.motivo.codigo, x.motivo.codigo_general, x.motivo.etiqueta, x.reclamos)
        for x in repo.motivos_especificos("savia", S)
    ] == [
        (
            "10103",
            "101",
            "Falta de oportunidad en la atención en otros servicios de salud",
            150,
        ),
        ("10101", "101", "Falta de oportunidad en las citas o consultas", 120),
        ("10201", "102", "Negación en la asignación de citas o consultas", 90),
    ]


def test_especifico_texto_de_la_fila(tmp_path):
    datos = datos_minimos()
    datos["motivos_especificos.json"][0]["motivo_especifico"] = "TEXTO DE LA FILA"
    repo = _repo(tmp_path, datos)
    especifico = next(x for x in repo.motivos_especificos("savia", S) if x.motivo.codigo == "10101")
    assert especifico.motivo.texto == "TEXTO DE LA FILA"
    assert especifico.motivo.etiqueta == "Falta de oportunidad en las citas o consultas"


def test_especifico_fuera_del_catalogo(tmp_path, caplog):
    caplog.set_level(logging.WARNING)
    datos = datos_minimos()
    datos["motivos_especificos.json"].append(
        {
            "semestre": "2026-S1",
            "eps_id": "savia",
            "cod_motgen": "405",
            "cod_motesp": "99999",
            "motivo_especifico": "ALGO NUEVO",
            "reclamos": 10,
        }
    )
    repo = _repo(tmp_path, datos)
    especifico = next(x for x in repo.motivos_especificos("savia", S) if x.motivo.codigo == "99999")
    assert especifico.motivo.etiqueta == "Otro motivo"
    assert especifico.motivo.texto == "ALGO NUEVO"
    mensajes = [r.getMessage() for r in caplog.records]
    aviso = "motivos_especificos.json: el código 99999 no tiene etiqueta; se usa 'Otro motivo'"
    assert mensajes.count(aviso) == 1


def test_riesgo_ordenado_y_traducido(tmp_path):
    repo = _repo(tmp_path)
    assert [(c.clasificacion, c.reclamos) for c in repo.riesgo("savia", S)] == [
        ("simple", 400),
        ("priorizado", 150),
        ("vital", 30),
    ]


def test_riesgo_solo_simple(tmp_path):
    datos = datos_minimos()
    datos["riesgo.json"] = [datos["riesgo.json"][1]]
    repo = _repo(tmp_path, datos)
    assert [(c.clasificacion, c.reclamos) for c in repo.riesgo("savia", S)] == [("simple", 400)]


def test_celda_ausente_no_aparece(tmp_path):
    datos = datos_minimos()
    del datos["motivos.json"][0]
    repo = _repo(tmp_path, datos)
    assert [x.motivo.codigo for x in repo.motivos("savia", S)] == ["101"]


def test_eps_sin_filas_devuelve_vacio(tmp_path):
    repo = _repo(tmp_path)
    assert repo.motivos("sura", S) == ()
    assert repo.motivos_especificos("sura", S) == ()
    assert repo.riesgo("sura", S) == ()
    datos = datos_minimos()
    datos["riesgo.json"] = []
    assert _repo(tmp_path, datos).riesgo("savia", S) == ()


@pytest.mark.parametrize("metodo", ["motivos", "motivos_especificos", "riesgo"])
def test_errores_de_consulta(tmp_path, metodo):
    repo = _repo(tmp_path)
    with pytest.raises(EpsDesconocida):
        getattr(repo, metodo)("epm", S)
    with pytest.raises(SemestreNoDisponible):
        getattr(repo, metodo)("savia", Semestre("2024-S1"))


def test_consulta_tras_borrar_archivos(tmp_path):
    repo = _repo(tmp_path)
    antes = (
        repo.motivos("savia", S),
        repo.motivos_especificos("savia", S),
        repo.riesgo("savia", S),
    )
    for f in tmp_path.iterdir():
        f.unlink()
    despues = (
        repo.motivos("savia", S),
        repo.motivos_especificos("savia", S),
        repo.riesgo("savia", S),
    )
    assert despues == antes

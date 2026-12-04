import pytest
from datos_prueba import datos_minimos, escribir

from app.infrastructure.datos.coherencia import periodos_de, revisar_coherencia
from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.lectura import leer_archivos
from app.infrastructure.datos.validacion import revisar_valores

S = "2026-S1"


def _revisar(tmp_path, datos):
    a = leer_archivos(escribir(tmp_path, datos))
    revisar_valores(a)
    revisar_coherencia(a)


def test_datos_minimos_pasan(tmp_path):
    _revisar(tmp_path, datos_minimos())


def test_datos_minimos_con_varios_semestres_pasan(tmp_path):
    _revisar(tmp_path, datos_minimos(("2025-S1", "2025-S2", "2026-S1")))


def test_periodos_de():
    assert periodos_de("2026-S1") == [
        "2026-01",
        "2026-02",
        "2026-03",
        "2026-04",
        "2026-05",
        "2026-06",
    ]
    assert periodos_de("2025-S2")[0] == "2025-07"
    assert periodos_de("2025-S2")[-1] == "2025-12"


def test_falta_eps_en_semestre(tmp_path):
    datos = datos_minimos()
    del datos["eps_semestre.json"][5]
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_semestre.json: falta la EPS coosalud en el semestre 2026-S1" in str(info.value)


def test_falta_mes(tmp_path):
    datos = datos_minimos()
    del datos["eps_mes.json"][35]
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_mes.json: falta el periodo 2026-06 de la EPS coosalud" in str(info.value)


def test_mes_de_semestre_no_disponible(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"].append(
        {"periodo": "2025-07", "eps_id": "sura", "reclamos": 10, "tasa_10k": 1.0}
    )
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_mes.json, fila 36: el semestre 2025-S2 no está disponible" in str(info.value)


@pytest.mark.parametrize("archivo", ["motivos.json", "motivos_especificos.json", "riesgo.json"])
def test_semestre_no_disponible(tmp_path, archivo):
    datos = datos_minimos()
    datos[archivo][0]["semestre"] = "2024-S1"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert f"{archivo}, fila 0: el semestre 2024-S1 no está disponible" in str(info.value)


def test_cruce_con_el_catalogo(tmp_path):
    datos = datos_minimos()
    datos["motivos_especificos.json"][2]["cod_motgen"] = "101"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert (
        "motivos_especificos.json, fila 2: el código 10201 es del motivo general 102 "
        "en el catálogo y la fila dice 101"
    ) in str(info.value)


def test_codigo_fuera_del_catalogo_no_se_cruza(tmp_path):
    datos = datos_minimos()
    datos["motivos_especificos.json"].append(
        {
            "semestre": S,
            "eps_id": "savia",
            "cod_motgen": "405",
            "cod_motesp": "99999",
            "motivo_especifico": "ALGO NUEVO",
            "reclamos": 10,
        }
    )
    _revisar(tmp_path, datos)


def test_suma_mensual_distinta(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = 99
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_mes.json: la suma mensual no coincide con el semestre en savia 2026-S1" in str(
        info.value
    )


def test_mensajes_de_suma_sin_cifras(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = 99
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    mensaje = str(info.value)
    for cifra in ("99", "599", "600"):
        assert cifra not in mensaje


def test_semestre_null_no_se_suma(tmp_path):
    datos = datos_minimos()
    datos["eps_semestre.json"][1]["reclamos"] = None
    datos["eps_mes.json"][1]["reclamos"] = 99
    _revisar(tmp_path, datos)


def test_mes_null_que_supera(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = None
    datos["eps_mes.json"][7]["reclamos"] = 250
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_mes.json: la suma mensual supera el semestre en savia 2026-S1" in str(info.value)


def test_mes_null_que_no_supera(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = None
    _revisar(tmp_path, datos)


def test_motivos_superan_el_total(tmp_path):
    datos = datos_minimos()
    datos["motivos.json"].append(
        {"semestre": S, "eps_id": "savia", "cod_motgen": "201", "motivo": "X", "reclamos": 101}
    )
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "motivos.json: la suma supera el total de la EPS en savia 2026-S1" in str(info.value)


def test_riesgo_supera_el_total(tmp_path):
    datos = datos_minimos()
    datos["riesgo.json"][1]["reclamos"] = 421
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "riesgo.json: la suma supera el total de la EPS en savia 2026-S1" in str(info.value)


def test_suma_usa_valores_antes_de_ocultar(tmp_path):
    datos = datos_minimos()
    datos["motivos.json"].append(
        {"semestre": S, "eps_id": "savia", "cod_motgen": "201", "motivo": "X", "reclamos": 98}
    )
    datos["motivos.json"].append(
        {"semestre": S, "eps_id": "savia", "cod_motgen": "202", "motivo": "Y", "reclamos": 3}
    )
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "motivos.json: la suma supera el total de la EPS en savia 2026-S1" in str(info.value)


def test_especificos_superan_su_general(tmp_path):
    datos = datos_minimos()
    datos["motivos_especificos.json"][0]["reclamos"] = 151
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert (
        "motivos_especificos.json: los específicos superan su motivo general 101 en savia 2026-S1"
    ) in str(info.value)


def test_sin_fila_del_general_no_se_compara(tmp_path):
    datos = datos_minimos()
    del datos["motivos.json"][1]
    datos["motivos_especificos.json"][0]["reclamos"] = 151
    _revisar(tmp_path, datos)


def test_meta_hasta_sin_forma(tmp_path):
    datos = datos_minimos()
    datos["meta.json"]["hasta"] = "junio"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "meta.json, campo 'hasta': no tiene la forma AAAA-MM" in str(info.value)


def test_meta_hasta_distinto(tmp_path):
    datos = datos_minimos()
    datos["meta.json"]["hasta"] = "2026-05"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "meta.json, campo 'hasta': no coincide con el último mes de eps_mes.json" in str(
        info.value
    )


def test_meta_desde_distinto(tmp_path):
    datos = datos_minimos()
    datos["meta.json"]["desde"] = "2026-02"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "meta.json, campo 'desde': no coincide con el primer mes de eps_mes.json" in str(
        info.value
    )

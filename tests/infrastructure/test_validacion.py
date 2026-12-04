import pytest
from datos_prueba import datos_minimos, escribir

from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.lectura import leer_archivos
from app.infrastructure.datos.validacion import (
    es_periodo,
    es_semestre,
    revisar_valores,
)


def _revisar(tmp_path, datos):
    revisar_valores(leer_archivos(escribir(tmp_path, datos)))


CINCO_ARCHIVOS = [
    "eps_semestre.json",
    "eps_mes.json",
    "motivos.json",
    "motivos_especificos.json",
    "riesgo.json",
]


def test_datos_minimos_pasan(tmp_path):
    _revisar(tmp_path, datos_minimos())


@pytest.mark.parametrize("archivo", CINCO_ARCHIVOS)
def test_eps_desconocida(tmp_path, archivo):
    datos = datos_minimos()
    datos[archivo][0]["eps_id"] = "epm"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert f"{archivo}, fila 0, campo 'eps_id': valor no válido" in str(info.value)


@pytest.mark.parametrize(
    "archivo",
    ["eps_semestre.json", "motivos.json", "motivos_especificos.json", "riesgo.json"],
)
def test_semestre_invalido(tmp_path, archivo):
    datos = datos_minimos()
    datos[archivo][0]["semestre"] = "2026-S3"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert f"{archivo}, fila 0, campo 'semestre': valor no válido" in str(info.value)


@pytest.mark.parametrize("archivo", CINCO_ARCHIVOS)
def test_reclamos_negativos(tmp_path, archivo):
    datos = datos_minimos()
    datos[archivo][0]["reclamos"] = -1
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert f"{archivo}, fila 0, campo 'reclamos': valor no válido" in str(info.value)


@pytest.mark.parametrize("periodo", ["2026-13", "2026-1", "26-01"])
def test_periodo_invalido(tmp_path, periodo):
    datos = datos_minimos()
    datos["eps_mes.json"][0]["periodo"] = periodo
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_mes.json, fila 0, campo 'periodo': valor no válido" in str(info.value)


def test_afiliados_menos_de_mil(tmp_path):
    datos = datos_minimos()
    datos["eps_semestre.json"][0]["afiliados"] = 999
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_semestre.json, fila 0, campo 'afiliados': valor no válido" in str(info.value)


def test_afiliados_mil_no_lanza(tmp_path):
    datos = datos_minimos()
    datos["eps_semestre.json"][0]["afiliados"] = 1000
    _revisar(tmp_path, datos)


def test_clasificacion_desconocida(tmp_path):
    datos = datos_minimos()
    datos["riesgo.json"][0]["clasificacion"] = "VITAL"
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "riesgo.json, fila 0, campo 'clasificacion': valor no válido" in str(info.value)


def test_filas_leidas_negativas(tmp_path):
    datos = datos_minimos()
    datos["meta.json"]["filas_leidas"] = -1
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "meta.json, campo 'filas_leidas': valor no válido" in str(info.value)


def test_fila_repetida(tmp_path):
    datos = datos_minimos()
    datos["eps_mes.json"].append(dict(datos["eps_mes.json"][3]))
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "eps_mes.json: las filas 3 y 36 repiten la clave 2026-01/nueva-eps" in str(info.value)


def test_catalogo_repetido(tmp_path):
    datos = datos_minimos()
    datos["catalogo_motivos.json"].append(dict(datos["catalogo_motivos.json"][0]))
    with pytest.raises(ErrorDatos) as info:
        _revisar(tmp_path, datos)
    assert "catalogo_motivos.json: las filas 0 y 3 repiten la clave 10101" in str(info.value)


def test_es_semestre_y_es_periodo():
    assert es_semestre("2026-S1")
    assert not es_semestre("2026-S3")
    assert es_periodo("2026-06")
    assert not es_periodo("2026-13")

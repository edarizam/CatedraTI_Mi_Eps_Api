import traceback

import pytest
from datos_prueba import datos_minimos, escribir

from app.config import Config
from app.infrastructure.datos.errores import ErrorDatos
from app.main import crear_app


def _salida(tmp_path, datos, caplog) -> tuple[str, str]:
    escribir(tmp_path, datos)
    with pytest.raises(ErrorDatos) as info:
        crear_app(Config(_env_file=None, datos_dir=tmp_path))
    texto = "".join(traceback.format_exception(info.value))
    return str(info.value), texto + caplog.text


def test_error_de_tipo_no_muestra_datos(tmp_path, caplog):
    datos = datos_minimos()
    datos["eps_mes.json"][7]["reclamos"] = "12345"
    datos["eps_mes.json"][7]["tasa_10k"] = 777.7
    mensaje, salida = _salida(tmp_path, datos, caplog)
    assert mensaje == "eps_mes.json, fila 7, campo 'reclamos': se esperaba entero o null"
    for prohibido in ["12345", "777.7", "{'", "input_value", "During handling"]:
        assert prohibido not in salida


def test_error_de_suma_no_muestra_datos(tmp_path, caplog):
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = 12345
    mensaje, salida = _salida(tmp_path, datos, caplog)
    assert mensaje == "eps_mes.json: la suma mensual no coincide con el semestre en savia 2026-S1"
    for prohibido in ["12345", "12845"]:
        assert prohibido not in salida


def test_salida_empieza_con_prefijo(tmp_path, caplog):
    datos = datos_minimos()
    datos["eps_mes.json"][1]["reclamos"] = 12345
    _salida(tmp_path, datos, caplog)
    assert "No se pudo arrancar la API: eps_mes.json: la suma mensual" in caplog.text

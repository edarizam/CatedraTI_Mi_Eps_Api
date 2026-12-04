import pytest
from datos_prueba import datos_minimos
from pydantic import ValidationError

from app.infrastructure.datos.esquemas import (
    FilaCatalogo,
    FilaEpsSemestre,
    FilaMes,
    FilaMotivo,
    FilaMotivoEspecifico,
    FilaRiesgo,
    MetaArchivo,
    esperado,
)

MES = {"periodo": "2026-01", "eps_id": "sura", "reclamos": 100, "tasa_10k": 10.0}


def test_datos_minimos_cumplen_los_modelos():
    datos = datos_minimos()
    FilaEpsSemestre.model_validate(datos["eps_semestre.json"][0])
    FilaMes.model_validate(datos["eps_mes.json"][0])
    FilaMotivo.model_validate(datos["motivos.json"][0])
    FilaMotivoEspecifico.model_validate(datos["motivos_especificos.json"][0])
    FilaRiesgo.model_validate(datos["riesgo.json"][0])
    FilaCatalogo.model_validate(datos["catalogo_motivos.json"][0])
    MetaArchivo.model_validate(datos["meta.json"])


def test_reclamos_null_valido():
    assert FilaMes.model_validate({**MES, "reclamos": None}).reclamos is None


@pytest.mark.parametrize("valor", ["5", True, 5.0])
def test_reclamos_no_entero(valor):
    with pytest.raises(ValidationError):
        FilaMes.model_validate({**MES, "reclamos": valor})


def test_reclamos_obligatorio():
    sin_reclamos = {k: v for k, v in MES.items() if k != "reclamos"}
    with pytest.raises(ValidationError) as info:
        FilaMes.model_validate(sin_reclamos)
    assert info.value.errors()[0]["type"] == "missing"


def test_tasa_acepta_entero_y_decimal():
    assert FilaMes.model_validate({**MES, "tasa_10k": 30}).tasa_10k == 30.0
    assert FilaMes.model_validate({**MES, "tasa_10k": 10.5}).tasa_10k == 10.5
    assert FilaMes.model_validate({**MES, "tasa_10k": None}).tasa_10k is None


@pytest.mark.parametrize("valor", ["1", True])
def test_tasa_rechaza_texto_y_booleano(valor):
    with pytest.raises(ValidationError):
        FilaMes.model_validate({**MES, "tasa_10k": valor})


def test_texto_estricto():
    with pytest.raises(ValidationError):
        FilaMes.model_validate({**MES, "eps_id": 5})


def test_campos_extra_se_ignoran():
    assert FilaMes.model_validate({**MES, "otro": 1}).periodo == "2026-01"


def test_afiliados_texto_falla():
    fila = {**datos_minimos()["eps_semestre.json"][0], "afiliados": "100000"}
    with pytest.raises(ValidationError):
        FilaEpsSemestre.model_validate(fila)


def test_meta_sin_fuentes_falla():
    meta = {**datos_minimos()["meta.json"], "fuentes": []}
    with pytest.raises(ValidationError):
        MetaArchivo.model_validate(meta)


def test_esperado():
    assert esperado("reclamos") == "entero o null"
    assert esperado("afiliados") == "entero"
    assert esperado("tasa_10k") == "número o null"
    assert esperado("eps_id") == "texto"

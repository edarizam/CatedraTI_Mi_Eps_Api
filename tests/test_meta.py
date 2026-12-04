from pathlib import Path

import pytest

from app.infrastructure.datos.meta import ErrorDatos, cargar_datos_hasta


def test_lee_hasta_de_los_datos_reales():
    assert cargar_datos_hasta(Path("data/processed")) == "2026-06"


def test_ignora_campos_extra(tmp_path: Path):
    (tmp_path / "meta.json").write_text('{"hasta": "2026-06", "otro": 1}', encoding="utf-8")
    assert cargar_datos_hasta(tmp_path) == "2026-06"


def test_no_valida_formato(tmp_path: Path):
    (tmp_path / "meta.json").write_text('{"hasta": "junio"}', encoding="utf-8")
    assert cargar_datos_hasta(tmp_path) == "junio"


def test_sin_archivo(tmp_path: Path):
    with pytest.raises(ErrorDatos) as info:
        cargar_datos_hasta(tmp_path)
    assert str(tmp_path / "meta.json") in str(info.value)
    assert "el archivo no existe" in str(info.value)


def test_json_invalido(tmp_path: Path):
    (tmp_path / "meta.json").write_text("{no es json", encoding="utf-8")
    with pytest.raises(ErrorDatos) as info:
        cargar_datos_hasta(tmp_path)
    assert "no es JSON válido" in str(info.value)


def test_sin_hasta(tmp_path: Path):
    (tmp_path / "meta.json").write_text('{"desde": "2025-01"}', encoding="utf-8")
    with pytest.raises(ErrorDatos) as info:
        cargar_datos_hasta(tmp_path)
    assert "falta el campo 'hasta'" in str(info.value)


def test_hasta_nulo(tmp_path: Path):
    (tmp_path / "meta.json").write_text('{"hasta": null}', encoding="utf-8")
    with pytest.raises(ErrorDatos) as info:
        cargar_datos_hasta(tmp_path)
    assert "falta el campo 'hasta'" in str(info.value)


def test_json_que_no_es_objeto(tmp_path: Path):
    (tmp_path / "meta.json").write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ErrorDatos) as info:
        cargar_datos_hasta(tmp_path)
    assert "falta el campo 'hasta'" in str(info.value)

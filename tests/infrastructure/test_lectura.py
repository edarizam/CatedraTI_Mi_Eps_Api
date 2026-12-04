from pathlib import Path

import pytest
from datos_prueba import datos_minimos, escribir

from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.lectura import _campo_de, leer_archivos


def test_lee_los_datos_minimos(tmp_path: Path) -> None:
    a = leer_archivos(escribir(tmp_path, datos_minimos()))

    assert len(a.eps_semestre) == 6
    assert len(a.eps_mes) == 36
    assert len(a.catalogo) == 3
    assert a.meta.hasta == "2026-06"
    assert a.meta.fuentes[1].licencia == "CC BY-SA 4.0"


def test_carpeta_vacia(tmp_path: Path) -> None:
    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert f"{tmp_path / 'eps_semestre.json'}: el archivo no existe" in str(info.value)


def test_nombra_el_primer_archivo_que_falta(tmp_path: Path) -> None:
    escribir(tmp_path, datos_minimos())
    (tmp_path / "motivos.json").unlink()
    (tmp_path / "meta.json").unlink()

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert f"{tmp_path / 'motivos.json'}: el archivo no existe" in str(info.value)


def test_json_invalido(tmp_path: Path) -> None:
    escribir(tmp_path, datos_minimos())
    (tmp_path / "riesgo.json").write_text("{no es json", encoding="utf-8")

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert f"{tmp_path / 'riesgo.json'}: no es JSON válido" in str(info.value)


def test_no_utf8(tmp_path: Path) -> None:
    escribir(tmp_path, datos_minimos())
    (tmp_path / "riesgo.json").write_bytes(b"\xff\xfe")

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert "no es JSON válido" in str(info.value)


def test_lista_con_otra_forma(tmp_path: Path) -> None:
    datos = datos_minimos()
    datos["eps_mes.json"] = {}

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert f"{tmp_path / 'eps_mes.json'}: forma inesperada" in str(info.value)


def test_meta_con_otra_forma(tmp_path: Path) -> None:
    datos = datos_minimos()
    datos["meta.json"] = [1, 2]

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert f"{tmp_path / 'meta.json'}: forma inesperada" in str(info.value)


@pytest.mark.parametrize("valor", [5, "x", [], None])
def test_elemento_que_no_es_objeto(tmp_path: Path, valor: object) -> None:
    datos = datos_minimos()
    datos["eps_mes.json"][2] = valor

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == "eps_mes.json, fila 2: la fila no es un objeto"


@pytest.mark.parametrize("nombre", ["eps_semestre.json", "catalogo_motivos.json"])
def test_lista_vacia_no_vale(tmp_path: Path, nombre: str) -> None:
    datos = datos_minimos()
    datos[nombre] = []

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == f"{nombre}: no tiene filas"


def test_listas_vacias_validas(tmp_path: Path) -> None:
    datos = datos_minimos()
    datos["motivos.json"] = []
    datos["motivos_especificos.json"] = []
    datos["riesgo.json"] = []

    a = leer_archivos(escribir(tmp_path, datos))

    assert a.riesgo == []


def test_campo_que_falta(tmp_path: Path) -> None:
    datos = datos_minimos()
    del datos["eps_mes.json"][7]["reclamos"]

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == "eps_mes.json, fila 7, campo 'reclamos': falta el campo"


@pytest.mark.parametrize("valor", ["5", True, 5.0])
def test_tipo_equivocado(tmp_path: Path, valor: object) -> None:
    datos = datos_minimos()
    datos["eps_mes.json"][7]["reclamos"] = valor

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == ("eps_mes.json, fila 7, campo 'reclamos': se esperaba entero o null")


def test_afiliados_como_texto(tmp_path: Path) -> None:
    datos = datos_minimos()
    datos["eps_semestre.json"][1]["afiliados"] = "100000"

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == ("eps_semestre.json, fila 1, campo 'afiliados': se esperaba entero")


def test_meta_sin_hasta(tmp_path: Path) -> None:
    datos = datos_minimos()
    del datos["meta.json"]["hasta"]

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == "meta.json, campo 'hasta': falta el campo"


def test_meta_sin_fuentes(tmp_path: Path) -> None:
    datos = datos_minimos()
    datos["meta.json"]["fuentes"] = []

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == (
        "meta.json, campo 'fuentes': se esperaba una lista con al menos una "
        "fuente con nombre y licencia"
    )


def test_error_sin_excepcion_encadenada(tmp_path: Path) -> None:
    datos = datos_minimos()
    datos["eps_mes.json"][7]["reclamos"] = "5"

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert info.value.__cause__ is None
    assert info.value.__context__ is None


@pytest.mark.parametrize("constante", ["NaN", "Infinity", "-Infinity"])
def test_constantes_no_json(tmp_path: Path, constante: str) -> None:
    escribir(tmp_path, datos_minimos())
    (tmp_path / "riesgo.json").write_text(f'[{{"reclamos": {constante}}}]', encoding="utf-8")

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert str(info.value) == f"{tmp_path / 'riesgo.json'}: no es JSON válido"
    assert info.value.__cause__ is None
    assert info.value.__context__ is None


def test_json_muy_anidado(tmp_path: Path) -> None:
    escribir(tmp_path, datos_minimos())
    (tmp_path / "riesgo.json").write_text("[" * 100_000 + "]" * 100_000, encoding="utf-8")

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert str(info.value) == f"{tmp_path / 'riesgo.json'}: no es JSON válido"
    assert info.value.__context__ is None


def test_numero_con_demasiados_digitos(tmp_path: Path) -> None:
    escribir(tmp_path, datos_minimos())
    (tmp_path / "riesgo.json").write_text('[{"reclamos": ' + "1" * 5000 + "}]", encoding="utf-8")

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert str(info.value) == f"{tmp_path / 'riesgo.json'}: no es JSON válido"
    assert info.value.__context__ is None


def test_archivo_sin_permiso(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    escribir(tmp_path, datos_minimos())
    ruta = tmp_path / "riesgo.json"
    lectura_original = Path.read_text

    def sin_permiso(self: Path, *args: object, **kwargs: object) -> str:
        if self == ruta:
            raise PermissionError("denegado")
        return lectura_original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", sin_permiso)

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(tmp_path)

    assert str(info.value) == f"{ruta}: no se pudo leer"
    assert info.value.__cause__ is None
    assert info.value.__context__ is None


def test_meta_fuente_sin_licencia(tmp_path: Path) -> None:
    datos = datos_minimos()
    del datos["meta.json"]["fuentes"][1]["licencia"]

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == "meta.json, campo 'fuentes.1.licencia': falta el campo"


def test_meta_fuente_con_tipo_equivocado_sin_valor(tmp_path: Path) -> None:
    datos = datos_minimos()
    datos["meta.json"]["fuentes"][1]["nombre"] = ["dato-secreto"]

    with pytest.raises(ErrorDatos) as info:
        leer_archivos(escribir(tmp_path, datos))

    assert str(info.value) == "meta.json, campo 'fuentes.1.nombre': se esperaba texto"
    assert "dato-secreto" not in str(info.value)


def test_campo_de_solo_usa_nombres_conocidos_y_posiciones() -> None:
    assert _campo_de(("fuentes", 1, "licencia")) == ("fuentes.1.licencia", "licencia")
    assert _campo_de(("fuentes",)) == ("fuentes", "fuentes")
    assert _campo_de(("clave-del-archivo", 0)) == ("?.0", "?")

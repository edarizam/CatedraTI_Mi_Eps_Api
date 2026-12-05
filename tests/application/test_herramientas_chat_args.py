"""Pruebas de lectura de argumentos, errores y esquemas de las herramientas (spec 007, T2)."""

import ast
from dataclasses import dataclass
from pathlib import Path

import pytest

from app.application.herramientas_chat import (
    CLAVES_OMITIDAS,
    DATOS_SITUACION,
    ERROR_COMPARAR,
    ERROR_EPS,
    ERROR_SEMESTRE,
    ERROR_SEMESTRE_NO_DISPONIBLE,
    ERROR_SITUACION,
    ESQUEMAS_HERRAMIENTAS,
    NOMBRES_HERRAMIENTAS,
    ArgumentoInvalido,
    a_json,
    compactar,
    leer_eps,
    leer_lista_eps,
    leer_semestre,
    leer_situacion,
)
from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.guia import Situacion

MODULO = Path(__file__).resolve().parents[2] / "app" / "application" / "herramientas_chat.py"


def _modulos(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            modulos.add(nodo.module or "")
    return modulos


def _esquema(nombre: str) -> dict:
    return next(e for e in ESQUEMAS_HERRAMIENTAS if e["function"]["name"] == nombre)


def test_textos_de_error():
    assert ERROR_EPS == (
        "Error: la EPS no es válida. Usa una de: "
        "sura, savia, salud-total, nueva-eps, sanitas, coosalud."
    )
    assert ERROR_COMPARAR == (
        "Error: comparar_eps necesita una lista de EPS distintas, entre una y seis, "
        "de: sura, savia, salud-total, nueva-eps, sanitas, coosalud."
    )
    assert ERROR_SEMESTRE == "Error: el semestre debe tener la forma AAAA-S1 o AAAA-S2."
    assert ERROR_SEMESTRE_NO_DISPONIBLE == (
        "Error: el semestre pedido no está disponible; omite el semestre para usar el último."
    )
    assert ERROR_SITUACION == "Error: cada dato de la situación debe ser verdadero o falso."


def test_leer_semestre():
    assert leer_semestre(None) is None
    assert leer_semestre("2026-S1") == Semestre("2026-S1")
    for valor in ["", "2026", 2026, ["2026-S1"]]:
        with pytest.raises(ArgumentoInvalido) as error:
            leer_semestre(valor)
        assert error.value.texto == ERROR_SEMESTRE


def test_leer_eps():
    with pytest.raises(ArgumentoInvalido) as error:
        leer_eps(None, obligatoria=True)
    assert error.value.texto == ERROR_EPS
    assert leer_eps(None, obligatoria=False) is None
    assert leer_eps("savia", obligatoria=True) == "savia"
    for valor in ["", "otra", ["savia"], 1]:
        with pytest.raises(ArgumentoInvalido) as error:
            leer_eps(valor, obligatoria=True)
        assert error.value.texto == ERROR_EPS


def test_leer_lista_eps():
    assert leer_lista_eps(["sura", "savia"]) == ("sura", "savia")
    invalidas = [
        None,
        "savia",
        [],
        ["sura", "sura"],
        ["otra"],
        [""],
        [1],
        list(EPS_INCLUIDAS) + ["sura"],
    ]
    for valor in invalidas:
        with pytest.raises(ArgumentoInvalido) as error:
            leer_lista_eps(valor)
        assert error.value.texto == ERROR_COMPARAR


def test_leer_situacion():
    assert leer_situacion({}) == Situacion()
    assert leer_situacion({"gestante": True, "motivo": "102", "semestre": "x"}) == Situacion(
        gestante=True
    )
    assert leer_situacion({"gestante": None}) == Situacion()
    for datos in [{"gestante": "sí"}, {"riesgo_vital": 1}]:
        with pytest.raises(ArgumentoInvalido) as error:
            leer_situacion(datos)
        assert error.value.texto == ERROR_SITUACION


def test_compactar_quita_series():
    @dataclass
    class D:
        a: int
        series: tuple
        serie: int
        semestres_disponibles: tuple

    assert compactar(D(1, (), 2, ())) == {"a": 1}
    assert set(CLAVES_OMITIDAS) == {"series", "serie", "semestres_disponibles"}


def test_a_json_conserva_tildes():
    assert a_json({"t": "Medellín"}) == '{"t": "Medellín"}'


def test_esquemas_nombres_y_obligatorios():
    assert [e["function"]["name"] for e in ESQUEMAS_HERRAMIENTAS] == list(NOMBRES_HERRAMIENTAS)
    for esquema in ESQUEMAS_HERRAMIENTAS:
        assert esquema["type"] == "function"
    for nombre in ["comparar_eps", "ficha_eps"]:
        assert _esquema(nombre)["function"]["parameters"]["required"] == ["eps"]
    for nombre in ["panorama_medellin", "ranking", "motivos", "guia_reclamo"]:
        assert "required" not in _esquema(nombre)["function"]["parameters"]


def test_esquema_guia_sin_motivo():
    propiedades = _esquema("guia_reclamo")["function"]["parameters"]["properties"]
    assert set(propiedades) == set(DATOS_SITUACION)
    assert "motivo" not in propiedades
    for datos in propiedades.values():
        assert datos["type"] == "boolean"


def test_esquema_guia_descripciones():
    propiedades = _esquema("guia_reclamo")["function"]["parameters"]["properties"]
    descripciones = {dato: propiedades[dato]["description"] for dato in DATOS_SITUACION}
    assert descripciones == {
        "riesgo_vital": (
            "La situación pone en riesgo inminente la vida o la integridad. Incluye poder perder "
            "un miembro u órgano sin atención inmediata, el dolor extremo y una condición de "
            "salud que, sin el servicio que necesita en poco tiempo, puede empeorar rápido y "
            "poner en riesgo la integridad o incluso la vida. En menores de edad cuentan "
            "siempre como riesgo vital, entre otros, los trasplantados y quienes tienen "
            "enfermedades cardiovasculares, cáncer, enfermedades huérfanas, enfermedades "
            "respiratorias crónicas o VIH."
        ),
        "menor_de_edad": "La persona afectada es menor de edad.",
        "gestante": "La persona afectada está en embarazo.",
        "adulto_mayor": "La persona afectada es adulta mayor.",
        "discapacidad": "La persona afectada tiene alguna discapacidad.",
        "alto_costo": "La persona afectada tiene una enfermedad de alto costo.",
    }


def test_esquema_eps_con_enum():
    propiedades_ficha = _esquema("ficha_eps")["function"]["parameters"]["properties"]
    assert propiedades_ficha["eps"]["enum"] == list(EPS_INCLUIDAS)
    assert (
        _esquema("comparar_eps")["function"]["parameters"]["properties"]["eps"]["type"] == "array"
    )


def test_herramientas_solo_importan_servicios_y_dominio():
    permitidos = {
        "json",
        "collections.abc",
        "dataclasses",
        "typing",
        "app.application.ficha",
        "app.application.panorama",
        "app.application.puertos",
        "app.domain.entidades",
        "app.domain.errores",
        "app.domain.guia",
    }
    assert _modulos(MODULO) <= permitidos

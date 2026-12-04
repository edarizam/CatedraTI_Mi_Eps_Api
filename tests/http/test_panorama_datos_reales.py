"""Cifras reales del panorama y privacidad sobre data/processed.

Cubre RF-20, RF-23, RF-27, RF-29, RF-31, RF-34, RF-37, RF-48 a RF-50.
Si una cifra no coincide, la prueba se deja en rojo: no se ajustan los valores.
"""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Config
from app.domain.entidades import EPS_INCLUIDAS
from app.main import crear_app

MED = "/api/v1/panorama/medellin"
COMP = "/api/v1/panorama/comparacion"
NOTA_MED = (
    "Las cifras de Medellín suman solo lo publicado por cada EPS; "
    "los porcentajes son sobre el total de reclamos del semestre."
)
NOTA_EPS = (
    "Algunas clasificaciones no tienen cifra publicada; "
    "los porcentajes son sobre el total de reclamos del semestre."
)


@pytest.fixture(scope="module")
def cliente_real() -> TestClient:
    return TestClient(crear_app(Config(_env_file=None, datos_dir=Path("data/processed"))))


def test_medellin_2026_s1(cliente_real: TestClient):
    d = cliente_real.get(MED).json()["data"]
    i = d["indicadores"][0]
    assert i["valor"] == 319.4
    assert i["texto"] == "319,4"
    assert i["afiliados"] == 2892394
    assert i["afiliadosTexto"] == "2.892.394"
    assert i["variacion"] == {"porcentaje": 8.4, "texto": "+8,4 %", "tendencia": "sube"}
    assert d["resumen"] == (
        "En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos "
        "por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."
    )
    assert d["semestresDisponibles"] == [
        {"codigo": "2026-S1", "etiqueta": "Primer semestre de 2026"},
        {"codigo": "2025-S2", "etiqueta": "Segundo semestre de 2025"},
        {"codigo": "2025-S1", "etiqueta": "Primer semestre de 2025"},
    ]


def test_medellin_2025_s1(cliente_real: TestClient):
    d = cliente_real.get(MED, params={"semestre": "2025-S1"}).json()["data"]
    assert d["indicadores"][0]["valor"] == 294.7
    assert d["semestreBase"] is None


def test_2025_s2_sin_base(cliente_real: TestClient):
    d = cliente_real.get(MED, params={"semestre": "2025-S2"}).json()["data"]
    assert d["semestreBase"] is None
    assert all(i["variacion"] is None for i in d["indicadores"])
    assert all(r["variacion"] is None for r in d["ranking"])
    assert d["resumen"].startswith("En el segundo semestre de 2025, las seis EPS juntas tuvieron ")
    assert d["resumen"].endswith(" reclamos por cada 10.000 afiliados.")


def test_savia(cliente_real: TestClient):
    d = cliente_real.get(COMP, params={"eps": "savia"}).json()["data"]
    assert d["resumen"] == "Savia Salud está 38 % por encima del total de Medellín."
    assert d["indicadores"][1]["valor"] == 440.9
    assert d["indicadores"][1]["variacion"] == {
        "porcentaje": 48.1,
        "texto": "+48,1 %",
        "tendencia": "sube",
    }


def test_savia_y_nueva_eps(cliente_real: TestClient):
    d = cliente_real.get(COMP, params={"eps": "savia,nueva-eps"}).json()["data"]
    assert d["resumen"] == (
        "De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: "
        "488,5 reclamos por cada 10.000 afiliados."
    )


def test_ranking_2026_s1(cliente_real: TestClient):
    d = cliente_real.get(MED).json()["data"]
    assert [(r["epsId"], r["posicion"]) for r in d["ranking"]] == [
        ("coosalud", 1),
        ("nueva-eps", 2),
        ("savia", 3),
        ("sanitas", 4),
        ("salud-total", 5),
        ("sura", 6),
    ]
    nueva = next(r for r in d["ranking"] if r["epsId"] == "nueva-eps")
    assert nueva["variacion"]["texto"] == "-28,9 %"
    assert nueva["variacion"]["tendencia"] == "baja"


def test_series_18_meses(cliente_real: TestClient):
    d = cliente_real.get(MED).json()["data"]
    p = d["series"][0]["puntos"]
    assert len(p) == 18
    assert p[0]["etiqueta"] == "ene 2025"
    assert p[-1]["etiqueta"] == "jun 2026"
    assert p[-1]["periodo"] == "2026-06"
    assert p[6]["semestre"] == "2025-S2"


def test_coosalud_riesgo(cliente_real: TestClient):
    d = cliente_real.get(COMP, params={"eps": "coosalud", "semestre": "2025-S1"}).json()["data"]
    assert d["riesgo"][1]["clasificaciones"] == [
        {
            "clasificacion": "simple",
            "etiqueta": "Simple",
            "reclamos": 995,
            "reclamosTexto": "995",
            "porcentaje": 71.5,
            "porcentajeTexto": "71,5 %",
        }
    ]
    assert d["riesgo"][1]["nota"] == NOTA_EPS
    assert d["riesgo"][0]["nota"] == NOTA_MED


def _conteos(x: Any) -> list[Any]:
    """Devuelve todos los valores de la clave 'reclamos' en diccionarios y listas anidados."""
    hallados: list[Any] = []
    if isinstance(x, dict):
        for clave, valor in x.items():
            if clave == "reclamos":
                hallados.append(valor)
            hallados.extend(_conteos(valor))
    elif isinstance(x, list):
        for elemento in x:
            hallados.extend(_conteos(elemento))
    return hallados


@pytest.mark.parametrize("semestre", ["2025-S1", "2025-S2", "2026-S1"])
def test_privacidad_sin_conteos_1_a_4(cliente_real: TestClient, semestre: str):
    respuestas = [
        cliente_real.get(MED, params={"semestre": semestre}).json(),
        cliente_real.get(
            COMP, params={"eps": ",".join(EPS_INCLUIDAS), "semestre": semestre}
        ).json(),
    ]
    for cuerpo in respuestas:
        conteos = _conteos(cuerpo)
        assert conteos, "se esperaba al menos un conteo en la respuesta"
        enteros = [v for v in conteos if isinstance(v, int) and not isinstance(v, bool)]
        assert not [v for v in enteros if 1 <= v <= 4]

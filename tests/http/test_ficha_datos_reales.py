"""Cifras reales de la ficha, metadatos y privacidad sobre data/processed.

Cubre RF-11 a RF-19, RF-24, RF-26 a RF-33.
Si una cifra no coincide, la prueba se deja en rojo: no se ajustan los valores.
"""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Config
from app.domain.entidades import EPS_INCLUIDAS
from app.main import crear_app

FICHA = "/api/v1/eps"
NOTA_EPS = (
    "Algunas clasificaciones no tienen cifra publicada; "
    "los porcentajes son sobre el total de reclamos del semestre."
)


@pytest.fixture(scope="module")
def cliente_real() -> TestClient:
    return TestClient(crear_app(Config(_env_file=None, datos_dir=Path("data/processed"))))


def _conteos(x: Any) -> list:
    """Devuelve todos los valores de las claves "reclamos" en diccionarios y listas anidados."""
    valores: list = []
    if isinstance(x, dict):
        for clave, valor in x.items():
            if clave == "reclamos":
                valores.append(valor)
            valores.extend(_conteos(valor))
    elif isinstance(x, list):
        for item in x:
            valores.extend(_conteos(item))
    return valores


def test_savia_indicador(cliente_real: TestClient) -> None:
    d = cliente_real.get(f"{FICHA}/savia").json()["data"]

    assert d["semestre"] == "2026-S1"
    assert d["semestreBase"] == "2025-S1"
    assert d["indicador"] == {
        "serieId": "savia",
        "etiqueta": "Savia Salud",
        "valor": 440.9,
        "texto": "440,9",
        "reclamos": 21736,
        "reclamosTexto": "21.736",
        "afiliados": 493017,
        "afiliadosTexto": "493.017",
        "variacion": {"porcentaje": 48.1, "texto": "+48,1 %", "tendencia": "sube"},
    }


def test_savia_motivos(cliente_real: TestClient) -> None:
    d = cliente_real.get(f"{FICHA}/savia").json()["data"]

    assert [
        (m["codigo"], m["reclamos"], m["porcentajeTexto"]) for m in d["motivos"]["principales"]
    ] == [
        ("101", 9791, "45,0 %"),
        ("102", 9158, "42,1 %"),
        ("103", 1872, "8,6 %"),
        ("404", 598, "2,8 %"),
        ("201", 130, "0,6 %"),
    ]
    assert d["motivos"]["principales"][0]["etiqueta"] == "Demora en servicios o entregas"
    assert d["motivos"]["principales"][1]["etiqueta"] == "Negación de servicios o medicamentos"


def test_savia_especificos(cliente_real: TestClient) -> None:
    d = cliente_real.get(f"{FICHA}/savia").json()["data"]

    assert [
        (m["codigo"], m["reclamos"], m["porcentajeTexto"])
        for m in d["motivosEspecificos"]["principales"]
    ] == [
        ("10101", 5161, "23,7 %"),
        ("10201", 5131, "23,6 %"),
        ("10103", 3284, "15,1 %"),
        ("10203", 2435, "11,2 %"),
        ("10204", 1475, "6,8 %"),
    ]
    assert (
        d["motivosEspecificos"]["principales"][0]["etiqueta"]
        == "Falta de oportunidad en las citas o consultas"
    )


def test_savia_resumen(cliente_real: TestClient) -> None:
    d = cliente_real.get(f"{FICHA}/savia").json()["data"]

    assert d["resumen"] == (
        "En el primer semestre de 2026, el 45,0 % de los reclamos a Savia Salud fueron "
        "por demora en servicios o entregas y el 42,1 % por negación de servicios o "
        "medicamentos."
    )


def test_savia_serie(cliente_real: TestClient) -> None:
    p = cliente_real.get(f"{FICHA}/savia").json()["data"]["serie"]["puntos"]

    assert len(p) == 18
    assert p[0]["etiqueta"] == "ene 2025"
    assert p[-1]["etiqueta"] == "jun 2026"


@pytest.mark.parametrize("s", ["2025-S2", "2025-S1"])
def test_sin_base(cliente_real: TestClient, s: str) -> None:
    d = cliente_real.get(f"{FICHA}/savia", params={"semestre": s}).json()["data"]

    assert d["semestre"] == s
    assert d["semestreBase"] is None
    assert d["indicador"]["variacion"] is None


def test_coosalud_riesgo(cliente_real: TestClient) -> None:
    d = cliente_real.get(f"{FICHA}/coosalud", params={"semestre": "2025-S1"}).json()["data"]

    assert d["riesgo"]["clasificaciones"] == [
        {
            "clasificacion": "simple",
            "etiqueta": "Simple",
            "reclamos": 995,
            "reclamosTexto": "995",
            "porcentaje": 71.5,
            "porcentajeTexto": "71,5 %",
        }
    ]
    assert d["riesgo"]["nota"] == NOTA_EPS


@pytest.mark.parametrize("eps", ["coosalud", "sanitas"])
@pytest.mark.parametrize("s", ["2025-S1", "2025-S2", "2026-S1"])
def test_solo_simple(cliente_real: TestClient, eps: str, s: str) -> None:
    r = cliente_real.get(f"{FICHA}/{eps}", params={"semestre": s}).json()["data"]["riesgo"]

    assert [c["clasificacion"] for c in r["clasificaciones"]] == ["simple"]
    assert r["nota"] == NOTA_EPS


def test_metadatos_reales(cliente_real: TestClient) -> None:
    j = cliente_real.get("/api/v1/metadatos").json()
    m = j["data"]

    assert m["territorio"] == "Medellín (05001)"
    assert m["periodo"] == {
        "desde": "2025-01",
        "hasta": "2026-06",
        "texto": "Enero de 2025 a junio de 2026",
    }
    assert [s["codigo"] for s in m["semestres"]] == ["2026-S1", "2025-S2", "2025-S1"]
    assert m["afiliadosDescargados"] == "2026-12-01"
    assert m["afiliadosDescargadosTexto"] == "1 de diciembre de 2026"
    assert m["filasLeidas"] == 3293183
    assert m["filasLeidasTexto"] == "3.293.183"
    assert m["fuentes"] == [
        {"nombre": "Supersalud, base de reclamos en salud", "licencia": "CC BY 4.0"},
        {
            "nombre": "ADRES, afiliados BDUA (datos.gov.co: tq4m-hmg2, d7a5-cnra)",
            "licencia": "CC BY-SA 4.0",
        },
    ]
    assert [(e["epsId"], e["afiliados"]) for e in m["eps"]] == [
        ("coosalud", 28096),
        ("sura", 1683162),
        ("nueva-eps", 241341),
        ("salud-total", 343465),
        ("sanitas", 103313),
        ("savia", 493017),
    ]
    assert len(m["limites"]) == 5
    assert j["meta"] == {"datosHasta": "2026-06"}
    assert cliente_real.get("/api/v1/salud").json()["data"]["version"] == "2026-06"


@pytest.mark.parametrize("s", ["2025-S1", "2025-S2", "2026-S1"])
def test_privacidad_ficha(cliente_real: TestClient, s: str) -> None:
    for e in EPS_INCLUIDAS:
        v = _conteos(cliente_real.get(f"{FICHA}/{e}", params={"semestre": s}).json())

        assert v, f"sin conteos en {e} {s}"
        assert not any(isinstance(x, int) and 1 <= x <= 4 for x in v), f"{e} {s}"

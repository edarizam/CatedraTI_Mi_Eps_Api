"""Ruta de la ficha de una EPS: 200, 400, 404, caché, forma común y contrato OpenAPI."""

import pytest
from fastapi.testclient import TestClient

from app.main import app as app_principal

FICHA = "/api/v1/eps"
NOTA_EPS = (
    "Algunas clasificaciones no tienen cifra publicada; "
    "los porcentajes son sobre el total de reclamos del semestre."
)
ERR_SEM = [
    {
        "campo": "query.semestre",
        "mensaje": "El semestre debe tener la forma AAAA-S1 o AAAA-S2.",
    }
]


def test_ficha_200(cliente: TestClient):
    r = cliente.get(f"{FICHA}/savia")
    assert r.status_code == 200
    assert r.headers["cache-control"] == "public, max-age=600"
    d = r.json()["data"]
    assert set(d) == {
        "epsId",
        "nombre",
        "resumen",
        "semestre",
        "semestreBase",
        "semestresDisponibles",
        "indicador",
        "serie",
        "motivos",
        "motivosEspecificos",
        "riesgo",
    }
    assert d["epsId"] == "savia"
    assert d["nombre"] == "Savia Salud"
    assert d["semestre"] == "2026-S1"
    assert d["semestreBase"] is None
    assert d["semestresDisponibles"] == [
        {"codigo": "2026-S1", "etiqueta": "Primer semestre de 2026"}
    ]
    assert d["indicador"]["valor"] == 60.0
    assert d["indicador"]["variacion"] is None
    assert r.json()["meta"] == {
        "datosHasta": "2026-06",
        "unidad": "reclamos por cada 10.000 afiliados",
    }


def test_ficha_contenido(cliente: TestClient):
    d = cliente.get(f"{FICHA}/savia").json()["data"]
    assert [(m["codigo"], m["porcentajeTexto"]) for m in d["motivos"]["principales"]] == [
        ("101", "50,0 %"),
        ("102", "33,3 %"),
    ]
    assert [
        (m["codigo"], m["porcentajeTexto"]) for m in d["motivosEspecificos"]["principales"]
    ] == [
        ("10103", "25,0 %"),
        ("10101", "20,0 %"),
        ("10201", "15,0 %"),
    ]
    assert (
        d["motivosEspecificos"]["principales"][0]["etiqueta"]
        == "Falta de oportunidad en la atención en otros servicios de salud"
    )
    assert [(c["clasificacion"], c["porcentajeTexto"]) for c in d["riesgo"]["clasificaciones"]] == [
        ("simple", "66,7 %"),
        ("priorizado", "25,0 %"),
        ("vital", "5,0 %"),
    ]
    assert d["riesgo"]["nota"] is None
    assert d["motivos"]["nota"] is None
    assert len(d["serie"]["puntos"]) == 6
    assert d["serie"]["puntos"][0]["etiqueta"] == "ene 2026"
    assert d["resumen"] == (
        "En el primer semestre de 2026, el 50,0 % de los reclamos a Savia Salud fueron por "
        "demora en servicios o entregas y el 33,3 % por negación de servicios o medicamentos."
    )


def test_ficha_sin_motivos(cliente: TestClient):
    d = cliente.get(f"{FICHA}/sura").json()["data"]
    assert d["motivos"]["principales"] == []
    assert d["motivosEspecificos"]["principales"] == []
    assert d["riesgo"]["clasificaciones"] == []
    assert d["riesgo"]["nota"] == NOTA_EPS
    assert d["resumen"] == (
        "No hay motivos con cifra publicada de EPS Sura en el primer semestre de 2026."
    )


def test_ficha_misma_forma_que_panorama(cliente: TestClient):
    d = cliente.get(f"{FICHA}/savia").json()["data"]
    p = cliente.get("/api/v1/panorama/comparacion", params={"eps": "savia"}).json()["data"]
    assert set(d["indicador"]) == set(p["indicadores"][1])
    assert set(d["serie"]) == set(p["series"][1])
    assert set(d["motivos"]) == set(p["motivos"][1])
    assert set(d["motivosEspecificos"]) == set(p["motivos"][1])
    assert set(d["riesgo"]) == set(p["riesgo"][1])
    assert set(d["motivosEspecificos"]["principales"][0]) == set(p["motivos"][1]["principales"][0])


def test_ficha_semestre_valido(cliente: TestClient):
    r = cliente.get(f"{FICHA}/savia", params={"semestre": "2026-S1"})
    assert r.status_code == 200
    assert r.json()["data"]["semestre"] == "2026-S1"


@pytest.mark.parametrize("eps", ["epm", "Savia", "savia%20", "epmxyz"])
def test_ficha_eps_inexistente_404(cliente: TestClient, eps: str):
    r = cliente.get(f"{FICHA}/{eps}")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["detail"] == "La EPS pedida no existe."
    assert r.json()["title"] == "No encontrado"
    assert "errores" not in r.json()


def test_ficha_404_sin_id_en_detail(cliente: TestClient):
    r = cliente.get(f"{FICHA}/epmxyz")
    assert "epmxyz" not in r.json()["detail"]
    assert r.json()["instance"] == "/api/v1/eps/epmxyz"


@pytest.mark.parametrize("valor", ["", "2026-S3", "2026s1"])
def test_ficha_semestre_invalido_400(cliente: TestClient, valor: str):
    r = cliente.get(f"{FICHA}/savia", params={"semestre": valor})
    assert r.status_code == 400
    assert r.status_code != 422
    assert r.json()["errores"] == ERR_SEM


def test_ficha_semestre_no_disponible_404(cliente: TestClient):
    r = cliente.get(f"{FICHA}/savia", params={"semestre": "2024-S1"})
    assert r.status_code == 404
    assert r.json()["detail"] == "El semestre pedido no está disponible."
    assert "errores" not in r.json()


def test_ficha_precedencia(cliente: TestClient):
    r = cliente.get(f"{FICHA}/epm", params={"semestre": "2026-S3"})
    assert r.status_code == 400
    assert r.json()["errores"] == ERR_SEM
    r = cliente.get(f"{FICHA}/epm", params={"semestre": "2024-S1"})
    assert r.status_code == 404
    assert r.json()["detail"] == "La EPS pedida no existe."


def test_ficha_semestre_repetido(cliente: TestClient):
    assert cliente.get(f"{FICHA}/savia?semestre=2024-S1&semestre=2026-S1").status_code == 200
    r = cliente.get(f"{FICHA}/savia?semestre=2026-S1&semestre=2024-S1")
    assert r.status_code == 404
    assert r.json()["detail"] == "El semestre pedido no está disponible."
    assert cliente.get(f"{FICHA}/savia?semestre=2026-S3&semestre=2026-S1").status_code == 200


@pytest.mark.parametrize(
    "ruta", [f"{FICHA}/epm", f"{FICHA}/savia?semestre=2026-S3", f"{FICHA}/savia?semestre=2024-S1"]
)
def test_ficha_errores_sin_cache_publico(cliente: TestClient, ruta: str):
    r = cliente.get(ruta)
    c = r.headers.get("cache-control", "")
    assert "public" not in c
    assert "max-age" not in c


@pytest.mark.parametrize("ruta", [f"{FICHA}/sa%2Fvia", FICHA, f"{FICHA}/savia/extra"])
def test_rutas_inexistentes(cliente: TestClient, ruta: str):
    r = cliente.get(ruta)
    assert r.status_code == 404
    assert r.json()["detail"] == "La ruta pedida no existe."


def test_ruta_con_barra_codificada_instance(cliente: TestClient):
    r = cliente.get(f"{FICHA}/sa%2Fvia")
    assert r.json()["instance"] == "/api/v1/eps/sa/via"


def test_openapi_ficha():
    esquema = app_principal.openapi()
    op = esquema["paths"]["/api/v1/eps/{epsId}"]["get"]
    assert set(op["responses"]) == {"200", "400", "404", "500"}
    assert op["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/RespuestaFicha"
    }
    for c in ("400", "404", "500"):
        assert list(op["responses"][c]["content"]) == ["application/problem+json"]
        assert op["responses"][c]["content"]["application/problem+json"]["schema"] == {
            "$ref": "#/components/schemas/ProblemaDto"
        }
    assert {p["name"]: (p["in"], p["required"], p["schema"]) for p in op["parameters"]} == {
        "epsId": ("path", True, {"type": "string"}),
        "semestre": ("query", False, {"type": "string"}),
    }
    props = esquema["components"]["schemas"]["FichaDto"]["properties"]
    assert props["indicador"] == {"$ref": "#/components/schemas/IndicadorDto"}
    assert props["motivosEspecificos"] == {"$ref": "#/components/schemas/SerieMotivosDto"}

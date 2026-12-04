"""Rutas del panorama: 200, 400, 404, caché, forma común y contrato OpenAPI.

Cubre RF-1 a RF-17, RF-51 a RF-53.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app as app_principal

MED = "/api/v1/panorama/medellin"
COMP = "/api/v1/panorama/comparacion"
MENSAJE_SEMESTRE = "El semestre debe tener la forma AAAA-S1 o AAAA-S2."


def test_medellin_200(cliente: TestClient):
    r = cliente.get(MED)
    assert r.status_code == 200
    assert r.headers["cache-control"] == "public, max-age=3600"
    d = r.json()["data"]
    assert d["semestre"] == "2026-S1"
    assert d["semestreBase"] is None
    assert d["alcance"] == {"tipo": "medellin", "eps": []}
    assert d["titulo"] == "Todo Medellín"
    assert d["indicadores"][0]["valor"] == 60.0
    assert d["indicadores"][0]["variacion"] is None
    assert r.json()["meta"] == {
        "datosHasta": "2026-06",
        "unidad": "reclamos por cada 10.000 afiliados",
    }


def test_comparacion_200(cliente: TestClient):
    r = cliente.get(COMP, params={"eps": "sura,savia"})
    assert r.status_code == 200
    assert r.headers["cache-control"] == "public, max-age=600"
    d = r.json()["data"]
    assert d["alcance"] == {"tipo": "comparacion", "eps": ["sura", "savia"]}
    assert [x["serieId"] for x in d["indicadores"]] == ["medellin", "sura", "savia"]


def test_misma_forma(cliente: TestClient):
    a = cliente.get(MED).json()["data"]
    b = cliente.get(COMP, params={"eps": "savia"}).json()["data"]
    assert set(a) == set(b)
    for campo in ("indicadores", "ranking", "series", "motivos", "riesgo"):
        assert set(a[campo][0]) == set(b[campo][0])


def test_medellin_ignora_eps(cliente: TestClient):
    assert cliente.get(MED, params={"eps": "savia"}).json() == cliente.get(MED).json()


def test_eps_ausente_400(cliente: TestClient):
    r = cliente.get(COMP)
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["errores"] == [{"campo": "query.eps", "mensaje": "Elige de 1 a 6 EPS."}]


@pytest.mark.parametrize(
    ("eps", "mensaje"),
    [
        ("", "Elige de 1 a 6 EPS."),
        ("savia,", "Elige de 1 a 6 EPS."),
        ("epm", "Hay una EPS que no existe."),
        ("savia ", "Hay una EPS que no existe."),
        ("savia,savia", "Hay EPS repetidas."),
    ],
)
def test_eps_invalidas_400(cliente: TestClient, eps: str, mensaje: str):
    r = cliente.get(COMP, params={"eps": eps})
    assert r.status_code == 400
    assert r.status_code != 422
    assert r.json()["errores"] == [{"campo": "query.eps", "mensaje": mensaje}]


def test_eps_desconocida_no_repite_valor(cliente: TestClient):
    r = cliente.get(COMP, params={"eps": "epmxyz"})
    assert "epmxyz" not in r.text


@pytest.mark.parametrize("valor", ["", "2026-S3", "2026s1"])
def test_semestre_invalido_400(cliente: TestClient, valor: str):
    for ruta, params in (
        (MED, {"semestre": valor}),
        (COMP, {"eps": "savia", "semestre": valor}),
    ):
        r = cliente.get(ruta, params=params)
        assert r.status_code == 400
        assert r.status_code != 422
        assert r.json()["errores"] == [{"campo": "query.semestre", "mensaje": MENSAJE_SEMESTRE}]


def test_eps_y_semestre_invalidos(cliente: TestClient):
    r = cliente.get(COMP, params={"eps": "epm", "semestre": "2026-S3"})
    assert r.status_code == 400
    assert [e["campo"] for e in r.json()["errores"]] == ["query.eps", "query.semestre"]


def test_semestre_no_disponible_404(cliente: TestClient):
    r = cliente.get(MED, params={"semestre": "2024-S1"})
    assert r.status_code == 404
    assert r.json()["detail"] == "El semestre pedido no está disponible."
    assert "errores" not in r.json()

    r = cliente.get(COMP, params={"eps": "savia", "semestre": "2024-S1"})
    assert r.status_code == 404
    assert r.json()["detail"] == "El semestre pedido no está disponible."
    assert "errores" not in r.json()


def test_400_antes_que_404(cliente: TestClient):
    r = cliente.get(COMP, params={"eps": "epm", "semestre": "2024-S1"})
    assert r.status_code == 400


def test_errores_sin_cache_publico(cliente: TestClient):
    for r in (
        cliente.get(COMP),
        cliente.get(MED, params={"semestre": "2024-S1"}),
    ):
        cache = r.headers.get("cache-control", "")
        assert "public" not in cache
        assert "max-age" not in cache


def test_parametros_repetidos(cliente: TestClient):
    r = cliente.get(COMP + "?eps=epm&eps=savia")
    assert r.status_code == 200
    assert r.json()["data"]["alcance"]["eps"] == ["savia"]

    assert cliente.get(COMP + "?eps=savia&eps=epm").status_code == 400
    assert cliente.get(MED + "?semestre=2024-S1&semestre=2026-S1").status_code == 200


def test_openapi_panorama():
    paths = app_principal.openapi()["paths"]
    for ruta in (MED, COMP):
        op = paths[ruta]["get"]
        assert set(op["responses"]) == {"200", "400", "404", "500"}
        assert op["responses"]["200"]["content"]["application/json"]["schema"] == {
            "$ref": "#/components/schemas/RespuestaPanorama"
        }
        for codigo in ("400", "404", "500"):
            assert list(op["responses"][codigo]["content"]) == ["application/problem+json"]
            assert op["responses"][codigo]["content"]["application/problem+json"]["schema"] == {
                "$ref": "#/components/schemas/ProblemaDto"
            }


def test_openapi_parametros():
    paths = app_principal.openapi()["paths"]
    op_comp = paths[COMP]["get"]
    assert {p["name"]: (p["required"], p["schema"]) for p in op_comp["parameters"]} == {
        "eps": (True, {"type": "string"}),
        "semestre": (False, {"type": "string"}),
    }
    op_med = paths[MED]["get"]
    assert {p["name"]: (p["required"], p["schema"]) for p in op_med["parameters"]} == {
        "semestre": (False, {"type": "string"}),
    }

from app.domain.metadatos import LIMITES
from app.main import app as app_principal

META = "/api/v1/metadatos"


def test_metadatos_200(cliente):
    r = cliente.get(META)

    assert r.status_code == 200
    assert r.headers["cache-control"] == "public, max-age=3600"
    assert r.json() == {
        "data": {
            "territorio": "Medellín (05001)",
            "periodo": {
                "desde": "2026-01",
                "hasta": "2026-06",
                "texto": "Enero de 2026 a junio de 2026",
            },
            "semestres": [{"codigo": "2026-S1", "etiqueta": "Primer semestre de 2026"}],
            "afiliadosDescargados": "2026-12-01",
            "afiliadosDescargadosTexto": "1 de diciembre de 2026",
            "filasLeidas": 1000,
            "filasLeidasTexto": "1.000",
            "fuentes": [
                {"nombre": "Supersalud", "licencia": "CC BY 4.0"},
                {"nombre": "ADRES", "licencia": "CC BY-SA 4.0"},
            ],
            "eps": [
                {
                    "epsId": "coosalud",
                    "nombre": "Coosalud",
                    "afiliados": 100000,
                    "afiliadosTexto": "100.000",
                },
                {
                    "epsId": "sura",
                    "nombre": "EPS Sura",
                    "afiliados": 100000,
                    "afiliadosTexto": "100.000",
                },
                {
                    "epsId": "nueva-eps",
                    "nombre": "Nueva EPS",
                    "afiliados": 100000,
                    "afiliadosTexto": "100.000",
                },
                {
                    "epsId": "salud-total",
                    "nombre": "Salud Total",
                    "afiliados": 100000,
                    "afiliadosTexto": "100.000",
                },
                {
                    "epsId": "sanitas",
                    "nombre": "Sanitas",
                    "afiliados": 100000,
                    "afiliadosTexto": "100.000",
                },
                {
                    "epsId": "savia",
                    "nombre": "Savia Salud",
                    "afiliados": 100000,
                    "afiliadosTexto": "100.000",
                },
            ],
            "limites": list(LIMITES),
        },
        "meta": {"datosHasta": "2026-06"},
    }


def test_metadatos_ignora_parametros(cliente):
    r = cliente.get(META, params={"eps": "savia", "semestre": "2026-S3"})

    assert r.status_code == 200
    assert r.json() == cliente.get(META).json()


def test_meta_igual_a_salud(cliente):
    assert (
        cliente.get(META).json()["meta"]["datosHasta"]
        == cliente.get("/api/v1/salud").json()["data"]["version"]
    )


def test_openapi_metadatos():
    op = app_principal.openapi()["paths"]["/api/v1/metadatos"]["get"]

    assert set(op["responses"]) == {"200", "500"}
    assert op["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/RespuestaMetadatos"
    }
    assert list(op["responses"]["500"]["content"]) == ["application/problem+json"]
    assert op.get("parameters", []) == []

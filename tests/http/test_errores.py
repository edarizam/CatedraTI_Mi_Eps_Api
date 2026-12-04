import json

from app.http.errores import respuesta_problema, valores_escalares


def es_problema(r) -> bool:
    return r.headers["content-type"].startswith("application/problem+json")


def test_404_es_problema(cliente_errores):
    r = cliente_errores.get("/no-existe?x=1")
    assert r.status_code == 404
    assert es_problema(r)
    assert r.json() == {
        "type": "about:blank",
        "title": "No encontrado",
        "status": 404,
        "detail": "La ruta pedida no existe.",
        "instance": "/no-existe",
    }


def test_404_conserva_detalle_propio(cliente_errores):
    r = cliente_errores.get("/prueba/no-encontrado")
    assert r.status_code == 404
    assert r.json()["title"] == "No encontrado"
    assert r.json()["detail"] == "No existe la EPS pedida."


def test_405_es_problema(cliente_errores):
    r = cliente_errores.post("/prueba/numero")
    assert r.status_code == 405
    assert es_problema(r)
    assert r.json()["title"] == "Método no permitido"
    assert r.json()["detail"] == "El método no está permitido en esta ruta."
    assert "GET" in r.headers["allow"]


def test_400_en_lugar_de_422(cliente_errores):
    r = cliente_errores.get("/prueba/numero", params={"numero": "abc"})
    assert r.status_code == 400
    assert es_problema(r)
    cuerpo = r.json()
    assert cuerpo["title"] == "Solicitud inválida"
    assert cuerpo["detail"] == "La solicitud tiene datos inválidos."
    assert cuerpo["instance"] == "/prueba/numero"
    errores = cuerpo["errores"]
    assert len(errores) == 1
    assert errores[0]["campo"] == "query.numero"
    assert errores[0]["mensaje"].strip() != ""
    assert "abc" not in r.text


def test_400_parametro_faltante(cliente_errores):
    r = cliente_errores.get("/prueba/numero")
    assert r.status_code == 400
    assert r.json()["errores"][0]["campo"] == "query.numero"


def test_400_no_repite_valor_recibido(cliente_errores):
    r = cliente_errores.post("/prueba/cuerpo", json={"codigo": "secreto123"})
    assert r.status_code == 400
    assert r.json()["errores"] == [{"campo": "body.codigo", "mensaje": "Valor no válido."}]
    assert "secreto123" not in r.text


def test_500_es_problema(cliente_errores):
    r = cliente_errores.get("/prueba/error")
    assert r.status_code == 500
    assert es_problema(r)
    assert r.json() == {
        "type": "about:blank",
        "title": "Error interno",
        "status": 500,
        "detail": "Ocurrió un error interno. Intenta de nuevo más tarde.",
        "instance": "/prueba/error",
    }
    for prohibido in ("texto-del-usuario", "RuntimeError", "Traceback"):
        assert prohibido not in r.text


def test_codigo_sin_titulo_propio(cliente_errores):
    r = cliente_errores.get("/prueba/tetera")
    assert r.status_code == 418
    assert es_problema(r)
    assert r.json()["title"] == "Error"
    assert r.json()["detail"] == "No se pudo procesar la solicitud."


def test_respuesta_problema_sin_errores():
    cuerpo = json.loads(respuesta_problema(404, "/x").body)
    assert "errores" not in cuerpo


def test_400_no_repite_valor_anidado(cliente_errores):
    r = cliente_errores.post(
        "/prueba/cuerpo-modelo",
        json={"datos": {"codigo": "secreto123"}, "lista": ["otro"]},
    )
    assert r.status_code == 400
    assert es_problema(r)
    assert "secreto123" not in r.text
    errores = r.json()["errores"]
    assert len(errores) >= 1
    assert all(e["mensaje"] == "Valor no válido." for e in errores)


def test_valores_escalares_recorre_anidados():
    assert valores_escalares({"a": {"b": "x1"}, "c": ["y2", 3], "d": None, "e": ""}) == [
        "x1",
        "y2",
        "3",
    ]


def test_valores_escalares_escalar_y_none():
    assert valores_escalares("abc") == ["abc"]
    assert valores_escalares(None) == []

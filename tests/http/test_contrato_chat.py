from app.main import app as app_principal


def test_mensaje_chat():
    s = app_principal.openapi()["components"]["schemas"]
    assert s["MensajeChat"]["properties"]["rol"]["enum"] == ["usuario", "asistente"]
    assert s["MensajeChat"]["properties"]["texto"]["maxLength"] == 1000
    assert sorted(s["MensajeChat"]["required"]) == ["rol", "texto"]


def test_chat_request():
    s = app_principal.openapi()["components"]["schemas"]
    mensajes = s["ChatRequest"]["properties"]["mensajes"]
    assert mensajes["minItems"] == 1
    assert mensajes["maxItems"] == 12
    assert mensajes["items"] == {"$ref": "#/components/schemas/MensajeChat"}
    eps = s["ChatRequest"]["properties"]["epsSeleccionadas"]
    assert eps["type"] == "array"
    assert eps["items"] == {"type": "string"}
    assert s["ChatRequest"]["required"] == ["mensajes"]


def test_fuente_y_accion():
    s = app_principal.openapi()["components"]["schemas"]
    assert sorted(s["FuenteChat"]["required"]) == ["herramienta", "semestre"]
    assert s["AccionChat"]["properties"]["tipo"]["enum"] == ["ver-ficha", "comparar"]
    assert sorted(s["AccionChat"]["required"]) == ["eps", "texto", "tipo"]


def test_chat_dto():
    s = app_principal.openapi()["components"]["schemas"]
    assert sorted(s["ChatDto"]["required"]) == [
        "accion",
        "fuentes",
        "generadoPor",
        "respuesta",
        "sugerencias",
    ]
    assert s["ChatDto"]["properties"]["sugerencias"]["maxItems"] == 3
    accion_any_of = s["ChatDto"]["properties"]["accion"]["anyOf"]
    assert {"$ref": "#/components/schemas/AccionChat"} in accion_any_of
    assert {"type": "null"} in accion_any_of
    assert s["ChatDto"]["properties"]["generadoPor"]["enum"] == ["ia", "respaldo"]


def test_chat_response():
    s = app_principal.openapi()["components"]["schemas"]
    assert s["ChatResponse"]["properties"]["data"] == {"$ref": "#/components/schemas/ChatDto"}
    assert s["ChatResponse"]["properties"]["meta"] == {"$ref": "#/components/schemas/Meta"}


def test_ruta_chat():
    ruta = app_principal.openapi()["paths"]["/api/v1/chat"]["post"]
    assert ruta["requestBody"]["required"] is True
    assert ruta["requestBody"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ChatRequest"
    }
    assert ruta["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ChatResponse"
    }
    for codigo in ("400", "429", "500"):
        assert list(ruta["responses"][codigo]["content"]) == ["application/problem+json"]
    assert "422" not in ruta["responses"]


def test_sin_esquemas_de_validacion_huerfanos():
    s = app_principal.openapi()["components"]["schemas"]
    assert "HTTPValidationError" not in s
    assert "ValidationError" not in s

from pathlib import Path

from app.config import Config


def test_valores_por_defecto(monkeypatch):
    for variable in ("GOOGLE_API_KEY", "LLM_MODEL", "CORS_ORIGIN", "DATOS_DIR"):
        monkeypatch.delenv(variable, raising=False)

    config = Config(_env_file=None)

    assert config.datos_dir == Path("data/processed")
    assert config.cors_origin == "http://localhost:3000"
    assert config.origenes_cors == ["http://localhost:3000"]
    assert config.google_api_key is None
    assert config.llm_model is None


def test_lee_variables_de_entorno(monkeypatch):
    monkeypatch.setenv("DATOS_DIR", "/tmp/datos")
    monkeypatch.setenv("CORS_ORIGIN", "https://a.vercel.app")
    monkeypatch.setenv("LLM_MODEL", "modelo-x")
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-123")

    config = Config(_env_file=None)

    assert config.datos_dir == Path("/tmp/datos")
    assert config.origenes_cors == ["https://a.vercel.app"]
    assert config.llm_model == "modelo-x"
    assert config.google_api_key.get_secret_value() == "clave-123"


def test_origenes_cors_lista_con_espacios_y_barra():
    config = Config(
        _env_file=None,
        cors_origin="https://a.vercel.app/, http://localhost:3000",
    )

    assert config.origenes_cors == ["https://a.vercel.app", "http://localhost:3000"]


def test_origenes_cors_ignora_vacios():
    config = Config(_env_file=None, cors_origin="https://a.vercel.app,,")

    assert config.origenes_cors == ["https://a.vercel.app"]


def test_variable_vacia_usa_defecto(monkeypatch):
    monkeypatch.setenv("CORS_ORIGIN", "")

    config = Config(_env_file=None)

    assert config.cors_origin == "http://localhost:3000"


def test_clave_no_aparece_en_repr():
    config = Config(_env_file=None, google_api_key="clave-secreta-123")

    assert "clave-secreta-123" not in repr(config)
    assert "clave-secreta-123" not in str(config.model_dump())

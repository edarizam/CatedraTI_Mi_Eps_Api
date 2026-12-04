# Tareas 001 — Esqueleto de la API

Plan: `specs/001-esqueleto-api/plan.md`. Firmas, mensajes y algoritmos exactos: secciones 4 y 5 del plan. Una tarea por llamada, en orden; pruebas primero.

Verificación común al final de cada tarea (la llamamos **VERIFICAR**):

```
uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

Si solo falla el formato o el orden de imports, ejecuta `uv run ruff format . && uv run ruff check --fix .` y repite VERIFICAR. Nunca modifiques `scripts/limpiar.py` ni `scripts/perfilar.py`. Nunca leas `.env`.

---

- [x] **T1. Proyecto con uv, ruff y pytest.** RNF-1, RNF-2, RNF-4
  - Skills: ninguna.
  - Archivos: `pyproject.toml`, `.python-version`, `uv.lock`, `.env.example`, `tests/test_entorno.py`.
  - Pasos:
    1. En la raíz del repositorio: `uv init --bare --name mi-eps-api --python 3.12` y luego `uv python pin 3.12`.
    2. Escribe `tests/test_entorno.py` (pruebas abajo) y ejecuta `uv run pytest -q tests/test_entorno.py`: debe fallar porque faltan las dependencias.
    3. `uv add "fastapi>=0.115" "uvicorn>=0.32" "pydantic>=2.11" "pydantic-settings>=2.7"`
    4. `uv add --dev "pytest>=8" "httpx>=0.27" "ruff>=0.8"`
    5. Agrega al final de `pyproject.toml`, tal cual:
       ```toml
       [tool.ruff]
       line-length = 100
       target-version = "py312"
       extend-exclude = ["scripts/limpiar.py", "scripts/perfilar.py"]

       [tool.ruff.lint]
       select = ["E", "F", "I"]

       [tool.pytest.ini_options]
       testpaths = ["tests"]
       pythonpath = ["."]
       ```
    6. Crea `.env.example` con exactamente estas 4 líneas:
       ```
       GOOGLE_API_KEY=
       LLM_MODEL=
       CORS_ORIGIN=http://localhost:3000
       DATOS_DIR=data/processed
       ```
  - Pruebas (`tests/test_entorno.py`):
    - `test_version_de_python`: `sys.version_info[:2] >= (3, 12)` → verdadero.
    - `test_dependencias_instaladas`: `import fastapi, uvicorn, pydantic_settings, httpx` no falla, y `tuple(int(x) for x in pydantic.VERSION.split(".")[:2]) >= (2, 11)`.
  - Comando: VERIFICAR, luego `uv sync --locked` y `git diff --quiet scripts/limpiar.py scripts/perfilar.py`.
  - Hecho cuando: 2 pruebas pasan, ruff no reporta errores, `uv sync --locked` termina con código 0 y los dos scripts de Gerson no tienen cambios.

---

- [x] **T2. Configuración por variables de entorno.** RF-6, RF-7, RF-9
  - Skills: ninguna.
  - Archivos: `app/__init__.py` (vacío), `app/config.py`, `tests/test_config.py`.
  - Pasos: escribe las pruebas, comprueba que fallan y crea `Config` con la firma exacta de la sección 4 del plan (`pydantic_settings.BaseSettings`, `SettingsConfigDict`, `pydantic.SecretStr`, propiedad `origenes_cors`).
  - Pruebas (`tests/test_config.py`); en todas se crea `Config(_env_file=None, ...)`:
    - `test_valores_por_defecto(monkeypatch)`: `monkeypatch.delenv(v, raising=False)` para `GOOGLE_API_KEY`, `LLM_MODEL`, `CORS_ORIGIN` y `DATOS_DIR`. Con `Config(_env_file=None)` → `datos_dir == Path("data/processed")`, `cors_origin == "http://localhost:3000"`, `origenes_cors == ["http://localhost:3000"]`, `google_api_key is None` y `llm_model is None`.
    - `test_lee_variables_de_entorno(monkeypatch)`: `setenv` de `DATOS_DIR="/tmp/datos"`, `CORS_ORIGIN="https://a.vercel.app"`, `LLM_MODEL="modelo-x"` y `GOOGLE_API_KEY="clave-123"` → `datos_dir == Path("/tmp/datos")`, `origenes_cors == ["https://a.vercel.app"]`, `llm_model == "modelo-x"` y `google_api_key.get_secret_value() == "clave-123"`.
    - `test_origenes_cors_lista_con_espacios_y_barra`: `cors_origin="https://a.vercel.app/, http://localhost:3000"` → `origenes_cors == ["https://a.vercel.app", "http://localhost:3000"]`.
    - `test_origenes_cors_ignora_vacios`: `cors_origin="https://a.vercel.app,,"` → `["https://a.vercel.app"]`.
    - `test_variable_vacia_usa_defecto(monkeypatch)`: `setenv("CORS_ORIGIN", "")` → `cors_origin == "http://localhost:3000"`.
    - `test_clave_no_aparece_en_repr`: `Config(_env_file=None, google_api_key="clave-secreta-123")` → `"clave-secreta-123"` no está en `repr(config)` ni en `str(config.model_dump())`.
  - Comando: `uv run pytest -q tests/test_config.py` y luego VERIFICAR.
  - Hecho cuando: las 6 pruebas pasan y VERIFICAR termina sin errores.

---

- [x] **T3. Lectura de `meta.json` (ACL).** RF-3, RF-5
  - Skills: ninguna.
  - Archivos: `app/infrastructure/__init__.py` (vacío), `app/infrastructure/datos/__init__.py` (vacío), `app/infrastructure/datos/meta.py`, `tests/test_meta.py`.
  - Pasos: escribe las pruebas, comprueba que fallan y crea `ErrorDatos` y `cargar_datos_hasta(datos_dir: Path) -> str` con los mensajes exactos de la sección 4 del plan. Usa `ruta.is_file()`, `json.loads(ruta.read_text(encoding="utf-8"))` y `raise ErrorDatos(...) from error`.
  - Pruebas (`tests/test_meta.py`); en las que usan `tmp_path`, se escribe `tmp_path / "meta.json"` con `write_text(..., encoding="utf-8")`:
    - `test_lee_hasta_de_los_datos_reales`: `cargar_datos_hasta(Path("data/processed"))` → `"2026-06"`.
    - `test_ignora_campos_extra`: `'{"hasta": "2026-06", "otro": 1}'` → `"2026-06"`.
    - `test_no_valida_formato`: `'{"hasta": "junio"}'` → `"junio"`.
    - `test_sin_archivo`: `tmp_path` vacío → `pytest.raises(ErrorDatos)`; `str(error)` contiene `str(tmp_path / "meta.json")` y `"el archivo no existe"`.
    - `test_json_invalido`: `'{no es json'` → `ErrorDatos` cuyo texto contiene `"no es JSON válido"`.
    - `test_sin_hasta`: `'{"desde": "2025-01"}'` → `ErrorDatos` cuyo texto contiene `"falta el campo 'hasta'"`.
    - `test_hasta_nulo`: `'{"hasta": null}'` → `ErrorDatos` con `"falta el campo 'hasta'"`.
    - `test_json_que_no_es_objeto`: `'[1, 2]'` → `ErrorDatos` con `"falta el campo 'hasta'"`.
  - Comando: `uv run pytest -q tests/test_meta.py` y luego VERIFICAR.
  - Hecho cuando: las 8 pruebas pasan y VERIFICAR termina sin errores.

---

- [x] **T4. Esquemas del contrato con alias camelCase.** RF-1, RF-21
  - Skills: `api-fastapi`.
  - Archivos: `app/http/__init__.py` (vacío), `app/http/rutas/__init__.py` (vacío), `app/http/esquemas.py`, `tests/http/test_esquemas.py`.
  - Pasos: escribe las pruebas, comprueba que fallan y crea `_alias`, `Esquema`, `Meta`, `Respuesta`, `SaludDto`, `RespuestaSalud`, `ErrorCampoDto` y `ProblemaDto` exactamente como en la sección 4 del plan. Imports: `re`, `typing.Generic`, `typing.Literal`, `typing.TypeVar`, `pydantic.BaseModel`, `pydantic.ConfigDict` y `pydantic.alias_generators.to_camel`.
  - Pruebas (`tests/http/test_esquemas.py`). Define en el archivo `class EsquemaTasa(Esquema): tasa_10k: float; datos_hasta: str`:
    - `test_alias_con_numeros`: `_alias("tasa_10k") == "tasa10k"`, `_alias("datos_hasta") == "datosHasta"`, `_alias("semestre_base") == "semestreBase"` y `_alias("estado") == "estado"`.
    - `test_esquema_serializa_en_camel`: `EsquemaTasa(tasa_10k=1.5, datos_hasta="2026-06").model_dump(by_alias=True)` → `{"tasa10k": 1.5, "datosHasta": "2026-06"}`.
    - `test_esquema_acepta_alias`: `EsquemaTasa.model_validate({"tasa10k": 1.5, "datosHasta": "x"}).tasa_10k == 1.5`.
    - `test_respuesta_salud_forma`: `RespuestaSalud(data=SaludDto(estado="ok", version="2026-06"), meta=Meta(datos_hasta="2026-06")).model_dump(by_alias=True)` → `{"data": {"estado": "ok", "version": "2026-06"}, "meta": {"datosHasta": "2026-06"}}`.
    - `test_problema_omite_errores_vacios`: `ProblemaDto(title="No encontrado", status=404, detail="x", instance="/a").model_dump(by_alias=True, exclude_none=True)` → `{"type": "about:blank", "title": "No encontrado", "status": 404, "detail": "x", "instance": "/a"}`.
    - `test_problema_con_errores`: con `errores=[ErrorCampoDto(campo="query.n", mensaje="m")]`, el dump contiene `"errores": [{"campo": "query.n", "mensaje": "m"}]`.
  - Comando: `uv run pytest -q tests/http/test_esquemas.py` y luego VERIFICAR.
  - Hecho cuando: las 6 pruebas pasan y VERIFICAR termina sin errores.

---

- [x] **T5. Errores `problem+json` y rutas de prueba.** RF-10, RF-11, RF-12, RF-13, RF-14, RF-16, RNF-6
  - Skills: `api-fastapi`.
  - Archivos: `app/http/errores.py`, `tests/http/rutas_prueba.py`, `tests/http/conftest.py`, `tests/http/test_errores.py`.
  - Pasos:
    1. Crea `tests/http/rutas_prueba.py` (solo pruebas; nunca se importa desde `app/`) con `router_prueba = APIRouter(prefix="/prueba")` y:
       - `class EsquemaPrueba(Esquema): tasa_10k: float; datos_hasta: str`
       - `class CuerpoPrueba(BaseModel): codigo: str`, con `@field_validator("codigo")` y `@classmethod` `validar_codigo(cls, valor: str) -> str` que **siempre** hace `raise ValueError(f"el codigo {valor} no es valido")`.
       - `GET /error` → `ruta_error() -> None`: `raise RuntimeError("fallo con texto-del-usuario")`.
       - `GET /numero` → `ruta_numero(numero: int) -> dict[str, int]`: devuelve `{"numero": numero}`.
       - `POST /cuerpo` → `ruta_cuerpo(cuerpo: CuerpoPrueba) -> dict[str, str]`: devuelve `{"codigo": cuerpo.codigo}`.
       - `GET /tetera` → `ruta_tetera() -> None`: `raise HTTPException(status_code=418)` (de `fastapi`).
       - `GET /no-encontrado` → `ruta_no_encontrado() -> None`: `raise HTTPException(status_code=404, detail="No existe la EPS pedida.")`.
       - `GET /texto/{n}` → `ruta_texto(n: int) -> PlainTextResponse`: devuelve `PlainTextResponse("a" * n)`.
       - `GET /esquema` con `response_model=EsquemaPrueba` → `ruta_esquema() -> EsquemaPrueba`: devuelve `EsquemaPrueba(tasa_10k=1.5, datos_hasta="2026-06")`.
    2. Crea `tests/http/conftest.py` con la fixture `cliente_errores() -> TestClient`: `app = FastAPI()`, `registrar_errores(app)`, `app.include_router(router_prueba)` y `return TestClient(app)`. Importa con `from rutas_prueba import router_prueba`.
    3. Escribe las pruebas y comprueba que fallan.
    4. Crea `app/http/errores.py` con las constantes, funciones y clase de las secciones 4 y 5 del plan. `logger = logging.getLogger(__name__)`. No registres un manejador para `Exception`.
  - Pruebas (`tests/http/test_errores.py`, fixture `cliente_errores`). "Es problema" significa que `r.headers["content-type"].startswith("application/problem+json")`:
    - `test_404_es_problema`: `get("/no-existe?x=1")` → 404, es problema y `r.json() == {"type": "about:blank", "title": "No encontrado", "status": 404, "detail": "La ruta pedida no existe.", "instance": "/no-existe"}`.
    - `test_404_conserva_detalle_propio`: `get("/prueba/no-encontrado")` → 404, `title == "No encontrado"` y `detail == "No existe la EPS pedida."`.
    - `test_405_es_problema`: `post("/prueba/numero")` → 405, es problema, `title == "Método no permitido"`, `detail == "El método no está permitido en esta ruta."` y `"GET" in r.headers["allow"]`.
    - `test_400_en_lugar_de_422`: `get("/prueba/numero", params={"numero": "abc"})` → 400, es problema, `title == "Solicitud inválida"`, `detail == "La solicitud tiene datos inválidos."`, `instance == "/prueba/numero"`, `len(errores) == 1`, `errores[0]["campo"] == "query.numero"`, `errores[0]["mensaje"]` es texto no vacío y `"abc" not in r.text`.
    - `test_400_parametro_faltante`: `get("/prueba/numero")` → 400 y `errores[0]["campo"] == "query.numero"`.
    - `test_400_no_repite_valor_recibido`: `post("/prueba/cuerpo", json={"codigo": "secreto123"})` → 400, `errores == [{"campo": "body.codigo", "mensaje": "Valor no válido."}]` y `"secreto123" not in r.text`.
    - `test_500_es_problema`: `get("/prueba/error")` → 500, es problema y `r.json() == {"type": "about:blank", "title": "Error interno", "status": 500, "detail": "Ocurrió un error interno. Intenta de nuevo más tarde.", "instance": "/prueba/error"}`. Además, `"texto-del-usuario"`, `"RuntimeError"` y `"Traceback"` no están en `r.text`.
    - `test_codigo_sin_titulo_propio`: `get("/prueba/tetera")` → 418, es problema, `title == "Error"` y `detail == "No se pudo procesar la solicitud."`.
    - `test_respuesta_problema_sin_errores`: `json.loads(respuesta_problema(404, "/x").body)` no tiene la clave `"errores"`.
  - Comando: `uv run pytest -q tests/http/test_errores.py` y luego VERIFICAR.
  - Hecho cuando: las 9 pruebas pasan y VERIFICAR termina sin errores.

---

- [x] **T6. Ruta `/api/v1/salud` y fábrica `crear_app`.** RF-1, RF-2, RF-3, RF-4, RF-5, RF-8, RF-9, RF-14
  - Skills: `api-fastapi`.
  - Archivos: `app/http/rutas/salud.py`, `app/main.py`, `tests/conftest.py`, `tests/http/conftest.py` (modificar), `tests/http/test_salud.py`.
  - Pasos:
    1. Crea `tests/conftest.py` con las fixtures:
       - `dir_datos(tmp_path: Path) -> Path`: escribe `tmp_path / "meta.json"` con `'{"hasta": "2026-06", "desde": "2025-01"}'` y devuelve `tmp_path`.
       - `config_prueba(dir_datos: Path) -> Config`: `Config(_env_file=None, datos_dir=dir_datos, cors_origin="https://front.example.com,http://localhost:3000", google_api_key=None, llm_model=None)`.
    2. Agrega a `tests/http/conftest.py` la fixture `cliente(config_prueba: Config) -> TestClient`, que devuelve `TestClient(crear_app(config_prueba))`.
    3. Escribe las pruebas y comprueba que fallan.
    4. Crea `app/http/rutas/salud.py` (sección 4 y algoritmo `obtener_salud` del plan).
    5. Crea `app/main.py` con `crear_app` **sin** GZip, **sin** CORS y **sin** `app.openapi` (se agregan en T7 y T8). Orden: cargar `datos_hasta` (con `logger.error` y relanzar si hay `ErrorDatos`), crear `FastAPI(title="Mi EPS en cifras API", version="0.1.0")`, `app.state.datos_hasta = datos_hasta`, `registrar_errores(app)` y `app.include_router(salud.router)`. Al final del módulo: `app = crear_app()`.
  - Pruebas (`tests/http/test_salud.py`):
    - `test_salud_responde_ok(cliente)`: `get("/api/v1/salud")` → 200 y `r.json() == {"data": {"estado": "ok", "version": "2026-06"}, "meta": {"datosHasta": "2026-06"}}`.
    - `test_salud_no_store(cliente)`: `r.headers["cache-control"] == "no-store"`.
    - `test_salud_usa_campo_hasta(tmp_path)`: `meta.json` = `'{"hasta": "2030-01"}'`; con `crear_app(Config(_env_file=None, datos_dir=tmp_path))` → `data.version == "2030-01"` y `meta.datosHasta == "2030-01"`.
    - `test_salud_con_datos_reales`: `crear_app(Config(_env_file=None, datos_dir=Path("data/processed")))` → `data.version == "2026-06"`.
    - `test_salud_no_vuelve_a_leer_meta(config_prueba, dir_datos)`: `app = crear_app(config_prueba)`, luego `(dir_datos / "meta.json").unlink()`; `TestClient(app).get("/api/v1/salud")` → 200 y `version == "2026-06"`.
    - `test_arranca_sin_clave_ni_modelo(config_prueba, cliente)`: `config_prueba.google_api_key is None`, `config_prueba.llm_model is None` y `/api/v1/salud` → 200.
    - `test_no_arranca_sin_meta(tmp_path, caplog)`: `pytest.raises(ErrorDatos)` al llamar `crear_app(Config(_env_file=None, datos_dir=tmp_path))`, y `str(tmp_path / "meta.json") in caplog.text`.
    - `test_no_arranca_sin_hasta(tmp_path, caplog)`: `meta.json` = `'{"desde": "2025-01"}'` → `ErrorDatos`, y `"falta el campo 'hasta'" in caplog.text`.
    - `test_post_salud_es_405(cliente)`: `post("/api/v1/salud")` → 405, `content-type` empieza por `application/problem+json` e `instance == "/api/v1/salud"`.
    - `test_clave_no_se_expone(dir_datos, caplog)`: `caplog.set_level(logging.DEBUG)`; `config = Config(_env_file=None, datos_dir=dir_datos, google_api_key="clave-secreta-123", llm_model="modelo-x")`; `app = crear_app(config)`; `r = TestClient(app).get("/api/v1/salud")`. `"clave-secreta-123"` no está en `r.text`, ni en `json.dumps(app.openapi())`, ni en `caplog.text`.
  - Comando: `uv run pytest -q tests/http/test_salud.py` y luego VERIFICAR.
  - Hecho cuando: las 10 pruebas pasan, VERIFICAR termina sin errores y `uv run python -c "import app.main"` termina con código 0.

---

- [x] **T7. CORS y GZip.** RF-15, RF-17, RF-18, RF-19, RF-20, RF-21
  - Skills: `api-fastapi`.
  - Archivos: `app/main.py` (modificar), `tests/http/conftest.py` (modificar), `tests/http/test_middlewares.py`.
  - Pasos:
    1. Agrega a `tests/http/conftest.py` la fixture `cliente_completo(config_prueba: Config) -> TestClient`: `app = crear_app(config_prueba)`, `app.include_router(router_prueba)` y `return TestClient(app)`.
    2. Escribe las pruebas y comprueba que las de CORS y GZip fallan.
    3. En `crear_app`, deja este orden exacto (Starlette pone por fuera el último middleware agregado):
       1. `app.add_middleware(GZipMiddleware, minimum_size=1001)`, justo **antes** de `registrar_errores(app)`.
       2. `registrar_errores(app)`, que ya existe desde T6.
       3. `app.add_middleware(CORSMiddleware, allow_origins=config.origenes_cors, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])`, justo **después** de `registrar_errores(app)`.

       La pila queda, de fuera hacia dentro: CORS → `MiddlewareErrores` → GZip. No pongas GZip después de `registrar_errores`: si queda por fuera de `MiddlewareErrores`, comprime respuestas de 1.000 bytes o menos. Imports: `from fastapi.middleware.gzip import GZipMiddleware` y `from fastapi.middleware.cors import CORSMiddleware`.
  - Pruebas (`tests/http/test_middlewares.py`, fixture `cliente_completo`). Constantes: `PERMITIDO = "https://front.example.com"` y `OTRO = "https://otro.example.com"`. "ACAO" es `r.headers.get("access-control-allow-origin")`:
    - `test_cors_origen_permitido`: `get("/api/v1/salud", headers={"Origin": PERMITIDO})` → 200 y ACAO `== PERMITIDO`.
    - `test_cors_segundo_origen_de_la_lista`: `Origin: http://localhost:3000` → ACAO `== "http://localhost:3000"`.
    - `test_cors_barra_final_en_config(dir_datos)`: `crear_app(Config(_env_file=None, datos_dir=dir_datos, cors_origin="https://front.example.com/"))`, `Origin: PERMITIDO` → ACAO `== PERMITIDO`.
    - `test_cors_origen_no_permitido`: `Origin: OTRO` → 200 y ACAO `is None`.
    - `test_preflight_permitido`: `options("/api/v1/salud", headers={"Origin": PERMITIDO, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})` → 200, ACAO `== PERMITIDO`, `"POST" in r.headers["access-control-allow-methods"]` y `"content-type" in r.headers["access-control-allow-headers"].lower()`.
    - `test_preflight_origen_no_permitido`: el mismo `options` con `Origin: OTRO` → 400, ACAO `is None` y `content-type` **no** empieza por `application/problem+json` (excepción declarada).
    - `test_cors_en_404`: `get("/no-existe", headers={"Origin": PERMITIDO})` → 404, es problema y ACAO `== PERMITIDO`.
    - `test_cors_en_400`: `get("/prueba/numero", params={"numero": "abc"}, headers={"Origin": PERMITIDO})` → 400 y ACAO `== PERMITIDO`.
    - `test_cors_en_500`: `get("/prueba/error", headers={"Origin": PERMITIDO})` → 500, es problema y ACAO `== PERMITIDO`.
    - `test_gzip_mayor_a_1000`: `get("/prueba/texto/1001", headers={"Accept-Encoding": "gzip"})` → `r.headers.get("content-encoding") == "gzip"` y `r.text == "a" * 1001`.
    - `test_gzip_igual_a_1000_sin_comprimir`: `/prueba/texto/1000` con el mismo encabezado → `"content-encoding" not in r.headers`.
    - `test_salud_sin_comprimir`: `/api/v1/salud` con `Accept-Encoding: gzip` → `"content-encoding" not in r.headers`.
    - `test_esquema_camel_por_http`: `get("/prueba/esquema")` → `r.json() == {"tasa10k": 1.5, "datosHasta": "2026-06"}`.
  - Comando: `uv run pytest -q tests/http/test_middlewares.py` y luego VERIFICAR.
  - Hecho cuando: las 13 pruebas pasan y VERIFICAR (incluidas las pruebas de T5 y T6) termina sin errores.

---

- [x] **T8. OpenAPI con `problem+json`, exportador y `openapi.json`.** RF-22, RF-23, RF-24, RNF-6, RNF-7
  - Skills: `api-fastapi`.
  - Archivos: `app/http/contrato.py`, `app/main.py` (modificar), `scripts/exportar_openapi.py`, `openapi.json` (generado), `tests/http/test_contrato.py`.
  - Pasos:
    1. Escribe las pruebas y comprueba que fallan.
    2. Crea `app/http/contrato.py` con `openapi_con_problemas(app: FastAPI) -> dict[str, Any]` (algoritmo del plan; `from fastapi.openapi.utils import get_openapi`).
    3. En `crear_app`, antes de `return app`:
       ```python
       def _openapi() -> dict[str, Any]:
           return openapi_con_problemas(app)

       app.openapi = _openapi  # type: ignore[method-assign]
       ```
    4. Crea `scripts/exportar_openapi.py`: docstring de uso, `import json`, `import sys`, `from pathlib import Path`, `RAIZ = Path(__file__).resolve().parent.parent`, `sys.path.insert(0, str(RAIZ))`, `from app.main import app  # noqa: E402`, `def exportar(destino: Path) -> None` (algoritmo del plan) y un bloque `if __name__ == "__main__":` que usa `Path(sys.argv[1])` si hay argumento o, si no, `RAIZ / "openapi.json"`, llama a `exportar` e imprime `f"Contrato escrito en {destino}"`.
    5. Ejecuta `uv run python scripts/exportar_openapi.py` para crear `openapi.json` en la raíz.
  - Pruebas (`tests/http/test_contrato.py`). Usa `from app.main import app as app_principal` y `RAIZ = Path(__file__).resolve().parents[2]`:
    - `test_salud_200_documentada`: `app_principal.openapi()["paths"]["/api/v1/salud"]["get"]["responses"]["200"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/RespuestaSalud"}`.
    - `test_salud_500_es_problem_json`: en esa operación, `list(responses["500"]["content"]) == ["application/problem+json"]` y su `schema == {"$ref": "#/components/schemas/ProblemaDto"}`.
    - `test_problema_en_componentes`: en `components.schemas.ProblemaDto.properties` están `type`, `title`, `status`, `detail`, `instance` y `errores`; `"errores" not in ProblemaDto.get("required", [])`; `"ErrorCampoDto"` está en `components.schemas`.
    - `test_meta_en_camel`: `"datosHasta"` está en `components.schemas.Meta.properties`.
    - `test_sin_rutas_de_prueba`: ninguna clave de `json.loads((RAIZ / "openapi.json").read_text(encoding="utf-8"))["paths"]` empieza por `"/prueba"`.
    - `test_exportar_es_determinista_y_al_dia(tmp_path)`: `subprocess.run([sys.executable, "scripts/exportar_openapi.py", str(tmp_path / "a.json")], cwd=RAIZ, check=True)` y lo mismo con `b.json` → `a.read_bytes() == b.read_bytes() == (RAIZ / "openapi.json").read_bytes()`.
    - `test_openapi_json_coincide_con_app`: `json.loads((RAIZ / "openapi.json").read_text(encoding="utf-8")) == app_principal.openapi()`.
    - `test_docs_activa`: `TestClient(app_principal).get("/docs").status_code == 200`.
  - Comando: `uv run python scripts/exportar_openapi.py`, `uv run pytest -q tests/http/test_contrato.py` y luego VERIFICAR.
  - Hecho cuando: las 8 pruebas pasan, `openapi.json` existe en la raíz y VERIFICAR termina sin errores.

---

- [x] **T9. Verificación final de la spec.** RNF-1, RNF-2, RNF-3, RNF-4; criterios de finalización
  - Skills: ninguna.
  - Archivos: ninguno nuevo. Solo se corrige si un comando falla, y solo dentro de los archivos de T1 a T8.
  - Pasos (en este orden; cada uno debe dar lo esperado):
    1. VERIFICAR → todo en verde.
    2. `uv sync --locked` → código 0.
    3. `uv run python scripts/exportar_openapi.py && git diff --exit-code openapi.json` → sin diferencias.
    4. `DATOS_DIR=/tmp/no-existe-001 uv run python -c "import app.main"` → código distinto de 0, y en la salida de error aparece `/tmp/no-existe-001/meta.json: el archivo no existe`.
    5. `uv run uvicorn app.main:app --port 8000 &`, `sleep 3`, `curl -s http://localhost:8000/api/v1/salud` → exactamente `{"data":{"estado":"ok","version":"2026-06"},"meta":{"datosHasta":"2026-06"}}`; luego detén el proceso con `kill %1`.
    6. `git diff --quiet scripts/limpiar.py scripts/perfilar.py` → código 0.
    7. `git ls-files .env` → salida vacía. `.env.example` tiene las 4 variables y `GOOGLE_API_KEY` sin valor.
  - Pruebas: no se agregan; esta tarea solo comprueba.
  - Comando: los 7 pasos de arriba.
  - Hecho cuando: los 7 pasos dan el resultado esperado. Informa al orquestador para que el revisor valide y el pull request avise al front que ya existe `openapi.json`.

---

- [x] **T10. Corrección: no filtrar valores anidados en los mensajes de validación.** RF-11, RF-12
  - Skills: `api-fastapi`.
  - Archivos: `app/http/errores.py` (modificar), `tests/http/rutas_prueba.py` (modificar), `tests/http/test_errores.py` (modificar).
  - Pasos:
    1. En `tests/http/rutas_prueba.py`, agrega (con `from pydantic import model_validator` y `from typing import Any`):
       - `class CuerpoModeloPrueba(BaseModel): datos: dict[str, str]; lista: list[str]` con `@model_validator(mode="after")`, `validar(self) -> "CuerpoModeloPrueba"`, que **siempre** hace `raise ValueError(f"el codigo {self.datos['codigo']} no es valido")`.
       - `POST /cuerpo-modelo` → `ruta_cuerpo_modelo(cuerpo: CuerpoModeloPrueba) -> dict[str, Any]`: devuelve `cuerpo.model_dump()`.
    2. Agrega las pruebas a `tests/http/test_errores.py` y comprueba que `test_400_no_repite_valor_anidado` falla.
    3. En `app/http/errores.py`, crea `valores_escalares(valor: object) -> list[str]` y cambia `errores_de_validacion` para usarla, exactamente como en la sección 5 del plan. No cambies nada más.
    4. Si la tarea T8 ya está hecha, ejecuta `uv run python scripts/exportar_openapi.py` (no debe cambiar `openapi.json`, porque las rutas de prueba no están en la app).
  - Pruebas (fixture `cliente_errores`):
    - `test_400_no_repite_valor_anidado`: `post("/prueba/cuerpo-modelo", json={"datos": {"codigo": "secreto123"}, "lista": ["otro"]})` → 400, es problema, `"secreto123" not in r.text`, `len(r.json()["errores"]) >= 1` y todos los `mensaje` son `"Valor no válido."`.
    - `test_valores_escalares_recorre_anidados`: `valores_escalares({"a": {"b": "x1"}, "c": ["y2", 3], "d": None, "e": ""})` → `["x1", "y2", "3"]`.
    - `test_valores_escalares_escalar_y_none`: `valores_escalares("abc") == ["abc"]` y `valores_escalares(None) == []`.
    - Las pruebas de T5 siguen pasando sin cambios, en particular `test_400_en_lugar_de_422` y `test_400_no_repite_valor_recibido`.
  - Comando: `uv run pytest -q tests/http/test_errores.py` y luego VERIFICAR.
  - Hecho cuando: las 3 pruebas nuevas y las de T5 pasan, VERIFICAR termina sin errores y `git diff --exit-code openapi.json` no muestra diferencias.

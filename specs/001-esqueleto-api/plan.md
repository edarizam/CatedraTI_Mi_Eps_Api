# Plan 001 — Esqueleto de la API

Spec: `specs/001-esqueleto-api/spec.md` (aprobada). Skills para el implementador: `api-fastapi` en las tareas que tocan `app/http/` o `app/main.py`; ninguna otra (cada tarea lo dice).

## 1. Resumen

Se crea el proyecto con uv (Python 3.12), ruff y pytest. La app se arma con una fábrica `crear_app(config)` que lee `meta.json` una vez, registra los errores `problem+json`, CORS, GZip y la ruta `GET /api/v1/salud`.
`scripts/exportar_openapi.py` escribe `openapi.json` con un post-proceso que publica los errores como `application/problem+json`. Lo que `/salud` no permite probar se prueba con rutas que existen solo en `tests/`.

## 2. Dependencias (todas; no se agrega ninguna otra)

| Paquete | Grupo | Para qué |
| --- | --- | --- |
| `fastapi>=0.115` | ejecución | Framework HTTP (trae `starlette`, que se importa para `HTTPException`, `BaseHTTPMiddleware`, CORS y GZip) |
| `uvicorn>=0.32` | ejecución | Servidor (comando de Render) |
| `pydantic>=2.11` | ejecución | Esquemas; 2.11 por `validate_by_name` |
| `pydantic-settings>=2.7` | ejecución | `Config` desde variables de entorno |
| `pytest>=8` | dev | Pruebas |
| `httpx>=0.27` | dev | Lo exige `fastapi.testclient.TestClient` |
| `ruff>=0.8` | dev | Lint y formato |

Render instala con `uv sync --frozen --no-dev`: solo el grupo de ejecución. Las dependencias de LangChain, Gemini y slowapi **no** entran en esta spec.

## 3. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `pyproject.toml` | crear | Proyecto, dependencias, config de ruff y pytest | RNF-1, RNF-2 |
| `.python-version` | crear | Fija Python 3.12 | RNF-1 |
| `uv.lock` | crear (lo genera uv) | Versiones exactas | RNF-1 |
| `.env.example` | crear | Las cuatro variables sin secretos | RNF-4 |
| `app/__init__.py` | crear vacío | Paquete | — |
| `app/config.py` | crear | `Config` (pydantic-settings) y lista de orígenes CORS | RF-6, RF-7, RF-9 |
| `app/infrastructure/__init__.py`, `app/infrastructure/datos/__init__.py` | crear vacíos | Paquetes | — |
| `app/infrastructure/datos/meta.py` | crear | ACL: leer `hasta` de `meta.json` | RF-3, RF-5 |
| `app/http/__init__.py`, `app/http/rutas/__init__.py` | crear vacíos | Paquetes | — |
| `app/http/esquemas.py` | crear | Contrato: base camelCase, `Meta`, `Respuesta[T]`, `SaludDto`, `RespuestaSalud`, `ErrorCampoDto`, `ProblemaDto` | RF-1, RF-21, RF-22 |
| `app/http/errores.py` | crear | Convertir errores en `problem+json` (manejadores + middleware del 500) | RF-10 a RF-14, RF-16 |
| `app/http/rutas/salud.py` | crear | `GET /api/v1/salud` | RF-1, RF-2, RF-4 |
| `app/http/contrato.py` | crear | OpenAPI con errores como `application/problem+json` | RF-22 |
| `app/main.py` | crear | Fábrica `crear_app` (único lugar que arma la app) y `app` del módulo | RF-4, RF-5, RF-8, RF-15, RF-17 a RF-20 |
| `scripts/exportar_openapi.py` | crear | Escribir `openapi.json` | RF-23 |
| `openapi.json` | crear (lo genera el script) | Contrato para el front | RF-22, RF-24 |
| `tests/test_entorno.py` | crear | Python y dependencias instaladas | RNF-1 |
| `tests/test_config.py` | crear | Pruebas de `Config` | RF-6, RF-7, RF-9 |
| `tests/test_meta.py` | crear | Pruebas de `cargar_datos_hasta` | RF-3, RF-5 |
| `tests/conftest.py` | crear | Fixtures `dir_datos`, `config_prueba` | — |
| `tests/http/rutas_prueba.py` | crear | Rutas y esquemas **solo de prueba** | RNF-6 |
| `tests/http/conftest.py` | crear | Fixtures de clientes de prueba | — |
| `tests/http/test_esquemas.py` | crear | Alias camelCase y forma de los esquemas | RF-21 |
| `tests/http/test_errores.py` | crear | 404, 405, 400, 500 y código genérico | RF-10 a RF-14, RF-16 |
| `tests/http/test_salud.py` | crear | `/salud`, arranque y clave | RF-1 a RF-5, RF-8, RF-9 |
| `tests/http/test_middlewares.py` | crear | CORS, preflight, GZip y camelCase por HTTP | RF-15, RF-17 a RF-21 |
| `tests/http/test_contrato.py` | crear | OpenAPI, exportador y `/docs` | RF-22 a RF-24, RNF-6, RNF-7 |

No se crean `app/domain/`, `app/application/` ni `app/http/dependencias.py`: esta spec no tiene servicios ni puertos (constitución, principio 7; RNF-5).

## 4. Interfaces

### `app/config.py`

```python
class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    google_api_key: SecretStr | None = None   # GOOGLE_API_KEY
    llm_model: str | None = None              # LLM_MODEL
    cors_origin: str = "http://localhost:3000"  # CORS_ORIGIN, lista separada por comas
    datos_dir: Path = Path("data/processed")  # DATOS_DIR

    @property
    def origenes_cors(self) -> list[str]:
        # cada valor sin espacios y sin "/" final; se descartan los vacíos
        return [o.strip().rstrip("/") for o in self.cors_origin.split(",") if o.strip()]
```

`cors_origin` es `str` (no `list[str]`) porque pydantic-settings espera JSON para listas.

### `app/infrastructure/datos/meta.py`

```python
class ErrorDatos(Exception): """meta.json no se pudo usar."""

def cargar_datos_hasta(datos_dir: Path) -> str: ...
```

Mensajes exactos de `ErrorDatos` (`ruta = datos_dir / "meta.json"`):
- no existe: `f"{ruta}: el archivo no existe"`
- JSON inválido (`json.JSONDecodeError` o `UnicodeDecodeError`): `f"{ruta}: no es JSON válido"`
- no es objeto, falta `hasta` o `hasta` es `null`: `f"{ruta}: falta el campo 'hasta'"`

Si todo está bien, devuelve `str(contenido["hasta"])` sin validar el formato.

### `app/http/esquemas.py`

```python
def _alias(nombre: str) -> str:
    # to_camel y luego minúscula toda letra que sigue a un dígito: tasa_10k -> tasa10K -> tasa10k
    return re.sub(r"(?<=\d)[A-Z]", lambda m: m.group(0).lower(), to_camel(nombre))

class Esquema(BaseModel):
    model_config = ConfigDict(
        alias_generator=_alias, validate_by_name=True, validate_by_alias=True, frozen=True
    )

class Meta(Esquema):
    datos_hasta: str

T = TypeVar("T")

class Respuesta(Esquema, Generic[T]):
    data: T
    meta: Meta

class SaludDto(Esquema):
    estado: Literal["ok"]
    version: str

class RespuestaSalud(Respuesta[SaludDto]):
    """Respuesta de GET /api/v1/salud."""

class ErrorCampoDto(Esquema):
    campo: str
    mensaje: str

class ProblemaDto(Esquema):
    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str
    errores: list[ErrorCampoDto] | None = None
```

`to_camel` viene de `pydantic.alias_generators`. `RespuestaSalud` existe para que el componente de OpenAPI se llame `RespuestaSalud` y no `Respuesta_SaludDto_`.

### `app/http/errores.py`

```python
TIPO_PROBLEMA = "application/problem+json"
TITULOS: dict[int, str] = {400: "Solicitud inválida", 404: "No encontrado",
                           405: "Método no permitido", 500: "Error interno"}
TITULO_GENERICO = "Error"
DETALLES: dict[int, str] = {
    400: "La solicitud tiene datos inválidos.",
    404: "La ruta pedida no existe.",
    405: "El método no está permitido en esta ruta.",
    500: "Ocurrió un error interno. Intenta de nuevo más tarde.",
}
DETALLE_GENERICO = "No se pudo procesar la solicitud."
MENSAJE_VALOR_OCULTO = "Valor no válido."

def respuesta_problema(status: int, instance: str, detail: str | None = None,
                       errores: list[ErrorCampoDto] | None = None,
                       headers: dict[str, str] | None = None) -> JSONResponse: ...
def valores_escalares(valor: object) -> list[str]: ...
def errores_de_validacion(error: RequestValidationError) -> list[ErrorCampoDto]: ...
async def manejar_validacion(request: Request, error: RequestValidationError) -> JSONResponse: ...
async def manejar_http(request: Request, error: StarletteHTTPException) -> JSONResponse: ...
class MiddlewareErrores(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response: ...
def registrar_errores(app: FastAPI) -> None: ...
```

`StarletteHTTPException` = `from starlette.exceptions import HTTPException as StarletteHTTPException` (cubre también el 404 y el 405 del router).

### `app/http/rutas/salud.py`

```python
router = APIRouter(prefix="/api/v1", tags=["salud"])
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {500: {"model": ProblemaDto, "description": "Error interno"}}

@router.get("/salud", response_model=RespuestaSalud, responses=RESPUESTAS_ERROR)
def obtener_salud(request: Request, response: Response) -> RespuestaSalud: ...
```

### `app/http/contrato.py`

```python
def openapi_con_problemas(app: FastAPI) -> dict[str, Any]: ...
```

### `app/main.py`

```python
logger = logging.getLogger(__name__)

def crear_app(config: Config | None = None) -> FastAPI: ...

app = crear_app()
```

### `scripts/exportar_openapi.py`

```python
RAIZ = Path(__file__).resolve().parent.parent
def exportar(destino: Path) -> None: ...
# uso: uv run python scripts/exportar_openapi.py [destino]   (por defecto RAIZ / "openapi.json")
```

## 5. Algoritmo

**`errores_de_validacion`** (RF-11, RF-12):
```
para cada e en error.errors():
    campo   = ".".join(str(p) for p in e["loc"])          # ("query","numero") -> "query.numero"
    mensaje = e["msg"]
    si algún texto de valores_escalares(e.get("input")) está dentro de mensaje:
        mensaje = MENSAJE_VALOR_OCULTO
    agregar ErrorCampoDto(campo=campo, mensaje=mensaje)
```

**`valores_escalares(valor: object) -> list[str]`** (recorre el valor recibido completo; corrección T10):
```
si valor es None: devolver []
si valor es dict: devolver la concatenación de valores_escalares(v) para cada v en valor.values()
si valor es list o tuple: devolver la concatenación de valores_escalares(x) para cada x en valor
texto = str(valor)
devolver [texto] si texto != "" si no []
```
Así, si un `model_validator` interpola un campo de un cuerpo que es objeto o lista, ese valor tampoco se filtra en el mensaje. Las claves de los objetos no se revisan: son nombres de campo, no datos del usuario.

**`respuesta_problema`** (RF-16):
```
problema = ProblemaDto(title=TITULOS.get(status, TITULO_GENERICO), status=status,
                       detail=detail or DETALLES.get(status, DETALLE_GENERICO),
                       instance=instance, errores=errores)
devolver JSONResponse(problema.model_dump(by_alias=True, exclude_none=True),
                      status_code=status, media_type=TIPO_PROBLEMA, headers=headers)
```

**`manejar_validacion`**: `respuesta_problema(400, request.url.path, errores=errores_de_validacion(error))`. `request.url.path` nunca trae la cadena de consulta.

**`manejar_http`** (RF-10, RF-14): `detalle = error.detail` si es `str` y es distinto de `HTTPStatus(error.status_code).phrase`; si no, `None`. Devuelve `respuesta_problema(error.status_code, request.url.path, detail=detalle, headers=error.headers)`. Así un 404 del router usa el texto en español, y un `HTTPException(404, detail="...")` de specs futuras conserva su texto.

**`MiddlewareErrores.dispatch`** (RF-13):
```
intentar: devolver await call_next(request)
si Exception:
    logger.exception("Error no controlado en %s %s", request.method, request.url.path)
    devolver respuesta_problema(500, request.url.path)
```

**`registrar_errores(app)`**: `app.add_exception_handler(RequestValidationError, manejar_validacion)`, `app.add_exception_handler(StarletteHTTPException, manejar_http)`, `app.add_middleware(MiddlewareErrores)`. **No** se registra un manejador para `Exception`.

**`obtener_salud`**: `datos_hasta: str = request.app.state.datos_hasta`. Fija `response.headers["Cache-Control"] = "no-store"`. Devuelve `RespuestaSalud(data=SaludDto(estado="ok", version=datos_hasta), meta=Meta(datos_hasta=datos_hasta))`.

**`openapi_con_problemas`** (RF-22):
```
si app.openapi_schema es None:
    esquema = get_openapi(title=app.title, version=app.version, routes=app.routes)
    para cada operaciones en esquema.get("paths", {}).values():
        para cada operacion en operaciones.values():
            para cada (codigo, respuesta) en operacion.get("responses", {}).items():
                contenido = respuesta.get("content", {})
                si codigo empieza con "4" o "5" y "application/json" está en contenido:
                    contenido["application/problem+json"] = contenido.pop("application/json")
    app.openapi_schema = esquema
devolver app.openapi_schema
```

**`crear_app(config)`** (orden obligatorio: Starlette pone por fuera el último middleware agregado):
```
config = config o Config()
intentar: datos_hasta = cargar_datos_hasta(config.datos_dir)
si ErrorDatos como error: logger.error("No se pudo arrancar la API: %s", error); relanzar
app = FastAPI(title="Mi EPS en cifras API", version="0.1.0")
app.state.datos_hasta = datos_hasta
app.add_middleware(GZipMiddleware, minimum_size=1001)      # 1.º, el más interno (T7)
registrar_errores(app)                                     # 2.º: MiddlewareErrores, por fuera de GZip
app.add_middleware(CORSMiddleware, allow_origins=config.origenes_cors,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])  # 3.º, el más externo (T7)
# Pila resultante, de fuera hacia dentro: CORS -> MiddlewareErrores -> GZip -> manejadores -> rutas
app.include_router(salud.router)
def _openapi() -> dict[str, Any]: return openapi_con_problemas(app)     # (T8)
app.openapi = _openapi  # type: ignore[method-assign]                    # (T8)
devolver app
```
Nunca escribe `config` ni la clave en el log (RF-9).

**`exportar(destino)`**: `destino.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")`. El script hace `sys.path.insert(0, str(RAIZ))` antes de `from app.main import app  # noqa: E402`.

## 6. Decisiones

| Decisión | Alternativa descartada y por qué |
| --- | --- |
| Excluir `scripts/limpiar.py` y `scripts/perfilar.py` con `extend-exclude` en `[tool.ruff]` (aplica a `check` y `format`) | Corregirlos: son de Gerson y la spec no los toca. Ambos fallan hoy por `E401` (`import csv, gzip, ...`) y por formato. `per-file-ignores` no cubre `ruff format`. Gerson puede quitarlos de la exclusión cuando los formatee. |
| Leer `meta.json` al crear la app, dentro de `crear_app` | Hacerlo en `lifespan`: obliga a usar `with TestClient(...)` en todas las pruebas, y es fácil olvidarlo. Con la lectura dentro de la fábrica, un error impide importar `app.main` y uvicorn termina (RF-5). |
| `datos_hasta` en `app.state` | Un servicio o puerto con `Depends`: `/salud` no tiene servicio (arquitectura: "(ninguno)") y la abstracción no se usaría dos veces (principio 7). |
| `MiddlewareErrores` dentro de CORS para el 500 | `@app.exception_handler(Exception)`: Starlette lo atiende en `ServerErrorMiddleware`, que está por fuera de CORS, y el 500 saldría sin `Access-Control-Allow-Origin` (incumple RF-17). |
| GZip por dentro de `MiddlewareErrores` (se agrega antes de `registrar_errores`) | GZip por fuera de `MiddlewareErrores`: `BaseHTTPMiddleware` reenvía el cuerpo en trozos y GZip termina comprimiendo respuestas de 1.000 bytes o menos (incumple RF-20; lo detectó T7). Con el orden elegido, una excepción de la ruta sube sin respuesta iniciada a través de GZip, `MiddlewareErrores` arma el 500 y CORS, por fuera, le agrega `Access-Control-Allow-Origin` (RF-17). El 500 sale sin comprimir, cosa que no importa porque mide menos de 1.000 bytes. |
| `GZipMiddleware(minimum_size=1001)` | `1000`: Starlette comprime cuando el cuerpo mide `>= minimum_size`, y la spec dice "supera 1.000 bytes". |
| Post-proceso del OpenAPI (`openapi_con_problemas`) | Poner el esquema en línea en `responses`: rompe los `$ref` y saca `ProblemaDto` de `components`. FastAPI usa el tipo de medio de la ruta para las respuestas adicionales. |
| `_alias` con regex general | `.replace("10K", "10k")` de la skill: solo cubre "10". La regex cubre cualquier número. |
| `validate_by_name` / `validate_by_alias` | `populate_by_name`: Pydantic 2.11 lo desaconseja. |
| Si el mensaje del validador contiene el valor recibido, se cambia completo por `"Valor no válido."` | Borrar solo el valor: deja mensajes rotos. La spec pide que prime no repetir el valor. |
| `Config` lee también `.env` local (`env_file=".env"`, `env_ignore_empty=True`) | Solo variables de entorno: `.env.example` existe para el uso local. En Render no hay `.env` y mandan las variables. Las pruebas usan `_env_file=None`. |
| El exportador acepta un destino opcional | Escribir siempre en la raíz: la prueba de determinismo ensuciaría el repositorio. |
| `logger.exception` en el 500 (con traza en el log, nunca en la respuesta) | No registrar nada: se perdería el diagnóstico en Render. La spec del chat define después qué se escribe. |

## 7. Pruebas (entrada → salida esperada)

Las fixtures comunes están en `tests/conftest.py` y `tests/http/conftest.py` (detalle en `tasks.md`). Las rutas `/prueba/*` viven en `tests/http/rutas_prueba.py` y solo se montan en apps de prueba (RNF-6).

| RF | Caso |
| --- | --- |
| RF-1 | `GET /api/v1/salud` con `meta.json` `{"hasta": "2026-06"}` → 200 y `{"data":{"estado":"ok","version":"2026-06"},"meta":{"datosHasta":"2026-06"}}` |
| RF-2 | La misma petición → cabecera `cache-control` = `no-store` |
| RF-3 | Con `data/processed` real → `version` = `"2026-06"`; con `{"hasta": "junio"}` → `"junio"`; con campos extra → se ignoran |
| RF-4 | Crear el cliente, borrar `meta.json` y pedir `/salud` → 200 con `"2026-06"` |
| RF-5 | Carpeta sin `meta.json`, con JSON inválido o sin `hasta` → `ErrorDatos`; el log contiene la ruta de `meta.json` |
| RF-6, RF-7 | Sin variables → valores por defecto; `"https://a.vercel.app/, http://localhost:3000"` → `["https://a.vercel.app", "http://localhost:3000"]` |
| RF-8 | App sin clave ni modelo → `/salud` 200 |
| RF-9 | Clave `clave-secreta-123` → no aparece en `repr(config)`, en `/salud`, en `app.openapi()` ni en el log |
| RF-10, RF-16 | `GET /no-existe?x=1` → 404, `application/problem+json`, cuerpo exacto con `instance` `/no-existe` |
| RF-11 | `GET /prueba/numero?numero=abc` → 400 y `errores[0].campo` = `query.numero`; sin `numero` → mensaje no vacío |
| RF-12 | `POST /prueba/cuerpo` `{"codigo": "secreto123"}` → 400, `errores` = `[{"campo":"body.codigo","mensaje":"Valor no válido."}]`, `secreto123` no aparece en el cuerpo. `POST /prueba/cuerpo-modelo` `{"datos": {"codigo": "secreto123"}, "lista": ["otro"]}` → 400, `secreto123` no aparece y todo mensaje es `"Valor no válido."` (T10) |
| RF-13 | `GET /prueba/error` → 500 con el detalle genérico; ni `texto-del-usuario`, ni `RuntimeError`, ni `Traceback` en el cuerpo |
| RF-14 | `POST /prueba/numero` → 405 como problema con cabecera `allow`; `GET /prueba/tetera` → 418 con `title` `"Error"` |
| RF-15 | `OPTIONS` con origen no permitido → 400 del framework, sin `access-control-allow-origin` |
| RF-17 | Con origen permitido: `/salud`, 404, 400 y 500 llevan `access-control-allow-origin` igual al origen |
| RF-18 | Preflight permitido de `POST` con `content-type` → 200, métodos con `POST` y cabeceras con `content-type` |
| RF-19 | `GET /salud` con origen no permitido → 200 sin `access-control-allow-origin` |
| RF-20 | `/prueba/texto/1001` → `content-encoding: gzip`; `/prueba/texto/1000` y `/salud` → sin `content-encoding` |
| RF-21 | `_alias("tasa_10k")` = `"tasa10k"`; `GET /prueba/esquema` → `{"tasa10k": 1.5, "datosHasta": "2026-06"}` |
| RF-22 | En `app.openapi()`, la 500 de `/api/v1/salud` tiene `application/problem+json` con `$ref` a `ProblemaDto`; `errores` no es obligatorio |
| RF-23 | Exportar dos veces a `tmp_path` → mismos bytes |
| RF-24 | Esos bytes = `openapi.json` del repositorio; `json.loads(openapi.json)` = `app.openapi()` |
| RNF-6, RNF-7 | Ninguna ruta de `openapi.json` empieza por `/prueba`; `GET /docs` → 200 |

No hay verificación con Chrome DevTools: esta spec no tiene interfaz.

## 8. Riesgos

- **Mensajes de Pydantic que cambian entre versiones.** Las pruebas no comparan mensajes exactos del validador, salvo `"Valor no válido."`. `uv.lock` fija las versiones.
- **`openapi.json` depende de la versión de FastAPI.** Al actualizar dependencias falla `test_contrato`. Se arregla regenerando el archivo y avisando al front.
- **Rutas con parámetros (spec 004 en adelante).** FastAPI documentará un `422` que nunca se responde: el post-proceso lo publica como `problem+json`, pero con el esquema `HTTPValidationError`. La spec 004 debe cambiarlo por `400` con `ProblemaDto`.
- **La ACL completa (specs 002 y 003).** Puede absorber `cargar_datos_hasta` en el repositorio JSON. Se mueve la función y se conservan sus pruebas.
- **Un `.env` local con `DATOS_DIR` inválido.** Rompe `import app.main` en `test_contrato`. El error lo dice: es `ErrorDatos` con la ruta.
- **La traza en el log del 500.** Podría contener texto del usuario en el futuro. La spec del chat debe revisarlo antes de recibir mensajes.

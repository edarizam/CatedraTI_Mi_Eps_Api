# Plan 008 — Guardas del chat

Spec: `specs/008-chat-guardas/spec.md` (aprobada). Rama `spec/008-chat-guardas`. Sin commits ni push en ninguna tarea.
Skills del implementador: `sdd` en todas; `agente-chat` en T1 a T4 y T8; `api-fastapi` en T5 a T7 (está desfasada: si choca con el código, manda el código).

## 1. Resumen

Dos funciones puras nuevas en `app/application/`: `ocultar_datos` (correos y secuencias largas de dígitos → `[oculto]`) y `cifras_verificadas` (toda cifra del texto del modelo está permitida). `ServicioChat` oculta todos los mensajes antes del modelo y, si la verificación falla, responde el respaldo con la causa `cifra-no-verificada`; también cambian el prompt de sistema y la descripción de `guia_reclamo`.
Un middleware propio, `MiddlewareLimiteChat`, cuenta cada `POST /api/v1/chat` por IP **antes** de validar el cuerpo, con el almacén en memoria de `limits` (única dependencia nueva, A-10) y una IP que sale de `X-Forwarded-For` según `PROXIES_CONFIANZA`. Va dentro de CORS, así que el 429 lleva cabeceras CORS.
`configurar_logs()` hace visible el logger `app` en INFO con un handler que escribe en el `sys.stderr` vigente al emitir. `openapi.json` no cambia.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `app/application/ocultar.py` | crear | `ocultar_datos(texto)` | RF-1, RF-2 |
| `app/application/cifras.py` | crear | Extraer cifras, sus valores y verificar el texto del modelo | RF-4, RF-6 a RF-11 |
| `app/application/chat.py` | modificar | Ocultar antes del modelo, verificar después, causa `cifra-no-verificada`, prompt nuevo | RF-1, RF-3, RF-4, RF-5, RF-12, RF-13, RF-21 |
| `app/application/herramientas_chat.py` | modificar | Descripción de `guia_reclamo` | RF-14 |
| `app/logs.py` | crear | `configurar_logs()` y `ManejadorErrorEstandar` | RF-20 |
| `app/config.py` | modificar | Campo `proxies_confianza` (0 a 5, por defecto 1) | RF-17c, RF-17d |
| `app/http/limite.py` | crear | `ip_cliente(...)` y `MiddlewareLimiteChat` | RF-15 a RF-18, RF-22 |
| `app/http/errores.py` | modificar | Título y detalle del 429 | RF-16 |
| `app/main.py` | modificar | Llamar `configurar_logs()`; agregar `MiddlewareLimiteChat` antes de CORS | RF-15, RF-16, RF-20 |
| `pyproject.toml`, `uv.lock` | modificar (`uv add limits`) | Dependencia | RNF-4 |
| `tests/application/test_ocultar.py` | crear | Tabla de ocultamiento | RF-1, RF-2 |
| `tests/application/test_cifras.py` | crear | Tablas de extracción, valores y verificación | RF-4 a RF-11 |
| `tests/application/test_chat_guardas.py` | crear | Servicio: ocultamiento, verificación, logs | RF-1, RF-3, RF-5, RF-7, RF-21 |
| `tests/application/test_prompt_chat.py` | crear | Texto exacto del prompt y de la guía | RF-12 a RF-14 |
| `tests/http/test_logs_app.py` | crear | Línea del turno en stderr, sin duplicar | RF-20 |
| `tests/http/test_ip_cliente.py` | crear | `ip_cliente` y `Config.proxies_confianza` | RF-17 a RF-17d |
| `tests/http/test_limite_chat.py` | crear | 429, ventana, CORS, logs sin IP | RF-15, RF-16, RF-18, RF-22 |
| `tests/preguntas_md.py` | crear | `leer_preguntas(ruta)` para la tabla de `tests/preguntas_chat.md` | Criterios |
| `tests/test_preguntas_md.py` | crear | Prueba sin red del lector | Criterios |
| `tests/infrastructure/test_gemini_real.py` | reemplazar | Prueba `gemini` con las preguntas y 3 casos extra | Criterios, C-1 |
| `AGENTS.md`, `.claude/skills/agente-chat/SKILL.md`, `.claude/skills/api-fastapi/SKILL.md`, `docs/proyecto/arquitectura.md`, `specs/007-chat-agente/spec.md`, `.env.example` | modificar | Documentación (incluye slowapi → `limits`) | Criterios, RNF-4, RNF-5a |

## 3. Interfaces

```python
# app/application/ocultar.py
OCULTO: str = "[oculto]"
MINIMO_DIGITOS: int = 6
CORREO: re.Pattern[str]              # r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+"
SECUENCIA_DIGITOS: re.Pattern[str]   # r"[0-9](?:[   .,-]?[0-9])*"
def ocultar_datos(texto: str) -> str: ...

# app/application/cifras.py
CIFRA: re.Pattern[str]       # r"[0-9]+(?:[.,][0-9]+)*"
ENLACE: re.Pattern[str]      # re.compile(r"(?:https?://|www\.)\S*", re.IGNORECASE)
PORCENTAJE: re.Pattern[str]  # re.compile(r"[   ]?(?:%|por ciento)", re.IGNORECASE)
NO_SON_LETRA: frozenset[str] = frozenset("ºª")
MEDIO: Decimal = Decimal("0.5")
LISTA_FIJA: frozenset[Decimal]       # 10000, 8, 24, 48, 72, 2023, 2025, 2026, 2023151000000010, 2026151000000007, 123
ENTEROS_LIBRES: frozenset[Decimal]   # 0..10 y 100
@dataclass(frozen=True)
class Cifra:
    texto: str
    porcentaje: bool
def es_letra(caracter: str) -> bool: ...
def extraer_cifras(texto: str) -> list[Cifra]: ...
def valores(cifra: str) -> tuple[Decimal, ...]: ...
def valor_entero(cifra: str) -> Decimal | None: ...
def valores_permitidos(textos: Iterable[str]) -> frozenset[Decimal]: ...
def cifra_permitida(cifra: Cifra, permitidos: frozenset[Decimal]) -> bool: ...
def cifras_verificadas(texto_modelo: str, resultados: Sequence[str], ultimo_usuario: str) -> bool: ...

# app/application/chat.py (cambios)
CAUSA_CIFRA = "cifra-no-verificada"
INSTRUCCION_SISTEMA: str  # texto exacto en tasks.md, T4

# app/logs.py
FORMATO = "%(levelname)s %(name)s: %(message)s"
class ManejadorErrorEstandar(logging.StreamHandler):
    def emit(self, record: logging.LogRecord) -> None: ...  # self.stream = sys.stderr; super().emit(record)
def configurar_logs() -> None: ...

# app/config.py (campo nuevo)
proxies_confianza: int = Field(default=1, ge=0, le=5)  # PROXIES_CONFIANZA

# app/http/limite.py
MAXIMO_PETICIONES = 10
VENTANA_SEGUNDOS = 60
def ip_cliente(cabeceras_xff: Sequence[str], ip_conexion: str, proxies_confianza: int) -> str: ...
class MiddlewareLimiteChat(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, proxies_confianza: int = 1,
                 maximo: int = MAXIMO_PETICIONES, ventana_segundos: int = VENTANA_SEGUNDOS) -> None: ...
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response: ...

# tests/preguntas_md.py
def leer_preguntas(ruta: Path) -> list[tuple[str, str]]: ...  # (pregunta, herramienta sin comillas invertidas)
```

## 4. Algoritmo

```
ocultar_datos(texto):
    t = CORREO.sub(OCULTO, texto)                       # primero correos (pueden tener dígitos)
    t = SECUENCIA_DIGITOS.sub(m -> OCULTO si m tiene >= 6 caracteres 0-9, si no m tal cual, t)
    return t

extraer_cifras(texto):
    limpio = ENLACE.sub(" ", texto)
    por cada m en CIFRA.finditer(limpio):
        antes = limpio[m.start()-1] o "" ; despues = limpio[m.end()] o ""
        si es_letra(antes) o es_letra(despues): saltar        # es_letra: isalpha() y no en "ºª"
        agregar Cifra(m.group(0), PORCENTAJE.match(limpio, m.end()) no es None)

valores(c):
    si "," en c: si c.count(",") > 1 -> (); entero, dec = c.split(","); -> (Decimal(entero sin "." + "." + dec),)
    si "." en c: grupos = c.split("."); r = []
        si todos los grupos[1:] tienen 3 caracteres: r += Decimal("".join(grupos))
        si len(grupos) == 2: r += Decimal(c)
        -> tuple(r)
    -> (Decimal(c),)

valor_entero(c):
    si "," en c -> None
    si "." no en c -> Decimal(c)
    grupos = c.split("."); si todos los grupos[1:] tienen 3 caracteres -> Decimal("".join(grupos)); si no -> None

cifra_permitida(cifra, permitidos):
    vs = valores(cifra.texto); si vs vacío -> False
    si algún v de vs está en permitidos -> True                               # RF-6
    si no cifra.porcentaje y algún v de vs está en LISTA_FIJA -> True         # lista fija
    e = valor_entero(cifra.texto); si e es None -> False
    si no cifra.porcentaje y e en ENTEROS_LIBRES -> True                      # RF-8
    -> algún p de permitidos cumple abs(p - e) <= MEDIO                       # RF-9

cifras_verificadas(texto, resultados, ultimo_usuario):
    permitidos = valores_permitidos([*resultados, ultimo_usuario])
    -> todas las cifras de extraer_cifras(texto) cumplen cifra_permitida

ServicioChat.responder (después de obtener `texto` sin excepción):
    si no cifras_verificadas(texto, [e.contenido for e in ejecuciones], ocultar_datos(mensajes[-1].texto)):
        -> _terminar(respaldo(), CAUSA_CIFRA, "", ejecuciones, inicio)
    (sigue igual: armar_respuesta con mensajes[-1].texto ORIGINAL)

ip_cliente(cabeceras, ip_conexion, n):
    si n == 0 -> ip_conexion
    entradas = [e.strip() para cada valor en cabeceras, para cada e en valor.split(",") si e.strip()]
    si len(entradas) < n -> ip_conexion
    -> entradas[-n]

MiddlewareLimiteChat.dispatch(request):
    si request.method == "POST" y request.url.path == RUTA_CHAT:
        ip = ip_cliente(request.headers.getlist("x-forwarded-for"),
                        request.client.host si request.client si no "", self._proxies)
        si no self._limitador.hit(self._limite, "chat", ip):
            -> respuesta_problema(429, request.url.path,
                                  headers={"Retry-After": self._retry_after, "Cache-Control": "no-store"})
    -> await call_next(request)
```

Orden de middlewares en `crear_app` (el último agregado es el más externo): GZip → `registrar_errores` (MiddlewareErrores) → **MiddlewareLimiteChat** → CORS. De afuera hacia adentro: CORS, límite, errores, GZip, rutas. Así el 429 sale antes de leer el cuerpo y CORS le agrega sus cabeceras.

## 5. Decisiones

| Decisión | Alternativa descartada y por qué |
| --- | --- |
| Middleware propio con `FixedWindowRateLimiter(MemoryStorage())` y `RateLimitItemPerSecond(10, 60)` de `limits` | Decorador `@limiter.limit` de slowapi: corre después de que FastAPI valida el cuerpo, así que un JSON mal formado daría 400 y no contaría (rompe RF-15 y RF-18). `SlowAPIMiddleware`: aplica a todas las rutas y escribe la clave (la IP) en su log al exceder (rompe RF-22). |
| `uv add limits`, la única biblioteca que se importa (A-10) | `uv add slowapi limits`: instalaría una biblioteca que nadie importa. |
| El almacén se crea en el `__init__` del middleware: cada `crear_app()` tiene su contador, y como el fixture `cliente` crea una app por prueba, las pruebas existentes de `/chat` (ninguna hace más de 10 peticiones en la misma app) no reciben 429 | Almacén global del módulo: habría que reiniciarlo en un fixture y las pruebas se afectarían entre sí. |
| Ventana fija de `MemoryStorage`: la expiración se fija con el primer `hit` de la clave (empieza con la primera petición), y `Retry-After` vale `str(ventana_segundos)` | `MovingWindowRateLimiter`: no es la ventana fija que pide RF-15. |
| La prueba de "ventana nueva" usa un middleware con `ventana_segundos=1` en una app mínima y `time.sleep(1.1)`, en lugar del reloj simulado que menciona la fila de "Casos límite" | Simular el reloj de `limits`: hay que parchear `time` dentro de la biblioteca, frágil entre versiones. Se prueba la misma regla con 1 s real. |
| `ocultar.py` y `cifras.py` en `app/application/`, junto al chat | `app/domain/`: no son reglas del negocio de reclamos sino guardas del chat, y la lista fija repite constantes de la spec 006. |
| La lista fija se escribe como literales en `cifras.py` | Derivarla de `guia.py`: los números de circular están dentro de textos; extraerlos agrega lógica sin beneficio. |
| Handler propio que asigna `self.stream = sys.stderr` en cada `emit` | `StreamHandler(sys.stderr)` fijo: `capsys` y uvicorn pueden reemplazar `sys.stderr` después (T-3). Configurar el raíz: haría visibles los INFO de `httpx`. |
| `configurar_logs()` se llama dentro de `crear_app()` y no agrega un segundo handler si ya hay uno del mismo tipo | Llamarlo en `app/main.py` a nivel de módulo: las pruebas que usan `crear_app` no lo verían. |
| `PROXIES_CONFIANZA` no válido: solo `Field(ge=0, le=5)` en `Config` (error de pydantic que nombra `proxies_confianza`) | Mensaje propio en español: A-8 pidió la validación simple. |
| La verificación recibe el último mensaje ya ocultado; `armar_respuesta` sigue con el original | Pasar el original: lo ocultado contaría como permitido (rompe RF-3). |
| Prueba `gemini` por `ServicioChat`, sin HTTP, con 20 s entre casos y el lector de la tabla en `tests/preguntas_md.py` con su prueba sin red | Por HTTP: chocaría con el límite de 10 por minuto. Lector dentro del archivo `gemini`: no se probaría nunca en el flujo. |

## 6. Pruebas

Back sin interfaz: no hay verificación con Chrome DevTools. Casos por RF (entrada → salida); el detalle completo está en cada tarea.

- RF-1, RF-2 (`test_ocultar.py`): `"mi correo es ana.gomez@gmail.com."` → `"mi correo es [oculto]."`; `"llámame al 300 123 4567 o al +57 300-123-4567"` → `"llámame al [oculto] o al +[oculto]"`; `"cel 300 123 4567"` → `"cel [oculto]"`; `"en 2025, 2026 y 2027"` sin cambios; `"12345"` sin cambios; `"123456"` → `"[oculto]"`.
- RF-4 a RF-11 (`test_cifras.py`): cada fila de verificación de "Casos límite" de la spec como `cifras_verificadas(texto, resultados, ultimo) → bool`.
- RF-1, RF-3, RF-5, RF-7, RF-21 (`test_chat_guardas.py`): correo y cédula ocultos en usuario y asistente; cifra inventada → respaldo; cifra tomada del resultado de `ranking` → `"ia"`; número del usuario (`15`) repetido → `"ia"`; número ocultado repetido → respaldo; cifra de un turno anterior → respaldo; logs con `causa=cifra-no-verificada` y sin correo, cédula, `[oculto]`, cifra ni texto.
- RF-12 a RF-14 (`test_prompt_chat.py`): `INSTRUCCION_SISTEMA` y la descripción de `guia_reclamo` iguales al texto exacto.
- RF-20 (`test_logs_app.py`): dos `crear_app` y un turno → una sola línea en `capsys.readouterr().err`; `configurar_logs()` dos veces → un handler.
- RF-17 a RF-17d (`test_ip_cliente.py`): tabla de `ip_cliente`; `Config` con `""` → 1, `"0"` → 0, `"dos"`, `"-1"`, `"1.5"`, `"6"` → `ValidationError` con `proxies_confianza`.
- RF-15, RF-16, RF-18, RF-22 (`test_limite_chat.py`): 10 → 200 y 11 → 429 con cuerpo, `Retry-After: 60`, `no-store` y el modelo sin llamar; 11 con JSON mal formado → 429; diez 400 y luego una válida → 429; otra IP → 200; `X-Forwarded-For` falsificado → 429; `PROXIES_CONFIANZA=0` → 429; `GET /salud` ×20 → 200; `OPTIONS` no cuenta; 429 con `access-control-allow-origin`; ventana de 1 s; logs sin IP.
- RF-19: `uv run python scripts/exportar_openapi.py` y `git diff --exit-code openapi.json`.
- Criterios: `tests/test_preguntas_md.py` sin red; `tests/infrastructure/test_gemini_real.py` marcada `gemini` (solo se comprueba que se recolecta: `uv run pytest -m gemini --co -q`).

## 7. Riesgos

- **Falsos positivos de la verificación** (respaldo de más con Gemini real): se notan en la prueba `gemini` (C-1). Lo primero que se ajusta es el prompt, no la regla.
- **La API de `limits` cambia entre versiones** (`hit`, `MemoryStorage`, `RateLimitItemPerSecond`): se nota en T7 con un `ImportError` o un `TypeError`. Las tres existen desde `limits` 2.x; si falla, se para y se pregunta.
- **El proxy de Render encadena más de una entrada**: se nota en C-2 (009). Se arregla con `PROXIES_CONFIANZA`, sin código.
- **El handler del logger `app` es global entre pruebas**: `configurar_logs()` no lo duplica. Las pruebas con `caplog` siguen funcionando porque el logger `app` propaga al raíz.
- **`.env.example` bloqueado por el permiso `.env.*`** (`MEMORY.md`): si T9 no puede editarlo, Juan José agrega las dos líneas a mano.

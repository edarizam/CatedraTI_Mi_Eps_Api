# Plan 007 — Chat con agente

Spec: `specs/007-chat-agente/spec.md` (aprobada). Rama `spec/007-chat-agente`. Sin commits ni push en ninguna tarea.

## 1. Resumen

`POST /api/v1/chat` valida el cuerpo, construye el `ServicioChat` y le pasa los mensajes. El servicio vive en `app/application/` y hace el bucle de herramientas (4 llamadas como máximo, 20 s con `asyncio.wait_for`). El modelo entra por el puerto `ModeloChat`, que da **un solo paso**, y su mensaje crudo vuelve opaco al adaptador de Gemini.
Las seis herramientas son funciones de `application/` que validan los argumentos, llaman a `ServicioPanorama`, `ServicioFicha` o `guia_reclamo` y devuelven el resultado en JSON. Fuentes, acción, sugerencias, guía y respaldo salen de funciones puras.
Las pruebas usan `ModeloFalso`: ninguna llama a Google ni lee `.env`. Solo se agregan `langchain-core` y `langchain-google-genai`.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `pyproject.toml`, `uv.lock` | modificar (`uv add`) | Dependencias de LangChain con Gemini; marca `gemini` excluida por defecto | RNF-2, RNF-4 |
| `app/application/puertos.py` | modificar | Puerto `ModeloChat` (un paso) y entradas de la conversación | RF-16, RF-17 |
| `app/application/herramientas_chat.py` | crear | Esquemas de las seis herramientas, lectura de argumentos, ejecución contra los servicios | RF-17, RF-19 a RF-27 |
| `app/application/respuesta_chat.py` | crear | Respaldo, guía al final, fuentes, acción y sugerencias (funciones puras) | RF-28 a RF-34b |
| `app/application/chat.py` | crear | `ServicioChat`: bucle, límites, tiempo, causas de respaldo y log sin texto | RF-14, RF-16, RF-18, RF-20, RF-35, RF-36 |
| `app/infrastructure/agente/__init__.py` | crear (vacío) | Paquete | — |
| `app/infrastructure/agente/gemini.py` | crear | Adaptador `ModeloGemini` (LangChain) y `crear_modelo_chat(config)` | RF-14, RF-15, RF-16 |
| `app/http/esquemas.py` | modificar | `MensajeChat`, `ChatRequest`, `FuenteChat`, `AccionChat`, `ChatDto`, `ChatResponse` | RF-3, RF-4 a RF-6, RF-8, RF-11 |
| `app/http/rutas/chat.py` | crear | Ruta `POST /api/v1/chat`, validación extra (último mensaje, EPS), `no-store` | RF-1, RF-2, RF-7, RF-9, RF-9a, RF-10, RF-13 |
| `app/http/dependencias.py` | modificar | `obtener_servicio_chat` | RF-1 |
| `app/http/errores.py` | modificar | Cuerpo inválido sin `errores` y en español; log del 500 del chat sin mensaje ni traza | RF-12, RF-37 |
| `app/http/contrato.py` | modificar | OpenAPI: quitar el 422 y los esquemas `HTTPValidationError` y `ValidationError`, que quedan sin uso | RF-22, RNF-6 |
| `app/main.py` | modificar | `app.state.modelo_chat` y el router del chat | RF-1, RF-14 |
| `openapi.json` | regenerar | Contrato | RF-4, RNF-6 |
| `docs/proyecto/arquitectura.md` | modificar | Chat implementado, C-1, herramienta sin motivo | Criterios de finalización |
| `tests/fakes_chat.py` | crear | `ModeloFalso`, `paso_texto`, `paso_llamadas` | RNF-2 |
| `tests/application/test_puertos_chat.py` | crear | Puerto y dataclasses | RF-16 |
| `tests/application/test_herramientas_chat_args.py` | crear | Lectura de argumentos, esquemas e imports | RF-19 a RF-19b, RNF-1 |
| `tests/application/test_herramientas_chat.py` | crear | Ejecución y errores contra los servicios | RF-19, RF-21 a RF-27 |
| `tests/application/test_respuesta_chat.py` | crear | Funciones puras de la respuesta | RF-28 a RF-34b |
| `tests/application/test_chat_servicio.py` | crear | Bucle, límites, respaldo y logs | RF-14, RF-16 a RF-20, RF-35, RF-36 |
| `tests/infrastructure/test_gemini.py` | crear | Adaptador sin red | RF-14, RF-15, RF-16 |
| `tests/infrastructure/test_gemini_real.py` | crear | Prueba manual con clave real (marca `gemini`) | RNF-2 |
| `tests/http/test_chat_http.py` | crear | Ruta, validación y casos límite HTTP | RF-1 a RF-11, RF-13, RF-14 |
| `tests/http/test_chat_errores.py` | crear | Cuerpo inválido y 500 del chat | RF-12, RF-37 |
| `tests/http/test_contrato_chat.py` | crear | Esquemas y ruta en OpenAPI | RF-4 |
| `tests/test_entorno.py` | modificar | Importa las dependencias nuevas | RNF-4 |

No se tocan `AGENTS.md`, `MEMORY.md`, `.env`, `.env.example` ni los archivos de la skill.

## 3. Interfaces

### 3.1 `app/application/puertos.py` (se agrega; lo existente no cambia)

```python
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

RolConversacion = Literal["sistema", "usuario", "asistente"]

@dataclass(frozen=True)
class MensajeConversacion:
    rol: RolConversacion
    texto: str

@dataclass(frozen=True)
class LlamadaHerramienta:
    id: str
    nombre: str
    argumentos: Mapping[str, object]

@dataclass(frozen=True)
class PasoModelo:
    """Un paso del modelo. `crudo` es el mensaje original: solo el adaptador lo entiende."""
    texto: str
    llamadas: tuple[LlamadaHerramienta, ...]
    crudo: object = None

@dataclass(frozen=True)
class ResultadoHerramienta:
    id_llamada: str
    nombre: str
    contenido: str

EntradaConversacion = MensajeConversacion | PasoModelo | ResultadoHerramienta

@runtime_checkable
class ModeloChat(Protocol):
    """Un solo paso del modelo: recibe la conversación y devuelve texto o llamadas."""
    async def paso(self, conversacion: Sequence[EntradaConversacion]) -> PasoModelo: ...
```

### 3.2 `app/application/herramientas_chat.py`

Imports permitidos: `json`, `collections.abc`, `dataclasses`, `typing`, `app.application.ficha`, `app.application.panorama`, `app.application.puertos`, `app.domain.entidades`, `app.domain.errores` y `app.domain.guia`.

```python
NOMBRES_HERRAMIENTAS = ("panorama_medellin", "comparar_eps", "ficha_eps", "ranking", "motivos", "guia_reclamo")
DATOS_SITUACION = ("riesgo_vital", "menor_de_edad", "gestante", "adulto_mayor", "discapacidad", "alto_costo")
LISTA_EPS = "sura, savia, salud-total, nueva-eps, sanitas, coosalud"
ERROR_EPS = "Error: la EPS no es válida. Usa una de: sura, savia, salud-total, nueva-eps, sanitas, coosalud."
ERROR_COMPARAR = "Error: comparar_eps necesita una lista de EPS distintas, entre una y seis, de: sura, savia, salud-total, nueva-eps, sanitas, coosalud."
ERROR_SEMESTRE = "Error: el semestre debe tener la forma AAAA-S1 o AAAA-S2."
ERROR_SEMESTRE_NO_DISPONIBLE = "Error: el semestre pedido no está disponible; omite el semestre para usar el último."
ERROR_SITUACION = "Error: cada dato de la situación debe ser verdadero o falso."
CLAVES_OMITIDAS = ("series", "serie", "semestres_disponibles")
MAXIMO_EPS = 6

class ArgumentoInvalido(Exception):           # .texto = uno de los ERROR_*
    def __init__(self, texto: str) -> None

class HerramientaInexistente(LookupError):    # mensaje fijo "La herramienta pedida no existe."
    def __init__(self) -> None

@dataclass(frozen=True)
class Ejecucion:
    herramienta: str
    exito: bool
    contenido: str                    # lo que recibe el modelo: JSON o texto de error
    semestre: str | None = None       # código usado por el servicio; None en la guía y en errores
    eps: tuple[str, ...] = ()         # EPS pedidas (ficha_eps, comparar_eps, motivos con EPS)
    nombres: tuple[str, ...] = ()     # nombres de esas EPS según el servicio, mismo orden
    guia: GuiaReclamo | None = None   # solo en guia_reclamo exitosa

def leer_semestre(valor: object) -> Semestre | None
def leer_eps(valor: object, obligatoria: bool) -> str | None
def leer_lista_eps(valor: object) -> tuple[str, ...]
def leer_situacion(argumentos: Mapping[str, object]) -> Situacion
def a_json(datos: object) -> str                        # json.dumps(datos, ensure_ascii=False)
def compactar(objeto: Any) -> dict[str, Any]            # asdict sin CLAVES_OMITIDAS (primer nivel)

ESQUEMAS_HERRAMIENTAS: tuple[dict[str, Any], ...]       # formato OpenAI, ver 3.2.1

class HerramientasChat:
    def __init__(self, panorama: ServicioPanorama, ficha: ServicioFicha) -> None
    def nombres(self, eps_ids: Sequence[str]) -> tuple[str, ...]
    def ejecutar(self, nombre: str, argumentos: Mapping[str, object]) -> Ejecucion
```

#### 3.2.1 Esquemas de herramientas (texto literal)

Ayudante `_herramienta(nombre, descripcion, propiedades, obligatorios=())`. Devuelve `{"type": "function", "function": {"name": nombre, "description": descripcion, "parameters": {"type": "object", "properties": propiedades}}}` y agrega `"required": list(obligatorios)` dentro de `parameters` **solo si** `obligatorios` no está vacío.

- `_SEMESTRE = {"type": "string", "description": "Semestre AAAA-S1 o AAAA-S2. Si no se da, el último disponible."}`
- `_EPS = {"type": "string", "enum": list(EPS_INCLUIDAS), "description": "Identificador de la EPS."}`

| Nombre | Descripción | Propiedades | Obligatorios |
| --- | --- | --- | --- |
| `panorama_medellin` | `"Cifras generales de reclamos de Medellín en un semestre: tasa por cada 10.000 afiliados, cambio frente al año anterior, ranking, motivos y riesgo."` | `semestre` | — |
| `comparar_eps` | `"Compara de una a seis EPS en un semestre: tasas, cambios frente al año anterior y motivos."` | `eps`: `{"type": "array", "items": _EPS, "description": "De una a seis EPS distintas."}`, `semestre` | `eps` |
| `ficha_eps` | `"Detalle de una EPS en un semestre: tasa, cambio frente al año anterior, motivos generales y específicos y riesgo."` | `eps`: `_EPS`, `semestre` | `eps` |
| `ranking` | `"Orden de las seis EPS por tasa de reclamos en un semestre."` | `semestre` | — |
| `motivos` | `"Motivos de reclamo más frecuentes de una EPS o, sin EPS, de todo Medellín."` | `eps`: `_EPS`, `semestre` | — |
| `guia_reclamo` | `"Guía para reclamar: nivel de riesgo, plazo de la EPS, pasos, canales, soportes, nota y aviso. Cada dato de la situación es verdadero o falso; si la persona no lo dijo, es falso."` | los seis de `DATOS_SITUACION`, cada uno `{"type": "boolean", "description": <texto>}` | — |

Descripciones de la situación:

| Dato | Descripción |
| --- | --- |
| `riesgo_vital` | Texto de RF-26a de la spec (cambiado el 4 de diciembre de 2026; lo implementa T7 de `specs/006-guia-reclamo/tasks.md`). Antes: `"La situación pone en riesgo la vida o la integridad."` |
| `menor_de_edad` | `"La persona afectada es menor de edad."` |
| `gestante` | `"La persona afectada está en embarazo."` |
| `adulto_mayor` | `"La persona afectada es adulta mayor."` |
| `discapacidad` | `"La persona afectada tiene alguna discapacidad."` |
| `alto_costo` | `"La persona afectada tiene una enfermedad de alto costo."` |

### 3.3 `app/application/respuesta_chat.py`

```python
GeneradoPor = Literal["ia", "respaldo"]
TipoAccion = Literal["ver-ficha", "comparar"]

@dataclass(frozen=True)
class FuenteRespuesta:
    herramienta: str
    semestre: str

@dataclass(frozen=True)
class AccionSugerida:
    tipo: TipoAccion
    eps: tuple[str, ...]
    texto: str

@dataclass(frozen=True)
class RespuestaChat:
    respuesta: str
    fuentes: tuple[FuenteRespuesta, ...]
    sugerencias: tuple[str, ...]
    accion: AccionSugerida | None
    generado_por: GeneradoPor

TEXTO_RESPALDO = "Ahora no puedo responder tu pregunta. Puedes ver las cifras de Medellín y de cada EPS en el panel o intentar de nuevo más tarde. Si hay riesgo para la vida o la integridad, acude primero a urgencias."
PREGUNTA_TASA_ALTA = "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"
PREGUNTA_MEDICAMENTO = "¿Qué hago si me niegan un medicamento?"
PREGUNTA_MOTIVOS_SAVIA = "¿En qué se concentran los reclamos de Savia Salud?"
PREGUNTA_COMPARA_SAVIA = "¿Cómo se compara Savia Salud con las demás EPS?"
GENERALES = (PREGUNTA_TASA_ALTA, PREGUNTA_MEDICAMENTO, PREGUNTA_MOTIVOS_SAVIA, PREGUNTA_COMPARA_SAVIA)
SUGERENCIAS_RESPALDO = GENERALES[:3]
MAXIMO_SUGERENCIAS = 3
BANCO: dict[str, tuple[str, str]] = {
    "panorama_medellin": (PREGUNTA_TASA_ALTA, "¿En qué se concentran los reclamos en Medellín?"),
    "comparar_eps": ("¿En qué se concentran los reclamos de <nombre>?", PREGUNTA_TASA_ALTA),
    "ficha_eps": ("¿Cómo se compara <nombre> con las demás EPS?", "¿En qué se concentran los reclamos de <nombre>?"),
    "ranking": ("¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?", "¿En qué se concentran los reclamos en Medellín?"),
    "motivos_eps": ("¿Cómo se compara <nombre> con las demás EPS?", PREGUNTA_MEDICAMENTO),
    "motivos_medellin": (PREGUNTA_TASA_ALTA, PREGUNTA_MEDICAMENTO),
    "guia_reclamo": ("¿Qué hago si la EPS no responde en el plazo?", PREGUNTA_TASA_ALTA),
}

def respaldo() -> RespuestaChat
def agregar_guia(texto: str, nota: str, aviso: str) -> str
def armar_fuentes(exitosas: Sequence[Ejecucion]) -> tuple[FuenteRespuesta, ...]
def unir_nombres(nombres: Sequence[str]) -> str
def armar_accion(exitosas: Sequence[Ejecucion]) -> AccionSugerida | None
def armar_sugerencias(exitosas: Sequence[Ejecucion], ultimo_mensaje: str) -> tuple[str, ...]
def armar_respuesta(texto_modelo: str, ejecuciones: Sequence[Ejecucion], ultimo_mensaje: str) -> RespuestaChat
```

### 3.4 `app/application/chat.py`

```python
logger = logging.getLogger(__name__)
LIMITE_SEGUNDOS = 20.0
MAXIMO_LLAMADAS = 4
INSTRUCCION_SISTEMA = (
    "Eres el asistente de «Mi EPS en cifras». Respondes en español sencillo y solo sobre "
    "reclamos a las EPS en Medellín y cómo reclamar; si te preguntan otra cosa, lo declinas "
    "con amabilidad. Toda cifra, plazo o paso sale del resultado de una herramienta: nunca "
    "calcules ni inventes números y di siempre el semestre de cada cifra. No das consejo "
    "médico ni asesoría legal. Si la persona menciona un riesgo para la vida o la integridad, "
    "primero indícale acudir a urgencias. Cuando uses guia_reclamo, no copies su nota ni su "
    "aviso: el sistema los agrega al final. Responde en pocas frases."
)

def linea_contexto(eps_ids: Sequence[str], nombres: Sequence[str]) -> str
#   "EPS seleccionadas en el panel: " + ", ".join(f"{nombre} ({eps_id})") + "."
#   Ejemplo: "EPS seleccionadas en el panel: Savia Salud (savia), EPS Sura (sura)."

class ServicioChat:
    def __init__(self, modelo: ModeloChat | None, herramientas: HerramientasChat,
                 limite_segundos: float = LIMITE_SEGUNDOS) -> None
    async def responder(self, mensajes: Sequence[MensajeConversacion],
                        eps_seleccionadas: Sequence[str]) -> RespuestaChat
```

Línea de log (una por turno, nivel INFO, sin otros datos):
`logger.info("chat generadoPor=%s causa=%s herramientas=%s duracion_ms=%d tipo_error=%s", generado_por, causa or "-", ",".join(nombres) or "-", duracion_ms, tipo_error or "-")`. Las causas posibles son `sin-clave`, `error-modelo`, `tiempo-agotado`, `limite-herramientas`, `respuesta-vacia` y `error-herramienta`; si responde la IA, la causa es `"-"`.

### 3.5 `app/infrastructure/agente/gemini.py`

```python
MODELO_POR_DEFECTO = "gemini-3.5-flash-lite"
NIVEL_RAZONAMIENTO = "low"
REINTENTOS = 1

def texto_de(contenido: object) -> str
def a_mensajes(conversacion: Sequence[EntradaConversacion]) -> list[BaseMessage]

class ModeloGemini:
    def __init__(self, llm: ChatGoogleGenerativeAI, herramientas: Sequence[Mapping[str, Any]]) -> None
    async def paso(self, conversacion: Sequence[EntradaConversacion]) -> PasoModelo

def crear_modelo_chat(config: Config) -> ModeloGemini | None
```

### 3.6 HTTP

```python
# app/http/esquemas.py
class MensajeChat(Esquema):
    rol: Literal["usuario", "asistente"]
    texto: str = Field(max_length=1000)

class ChatRequest(Esquema):
    mensajes: list[MensajeChat] = Field(min_length=1, max_length=12)
    eps_seleccionadas: list[str] = Field(default_factory=list)

class FuenteChat(Esquema):
    herramienta: str
    semestre: str

class AccionChat(Esquema):
    tipo: Literal["ver-ficha", "comparar"]
    eps: list[str]
    texto: str

class ChatDto(Esquema):
    respuesta: str
    fuentes: list[FuenteChat]
    sugerencias: list[str] = Field(max_length=3)
    accion: AccionChat | None
    generado_por: Literal["ia", "respaldo"]

class ChatResponse(Esquema):
    """Respuesta de POST /api/v1/chat."""
    data: ChatDto
    meta: Meta

# app/http/rutas/chat.py
MENSAJE_ULTIMO = "El último mensaje debe ser una pregunta del usuario."
CACHE_CHAT = "no-store"
def validar_chat(cuerpo: ChatRequest) -> list[ErrorCampoDto]
async def enviar_chat(cuerpo: ChatRequest, request: Request, response: Response,
                      servicio: ServicioChat = Depends(obtener_servicio_chat)) -> Any

# app/http/dependencias.py
def obtener_servicio_chat(request: Request) -> ServicioChat
```

## 4. Algoritmo

### 4.1 `ServicioChat.responder`

```
inicio = time.monotonic(); ejecuciones = []
si modelo es None → terminar(respaldo(), "sin-clave")                       # RF-14
intentar:
    texto = await asyncio.wait_for(_turno(...), timeout=limite_segundos)     # RF-20
si TimeoutError → terminar(respaldo(), "tiempo-agotado")
si _Respaldo f → terminar(respaldo(), f.causa, f.tipo_error)
terminar(armar_respuesta(texto, ejecuciones, mensajes[-1].texto), "")
```

`_turno`:

```
conversacion = [MensajeConversacion("sistema", INSTRUCCION_SISTEMA)]
si eps_seleccionadas: agregar MensajeConversacion("sistema", linea_contexto(eps, herramientas.nombres(eps)))   # RF-16
agregar cada mensaje cuyo texto.strip() no esté vacío                                                       # RF-16
llamadas = 0
repetir:
    intentar paso = await modelo.paso(list(conversacion))
    si excepción e → _Respaldo("error-modelo", type(e).__name__)                                            # RF-20
    si paso.llamadas está vacío:
        si paso.texto.strip() == "" → _Respaldo("respuesta-vacia")
        devolver paso.texto
    agregar paso a conversacion                                   # mensaje crudo, opaco
    para cada llamada:
        si llamadas == 4 → _Respaldo("limite-herramientas")      # RF-18: la quinta no se ejecuta
        llamadas += 1
        intentar ejecucion = herramientas.ejecutar(llamada.nombre, llamada.argumentos)
        si HerramientaInexistente → _Respaldo("error-modelo")    # sin el nombre (RF-36)
        si otra excepción e → _Respaldo("error-herramienta", type(e).__name__)
        ejecuciones.append(ejecucion)
        agregar ResultadoHerramienta(llamada.id, llamada.nombre, ejecucion.contenido)
```

El texto que el modelo manda junto con llamadas se descarta; cuenta solo el texto del paso final. `_Respaldo` se lanza siempre `from None`.

### 4.2 `HerramientasChat.ejecutar`

```
si nombre no está en NOMBRES_HERRAMIENTAS → raise HerramientaInexistente()
intentar devolver funcion[nombre](argumentos)
si ArgumentoInvalido a → Ejecucion(nombre, False, a.texto)
si SemestreNoDisponible → Ejecucion(nombre, False, ERROR_SEMESTRE_NO_DISPONIBLE)
```

Cada función lee primero `eps`, después `semestre` y al final la situación (RF-19). Los argumentos no definidos se ignoran (RF-19a).

| Herramienta | Llamada al servicio | `contenido` (JSON) | `semestre` | `eps` / `nombres` |
| --- | --- | --- | --- | --- |
| `panorama_medellin` | `panorama.medellin(s)` | `compactar(p)` | `p.semestre` | — |
| `comparar_eps` | `panorama.comparar(eps, s)` | `compactar(p)` | `p.semestre` | `eps` / `tuple(i.etiqueta for i in p.indicadores[1:])` |
| `ficha_eps` | `ficha.obtener(eps, s)` | `compactar(f)` | `f.semestre` | `(eps,)` / `(f.nombre,)` |
| `ranking` | `panorama.medellin(s)` | `{"semestre": p.semestre, "ranking": [asdict(x) for x in p.ranking]}` | `p.semestre` | — |
| `motivos` sin EPS | `panorama.medellin(s)` | `{"semestre": p.semestre, "motivos": asdict(p.motivos[0])}` | `p.semestre` | — |
| `motivos` con EPS | `ficha.obtener(eps, s)` | `{"semestre", "eps_id", "nombre", "motivos": asdict(f.motivos), "motivos_especificos": asdict(f.motivos_especificos)}` | `f.semestre` | `(eps,)` / `(f.nombre,)` |
| `guia_reclamo` | `guia_reclamo(None, leer_situacion(a))` | `asdict(g)` | `None` | — (`guia=g`) |

`nombres(eps_ids)`: `mapa = {p.eps_id: p.nombre for p in panorama.medellin().ranking}` y devuelve `tuple(mapa[e] for e in eps_ids)`.

### 4.3 Lectura de argumentos

- `leer_semestre`: `None` → `None`. Si no, `Semestre(valor)`; si lanza `ErrorDominio` (texto vacío, otra forma u otro tipo) → `ArgumentoInvalido(ERROR_SEMESTRE)`.
- `leer_eps`: `None` → `ArgumentoInvalido(ERROR_EPS)` si `obligatoria`, o `None` si no. Si no es `str` o no está en `EPS_INCLUIDAS` → `ERROR_EPS`.
- `leer_lista_eps`: si no es `list` ni `tuple`, si su largo no está entre 1 y 6, si algún elemento no es `str` o no está en `EPS_INCLUIDAS`, o si hay repetidas → `ERROR_COMPARAR`. Si no hay problema, devuelve la tupla.
- `leer_situacion`: para cada campo de `DATOS_SITUACION`, `None` o ausente → `False`; `bool` → el valor; cualquier otro → `ERROR_SITUACION`. Devuelve `Situacion(**datos)`.

### 4.4 Respuesta

- `agregar_guia`: `t = texto.replace(nota, "").replace(aviso, "").strip()` y devuelve `"\n\n".join(p for p in (t, nota, aviso) if p)`.
- `armar_fuentes`: recorre las exitosas en orden.
  - La primera `guia_reclamo` agrega `FuenteRespuesta("guia_reclamo", f.nombre)` por cada `f` de `e.guia.fuentes`; las siguientes `guia_reclamo` no agregan nada.
  - Las demás agregan `(herramienta, semestre)` si el par no está ya.
- `unir_nombres`: con uno, ese nombre. Con varios: `", ".join(n[:-1]) + " y " + n[-1]`.
- `armar_accion`: toma la última exitosa con herramienta `ficha_eps` o `comparar_eps`.
  - `ficha_eps` → `AccionSugerida("ver-ficha", e.eps, f"Ver la ficha de {e.nombres[0]}")`.
  - `comparar_eps` con una EPS → `AccionSugerida("comparar", e.eps, f"Ver {e.nombres[0]} en el panel")`.
  - `comparar_eps` con varias → `AccionSugerida("comparar", e.eps, f"Comparar {unir_nombres(e.nombres)} en el panel")`.
  - Si no hay ninguna → `None`.
- `armar_sugerencias`:
  1. Toma la primera exitosa de cada herramienta, en orden.
  2. Elige la clave: para `motivos`, `"motivos_eps"` si `e.eps` y `"motivos_medellin"` si no; para las demás, el nombre de la herramienta.
  3. Agrega las dos preguntas de `BANCO[clave]` en su orden, cambiando `"<nombre>"` por `e.nombres[0]`.
  4. Después agrega `GENERALES`.
  5. Filtra: salta las repetidas y la que cumple `c.strip().lower() == ultimo_mensaje.strip().lower()`. Corta en 3.
- `armar_respuesta`:
  1. `exitosas = [e for e in ejecuciones if e.exito]`.
  2. `texto = texto_modelo.strip()`.
  3. Si alguna exitosa tiene `guia`, toma la primera y hace `texto = agregar_guia(texto, guia.nota, guia.aviso)`.
  4. Devuelve `RespuestaChat(texto, armar_fuentes(exitosas), armar_sugerencias(exitosas, ultimo_mensaje), armar_accion(exitosas), "ia")`.
- `respaldo()` → `RespuestaChat(TEXTO_RESPALDO, (), SUGERENCIAS_RESPALDO, None, "respaldo")`.

### 4.5 Adaptador

- `texto_de`:
  - Un `str` se devuelve igual.
  - Una lista concatena los `str` sueltos y el `"text"` de los dicts con `"type" == "text"`; los bloques de razonamiento se ignoran.
  - Cualquier otra cosa → `""`.
- `a_mensajes`:
  1. Junta los textos de las entradas `MensajeConversacion` con rol `sistema` en un solo `SystemMessage`, unidos por `"\n\n"`.
  2. Recorre las entradas en orden:
     - `usuario` → `HumanMessage(content=texto)`.
     - `asistente` → `AIMessage(content=texto)`.
     - `PasoModelo` → su `crudo` tal cual (conserva las firmas de razonamiento de Gemini 3).
     - `ResultadoHerramienta` → `ToolMessage(content=contenido, tool_call_id=id_llamada, name=nombre)`.
- `ModeloGemini.__init__` guarda `self.llm = llm` y `self._con_herramientas = llm.bind_tools([dict(h) for h in herramientas])`.
- `ModeloGemini.paso`:
  1. `mensaje = await self._con_herramientas.ainvoke(a_mensajes(conversacion))`.
  2. Llamadas: `LlamadaHerramienta(str(c.get("id") or ""), str(c["name"]), dict(c.get("args") or {}))` por cada `c` de `mensaje.tool_calls`.
  3. Devuelve `PasoModelo(texto_de(mensaje.content), llamadas, crudo=mensaje)`.
- `crear_modelo_chat`:
  1. `clave = config.google_api_key.get_secret_value() if config.google_api_key else ""`. Si `clave.strip() == ""` → `None` (no se construye nada, RF-14).
  2. Si hay clave: `ChatGoogleGenerativeAI(model=config.llm_model or MODELO_POR_DEFECTO, google_api_key=clave, thinking_level=NIVEL_RAZONAMIENTO, max_retries=REINTENTOS)`.
  3. Devuelve `ModeloGemini(llm, ESQUEMAS_HERRAMIENTAS)`.

### 4.6 HTTP y errores

- `validar_chat`:
  - Si el último mensaje no es `usuario` o su `texto.strip()` está vacío → `ErrorCampoDto("body.mensajes", MENSAJE_ULTIMO)`.
  - Luego revisa las EPS. Si alguna no está en `EPS_INCLUIDAS` → `ErrorCampoDto("body.epsSeleccionadas", MENSAJE_EPS_DESCONOCIDA)`. Si no, y hay repetidas → `MENSAJE_EPS_REPETIDA` (importados de `app/http/parametros.py`).
- `enviar_chat`:
  1. Si hay errores → `respuesta_problema(400, request.url.path, errores=errores)`.
  2. `resultado = await servicio.responder(tuple(MensajeConversacion(m.rol, m.texto) for m in cuerpo.mensajes), tuple(cuerpo.eps_seleccionadas))`.
  3. Pone `Cache-Control: no-store` y devuelve `ChatResponse(data=ChatDto.model_validate(asdict(resultado)), meta=Meta(datos_hasta=request.app.state.datos_hasta))`.
- `errores.py`:
  - `manejar_validacion`: si algún error tiene `type == "json_invalid"` → `respuesta_problema(400, path)` sin `errores`.
  - `manejar_http`: si `detalle == "There was an error parsing the body"` → `detalle = None`.
  - `MiddlewareErrores`: si `request.url.path == "/api/v1/chat"` → `logger.error("Error no controlado en %s %s: %s", método, ruta, type(error).__name__)`; en las demás rutas, el `logger.exception` de siempre.

## 5. Decisiones

| Decisión | Alternativa descartada y por qué |
| --- | --- |
| Herramientas en `app/application/herramientas_chat.py` | En `app/infrastructure/agente/`, como dicen `AGENTS.md` y la skill: el bucle está en `application/`, que no puede importar `infrastructure/`. Las herramientas no usan LangChain, solo servicios |
| Servicio en `app/application/chat.py` | `app/application/servicios/chat.py` (skill): el repositorio tiene los servicios sueltos (`panorama.py`, `ficha.py`) |
| Puerto de un paso con `PasoModelo.crudo` opaco | Puerto que corre todo el bucle: los límites y las causas de respaldo quedarían en la infraestructura, sin pruebas sin red |
| La línea de contexto es un segundo mensaje `sistema` y el adaptador une los dos en un solo `SystemMessage` | Mensaje de usuario (se confundiría con lo que escribió la persona); dos `SystemMessage` (Gemini acepta una sola instrucción de sistema) |
| Esquemas de herramientas como dicts en formato OpenAI, con `enum` de EPS | Decoradores `@tool` de LangChain: `application/` no puede importar LangChain |
| Resultados en JSON con claves en snake_case (`asdict`) | Pasarlos por los esquemas HTTP: `application/` no importa `app/http` |
| `max_retries=1` en el cliente | El valor por defecto (varios reintentos): no cabe en 20 s |
| `LLM_MODEL` vacío se resuelve en el adaptador (`config.llm_model or MODELO_POR_DEFECTO`) | Cambiar el valor por defecto en `Config`: rompe `tests/test_config.py` |
| El texto que el modelo manda junto con llamadas se descarta | Concatenarlo: mezclaría texto anterior a los resultados |
| Arreglos de RF-12 en los manejadores globales | Solo en la ruta del chat: el error ocurre antes de la ruta; es la única ruta con cuerpo |
| Marca `gemini` excluida con `addopts = "-m 'not gemini'"` | `skipif` por variable de entorno: correría por defecto si la clave está en el entorno |
| Async en pruebas con `asyncio.run` | `pytest-asyncio`: dependencia nueva que la spec no nombra |

## 6. Pruebas (entrada → salida)

| RF | Casos |
| --- | --- |
| RF-1 a RF-3 | Sin clave, `{"mensajes":[{"rol":"usuario","texto":"Hola"}]}` → 200, cuerpo exacto de respaldo, `meta` `{"datosHasta":"2026-06"}`, `cache-control: no-store`. Con `ModeloFalso` y `ficha_eps(savia)` → `"ia"`, la fuente, la acción y las sugerencias exactas |
| RF-4 | `app_principal.openapi()`: `MensajeChat`, `ChatRequest` (`minItems` 1, `maxItems` 12, `required == ["mensajes"]`), `FuenteChat`, `AccionChat`, `ChatDto` (`maxItems` 3, `accion` en `anyOf` con `null`), `ChatResponse`. La ruta con 400, 429 y 500 en `application/problem+json`. `openapi.json` igual a la app |
| RF-5 a RF-11, RF-13 | Filas de validación de "Casos límite" (T7) |
| RF-12 | `b'{"mensajes": ['` y `b'...caf\xe9...'` → 400 con el problema exacto sin `errores` (T8) |
| RF-14 | `crear_modelo_chat` con clave `None` o `""` → `None`; `crear_app(config_prueba).state.modelo_chat is None`; servicio sin modelo → respaldo y ninguna herramienta llamada |
| RF-15 | Sin red: clave ficticia → `modelo.llm.model` termina en `gemini-3.5-flash-lite` (o en `modelo-x` con `LLM_MODEL`) y `modelo.llm.thinking_level == "low"` |
| RF-16 | `recibido[0]` del falso: instrucción, línea de contexto exacta y mensajes sin vacíos; `a_mensajes` une los dos mensajes `sistema` |
| RF-17, RF-18 | Cinco llamadas a la vez o una por paso → respaldo y 4 ejecutadas; 4 llamadas y texto → `"ia"` |
| RF-19 a RF-19b | Cada fila de la tabla "Errores de herramientas"; `comparar_eps` con repetidas no llama a `comparar` |
| RF-20 | Demora 0,5 s con límite 0,05 s → respaldo en menos de 0,4 s; error del modelo; `borrar_todo`; `""` y `"  "`; excepción de una herramienta |
| RF-21 a RF-27 | Cada herramienta contra su servicio con `RepositorioFalso`, sin `series`, `serie` ni `semestres_disponibles` |
| RF-28 a RF-34b | Funciones puras con las filas de "Casos límite" |
| RF-35 | Dos turnos seguidos: el segundo `recibido` no contiene mensajes del primero |
| RF-36 | `caplog` en DEBUG: sin el texto del usuario, la respuesta, `gestante` ni `urgencias`; contiene la causa; `borrar_todo` no aparece |
| RF-37 | Servicio que lanza `RuntimeError("secreto-123")` → 500; el log tiene `RuntimeError` y no tiene `secreto-123` ni `Traceback` |

No hay verificación con Chrome DevTools: la spec no toca el front. La verificación manual con clave real es `uv run pytest -m gemini -q` (T6), con `GOOGLE_API_KEY` exportada en la terminal, nunca en `.env`.

## 7. Riesgos

| Riesgo | Cómo se nota |
| --- | --- |
| La versión instalada de `langchain-google-genai` no tiene `thinking_level` o no acepta `"low"` | La verificación de T6 falla y el implementador responde BLOQUEADO |
| `gemini-3.5-flash-lite` no existe en la cuenta, o las firmas de razonamiento no vuelven bien en el segundo paso | Solo se ve con clave real: `pytest -m gemini` responde `"respaldo"` y el log dice `causa=error-modelo` |
| `app/main.py` crea `app = crear_app()` al importarse y `Config()` lee `.env` (ya pasa desde la spec 001) | Si el `.env` local tiene clave, se construye el cliente (sin red). Las pruebas del chat usan `crear_app(config_prueba)` y no dependen de eso |
| Cuota gratuita agotada o latencia mayor a 20 s | Respaldo con `causa=error-modelo` o `tiempo-agotado` en el log de Render |
| Las herramientas se ejecutan de forma síncrona dentro de la ruta asíncrona | Aceptado: son milisegundos en memoria |
| `AGENTS.md` y la skill `agente-chat` dicen que las herramientas van en `infrastructure/agente/` | Revisión: queda anotado como decisión para Juan José |

## 8. Skills por tarea

`agente-chat` en T1 a T7; `api-fastapi` en T7, T8 y T9. La skill `api-fastapi` está desfasada: si choca con el código, se sigue el código (`MEMORY.md`). Las guardas de la skill `agente-chat` (ocultar datos, verificar cifras, prompt detallado, límite por IP) son de la spec 008: **no se implementan aquí**.

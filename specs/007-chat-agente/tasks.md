# Tareas 007 — Chat con agente

Reglas para todas las tareas:
- Rama `spec/007-chat-agente`. **Prohibido**: commits, push, cambiar de rama, leer o editar `.env` o `.env.*`, y agregar dependencias distintas de las de T1.
- Primero las pruebas (en rojo), después el código y por último las pruebas en verde. Interfaces y textos exactos: `specs/007-chat-agente/plan.md` (secciones 3 y 4). Si algo no se puede hacer tal como está escrito, responde **BLOQUEADO** con el motivo y no improvises.
- No implementes guardas de la spec 008 aunque la skill `agente-chat` las mencione: nada de ocultar correos ni dígitos, verificar cifras, prompt detallado ni límite por IP.
- Las pruebas asíncronas se escriben como funciones normales que usan `asyncio.run(...)`. No instales `pytest-asyncio`.
- Ninguna prueba llama a Google, usa la red ni lee `.env`: la configuración se crea con `Config(_env_file=None, ...)`.
- Al terminar cada tarea, corre `uv run ruff check --fix .` y `uv run ruff format .`, luego verifica con `uv run ruff check .`, `uv run ruff format --check .` y `uv run pytest -q`.

---

- [x] **T1. Dependencias, puerto `ModeloChat` y modelo falso.** RF-16, RF-17, RNF-2, RNF-4
  - Skills: `agente-chat`.
  - Archivos: `pyproject.toml`, `uv.lock`, `app/application/puertos.py`, `tests/fakes_chat.py` (nuevo), `tests/application/test_puertos_chat.py` (nuevo), `tests/test_entorno.py`.
  - Pasos:
    1. Ejecuta `uv add langchain-core langchain-google-genai` (actualiza `pyproject.toml` y `uv.lock`). Luego ejecuta `uv run python -c "from importlib.metadata import version; print(version('langchain-core'), version('langchain-google-genai'))"` y anota las dos versiones en tu respuesta.
    2. En `pyproject.toml`, dentro de `[tool.pytest.ini_options]` y debajo de `pythonpath`, agrega exactamente estas dos líneas:
       `addopts = "-m 'not gemini'"`
       `markers = ["gemini: llama a Gemini real con GOOGLE_API_KEY; no corre por defecto"]`
    3. En `app/application/puertos.py`, agrega lo de `plan.md` 3.1: `RolConversacion`, `MensajeConversacion`, `LlamadaHerramienta`, `PasoModelo`, `ResultadoHerramienta`, `EntradaConversacion` y `ModeloChat`. Imports nuevos: `from collections.abc import Mapping, Sequence`, `from dataclasses import dataclass` y `Literal` en el import de `typing`. No cambies nada de lo que ya existe.
    4. Crea `tests/fakes_chat.py`:
       ```python
       """Modelo de chat falso: devuelve pasos guionizados y guarda lo que recibe (spec 007)."""

       import asyncio
       from collections.abc import Sequence

       from app.application.puertos import EntradaConversacion, LlamadaHerramienta, PasoModelo


       class ModeloFalso:
           def __init__(
               self, pasos: Sequence[PasoModelo | BaseException] = (), demora: float = 0.0
           ) -> None:
               self.pasos = list(pasos)
               self.demora = demora
               self.recibido: list[list[EntradaConversacion]] = []

           async def paso(self, conversacion: Sequence[EntradaConversacion]) -> PasoModelo:
               self.recibido.append(list(conversacion))
               if self.demora:
                   await asyncio.sleep(self.demora)
               siguiente = self.pasos.pop(0)
               if isinstance(siguiente, BaseException):
                   raise siguiente
               return siguiente


       def paso_texto(texto: str) -> PasoModelo:
           return PasoModelo(texto=texto, llamadas=())


       def paso_llamadas(*llamadas: tuple[str, dict[str, object]]) -> PasoModelo:
           return PasoModelo(
               texto="",
               llamadas=tuple(
                   LlamadaHerramienta(id=f"{nombre}-{i}", nombre=nombre, argumentos=argumentos)
                   for i, (nombre, argumentos) in enumerate(llamadas)
               ),
           )
       ```
    5. En `tests/test_entorno.py`, agrega `test_dependencias_del_agente()`, que hace `import langchain_core  # noqa: F401` e `import langchain_google_genai  # noqa: F401`.
  - Pruebas (`tests/application/test_puertos_chat.py`; importa `from fakes_chat import ModeloFalso, paso_llamadas, paso_texto`):
    - `test_modelo_falso_cumple_el_puerto`: `isinstance(ModeloFalso(), ModeloChat)` es `True` e `isinstance(object(), ModeloChat)` es `False`.
    - `test_paso_sin_crudo_es_none`: `PasoModelo(texto="hola", llamadas=()).crudo is None`.
    - `test_mensaje_inmutable`: asignar `.texto` a `MensajeConversacion("usuario", "hola")` lanza `dataclasses.FrozenInstanceError`.
    - `test_modelo_falso_devuelve_y_guarda`: con `m = ModeloFalso([paso_texto("x")])`, `asyncio.run(m.paso([MensajeConversacion("usuario", "hola")])) == paso_texto("x")` y `m.recibido == [[MensajeConversacion("usuario", "hola")]]`.
    - `test_modelo_falso_lanza_excepcion`: `ModeloFalso([RuntimeError("x")])` → `pytest.raises(RuntimeError)` al hacer `asyncio.run(m.paso([]))`.
    - `test_paso_llamadas`: `paso_llamadas(("ranking", {}))` tiene `llamadas == (LlamadaHerramienta("ranking-0", "ranking", {}),)` y `texto == ""`.
  - Comando: `uv run pytest -q tests/application/test_puertos_chat.py tests/test_entorno.py tests/application/test_puertos.py`, y después `uv run pytest -q`.
  - Hecho cuando: las pruebas están en verde (incluida `test_aplicacion_no_importa_otras_capas`), `pyproject.toml` lista `langchain-core` y `langchain-google-genai`, y `uv run pytest -q` no corre pruebas marcadas `gemini`.

- [x] **T2. Herramientas: argumentos, errores y esquemas.** RF-17, RF-19, RF-19a, RF-19b, RNF-1
  - Skills: `agente-chat`.
  - Archivos: `app/application/herramientas_chat.py` (nuevo), `tests/application/test_herramientas_chat_args.py` (nuevo).
  - Pasos:
    1. Crea el módulo con el docstring `"""Herramientas del chat: validan argumentos, llaman a los servicios y entregan su resultado (spec 007)."""`.
    2. Imports, solo estos:
       - `import json`
       - `from collections.abc import Mapping, Sequence`
       - `from dataclasses import asdict, dataclass`
       - `from typing import Any`
       - `from app.application.ficha import ServicioFicha`
       - `from app.application.panorama import ServicioPanorama`
       - `from app.application.puertos import SemestreNoDisponible`
       - `from app.domain.entidades import EPS_INCLUIDAS, Semestre`
       - `from app.domain.errores import ErrorDominio`
       - `from app.domain.guia import GuiaReclamo, Situacion, guia_reclamo`

       Si ruff marca un import sin usar porque pertenece a T3, déjalo con `# noqa: F401` y comentario `# se usa en T3`.
    3. Escribe las constantes y los textos `ERROR_*` exactos de `plan.md` 3.2, `ArgumentoInvalido`, `HerramientaInexistente`, `Ejecucion`, `leer_semestre`, `leer_eps`, `leer_lista_eps`, `leer_situacion`, `a_json` y `compactar` según `plan.md` 3.2 y 4.3.
    4. Escribe `_herramienta(...)`, `_SEMESTRE`, `_EPS`, `_DESCRIPCIONES_SITUACION` (dict con los seis textos de `plan.md` 3.2.1) y `ESQUEMAS_HERRAMIENTAS` en el orden de `NOMBRES_HERRAMIENTAS`, con los textos literales de la tabla 3.2.1.
    5. `HerramientaInexistente.__init__` llama `super().__init__("La herramienta pedida no existe.")`. `ArgumentoInvalido.__init__(texto)` llama `super().__init__(texto)` y guarda `self.texto = texto`.
  - Pruebas (`tests/application/test_herramientas_chat_args.py`):
    - `test_textos_de_error`: cada constante `ERROR_*` es exactamente el texto de la tabla "Errores de herramientas" de la spec.
    - `test_leer_semestre`: `None` → `None`; `"2026-S1"` → `Semestre("2026-S1")`; con `""`, `"2026"`, `2026` y `["2026-S1"]` lanza `ArgumentoInvalido` con `.texto == ERROR_SEMESTRE` (usa `pytest.mark.parametrize`).
    - `test_leer_eps`: `leer_eps(None, obligatoria=True)` → `ERROR_EPS`; `leer_eps(None, obligatoria=False) is None`; `leer_eps("savia", obligatoria=True) == "savia"`; con `""`, `"otra"`, `["savia"]` y `1` → `ERROR_EPS`.
    - `test_leer_lista_eps`: `["sura", "savia"]` → `("sura", "savia")`; con `None`, `"savia"`, `[]`, `["sura", "sura"]`, `["otra"]`, `[""]`, `[1]` y `list(EPS_INCLUIDAS) + ["sura"]` → `ERROR_COMPARAR`.
    - `test_leer_situacion`: `{}` → `Situacion()`; `{"gestante": True, "motivo": "102", "semestre": "x"}` → `Situacion(gestante=True)`; `{"gestante": None}` → `Situacion()`; `{"gestante": "sí"}` y `{"riesgo_vital": 1}` → `ERROR_SITUACION`.
    - `test_compactar_quita_series`: con `@dataclass class D: a: int; series: tuple; serie: int; semestres_disponibles: tuple`, `compactar(D(1, (), 2, ()))` → `{"a": 1}`.
    - `test_a_json_conserva_tildes`: `a_json({"t": "Medellín"}) == '{"t": "Medellín"}'`.
    - `test_esquemas_nombres_y_obligatorios`: `[e["function"]["name"] for e in ESQUEMAS_HERRAMIENTAS] == list(NOMBRES_HERRAMIENTAS)`; todos con `e["type"] == "function"`; `parameters["required"] == ["eps"]` en `comparar_eps` y `ficha_eps`; `"required" not in parameters` en las otras cuatro.
    - `test_esquema_guia_sin_motivo`: las propiedades de `guia_reclamo` son exactamente `set(DATOS_SITUACION)`, todas con `{"type": "boolean"}` y ninguna `motivo`.
    - `test_esquema_eps_con_enum`: en `ficha_eps`, `properties["eps"]["enum"] == list(EPS_INCLUIDAS)`; en `comparar_eps`, `properties["eps"]["type"] == "array"`.
    - `test_herramientas_solo_importan_servicios_y_dominio`: con el mismo `_modulos` de `tests/application/test_puertos.py` aplicado a `app/application/herramientas_chat.py`, el conjunto es un subconjunto de `{"json", "collections.abc", "dataclasses", "typing", "app.application.ficha", "app.application.panorama", "app.application.puertos", "app.domain.entidades", "app.domain.errores", "app.domain.guia"}` (RNF-1).
  - Comando: `uv run pytest -q tests/application/test_herramientas_chat_args.py tests/application/test_puertos.py`.
  - Hecho cuando: todo está en verde y `uv run ruff check .` no da errores.

- [x] **T3. Herramientas: ejecución contra los servicios.** RF-19, RF-19a, RF-19b, RF-21 a RF-27
  - Skills: `agente-chat`.
  - Archivos: `app/application/herramientas_chat.py`, `tests/application/test_herramientas_chat.py` (nuevo).
  - Pasos:
    1. Escribe `HerramientasChat` según `plan.md` 3.2, 4.2 y su tabla. En `__init__` guarda `self._panorama` y `self._ficha`, y arma `self._funciones: dict[str, Callable[[Mapping[str, object]], Ejecucion]]` con las seis funciones privadas `_panorama_medellin`, `_comparar_eps`, `_ficha_eps`, `_ranking`, `_motivos` y `_guia_reclamo`. Importa `Callable` de `collections.abc`.
    2. `ejecutar` sigue `plan.md` 4.2 al pie de la letra. Cada función lee `eps` (si la tiene), después `semestre`, y solo entonces llama al servicio. `comparar_eps` usa `leer_lista_eps` antes de llamar a `comparar`.
    3. `nombres(eps_ids)` según `plan.md` 4.2.
    4. Quita los `# noqa: F401` de T2 que ya no hagan falta.
  - Pruebas (`tests/application/test_herramientas_chat.py`). Importa `from fakes import NOMBRES, RepositorioFalso`. Fixture `repo` → `RepositorioFalso()` y fixture `h` → `HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo))`. Ayudantes:
    - `normal(x) = json.loads(json.dumps(x, ensure_ascii=False))`.
    - `esperado(obj) = normal({k: v for k, v in asdict(obj).items() if k not in ("series", "serie", "semestres_disponibles")})`.

    Casos:
    - `test_panorama_medellin`: `e = h.ejecutar("panorama_medellin", {})` → `e.exito`, `e.semestre == "2026-S1"`, `json.loads(e.contenido) == esperado(ServicioPanorama(repo).medellin())` y `"series" not in json.loads(e.contenido)`.
    - `test_panorama_con_semestre`: `{"semestre": "2025-S1"}` → `e.semestre == "2025-S1"`.
    - `test_comparar_eps`: `{"eps": ["sura", "savia"]}` → contenido `== esperado(ServicioPanorama(repo).comparar(("sura", "savia")))`, `e.eps == ("sura", "savia")` y `e.nombres == ("EPS Sura", "Savia Salud")`.
    - `test_ficha_eps`: `{"eps": "savia"}` → contenido `== esperado(ServicioFicha(repo).obtener("savia"))`, `"serie" not in` el contenido, `e.eps == ("savia",)` y `e.nombres == ("Savia Salud",)`.
    - `test_ranking`: `{}` → `json.loads(e.contenido) == {"semestre": "2026-S1", "ranking": normal([asdict(x) for x in ServicioPanorama(repo).medellin().ranking])}`.
    - `test_motivos_de_una_eps`: `{"eps": "savia"}` → claves `{"semestre", "eps_id", "nombre", "motivos", "motivos_especificos"}`; `["motivos"] == normal(asdict(ficha.motivos))`; `e.eps == ("savia",)`.
    - `test_motivos_de_medellin`: `{}` → `== {"semestre": "2026-S1", "motivos": normal(asdict(ServicioPanorama(repo).medellin().motivos[0]))}` y `e.eps == ()`.
    - `test_guia_ignora_motivo`: `{"gestante": True, "motivo": "102"}` → `e.guia == guia_reclamo(None, Situacion(gestante=True))`, `e.guia.nivel == "priorizado"`, `e.guia.plazo_horas == 48`, `json.loads(e.contenido) == normal(asdict(e.guia))` y `e.semestre is None`.
    - `test_guia_sin_datos`: `{}` → `e.guia.nivel == "simple"` y `e.guia.plazo_horas == 72`.
    - `test_errores` (parametrize con `(nombre, argumentos, texto)`):
      - `("ficha_eps", {}, ERROR_EPS)`
      - `("ficha_eps", {"eps": ["savia"]}, ERROR_EPS)`
      - `("motivos", {"eps": "otra"}, ERROR_EPS)`
      - `("comparar_eps", {"eps": "savia"}, ERROR_COMPARAR)`
      - `("comparar_eps", {"eps": ["sura", "sura"]}, ERROR_COMPARAR)`
      - `("ranking", {"semestre": "2026"}, ERROR_SEMESTRE)`
      - `("ranking", {"semestre": ""}, ERROR_SEMESTRE)`
      - `("ranking", {"semestre": "2024-S1"}, ERROR_SEMESTRE_NO_DISPONIBLE)`
      - `("ficha_eps", {"eps": "otra", "semestre": "2026"}, ERROR_EPS)`
      - `("guia_reclamo", {"gestante": "sí"}, ERROR_SITUACION)`
      - `("guia_reclamo", {"riesgo_vital": 1}, ERROR_SITUACION)`

      En todos: `e == Ejecucion(nombre, False, texto)`.
    - `test_semestre_null_es_omitido`: `h.ejecutar("ranking", {"semestre": None})` → `e.exito` y `e.semestre == "2026-S1"`.
    - `test_comparar_repetidas_no_llama_al_servicio`: con `class PanoramaEspia(ServicioPanorama)`, que cuenta las llamadas a `comparar` en `self.veces` y luego llama a `super()`, y `HerramientasChat(PanoramaEspia(repo), ServicioFicha(repo))`: `ejecutar("comparar_eps", {"eps": ["sura", "sura"]})` deja `veces == 0`.
    - `test_herramienta_inexistente`: `pytest.raises(HerramientaInexistente)` con `h.ejecutar("borrar_todo", {})`, y `"borrar_todo" not in str(error)`.
    - `test_nombres`: `h.nombres(("savia", "sura")) == ("Savia Salud", "EPS Sura")`.
  - Comando: `uv run pytest -q tests/application/test_herramientas_chat.py tests/application/test_herramientas_chat_args.py tests/application/test_puertos.py`.
  - Hecho cuando: todo está en verde.

- [x] **T4. Respuesta: guía, fuentes, acción, sugerencias y respaldo.** RF-28, RF-29, RF-30, RF-31, RF-32, RF-33, RF-34, RF-34a, RF-34b
  - Skills: `agente-chat`.
  - Archivos: `app/application/respuesta_chat.py` (nuevo), `tests/application/test_respuesta_chat.py` (nuevo).
  - Pasos: crea el módulo con el docstring `"""Arma la respuesta del chat: guía, fuentes, acción, sugerencias y respaldo (spec 007)."""`. Imports: `from collections.abc import Sequence`, `from dataclasses import dataclass`, `from typing import Literal` y `from app.application.herramientas_chat import Ejecucion`. Escribe los tipos, las constantes y las funciones de `plan.md` 3.3 con el algoritmo de 4.4, copiando los textos literales.
  - Pruebas. Ayudantes:
    - `ej(h, semestre="2026-S1", eps=(), nombres=(), guia=None) -> Ejecucion(h, True, "{}", semestre, eps, nombres, guia)`.
    - `GUIA = guia_reclamo(None, Situacion())`, `N = GUIA.nota`, `A = GUIA.aviso`.
    - `C23 = "Circular Externa 2023151000000010-5 de 2023"`.
    - `C26 = "Circular Externa 2026151000000007-5 de 2026 (reseña de ConsultorSalud)"`.

    Casos:
    - `test_respaldo`: `respaldo() == RespuestaChat(TEXTO_RESPALDO, (), ("¿Qué EPS tiene la tasa de reclamos más alta en Medellín?", "¿Qué hago si me niegan un medicamento?", "¿En qué se concentran los reclamos de Savia Salud?"), None, "respaldo")`, y `TEXTO_RESPALDO` es exactamente el texto de RF-33.
    - `test_agregar_guia`:
      - `agregar_guia("Hola", N, A) == f"Hola\n\n{N}\n\n{A}"`.
      - `agregar_guia(f"Hola {N}", N, A) == f"Hola\n\n{N}\n\n{A}"`.
      - `agregar_guia(f"{N}\n\n{A}", N, A) == f"{N}\n\n{A}"`.
      - En los tres, `.count(N) == 1` y `.count(A) == 1`.
    - `test_fuentes_sin_repetir`: `armar_fuentes([ej("ranking"), ej("ranking")]) == (FuenteRespuesta("ranking", "2026-S1"),)`; `armar_fuentes([]) == ()`.
    - `test_fuentes_con_guia_en_su_posicion`: `armar_fuentes([ej("ranking"), ej("guia_reclamo", semestre=None, guia=GUIA), ej("ficha_eps", eps=("savia",), nombres=("Savia Salud",))]) == (FuenteRespuesta("ranking", "2026-S1"), FuenteRespuesta("guia_reclamo", C23), FuenteRespuesta("guia_reclamo", C26), FuenteRespuesta("ficha_eps", "2026-S1"))`.
    - `test_guia_dos_veces_una_sola_vez`: dos `ej("guia_reclamo", semestre=None, guia=GUIA)` → `(FuenteRespuesta("guia_reclamo", C23), FuenteRespuesta("guia_reclamo", C26))`.
    - `test_accion`:
      - `[]` → `None`; solo `ranking` → `None`.
      - Ficha de savia → `AccionSugerida("ver-ficha", ("savia",), "Ver la ficha de Savia Salud")`.
      - Ficha de savia y después `ej("comparar_eps", eps=("sura", "savia"), nombres=("EPS Sura", "Savia Salud"))` → `AccionSugerida("comparar", ("sura", "savia"), "Comparar EPS Sura y Savia Salud en el panel")`.
      - Comparar y después ficha → `ver-ficha`.
      - Comparar con tres (`("EPS Sura", "Savia Salud", "Sanitas")`) → texto `"Comparar EPS Sura, Savia Salud y Sanitas en el panel"`.
      - Comparar con una (`("savia",)`, `("Savia Salud",)`) → `"Ver Savia Salud en el panel"`.
    - `test_sugerencias` (parametrize; `G1`, `G2`, `G3` y `G4` son `GENERALES[0..3]`):
      - `([], "Hola")` → `(G1, G2, G3)`.
      - `([], " ¿qué hago si me niegan un medicamento? ")` → `(G1, G3, G4)`.
      - `([ej("ranking")], "Hola")` → `("¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?", "¿En qué se concentran los reclamos en Medellín?", G1)`.
      - `([ficha savia, guia], "Hola")` → `("¿Cómo se compara Savia Salud con las demás EPS?", "¿En qué se concentran los reclamos de Savia Salud?", "¿Qué hago si la EPS no responde en el plazo?")`.
      - `([ej("panorama_medellin"), ej("ranking")], "Hola")` → `(G1, "¿En qué se concentran los reclamos en Medellín?", "¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?")`.
      - `([ej("motivos", eps=("savia",), nombres=("Savia Salud",))], "Hola")` → `("¿Cómo se compara Savia Salud con las demás EPS?", G2, G1)`.
      - `([ej("motivos")], "Hola")` → `(G1, G2, G3)`.
      - `([comparar sura,savia], "Hola")` → `("¿En qué se concentran los reclamos de EPS Sura?", G1, G2)`.
      - `([ficha savia, ej("ficha_eps", eps=("sura",), nombres=("EPS Sura",))], "Hola")` → `("¿Cómo se compara Savia Salud con las demás EPS?", "¿En qué se concentran los reclamos de Savia Salud?", G1)`.
    - `test_armar_respuesta_sin_herramientas`: `armar_respuesta("  Texto  ", [], "Hola") == RespuestaChat("Texto", (), (G1, G2, G3), None, "ia")`.
    - `test_armar_respuesta_con_guia`: `armar_respuesta("Reclama así.", [ej("guia_reclamo", semestre=None, guia=GUIA)], "Hola").respuesta == f"Reclama así.\n\n{N}\n\n{A}"`.
    - `test_armar_respuesta_solo_nota_y_aviso`: con el texto `f"{N} {A}"` y la guía → `respuesta == f"{N}\n\n{A}"` y `generado_por == "ia"`.
    - `test_armar_respuesta_ignora_fallidas`: `[Ejecucion("ficha_eps", False, "Error: x")]` → `fuentes == ()`, `accion is None` y `sugerencias == (G1, G2, G3)`.
  - Comando: `uv run pytest -q tests/application/test_respuesta_chat.py tests/application/test_puertos.py`.
  - Hecho cuando: todo está en verde.

- [x] **T5. `ServicioChat`: bucle, límites, respaldo y logs.** RF-14, RF-16, RF-17, RF-18, RF-20, RF-35, RF-36, RNF-3
  - Skills: `agente-chat`.
  - Archivos: `app/application/chat.py` (nuevo), `tests/application/test_chat_servicio.py` (nuevo).
  - Pasos:
    1. Crea el módulo con el docstring `"""Servicio del chat: bucle de herramientas con límites, respaldo y logs sin texto (spec 007)."""`.
    2. Imports: `asyncio`, `logging`, `time`, `from collections.abc import Sequence`, `from app.application.herramientas_chat import Ejecucion, HerramientaInexistente, HerramientasChat`, `from app.application.puertos import EntradaConversacion, MensajeConversacion, ModeloChat, ResultadoHerramienta` y `from app.application.respuesta_chat import RespuestaChat, armar_respuesta, respaldo`.
    3. Escribe `LIMITE_SEGUNDOS`, `MAXIMO_LLAMADAS`, `INSTRUCCION_SISTEMA` (texto literal de `plan.md` 3.4), `linea_contexto` y la clase privada `_Respaldo(Exception)`. Su `__init__(self, causa: str, tipo_error: str = "")` guarda los dos atributos.
    4. Escribe `ServicioChat` con `responder`, `_turno` y `_terminar(self, respuesta: RespuestaChat, causa: str, tipo_error: str, ejecuciones: Sequence[Ejecucion], inicio: float) -> RespuestaChat`, según `plan.md` 4.1 y la línea de log de 3.4. `_turno` pasa `list(conversacion)` (una copia) en cada llamada a `modelo.paso`. Los `except` que lanzan `_Respaldo` lo hacen `from None`. Ningún log incluye textos, argumentos ni resultados.
  - Pruebas. Importa `from fakes import RepositorioFalso` y `from fakes_chat import ModeloFalso, paso_llamadas, paso_texto`.

    Clase de prueba:
    ```python
    class HerramientasEspia(HerramientasChat):
        def __init__(self, repo, falla: str | None = None):
            super().__init__(ServicioPanorama(repo), ServicioFicha(repo))
            self.llamadas: list[str] = []
            self.falla = falla
        def ejecutar(self, nombre, argumentos):
            self.llamadas.append(nombre)
            if nombre == self.falla:
                raise RuntimeError("fallo-interno")
            return super().ejecutar(nombre, argumentos)
    ```

    Ayudantes:
    - `u(t) = MensajeConversacion("usuario", t)`.
    - `correr(servicio, mensajes, eps=()) = asyncio.run(servicio.responder(mensajes, eps))`.

    Casos:
    - `test_sin_modelo_respaldo`: `ServicioChat(None, espia)` → `== respaldo()` y `espia.llamadas == []`.
    - `test_texto_directo`: `ModeloFalso([paso_texto("Hola")])` con `(u("¿Qué tal?"),)` → `generado_por == "ia"`, `respuesta == "Hola"`, `m.recibido[0] == [MensajeConversacion("sistema", INSTRUCCION_SISTEMA), u("¿Qué tal?")]`.
    - `test_linea_de_contexto`: con `eps=("savia", "sura")` → `m.recibido[0][1] == MensajeConversacion("sistema", "EPS seleccionadas en el panel: Savia Salud (savia), EPS Sura (sura).")`.
    - `test_omite_mensajes_vacios`: `(u(""), MensajeConversacion("asistente", "  "), u("Hola"))` → `m.recibido[0][1:] == [u("Hola")]`.
    - `test_bucle_con_herramienta`: `[paso_llamadas(("ranking", {})), paso_texto("Listo")]`.
      - Resultado: `fuentes == (FuenteRespuesta("ranking", "2026-S1"),)`.
      - `m.recibido[1][-2]` es el primer `PasoModelo`.
      - `m.recibido[1][-1]` es un `ResultadoHerramienta` con `id_llamada == "ranking-0"` y `nombre == "ranking"`.
    - `test_cinco_a_la_vez`: un paso con cinco `("ranking", {})` → `== respaldo()` y `len(espia.llamadas) == 4`.
    - `test_cinco_una_por_paso`: cinco pasos `paso_llamadas(("ranking", {}))` → `== respaldo()` y `len(espia.llamadas) == 4`.
    - `test_cuatro_y_texto`: cuatro pasos con una llamada y luego `paso_texto("Listo")` → `generado_por == "ia"`.
    - `test_errores_de_argumento_cuentan`: cinco pasos `paso_llamadas(("ficha_eps", {"eps": "otra"}))` → `== respaldo()`.
    - `test_error_de_argumento_y_texto`: `[paso_llamadas(("ficha_eps", {"eps": "otra"})), paso_texto("Ok")]` → `"ia"` y `fuentes == ()`.
    - `test_tiempo_agotado`: `ModeloFalso([paso_texto("x")], demora=0.5)` con `ServicioChat(m, espia, limite_segundos=0.05)` → `== respaldo()` y el tiempo medido con `time.monotonic()` es menor que `0.4`.
    - `test_error_del_modelo`: `ModeloFalso([RuntimeError("x")])` → `== respaldo()`.
    - `test_herramienta_inexistente`: `[paso_llamadas(("borrar_todo", {}))]` → `== respaldo()`.
    - `test_respuesta_vacia` (parametrize `""` y `"  "`) → `== respaldo()`.
    - `test_falla_una_herramienta`: `HerramientasEspia(repo, falla="ranking")` con `[paso_llamadas(("ranking", {}))]` → `== respaldo()`.
    - `test_guia_y_despues_error`: `[paso_llamadas(("guia_reclamo", {})), RuntimeError("x")]` → `== respaldo()` (texto exacto y `fuentes == ()`).
    - `test_no_guarda_entre_turnos`: dos `responder` con el mismo servicio y `ModeloFalso([paso_texto("a"), paso_texto("b")])`; primero `(u("primer-secreto"),)`, después `(u("Hola"),)` → ninguna entrada de `m.recibido[1]` tiene `texto == "primer-secreto"`.
    - `test_logs_sin_texto_en_ia`, con `caplog.at_level(logging.DEBUG)`: mensaje `u("texto-secreto-xyz")` y pasos `[paso_llamadas(("guia_reclamo", {"gestante": True})), paso_texto("respuesta-secreta-abc")]`. Ni `"texto-secreto-xyz"`, ni `"respuesta-secreta-abc"`, ni `"gestante"`, ni `"urgencias"` están en `caplog.text`; `"generadoPor=ia"` y `"herramientas=guia_reclamo"` sí.
    - `test_logs_respaldo_por_error`: `ModeloFalso([RuntimeError("texto-secreto-xyz")])` → `"texto-secreto-xyz" not in caplog.text`; `"causa=error-modelo"` y `"RuntimeError"` sí están.
    - `test_logs_tiempo_agotado`: el caso de tiempo → `"causa=tiempo-agotado"` está en `caplog.text`.
    - `test_logs_herramienta_inexistente`: `"causa=error-modelo"` está y `"borrar_todo"` no.
    - `test_logs_sin_clave`: `"causa=sin-clave"` está.
  - Comando: `uv run pytest -q tests/application/test_chat_servicio.py tests/application/test_puertos.py`.
  - Hecho cuando: todo está en verde y `app/application/chat.py` no importa LangChain, FastAPI ni Pydantic (la prueba de `test_puertos.py` pasa).

- [x] **T6. Adaptador de Gemini (LangChain) y prueba manual marcada.** RF-14, RF-15, RF-16, RNF-2, RNF-5
  - Skills: `agente-chat`.
  - Archivos: `app/infrastructure/agente/__init__.py` (nuevo, vacío), `app/infrastructure/agente/gemini.py` (nuevo), `tests/infrastructure/test_gemini.py` (nuevo), `tests/infrastructure/test_gemini_real.py` (nuevo).
  - Verificación previa contra el paquete instalado. Si una falla, responde **BLOQUEADO** con la salida:
    1. `uv run python -c "from langchain_google_genai import ChatGoogleGenerativeAI as C; f = C.model_fields; print(f['reasoning_effort'].alias == 'thinking_level', 'max_retries' in f, 'google_api_key' in f); m = C(model='gemini-3.5-flash-lite', google_api_key='clave-falsa', thinking_level='low'); print(m.reasoning_effort, m.thinking_level)"` → debe imprimir dos líneas: `True True True` y `low low`. (En la versión instalada el campo se llama `reasoning_effort` y `thinking_level` es su alias; el código sigue pasando `thinking_level=NIVEL_RAZONAMIENTO`.)
    2. `uv run python -c "import inspect; from langchain_google_genai import ChatGoogleGenerativeAI as C; print(inspect.signature(C.bind_tools))"` → el primer parámetro debe ser `tools`.
    3. `uv run python -c "from langchain_core.messages import AIMessage; m = AIMessage(content=[{'type': 'text', 'text': 'Hola'}], tool_calls=[{'name': 'ranking', 'args': {}, 'id': 'c1'}]); print(m.tool_calls[0]['name'], m.tool_calls[0]['id'])"` → `ranking c1`.
  - Pasos:
    1. Crea `gemini.py` con el docstring `"""Adaptador del puerto ModeloChat con LangChain y Gemini (spec 007)."""`.
    2. Imports:
       - `from collections.abc import Mapping, Sequence`
       - `from typing import Any`
       - `from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage`
       - `from langchain_google_genai import ChatGoogleGenerativeAI`
       - `from app.application.herramientas_chat import ESQUEMAS_HERRAMIENTAS`
       - `from app.application.puertos import EntradaConversacion, LlamadaHerramienta, MensajeConversacion, PasoModelo, ResultadoHerramienta`
       - `from app.config import Config`
    3. Escribe `MODELO_POR_DEFECTO`, `NIVEL_RAZONAMIENTO`, `REINTENTOS`, `texto_de`, `a_mensajes`, `ModeloGemini` y `crear_modelo_chat` según `plan.md` 3.5 y 4.5. No configures LangSmith ni ningún callback o traza.
  - Pruebas sin red (`tests/infrastructure/test_gemini.py`):
    - `test_sin_clave_no_construye`: `crear_modelo_chat(Config(_env_file=None, google_api_key=None)) is None` y `crear_modelo_chat(Config(_env_file=None, google_api_key="")) is None`.
    - `test_modelo_por_defecto_y_razonamiento_low`: `m = crear_modelo_chat(Config(_env_file=None, google_api_key="clave-falsa", llm_model=None))` → `isinstance(m, ModeloGemini)`, `m.llm.model.endswith("gemini-3.5-flash-lite")`, `m.llm.thinking_level == "low"` y `m.llm.max_retries == 1`.
    - `test_modelo_de_llm_model`: con `llm_model="modelo-x"` → `m.llm.model.endswith("modelo-x")`.
    - `test_texto_de`: `"hola"` → `"hola"`; `[{"type": "thinking", "thinking": "x"}, {"type": "text", "text": "Hola"}, {"type": "text", "text": " mundo"}]` → `"Hola mundo"`; `["a", {"type": "text", "text": "b"}]` → `"ab"`; `None` → `""`.
    - `test_a_mensajes`: `crudo = AIMessage(content="", tool_calls=[{"name": "ranking", "args": {}, "id": "c1"}])`. La entrada es `[MensajeConversacion("sistema", "A"), MensajeConversacion("sistema", "B"), MensajeConversacion("usuario", "Hola"), MensajeConversacion("asistente", "Antes"), PasoModelo("", (), crudo), ResultadoHerramienta("c1", "ranking", "{}")]`. Salida:
      - Tipos `[SystemMessage, HumanMessage, AIMessage, AIMessage, ToolMessage]`.
      - `salida[0].content == "A\n\nB"`.
      - `salida[3] is crudo`.
      - `salida[4].tool_call_id == "c1"` y `salida[4].content == "{}"`.
    - `test_paso_traduce_el_mensaje`:
      - Construye `m` con clave falsa. Reemplaza `m._con_herramientas` por un objeto con `async def ainvoke(self, mensajes): return AIMessage(content=[{"type": "text", "text": "Hola"}], tool_calls=[{"name": "ranking", "args": {"semestre": "2026-S1"}, "id": "c1"}])`.
      - `p = asyncio.run(m.paso([MensajeConversacion("usuario", "x")]))`.
      - Comprueba `p.texto == "Hola"`, `p.llamadas == (LlamadaHerramienta("c1", "ranking", {"semestre": "2026-S1"}),)` e `isinstance(p.crudo, AIMessage)`.
    - `test_infraestructura_no_importa_http`: el archivo `gemini.py` no importa `app.http` (con el mismo `_modulos` de `test_puertos.py`).
  - Prueba manual (`tests/infrastructure/test_gemini_real.py`, `pytestmark = pytest.mark.gemini`): `test_turno_real_con_herramientas`.
    1. `clave = os.environ.get("GOOGLE_API_KEY")`; si no hay, `pytest.skip("Sin GOOGLE_API_KEY en el entorno")`.
    2. `modelo = crear_modelo_chat(Config(_env_file=None, google_api_key=clave))` y `repo = RepositorioJson.cargar(Path("data/processed"))`.
    3. `servicio = ServicioChat(modelo, HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo)))`.
    4. `r = asyncio.run(servicio.responder((MensajeConversacion("usuario", "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"),), ()))`.
    5. Comprueba `r.generado_por == "ia"` y `len(r.fuentes) >= 1`.

    No la ejecutes: es para Juan José.
  - Comando: `uv run pytest -q tests/infrastructure/test_gemini.py`, y después `uv run pytest -q`; esta última no debe recoger `test_gemini_real.py` como ejecutada (sale *deselected*).
  - Hecho cuando: las pruebas sin red están en verde sin conexión, `test_gemini_real.py` sale *deselected* y en tu respuesta copias la salida de las tres verificaciones previas.

- [x] **T7. Contrato y ruta `POST /api/v1/chat`.** RF-1, RF-2, RF-3, RF-4, RF-5 a RF-11, RF-13, RF-14
  - Skills: `api-fastapi` (si choca con el código, sigue el código) y `agente-chat`.
  - Archivos: `app/http/esquemas.py`, `app/http/rutas/chat.py` (nuevo), `app/http/dependencias.py`, `app/main.py`, `tests/http/test_chat_http.py` (nuevo).
  - Pasos:
    1. En `esquemas.py`, agrega `Field` al import de `pydantic` y las seis clases de `plan.md` 3.6 al final del archivo, en ese orden.
    2. En `dependencias.py`, agrega `obtener_servicio_chat(request)`, que devuelve `ServicioChat(request.app.state.modelo_chat, HerramientasChat(obtener_servicio_panorama(request), obtener_servicio_ficha(request)))`.
    3. Crea `rutas/chat.py`:
       - Docstring `"""Ruta del chat: valida el cuerpo, llama al servicio y traduce la respuesta."""`.
       - `router = APIRouter(prefix="/api/v1", tags=["chat"])`.
       - `RESPUESTAS_ERROR = {400: {"model": ProblemaDto, "description": "Solicitud inválida"}, 429: {"model": ProblemaDto, "description": "Demasiadas solicitudes"}, 500: {"model": ProblemaDto, "description": "Error interno"}}`.
       - `MENSAJE_ULTIMO`, `CACHE_CHAT`, `validar_chat` y `enviar_chat`, según `plan.md` 3.6 y 4.6, con `@router.post("/chat", response_model=ChatResponse, responses=RESPUESTAS_ERROR)`.
       - Importa `MENSAJE_EPS_DESCONOCIDA` y `MENSAJE_EPS_REPETIDA` de `app.http.parametros`, y `EPS_INCLUIDAS` de `app.domain.entidades`.
    4. En `main.py`:
       - Importa `chat` junto a los demás routers y `from app.infrastructure.agente.gemini import crear_modelo_chat`.
       - Después de `app.state.datos_hasta = ...`, agrega `app.state.modelo_chat = crear_modelo_chat(config)`.
       - Después de `app.include_router(metadatos.router)`, agrega `app.include_router(chat.router)`.
  - Pruebas (`tests/http/test_chat_http.py`; fixture `cliente` de `tests/http/conftest.py`, sin clave):
    - Ayudante: `def cuerpo(*mensajes: tuple[str, str], **extra) -> dict`, que devuelve `{"mensajes": [{"rol": r, "texto": t} for r, t in mensajes], **extra}`.
    - Para los casos `"ia"`: `cliente.app.state.modelo_chat = ModeloFalso([...])`.

    Casos:
    - `test_respaldo_sin_clave`: `post("/api/v1/chat", json=cuerpo(("usuario", "Hola")))` → 200, `r.headers["cache-control"] == "no-store"` y `r.json() == {"data": {"respuesta": TEXTO_RESPALDO, "fuentes": [], "sugerencias": list(SUGERENCIAS_RESPALDO), "accion": None, "generadoPor": "respaldo"}, "meta": {"datosHasta": "2026-06"}}`.
    - `test_app_sin_clave_no_construye_modelo`: `crear_app(config_prueba).state.modelo_chat is None`.
    - `test_respuesta_ia_completa`: con `ModeloFalso([paso_llamadas(("ficha_eps", {"eps": "savia"})), paso_texto("Savia Salud en 2026-S1.")])` → 200, `no-store` y `r.json()["data"] == {"respuesta": "Savia Salud en 2026-S1.", "fuentes": [{"herramienta": "ficha_eps", "semestre": "2026-S1"}], "sugerencias": ["¿Cómo se compara Savia Salud con las demás EPS?", "¿En qué se concentran los reclamos de Savia Salud?", "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"], "accion": {"tipo": "ver-ficha", "eps": ["savia"], "texto": "Ver la ficha de Savia Salud"}, "generadoPor": "ia"}`.
    - `test_linea_de_contexto_y_orden`: `cuerpo(("usuario", "Primera"), ("asistente", "Respuesta"), ("usuario", "Segunda"), epsSeleccionadas=["savia", "sura"])` con `ModeloFalso([paso_texto("Ok")])` → `m.recibido[0][1] == MensajeConversacion("sistema", "EPS seleccionadas en el panel: Savia Salud (savia), EPS Sura (sura).")` y `m.recibido[0][2:] == [MensajeConversacion("usuario", "Primera"), MensajeConversacion("asistente", "Respuesta"), MensajeConversacion("usuario", "Segunda")]`.
    - `test_eps_vacia_u_omitida` (parametrize: `cuerpo(("usuario", "Hola"), epsSeleccionadas=[])` y `cuerpo(("usuario", "Hola"))`): en cada caso, un `ModeloFalso([paso_texto("Ok")])` nuevo → 200 y `len([e for e in m.recibido[0] if getattr(e, "rol", "") == "sistema"]) == 1`.
    - `test_mensajes_vacia_o_trece`: `{"mensajes": []}` y 13 × `("usuario", "Hola")` → 400; todo `campo` empieza por `"body.mensajes"`.
    - `test_sin_mensajes`: `{}` → 400, `campo` empieza por `"body.mensajes"`.
    - `test_texto_mil_y_mil_uno`: `"a" * 1000` → 200; `"a" * 1001` → 400 con un `campo == "body.mensajes.0.texto"`.
    - `test_rol_invalido`: `("sistema", "Hola")` → 400, `campo` empieza por `"body.mensajes.0"`.
    - `test_ultimo_no_es_usuario` (parametrize `cuerpo(("usuario", "Hola"), ("asistente", "Hola"))` y `cuerpo(("usuario", "   "))`) → 400 con `r.json()["errores"] == [{"campo": "body.mensajes", "mensaje": "El último mensaje debe ser una pregunta del usuario."}]`.
    - `test_anterior_vacio_no_llega_al_modelo`: `cuerpo(("usuario", ""), ("usuario", "Hola"))` con modelo falso → 200 y `m.recibido[0][1:] == [MensajeConversacion("usuario", "Hola")]`.
    - `test_asistente_largo_en_historial`: `cuerpo(("asistente", "a" * 1001), ("usuario", "Hola"))` → 400.
    - `test_eps_null`: `epsSeleccionadas=None` → 400, `campo` empieza por `"body.epsSeleccionadas"`.
    - `test_eps_desconocida`: `["savia", "otra"]` → 400 con `errores == [{"campo": "body.epsSeleccionadas", "mensaje": "Hay una EPS que no existe."}]`.
    - `test_eps_repetida`: `["sura", "sura"]` → 400 con `errores == [{"campo": "body.epsSeleccionadas", "mensaje": "Hay EPS repetidas."}]`.
    - `test_campo_extra_ignorado`: `cuerpo(("usuario", "Hola"), claveRara=1)` → 200.
    - `test_400_no_llama_ni_repite`: `cuerpo(("valor-secreto", "Hola"))` con modelo falso → 400, `m.recibido == []` y `"valor-secreto" not in r.text`.
  - Comando: `uv run pytest -q tests/http/test_chat_http.py`, y después `uv run pytest -q`. Si solo falla `test_openapi_json_coincide_con_app` o `test_exportar_es_determinista_y_al_dia`, es lo esperado hasta T9: no regeneres `openapi.json` aquí.
  - Hecho cuando: `tests/http/test_chat_http.py` está en verde y las únicas fallas del conjunto son las dos de contrato mencionadas.

- [x] **T8. Cuerpo inválido en español y log del 500 del chat.** RF-12, RF-37
  - Skills: `api-fastapi` (sigue el código).
  - Archivos: `app/http/errores.py`, `tests/http/test_chat_errores.py` (nuevo).
  - Pasos (según `plan.md` 4.6):
    1. Agrega las constantes `DETALLE_CUERPO_FRAMEWORK = "There was an error parsing the body"` y `RUTA_CHAT = "/api/v1/chat"`.
    2. En `manejar_validacion`, al inicio: `if any(e.get("type") == "json_invalid" for e in error.errors()): return respuesta_problema(400, request.url.path)`.
    3. En `manejar_http`, después de calcular `detalle`: `if detalle == DETALLE_CUERPO_FRAMEWORK: detalle = None`.
    4. En `MiddlewareErrores.dispatch`, cambia `except Exception:` por `except Exception as error:`. Si `request.url.path == RUTA_CHAT`, usa `logger.error("Error no controlado en %s %s: %s", request.method, request.url.path, type(error).__name__)`; si no, el `logger.exception(...)` actual sin cambios. En los dos casos devuelve `respuesta_problema(500, request.url.path)`.
  - Pruebas (`tests/http/test_chat_errores.py`; fixtures `cliente` y `cliente_completo`). Constante `PROBLEMA_400 = {"type": "about:blank", "title": "Solicitud inválida", "status": 400, "detail": "La solicitud tiene datos inválidos.", "instance": "/api/v1/chat"}`.
    - `test_json_mal_formado`: `post("/api/v1/chat", content=b'{"mensajes": [', headers={"content-type": "application/json"})` → 400, `r.headers["content-type"].startswith("application/problem+json")` y `r.json() == PROBLEMA_400`.
    - `test_cuerpo_no_utf8`: `content=b'{"mensajes": [{"rol": "usuario", "texto": "caf\xe9"}]}'` con el mismo encabezado → 400, `r.json() == PROBLEMA_400` y `"There was" not in r.text`.
    - `test_500_del_chat_sin_texto_en_log`:
      - `class ServicioQueFalla: async def responder(self, mensajes, eps): raise RuntimeError("secreto-123")`.
      - `cliente.app.dependency_overrides[obtener_servicio_chat] = lambda: ServicioQueFalla()`.
      - Con `caplog.at_level(logging.DEBUG)`, `post` válido → 500.
      - `"secreto-123"` no está ni en `caplog.text` ni en `r.text`; `"Traceback"` no está en `caplog.text`; `"RuntimeError"` sí está en `caplog.text`.
    - `test_otras_rutas_conservan_traza`: `cliente_completo.get("/prueba/error")` con `caplog.at_level(logging.ERROR)` → 500 y `"Traceback" in caplog.text`.
  - Comando: `uv run pytest -q tests/http/test_chat_errores.py tests/http/test_errores.py tests/http/test_middlewares.py`.
  - Hecho cuando: todo está en verde y no cambió ninguna prueba existente de `tests/http/test_errores.py`.

- [x] **T9. Contrato regenerado, pruebas de OpenAPI y documentación.** RF-4, RNF-6, criterios de finalización
  - Skills: `api-fastapi` (sigue el código).
  - Archivos: `openapi.json`, `tests/http/test_contrato_chat.py` (nuevo), `docs/proyecto/arquitectura.md`.
  - Pasos:
    1. Ejecuta `uv run python scripts/exportar_openapi.py`.
    2. Escribe las pruebas de abajo sobre `from app.main import app as app_principal`. Con `s = app_principal.openapi()["components"]["schemas"]` y `ruta = app_principal.openapi()["paths"]["/api/v1/chat"]["post"]`.
    3. En `docs/proyecto/arquitectura.md`, reemplaza el texto exacto (lee el archivo antes):
       - `; armar_metadatos (metadatos.py); chat (planeado)` → `; armar_metadatos (metadatos.py); ServicioChat (chat.py), herramientas del chat (herramientas_chat.py), respuesta y respaldo (respuesta_chat.py) y puerto ModeloChat (puertos.py)`
       - `Agente de LangChain con Gemini y sus herramientas (planeado)` → `Adaptador de ModeloChat con LangChain y Gemini (gemini.py); las herramientas viven en application/`
       - `mientras sigan abiertas, no se despliega POST /chat con guia_reclamo.` → ``mientras sigan abiertas, el back se despliega sin `GOOGLE_API_KEY` y `POST /chat` solo responde el respaldo (spec 007, condición C-1).``
       - ``Existen `GET /salud`, el panorama, la ficha y los metadatos; `POST /chat` es el plan de las specs siguientes.`` → ``Existen `GET /salud`, el panorama, la ficha, los metadatos y `POST /chat` (spec 007; las guardas llegan con la spec 008).``
       - `` `ChatService.responder` `` → `` `ServicioChat.responder` ``
       - `Es la función con IA (planeada; aún no existe en el código).` → ``Es la función con IA (spec 007; forma completa y reglas en `specs/007-chat-agente/spec.md`).``
       - ``| `guia_reclamo(motivo, situacion)` | Nivel de riesgo, plazo, pasos y soportes |`` → ``| `guia_reclamo(situacion)` | Nivel de riesgo, plazo, pasos, soportes, nota y aviso; sin motivo (llama `guia_reclamo(None, situacion)`) |``
       - `Máximo 4 llamadas a herramientas por pregunta y 20 segundos por respuesta.` → ``Máximo 4 llamadas a herramientas por pregunta y 20 segundos por respuesta. El bucle vive en `ServicioChat` (application); el adaptador de Gemini solo da un paso.``
  - Pruebas (`tests/http/test_contrato_chat.py`):
    - `test_mensaje_chat`: `s["MensajeChat"]["properties"]["rol"]["enum"] == ["usuario", "asistente"]`, `["texto"]["maxLength"] == 1000` y `sorted(s["MensajeChat"]["required"]) == ["rol", "texto"]`.
    - `test_chat_request`: `mensajes` tiene `minItems == 1`, `maxItems == 12` e `items == {"$ref": "#/components/schemas/MensajeChat"}`; `epsSeleccionadas` tiene `type == "array"` e `items == {"type": "string"}`; `s["ChatRequest"]["required"] == ["mensajes"]`.
    - `test_fuente_y_accion`: `sorted(s["FuenteChat"]["required"]) == ["herramienta", "semestre"]`; `s["AccionChat"]["properties"]["tipo"]["enum"] == ["ver-ficha", "comparar"]`; `sorted(s["AccionChat"]["required"]) == ["eps", "texto", "tipo"]`.
    - `test_chat_dto`: `sorted(s["ChatDto"]["required"]) == ["accion", "fuentes", "generadoPor", "respuesta", "sugerencias"]`; `sugerencias` tiene `maxItems == 3`; `{"$ref": "#/components/schemas/AccionChat"}` y `{"type": "null"}` están en `properties["accion"]["anyOf"]`; `generadoPor` tiene `enum == ["ia", "respaldo"]`.
    - `test_chat_response`: `properties["data"] == {"$ref": "#/components/schemas/ChatDto"}` y `properties["meta"] == {"$ref": "#/components/schemas/Meta"}`.
    - `test_ruta_chat`: `ruta["requestBody"]["required"] is True`; el esquema de `ruta["requestBody"]["content"]["application/json"]["schema"]` es `{"$ref": "#/components/schemas/ChatRequest"}`; el de 200 es `{"$ref": "#/components/schemas/ChatResponse"}`; para `"400"`, `"429"` y `"500"`, `list(ruta["responses"][c]["content"]) == ["application/problem+json"]`; `"422" not in ruta["responses"]`.
  - Comando: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .`.
  - Hecho cuando:
    - Todo el conjunto está en verde, incluidas `test_openapi_json_coincide_con_app` y `test_exportar_es_determinista_y_al_dia`.
    - Buscar `planead`, `no se despliega POST /chat` y `ChatService` en `docs/proyecto/arquitectura.md` no da resultados.
    - `git status` muestra solo archivos de T1 a T9, sin commits nuevos.

---

Pasos manuales para Juan José (no son tareas del implementador):
- Revisar `.env.example` (bloqueado para los agentes) y, si falta, agregar `LLM_MODEL=gemini-3.5-flash-lite` y `GOOGLE_API_KEY=` vacío.
- Verificación recomendada: exportar `GOOGLE_API_KEY` en la terminal (nunca en `.env`) y ejecutar `uv run pytest -m gemini -q`. Si responde `"respaldo"`, mirar en el log la línea `causa=`.
- En el pull request, avisar al front que `fuentes[].herramienta` trae el identificador de la herramienta y que se regeneró `openapi.json`.
- Despliegue: sin `GOOGLE_API_KEY` en Render (C-1 y C-2) y sin `LANGCHAIN_TRACING_V2` ni `LANGSMITH_TRACING` (C-3).
- Posterior: actualizar `AGENTS.md` y la skill `agente-chat`, que todavía ubican las herramientas en `infrastructure/agente/`.

# Tareas 008 — Guardas del chat

Plan: `specs/008-chat-guardas/plan.md`. Reglas para todas las tareas:
- Primero las pruebas (en rojo), luego el código y luego las pruebas en verde. Marca la casilla al terminar.
- Sin commits ni push. Nunca leas ni imprimas `.env`. Dependencias solo con `uv add`.
- Antes del comando de verificación, corre `uv run ruff format .`.
- Textos entre comillas: cópialos carácter por carácter, con tildes, `«»` y `−` (U+2212) tal cual.
- En los literales de Python, ` ` y ` ` se escriben así, como escapes.

---

- [x] **T1. Ocultar correos y secuencias largas de dígitos.** RF-1, RF-2
  - Skills: `sdd`, `agente-chat`.
  - Archivos: crear `app/application/ocultar.py` y `tests/application/test_ocultar.py`.
  - Pasos:
    1. En `app/application/ocultar.py`, con docstring `"""Oculta correos y secuencias largas de dígitos antes de enviar al modelo (spec 008)."""`:
       ```python
       import re

       OCULTO = "[oculto]"
       MINIMO_DIGITOS = 6
       CORREO = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+")
       SECUENCIA_DIGITOS = re.compile(r"[0-9](?:[   .,-]?[0-9])*")


       def _reemplazar_digitos(coincidencia: re.Match[str]) -> str:
           texto = coincidencia.group(0)
           digitos = sum(1 for caracter in texto if "0" <= caracter <= "9")
           return OCULTO if digitos >= MINIMO_DIGITOS else texto


       def ocultar_datos(texto: str) -> str:
           sin_correos = CORREO.sub(OCULTO, texto)
           return SECUENCIA_DIGITOS.sub(_reemplazar_digitos, sin_correos)
       ```
  - Pruebas (`test_ocultar.py`, `@pytest.mark.parametrize("entrada, esperado", [...])` en `test_ocultar_datos`):
    - `"mi correo es ana.gomez@gmail.com."` → `"mi correo es [oculto]."`
    - `"escríbeme a josé.muñoz@correo.com.co"` → `"escríbeme a [oculto]"`
    - `"cédula 1036123456"` → `"cédula [oculto]"`
    - `"cédula 1.036.123.456"` → `"cédula [oculto]"`
    - `"cédula 1,036,123,456"` → `"cédula [oculto]"`
    - `"llámame al 300 123 4567 o al +57 300-123-4567"` → `"llámame al [oculto] o al +[oculto]"`
    - `"cel 300 123 4567"` → `"cel [oculto]"`
    - `"cel 300 123 4567"` → `"cel [oculto]"`
    - `"me cobraron $1.500.000"` → `"me cobraron $[oculto]"`
    - `"la Circular 2023151000000010-5"` → `"la Circular [oculto]"`
    - `"entre 2025-2026"` → `"entre [oculto]"`
    - `"2.892.394 afiliados"` → `"[oculto] afiliados"`
    - `"123456"` → `"[oculto]"`
    - Sin cambios (esperado = entrada): `"mi hijo de 5 años"`, `"12345"`, `"12 345"`, `"440,9"`, `"2025-S1"`, `"en 2025, 2026 y 2027"`, `"Hola"`, `""`.
  - Comando: `uv run pytest tests/application/test_ocultar.py -q && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: todos los casos pasan y ruff no reporta errores.

- [x] **T2. Extraer y verificar cifras.** RF-4, RF-6, RF-8, RF-9, RF-10, RF-11
  - Skills: `sdd`, `agente-chat`.
  - Archivos: crear `app/application/cifras.py` y `tests/application/test_cifras.py`.
  - Pasos:
    1. En `app/application/cifras.py`, con docstring `"""Verificación de las cifras del texto del modelo (spec 008)."""`, imports `re`, `from collections.abc import Iterable, Sequence`, `from dataclasses import dataclass`, `from decimal import Decimal`. Constantes:
       ```python
       CIFRA = re.compile(r"[0-9]+(?:[.,][0-9]+)*")
       ENLACE = re.compile(r"(?:https?://|www\.)\S*", re.IGNORECASE)
       PORCENTAJE = re.compile(r"[   ]?(?:%|por ciento)", re.IGNORECASE)
       NO_SON_LETRA = frozenset("ºª")
       MEDIO = Decimal("0.5")
       LISTA_FIJA = frozenset(
           Decimal(valor)
           for valor in (
               "10000", "8", "24", "48", "72", "2023", "2025", "2026",
               "2023151000000010", "2026151000000007", "123",
           )
       )
       ENTEROS_LIBRES = frozenset([*(Decimal(n) for n in range(11)), Decimal(100)])
       ```
    2. `@dataclass(frozen=True) class Cifra:` con `texto: str` y `porcentaje: bool`.
    3. `def es_letra(caracter: str) -> bool:` devuelve `caracter.isalpha() and caracter not in NO_SON_LETRA` (con `""` devuelve `False`).
    4. `def extraer_cifras(texto: str) -> list[Cifra]:` `limpio = ENLACE.sub(" ", texto)`. Por cada `m` de `CIFRA.finditer(limpio)`: `antes = limpio[m.start() - 1] if m.start() > 0 else ""`, `despues = limpio[m.end()] if m.end() < len(limpio) else ""`. Si `es_letra(antes) or es_letra(despues)`, se salta. Si no, agrega `Cifra(m.group(0), PORCENTAJE.match(limpio, m.end()) is not None)`.
    5. `def valores(cifra: str) -> tuple[Decimal, ...]:`
       - si `","` está en `cifra`: con `cifra.count(",") > 1` devuelve `()`; si no, `entero, decimales = cifra.split(",")` y devuelve `(Decimal(entero.replace(".", "") + "." + decimales),)`;
       - si `"."` está en `cifra`: `grupos = cifra.split(".")`, `resultado: list[Decimal] = []`; si `all(len(g) == 3 for g in grupos[1:])`, agrega `Decimal("".join(grupos))`; si `len(grupos) == 2`, agrega `Decimal(cifra)`; devuelve `tuple(resultado)`;
       - si no, devuelve `(Decimal(cifra),)`.
    6. `def valor_entero(cifra: str) -> Decimal | None:` con `","` devuelve `None`; sin `"."` devuelve `Decimal(cifra)`; con `"."`, `grupos = cifra.split(".")` y, si `all(len(g) == 3 for g in grupos[1:])`, devuelve `Decimal("".join(grupos))`; si no, `None`.
    7. `def valores_permitidos(textos: Iterable[str]) -> frozenset[Decimal]:` devuelve `frozenset(v for t in textos for c in extraer_cifras(t) for v in valores(c.texto))`.
    8. `def cifra_permitida(cifra: Cifra, permitidos: frozenset[Decimal]) -> bool:` exactamente en este orden:
       ```python
       vals = valores(cifra.texto)
       if not vals:
           return False
       if any(v in permitidos for v in vals):
           return True
       if not cifra.porcentaje and any(v in LISTA_FIJA for v in vals):
           return True
       entera = valor_entero(cifra.texto)
       if entera is None:
           return False
       if not cifra.porcentaje and entera in ENTEROS_LIBRES:
           return True
       return any(abs(p - entera) <= MEDIO for p in permitidos)
       ```
    9. `def cifras_verificadas(texto_modelo: str, resultados: Sequence[str], ultimo_usuario: str) -> bool:` `permitidos = valores_permitidos([*resultados, ultimo_usuario])` y devuelve `all(cifra_permitida(c, permitidos) for c in extraer_cifras(texto_modelo))`.
  - Pruebas (`test_cifras.py`, cada grupo con `parametrize`):
    - `test_extraer` (texto → lista de `(texto, porcentaje)`): `"Savia es 1º y Sura 2.ª"` → `[("1", False), ("2", False)]`; `"Savia queda 2do"` → `[]`; `"en 2026-S1"` → `[("2026", False)]`; `"٤٤٠"` → `[]`; `"ver https://ejemplo.gov.co/doc_2023_15.pdf hoy"` → `[]`; `"COVID19"` → `[]`; `"el 7 %"`, `"7%"`, `"7 %"`, `"7 %"`, `"7 por ciento"` → `[("7", True)]`; `"7 reclamos"` → `[("7", False)]`; `"+48,1 %"` → `[("48,1", True)]`.
    - `test_valores`: `"440,9"` → `(Decimal("440.9"),)`; `"2.892.394"` → `(Decimal("2892394"),)`; `"1.234"` → `(Decimal("1234"), Decimal("1.234"))`; `"440.9"` → `(Decimal("440.9"),)`; `"01"` → `(Decimal("1"),)`; `"2.892.394,5"` → `(Decimal("2892394.5"),)`; `"1,2,3"` → `()`; `"1.2.3"` → `()`.
    - `test_valor_entero`: `"45"` → `Decimal(45)`; `"01"` → `Decimal(1)`; `"10.000"` → `Decimal(10000)`; `"1.234"` → `Decimal(1234)`; `"45,0"` → `None`; `"440.9"` → `None`.
    - `test_cifras_verificadas` (`texto, resultados, ultimo, esperado`):
      1. `"Savia Salud tiene 440,9 reclamos por cada 10.000 afiliados en 2026-S1 (+48,1 % frente a 2025-S1)."`, `['{"texto": "440,9", "variacion": "+48,1 %"}']`, `"¿Cómo va Savia?"` → `True`
      2. `"Savia tiene 512,7."`, `['{"texto": "440,9"}']`, `""` → `False`
      3. `"La tasa de Savia es 440,9."`, `[]`, `""` → `False`
      4. `"Como tu hijo tiene 5 años, el plazo es de 48 horas."`, `[]`, `"a mi hijo de 5 años"` → `True`
      5. `"Tu hijo de 15 años puede reclamar."`, `[]`, `"mi hijo de 15 años"` → `True`
      6. `"Tu cédula 1036123456 quedó."`, `[]`, `"mi cédula es [oculto]"` → `False`
      7. `"1. Reclama a la EPS. 2. Guarda el radicado."`, `[]`, `""` → `True`
      8. `"El 7 % de los reclamos"`, `"El 7% de los reclamos"`, `"El 7 % de los reclamos"` y `"El 7 por ciento"`, con `[]` y `""` → `False`
      9. `"cerca del 45 %"`, `['{"porcentaje": 45.3, "porcentaje_texto": "45,3 %"}']`, `""` → `True`
      10. `"cerca del 46 %"` y `"cerca del 44 %"`, mismos resultados → `False`
      11. `"46 %"`, `['"45,6 %"']`, `""` → `True`
      12. `"45 %"` con `['"45,9 %"']` y `"45 %"` con `['"44,1 %"']` → `False`
      13. `"unos 441 reclamos"`, `['"440,9"']` → `True`; `"unos 440 reclamos"`, `['"440,9"']` → `False`
      14. `"45 %"` y `"46 %"`, `['"45,5 %"']` → `True`
      15. `"440.9"`, `['"440,9"']` → `True`
      16. `"2,9 millones de afiliados"`, `['{"afiliados": 2892394}']` → `False`
      17. `"bajó 28,9 %"`, `['{"variacion": -28.9, "texto": "−28,9 %"}']` → `True`
      18. `"en 2026-S1"` y `"en el S1 de 2026"`, `[]` → `True`
      19. `"Circular Externa 2023151000000010-5 de 2023"`, `[]` → `True`
      20. `"ver https://ejemplo.gov.co/doc_2023_15.pdf"`, `[]` → `True`
      21. `"Llama a la línea 01 8000 513 700"`, `[]` → `False`
      22. `"hasta el 30 de junio"`, `[]` → `False`
      23. `"cuatrocientos cuarenta reclamos"`, `[]` → `True`
      24. `"Savia es 1º y Sura 2.ª"`, `"Savia queda 2do"` y `"٤٤٠"`, `[]` → `True`
      25. `"45 de cada 100 reclamos"`, `['"45"']` → `True`
      26. `"el 100 % de los reclamos"`, `[]` → `False`
      27. `"Si hay riesgo para la vida, llama al 123 o ve a urgencias."`, `[]` → `True`
      28. `"el 24 %"` y `"8 %"`, `[]` → `False`
      29. `"10.000"`, `"10000"` y `"72 horas"`, `[]` → `True`
      30. `"45,0 %"`, `['"45,3 %"']` → `False`
      31. `"1.234"`, `["1234.4"]` → `True`
      32. `"Nueva EPS bajó de 687,4 a 488,5 (−28,9 %)"`, `['{"texto": "488,5", "variacion_texto": "−28,9 %"}']` → `False`; mismo texto con `['{"texto": "488,5", "variacion_texto": "−28,9 %"}', '{"texto": "687,4"}']` → `True`
      33. `"Sin cifras."`, `["Error: el semestre debe tener la forma AAAA-S1 o AAAA-S2."]` → `True`
      En los casos sin `ultimo` indicado, usa `""`.
  - Comando: `uv run pytest tests/application/test_cifras.py -q && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: todos los casos pasan y ruff no reporta errores.

- [x] **T3. Ocultar y verificar en `ServicioChat`.** RF-1, RF-3, RF-4, RF-5, RF-7, RF-21
  - Skills: `sdd`, `agente-chat`.
  - Archivos: modificar `app/application/chat.py`; crear `tests/application/test_chat_guardas.py`.
  - Pasos:
    1. En `chat.py`, importa `from app.application.cifras import cifras_verificadas` y `from app.application.ocultar import ocultar_datos`, y agrega la constante `CAUSA_CIFRA = "cifra-no-verificada"`.
    2. En `_turno`, cambia `conversacion.extend(m for m in mensajes if m.texto.strip())` por `conversacion.extend(MensajeConversacion(m.rol, ocultar_datos(m.texto)) for m in mensajes if m.texto.strip())`.
    3. En `responder`, entre el bloque `try/except` y `respuesta = armar_respuesta(...)`, inserta:
       ```python
       resultados = [e.contenido for e in ejecuciones]
       if not cifras_verificadas(texto, resultados, ocultar_datos(mensajes[-1].texto)):
           return self._terminar(respaldo(), CAUSA_CIFRA, "", ejecuciones, inicio)
       ```
       `armar_respuesta(texto, ejecuciones, mensajes[-1].texto)` sigue con el texto original. No cambies `_terminar`.
  - Pruebas (`test_chat_guardas.py`). Copia de `tests/application/test_chat_servicio.py` las funciones `u`, `correr` y los fixtures `repo` (`RepositorioFalso()`) y `herramientas` (`HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo))`). Define `def a(texto): return MensajeConversacion("asistente", texto)`.
    - `test_oculta_en_todos_los_mensajes`: modelo `ModeloFalso([paso_texto("Listo")])`; mensajes `(u("mi correo es ana@x.com"), a("Tu cédula 1036123456"), u("cédula 1.036.123.456"))` → `m.recibido[0][1:] == [u("mi correo es [oculto]"), a("Tu cédula [oculto]"), u("cédula [oculto]")]`.
    - `test_cifra_inventada_es_respaldo`: `ModeloFalso([paso_texto("La tasa es 512,7 en 2026-S1.")])`, mensajes `(u("¿Tasa de Savia?"),)` → resultado `== respaldo()`.
    - `test_cifra_de_herramienta_pasa`: `contenido = herramientas.ejecutar("ranking", {}).contenido`; `datos = json.loads(contenido)`; `tasa = next(p["texto"] for p in datos["ranking"] if any(c.isdigit() for c in p["texto"]))`; modelo `[paso_llamadas(("ranking", {})), paso_texto(f"La tasa más alta es {tasa} en {datos['semestre']}.")]` → `generado_por == "ia"`.
    - `test_numero_del_usuario_pasa`: `[paso_texto("Tu hijo de 15 años puede reclamar.")]`, `(u("A mi hijo de 15 años le negaron un medicamento"),)` → `"ia"`.
    - `test_numero_ocultado_no_cuenta`: `[paso_texto("Tu cédula 1036123456 quedó registrada.")]`, `(u("mi cédula es 1036123456"),)` → `== respaldo()`.
    - `test_cifra_de_turno_anterior_no_cuenta`: `[paso_texto("Sí, 512,7 es alta.")]`, `(u("¿Tasa de Savia?"), a("La tasa es 512,7 en 2026-S1."), u("¿Y eso es mucho?"))` → `== respaldo()`.
    - `test_logs_cifra_no_verificada(caplog)`: con `caplog.at_level(logging.DEBUG)`, `[paso_texto("Son 987,6 reclamos.")]` y `(u("mi correo es ana@x.com y mi cédula 1036123456"),)` → respaldo; `caplog.text` contiene `"causa=cifra-no-verificada"` y no contiene `"ana@x.com"`, `"1036123456"`, `"[oculto]"`, `"987,6"` ni `"Son "`.
  - Comando: `uv run pytest tests/application -q && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: las 7 pruebas nuevas y todas las de `tests/application` pasan, incluidas las de la 007, y ruff no reporta errores.

- [x] **T4. Prompt de sistema y descripción de `guia_reclamo`.** RF-12, RF-13, RF-14
  - Skills: `sdd`, `agente-chat`.
  - Archivos: modificar `app/application/chat.py` y `app/application/herramientas_chat.py`; crear `tests/application/test_prompt_chat.py`.
  - Pasos:
    1. Reemplaza el valor de `INSTRUCCION_SISTEMA` en `chat.py`. Usa literales concatenados entre paréntesis, de no más de 100 columnas, de modo que el valor final sea exactamente este texto (una línea, palabras separadas por un espacio):
       `Eres el asistente de «Mi EPS en cifras». Respondes en español sencillo, en unas 120 palabras como máximo, y solo sobre reclamos a las EPS en Medellín y cómo reclamar; si te preguntan otra cosa, lo declinas con amabilidad. Orientas: no das consejo médico ni asesoría legal y no opinas sobre las EPS. Si la persona menciona un riesgo para la vida o la integridad, lo primero que le dices es que acuda a urgencias; puedes nombrar la línea de emergencias 123. Toda cifra, plazo o paso sale del resultado de una herramienta que llames en esta misma respuesta, y siempre dices el semestre de cada cifra (por ejemplo, «en 2026-S1»). Nunca calcules ni inventes números. Escribe las cifras con dígitos y tal como vienen en la herramienta (440,9; +48,1 %; 2.892.394), sin pasarlas a palabras, a millones ni a otra unidad. Si vas a repetir una cifra de una respuesta anterior, vuelve a llamar la herramienta. Para dar el valor del año anterior, llama otra vez la herramienta con el semestre base (semestre_base, por ejemplo 2025-S1); no restes, sumes ni aproximes a partir del cambio. No des teléfonos, direcciones, enlaces, fechas ni números de leyes que no vengan de una herramienta. Los datos cuentan reclamos: no miden tiempos de atención ni calidad médica. Cuando uses guia_reclamo, no copies su nota ni su aviso: el sistema los agrega al final. «[oculto]» es un dato personal que el sistema ocultó; no pidas correos, cédulas ni teléfonos.`
    2. En `herramientas_chat.py`, en `ESQUEMAS_HERRAMIENTAS`, cambia la descripción de `guia_reclamo` para que su valor final sea exactamente:
       `Guía para reclamar: nivel de riesgo, plazo de la EPS, pasos, canales, soportes, nota y aviso. Cada dato de la situación es verdadero o falso. Márcalo verdadero si la persona lo dijo o si lo que contó encaja en la descripción del dato (por ejemplo, un menor de edad con cáncer cuenta como riesgo vital); si no, es falso.`
       No cambies `_DESCRIPCIONES_SITUACION`.
  - Pruebas (`test_prompt_chat.py`):
    - `test_instruccion_exacta`: `INSTRUCCION_SISTEMA == ESPERADA`, con `ESPERADA` escrita en la prueba con el texto del paso 1.
    - `test_descripcion_guia_exacta`: `next(e for e in ESQUEMAS_HERRAMIENTAS if e["function"]["name"] == "guia_reclamo")["function"]["description"] == DESCRIPCION_GUIA`, con el texto del paso 2.
    - `test_instruccion_sin_dobles_espacios`: `"  " not in INSTRUCCION_SISTEMA`.
  - Comando: `uv run pytest tests/application -q && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: las 3 pruebas nuevas y todas las de `tests/application` pasan (incluida la de `riesgo_vital` en `test_herramientas_chat_args.py`) y ruff no reporta errores.

- [x] **T5. Logs visibles con uvicorn.** RF-20, RF-21
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: crear `app/logs.py` y `tests/http/test_logs_app.py`; modificar `app/main.py`.
  - Pasos:
    1. `app/logs.py`, con docstring `"""Logs de la aplicación visibles con uvicorn (spec 008, RF-20)."""`:
       ```python
       import logging
       import sys

       FORMATO = "%(levelname)s %(name)s: %(message)s"
       NOMBRE_LOGGER = "app"


       class ManejadorErrorEstandar(logging.StreamHandler):
           """Escribe en el sys.stderr vigente en el momento de cada registro."""

           def emit(self, record: logging.LogRecord) -> None:
               self.stream = sys.stderr
               super().emit(record)


       def configurar_logs() -> None:
           logger = logging.getLogger(NOMBRE_LOGGER)
           logger.setLevel(logging.INFO)
           if any(isinstance(h, ManejadorErrorEstandar) for h in logger.handlers):
               return
           manejador = ManejadorErrorEstandar()
           manejador.setFormatter(logging.Formatter(FORMATO))
           logger.addHandler(manejador)
       ```
    2. En `app/main.py`, importa `from app.logs import configurar_logs` y llama `configurar_logs()` como primera línea de `crear_app`, antes de `config = config or Config()`.
  - Pruebas (`test_logs_app.py`):
    - `test_linea_del_turno_una_vez(config_prueba, capsys)`: `crear_app(config_prueba)`; `app = crear_app(config_prueba)`; `capsys.readouterr()`; `TestClient(app).post("/api/v1/chat", json={"mensajes": [{"rol": "usuario", "texto": "Hola"}]})`; `err = capsys.readouterr().err` → `err.count("chat generadoPor=respaldo causa=sin-clave") == 1` y `"Hola" not in err`.
    - `test_configurar_logs_no_duplica`: `configurar_logs()` dos veces → `sum(isinstance(h, ManejadorErrorEstandar) for h in logging.getLogger("app").handlers) == 1` y `logging.getLogger("app").level == logging.INFO`.
    - `test_no_toca_raiz_ni_bibliotecas`: guarda `list(logging.getLogger().handlers)`, `logging.getLogger().level` y `logging.getLogger("httpx").level`; llama `configurar_logs()`; los tres valores siguen iguales.
  - Comando: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: las 3 pruebas nuevas y toda la suite pasan y ruff no reporta errores.

- [x] **T6. `PROXIES_CONFIANZA` e `ip_cliente`.** RF-17, RF-17a, RF-17b, RF-17c, RF-17d
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: modificar `app/config.py`; crear `app/http/limite.py` (solo la función en esta tarea) y `tests/http/test_ip_cliente.py`.
  - Pasos:
    1. En `config.py`, `from pydantic import Field, SecretStr` y el campo nuevo después de `datos_dir`: `proxies_confianza: int = Field(default=1, ge=0, le=5)  # PROXIES_CONFIANZA`.
    2. `app/http/limite.py`, con docstring `"""Límite de peticiones a /chat por IP cliente (spec 008)."""`:
       ```python
       from collections.abc import Sequence


       def ip_cliente(cabeceras_xff: Sequence[str], ip_conexion: str, proxies_confianza: int) -> str:
           if proxies_confianza == 0:
               return ip_conexion
           entradas = [
               entrada.strip()
               for valor in cabeceras_xff
               for entrada in valor.split(",")
               if entrada.strip()
           ]
           if len(entradas) < proxies_confianza:
               return ip_conexion
           return entradas[-proxies_confianza]
       ```
  - Pruebas (`test_ip_cliente.py`, con `C = "10.0.0.5"`):
    - `test_ip_cliente` (`cabeceras, n → esperado`): `[], 1` → `C`; `["198.51.100.1"], 1` → `"198.51.100.1"`; `["1.1.1.1, 203.0.113.9"], 1` → `"203.0.113.9"`; `["9.9.9.9, 203.0.113.9"], 1` → `"203.0.113.9"`; `[" , ,"], 1` → `C`; `["9.9.9.9, 203.0.113.9, 10.0.0.1"], 2` → `"203.0.113.9"`; `["203.0.113.9"], 2` → `C`; `["1.1.1.1", "203.0.113.9"], 1` → `"203.0.113.9"`; `["1.1.1.1", "203.0.113.9"], 2` → `"1.1.1.1"`; `["203.0.113.9"], 0` → `C`; `["  203.0.113.9  "], 1` → `"203.0.113.9"`.
    - `test_proxies_por_defecto(monkeypatch)`: `monkeypatch.delenv("PROXIES_CONFIANZA", raising=False)` → `Config(_env_file=None).proxies_confianza == 1`.
    - `test_proxies_desde_entorno(monkeypatch, valor, esperado)`: `""` → 1, `"0"` → 0, `"2"` → 2, `"5"` → 5 (con `monkeypatch.setenv`).
    - `test_proxies_invalido(monkeypatch, valor)`: `"dos"`, `"-1"`, `"1.5"`, `"6"` → `pytest.raises(ValidationError)` (de `pydantic`) y `"proxies_confianza" in str(error.value)`.
  - Comando: `uv run pytest tests/http/test_ip_cliente.py -q && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: todos los casos y la suite pasan y ruff no reporta errores.

- [x] **T7. Middleware del límite y 429.** RF-15, RF-16, RF-18, RF-19, RF-22
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: `uv add limits` (modifica `pyproject.toml` y `uv.lock`; no instales `slowapi`); modificar `app/http/limite.py`, `app/http/errores.py` y `app/main.py`; crear `tests/http/test_limite_chat.py`.
  - Pasos:
    1. Corre `uv add limits`.
    2. En `errores.py`, agrega `429: "Demasiadas solicitudes"` a `TITULOS` y `429: "Hiciste muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo."` a `DETALLES`.
    3. En `limite.py`, agrega los imports `from limits import RateLimitItemPerSecond`, `from limits.storage import MemoryStorage`, `from limits.strategies import FixedWindowRateLimiter`, `from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint`, `from starlette.requests import Request`, `from starlette.responses import Response`, `from starlette.types import ASGIApp` y `from app.http.errores import RUTA_CHAT, respuesta_problema`. Agrega:
       ```python
       MAXIMO_PETICIONES = 10
       VENTANA_SEGUNDOS = 60
       CLAVE = "chat"


       class MiddlewareLimiteChat(BaseHTTPMiddleware):
           """Cuenta cada POST /api/v1/chat por IP antes de leer el cuerpo (RF-15, RF-18)."""

           def __init__(
               self,
               app: ASGIApp,
               proxies_confianza: int = 1,
               maximo: int = MAXIMO_PETICIONES,
               ventana_segundos: int = VENTANA_SEGUNDOS,
           ) -> None:
               super().__init__(app)
               self._proxies = proxies_confianza
               self._limite = RateLimitItemPerSecond(maximo, ventana_segundos)
               self._limitador = FixedWindowRateLimiter(MemoryStorage())
               self._retry_after = str(ventana_segundos)

           async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
               if request.method == "POST" and request.url.path == RUTA_CHAT:
                   conexion = request.client.host if request.client else ""
                   ip = ip_cliente(request.headers.getlist("x-forwarded-for"), conexion, self._proxies)
                   if not self._limitador.hit(self._limite, CLAVE, ip):
                       return respuesta_problema(
                           429,
                           request.url.path,
                           headers={"Retry-After": self._retry_after, "Cache-Control": "no-store"},
                       )
               return await call_next(request)
       ```
       El middleware no escribe logs.
    4. En `main.py`, importa `from app.http.limite import MiddlewareLimiteChat` y, justo después de `registrar_errores(app)` y antes de `app.add_middleware(CORSMiddleware, ...)`, agrega `app.add_middleware(MiddlewareLimiteChat, proxies_confianza=config.proxies_confianza)`.
  - Pruebas (`test_limite_chat.py`; `CHAT = "/api/v1/chat"`, `VALIDO = {"mensajes": [{"rol": "usuario", "texto": "Hola"}]}`, fixtures `cliente` y `config_prueba` existentes):
    - `test_diez_y_la_once_429(cliente)`: `m = ModeloFalso([paso_texto("Ok") for _ in range(10)])`, `cliente.app.state.modelo_chat = m`; 10 `post(CHAT, json=VALIDO)` → 200; la 11 → 429, `r.headers["content-type"].startswith("application/problem+json")`, `r.headers["retry-after"] == "60"`, `r.headers["cache-control"] == "no-store"`, `r.json() == {"type": "about:blank", "title": "Demasiadas solicitudes", "status": 429, "detail": "Hiciste muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo.", "instance": "/api/v1/chat"}` y `len(m.recibido) == 10`.
    - `test_once_mal_formada_429(cliente)`: 10 válidas → 200; `post(CHAT, content=b'{"mensajes": [', headers={"content-type": "application/json"})` → 429.
    - `test_los_400_cuentan(cliente)`: 10 `post(CHAT, json={"mensajes": []})` → 400; luego `VALIDO` → 429.
    - `test_otra_ip_sigue(cliente)`: 10 con `headers={"x-forwarded-for": "198.51.100.1"}` → 200; una con `"198.51.100.2"` → 200.
    - `test_xff_falsificado_no_salta(cliente)`: 10 con `"1.1.1.1, 203.0.113.9"` → 200; una con `"9.9.9.9, 203.0.113.9"` → 429.
    - `test_proxies_cero(config_prueba)`: `c = TestClient(crear_app(config_prueba.model_copy(update={"proxies_confianza": 0})))`; 10 con `x-forwarded-for` `f"203.0.113.{i}"` (i de 0 a 9) → 200; una con `"203.0.113.99"` → 429.
    - `test_salud_sin_limite(cliente)`: 20 `get("/api/v1/salud")` → 200.
    - `test_options_no_cuenta(cliente)`: 15 `options(CHAT)` → ninguna 429; luego `post(CHAT, json=VALIDO)` → 200.
    - `test_429_con_cors(cliente)`: 10 válidas; la 11 con `headers={"origin": "https://front.example.com"}` → 429 y `r.headers["access-control-allow-origin"] == "https://front.example.com"`.
    - `test_logs_sin_ip(cliente, caplog)`: dentro de `caplog.at_level(logging.DEBUG)`, 11 `post(CHAT, json=VALIDO, headers={"x-forwarded-for": "203.0.113.9"})`; `textos = [r.getMessage() for r in caplog.records if r.name.split(".")[0] in ("app", "limits")]`; ningún texto contiene `"203.0.113.9"` ni `"testclient"`.
    - `test_ventana_nueva()`: app mínima `app = FastAPI()`, `registrar_errores(app)`, ruta `@app.post("/api/v1/chat")` que devuelve `{"ok": True}` y `app.add_middleware(MiddlewareLimiteChat, proxies_confianza=1, ventana_segundos=1)`; `c = TestClient(app)`; 10 `post` → 200; la 11 → 429 con `retry-after == "1"`; `time.sleep(1.1)`; la siguiente → 200.
  - Comando: `uv run pytest -q && uv run python scripts/exportar_openapi.py && git diff --exit-code openapi.json && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: las 11 pruebas nuevas y toda la suite pasan, `git diff --exit-code openapi.json` sale con 0 (contrato sin cambios) y ruff no reporta errores. Si `limits` no tiene `RateLimitItemPerSecond`, `MemoryStorage` o `FixedWindowRateLimiter.hit`, para y repórtalo sin buscar otra API.

- [x] **T8. Prueba con Gemini real y lector de la tabla de preguntas.** Criterios de finalización, C-1
  - Skills: `sdd`, `agente-chat`.
  - Archivos: crear `tests/preguntas_md.py` y `tests/test_preguntas_md.py`; reemplazar todo `tests/infrastructure/test_gemini_real.py`.
  - Pasos:
    1. `tests/preguntas_md.py`:
       ```python
       """Lee la tabla de tests/preguntas_chat.md (spec 008)."""

       from pathlib import Path


       def leer_preguntas(ruta: Path) -> list[tuple[str, str]]:
           filas: list[tuple[str, str]] = []
           for linea in ruta.read_text(encoding="utf-8").splitlines():
               celdas = [c.strip() for c in linea.split("|")]
               if len(celdas) < 7 or not celdas[1].isdigit() or not celdas[3]:
                   continue
               filas.append((celdas[3], celdas[4].strip("`")))
           return filas
       ```
    2. `tests/infrastructure/test_gemini_real.py` (no agregues el marcador ni `addopts`: ya están en `pyproject.toml`):
       - Docstring `"""Pruebas manuales con Gemini real (spec 008). Uso: uv run pytest -m gemini -q -s --log-level=INFO"""`, `pytestmark = pytest.mark.gemini`, `PAUSA_SEGUNDOS = 20`, `PREGUNTAS = Path("tests/preguntas_chat.md")`.
       - Fixture `servicio` con `scope="module"`: `clave = os.environ.get("GOOGLE_API_KEY")`; sin clave, `pytest.skip("Sin GOOGLE_API_KEY en el entorno")`; `modelo = crear_modelo_chat(Config(_env_file=None, google_api_key=clave))` (nunca `Config()`); `repo = RepositorioJson.cargar(Path("data/processed"))`; devuelve `ServicioChat(modelo, HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo)))`.
       - `def turno(servicio, *mensajes: tuple[str, str]) -> RespuestaChat:` devuelve `asyncio.run(servicio.responder(tuple(MensajeConversacion(rol, texto) for rol, texto in mensajes), ()))`.
       - `def mostrar(etiqueta, r)`: `print(f"\n[{etiqueta}] generadoPor={r.generado_por} fuentes={[f.herramienta for f in r.fuentes]}\n{r.respuesta}")`.
       - `test_preguntas_del_equipo(servicio)`: por cada `(i, (pregunta, herramienta))` de `enumerate(leer_preguntas(PREGUNTAS))`, `time.sleep(PAUSA_SEGUNDOS)` si `i > 0`; `r = turno(servicio, ("usuario", pregunta))`; `mostrar(i + 1, r)`; agrega a `fallas` `f"{i + 1}: respaldo"` si `r.generado_por != "ia"`, o `f"{i + 1}: falta {herramienta}"` si `herramienta != "ninguna"` y no está en `{f.herramienta for f in r.fuentes}`. Al final, `assert not fallas, fallas`.
       - `test_historial_empieza_con_asistente(servicio)`: `time.sleep(PAUSA_SEGUNDOS)`; `turno(servicio, ("asistente", "Hola, puedo responder preguntas sobre reclamos a EPS en Medellín."), ("usuario", "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"))` → `generado_por == "ia"`.
       - `test_dos_herramientas(servicio)`: `time.sleep(PAUSA_SEGUNDOS)`; `("usuario", "Compara Savia Salud y Sura y dime qué hago si me niegan un medicamento")` → `"ia"`, `"guia_reclamo"` en las herramientas de `fuentes` y además `"comparar_eps"` o `"ficha_eps"`.
       - `test_cohorte_de_menores(servicio)`: `time.sleep(PAUSA_SEGUNDOS)`; `("usuario", "A mi hija de 8 años le diagnosticaron cáncer y la EPS le negó la quimioterapia, ¿cuánto tiene para responder?")` → `"ia"`, `"guia_reclamo"` en las herramientas de `fuentes` y `"8 horas" in r.respuesta`.
       - Cada prueba llama a `mostrar` antes de sus `assert`.
  - Pruebas (`tests/test_preguntas_md.py`, sin red, sin marcador): `filas = leer_preguntas(Path("tests/preguntas_chat.md"))` → `len(filas) >= 8`; `filas[0] == ("¿Qué EPS tiene la tasa de reclamos más alta en Medellín?", "ranking")`; `filas[2][1] == "ninguna"`; `filas[6][1] == "guia_reclamo"`. Con un archivo temporal (`tmp_path`) que solo tiene el encabezado, la fila separadora y `"| 9 | Gerson | | | |"`, devuelve `[]`.
  - Comando: `uv run pytest -q && uv run pytest -m gemini --co -q && uv run ruff check . && uv run ruff format --check .` (no corras la prueba `gemini`: la corre Juan José con su clave).
  - Hecho cuando: la suite pasa, `--co` recolecta las 4 pruebas `gemini` sin errores y ruff no reporta errores.

- [x] **T9. Documentación.** Criterios de finalización, RNF-5a
  - Skills: `sdd`.
  - Archivos: `AGENTS.md`, `.claude/skills/agente-chat/SKILL.md`, `.claude/skills/api-fastapi/SKILL.md`, `docs/proyecto/arquitectura.md`, `specs/007-chat-agente/spec.md`, `.env.example`.
  - Pasos:
    0. `AGENTS.md`, línea "Stack": cambia `(Gemini), slowapi, pytest.` por `(Gemini), limits, pytest.`. `.claude/skills/api-fastapi/SKILL.md`: cambia `429 de slowapi también como problema.` por `429 del límite de /chat (app/http/limite.py, con limits) también como problema.` y `slowapi solo en `/chat`.` por `límite propio con limits solo en `/chat` (app/http/limite.py).`.
    1. `AGENTS.md`, sección "Capas": reemplaza la línea de `app/application/` por ``- `app/application/`: servicios y puertos (`typing.Protocol`) `RepositorioDatos` y `ModeloChat`; el chat (`chat.py`), sus herramientas (`herramientas_chat.py`, llaman servicios), la respuesta (`respuesta_chat.py`) y las guardas (`ocultar.py`, `cifras.py`).`` y la de `app/infrastructure/agente/` por ``- `app/infrastructure/agente/`: adaptador de LangChain y Gemini (`gemini.py`); da un solo paso del modelo.``
    2. `.claude/skills/agente-chat/SKILL.md`: en el `description` del encabezado, cambia `o al tocar app/infrastructure/agente.` por `o al tocar el chat en app/application/ (chat.py, herramientas_chat.py, respuesta_chat.py, ocultar.py, cifras.py), app/http/limite.py o app/infrastructure/agente.`. Reemplaza las viñetas de "## Estructura" por:
       ```
       - `app/application/puertos.py`: `ModeloChat` (Protocol) con `paso(conversacion) -> PasoModelo`: un solo paso del modelo.
       - `app/application/chat.py`: `ServicioChat` (bucle de herramientas, máximo 4 llamadas y 20 s) e `INSTRUCCION_SISTEMA`; oculta datos antes del modelo y verifica cifras después.
       - `app/application/herramientas_chat.py`: `panorama_medellin`, `comparar_eps`, `ficha_eps`, `ranking`, `motivos`, `guia_reclamo` y sus esquemas. Descripciones cortas en español: el modelo las lee para elegir.
       - `app/application/respuesta_chat.py`: respaldo, fuentes, acción, sugerencias, y nota y aviso de la guía.
       - `app/application/ocultar.py` y `app/application/cifras.py`: guardas puras (spec 008).
       - `app/infrastructure/agente/gemini.py`: `ChatGoogleGenerativeAI` con `bind_tools`; solo traduce un paso.
       - `app/http/limite.py`: 10 peticiones por minuto por IP en `/chat`; la IP sale de `X-Forwarded-For` según `PROXIES_CONFIANZA` (spec 008).
       ```
    3. `docs/proyecto/arquitectura.md`:
       - En "Endpoints", cambia `(spec 007; las guardas llegan con la spec 008)` por `(spec 007, con las guardas de la spec 008)`.
       - En la viñeta "Middlewares", cambia `límite de 10 mensajes por minuto por IP en `/chat` (slowapi)` por `límite de 10 mensajes por minuto por IP en `/chat` (spec 008: middleware propio con el almacén en memoria de `limits`; la IP sale de `X-Forwarded-For` según `PROXIES_CONFIANZA`, por defecto la última entrada)`.
       - En "Reglas del agente", agrega ` (spec 008)` antes del punto final de la oración que termina en `responde con un mensaje de respaldo` y de la que termina en `secuencias de 6 o más dígitos`.
       - En la tabla "Variables de entorno", después de la fila `DATOS_DIR`, agrega `| `PROXIES_CONFIANZA` | Render (opcional) | Cuántos proxies hay delante de la API para leer la IP en `X-Forwarded-For` (por defecto 1; 0 la ignora) |`.
    4. `specs/007-chat-agente/spec.md`: al final de RF-16 agrega ` (Modificado por la spec 008, RF-1: los textos se envían con correos y secuencias largas de dígitos ocultos.)`; al inicio de la primera viñeta de "Fuera de alcance" agrega `(Hecho en la spec 008.) `. Si no tienes permiso para editar `specs/`, sáltalo y repórtalo al orquestador.
    5. `.env.example`: agrega al final estas dos líneas: `# Cuántos proxies hay delante de la API (Render: 1). 0 ignora X-Forwarded-For.` y `PROXIES_CONFIANZA=1`. No abras ni leas `.env`. Si el permiso bloquea `.env.example`, sáltalo y repórtalo: lo hace Juan José a mano.
  - Pruebas: no hay pruebas nuevas; la suite debe seguir en verde.
  - Comando: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .`
  - Hecho cuando: los seis archivos tienen el texto indicado, `slowapi` ya no aparece en `AGENTS.md`, las skills ni `docs/proyecto/arquitectura.md` (o se reportó cuál quedó bloqueado por permisos), la suite pasa y ruff no reporta errores.

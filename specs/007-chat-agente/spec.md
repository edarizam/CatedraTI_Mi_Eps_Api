# Spec 007 — Chat con agente ("Pregúntale a los datos")
Estado: implementada
Responsable: Juan José · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: 004, 005, 006

## Contexto y objetivo

El BRIEF (funcionalidad 3) pide un chat que responda preguntas como "¿qué EPS tiene más reclamos por medicamentos?" o "¿qué hago si me niegan un medicamento?". Gemini elige herramientas y redacta; las cifras, los plazos y los pasos salen de los servicios ya implementados (constitución, principios 3 y 4). Esta spec publica `POST /api/v1/chat` con el contrato que el front ya escribió (`contrato/openapi.provisional.json` de `CatedraTI_Mi_Eps_Web`, rama main, 4 de diciembre de 2026), seis herramientas que solo llaman a `ServicioPanorama`, `ServicioFicha` y `guia_reclamo`, los límites de 4 llamadas y 20 s, y la respuesta de respaldo.

Las guardas (ocultar correos y dígitos antes de enviar a Gemini, verificar cifras contra las herramientas, límite de 10 por minuto, prompt de sistema detallado, regresión con `tests/preguntas_chat.md`) son de la spec 008. Esta spec sí cumple ya lo que la constitución no deja para después: los mensajes no se guardan ni se escriben en logs (principio 5) y ninguna cifra la calcula el modelo ni la herramienta (principio 4, en la parte que no es la verificación).

Fuentes: `tareas/juanjose.md` (007), sección "Chatbot" y tabla "Endpoints" de `docs/proyecto/arquitectura.md`, skill `agente-chat`, specs 001 (errores), 004, 005 y 006 (nota, aviso, D-10), `MEMORY.md` y la petición de Juan José del 4 de diciembre de 2026.

## Usuarios

- Persona afiliada (o quien cuida a un familiar) que pregunta en el chat del front.
- Front (José): consume `POST /api/v1/chat` con los tipos generados de `openapi.json`.
- Spec 008: agrega las guardas sobre este flujo.

## Historias de usuario

- HU-1. Como persona afiliada, quiero preguntar en palabras sencillas qué EPS tiene más reclamos y recibir la cifra con su semestre, para decidir sin leer tablas.
- HU-2. Como persona a la que le niegan un medicamento, quiero que el chat me diga a quién reclamar, en qué plazo y que vea la indicación de urgencias, para no perder tiempo.
- HU-3. Como persona que compara EPS, quiero un botón que me abra la ficha o la comparación de las EPS de las que habló el chat.
- HU-4. Como persona afiliada, quiero que si la IA falla igual reciba una respuesta útil que me lleve al panel.
- HU-5. Como front, quiero que el contrato del chat sea exactamente el que ya usé, para no cambiar mis tipos.

## Definiciones

- **Turno**: la atención de una petición a `POST /api/v1/chat`. El back no guarda nada entre turnos: el front envía el historial en cada uno.
- **Llamada a herramienta**: cada herramienta que el modelo pide ejecutar en el turno (si pide varias a la vez, cuenta cada una).
- **Llamada exitosa**: llamada que devolvió el resultado del servicio, no un mensaje de error (RF-19).
- **Respaldo**: respuesta fija con `generadoPor: "respaldo"` (RF-33).
- **Las seis EPS**: `sura`, `savia`, `salud-total`, `nueva-eps`, `sanitas`, `coosalud`.
- **Nombre de una EPS**: el `nombre` que entrega el servicio del panorama o de la ficha (por ejemplo, `"Savia Salud"`).
- **Caracteres**: puntos de código Unicode, como cuenta `maxLength` de JSON Schema.

### Contrato (copiado del archivo del front, campo por campo)

| Esquema | Campo | Tipo | Obligatorio | Nulo | Límites y valores |
| --- | --- | --- | --- | --- | --- |
| `MensajeChat` | `rol` | texto | sí | no | `"usuario"` o `"asistente"` |
| `MensajeChat` | `texto` | texto | sí | no | máximo 1.000 caracteres; sin mínimo |
| `ChatRequest` | `mensajes` | lista de `MensajeChat` | sí | no | de 1 a 12 elementos |
| `ChatRequest` | `epsSeleccionadas` | lista de textos | no | no | sin límites en el esquema |
| `FuenteChat` | `herramienta` | texto | sí | no | — |
| `FuenteChat` | `semestre` | texto | sí | no | — |
| `AccionChat` | `tipo` | texto | sí | no | `"ver-ficha"` o `"comparar"` |
| `AccionChat` | `eps` | lista de textos | sí | no | — |
| `AccionChat` | `texto` | texto | sí | no | — |
| `ChatDto` | `respuesta` | texto | sí | no | — |
| `ChatDto` | `fuentes` | lista de `FuenteChat` | sí | no | — |
| `ChatDto` | `sugerencias` | lista de textos | sí | no | máximo 3 elementos |
| `ChatDto` | `accion` | `AccionChat` | sí | **sí** | `null` cuando no hay acción |
| `ChatDto` | `generadoPor` | texto | sí | no | `"ia"` o `"respaldo"` |
| `ChatResponse` | `data` | `ChatDto` | sí | no | — |
| `ChatResponse` | `meta` | `Meta` | sí | no | solo `datosHasta` |

El archivo del front no trae ejemplos ni `additionalProperties`. Documenta para `POST /chat` las respuestas 200, 400, 429 y 500, con los errores como `application/problem+json`.

## Requisitos funcionales (EARS)

### Contrato y validación

- RF-1: CUANDO se recibe `POST /api/v1/chat` con un cuerpo válido, EL SISTEMA responde 200 con `{"data": <ChatDto>, "meta": {"datosHasta": <datosHasta>}}`, tanto con `generadoPor` `"ia"` como `"respaldo"`.
- RF-2: CUANDO responde 200 en `POST /api/v1/chat`, EL SISTEMA envía la cabecera `Cache-Control: no-store`.
- RF-3: EL SISTEMA entrega siempre los cinco campos de `ChatDto`; `accion` va como `null` cuando no hay acción y nunca se omite.
- RF-4: EL SISTEMA publica en `openapi.json` los esquemas `MensajeChat`, `ChatRequest`, `FuenteChat`, `AccionChat`, `ChatDto` y `ChatResponse` con los nombres, campos, tipos, obligatoriedad, nulos, valores permitidos y límites de la tabla "Contrato", y para `POST /api/v1/chat` el cuerpo obligatorio y las respuestas 200, 400, 429 y 500, con las de error como `application/problem+json` y el esquema del problema de la spec 001.
- RF-5: SI `mensajes` falta, no es una lista, está vacía o tiene más de 12 elementos, ENTONCES EL SISTEMA responde 400 como problema con `errores` cuyo `campo` empieza por `body.mensajes`.
- RF-6: SI un mensaje no tiene `rol` o `texto`, su `rol` no es `"usuario"` ni `"asistente"`, su `texto` no es texto o tiene más de 1.000 caracteres, ENTONCES EL SISTEMA responde 400 como problema con `errores` cuyo `campo` empieza por `body.mensajes.<posición>`.
- RF-7: SI el último mensaje no tiene `rol` `"usuario"` o su `texto` está vacío o solo tiene espacios, ENTONCES EL SISTEMA responde 400 como problema con `errores` `[{"campo": "body.mensajes", "mensaje": "El último mensaje debe ser una pregunta del usuario."}]`.
- RF-8: SI `epsSeleccionadas` es `null` o no es una lista de textos, ENTONCES EL SISTEMA responde 400 como problema con `errores` cuyo `campo` empieza por `body.epsSeleccionadas`.
- RF-9: SI `epsSeleccionadas` tiene un valor fuera de las seis EPS, ENTONCES EL SISTEMA responde 400 con `errores` `[{"campo": "body.epsSeleccionadas", "mensaje": "Hay una EPS que no existe."}]` (texto de la spec 004).
- RF-9a: SI `epsSeleccionadas` tiene valores repetidos de las seis EPS, ENTONCES EL SISTEMA responde 400 con `errores` `[{"campo": "body.epsSeleccionadas", "mensaje": "Hay EPS repetidas."}]` (texto de la spec 004).
- RF-10: CUANDO `epsSeleccionadas` falta o es una lista vacía, EL SISTEMA atiende el turno sin EPS seleccionadas.
- RF-11: EL SISTEMA ignora los campos del cuerpo que no están en el contrato (no responde 400 por ellos) y nunca escribe en `campo` una clave enviada por el cliente: `campo` solo contiene `body`, nombres de campos del contrato y posiciones numéricas.
- RF-12: SI el cuerpo no es JSON válido (JSON mal formado) o no está codificado en UTF-8, ENTONCES EL SISTEMA responde 400 como problema sin el campo `errores`, con `detail` `"La solicitud tiene datos inválidos."`, nunca con el texto en inglés del framework, y sin repetir el cuerpo recibido.
- RF-13: SI la petición responde 400, ENTONCES EL SISTEMA no llama al modelo y no repite en `errores` ni en `detail` ningún valor recibido (spec 001, RF-12).

### Modelo y límites

- RF-14: SI no hay `GOOGLE_API_KEY` (no definida o vacía), ENTONCES EL SISTEMA responde el respaldo sin construir el cliente del modelo y sin llamarlo.
- RF-15: EL SISTEMA usa el modelo que indica `LLM_MODEL` y, si la variable no está definida o está vacía, `gemini-3.5-flash-lite`; lo llama con nivel de razonamiento bajo (`low`), nunca con el mínimo (`minimal`).
- RF-16: CUANDO hay clave, EL SISTEMA envía al modelo, en este orden: una instrucción de sistema fija; si hay EPS seleccionadas, una línea de contexto con sus identificadores y nombres; y los mensajes recibidos en su orden, `usuario` como mensaje de la persona y `asistente` como mensaje del modelo, con el texto sin cambios (el ocultamiento de datos es de 008). Los mensajes del historial cuyo texto está vacío o solo tiene espacios no se envían. (Modificado por la spec 008, RF-1: los textos se envían con correos y secuencias largas de dígitos ocultos.)
- RF-17: EL SISTEMA pone a disposición del modelo solo las seis herramientas de RF-21 a RF-26; cada llamada se ejecuta con los argumentos pedidos y su resultado vuelve al modelo antes de que este siga.
- RF-18: SI en un turno el modelo pide una llamada que llevaría el total por encima de 4, ENTONCES EL SISTEMA no la ejecuta y responde el respaldo.
- RF-19: SI una herramienta recibe un argumento inválido, ENTONCES EL SISTEMA no llama al servicio (o descarta su error), devuelve al modelo como resultado uno solo de los textos de la tabla "Errores de herramientas", el del primer argumento inválido en el orden `eps`, `semestre`, datos de la situación; la llamada cuenta para el límite de RF-18 y no produce fuente, acción ni sugerencias.
- RF-19a: EL SISTEMA trata un argumento `null` igual que uno omitido, ignora los argumentos que la herramienta no define (por ejemplo, `motivo` en `guia_reclamo`) y trata el texto vacío `""` como inválido.
- RF-19b: EL SISTEMA valida en la herramienta `comparar_eps` que `eps` sea una lista de 1 a 6 textos de las seis EPS sin repetir, porque `ServicioPanorama.comparar` no rechaza repetidas ni limita la lista.

#### Errores de herramientas

| Argumento inválido | Ejemplos | Texto devuelto al modelo |
| --- | --- | --- |
| `eps` de `ficha_eps` o `motivos`: falta (solo en `ficha_eps`), no es texto, es `""` o no es una de las seis | `ficha_eps()`, `ficha_eps(eps=["savia"])`, `motivos(eps="otra")` | `"Error: la EPS no es válida. Usa una de: sura, savia, salud-total, nueva-eps, sanitas, coosalud."` |
| `eps` de `comparar_eps`: falta, no es lista, está vacía, tiene más de seis, tiene un valor que no es texto o no es una de las seis, o tiene repetidas | `comparar_eps(eps="savia")`, `comparar_eps(eps=["sura", "sura"])` | `"Error: comparar_eps necesita una lista de EPS distintas, entre una y seis, de: sura, savia, salud-total, nueva-eps, sanitas, coosalud."` |
| `semestre`: no es texto, es `""` o no tiene la forma `AAAA-S1` o `AAAA-S2` | `ranking(semestre="2026")` | `"Error: el semestre debe tener la forma AAAA-S1 o AAAA-S2."` |
| `semestre` con forma válida pero sin datos | `ranking(semestre="2024-S1")` | `"Error: el semestre pedido no está disponible; omite el semestre para usar el último."` |
| Un dato de la situación de `guia_reclamo` que no es booleano | `guia_reclamo(gestante="sí")`, `guia_reclamo(riesgo_vital=1)` | `"Error: cada dato de la situación debe ser verdadero o falso."` |
- RF-20: SI el turno no termina en 20 segundos desde que empieza a atenderse (modelo, herramientas y reintentos incluidos), o el modelo falla (red, cuota, clave inválida, respuesta mal formada), pide una herramienta que no existe, entrega una respuesta final vacía o solo con espacios, o una herramienta falla por un motivo distinto de RF-19, ENTONCES EL SISTEMA responde el respaldo; por tiempo agotado responde a más tardar 21 segundos después de empezar.

### Herramientas

Todas aceptan `semestre` opcional; si no se da, el servicio usa el último disponible. Ninguna calcula, redondea ni formatea cifras.

- RF-21: CUANDO el modelo llama `panorama_medellin(semestre)`, EL SISTEMA devuelve el resultado de `ServicioPanorama.medellin(semestre)`.
- RF-22: CUANDO el modelo llama `comparar_eps(eps, semestre)` con 1 a 6 de las seis EPS sin repetir, EL SISTEMA devuelve el resultado de `ServicioPanorama.comparar(eps, semestre)`.
- RF-23: CUANDO el modelo llama `ficha_eps(eps, semestre)` con una de las seis EPS, EL SISTEMA devuelve el resultado de `ServicioFicha.obtener(eps, semestre)`.
- RF-24: CUANDO el modelo llama `ranking(semestre)`, EL SISTEMA devuelve el `ranking` y el `semestre` de `ServicioPanorama.medellin(semestre)`.
- RF-25: CUANDO el modelo llama `motivos(eps, semestre)` con una EPS, EL SISTEMA devuelve `motivos` y `motivosEspecificos` de `ServicioFicha.obtener(eps, semestre)`; CUANDO la llama sin EPS, devuelve los `motivos` de `ServicioPanorama.medellin(semestre)`.
- RF-26: CUANDO el modelo llama `guia_reclamo` con los seis datos de la situación (`riesgo_vital`, `menor_de_edad`, `gestante`, `adulto_mayor`, `discapacidad`, `alto_costo`; "no" el que no se indique), EL SISTEMA devuelve el resultado de `guia_reclamo(None, situacion)` de la spec 006; la herramienta no recibe motivo (A-3).
- RF-26a: EL SISTEMA describe al modelo el dato `riesgo_vital` de la herramienta `guia_reclamo` con exactamente este texto: `"La situación pone en riesgo inminente la vida o la integridad. Incluye poder perder un miembro u órgano sin atención inmediata, el dolor extremo y una condición de salud que, sin el servicio que necesita en poco tiempo, puede empeorar rápido y poner en riesgo la integridad o incluso la vida. En menores de edad cuentan siempre como riesgo vital, entre otros, los trasplantados y quienes tienen enfermedades cardiovasculares, cáncer, enfermedades huérfanas, enfermedades respiratorias crónicas o VIH."`; las descripciones de los otros cinco datos no cambian. (Nuevo el 4 de diciembre de 2026, A-9; sigue la definición de `riesgo_vital` y la sexta frase de la `nota` de la spec 006, R-2 y R-3. Modificado el 4 de diciembre de 2026, A-10: agrega el rápido deterioro, R-6 de la spec 006. Antes: `"La situación pone en riesgo inminente la vida o la integridad (incluye perder un miembro u órgano o dolor extremo). En menores de edad cuentan siempre como riesgo vital, entre otros, los trasplantados y quienes tienen enfermedades cardiovasculares, cáncer, enfermedades huérfanas, enfermedades respiratorias crónicas o VIH."`)
- RF-27: EL SISTEMA entrega al modelo como resultado de cada herramienta los valores y textos del servicio tal cual (mismos números y mismos textos formateados) junto con el semestre que usó el servicio, sin las series mensuales (`series`, `serie`) ni `semestresDisponibles`.

### Respuesta

- RF-28: CUANDO el modelo termina dentro de los límites con un texto no vacío, EL SISTEMA responde con `generadoPor` `"ia"` y `respuesta` igual a ese texto sin espacios al inicio ni al final, con lo que cambia RF-30.
- RF-28a: EL SISTEMA no recorta `respuesta`: sale completa aunque pase de 1.000 caracteres (con la nota y el aviso de la guía es frecuente). Depende del front: al reenviar el historial, el front envía los últimos 12 mensajes y recorta cada texto, de los dos roles, a 1.000 caracteres (`mensajesParaEnviar` en `src/lib/chat-vista.ts` de `CatedraTI_Mi_Eps_Web`, verificado en main); si llega un texto de más de 1.000, el back sigue respondiendo 400 (RF-6).
- RF-29: CUANDO `generadoPor` es `"ia"`, EL SISTEMA entrega en `fuentes`, para las herramientas distintas de `guia_reclamo`, un elemento por cada par distinto (herramienta, semestre) de las llamadas exitosas, en el orden de su primera aparición, con `herramienta` igual al identificador de la herramienta (`"panorama_medellin"`, `"comparar_eps"`, `"ficha_eps"`, `"ranking"` o `"motivos"`; el front lo traduce, A-2) y `semestre` igual al código que usó el servicio (`"2026-S1"`); una respuesta sin llamadas exitosas lleva `fuentes` `[]`. Ejemplo: `ranking` sin semestre → `{"herramienta": "ranking", "semestre": "2026-S1"}`.
- RF-30: CUANDO `generadoPor` es `"ia"` y el turno tuvo una llamada exitosa a `guia_reclamo`, EL SISTEMA quita del texto del modelo toda copia exacta de la `nota` y del `aviso` de la guía, quita los espacios al inicio y al final, y agrega al final `"\n\n" + nota + "\n\n" + aviso`; si no queda texto del modelo, `respuesta` es `nota + "\n\n" + aviso` y `generadoPor` sigue siendo `"ia"`. Las paráfrasis de la nota o del aviso no se detectan ni se quitan.
- RF-31: CUANDO `generadoPor` es `"ia"` y el turno tuvo una llamada exitosa a `guia_reclamo`, EL SISTEMA incluye en `fuentes`, una sola vez y en la posición de la primera llamada exitosa a `guia_reclamo` respecto de los elementos de RF-29, dos elementos `{"herramienta": "guia_reclamo", "semestre": <nombre de la circular>}`: primero `"Circular Externa 2023151000000010-5 de 2023"` y después `"Circular Externa 2026151000000007-5 de 2026"` (nombre de F-2026 cambiado el 4 de diciembre de 2026 por R-4 de la spec 006).
- RF-32: CUANDO `generadoPor` es `"ia"` y la última llamada exitosa del turno entre `ficha_eps` y `comparar_eps` fue `ficha_eps`, EL SISTEMA entrega `accion` `{"tipo": "ver-ficha", "eps": [<eps>], "texto": "Ver la ficha de <nombre>"}`; si fue `comparar_eps`, entrega `{"tipo": "comparar", "eps": <eps en el orden pedido>, "texto": "Comparar <nombres> en el panel"}` con los nombres unidos por `", "` y el último por `" y "` (con una sola EPS: `"Ver <nombre> en el panel"`); si no hubo ninguna de las dos, `accion` es `null`.
- RF-33: CUANDO responde el respaldo, EL SISTEMA entrega `respuesta` `"Ahora no puedo responder tu pregunta. Puedes ver las cifras de Medellín y de cada EPS en el panel o intentar de nuevo más tarde. Si hay riesgo para la vida o la integridad, acude primero a urgencias."`, `fuentes` `[]`, `accion` `null`, `generadoPor` `"respaldo"` y `sugerencias` las tres preguntas fijas: `"¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"`, `"¿Qué hago si me niegan un medicamento?"` y `"¿En qué se concentran los reclamos de Savia Salud?"`, en ese orden.
- RF-34: CUANDO `generadoPor` es `"ia"`, EL SISTEMA arma la lista de candidatas así: por cada herramienta con al menos una llamada exitosa, en el orden de su primera llamada exitosa y una sola vez por herramienta, sus dos preguntas de la tabla "Banco de sugerencias" en su orden; después, las cuatro preguntas generales G-1 a G-4 en su orden.
- RF-34a: CUANDO una pregunta del banco lleva `<nombre>`, EL SISTEMA lo reemplaza por el nombre de la EPS de la primera llamada exitosa de esa herramienta (en `comparar_eps`, la primera EPS pedida).
- RF-34b: CUANDO `generadoPor` es `"ia"`, EL SISTEMA entrega en `sugerencias` las 3 primeras candidatas de RF-34, saltando las repetidas y la que sea igual al último mensaje del usuario (comparación sin distinguir mayúsculas y sin espacios al inicio y al final); siempre entrega exactamente 3 (sin llamadas exitosas, salen de G-1 a G-4).

#### Banco de sugerencias

Solo preguntas que las seis herramientas pueden responder, sin cifras y sin pedir consejo médico ni legal.

| Herramienta | Pregunta 1 | Pregunta 2 |
| --- | --- | --- |
| `panorama_medellin` | `"¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"` | `"¿En qué se concentran los reclamos en Medellín?"` |
| `comparar_eps` | `"¿En qué se concentran los reclamos de <nombre>?"` | `"¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"` |
| `ficha_eps` | `"¿Cómo se compara <nombre> con las demás EPS?"` | `"¿En qué se concentran los reclamos de <nombre>?"` |
| `ranking` | `"¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?"` | `"¿En qué se concentran los reclamos en Medellín?"` |
| `motivos` con EPS | `"¿Cómo se compara <nombre> con las demás EPS?"` | `"¿Qué hago si me niegan un medicamento?"` |
| `motivos` sin EPS | `"¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"` | `"¿Qué hago si me niegan un medicamento?"` |
| `guia_reclamo` | `"¿Qué hago si la EPS no responde en el plazo?"` | `"¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"` |

`motivos` usa la fila de su primera llamada exitosa (con o sin EPS).

Preguntas generales: G-1 `"¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"`, G-2 `"¿Qué hago si me niegan un medicamento?"`, G-3 `"¿En qué se concentran los reclamos de Savia Salud?"`, G-4 `"¿Cómo se compara Savia Salud con las demás EPS?"`.

### Privacidad y logs

- RF-35: EL SISTEMA no guarda los mensajes, la respuesta ni los argumentos de las herramientas entre turnos (ni en archivos, ni en memoria, ni en servicios de trazas).
- RF-36: EL SISTEMA no escribe en logs, en ningún nivel, el texto de los mensajes, la `respuesta`, los argumentos de las herramientas (la situación de la guía es un dato de salud) ni sus resultados; de un turno solo puede registrar `generadoPor`, la causa del respaldo (`sin-clave`, `error-modelo`, `tiempo-agotado`, `limite-herramientas`, `respuesta-vacia`, `error-herramienta`), los nombres de las seis herramientas que se llamaron, la duración en milisegundos y el tipo de una excepción. Una herramienta inexistente pedida por el modelo se registra con la causa `error-modelo`, sin el nombre inventado.
- RF-37: SI ocurre una excepción no controlada al atender `POST /api/v1/chat`, ENTONCES EL SISTEMA responde 500 como problema (spec 001, RF-13) y escribe en el log solo el método, la ruta y el tipo de la excepción, sin su mensaje ni su traza; las demás rutas conservan el log de la spec 001.

## Requisitos no funcionales

- RNF-1: El servicio del chat depende de un puerto del modelo inyectado y de los servicios existentes; las herramientas solo llaman a `ServicioPanorama`, `ServicioFicha` y `guia_reclamo`, sin leer archivos ni el repositorio de datos directamente.
- RNF-2: Las pruebas usan un modelo falso que devuelve llamadas a herramientas y textos guionizados; ninguna prueba llama a Google, usa la red ni necesita `GOOGLE_API_KEY`, y todas fijan la configuración en el código sin leer `.env`. Una prueba opcional con clave real queda marcada `@pytest.mark.gemini` y la configuración de pytest la excluye por defecto (`uv run pytest -q` no la corre).
- RNF-3: El límite de 20 segundos se puede reducir en las pruebas sin esperar 20 segundos reales.
- RNF-4: Solo se agregan las dependencias de LangChain con Gemini que nombra `AGENTS.md` (`langchain-core`, `langchain-google-genai`), con uv.
- RNF-5: No se envían datos a servicios de trazas (LangSmith u otros) desde el código; solo a Google.
- RNF-6: `openapi.json` se regenera en el mismo pull request y el pull request avisa al front, incluyendo que `fuentes[].herramienta` trae el identificador de la herramienta (seis valores de RF-29) y que el front lo traduce a texto.
- RNF-7: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` terminan sin errores; las pruebas de 001 a 006 siguen en verde.

## Casos límite

| Entrada o situación | Resultado | Regla |
| --- | --- | --- |
| `mensajes` `[]` o con 13 elementos | 400, `campo` empieza por `body.mensajes` | RF-5 |
| Un `texto` de 1.000 caracteres | 200 | RF-6 |
| Un `texto` de 1.001 caracteres | 400 `body.mensajes.<n>.texto` | RF-6 |
| `rol` `"sistema"` | 400 | RF-6 |
| Último mensaje con `rol` `"asistente"` o `texto` `"   "` | 400 `body.mensajes` | RF-7 |
| Mensaje anterior con `texto` `""` y último válido | 200; ese mensaje no llega al modelo falso | RF-6, RF-7, RF-16 |
| `epsSeleccionadas` `null` | 400 | RF-8 |
| `epsSeleccionadas` `["savia", "otra"]` | 400 `"Hay una EPS que no existe."` | RF-9 |
| `epsSeleccionadas` `["sura", "sura"]` | 400 `"Hay EPS repetidas."` | RF-9a |
| `epsSeleccionadas` `[]` u omitido | 200, sin línea de contexto de EPS | RF-10, RF-16 |
| Campo extra `{"claveRara": 1}` en el cuerpo | se ignora, 200 | RF-11 |
| Cuerpo con bytes que no son UTF-8 | 400 sin `errores`, `detail` `"La solicitud tiene datos inválidos."` | RF-12 |
| Cuerpo `{"mensajes": [` (JSON mal formado) | 400 sin `errores`, `detail` `"La solicitud tiene datos inválidos."` | RF-12 |
| Sin `GOOGLE_API_KEY` | 200 respaldo, el modelo falso no recibe llamadas | RF-14 |
| Modelo que pide 5 herramientas (una a una o a la vez) | respaldo; la quinta no se ejecuta | RF-18 |
| Modelo que pide `ficha_eps("otra")` y luego responde | error al modelo; `generadoPor` `"ia"`; sin fuente de esa llamada | RF-19, RF-29 |
| `ficha_eps()` sin `eps` | texto de error de EPS de la tabla "Errores de herramientas" | RF-19 |
| `comparar_eps(eps="savia")` o `comparar_eps(eps=["sura", "sura"])` | texto de error de `comparar_eps`; el servicio no se llama | RF-19, RF-19b |
| `ficha_eps(eps="otra", semestre="2026")` | solo el texto de error de EPS (primero `eps`) | RF-19 |
| `ranking(semestre=null)` | igual que sin semestre: fuente `{"herramienta": "ranking", "semestre": "2026-S1"}` | RF-19a, RF-29 |
| `ranking(semestre="")` | texto de error de forma del semestre | RF-19a |
| `guia_reclamo(motivo="102", gestante=true)` | `motivo` se ignora; guía `priorizado`, 48 horas | RF-19a, RF-26 |
| `guia_reclamo(gestante="sí")` | texto de error de la situación | RF-19 |
| Modelo que tarda más que el límite | respaldo | RF-20 |
| Modelo que lanza una excepción | respaldo | RF-20 |
| Modelo que pide la herramienta `borrar_todo` | respaldo; el log tiene la causa `error-modelo` y no contiene `borrar_todo` | RF-20, RF-36 |
| Modelo que responde `""` o `"  "` | respaldo | RF-20 |
| Respuesta sin herramientas ("¿Cuál es tu opinión de Sura?") | `"ia"`, `fuentes` `[]`, `accion` `null` | RF-28, RF-29, RF-32 |
| `ranking` dos veces con el mismo semestre | una sola fuente | RF-29 |
| `ficha_eps("savia")` y después `comparar_eps(["sura", "savia"])` | `accion` `comparar` con `["sura", "savia"]` | RF-32 |
| `guia_reclamo` sin datos de la situación | guía `simple`, 72 horas; `respuesta` termina con la nota y el aviso | RF-26, RF-30 |
| El modelo copia la nota en su texto | la nota aparece una sola vez, al final antes del aviso | RF-30 |
| El texto del modelo es solo la nota y el aviso copiados | `respuesta` = `nota + "\n\n" + aviso`; `generadoPor` `"ia"` | RF-30 |
| `guia_reclamo` exitosa y después el modelo falla | respaldo con su texto exacto, `fuentes` `[]`, sin nota ni aviso agregados | RF-30, RF-31, RF-33 |
| `ranking`, `guia_reclamo` y `ficha_eps("savia")`, en ese orden | `fuentes`: `ranking`/`2026-S1`, `guia_reclamo`/circular 2023, `guia_reclamo`/circular 2026, `ficha_eps`/`2026-S1` | RF-29, RF-31 |
| `guia_reclamo` llamada dos veces | los dos elementos de las circulares aparecen una sola vez | RF-31 |
| Respuesta de la IA de más de 1.000 caracteres | sale completa; el front la recorta al reenviarla | RF-28a |
| El historial trae un mensaje `asistente` de 1.001 caracteres (el front no recortó) | 400 | RF-6, RF-28a |
| `"ia"` sin llamadas exitosas | `sugerencias` G-1, G-2, G-3 | RF-34b |
| `"ia"` sin llamadas y último mensaje `" ¿qué hago si me niegan un medicamento? "` | `sugerencias` G-1, G-3, G-4 | RF-34b |
| Solo `ranking` | `"¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?"`, `"¿En qué se concentran los reclamos en Medellín?"`, G-1 | RF-34, RF-34b |
| `ficha_eps("savia")` y después `guia_reclamo` | `"¿Cómo se compara Savia Salud con las demás EPS?"`, `"¿En qué se concentran los reclamos de Savia Salud?"`, `"¿Qué hago si la EPS no responde en el plazo?"` | RF-34, RF-34a |
| `panorama_medellin` y `ranking` (pregunta repetida entre los dos) | `"¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"`, `"¿En qué se concentran los reclamos en Medellín?"`, `"¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?"` | RF-34b |
| `ficha_eps("otra")` (error) y ninguna otra | sin fuentes; `sugerencias` G-1, G-2, G-3 | RF-19, RF-34b |
| Respaldo | siempre las 3 preguntas fijas de RF-33 | RF-33 |
| Excepción no controlada en la ruta con un mensaje `"secreto-123"` | 500; el log no contiene `secreto-123` ni `Traceback` | RF-37 |

## Fuera de alcance

- (Hecho en la spec 008.) Spec 008: ocultar correos y secuencias de 6 o más dígitos antes de enviar a Gemini; verificar que toda cifra de la respuesta esté en los resultados de las herramientas; límite de 10 por minuto por IP con slowapi, su 429 y su título; prompt de sistema detallado (orienta, no da consejo médico ni legal, siempre dice el semestre); pruebas de logs ampliadas y regresión con `tests/preguntas_chat.md`.
- Spec 010: flujo guiado, preguntas de opción múltiple y plan con fechas.
- Extraer la situación del texto fuera del modelo: el modelo llena los seis datos de `guia_reclamo`.
- Respuesta por partes (streaming), límite de tamaño del cuerpo y traducción al español de los mensajes del validador en `errores`.
- Interfaz del chat, aviso de envío a Google y caché del front.
- Configurar `GOOGLE_API_KEY` y `LLM_MODEL` en Render (spec 009).

## Condiciones de despliegue (no bloquean la implementación)

- C-1. Mientras R-1 a R-5 de la spec 006 sigan abiertas, el servicio de Render no tiene `GOOGLE_API_KEY` (A-6). `POST /api/v1/chat` sí se despliega y solo responde el respaldo; se verifica igual que C-2. **Cumplida el 4 de diciembre de 2026:** Juan José resolvió R-1 a R-5; la clave solo espera a C-2.
- C-2. Hasta fusionar la spec 008, el servicio de Render no tiene `GOOGLE_API_KEY` (A-1). Se verifica así: en el panel de Render la variable no existe, y `POST /api/v1/chat` en producción con `{"mensajes": [{"rol": "usuario", "texto": "Hola"}]}` responde 200 con `generadoPor` `"respaldo"`.
- C-3. En Render no se definen `LANGCHAIN_TRACING_V2` ni `LANGSMITH_TRACING` (RNF-5).

## Criterios de finalización

- Pruebas en verde, todas con el modelo falso:
  - 200 con la forma exacta de `ChatResponse` en `"ia"` y en respaldo, `meta` `{"datosHasta": "2026-06"}` y `Cache-Control: no-store` (RF-1 a RF-3).
  - `openapi.json` contiene los seis esquemas con los campos, obligatorios, nulos, enumeraciones, `minItems` 1 y `maxItems` 12 de `mensajes`, `maxLength` 1000 de `texto` y `maxItems` 3 de `sugerencias`, y la ruta con 200, 400, 429 y 500 como problema (RF-4).
  - Cada fila de "Casos límite".
  - Cada herramienta devuelve los mismos valores y textos que su servicio con los mismos argumentos, sin `series`, `serie` ni `semestresDisponibles` (RF-21 a RF-27).
  - Argumentos inválidos de cada herramienta → mensaje de error sin cifras (RF-19).
  - Con `epsSeleccionadas` `["savia", "sura"]`, el modelo falso recibe la línea de contexto antes de los mensajes y los mensajes en su orden y sin cambios (RF-16).
  - `fuentes[].herramienta` con el identificador de cada una de las seis herramientas (RF-29), fuentes de la guía con los dos nombres exactos de circular (RF-31) y `accion` con los textos exactos (RF-32).
  - Descripción de `riesgo_vital` en el esquema de `guia_reclamo` igual, carácter por carácter, al texto de RF-26a, y las de los otros cinco datos sin cambios (RF-26a).
  - `sugerencias` de cada fila del "Banco de sugerencias", con `<nombre>` reemplazado, y los casos de sugerencias de "Casos límite" (RF-34 a RF-34b).
  - Respaldo carácter por carácter (RF-33).
  - Con `caplog` en `DEBUG`, en turnos `"ia"`, respaldo por error y respaldo por tiempo, el log no contiene el texto de los mensajes, la `respuesta` ni los datos de la situación (RF-36).
  - Sin clave, el cliente del modelo no se construye (RF-14).
  - Prueba sin red de RF-15: el adaptador construido con una clave ficticia, sin llamar a Google, usa el modelo de `LLM_MODEL` (y `gemini-3.5-flash-lite` sin la variable) y el nivel de razonamiento `low`.
  - Cada fila de la tabla "Errores de herramientas", con su texto exacto (RF-19 a RF-19b).
- `openapi.json` regenerado; el pull request avisa al front.
- `uv run ruff check .` y `uv run ruff format --check .` sin errores.
- `docs/proyecto/arquitectura.md` ya no dice que el chat es "planeado", anota la firma final de `guia_reclamo` como herramienta (sin motivo) y cambia la frase "mientras sigan abiertas, no se despliega POST /chat con guia_reclamo" por la condición C-1 (desplegar sin `GOOGLE_API_KEY`). `MEMORY.md` lo actualiza el orquestador al cerrar.
- Verificación recomendada, no automática: una prueba manual local con clave real de un turno que use herramientas (por ejemplo, la pregunta 1 de `tests/preguntas_chat.md`), que termine con `generadoPor` `"ia"` y con fuentes.

## Dudas abiertas

Ninguna. Condición de despliegue abierta: C-2 (sin clave hasta 008), que se cumple desplegando sin `GOOGLE_API_KEY`. C-1 quedó cumplida el 4 de diciembre de 2026 (R-1 a R-5 de 006 resueltas).

### Aclaraciones aplicadas (Juan José, 4 de diciembre de 2026)

- A-1. P-1, despliegue antes de 008: "Sin clave hasta 008" (recomendada). 007 se implementa como está; `GOOGLE_API_KEY` no se pone en Render hasta fusionar 008 y, mientras tanto, el chat desplegado solo responde el respaldo. C-2.
- A-2. P-2, valor de `fuentes[].herramienta`: "Identificador interno" (no era la recomendada). Lleva `panorama_medellin`, `comparar_eps`, `ficha_eps`, `ranking`, `motivos` o `guia_reclamo` y el front lo traduce; hay que avisarle en el pull request. RF-29, RF-31, RNF-6.
- A-3. P-3, motivo en `guia_reclamo`: "Sin motivo" (recomendada). La herramienta llama `guia_reclamo(None, situacion)`. RF-26.
- A-4. P-4, origen de `sugerencias` con `"ia"`: "Banco por herramienta" (no era la recomendada). Las define el planificador (D-14 a D-17); el respaldo conserva sus 3 preguntas fijas. RF-34 a RF-34b.
- A-5. Largo de la respuesta: el back no recorta `respuesta`; el recorte a 1.000 caracteres al reenviar lo hace el front (`mensajesParaEnviar`, `src/lib/chat-vista.ts`, verificado en main, recorta los dos roles). RF-28a.
- A-6. "Desplegar sin clave" (recomendada): mientras R-1 a R-5 sigan abiertas, se despliega sin `GOOGLE_API_KEY` y el chat solo responde el respaldo. Sustituye la regla anterior de no desplegar `POST /chat` con `guia_reclamo`; `arquitectura.md` se actualiza en esta spec. C-1.
- A-7. "Texto nuevo" (recomendada) del respaldo: "… en el panel o intentar de nuevo más tarde. …"; mantiene las 3 sugerencias fijas. RF-33.
- A-8. Correcciones del revisor (opción recomendada en todas): RF-30 y RF-31 solo con `"ia"`; la guía queda fuera de RF-29 y sus dos fuentes van una sola vez en la posición de su primera llamada; se quitan las copias exactas de la nota y el aviso (RF-30); los errores de herramientas tienen textos fijos y reglas para `null`, argumentos de más y `""` (RF-19 a RF-19b); JSON mal formado sin `errores` (RF-12); herramienta inexistente registrada como `error-modelo` (RF-36); el historial no envía textos vacíos (RF-16); sin clave no se construye el cliente y las pruebas no leen `.env` (RF-14, RNF-2).
- A-9. (4 de diciembre de 2026, Juan José, P-1 del cambio R-1 a R-5 de la spec 006) "Corregirlo ahora": la descripción de `riesgo_vital` para el modelo agrega "inminente" y las cohortes de menores, para que el modelo marque riesgo vital como lo define la spec 006 y no marque como vital un riesgo no inminente. El cambio entra por `/sdd-change` de 006 y lo implementan el plan y las tareas de 006 (sección 9 del plan, tarea T7). RF-26a.
- A-10. (4 de diciembre de 2026, Andrés: "corrige el rápido deterioro ahora") La descripción de `riesgo_vital` agrega el cuarto supuesto de riesgo vital de la Circular Externa 2023151000000010-5 (numeral 3.3): una condición de salud que, sin el servicio en poco tiempo, puede empeorar rápido y poner en riesgo la integridad o la vida (R-6 de la spec 006). Lo implementan el plan y las tareas de 006 (sección 10 del plan, tarea T10). RF-26a.

### Decisiones tomadas (revisar al aprobar)

- D-1. Nombres de esquemas iguales al archivo del front (`ChatRequest`, `ChatResponse`, `ChatDto`, `MensajeChat`, `FuenteChat`, `AccionChat`), aunque el back usa `Respuesta*` en las demás rutas; `operationId` sigue la convención del back (generado), no `enviarChat`. RF-4.
- D-2. El 429 se documenta ya, como en el archivo del front; solo aparece cuando 008 agregue el límite. RF-4.
- D-3. `epsSeleccionadas` se valida contra las seis EPS (400, mismos textos de 004) porque sus valores entran al contexto del modelo; no admite `null` (el archivo del front no lo admite) y vacía equivale a sin selección. Estos límites no se ven en el esquema, que queda igual al del front. RF-8 a RF-10.
- D-4. El último mensaje debe ser del usuario y no estar vacío (400); el esquema no lo expresa porque el archivo del front no tiene `minLength`. RF-7.
- D-5. Pendientes del chat en `MEMORY.md` que entran aquí: campos desconocidos ignorados y `campo` sin claves del cliente (RF-11); cuerpo no UTF-8 con `detail` en español (RF-12); log de excepciones del chat sin mensaje ni traza (RF-37).
- D-6. Quinta llamada y herramienta inexistente → respaldo; argumentos inválidos → error devuelto al modelo para que corrija. RF-18 a RF-20.
- D-7. `LLM_MODEL` vacío usa `gemini-3.5-flash-lite`; razonamiento `low` (el más bajo después de `minimal`) para caber en 20 s; los reintentos cuentan dentro de los 20 s. RF-15, RF-20.
- D-8. Resultados de herramientas sin series mensuales ni `semestresDisponibles` (skill `agente-chat`: resultados compactos). RF-27.
- D-9. La nota y el aviso de la guía los agrega el back, no el modelo, para que siempre aparezcan (`MEMORY.md`); solo con `"ia"`, porque el respaldo no usa resultados de herramientas. RF-30.
- D-10. La guía genera dos fuentes, una por circular, con el nombre de la circular en `semestre` (006, D-10). RF-31.
- D-11. `accion` la deriva el back de la última `ficha_eps` o `comparar_eps` exitosa, con textos fijos. RF-32.
- D-12. Texto de respaldo fijo, sin cifras, con la indicación de urgencias; `fuentes` vacías aunque alguna herramienta haya corrido antes del fallo. RF-33.
- D-13. `motivos` sin EPS devuelve los de Medellín. RF-25.
- D-14. Banco de sugerencias: dos preguntas por herramienta (`motivos` con y sin EPS por separado) que las herramientas pueden responder (tasa más alta → `ranking`, concentración → `motivos`, comparación → `comparar_eps` o `ranking`, cambio frente al año anterior → variación del panorama, qué hacer → `guia_reclamo`), sin cifras y sin pedir consejo médico ni legal. Alternativa descartada: preguntas que sugieran tutelas o tratamientos. Banco de sugerencias.
- D-15. Varias herramientas: van en el orden de su primera llamada exitosa, una vez cada una, sin repetir preguntas y con tope de 3; las llamadas con error (RF-19) no aportan preguntas. Alternativa descartada: priorizar la última herramienta (menos predecible). RF-34, RF-34b.
- D-16. Sin herramientas, o si faltan candidatas, se completa con las generales G-1 a G-4, en ese orden. Son cuatro para que siempre salgan 3 aunque se quite la que preguntó la persona. G-1 a G-3 son las del respaldo. RF-34b.
- D-17. Se quita la pregunta igual al último mensaje del usuario (sin distinguir mayúsculas y sin espacios al inicio y al final) y se completa con la siguiente candidata. `<nombre>` usa el nombre de la EPS que entrega el servicio en la primera llamada exitosa. RF-34a, RF-34b.

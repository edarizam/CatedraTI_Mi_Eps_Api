# Spec 006 — Guía de reclamo
Estado: implementada
Aprobada en modo autónomo por delegación de Andrés; pendiente de su revisión (tarea de Gerson, con su autorización).
Responsable: Gerson (la redacta y la implementa Andrés con autorización de Gerson; Juan José revisa la tabla de riesgo contra las circulares) · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: 002, 003

## Contexto y objetivo

Quien tiene un problema con su EPS no sabe cómo reclamar ni cuánto esperar (BRIEF, problema). El chat (007) debe poder orientar con una herramienta `guia_reclamo` cuyos plazos, pasos y fuentes salgan de funciones y no del modelo (constitución, principio 4). Esta spec define dos reglas puras del dominio, sin HTTP, sin archivos y sin IA:

- `clasificar_riesgo(situacion)`: aproxima el nivel de riesgo del reclamo (simple, priorizado o vital) y el plazo que tiene la EPS para resolverlo.
- `guia_reclamo(motivo, situacion)`: arma la guía con ese nivel y plazo, los pasos, los canales y soportes documentados, una nota con la indicación de urgencias y la tabla de plazos, el aviso de que no es consejo médico ni asesoría legal y las fuentes con enlace.

Fuentes de las reglas: sección "Riesgo y plazos" y tabla "Dominio" de `docs/proyecto/arquitectura.md`, reglas del agente de la misma página, `docs/proyecto/resumen.md` (plazos y enlaces de las circulares, límites), skill `reglas-de-datos` y la tarea 006 de `tareas/gerson.md`. La tabla de riesgo es una aproximación: la clasificación final la hace la EPS o Supersalud. Juan José la revisó contra el texto de las dos circulares el 4 de diciembre de 2026 (ver "Revisión de las circulares", R-1 a R-5): los niveles y los plazos no cambian; cambian la nota y la fuente de la circular de 2026. Modificado el 4 de diciembre de 2026 (Andrés, segundo cambio): la definición de riesgo vital de la Circular Externa 2023151000000010-5 (numeral 3.3) tiene un cuarto supuesto, el "rápido deterioro" sin el servicio, que faltaba en la `nota` y en la descripción de `riesgo_vital` del chat (R-6).

## Usuarios

- Equipo del back: la herramienta `guia_reclamo` del chat (007, Juan José) y el flujo guiado (010) llaman estas reglas.
- Indirectamente, quien usa el chat: recibe el nivel, el plazo, los pasos y las fuentes que producen estas reglas.

## Historias de usuario

- HU-1. Como persona a la que le niegan un medicamento, quiero saber a quién reclamar primero, qué guardar y cuándo puedo acudir a Supersalud, para no perder tiempo.
- HU-2. Como madre de un hijo menor de edad en riesgo vital, quiero saber que la EPS tiene un plazo más corto, para exigirlo.
- HU-3. Como integrante del back, quiero que el plazo y los pasos salgan de una sola regla probada, para que el chat nunca invente un plazo y la guarda de cifras (008) pueda verificarlo.
- HU-4. Como equipo, queremos que cada plazo lleve la circular de la que sale con su enlace, y que la guía diga que es una aproximación y no consejo médico ni asesoría legal.

## Definiciones

- **Persona afectada**: la persona cuya atención en salud motiva el reclamo (puede no ser quien escribe en el chat).
- **Situación**: seis datos de sí o no sobre la persona afectada, todos "no" si no se indican al crearla. "Sin datos" es una situación con los seis en "no":
  - `riesgo_vital`: la situación pone en riesgo inminente su vida o su integridad; incluye poder perder un miembro u órgano sin atención inmediata, el dolor extremo y una condición de salud que, sin el servicio que necesita en poco tiempo, puede empeorar rápido y poner en riesgo su integridad o incluso su vida (R-3, R-6). (Modificado el 4 de diciembre de 2026: se agrega el rápido deterioro, R-6.)
  - `menor_de_edad`: es menor de 18 años; incluye a niños, niñas y adolescentes (R-2).
  - `gestante`: está en embarazo.
  - `adulto_mayor`: es adulta mayor.
  - `discapacidad`: tiene alguna discapacidad.
  - `alto_costo`: tiene una enfermedad de alto costo.
- **Nivel**: `simple`, `priorizado` o `vital`; los mismos tres valores de la clasificación de riesgo de los datos (spec 003).
- **Plazo**: horas que tiene la EPS para resolver el reclamo según el nivel: 72, 48 o 24 horas según el riesgo, y 8 horas si se trata de un menor de edad en riesgo vital. Son horas corridas, no hábiles, contadas desde la radicación del reclamo (R-5). Se entrega como número (`plazo_horas`) y como texto (`plazo_texto`, `"72 horas"`).
- **Motivo**: un motivo general del catálogo de Supersalud tal como lo entrega el dominio desde la spec 003 (código, etiqueta corta y texto oficial), por ejemplo `102` "Negación de servicios o medicamentos". Es opcional.
- **Fuente normativa**: nombre de la circular y enlace. Solo se usan los enlaces documentados en `docs/proyecto/resumen.md` (el de F-2026 lo dio Juan José en R-4 y `resumen.md` lo adopta en este cambio):
  - **F-2023**: nombre `"Circular Externa 2023151000000010-5 de 2023"`, enlace `"https://normograma.supersalud.gov.co/compilacion/docs/circular_supersalud_20231510000000105_2023.htm"`.
  - **F-2026**: nombre `"Circular Externa 2026151000000007-5 de 2026"`, enlace `"https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf"`. Es el texto oficial publicado en el Diario Oficial No. 53.517 del 9 de junio de 2026 (R-4); reemplaza a la reseña de ConsultorSalud.

### Tabla de riesgo (`docs/proyecto/arquitectura.md`)

Se aplica la primera fila que se cumple, de arriba abajo:

| Fila | Situación | Nivel | Plazo |
| --- | --- | --- | --- |
| 1 | `riesgo_vital` y `menor_de_edad` | `vital` | 8 horas |
| 2 | `riesgo_vital` | `vital` | 24 horas |
| 3 | `menor_de_edad`, `gestante`, `adulto_mayor`, `discapacidad` o `alto_costo` (al menos uno) | `priorizado` | 48 horas |
| 4 | Ninguna de las anteriores | `simple` | 72 horas |

## Requisitos funcionales (EARS)

### Clasificación del riesgo

- RF-1: CUANDO la situación tiene `riesgo_vital` y `menor_de_edad`, EL SISTEMA devuelve nivel `vital` y plazo de 8 horas, sean cuales sean los otros cuatro datos.
- RF-2: CUANDO la situación tiene `riesgo_vital` y no `menor_de_edad`, EL SISTEMA devuelve nivel `vital` y plazo de 24 horas, sean cuales sean `gestante`, `adulto_mayor`, `discapacidad` y `alto_costo` (gestante en riesgo vital → 24 horas, no 8).
- RF-3: CUANDO la situación no tiene `riesgo_vital` y tiene al menos uno de `menor_de_edad`, `gestante`, `adulto_mayor`, `discapacidad` o `alto_costo`, EL SISTEMA devuelve nivel `priorizado` y plazo de 48 horas; tener varios no acorta el plazo (menor de edad y gestante → 48 horas).
- RF-4: CUANDO la situación no tiene ninguno de los seis datos, EL SISTEMA devuelve nivel `simple` y plazo de 72 horas.
- RF-5: EL SISTEMA toma como "no" todo dato que no se indique al crear la situación (una situación sin datos, con los seis en "no" → `simple`, 72 horas).
- RF-6: SI un dato de la situación no es sí o no (`None`, `1`, `"si"`), ENTONCES EL SISTEMA lo rechaza con un error del dominio.
- RF-6a: SI la situación recibida es `None` o no es una situación del dominio (un diccionario, un texto), ENTONCES EL SISTEMA la rechaza con un error del dominio.
- RF-7: EL SISTEMA no rechaza combinaciones contradictorias ni verifica lo declarado: aplica la tabla tal cual (`menor_de_edad` y `adulto_mayor` sin riesgo vital → `priorizado`, 48 horas).
- RF-8: EL SISTEMA escribe el plazo como `"<n> horas"`: `"72 horas"`, `"48 horas"`, `"24 horas"` y `"8 horas"`.
- RF-9: EL SISTEMA entrega con la clasificación sus fuentes normativas: F-2023 siempre y, solo cuando el plazo es de 8 horas, también F-2026, en ese orden.
- RF-10: EL SISTEMA usa en toda fuente exactamente el nombre y el enlace de F-2023 y F-2026 de "Definiciones", sin cambiar ni agregar caracteres. (Modificado el 4 de diciembre de 2026 por R-4: F-2026 se llama `"Circular Externa 2026151000000007-5 de 2026"` y su enlace es el del texto oficial; ninguna fuente contiene "ConsultorSalud" ni `consultorsalud.com`.)

### Guía de reclamo

- RF-11: CUANDO se pide la guía para una situación, EL SISTEMA entrega el mismo nivel, `plazo_horas` y `plazo_texto` que `clasificar_riesgo` para esa situación (RF-1 a RF-8), y rechaza con el mismo error los casos de RF-6 y RF-6a.
- RF-11a: EL SISTEMA exige siempre los dos datos de la guía, el motivo y la situación, sin valores por defecto: el motivo admite `null` ("sin motivo") y la situación sin datos se pasa como una situación con los seis en "no"; una llamada que omite cualquiera de los dos falla.
- RF-12: CUANDO se pide la guía sin motivo, EL SISTEMA devuelve como `texto` exactamente una de estas frases según la fila de la tabla:
  - Fila 1: `"El caso se aproxima a un reclamo de riesgo vital de un menor de edad: para ese nivel, el plazo de la EPS para resolverlo es de 8 horas."`
  - Fila 2: `"El caso se aproxima a un reclamo de riesgo vital: para ese nivel, el plazo de la EPS para resolverlo es de 24 horas."`
  - Fila 3: `"El caso se aproxima a un reclamo priorizado: para ese nivel, el plazo de la EPS para resolverlo es de 48 horas."`
  - Fila 4: `"El caso se aproxima a un reclamo simple: para ese nivel, el plazo de la EPS para resolverlo es de 72 horas."`
- RF-13: CUANDO se pide la guía con un motivo, EL SISTEMA antepone al `texto` de RF-12 `"Motivo del reclamo: <etiqueta>. "` y entrega la etiqueta en el campo `motivo`. Ejemplo con `102` y situación sin datos: `"Motivo del reclamo: Negación de servicios o medicamentos. El caso se aproxima a un reclamo simple: para ese nivel, el plazo de la EPS para resolverlo es de 72 horas."`
- RF-14: CUANDO se pide la guía con motivo `null`, EL SISTEMA entrega el campo `motivo` como `null`.
- RF-15: EL SISTEMA no cambia el nivel, el plazo, los pasos, los canales, los soportes, la nota, el aviso ni las fuentes según el motivo: con la misma situación, la guía sin motivo, con `102` y con `405` solo difiere en `motivo` y en el prefijo de `texto`.
- RF-16: SI el motivo no es un motivo general del dominio (un código suelto como `"102"` o un motivo específico), ENTONCES EL SISTEMA lo rechaza con un error del dominio.
- RF-17: CUANDO el nivel es `simple` o `priorizado`, EL SISTEMA entrega estos `pasos`, en este orden:
  1. `"Presentar el reclamo ante la EPS por sus canales de atención."`
  2. `"Guardar el número de radicado que entregue la EPS."`
  3. `"Si la EPS no resuelve el reclamo en <plazo_texto>, escalarlo ante Supersalud."` (`"… en 72 horas, …"` o `"… en 48 horas, …"`).
- RF-18: CUANDO el nivel es `vital` (8 o 24 horas), EL SISTEMA entrega como primer paso `"Acudir primero a urgencias."` y después los tres pasos de RF-17 con su plazo (`"… en 8 horas, …"` o `"… en 24 horas, …"`).
- RF-19: EL SISTEMA entrega siempre como `canales`, en este orden: `"Canales de atención de la EPS"` y `"Supersalud"`, sin teléfonos, correos, direcciones ni enlaces.
- RF-20: EL SISTEMA entrega siempre como `soportes` un solo elemento: `"Número de radicado del reclamo ante la EPS"`.
- RF-21: EL SISTEMA entrega siempre, en todos los niveles, como `nota` el texto `"Si hay riesgo para la vida o la integridad, acudir primero a urgencias, sin esperar el plazo del reclamo. Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, 24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. Los plazos se cuentan en horas corridas (incluye noches y fines de semana) desde que radicas el reclamo. Hay riesgo vital si la vida o la integridad de la persona afectada están en riesgo inminente; esto incluye que pueda perder un miembro u órgano sin atención inmediata, que tenga dolor extremo o que, sin el servicio que necesita en poco tiempo, su salud pueda empeorar rápido y poner en riesgo su integridad o incluso su vida. Sin riesgo vital, es priorizado si hay un riesgo para la integridad que no es inminente o si la persona afectada pertenece a una población vulnerable, por ejemplo, si es menor de edad, gestante, adulta mayor, tiene alguna discapacidad o una enfermedad de alto costo. En menores de edad, cuentan siempre como riesgo vital, entre otros, los trasplantados y quienes tienen enfermedades cardiovasculares, cáncer, enfermedades huérfanas, enfermedades respiratorias crónicas o VIH."`, para que una guía pedida sin datos de la situación no oculte la indicación de urgencias ni los plazos más cortos. En nivel vital se mantiene además el paso de urgencias de RF-18. (Modificado el 4 de diciembre de 2026: la tercera frase sale de R-5, literal; la quinta, de R-1; la sexta, de R-2. Las dos primeras frases no cambian. Modificado el 4 de diciembre de 2026, segundo cambio: se agrega la cuarta frase, "Hay riesgo vital si…", con los cuatro supuestos de riesgo vital de la circular de 2023, incluido el rápido deterioro, R-6; las demás frases no cambian.)
- RF-22: EL SISTEMA entrega siempre como `aviso` el texto `"La clasificación es una aproximación: la clasificación final la hace la EPS o Supersalud. Esta guía orienta y no es consejo médico ni asesoría legal."`
- RF-23: EL SISTEMA entrega siempre como `fuentes` de la guía F-2023 y F-2026, en ese orden, porque la `nota` menciona los plazos de las dos circulares.

### Límites del contenido

- RF-24: EL SISTEMA no incluye en `texto` (sin el prefijo del motivo), `pasos`, `canales`, `soportes`, `nota` ni `aviso` ninguna de estas palabras, sin distinguir mayúsculas: `tutela`, `demanda`, `abogado`, `derecho de petición`, `diagnóstico`, `tratamiento`, `medicamento`, `dosis`.
- RF-25: EL SISTEMA no incluye en `texto`, `pasos`, `canales`, `soportes`, `nota` ni `aviso` enlaces (`http`), correos (`@`) ni números distintos de 72, 48, 24 y 8; los únicos enlaces de la guía son los de `fuentes` (RF-10).

## Requisitos no funcionales

- RNF-1: Las dos reglas son puras: no leen archivos, variables de entorno, la fecha ni la hora; no importan FastAPI, la capa HTTP, la infraestructura ni LangChain; con la misma entrada devuelven siempre lo mismo, y sus resultados no se pueden modificar después de creados.
- RNF-2: No dependen de una EPS ni de un semestre: la guía es la misma para las seis EPS.
- RNF-3: Nombres de negocio en español sin tildes (`clasificar_riesgo`, `guia_reclamo`, `situacion`, `plazo_horas`); los textos para el usuario sí llevan tildes.
- RNF-4: Se reutilizan del dominio los tres niveles de la clasificación de riesgo, el motivo general y el error del dominio; no se copian.
- RNF-5: No se agregan dependencias. El contrato (`app/http/esquemas.py` y `openapi.json`) no cambia: esta spec no tiene endpoint.
- RNF-6: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` terminan sin errores.

## Casos límite

| Situación | Nivel | Plazo | Regla |
| --- | --- | --- | --- |
| Sin datos | `simple` | 72 horas | RF-4, RF-5 |
| Solo `riesgo_vital` | `vital` | 24 horas | RF-2 |
| `riesgo_vital` y `menor_de_edad` | `vital` | 8 horas | RF-1 |
| Los seis datos en sí | `vital` | 8 horas | RF-1 |
| `riesgo_vital` y `gestante` | `vital` | 24 horas | RF-2 |
| `riesgo_vital`, `menor_de_edad` y `gestante` | `vital` | 8 horas | RF-1 |
| `riesgo_vital`, `adulto_mayor` y `alto_costo` | `vital` | 24 horas | RF-2 |
| Solo `menor_de_edad` | `priorizado` | 48 horas | RF-3 |
| Solo `gestante`, solo `adulto_mayor`, solo `discapacidad` o solo `alto_costo` | `priorizado` | 48 horas | RF-3 |
| `menor_de_edad` y `gestante` | `priorizado` | 48 horas | RF-3 |
| `menor_de_edad` y `adulto_mayor` (contradictorio) | `priorizado` | 48 horas | RF-7 |
| `gestante` con valor `None`, `1` o `"si"` | error del dominio | — | RF-6 |
| Situación `None`, `{}` o `"vital"` en lugar de una situación del dominio | error del dominio | — | RF-6a |

- Guía con motivo `102` y `riesgo_vital` y `menor_de_edad` → `texto` `"Motivo del reclamo: Negación de servicios o medicamentos. El caso se aproxima a un reclamo de riesgo vital de un menor de edad: para ese nivel, el plazo de la EPS para resolverlo es de 8 horas."`; cuatro pasos, el primero `"Acudir primero a urgencias."` y el último con `"en 8 horas"`.
- Guía sin motivo y sin datos (motivo `null`, situación con los seis en "no") → `simple`, 72 horas; la `nota` igual empieza con la indicación de urgencias (RF-21).
- Guía pedida sin pasar el motivo (ni siquiera `null`) o sin pasar la situación → la llamada falla (RF-11a).
- Guía con un motivo de etiqueta `"Otro motivo"` (código no reconocido por la ACL) → `"Motivo del reclamo: Otro motivo. …"`; no es error.
- Guía con el motivo dado como texto `"102"` o como motivo específico → error del dominio (RF-16).
- La etiqueta del motivo `102` contiene "medicamentos": RF-24 no aplica al prefijo del motivo.
- Clasificación `simple`, `priorizado` o vital de 24 horas → `fuentes` solo F-2023; vital de 8 horas → F-2023 y F-2026 (RF-9). La guía siempre trae las dos (RF-23).
- Menor de edad con cáncer (u otra de las enfermedades de la sexta frase de la nota) para quien no se marca `riesgo_vital` → `priorizado`, 48 horas: la tabla solo usa los seis datos declarados; la `nota` informa que ese caso cuenta como riesgo vital. Con `riesgo_vital` marcado → `vital`, 8 horas (RF-1, RF-21).
- Riesgo para la integridad que no es inminente, sin ninguna de las cinco condiciones → `simple`, 72 horas: la situación no tiene un dato para ese riesgo; la `nota` informa que puede ser priorizado (RF-4, RF-21).
- Adulto (sin ninguna de las cinco condiciones) cuya salud puede empeorar rápido si no recibe pronto el servicio: con `riesgo_vital` marcado → `vital`, 24 horas (RF-2); sin marcarlo → `simple`, 72 horas, y la `nota` (cuarta frase) informa que ese caso cuenta como riesgo vital. La tabla no cambia: el rápido deterioro no es un dato nuevo, cabe en `riesgo_vital` (R-6). (Nuevo el 4 de diciembre de 2026.)
- La `nota` nueva cumple RF-24 y RF-25 en las 64 combinaciones: no tiene palabras prohibidas ni números distintos de 72, 48, 24 y 8 (por eso no cita años, leyes ni números de circular).

## Fuera de alcance

- Endpoint propio de la guía y cambios en el contrato HTTP.
- La herramienta `guia_reclamo` del chat, la extracción de la situación desde el texto del usuario y la traducción del código del motivo al motivo del dominio (007).
- Preguntas de opción múltiple, plan con fechas y cálculo de la fecha y hora de vencimiento del plazo (010).
- Teléfonos, correos, direcciones, sitios web o formularios de Supersalud o de las EPS; soportes distintos del número de radicado (D-7).
- Un dato propio en la situación para el riesgo no inminente para la integridad o para las enfermedades de menores que cuentan como riesgo vital: los niveles y los plazos no cambian y la `nota` los informa (R-1, R-2).
- Reclamos de gran impacto (también priorizados según la Circular Externa 2023151000000010-5, R-1): no tienen dato en la situación ni frase en la `nota`.
- Qué hacer si la EPS responde pero la respuesta no satisface, tutela, derecho de petición u otras acciones legales; cualquier orientación médica.
- Pasos, canales o plazos distintos según el motivo o según la EPS.
- Normas distintas de las dos circulares en `fuentes`: el concepto de Supersalud 1323481 de 2023 (R-5) y la Ley 1098 de 2006 (R-2) sustentan la revisión, pero la guía no los cita.

## Criterios de finalización

- Pruebas unitarias en verde para cada RF, con estos casos mínimos:
  - Una prueba por cada fila de la tabla de riesgo y por cada fila de la tabla de "Casos límite".
  - Una prueba que recorre las 64 combinaciones de los seis datos y comprueba nivel y plazo contra la tabla (RF-1 a RF-4, RF-7).
  - Situación sin datos → `simple`, 72 horas (RF-5); un dato `None`, `1` o `"si"` → error del dominio al crear la situación (RF-6); situación `None`, `{}` o `"vital"` → error del dominio en `clasificar_riesgo` y en `guia_reclamo` (RF-6a, RF-11).
  - `guia_reclamo` llamada sin el motivo o sin la situación falla, y con motivo `null` funciona (RF-11a).
  - `plazo_texto` de los cuatro plazos (RF-8); fuentes de la clasificación con 8 y con 24 horas, con nombre y enlace exactos (RF-9, RF-10).
  - Las cuatro frases de RF-12, el ejemplo de RF-13, `motivo` `null` sin motivo (RF-14) y la igualdad de RF-15 con `102` y `405`.
  - Motivo `"102"` (texto) y motivo específico → error (RF-16).
  - Pasos de los cuatro niveles y plazos, carácter por carácter (RF-17, RF-18); `canales`, `soportes`, `nota`, `aviso` y `fuentes` exactos en una guía de cada fila (RF-19 a RF-23).
  - Para las 64 combinaciones, sin motivo: ninguna palabra de RF-24 y ningún enlace, correo ni número fuera de 72, 48, 24 y 8 en los textos de RF-25.
  - Para las 64 combinaciones: la `nota` empieza con `"Si hay riesgo para la vida o la integridad, acudir primero a urgencias, sin esperar el plazo del reclamo. "` (RF-21), y en nivel vital el primer paso sigue siendo `"Acudir primero a urgencias."` (RF-18).
- Ninguna regla de esta spec importa módulos de `app/http/`, `app/infrastructure/`, `app/application/` ni LangChain (verificable con una prueba o con búsqueda en el código).
- `uv run ruff check .` y `uv run ruff format --check .` sin errores; las pruebas de 001 a 005 siguen en verde.
- La revisión de las circulares quedó resuelta por Juan José el 4 de diciembre de 2026 (R-1 a R-5, abajo); `MEMORY.md` ya no tiene la línea de R-1 a R-5 y el despliegue de la clave en Render solo espera a la spec 008.
- La tabla "Dominio" de `docs/proyecto/arquitectura.md` ya no marca `clasificar_riesgo` ni `guia_reclamo` como "(planeado)".
- Cambio del 4 de diciembre de 2026:
  - Pruebas con la `nota` de RF-21 y el nombre y el enlace de F-2026 de "Definiciones" carácter por carácter, en las pruebas de esta spec y en las de la spec 007 que los copian (fuentes del chat, RF-31 de 007).
  - Ningún archivo de `app/`, `tests/`, `docs/` ni `.claude/skills/` contiene "ConsultorSalud" ni `consultorsalud.com` (búsqueda sin distinguir mayúsculas).
  - `docs/proyecto/arquitectura.md` (sección "Riesgo y plazos"), `docs/proyecto/resumen.md` y la skill `reglas-de-datos` no dicen que la tabla de riesgo esté pendiente de revisión, dicen "menor de edad" (no "niño") para el plazo de 8 horas y `resumen.md` enlaza F-2026 con el enlace oficial.
- Segundo cambio del 4 de diciembre de 2026 (R-6, rápido deterioro):
  - Pruebas con la `nota` de RF-21 carácter por carácter (`test_partes_fijas`) y con la descripción de `riesgo_vital` de RF-26a de la spec 007 carácter por carácter (`test_esquema_guia_descripciones`); las pruebas de RF-24 y RF-25 siguen en verde en las 64 combinaciones con la nota nueva.
  - La `nota` y la descripción de `riesgo_vital` dicen "empeorar rápido"; la skill `reglas-de-datos` y la sección "Riesgo y plazos" de `docs/proyecto/arquitectura.md` nombran el rápido deterioro dentro de riesgo vital.
  - La tabla de riesgo, `_nivel_y_plazo`, los pasos, el aviso, las fuentes, la lista fija de `app/application/cifras.py` y `openapi.json` no cambian (la frase nueva no tiene números).

## Dudas abiertas

Ninguna bloquea el plan ni la implementación. Andrés pidió hacer la spec sin consultas y revisarla después: las dudas se resolvieron con la opción más conservadora y quedan abajo.

### Aclaraciones aplicadas (4 de diciembre de 2026, modo autónomo, opción recomendada)

- A-1. La `nota` empieza siempre con la indicación de urgencias, también fuera del nivel vital; el paso de urgencias del nivel vital se mantiene. RF-18, RF-21.
- A-2. `riesgo_vital` = riesgo para la vida o la integridad (lectura más amplia, hasta revisar la circular; confirmada en R-3). Definiciones, R-3.
- A-3. La `nota` aclara que el nivel priorizado aplica "sin riesgo vital". RF-21.
- A-4. Las frases de RF-12 dicen "para ese nivel, el plazo de la EPS para resolverlo es de <n> horas", porque el nivel es una aproximación. RF-12, RF-13.
- A-5. Situación `None` o que no sea del dominio → error; la guía exige motivo (admite `null`) y situación. RF-6a, RF-11, RF-11a.
- A-6. Depende también de 003 (el motivo general del dominio lo entrega la ACL).
- A-7. Texto exacto para `MEMORY.md` si la revisión de Juan José no llega antes de cerrar.

### Revisión de las circulares (resuelta por Juan José el 4 de diciembre de 2026)

`docs/proyecto/arquitectura.md` exigía revisar la tabla contra el texto de las circulares antes de publicar. Juan José revisó los textos oficiales el 4 de diciembre de 2026 y el cambio entra por `/sdd-change`: los niveles, los plazos y la condición `menor_de_edad` no cambian; cambian la `nota` (RF-21) y F-2026 (Definiciones, RF-10).

- R-1. Fila 3 (nivel priorizado): era una interpretación de "poblaciones vulnerables" de la Circular Externa 2023151000000010-5; faltaba confirmar que las cinco condiciones (menor de edad, gestante, adulto mayor, discapacidad, alto costo) son las de la circular y que no falta ninguna.
  - **Resuelta (4 de diciembre de 2026).** La circular define el reclamo priorizado como el que "involucra algún riesgo para la integridad de las personas o que afecte a poblaciones vulnerables" (también los de gran impacto), con máximo 48 horas, y no enumera las poblaciones vulnerables. Se mantienen las cinco condiciones en la tabla; la `nota` las presenta como ejemplos de poblaciones vulnerables y agrega que también es priorizado el riesgo para la integridad que no es inminente. RF-21, casos límite, fuera de alcance.
- R-2. Fila 1 (8 horas): `arquitectura.md` dice "menor de edad"; `resumen.md` y la skill `reglas-de-datos` dicen "niño".
  - **Resuelta (4 de diciembre de 2026).** La Circular Externa 2026151000000007-5 habla de "niños, niñas y adolescentes", que en Colombia son todos los menores de 18 años (Ley 1098 de 2006). `arquitectura.md` tiene razón ("menor de edad"); "niño" se corrige en `resumen.md` y en la skill `reglas-de-datos`. Para menores, la circular cuenta siempre como riesgo vital las cohortes de trasplantados, enfermedades cardiovasculares, cáncer, enfermedades huérfanas, respiratorias crónicas y VIH (lista no exhaustiva); la `nota` lo agrega. Definiciones, RF-21.
- R-3. Riesgo vital: `arquitectura.md` dice "riesgo para la vida"; la skill `reglas-de-datos` agrega "o la integridad".
  - **Resuelta (4 de diciembre de 2026).** Confirmado: "riesgo inminente para la vida o para la integridad" (incluye perder un miembro u órgano o dolor extremo). La lectura amplia de la spec es correcta; no cambia la clasificación. Definiciones.
- R-4. Enlace de la Circular Externa 2026151000000007-5: el repositorio solo tenía una reseña de ConsultorSalud.
  - **Resuelta (4 de diciembre de 2026).** F-2026 pasa a llamarse `"Circular Externa 2026151000000007-5 de 2026"` (sin "reseña de ConsultorSalud") con el enlace del Diario Oficial No. 53.517 (9 de junio de 2026): `https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf`. Definiciones, RF-10, D-8.
- R-5. Desde cuándo corre el plazo y si son horas calendario o hábiles.
  - **Resuelta (4 de diciembre de 2026).** Horas corridas, no hábiles (concepto de Supersalud 1323481 de 2023: "horas de corrido y no como horas hábiles"), contadas desde la radicación (así lo dicen expresamente para 72 horas y para las 8 horas de menores). La `nota` agrega literal: "Los plazos se cuentan en horas corridas (incluye noches y fines de semana) desde que radicas el reclamo." Definiciones, RF-21.
- R-6. (4 de diciembre de 2026, Andrés: "corrige el rápido deterioro ahora".) R-3 confirmó la lectura amplia, pero la `nota` no definía riesgo vital y la descripción de `riesgo_vital` para el modelo solo nombraba perder un miembro u órgano y el dolor extremo.
  - **Resuelta (4 de diciembre de 2026).** Verificado en el numeral 3.3 de la Circular Externa 2023151000000010-5 (F-2023): el reclamo de riesgo vital ("riesgo inminente para la vida o para la integridad") incluye cuatro supuestos: (1) una condición clínica que representa riesgo vital; (2) alta probabilidad de perder un miembro u órgano sin atención inmediata; (3) dolor extremo según el sistema de clasificación; (4) quien "manifiesta una condición en salud que de no recibir el servicio requerido en el corto plazo, podría presentar un rápido deterioro que pone en riesgo la integridad de la persona e incluso ocasionar la muerte". El cuarto faltaba. La `nota` agrega una cuarta frase con los cuatro supuestos en español sencillo ("rápido deterioro" → "empeorar rápido"; "corto plazo" → "en poco tiempo") y la descripción de `riesgo_vital` de 007 (RF-26a) también. Niveles, plazos, tabla y fuentes no cambian (la frase viene de F-2023, que la guía ya cita). Definiciones, RF-21, casos límite; RF-26a de 007.

### Decisiones tomadas sin consulta (revisar)

- D-1. Firma de la guía. (a) `guia_reclamo(motivo, situacion)` con el motivo opcional (elegida: es la firma acordada en `arquitectura.md` y la que usará la herramienta de 007; con el motivo opcional también cumple la semilla `guia_reclamo(situacion)`, y el motivo no inventa contenido porque solo nombra la etiqueta); (b) solo `guia_reclamo(situacion)`, como la semilla de `tareas/gerson.md` (se aparta de `arquitectura.md` y de 007); (c) pasos o soportes distintos por motivo (no hay fuente documentada). RF-13 a RF-16.
- D-2. Forma de la situación. (a) Seis datos de sí o no, "no" si no se indican (elegida: la app "aproxima el nivel con preguntas directas"; el dominio no interpreta texto libre); (b) edad en años (el umbral de "adulto mayor" no está documentado); (c) admitir "no sé" como tercer valor (no cambia la tabla y complica el contrato de la herramienta). Definiciones, RF-5, RF-6.
- D-3. Combinaciones. (a) Gana la primera fila de la tabla, es decir el plazo más corto; las 8 horas solo aplican a menores de edad en riesgo vital, no a gestantes ni a otros grupos (elegida: lo documentado de la circular de 2026 solo habla de menores en riesgo vital); (b) acumular condiciones para acortar el plazo (no está documentado). RF-1 a RF-3.
- D-4. Contradicciones (`menor_de_edad` y `adulto_mayor`). (a) Se aplica la tabla sin rechazar (elegida: el dominio no puede verificar lo declarado y un error dejaría al chat sin guía); (b) error del dominio. RF-7.
- D-5. Motivo como entidad del dominio. (a) El motivo general del dominio (código, etiqueta, texto oficial) (elegida: las etiquetas viven en la ACL y el dominio no debe conocerlas por código); (b) el código como texto, que obligaría al dominio a leer el catálogo; (c) aceptar también motivos específicos (no pedido). RF-13, RF-16.
- D-6. Redacción. (a) Pasos en infinitivo y frases impersonales (elegida: no obliga a elegir entre "tú" y "usted"; Gemini redacta la respuesta final); (b) segunda persona. El paso "Acudir primero a urgencias." solo va en nivel vital, como piden las reglas del agente de `arquitectura.md`. Excepción (4 de diciembre de 2026): la frase de R-5 en la `nota` va en segunda persona ("desde que radicas el reclamo") porque Juan José la dio literal. RF-12, RF-17, RF-18, RF-21.
- D-7. Canales y soportes. (a) Solo lo documentado: la EPS y Supersalud como canales, el número de radicado como soporte, sin teléfonos, sitios ni formularios (elegida: `arquitectura.md` pide "canales y soportes", pero el repositorio no documenta ninguno concreto); (b) omitir los campos `canales` y `soportes` (se aparta de `arquitectura.md`); (c) agregar contactos sin fuente (prohibido). RF-19, RF-20, RF-25.
- D-8. Enlace de la circular de 2026. (a) El enlace literal de `resumen.md` con el nombre marcado "(reseña de ConsultorSalud)" (elegida: no se inventan enlaces y no se presenta una reseña como texto oficial); (b) sin enlace para esa circular; (c) buscar el enlace oficial (no está en el repositorio). RF-10, R-4. **Reemplazada por R-4 (4 de diciembre de 2026):** F-2026 usa el texto oficial.
- D-9. Nota con la tabla completa. (a) Toda guía trae la misma nota con los cuatro plazos y las condiciones de "priorizado" (elegida: si el chat pide la guía sin conocer la situación, la persona ve que podría tener un plazo más corto); (b) solo el plazo calculado. Por eso la guía siempre cita las dos circulares. RF-21, RF-23.
- D-10. Sin semestre. (a) Los plazos son normativos, no estadísticas: llevan su circular como fuente en lugar de semestre (elegida); (b) agregar un semestre sin sentido para la guía. Nota para 007 y 008.
- D-11. Aviso fijo. (a) Un aviso constante en toda guía con la aproximación y "no es consejo médico ni asesoría legal", tomado de `arquitectura.md` y `resumen.md` (elegida); (b) dejar el aviso al prompt del chat (no sería verificable en el dominio). RF-22.

### Notas para el plan

- Skill a cargar: `reglas-de-datos`. Reutilizar `Clasificacion` de `app/domain/conteos.py`, `Motivo` y `ErrorDominio`; no hay que crear un error nuevo.
- `app/domain/metadatos.py` ya tiene una entidad `Fuente` (nombre y licencia); la fuente normativa (nombre y enlace) necesita otro nombre o un módulo propio para no confundirlas.
- Para 007: la herramienta traduce el código del motivo a `Motivo` con el repositorio y arma la situación con los datos que el usuario dijo; si no los dijo, quedan en "no" y la `nota` muestra los plazos más cortos. La guía no tiene semestre (D-10): la regla de 008 "siempre dice el semestre" no aplica a respuestas que solo usan `guia_reclamo`; los números 72, 48, 24 y 8 y los de las circulares vienen en el resultado de la herramienta, así que la guarda de cifras de 008 los encuentra.
- La fila "`guia_reclamo(motivo, situacion)` (planeado)" de la tabla "Dominio" de `arquitectura.md` se actualiza al cerrar la spec (quitar "planeado").
- Cambio del 4 de diciembre de 2026 (R-1 a R-5): solo cambian los textos de `NOTA` y de la fuente de 2026 y las pruebas que los copian (006 y 007); `_nivel_y_plazo`, los pasos, el aviso y el contrato HTTP no cambian. La `nota` es más larga (unos 800 caracteres): RF-28a de 007 ya admite respuestas de más de 1.000 caracteres.
- Segundo cambio del 4 de diciembre de 2026 (R-6): solo cambian `NOTA` (frase nueva entre "Los plazos se cuentan…" y "Sin riesgo vital…"), la descripción de `riesgo_vital` en `app/application/herramientas_chat.py` y las pruebas que copian esos textos; la `nota` pasa de unos 830 a unos 1.130 caracteres. Riesgo a vigilar: con la frase del rápido deterioro el modelo puede marcar `riesgo_vital` más seguido (ya pasa a veces, `MEMORY.md`); la descripción exige "en poco tiempo" y "empeorar rápido" para acotarlo.

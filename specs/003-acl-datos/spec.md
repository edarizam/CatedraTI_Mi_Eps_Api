# Spec 003 — ACL de datos
Estado: implementada
Responsable: Gerson (la trabaja Andrés, que también es su pareja de revisión) · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: 002

## Contexto y objetivo

El panorama (004), la ficha y los metadatos (005) y las herramientas del chat (007) necesitan las cifras de `data/processed/` ya convertidas en objetos del dominio (002), sin conocer los nombres de columnas ni las rarezas de los archivos. Esta spec define la capa anticorrupción (ACL): un puerto de datos en la capa de aplicación y un adaptador que, al arrancar la API, lee los siete archivos de la carpeta `DATOS_DIR`, los valida, los traduce al dominio y los deja en memoria. Si los datos están rotos, la API no arranca y el mensaje dice qué archivo, qué fila y qué campo fallan, sin copiar el contenido de los datos.

Fuentes: secciones "Manejo de los datos", "Dominio" y "ACL" de `docs/proyecto/arquitectura.md`; `docs/proyecto/datos.md`; `data/README.md` (versión 2, con supresión complementaria); `docs/ejemplos/`; `scripts/limpiar.py` (forma en que se escriben los archivos).

## Usuarios

- Equipo del back: usa el puerto desde los servicios de 004, 005 y 007.
- Quien actualiza los datos (Gerson): sabe al arrancar si los archivos nuevos están bien.
- Indirectamente, quien usa la app: nunca ve un dato suprimido convertido en 0.

## Historias de usuario

- HU-1. Como integrante del back, quiero pedir indicadores, meses, motivos, riesgo y metadatos sin conocer los archivos, para que los servicios solo apliquen reglas del dominio.
- HU-2. Como responsable de los datos, quiero que la API no arranque si falta un archivo, un campo o si las cifras no cuadran, con un mensaje que diga dónde está el problema.
- HU-3. Como responsable de privacidad, quiero que un conteo de 1 a 4 nunca salga de la API ni aparezca en un log, y que una celda ausente no se convierta en 0.
- HU-4. Como persona que usa la app, quiero ver cada motivo con una etiqueta corta y entendible.

## Definiciones

- **Carpeta de datos**: la ruta de `DATOS_DIR` (por defecto `data/processed`).
- **Los siete archivos**, en este orden: `eps_semestre.json`, `eps_mes.json`, `motivos.json`, `motivos_especificos.json`, `riesgo.json`, `catalogo_motivos.json` y `meta.json`. Los seis primeros son listas de filas (cada fila es un objeto JSON); `meta.json` es un objeto.
- **Entero estricto**: un número JSON entero. No valen el texto `"5"`, los booleanos `true`/`false` ni el número con decimales `5.0`.
- **Conteo suprimido**: `reclamos` con valor `null`; significa "menos de 5" (spec 002), nunca 0.
- **Valor tal como viene**: el `reclamos` del archivo antes de que la API oculte los conteos de 1 a 4 (RF-15).
- **Celda ausente**: una combinación (semestre, EPS, motivo o clasificación) que no tiene fila en el archivo. Por la supresión complementaria puede ocultar un conteo de 5 o más, o un 0 real; no se sabe cuál, así que no es 0 ni `null`.
- **Semestres disponibles**: los semestres que aparecen en `eps_semestre.json`, de más antiguo a más reciente. Con los datos v2: `2025-S1`, `2025-S2`, `2026-S1`.
- **Periodo**: `AAAA-MM`; pertenece a `AAAA-S1` si el mes es 01 a 06 y a `AAAA-S2` si es 07 a 12.
- **Clave de fila**: `eps_semestre` (semestre, eps_id); `eps_mes` (periodo, eps_id); `motivos` (semestre, eps_id, cod_motgen); `motivos_especificos` (semestre, eps_id, cod_motesp); `riesgo` (semestre, eps_id, clasificacion); `catalogo_motivos` (cod_motesp).
- **Puerto `RepositorioDatos`**: la interfaz que usan los servicios para pedir datos (D-1). Vive en la capa de aplicación junto con sus dos errores de consulta (RF-26): `EpsDesconocida` y `SemestreNoDisponible`.
- **Metadatos** y **Fuente**: tipos puros del dominio con los datos de `meta.json` (RF-39).

### Campos obligatorios por archivo

| Archivo | Campo: tipo |
| --- | --- |
| `eps_semestre.json` | `semestre`, `eps_id`, `eps_nombre`: texto; `reclamos`: entero estricto ≥ 0 o `null`; `afiliados`: entero estricto; `tasa_10k`: número (no booleano ni texto) o `null` |
| `eps_mes.json` | `periodo`, `eps_id`: texto; `reclamos`: entero estricto ≥ 0 o `null`; `tasa_10k`: número o `null` |
| `motivos.json` | `semestre`, `eps_id`, `cod_motgen`, `motivo`: texto; `reclamos`: entero estricto ≥ 0 o `null` |
| `motivos_especificos.json` | `semestre`, `eps_id`, `cod_motgen`, `cod_motesp`, `motivo_especifico`: texto; `reclamos`: entero estricto ≥ 0 o `null` |
| `riesgo.json` | `semestre`, `eps_id`, `clasificacion`: texto; `reclamos`: entero estricto ≥ 0 o `null` |
| `catalogo_motivos.json` | `cod_motgen`, `motivo_general`, `cod_motesp`, `motivo_especifico`: texto |
| `meta.json` | `territorio`, `desde`, `hasta`, `afiliados_descargados`: texto; `filas_leidas`: entero estricto ≥ 0; `fuentes`: lista de al menos un objeto con `nombre` y `licencia` (texto) |

"Obligatorio" significa que la clave debe estar; donde se admite `null`, la clave igual debe estar presente. Los campos extra se ignoran.

### Etiquetas cortas de los motivos generales (por código oficial)

| `cod_motgen` | Etiqueta |
| --- | --- |
| 101 | Demora en servicios o entregas |
| 102 | Negación de servicios o medicamentos |
| 103 | Demora en autorizaciones |
| 201 | Demora en la atención médica |
| 202 | Trato del personal de salud |
| 301 | Instalaciones |
| 302 | Logística |
| 401 | Información recibida |
| 402 | Líneas de atención |
| 403 | Trato del personal administrativo |
| 404 | Trámites administrativos |
| 405 | Pago de incapacidades y licencias |

Es la tabla de `docs/proyecto/arquitectura.md`, unida por código y no por texto (cada texto oficial corresponde a un solo código en `catalogo_motivos.json`).

## Requisitos funcionales (EARS)

### Carga al arrancar: archivos y forma

- RF-1: CUANDO la API arranca, EL SISTEMA lee una sola vez los siete archivos de la carpeta de datos, los valida con RF-2 a RF-16 y deja el resultado en memoria; ninguna consulta posterior lee archivos (si se borran los archivos después de arrancar, las consultas siguen respondiendo igual).
- RF-2: SI falta alguno de los siete archivos, ENTONCES la API no arranca y el error contiene la ruta del primer archivo que falta (en el orden de "Los siete archivos") y el texto `el archivo no existe`.
- RF-3: SI un archivo no es JSON válido en UTF-8, ENTONCES la API no arranca y el error contiene la ruta y el texto `no es JSON válido`.
- RF-4: SI un archivo de filas no es una lista, o `meta.json` no es un objeto, ENTONCES la API no arranca y el error contiene la ruta y el texto `forma inesperada`.
- RF-5: SI un elemento de un archivo de filas no es un objeto JSON (`5`, `"x"`, `[]`, `null`), ENTONCES la API no arranca y el error contiene el nombre del archivo, la posición del elemento (desde 0) y el texto `la fila no es un objeto`.
- RF-6: SI `eps_semestre.json` o `catalogo_motivos.json` es una lista vacía, ENTONCES la API no arranca y el error contiene el nombre del archivo y el texto `no tiene filas` (sin filas en `eps_semestre.json` no hay ningún semestre disponible). Las listas vacías de `motivos.json`, `motivos_especificos.json` y `riesgo.json` son válidas (todo suprimido); `eps_mes.json` vacío falla por RF-12.

### Carga al arrancar: campos y valores

- RF-7: SI a una fila, o a `meta.json`, le falta un campo obligatorio o un campo tiene otro tipo (tabla "Campos obligatorios", con enteros estrictos), ENTONCES la API no arranca y el error contiene el nombre del archivo, la posición de la fila (si es un archivo de filas), el nombre del campo y el tipo esperado (`eps_mes.json`, fila 7, campo `reclamos`, se esperaba entero o null).
- RF-8: EL SISTEMA valida `eps_id` (una de las seis EPS), `semestre` (`AAAA-S1` o `AAAA-S2`) y `reclamos` (entero estricto ≥ 0 o `null`) en todos los archivos que tienen esos campos, y `periodo` (`AAAA-MM` con mes de 01 a 12) en `eps_mes.json`; SI un valor no cumple, ENTONCES la API no arranca y el error contiene archivo, fila y campo.
- RF-9: SI unos `afiliados` son menores que 1.000, ENTONCES la API no arranca y el error contiene archivo, fila y campo.
- RF-10: SI una `clasificacion` de `riesgo.json` no es `RIESGO VITAL`, `PRIORIZADO` ni `SIMPLE`, ENTONCES la API no arranca y el error contiene archivo, fila y campo.
- RF-11: SI dos filas de un archivo tienen la misma clave de fila, ENTONCES la API no arranca y el error contiene el archivo, las dos posiciones y la clave repetida.

### Carga al arrancar: coherencia entre archivos

- RF-12: SI en `eps_semestre.json` falta alguna de las seis EPS en un semestre disponible, o en `eps_mes.json` falta alguno de los seis meses de un semestre disponible para alguna EPS, ENTONCES la API no arranca y el error nombra el semestre o periodo y la EPS que falta.
- RF-13: SI un `periodo` de `eps_mes.json` o un `semestre` de `motivos.json`, `motivos_especificos.json` o `riesgo.json` pertenece a un semestre que no está entre los disponibles, ENTONCES la API no arranca y el error contiene archivo, fila y el semestre.
- RF-14: SI un `cod_motesp` de `motivos_especificos.json` está en `catalogo_motivos.json` con un `cod_motgen` distinto del de la fila, ENTONCES la API no arranca y el error contiene archivo, fila, el `cod_motesp` y los dos `cod_motgen`. Un `cod_motesp` que no está en el catálogo no se cruza (RF-34).
- RF-15: CUANDO un `reclamos` de cualquier archivo trae un valor de 1 a 4, EL SISTEMA lo guarda como `null` y registra un aviso con el archivo, la posición y el campo, sin el valor; la API arranca.
- RF-16: EL SISTEMA hace todas las comprobaciones de sumas (RF-17 a RF-20) con los valores tal como vienen, antes de aplicar RF-15, y solo cuando el total contra el que se compara no es `null`. Los mensajes de esas comprobaciones nombran el archivo, la EPS, el semestre (y el código si aplica) y no escriben ninguna suma ni total.
- RF-17: CUANDO los seis meses de una EPS en un semestre y su total semestral no son `null`, EL SISTEMA comprueba que la suma de los meses sea igual al total; SI no lo es, ENTONCES la API no arranca con el texto `la suma mensual no coincide con el semestre`.
- RF-18: CUANDO algún mes de una EPS en un semestre es `null`, EL SISTEMA comprueba que la suma de los meses no `null` sea menor o igual al total semestral; SI no lo es, ENTONCES la API no arranca con el texto `la suma mensual supera el semestre`.
- RF-19: SI la suma de los `reclamos` de `motivos.json`, o la de `riesgo.json`, para una EPS en un semestre supera los `reclamos` de esa EPS y semestre en `eps_semestre.json`, ENTONCES la API no arranca con el texto `la suma supera el total de la EPS` y el nombre del archivo.
- RF-20: SI la suma de los `reclamos` de los motivos específicos de un motivo general (misma EPS, semestre y `cod_motgen`) supera los `reclamos` de la fila de ese motivo general en `motivos.json`, ENTONCES la API no arranca con el texto `los específicos superan su motivo general`. Si la fila del motivo general no existe, no se compara.
- RF-21: SI en `meta.json` `desde` o `hasta` no tiene la forma `AAAA-MM` con mes de 01 a 12, o `desde` no es el primer periodo de `eps_mes.json`, o `hasta` no es el último, ENTONCES la API no arranca y el error contiene `meta.json` y el campo.

### Errores de carga y privacidad

- RF-22: CUANDO la carga falla, EL SISTEMA registra en el log un mensaje que empieza con `No se pudo arrancar la API` seguido del error, y la API no queda escuchando peticiones.
- RF-23: EL SISTEMA solo escribe en los errores y avisos de carga el archivo, la posición, el campo, la clave de fila, los códigos y textos de clave (`eps_id`, `semestre`, `periodo`, `cod_motgen`, `cod_motesp`) y el tipo esperado; nunca un número de `reclamos` o `afiliados`, una fila, una lista, un objeto ni el valor de entrada que recibió el validador.
- RF-24: EL SISTEMA cumple RF-23 en toda la salida de un fallo de carga: el mensaje, el log, el traceback y cualquier excepción encadenada.

### Traducción al dominio

- RF-25: EL SISTEMA entrega los semestres disponibles como semestres del dominio, de más antiguo a más reciente (`2025-S1`, `2025-S2`, `2026-S1` con los datos v2).
- RF-26: SI una consulta recibe una EPS que no es de las seis (`epm`), ENTONCES EL SISTEMA responde con el error `EpsDesconocida`, que lleva el id como dato; SI recibe un semestre que no está entre los disponibles (`2024-S1`), ENTONCES responde con el error `SemestreNoDisponible`, que lleva el código como dato. Ambos son distintos de los errores de carga y de `ErrorDominio`, y viven junto al puerto en la capa de aplicación, para que 004 y 005 los traduzcan a 400 o 404 sin importar infraestructura.
- RF-27: CUANDO se piden las EPS de un semestre disponible, EL SISTEMA devuelve las seis EPS del dominio en el orden `sura`, `savia`, `salud-total`, `nueva-eps`, `sanitas`, `coosalud`, cada una con el `eps_nombre` y los `afiliados` de su fila en ese semestre.
- RF-28: CUANDO se piden los indicadores de un semestre disponible, EL SISTEMA devuelve un indicador del dominio por cada EPS (orden de RF-27) con los `reclamos` cargados; la tasa la calcula el dominio (spec 002, RF-1) y el campo `tasa_10k` del archivo no se usa. Ejemplo: Savia Salud en `2026-S1` → reclamos 21.736 y tasa 440,876… (no 440,9).
- RF-29: SI los `reclamos` cargados son `null`, ENTONCES EL SISTEMA entrega reclamos `null` y tasa `null`, nunca 0; lo mismo vale para meses, motivos, motivos específicos y riesgo.
- RF-30: CUANDO se pide la serie mensual de una EPS, EL SISTEMA devuelve todos sus meses en orden cronológico (18 con los datos v2), cada uno con su periodo, el semestre al que pertenece (`2025-03` → `2025-S1`, `2025-07` → `2025-S2`), sus `reclamos` (entero o `null`) y la tasa calculada por el dominio con los afiliados de la EPS en ese semestre.

### Motivos

- RF-31: CUANDO se piden los motivos generales de una EPS en un semestre disponible, EL SISTEMA devuelve solo las filas de `motivos.json`, cada una con código oficial, etiqueta corta (tabla "Etiquetas cortas"), texto oficial (campo `motivo` de la fila) y `reclamos`, ordenadas de más a menos reclamos, con empate por código ascendente y las filas con `reclamos` `null` al final. Ejemplo: Coosalud `2025-S1`, código 101 → etiqueta `Demora en servicios o entregas`, 546 reclamos.
- RF-32: CUANDO se piden los motivos específicos de una EPS en un semestre disponible, EL SISTEMA devuelve solo las filas de `motivos_especificos.json`, cada una con su código específico, el código del motivo general, la etiqueta (RF-33), el texto oficial (campo `motivo_especifico` de la fila) y `reclamos`, con el orden de RF-31 (empate por código específico ascendente).
- RF-33: EL SISTEMA forma la etiqueta de un motivo específico con el `motivo_especifico` de su fila en `catalogo_motivos.json`, en formato de oración: primera letra en mayúscula y el resto en minúscula, conservando tildes (`FALTA DE OPORTUNIDAD EN LAS CITAS O CONSULTAS` → `Falta de oportunidad en las citas o consultas`).
- RF-34: SI un `cod_motgen` de `motivos.json` no está en la tabla de etiquetas, o un `cod_motesp` de `motivos_especificos.json` no está en `catalogo_motivos.json`, ENTONCES EL SISTEMA usa la etiqueta `Otro motivo`, conserva el texto oficial de la fila, registra al cargar un solo aviso por archivo y código (con el archivo y el código) y la API arranca.
- RF-35: EL SISTEMA no completa las celdas ausentes de motivos, motivos específicos ni riesgo: un motivo o una clasificación sin fila no aparece en la respuesta, ni con 0 ni con `null`.
- RF-36: CUANDO una EPS válida en un semestre disponible no tiene filas en `motivos.json`, `motivos_especificos.json` o `riesgo.json`, EL SISTEMA devuelve una lista vacía para esa consulta, sin error.

### Riesgo

- RF-37: EL SISTEMA traduce la clasificación `RIESGO VITAL` → `vital`, `PRIORIZADO` → `priorizado` y `SIMPLE` → `simple`.
- RF-38: CUANDO se pide el riesgo de una EPS en un semestre disponible, EL SISTEMA devuelve solo las clasificaciones con fila, en el orden `simple`, `priorizado`, `vital`, cada una con sus `reclamos`. Ejemplos: Nueva EPS `2025-S1` → simple 10.554, priorizado 6.006, vital 30; Coosalud `2025-S1` → solo simple 995.

### Metadatos

- RF-39: CUANDO se piden los metadatos, EL SISTEMA devuelve un objeto del dominio con territorio, desde, hasta, filas leídas, fecha de descarga de afiliados y la lista de fuentes, cada una como objeto del dominio con nombre y licencia, en el orden del archivo. Con los datos v2: `Medellín (05001)`, `2025-01`, `2026-06`, 3.293.183 filas, `2026-12-01` y dos fuentes (`CC BY 4.0` y `CC BY-SA 4.0`).
- RF-40: CUANDO se pide `GET /api/v1/salud`, EL SISTEMA sigue devolviendo como `version` el `hasta` de los metadatos (`2026-06`); la respuesta no cambia.

## Requisitos no funcionales

- RNF-1: El puerto vive en la capa de aplicación como `typing.Protocol` y solo nombra tipos del dominio y sus dos errores de consulta; los servicios lo reciben inyectado.
- RNF-2: Fuera del adaptador de datos ningún nombre de columna de los archivos (`cod_motgen`, `cod_motesp`, `eps_nombre`, `tasa_10k`, `clasificacion`…) se usa como clave de datos, y ningún valor crudo de columna (`RIESGO VITAL`, `PRIORIZADO`) aparece en el dominio ni en la aplicación. Que un nombre coincida con una regla o un parámetro del negocio (la función `tasa_10k` del dominio, el parámetro `eps_id` del puerto) no cuenta.
- RNF-3: El dominio sigue puro: las entidades nuevas (motivo, motivo específico, clasificación de riesgo, mes, metadatos y fuente) no importan Pydantic, FastAPI ni LangChain.
- RNF-4: No se agregan dependencias (Pydantic ya está).
- RNF-5: El contrato (`app/http/esquemas.py` y `openapi.json`) no cambia.
- RNF-6: Las pruebas de validación usan carpetas temporales con archivos mínimos; solo las pruebas marcadas "datos reales" leen `data/processed/`.
- RNF-7: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` terminan sin errores.

## Casos límite

- Carpeta vacía → error de RF-2 con `eps_semestre.json`.
- `eps_semestre.json` con `[]` → error de RF-6; `riesgo.json` con `[]` → carga bien y el riesgo de toda EPS es una lista vacía (RF-36).
- `eps_mes.json` con un elemento `5` en la posición 2 → error de RF-5 con la posición 2.
- `reclamos: "5"`, `reclamos: true` o `reclamos: 5.0` → error de RF-7; `afiliados: "493017"` → error de RF-7.
- Fila de `eps_mes.json` sin la clave `reclamos` → error de RF-7 (la clave es obligatoria aunque el valor pueda ser `null`).
- `reclamos: null` en `eps_semestre.json` → indicador con reclamos y tasa `null` (RF-29) y no se comprueban sus sumas (RF-16).
- `reclamos: 3` en `motivos.json` → se guarda `null` y hay un aviso sin el 3 (RF-15); las sumas usan el 3 (RF-16).
- `reclamos: -1`, `eps_id: "epm"` o `semestre: "2026-S3"` en `riesgo.json` → error de RF-8.
- `periodo: "2026-13"` → error de RF-8. `afiliados: 999` → error de RF-9.
- `clasificacion: "VITAL"` → error de RF-10.
- `semestre: "2024-S1"` (bien formado pero no disponible) en `motivos.json` → error de RF-13.
- Seis meses que suman 1 menos que el semestre → error de RF-17; un mes `null` y el resto suma más que el semestre → error de RF-18; si suma menos o igual → carga bien.
- Motivos o riesgo que suman menos que el total de la EPS → normal por la supresión complementaria; si suman más → error de RF-19.
- Específicos del 101 que suman más que la fila 101 de `motivos.json` → error de RF-20.
- Fila de `motivos_especificos.json` con `cod_motesp` `10201` y `cod_motgen` `101` → error de RF-14 (el catálogo lo pone en el 102). Con los datos v2 y `docs/ejemplos/` todos los cruces coinciden (por ejemplo `10101`→`101`, `10201`→`102`).
- Motivo general con código `999` en tres filas → etiqueta `Otro motivo` en las tres y un solo aviso (RF-34).
- `cod_motesp` `99999` (no está en el catálogo) → etiqueta `Otro motivo`, su texto de la fila y sin cruce de RF-14.
- `meta.json` con `hasta: "junio"` → error de RF-21; con `hasta: "2026-05"` y el último mes de `eps_mes.json` en `2026-06` → error de RF-21; con `fuentes: []` → error de RF-7.
- Coosalud y Sanitas con solo `SIMPLE` → riesgo con una sola clasificación (RF-38), sin `priorizado` ni `vital` en 0.
- EPS válida y semestre disponible sin filas de motivos → lista vacía (RF-36); EPS `epm` → `EpsDesconocida`; semestre `2024-S1` → `SemestreNoDisponible` (RF-26). Quien calcula la variación consulta antes los semestres disponibles.
- Afiliados distintos para la misma EPS en dos semestres → se usan los de cada semestre (RF-27); hoy son iguales.

## Fuera de alcance

- La supresión complementaria: la API confía en que `scripts/limpiar.py` ya la aplicó y no comprueba si una resta permite deducir un conteo oculto. Solo oculta los 1 a 4 que lleguen (RF-15) y comprueba las sumas de RF-17 a RF-20.
- Sumar las seis EPS para el total de Medellín, elegir el top 5 de motivos, calcular porcentajes y textos formateados (spec 004 y 005).
- Decidir cómo se muestra una celda ausente en pantalla o en el chat (004, 005 y 007).
- Rutas HTTP nuevas y cambios en el contrato.
- Comparar el `tasa_10k` del archivo con la tasa del dominio.
- Regenerar los datos o cambiar `scripts/limpiar.py`.
- Recargar los datos sin reiniciar la API.
- Actualizar `docs/proyecto/arquitectura.md` (lo hace el orquestador; ver "Notas para el plan").

## Criterios de finalización

- Pruebas con carpetas temporales para cada error de carga, comprobando el texto del error: archivo que falta, JSON inválido, forma inesperada, elemento que no es objeto, `eps_semestre.json` y `catalogo_motivos.json` vacíos, campo que falta, tipo equivocado (`"5"`, `true` y `5.0` en `reclamos`), `eps_id` desconocido y semestre inválido en cada archivo que los tiene, periodo inválido, afiliados 999, reclamos −1, clasificación desconocida, fila repetida, EPS que falta en un semestre, mes que falta, semestre no disponible en motivos, específicos y riesgo, cruce de `cod_motgen` distinto, RF-17, RF-18, RF-19 (motivos y riesgo), RF-20 y cada caso de RF-21.
- Prueba de privacidad: para un fallo por tipo equivocado y para uno de RF-17, toda la salida (mensaje, log capturado y traceback formateado con sus excepciones encadenadas) no contiene los números de la fila ni su representación como objeto o lista (RF-23, RF-24).
- Prueba de prefijo: al fallar la carga, el log capturado tiene una línea que empieza con `No se pudo arrancar la API` (RF-22).
- Prueba de 1 a 4: `reclamos: 3` en `motivos.json` → la consulta devuelve `null`, el log tiene el aviso con archivo, posición y campo y no contiene el 3 como valor; las sumas lo cuentan (RF-15, RF-16).
- Prueba de avisos: tres filas con código `999` → un solo aviso (RF-34).
- Pruebas de traducción: `null` se mantiene `null` en indicador, mes, motivo y riesgo; orden de EPS, semestres, meses, motivos y riesgo; periodo → semestre; tasa calculada y no leída; etiqueta por código; etiqueta de específico en formato de oración y texto oficial de la fila; `Otro motivo` conservando el texto; celda ausente que no aparece (RF-35); lista vacía de RF-36; `EpsDesconocida` y `SemestreNoDisponible` con su valor (RF-26).
- Prueba de metadatos: con un `meta.json` mínimo se obtienen los seis campos y las fuentes en orden (RF-39).
- Prueba de memoria: tras cargar desde una carpeta temporal se borran sus archivos y una consulta de indicadores, meses, motivos y metadatos responde igual que antes (RF-1).
- Pruebas con datos reales: la carga de `data/processed/` funciona; para cada EPS y semestre la suma de los seis meses es igual al total del semestre; ningún motivo general ni específico queda como `Otro motivo`; Savia `2026-S1` tiene 21.736 reclamos; Nueva EPS `2025-S1` tiene las tres clasificaciones y Coosalud `2025-S1` solo `simple`; los metadatos coinciden con RF-39.
- `GET /api/v1/salud` sigue respondiendo igual (pruebas de 001 en verde).
- `uv run ruff check .` y `uv run ruff format --check .` sin errores.

## Dudas abiertas

Ninguna.

### Decisiones tomadas (4 de diciembre de 2026, Andrés)

- D-1. El puerto se llama `RepositorioDatos` (como en `AGENTS.md`, `tareas/` y la 004); se descarta `EstadisticasRepositorio` de `arquitectura.md`.
- D-2. Las celdas ausentes de motivos, específicos y riesgo no aparecen: ni 0 ni `null`, porque `null` se lee "menos de 5" y una celda ausente puede ser mayor (RF-35, RF-38). Cómo mostrarlas lo deciden 004, 005 y 007.
- D-3. La etiqueta de un motivo específico es su texto del catálogo en formato de oración (RF-33).
- D-4. Con datos incoherentes la API no arranca y el error dice dónde está el problema (RF-2 a RF-21). Excepciones: un código de motivo desconocido queda como `Otro motivo` con aviso (RF-34) y un conteo de 1 a 4 se oculta con aviso (RF-15).
- D-5. La carga se conecta al arranque de la API; el adaptador lee también `meta.json` completo (para `/metadatos` en 005) y `/salud` toma `hasta` de ahí; se retira el lector actual de `meta.json` (RF-39, RF-40).
- D-6. Un 1 a 4 en cualquier archivo se guarda como `null` con aviso sin el valor; las sumas se comprueban con los valores tal como vienen (RF-15, RF-16).
- D-7. La API confía en `scripts/limpiar.py` para la supresión complementaria (Fuera de alcance).
- D-8. Bloquean el arranque: semestre no disponible en motivos, específicos y riesgo (RF-13); motivos o riesgo que suman más que el total de la EPS (RF-19); específicos que suman más que su motivo general (RF-20); específico con `cod_motgen` distinto del catálogo (RF-14).
- D-9. `meta.json` se valida campo por campo; `desde` y `hasta` son `AAAA-MM` e iguales al primer y último mes de `eps_mes.json` (RF-7, RF-21).
- D-10. Dos errores de consulta distintos, `EpsDesconocida` y `SemestreNoDisponible`, con el valor como dato, junto al puerto (RF-26).

### Notas para el plan

- `docs/proyecto/arquitectura.md` debe corregirse: nombre del puerto, `IndicadorEps` en lugar de `IndicadorReclamos`, las dos funciones de resumen (`resumen_medellin`, `resumen_comparacion`) y etiquetas por código en vez de por texto.
- Por D-5, `tests/test_meta.py` se reemplaza por pruebas del adaptador, y las pruebas HTTP de 001 crean la API con una carpeta temporal que solo tiene `meta.json`; el plan debe darles los siete archivos mínimos.
- Hoy `data/processed/` no tiene ningún `null` ni conteos de 1 a 4: los suprimidos de motivos y riesgo se omiten. Las pruebas de `null` y de 1 a 4 usan carpetas temporales.
- RF-24 obliga a que el error de carga no encadene la excepción de Pydantic tal cual (su texto incluye el valor de entrada).

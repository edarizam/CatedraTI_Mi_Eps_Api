# Spec 004 — Panorama de Medellín y comparación de EPS
Estado: implementada
Responsable: Andrés · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: 002, 003

## Contexto y objetivo

La pantalla de inicio del front muestra el panorama de toda Medellín y, cuando la persona elige una o varias de las seis EPS, la comparación entre ellas (BRIEF, funcionalidad 1). El back debe entregar todo calculado y con los textos listos (constitución, principio 3): cifras clave con su variación frente al mismo semestre del año anterior, una frase de resumen, el ranking de las seis EPS, la tendencia mensual, los cinco motivos principales y la distribución por clasificación de riesgo.

Esta spec define dos endpoints con **la misma forma de respuesta**, para que el front use los mismos componentes: `GET /api/v1/panorama/medellin` y `GET /api/v1/panorama/comparacion`. Las cifras salen del dominio (002) a partir de los datos en memoria (003); la respuesta de Medellín es la que el front guarda en el navegador, así que su forma debe ser estable.

Fuentes: sección "Endpoints" y "Respuesta del panorama" de `docs/proyecto/arquitectura.md`; `docs/proyecto/datos.md` (tabla de resultados); specs 001 (errores), 002 (reglas y frases) y 003 (celdas ausentes y `null`); pendientes de `MEMORY.md`.

## Usuarios

- Front (`CatedraTI_Mi_Eps_Web`, pantalla de panorama y comparación): dibuja la respuesta sin calcular nada y guarda la de Medellín en el navegador.
- Persona afiliada o cuidadora en Medellín: lee las cifras de la ciudad y compara EPS.
- Equipo del back: el chat (007) reutiliza el mismo servicio para sus herramientas `panorama_medellin`, `comparar_eps` y `ranking`.

## Historias de usuario

- HU-1. Como persona que entra a la app, quiero ver de inmediato cuántos reclamos hubo por cada 10.000 afiliados en Medellín y si subió o bajó frente al año anterior.
- HU-2. Como persona afiliada, quiero elegir una o varias EPS y compararlas con el total de Medellín con las mismas tarjetas, gráficas y motivos.
- HU-3. Como persona afiliada, quiero ver en qué puesto está mi EPS entre las seis y en qué se concentran sus reclamos.
- HU-4. Como persona que usa la app, quiero cambiar de semestre con un selector que ya traiga los semestres disponibles y sus nombres.
- HU-5. Como front, quiero una sola forma de respuesta para los dos endpoints y errores `problem+json` documentados en `openapi.json`, para generar mis tipos sin adivinar.
- HU-6. Como responsable de privacidad, quiero que ninguna cifra del panorama permita leer o deducir un conteo de 1 a 4.

## Definiciones

- **Semestres disponibles**: los del puerto de datos (003, RF-25). Con los datos v2: `2025-S1`, `2025-S2`, `2026-S1`.
- **Último semestre**: el más reciente de los disponibles (`2026-S1`).
- **Semestre base disponible**: el semestre base (002, RF-13) cuando está entre los disponibles; `2026-S1` → `2025-S1`; `2025-S2` → ninguno (`2024-S2` no está).
- **Serie**: Medellín o una EPS elegida. Su identificador (`serieId`) es `medellin` o el id de la EPS; su etiqueta es `Medellín` o el nombre de la EPS en los datos (`Savia Salud`).
- **Medellín (las seis EPS juntas)**: el agregado de las seis EPS incluidas; no es una EPS.
- **Cifra conocida**: un conteo que no es `null` (puede ser 0 o ≥ 5).
- **Celda ausente**: combinación sin fila en los datos (003, RF-35); no es 0 ni `null` y nunca aparece en la respuesta.
- **Total del semestre de una serie**: los reclamos del indicador de esa serie en el semestre pedido (RF-20, RF-23).
- **Texto de porcentaje**: el porcentaje redondeado a 1 decimal con la regla de 002 RF-20, coma decimal, espacio y `%` (`71,5 %`), sin signo.
- **Etiqueta de mes**: `"<mes> <año>"`, donde `<mes>` es, según el mes 01 a 12, `ene`, `feb`, `mar`, `abr`, `may`, `jun`, `jul`, `ago`, `sep`, `oct`, `nov` o `dic`, y `<año>` son los cuatro dígitos del periodo (`2025-01` → `ene 2025`; `2026-06` → `jun 2026`).
- **Etiqueta de semestre**: el nombre del semestre de 002 RF-15 con mayúscula inicial: `Primer semestre de 2026`, `Segundo semestre de 2025`.

### Forma de la respuesta (los dos endpoints)

```
{
  "data": {
    "alcance": { "tipo": "medellin" | "comparacion", "eps": [string] },
    "titulo": string,
    "resumen": string,
    "semestre": string,
    "semestreBase": string | null,
    "semestresDisponibles": [ { "codigo": string, "etiqueta": string } ],
    "indicadores": [ {
      "serieId": string, "etiqueta": string,
      "valor": number | null, "texto": string,
      "reclamos": integer | null, "reclamosTexto": string,
      "afiliados": integer, "afiliadosTexto": string,
      "variacion": { "porcentaje": number, "texto": string, "tendencia": "sube" | "baja" | "estable" } | null
    } ],
    "ranking": [ {
      "epsId": string, "nombre": string, "posicion": integer | null,
      "valor": number | null, "texto": string,
      "variacion": <igual que en indicadores> | null, "elegida": boolean
    } ],
    "series": [ {
      "serieId": string, "etiqueta": string,
      "puntos": [ { "periodo": string, "etiqueta": string, "semestre": string,
                    "valor": number | null, "texto": string } ]
    } ],
    "motivos": [ {
      "serieId": string, "etiqueta": string,
      "principales": [ { "codigo": string, "etiqueta": string,
                         "reclamos": integer, "reclamosTexto": string,
                         "porcentaje": number | null, "porcentajeTexto": string } ],
      "nota": string | null
    } ],
    "riesgo": [ {
      "serieId": string, "etiqueta": string,
      "clasificaciones": [ { "clasificacion": "simple" | "priorizado" | "vital", "etiqueta": string,
                             "reclamos": integer | null, "reclamosTexto": string,
                             "porcentaje": number | null, "porcentajeTexto": string } ],
      "nota": string | null
    } ]
  },
  "meta": { "datosHasta": string, "unidad": "reclamos por cada 10.000 afiliados" }
}
```

`valor` es siempre la tasa por 10.000 afiliados redondeada a 1 decimal (002, RF-20) y `texto` su forma es-CO (`"440,9"`, o `"sin dato"` si es `null`). Los campos con `null` siempre están presentes (no se omiten).

## Requisitos funcionales (EARS)

### Peticiones y semestre

- RF-1: CUANDO se recibe `GET /api/v1/panorama/medellin` sin `semestre`, EL SISTEMA responde 200 con el panorama de Medellín del último semestre (`"semestre": "2026-S1"` con los datos v2).
- RF-2: CUANDO se recibe `GET /api/v1/panorama/medellin?semestre=<código disponible>`, EL SISTEMA responde 200 con el panorama de ese semestre (`2025-S2` → `"semestre": "2025-S2"`).
- RF-3: CUANDO se recibe `GET /api/v1/panorama/comparacion?eps=<ids>` con o sin `semestre`, EL SISTEMA responde 200 con la comparación de esas EPS en el semestre pedido o, si falta, en el último.
- RF-4: EL SISTEMA lee `eps` como identificadores separados por coma, comparados de forma exacta (minúsculas, sin quitar espacios), y conserva el orden recibido (`eps=sura,savia` → `alcance.eps` = `["sura", "savia"]`).
- RF-4a: SI `eps` o `semestre` llegan repetidos en la cadena de consulta (`?eps=epm&eps=savia`), ENTONCES EL SISTEMA usa solo el último valor de cada uno (`?eps=epm&eps=savia` responde 200 como `?eps=savia`; `?eps=savia&eps=epm` responde el 400 de RF-7).
- RF-5: CUANDO `GET /api/v1/panorama/medellin` recibe un parámetro `eps`, EL SISTEMA lo ignora y responde igual que sin él.

### Errores

- RF-6: SI en la comparación `eps` falta, está vacío (`eps=`) o tiene un elemento vacío (`eps=savia,` o `eps=savia,,sura`), ENTONCES EL SISTEMA responde 400 como problema (001, RF-11 y RF-16) con `errores` = `[{"campo": "query.eps", "mensaje": "Elige de 1 a 6 EPS."}]`.
- RF-7: SI `eps` contiene un identificador que no es una de las seis EPS (`epm`, `Savia`, `savia ` con espacio), ENTONCES EL SISTEMA responde 400 con `errores` = `[{"campo": "query.eps", "mensaje": "Hay una EPS que no existe."}]`, sin repetir el identificador recibido en ninguna parte de la respuesta.
- RF-8: SI `eps` repite un identificador (`eps=savia,savia`), ENTONCES EL SISTEMA responde 400 con `errores` = `[{"campo": "query.eps", "mensaje": "Hay EPS repetidas."}]`.
- RF-9: SI se cumplen a la vez RF-6, RF-7 o RF-8, ENTONCES EL SISTEMA devuelve un solo elemento para `query.eps`, con la primera regla que se cumpla en el orden RF-6, RF-7, RF-8.
- RF-10: SI `semestre` viene y no tiene la forma `AAAA-S1` o `AAAA-S2` (incluido `semestre=` vacío, `2026-S3`, `2026s1`), ENTONCES EL SISTEMA responde 400 con un elemento `{"campo": "query.semestre", "mensaje": "El semestre debe tener la forma AAAA-S1 o AAAA-S2."}` en ambos endpoints.
- RF-11: SI en la comparación fallan `eps` y `semestre` a la vez, ENTONCES EL SISTEMA responde un solo 400 con los dos elementos en `errores`, primero `query.eps` y después `query.semestre`.
- RF-12: SI `semestre` tiene la forma correcta pero no está entre los disponibles (`2024-S1`) y no hay errores de RF-6 a RF-11, ENTONCES EL SISTEMA responde 404 como problema con `detail` = `"El semestre pedido no está disponible."` y sin `errores`.
- RF-13: EL SISTEMA nunca responde 422 en estos endpoints.

### Caché

- RF-14: CUANDO responde 200 a `GET /api/v1/panorama/medellin`, EL SISTEMA incluye `Cache-Control: public, max-age=3600`.
- RF-15: CUANDO responde 200 a `GET /api/v1/panorama/comparacion`, EL SISTEMA incluye `Cache-Control: public, max-age=600`.
- RF-16: SI responde 400 o 404 en estos endpoints, ENTONCES la respuesta no lleva una cabecera `Cache-Control` con `public` ni `max-age`.

### Forma común

- RF-17: EL SISTEMA responde los dos endpoints con la forma de "Forma de la respuesta"; los dos usan el mismo esquema en `openapi.json`.
- RF-18: CUANDO el alcance es Medellín, EL SISTEMA entrega `alcance` = `{"tipo": "medellin", "eps": []}`, `titulo` = `"Todo Medellín"` y una sola serie (`medellin`) en `indicadores`, `series`, `motivos` y `riesgo`.
- RF-19: CUANDO el alcance es comparación con n EPS, EL SISTEMA entrega `alcance` = `{"tipo": "comparacion", "eps": [<ids en el orden recibido>]}`, `titulo` = `"Comparación de <n> EPS"` (`"Comparación de 1 EPS"`, `"Comparación de 2 EPS"`) y, en `indicadores`, `series`, `motivos` y `riesgo`, primero la serie `medellin` y después una por EPS en el orden recibido.
- RF-20: EL SISTEMA entrega `semestre` con el código pedido (o el último), `semestreBase` con el código del semestre base si está disponible y `null` si no (`2026-S1` → `"2025-S1"`; `2025-S2` → `null`; `2025-S1` → `null`), y `semestresDisponibles` con todos los disponibles del más reciente al más antiguo, cada uno con `codigo` y `etiqueta` (`[{"codigo": "2026-S1", "etiqueta": "Primer semestre de 2026"}, {"codigo": "2025-S2", "etiqueta": "Segundo semestre de 2025"}, {"codigo": "2025-S1", "etiqueta": "Primer semestre de 2025"}]`).
- RF-21: EL SISTEMA entrega `meta.datosHasta` igual a la `version` de `GET /api/v1/salud` (`"2026-06"`) y `meta.unidad` = `"reclamos por cada 10.000 afiliados"`.

### Medellín: las seis EPS juntas

- RF-22: EL SISTEMA calcula los afiliados de Medellín en un semestre como la suma de los afiliados de las seis EPS en ese semestre (2.892.394 con los datos v2).
- RF-23: CUANDO las seis EPS tienen reclamos conocidos en el semestre, EL SISTEMA calcula los reclamos de Medellín como su suma y la tasa con la regla de 002 RF-1 (`2026-S1` → `valor` 319.4, `texto` `"319,4"`; `2025-S1` → 294.7).
- RF-24: SI alguna de las seis EPS tiene reclamos `null` en el semestre, ENTONCES EL SISTEMA entrega para Medellín reclamos `null`, `reclamosTexto` `"sin dato"`, tasa `null` (`valor` `null`, `texto` `"sin dato"`) y variación `null`.
- RF-25: EL SISTEMA calcula cada mes de Medellín como la suma de los reclamos del mes de las seis EPS dividida entre los afiliados de Medellín del semestre al que pertenece el mes, por 10.000; SI algún mes de alguna EPS es `null`, ENTONCES ese punto de Medellín es `null` (`valor` `null`, `texto` `"sin dato"`).

### Indicadores

- RF-26: EL SISTEMA entrega un indicador por serie con `serieId`, `etiqueta`, `valor` y `texto` de la tasa del semestre, `reclamos`, `reclamosTexto` (entero es-CO, `"21.736"`; `"menos de 5"` si una EPS tiene `null`; `"sin dato"` para Medellín en RF-24), `afiliados`, `afiliadosTexto` (`"2.892.394"`) y `variacion`.
- RF-27: EL SISTEMA calcula `variacion` con la regla de 002 (RF-4 a RF-11) entre la tasa sin redondear del semestre y la del semestre base disponible (Savia `2026-S1` → `{"porcentaje": 48.1, "texto": "+48,1 %", "tendencia": "sube"}`; Medellín `2026-S1` → `{8.4, "+8,4 %", "sube"}`; Nueva EPS `2026-S1` → `{-28.9, "-28,9 %", "baja"}`).
- RF-28: SI no hay semestre base disponible, o la tasa del semestre o la de la base es `null` o la de la base es 0, ENTONCES EL SISTEMA entrega `variacion` `null` (todas las de `2025-S2` y `2025-S1`).

### Frase de resumen

- RF-29: CUANDO el alcance es Medellín y su tasa no es `null`, EL SISTEMA entrega como `resumen` la frase de 002 (RF-30 a RF-31) con la tasa y la variación de Medellín (`2026-S1` → `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."`; `2025-S2` → la misma frase sin la parte final).
- RF-30: SI el alcance es Medellín y su tasa es `null` (RF-24), ENTONCES EL SISTEMA entrega `"No hay dato de las seis EPS juntas en el <semestre>."` (`"No hay dato de las seis EPS juntas en el primer semestre de 2026."`).
- RF-31: CUANDO el alcance es comparación, EL SISTEMA entrega como `resumen` la frase de 002 (RF-32 a RF-36) con la tasa de Medellín y las EPS en el orden recibido (`eps=savia` en `2026-S1` → `"Savia Salud está 38 % por encima del total de Medellín."`; `eps=savia,nueva-eps` → `"De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: 488,5 reclamos por cada 10.000 afiliados."`).
- RF-32: SI en la comparación queda exactamente una EPS con tasa y la tasa de Medellín es 0 o `null`, ENTONCES EL SISTEMA entrega `"<nombre> tuvo <tasa> reclamos por cada 10.000 afiliados en el <semestre>."` (`"Savia Salud tuvo 440,9 reclamos por cada 10.000 afiliados en el primer semestre de 2026."`) y no divide entre la tasa de Medellín.

### Ranking

- RF-33: EL SISTEMA entrega en `ranking` las seis EPS del semestre en los dos alcances, cada una con `epsId`, `nombre`, `posicion`, `valor`, `texto`, `variacion` (RF-27, RF-28) y `elegida`.
- RF-34: EL SISTEMA ordena el ranking por tasa sin redondear de mayor a menor y asigna posiciones consecutivas desde 1; SI dos EPS empatan exactamente, ENTONCES las ordena por nombre en orden ascendente sin distinguir mayúsculas de minúsculas (`Coosalud`, `EPS Sura`, `Nueva EPS`, `Salud Total`, `Sanitas`, `Savia Salud`). Ejemplo `2026-S1`: `coosalud` 1, `nueva-eps` 2, `savia` 3, `sanitas` 4, `salud-total` 5, `sura` 6.
- RF-35: SI una EPS tiene tasa `null`, ENTONCES EL SISTEMA la pone al final del ranking con `posicion` `null`, `valor` `null` y `texto` `"sin dato"`; entre varias sin tasa, con el orden por nombre de RF-34.
- RF-36: EL SISTEMA marca `elegida` = `true` solo en las EPS de `alcance.eps`; en el alcance Medellín todas tienen `false`.

### Series mensuales

- RF-37: EL SISTEMA entrega en cada serie todos los meses de los datos en orden cronológico, sin importar el semestre pedido (18 puntos de `2025-01` a `2026-06` con los datos v2), cada punto con `periodo`, `etiqueta` de mes (`"2025-01"` → `"ene 2025"`), `semestre` al que pertenece (`"2025-07"` → `"2025-S2"`), `valor` y `texto` de la tasa del mes.
- RF-38: EL SISTEMA toma la tasa mensual de una EPS de la regla del dominio (003, RF-30); SI el mes es `null`, ENTONCES el punto tiene `valor` `null` y `texto` `"sin dato"`.

### Motivos

- RF-39: EL SISTEMA entrega en `principales` de cada serie hasta 5 motivos generales del semestre pedido con reclamos conocidos mayores que 0, de más a menos reclamos y con empate por código ascendente; los motivos con `null`, con 0 o ausentes no entran.
- RF-40: CUANDO la serie es Medellín, EL SISTEMA suma por código los reclamos conocidos de ese motivo en las seis EPS y omite en la suma los `null` y las celdas ausentes; con esa suma aplica RF-39.
- RF-41: EL SISTEMA calcula el `porcentaje` de cada motivo como sus reclamos entre el total del semestre de la serie (RF-26) por 100, redondeado a 1 decimal, con su `porcentajeTexto` (`"23,4 %"`); nunca divide entre la suma de los motivos publicados.
- RF-42: SI el total del semestre de la serie es `null` o 0, ENTONCES EL SISTEMA entrega `porcentaje` `null` y `porcentajeTexto` `"sin dato"`.
- RF-43: EL SISTEMA entrega cada motivo con `codigo`, `etiqueta` (003, RF-31), `reclamos`, `reclamosTexto` (entero es-CO), `porcentaje` y `porcentajeTexto`; SI ningún motivo cumple RF-39, ENTONCES la serie aparece con `principales` vacío.
- RF-43a: CUANDO la serie de motivos es Medellín y alguna de las seis EPS tiene en el semestre un motivo con reclamos `null`, o la suma de sus motivos conocidos es menor que su total del semestre (o ese total es `null`), EL SISTEMA entrega `nota` = `"Las cifras de Medellín suman solo lo publicado por cada EPS; los porcentajes son sobre el total de reclamos del semestre."`; en otro caso, y siempre en las series de EPS, `nota` es `null`.

### Riesgo

- RF-44: EL SISTEMA entrega en `clasificaciones` de cada serie las clasificaciones en el orden `simple`, `priorizado`, `vital`, con `etiqueta` `"Simple"`, `"Priorizado"` o `"Vital"`.
- RF-45: CUANDO la serie es una EPS, EL SISTEMA incluye solo las clasificaciones que tienen fila en los datos; una clasificación ausente no aparece, ni con 0 ni con `null` (Coosalud `2025-S1` → solo `simple`).
- RF-46: CUANDO una clasificación de una EPS tiene reclamos `null`, EL SISTEMA la incluye con `reclamos` `null`, `reclamosTexto` `"menos de 5"`, `porcentaje` `null` y `porcentajeTexto` `"sin dato"`.
- RF-47: CUANDO la serie es Medellín, EL SISTEMA incluye una clasificación solo si al menos una de las seis EPS tiene para ella una cifra conocida, y le asigna la suma de las cifras conocidas de las seis EPS, sin contar `null` ni celdas ausentes.
- RF-48: EL SISTEMA calcula el `porcentaje` de cada clasificación con reclamos conocidos con la regla de RF-41 y RF-42, sobre el total del semestre de la serie y no sobre la suma de clasificaciones publicadas (Coosalud `2025-S1`: 995 de 1.392 → `71.5`, `"71,5 %"`, nunca `"100,0 %"`).
- RF-49: SI en una serie de EPS alguna de las tres clasificaciones es ausente o `null`, ENTONCES EL SISTEMA entrega `nota` = `"Algunas clasificaciones no tienen cifra publicada; los porcentajes son sobre el total de reclamos del semestre."`; en otro caso `nota` es `null`.
- RF-49a: SI en la serie Medellín alguna de las seis EPS tiene alguna de las tres clasificaciones ausente o `null`, ENTONCES EL SISTEMA entrega `nota` = `"Las cifras de Medellín suman solo lo publicado por cada EPS; los porcentajes son sobre el total de reclamos del semestre."`; en otro caso `nota` es `null`.

### Privacidad

- RF-50: EL SISTEMA nunca entrega en el panorama un conteo de reclamos entre 1 y 4 y no calcula ninguna cifra restando cifras publicadas de un total (no hay grupo "otros" ni "sin clasificar"). La protección frente a las restas que pueda hacer quien lee la respuesta la da la supresión complementaria de los datos (`docs/proyecto/datos.md`, `scripts/limpiar.py`), no esta spec.

### Contrato

- RF-51: EL SISTEMA documenta en `openapi.json` las dos rutas con la respuesta 200 (esquema común de RF-17) y las respuestas 400, 404 y 500 con tipo `application/problem+json` y el esquema del problema, sin respuesta 422.
- RF-52: EL SISTEMA documenta en `openapi.json` `semestre` como parámetro de consulta opcional (`required: false`) de tipo texto en las dos rutas, y `eps` como parámetro de consulta obligatorio (`required: true`) de tipo texto en la comparación; aunque figure como obligatorio, su ausencia responde el 400 de RF-6 con el mensaje en español (nunca el mensaje del framework).
- RF-53: CUANDO se recibe `GET /api/v1/salud`, EL SISTEMA responde exactamente igual que antes de esta spec.

## Requisitos no funcionales

- RNF-1: Un servicio de panorama en la capa de aplicación arma las dos respuestas con reglas del dominio y el puerto `RepositorioDatos` recibido inyectado; las rutas solo leen parámetros, llaman al servicio, traducen errores a 400 o 404 y ponen las cabeceras. Ninguna ruta calcula cifras ni textos.
- RNF-2: Las reglas nuevas (suma de Medellín, orden del ranking, cinco principales, porcentajes, etiquetas de mes y de semestre, frases nuevas de RF-30 y RF-32) son funciones puras del dominio, sin FastAPI, Pydantic de HTTP ni LangChain.
- RNF-3: Responder no lee archivos: todo sale de los datos en memoria (003, RF-1).
- RNF-4: No se agregan dependencias.
- RNF-5: El contrato cambia (`app/http/esquemas.py` y `openapi.json`): el mismo pull request regenera `openapi.json` y avisa al front con la forma de la respuesta.
- RNF-6: Las pruebas del servicio usan un repositorio falso en memoria; las de "datos reales" usan `data/processed/` y los ejemplos de esta spec.
- RNF-7: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` terminan sin errores.

## Casos límite

- Sin `semestre` → `2026-S1`; `semestre=2025-S2` → `semestreBase` `null`, todas las variaciones `null`, resumen de Medellín sin la parte final (RF-20, RF-28, RF-29).
- `semestre=2025-S1` → `semestreBase` `null` (porque `2024-S1` no está).
- `semestre=2024-S1` → 404; `semestre=2026-S3`, `semestre=2026s1` o `semestre=` → 400 con `query.semestre`.
- `eps=epm&semestre=2024-S1` → 400 (no 404): las validaciones de forma van primero (RF-12).
- `eps=epm&semestre=2026-S3` → 400 con dos elementos: `query.eps` y `query.semestre` (RF-11).
- `eps=Savia`, `eps=savia%20` o `eps=savia,%20sura` → 400 de RF-7 (no se normaliza).
- `eps=savia,savia` → 400 de RF-8; `eps=savia,` → 400 de RF-6.
- `eps=sura,savia,salud-total,nueva-eps,sanitas,coosalud` → 200 con siete series (Medellín y las seis).
- `eps=savia,sura` y `eps=sura,savia` → mismos números, distinto orden de series y quizá distinta frase en empate exacto (002, RF-35).
- `GET /panorama/medellin?eps=savia` → igual que sin `eps` (RF-5).
- `GET /panorama/comparacion` sin `eps` → 400 de RF-6 con `"Elige de 1 a 6 EPS."`, no `"Field required"` (RF-52).
- `?eps=epm&eps=savia` → 200 como `eps=savia`; `?semestre=2024-S1&semestre=2026-S1` → 200 de `2026-S1` (RF-4a).
- Coosalud y Sanitas publican solo `simple` en los tres semestres: su serie de riesgo tiene una clasificación, porcentaje sobre el total (71,5 % en Coosalud `2025-S1`) y la `nota` de RF-49; la serie Medellín lleva la `nota` de RF-49a (RF-48, RF-49, RF-49a).
- Una EPS cuyos motivos conocidos suman menos que su total (supresión complementaria) → la serie Medellín de motivos lleva la `nota` de RF-43a; las series de EPS, `nota` `null`.
- Un motivo con reclamos `null` en una EPS → no entra en sus cinco principales, y en Medellín no suma (RF-39, RF-40).
- Una EPS con menos de 5 motivos con cifra conocida > 0 → `principales` con menos de 5 elementos.
- Las seis EPS con reclamos 0 en un semestre (repositorio falso) → tasa de Medellín 0; variación `null` si la base es 0; porcentajes `null` y `"sin dato"`; con una EPS elegida, frase de RF-32 (si la EPS tiene tasa; con tasa 0 → `"... tuvo 0,0 reclamos ..."`).
- Una EPS con reclamos `null` en el semestre (repositorio falso) → Medellín `null` y `"sin dato"` (RF-24), frase de RF-30; en el ranking esa EPS va al final con `posicion` `null`.
- Dos EPS con la misma tasa exacta (repositorio falso) → posiciones consecutivas, primero la de nombre alfabético menor.
- Dos meses `null` de una EPS en el mismo semestre (repositorio falso; como deja la supresión complementaria, juntos suman 5 o más y ninguna resta revela un 1 a 4) → esos dos puntos de la EPS y los de Medellín son `null`; los demás meses no cambian (RF-25, RF-38).
- El cuerpo de error de RF-7 no contiene el identificador recibido (`epm`).

## Fuera de alcance

- Ficha de una EPS, motivos específicos y metadatos (spec 005).
- Herramientas del chat (spec 007); solo reutilizarán el servicio.
- Normalizar mayúsculas o espacios en `eps`, o leer un `eps` repetido como varias EPS (`?eps=savia&eps=sura` es solo `sura`, RF-4a).
- Impedir restas que haga quien lee la respuesta: lo cubre la supresión complementaria de los datos (RF-50).
- Mostrar cifras de motivos o riesgo ausentes, o un grupo "otros" (RF-50).
- Caché en memoria del servidor, `ETag` o respuestas 304.
- Afiliados por mes (versión 2): la tasa mensual usa los afiliados del semestre.
- Cambiar la forma de `/salud` o de los errores de 001.
- Actualizar `docs/proyecto/arquitectura.md` (lo hace el orquestador; ver "Notas para el plan").

## Criterios de finalización

- Pruebas HTTP: 200 de los dos endpoints con y sin `semestre`; misma forma (mismas claves en todos los niveles) en Medellín y comparación; `Cache-Control` de RF-14 y RF-15; cada 400 de RF-6 a RF-11 con su `errores` exacto, incluido `eps` ausente; parámetros repetidos de RF-4a; 404 de RF-12; ningún 422; errores sin `Cache-Control` público; el 400 de RF-7 no contiene el id recibido.
- Pruebas del servicio con repositorio falso: Medellín con una EPS `null` (RF-24, RF-30), dos meses `null` (RF-25, RF-38), tasa de Medellín 0 (RF-32, RF-42), empate en ranking sin distinguir mayúsculas (RF-34), EPS sin tasa en el ranking (RF-35), motivo `null` y ausente en Medellín (RF-40), notas de motivos (RF-43a), clasificación `null` y ausente (RF-45 a RF-47), notas de riesgo (RF-49, RF-49a), `principales` vacío (RF-43).
- Pruebas con datos reales: Medellín `2026-S1` con 319,4, `+8,4 %` y la frase de RF-29; afiliados 2.892.394; Savia `+48,1 %`; frases de RF-31; ranking de RF-34; 18 puntos con `ene 2025` y `jun 2026`; Coosalud `2025-S1` con `71,5 %` y la `nota` de RF-49; Medellín con la `nota` de RF-49a; `2025-S2` sin base; `semestresDisponibles` de RF-20.
- `openapi.json`: `eps` con `required: true` y tipo texto, `semestre` con `required: false` (RF-52).
- Prueba de privacidad (RF-50): para cada semestre, para Medellín y para la comparación de las seis EPS, ningún campo `reclamos` de la respuesta vale entre 1 y 4.
- Pruebas del dominio para las reglas nuevas (RNF-2) y para las frases de RF-30 y RF-32.
- `openapi.json` regenerado: las dos rutas con 200, 400, 404 y 500 como `application/problem+json` y sin 422 (RF-51); la prueba de contrato al día pasa.
- `/salud` y las pruebas de 001, 002 y 003 siguen en verde (RF-53).
- `uv run ruff check .` y `uv run ruff format --check .` sin errores.
- El pull request avisa al front del contrato nuevo y enlaza esta spec; no se fusiona sin el visto bueno del front a la forma ampliada (D-11, D-12, D-15, notas de motivos y riesgo).
- `specs/002-dominio-estadisticas/spec.md` incluye las frases de RF-30 y RF-32 en el mismo pull request.

## Dudas abiertas

Ninguna. Las dudas se resolvieron con la opción recomendada (a), autorizada por Andrés; quedan registradas abajo.

### Decisiones tomadas (4 de diciembre de 2026, Andrés autorizó aplicar las recomendadas)

- D-1. Total de Medellín si una EPS tiene reclamos `null`. (a) Medellín `null` y "sin dato" (elegida: no se publica un total incompleto ni se suma un valor oculto); (b) sumar las conocidas y marcar "al menos"; (c) sumar las conocidas sin avisar. RF-24, RF-25, RF-30.
- D-2. Motivos y riesgo de Medellín con celdas ausentes o `null`. (a) Sumar solo las cifras publicadas de cada EPS (elegida); (b) no mostrar motivos ni riesgo de Medellín si hay huecos; (c) publicar la diferencia "total − publicadas" como "otros". RF-40, RF-47, RF-50.
- D-3. Base de los porcentajes. (a) El total del semestre de la serie (elegida, como pide `MEMORY.md`); (b) la suma de las filas publicadas, que daría "100 % simple" en Coosalud y Sanitas. RF-41, RF-48.
- D-4. Clasificaciones de riesgo ausentes. (a) No aparecen y la serie lleva una `nota` (elegida, como 003 RF-35 y `arquitectura.md`); (b) aparecen con `null` y "sin dato"; (c) aparecen con 0. RF-45, RF-49.
- D-5. Cinco motivos principales. (a) Solo motivos con cifra conocida mayor que 0; puede haber menos de 5 (elegida); (b) completar con motivos `null` como "menos de 5". RF-39, RF-43.
- D-6. Orden y empates del ranking. (a) Tasa sin redondear de mayor a menor, posiciones consecutivas, empate exacto por nombre, sin tasa al final con `posicion` `null` (elegida); (b) empates con la misma posición (1, 1, 3). RF-34, RF-35.
- D-7. Meses de las series. (a) Todos los meses de los datos, con el semestre de cada punto, sin importar el semestre pedido (elegida: la tendencia se ve completa y el front puede resaltar el semestre); (b) solo los seis meses del semestre; (c) semestre pedido y su base. RF-37.
- D-8. Semestre sin base. (a) `semestreBase` `null` y variaciones `null` (elegida); (b) `semestreBase` con el código aunque no haya datos. RF-20, RF-28.
- D-9. Orden y duplicados en `eps`. (a) Orden recibido, duplicados → 400, sin normalizar mayúsculas ni espacios (elegida: coincide con 002 RF-35 y RF-37); (b) orden fijo de las seis y quitar duplicados en silencio. RF-4, RF-7, RF-8.
- D-10. Semestre válido pero sin datos. (a) 404 (elegida, como la tabla de endpoints); (b) 400. `semestre=` vacío: (a) 400; (b) usar el último. RF-10, RF-12.
- D-11. Dónde va la unidad. (a) En `meta.unidad`, como el ejemplo de `arquitectura.md` (elegida); (b) en cada indicador, como dice la tabla de esa misma sección. RF-21.
- D-12. Cifras clave. (a) Cada indicador trae además `reclamos` y `afiliados` con sus textos (elegida: "cifras clave" en plural, sin cálculo en el front); (b) solo la tasa. RF-26.
- D-13. Tasa de Medellín 0 o `null` (pendiente de `MEMORY.md`). (a) Frases nuevas de RF-30 y RF-32 sin dividir (elegida); (b) responder 500. RF-30, RF-32.
- D-14. 400 en `openapi.json` (pendiente de `MEMORY.md`). (a) 400, 404 y 500 con el esquema del problema y sin 422 (elegida); (b) dejar el 422 por defecto. RF-13, RF-51.
- D-15. Selector de semestre. (a) `semestresDisponibles` como objetos `{codigo, etiqueta}` del más reciente al más antiguo (elegida); (b) solo los códigos. RF-20.
- D-16. Errores en `eps`: un solo mensaje por campo, sin repetir el valor (001 RF-12), en el orden vacío, desconocida, repetida. RF-9.

Hallazgos del revisor (4 de diciembre de 2026; Andrés autorizó la opción a en los seis):

- D-17. Alcance de la privacidad. (a) El sistema no calcula cifras por resta; la protección ante restas del cliente la da la supresión complementaria de los datos, y el caso límite de meses `null` usa dos meses que juntos suman 5 o más (elegida); (b) que la API detecte y oculte restas posibles. RF-50, casos límite.
- D-18. Notas de Medellín. (a) La serie Medellín de riesgo usa la nota "Las cifras de Medellín suman solo lo publicado por cada EPS; …" y las EPS conservan la suya; los motivos tienen `nota` por serie con esa frase en Medellín cuando alguna EPS tiene un motivo `null` o motivos conocidos que suman menos que su total, y `null` en las EPS (elegida); (b) una sola nota fija para todo el panorama. RF-43a, RF-49, RF-49a.
- D-19. `eps` en `openapi.json`. (a) `required: true` y tipo texto, y su ausencia responde el 400 de RF-6 (elegida: los tipos del front lo exigen); (b) opcional en el contrato. RF-52.
- D-20. Parámetros repetidos. (a) Se usa el último valor de `eps` y de `semestre` (elegida); (b) 400. RF-4a.
- D-21. Desempate del ranking. (a) Nombre ascendente sin distinguir mayúsculas (elegida); (b) orden fijo de los ids. RF-34, RF-35.
- D-22. Etiqueta de mes. (a) `"<mes> <año>"` con `ene` a `dic` (elegida); (b) nombre completo (`enero de 2025`). Definiciones, RF-37.

### Decisiones con riesgo de privacidad o de contrato

- Privacidad: las opciones descartadas D-1 (c) y D-2 (c) permitirían deducir conteos ocultos; D-2 (a) solo suma cifras ya publicadas, cuyos sumandos son 0 o ≥ 5, así que ninguna suma de Medellín puede valer de 1 a 4.
- Contrato: D-11 resuelve una contradicción interna de `arquitectura.md` (tabla frente a ejemplo). D-12, `semestresDisponibles` como objetos (D-15) y `nota` en motivos y riesgo (D-18) amplían la forma descrita en `arquitectura.md` sin quitar campos. El visto bueno del front es condición para fusionar el pull request (constitución, principio 6).

### Notas para el plan

- 004 crea `app/http/dependencias.py` para inyectar el servicio (pendiente de `MEMORY.md`; skill `api-fastapi`).
- RF-30 y RF-32 cambian el comportamiento de las frases de 002: el mismo pull request agrega esos requisitos a `specs/002-dominio-estadisticas/spec.md` (constitución, principio 1).
- `meta` del panorama agrega `unidad`; la `meta` de `/salud` no cambia (RF-53).
- Al cerrar, el orquestador actualiza la sección "Respuesta del panorama" de `docs/proyecto/arquitectura.md` con la forma de esta spec.
- RF-6 y RF-10 piden mensajes en español: la validación de `eps` y `semestre` no puede depender del mensaje en inglés del framework.

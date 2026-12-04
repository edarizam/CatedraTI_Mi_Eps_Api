# Spec 005 — Ficha de una EPS y metadatos
Estado: implementada
Responsable: Andrés · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: 004

Aprobada en modo autónomo por delegación de Andrés; pendiente de su revisión.

## Contexto y objetivo

La ficha de una EPS (BRIEF, funcionalidad 2; pantalla `/eps/[epsId]`) muestra la tendencia mensual, los motivos generales y específicos más frecuentes y la clasificación de riesgo de esa EPS, y "explica en una frase en qué se concentran los reclamos". La pantalla "Sobre el proyecto" (`/sobre`) muestra contenido fijo y, desde el back, las fuentes, licencias, fecha de corte, periodo, EPS incluidas y límites de los datos.

Esta spec define `GET /api/v1/eps/{epsId}` y `GET /api/v1/metadatos`. Como en 004, el back entrega todo calculado y con los textos listos (constitución, principio 3); las cifras salen del dominio (002) a partir de los datos en memoria (003), y la ficha reutiliza las reglas y las piezas del contrato del panorama (004) para que el front use los mismos componentes.

Fuentes: tabla "Endpoints" de `docs/proyecto/arquitectura.md`; `docs/proyecto/datos.md` (fuentes, licencias, corte); `docs/proyecto/resumen.md` ("Decisiones tomadas" y "Límites que declaramos"); specs 001 (errores), 002 (reglas), 003 (motivos específicos, metadatos, celdas ausentes) y 004 (forma y reglas del panorama); pendientes de `MEMORY.md`.

## Usuarios

- Front (`CatedraTI_Mi_Eps_Web`): pantalla de ficha (`/eps/[epsId]`) y "Sobre el proyecto" (`/sobre`); dibuja sin calcular.
- Persona afiliada o cuidadora en Medellín: quiere saber en qué se concentran los reclamos de su EPS.
- Docentes y evaluadores: verifican fuentes, licencias, corte y límites.
- Equipo del back: el chat (007) reutilizará el servicio de la ficha en las herramientas `ficha_eps` y `motivos`.

## Historias de usuario

- HU-1. Como persona afiliada, quiero abrir la ficha de mi EPS y leer en una frase en qué se concentran sus reclamos.
- HU-2. Como persona afiliada, quiero ver la tasa de mi EPS, su cambio frente al año anterior y su tendencia mes a mes.
- HU-3. Como persona afiliada, quiero ver los motivos generales y específicos más frecuentes de mi EPS con su porcentaje sobre el total.
- HU-4. Como persona afiliada, quiero ver cómo se reparten los reclamos por clasificación de riesgo sin que una cifra incompleta parezca el 100 %.
- HU-5. Como visitante de "Sobre el proyecto", quiero ver de dónde salen los datos, con qué licencia, qué periodo cubren, qué EPS incluyen y qué límites tienen.
- HU-6. Como front, quiero errores `problem+json` documentados en `openapi.json` y piezas del contrato iguales a las del panorama.
- HU-7. Como responsable de privacidad, quiero que ninguna cifra de la ficha permita leer un conteo de 1 a 4.

## Definiciones

Se usan las de 004 (semestres disponibles, último semestre, semestre base disponible, cifra conocida, celda ausente, texto de porcentaje, etiqueta de mes, etiqueta de semestre) y además:

- **EPS pedida**: el `epsId` de la ruta, comparado de forma exacta (minúsculas, sin quitar espacios) con las seis EPS.
- **Total del semestre de la EPS**: los reclamos de la EPS en el semestre pedido (puede ser `null`).
- **Motivo principal**: un motivo (general o específico) del semestre pedido con reclamos conocidos mayores que 0; se ordenan de más a menos reclamos y, en empate, por código ascendente; se toman hasta 5 (como 004, RF-39).
- **Etiqueta en minúscula inicial**: la etiqueta con su primera letra en minúscula y el resto igual (`Demora en servicios o entregas` → `demora en servicios o entregas`).
- **Nombre de mes**: según el mes 01 a 12, `enero`, `febrero`, `marzo`, `abril`, `mayo`, `junio`, `julio`, `agosto`, `septiembre`, `octubre`, `noviembre`, `diciembre`.
- **Corte de los reclamos**: el último mes de los datos (`hasta` de los metadatos, `2026-06`), igual a `meta.datosHasta` y a la `version` de `/salud`.

### Forma de la ficha

```
{
  "data": {
    "epsId": string, "nombre": string,
    "resumen": string,
    "semestre": string, "semestreBase": string | null,
    "semestresDisponibles": [ { "codigo": string, "etiqueta": string } ],
    "indicador": <IndicadorDto de 004>,
    "serie": <SerieDto de 004>,
    "motivos": <SerieMotivosDto de 004>,
    "motivosEspecificos": <SerieMotivosDto de 004>,
    "riesgo": <SerieRiesgoDto de 004>
  },
  "meta": { "datosHasta": string, "unidad": "reclamos por cada 10.000 afiliados" }
}
```

`serieId` vale el `epsId` y `etiqueta` el nombre de la EPS en `indicador`, `serie`, `motivos`, `motivosEspecificos` y `riesgo`. Los campos con `null` siempre están presentes.

### Forma de los metadatos

```
{
  "data": {
    "territorio": string,
    "periodo": { "desde": string, "hasta": string, "texto": string },
    "semestres": [ { "codigo": string, "etiqueta": string } ],
    "afiliadosDescargados": string, "afiliadosDescargadosTexto": string,
    "filasLeidas": integer, "filasLeidasTexto": string,
    "fuentes": [ { "nombre": string, "licencia": string } ],
    "eps": [ { "epsId": string, "nombre": string, "afiliados": integer, "afiliadosTexto": string } ],
    "limites": [ string ]
  },
  "meta": { "datosHasta": string }
}
```

## Requisitos funcionales (EARS)

### Ficha: peticiones y errores

- RF-1: CUANDO se recibe `GET /api/v1/eps/{epsId}` con una de las seis EPS y sin `semestre`, EL SISTEMA responde 200 con la ficha de esa EPS en el último semestre (`/eps/savia` → `"epsId": "savia"`, `"nombre": "Savia Salud"`, `"semestre": "2026-S1"`).
- RF-2: CUANDO se recibe `GET /api/v1/eps/{epsId}?semestre=<código disponible>`, EL SISTEMA responde 200 con la ficha de ese semestre (`/eps/savia?semestre=2025-S2` → `"semestre": "2025-S2"`).
- RF-3: SI `epsId` no es exactamente una de las seis EPS (`epm`, `Savia`, `savia%20`), ENTONCES EL SISTEMA responde 404 como problema (001, RF-16) con `detail` = `"La EPS pedida no existe."`, sin `errores`, y sin repetir el identificador en `detail`; `instance` es la ruta pedida, como en 001 RF-16.
- RF-4: SI `semestre` viene y no tiene la forma `AAAA-S1` o `AAAA-S2` (incluidos `semestre=`, `2026-S3`, `2026s1`), ENTONCES EL SISTEMA responde 400 con `errores` = `[{"campo": "query.semestre", "mensaje": "El semestre debe tener la forma AAAA-S1 o AAAA-S2."}]`.
- RF-5: SI `semestre` tiene la forma correcta pero no está entre los disponibles (`2024-S1`), ENTONCES EL SISTEMA responde 404 como problema con `detail` = `"El semestre pedido no está disponible."` y sin `errores`.
- RF-6: SI una petición cumple a la vez varias condiciones de RF-3, RF-4 y RF-5, ENTONCES EL SISTEMA responde solo la primera en el orden RF-4, RF-3, RF-5 (`/eps/epm?semestre=2026-S3` → 400; `/eps/epm?semestre=2024-S1` → 404 de RF-3). Para eso, el servicio de la ficha comprueba primero la EPS y después la disponibilidad del semestre.
- RF-7: SI `semestre` llega repetido en la cadena de consulta, ENTONCES EL SISTEMA usa solo el último valor (como 004, RF-4a); esta regla se aplica antes de validar la forma (RF-4) y la disponibilidad (RF-5).
- RF-8: EL SISTEMA nunca responde 422 en `GET /api/v1/eps/{epsId}`.
- RF-9: CUANDO responde 200 a `GET /api/v1/eps/{epsId}`, EL SISTEMA incluye `Cache-Control: public, max-age=600`; SI responde 400 o 404, ENTONCES la respuesta no lleva `Cache-Control` con `public` ni `max-age`.

### Ficha: contenido

- RF-10: EL SISTEMA responde la ficha con la forma de "Forma de la ficha", con `semestre`, `semestreBase` y `semestresDisponibles` calculados con las reglas de 004 RF-20 (`2026-S1` → `"2025-S1"`; `2025-S2` y `2025-S1` → `null`) y `meta` con las reglas de 004 RF-21.
- RF-11: EL SISTEMA entrega en `indicador` la tasa, los reclamos, los afiliados y sus textos, y la variación de la EPS con las reglas de 004 RF-26 a RF-28 (`/eps/savia` → `valor` 440.9, `texto` `"440,9"`, `reclamos` 21736, `reclamosTexto` `"21.736"`, `afiliados` 493017, `afiliadosTexto` `"493.017"`, `variacion` `{"porcentaje": 48.1, "texto": "+48,1 %", "tendencia": "sube"}`; con `semestre=2025-S2` → `variacion` `null`).
- RF-12: EL SISTEMA entrega en `serie` todos los meses de la EPS en orden cronológico, sin importar el semestre pedido, con las reglas de 004 RF-37 y RF-38 (18 puntos de `ene 2025` a `jun 2026` con los datos v2; un mes `null` → `valor` `null`, `texto` `"sin dato"`).
- RF-13: EL SISTEMA entrega en `motivos.principales` los motivos generales principales de la EPS en el semestre, con los campos y las reglas de 004 RF-41 a RF-43 (porcentaje sobre el total del semestre de la EPS; `porcentaje` `null` y `"sin dato"` si ese total es `null` o 0). Ejemplo `/eps/savia` (`2026-S1`): `101` "Demora en servicios o entregas" 9.791 (`45,0 %`), `102` "Negación de servicios o medicamentos" 9.158 (`42,1 %`), `103` 1.872 (`8,6 %`), `404` 598 (`2,8 %`), `201` 130 (`0,6 %`).
- RF-14: EL SISTEMA entrega en `motivosEspecificos.principales` los motivos específicos principales de la EPS en el semestre, cada uno con `codigo` (código específico), `etiqueta` (003, RF-33), `reclamos`, `reclamosTexto`, `porcentaje` y `porcentajeTexto`, con las mismas reglas de RF-13. Ejemplo `/eps/savia` (`2026-S1`): `10101` "Falta de oportunidad en las citas o consultas" 5.161 (`23,7 %`), `10201` 5.131 (`23,6 %`), `10103` 3.284 (`15,1 %`), `10203` 2.435 (`11,2 %`), `10204` 1.475 (`6,8 %`).
- RF-15: EL SISTEMA entrega `nota` = `null` en `motivos` y en `motivosEspecificos`.
- RF-16: SI ningún motivo general o específico cumple la definición de motivo principal, ENTONCES EL SISTEMA entrega esa serie con `principales` vacío.
- RF-17: EL SISTEMA entrega en `riesgo` las clasificaciones de la EPS con las reglas de 004 RF-44 a RF-46, RF-48 y RF-49: solo las que tienen fila, en el orden `simple`, `priorizado`, `vital`; una con reclamos `null` aparece con `"menos de 5"` y `"sin dato"`; porcentaje sobre el total del semestre de la EPS; y `nota` = `"Algunas clasificaciones no tienen cifra publicada; los porcentajes son sobre el total de reclamos del semestre."` si alguna de las tres falta o es `null`, o `null` en otro caso.
- RF-18: CUANDO la EPS solo tiene publicada la clasificación `simple` (Coosalud y Sanitas en los tres semestres), EL SISTEMA entrega una sola clasificación con su porcentaje sobre el total y la `nota` de RF-17, y nunca `"100,0 %"` por falta de las otras (`/eps/coosalud?semestre=2025-S1` → `simple` 995, `71,5 %`).

### Ficha: frase de resumen

- RF-19: CUANDO el total del semestre de la EPS es mayor que 0 y hay al menos dos motivos generales principales, EL SISTEMA entrega como `resumen` `"En el <semestre>, el <p1> de los reclamos a <nombre> fueron por <motivo1> y el <p2> por <motivo2>."`, con los dos primeros de `motivos.principales`, sus `porcentajeTexto` y sus etiquetas en minúscula inicial (`/eps/savia` → `"En el primer semestre de 2026, el 45,0 % de los reclamos a Savia Salud fueron por demora en servicios o entregas y el 42,1 % por negación de servicios o medicamentos."`).
- RF-20: CUANDO el total del semestre de la EPS es mayor que 0 y hay exactamente un motivo general principal, EL SISTEMA entrega `"En el <semestre>, el <p1> de los reclamos a <nombre> fueron por <motivo1>."`.
- RF-21: SI el total del semestre de la EPS es `null`, ENTONCES EL SISTEMA entrega `"No hay dato de <nombre> en el <semestre>."` (`"No hay dato de Savia Salud en el primer semestre de 2026."`).
- RF-22: SI el total del semestre de la EPS no es `null` y es 0, o no es `null` y no hay motivos generales principales, ENTONCES EL SISTEMA entrega `"No hay motivos con cifra publicada de <nombre> en el <semestre>."` (con total `null` manda RF-21).
- RF-23: EL SISTEMA escribe `<semestre>` en las frases de RF-19 a RF-22 con el nombre del semestre de 002 RF-15 (`primer semestre de 2026`) y no incluye en la frase ninguna cifra que no esté también en la respuesta.

### Ficha: privacidad

- RF-24: EL SISTEMA nunca entrega en la ficha un conteo de reclamos entre 1 y 4 y no calcula ninguna cifra restando cifras publicadas de un total (sin grupo "otros"); un motivo con reclamos `null` o ausente no entra en `principales` (como 004 RF-50).

### Metadatos

- RF-25: CUANDO se recibe `GET /api/v1/metadatos`, EL SISTEMA responde 200 con la forma de "Forma de los metadatos" e ignora cualquier parámetro de consulta.
- RF-26: EL SISTEMA entrega `territorio` igual al de los metadatos de los datos (`"Medellín (05001)"`) y `periodo` con `desde` y `hasta` de los metadatos y `texto` = `"<Nombre de mes desde con mayúscula inicial> de <año> a <nombre de mes hasta> de <año>"` (`{"desde": "2025-01", "hasta": "2026-06", "texto": "Enero de 2025 a junio de 2026"}`).
- RF-27: EL SISTEMA entrega `semestres` con todos los semestres disponibles del más reciente al más antiguo, con `codigo` y `etiqueta`, igual que `semestresDisponibles` de 004 RF-20.
- RF-28: EL SISTEMA entrega `afiliadosDescargados` con la fecha de descarga de afiliados de los metadatos tal como está (`"2026-12-01"`) y `afiliadosDescargadosTexto` = `"<día sin cero inicial> de <nombre de mes> de <año>"` (`"1 de diciembre de 2026"`); SI ese valor no tiene exactamente la forma `AAAA-MM-DD` con dígitos 0 a 9 o no es una fecha del calendario, ENTONCES `afiliadosDescargadosTexto` es el mismo valor sin cambios (`"20261201"`, `"2026-13-01"`, `"2026-02-30"` y `"diciembre"` caen en este respaldo).
- RF-29: EL SISTEMA entrega `filasLeidas` (3293183) y `filasLeidasTexto` (`"3.293.183"`).
- RF-30: EL SISTEMA entrega `fuentes` con el `nombre` y la `licencia` de cada fuente de los metadatos, en el orden de los datos (`[{"nombre": "Supersalud, base de reclamos en salud", "licencia": "CC BY 4.0"}, {"nombre": "ADRES, afiliados BDUA (datos.gov.co: tq4m-hmg2, d7a5-cnra)", "licencia": "CC BY-SA 4.0"}]`), sin agregar fuentes, licencias ni enlaces que no estén en los datos.
- RF-31: EL SISTEMA entrega en `eps` las seis EPS del último semestre con `epsId`, `nombre`, `afiliados` y `afiliadosTexto`, ordenadas por nombre ascendente sin distinguir mayúsculas (`Coosalud` 28.096, `EPS Sura` 1.683.162, `Nueva EPS` 241.341, `Salud Total` 343.465, `Sanitas` 103.313, `Savia Salud` 493.017).
- RF-32: EL SISTEMA entrega en `limites` exactamente estos textos, en este orden:
  1. `"Solo incluye reclamos de residentes de Medellín a las seis EPS con 1.000 afiliados o más, en los regímenes contributivo y subsidiado."`
  2. `"Los afiliados son una foto de noviembre de 2026 y se usan para todos los semestres. Si una EPS ganó o perdió afiliados, el cambio de su tasa se distorsiona."`
  3. `"Los afiliados superan la población que proyecta el DANE para 2026; las tasas sirven para comparar EPS, no como porcentaje de la población."`
  4. `"Más reclamos puede reflejar peor servicio o más uso del canal de Supersalud."`
  5. `"No se publican conteos de reclamos entre 1 y 4."`
- RF-33: EL SISTEMA entrega `meta.datosHasta` igual a la `version` de `GET /api/v1/salud` (`"2026-06"`), sin `unidad`.
- RF-34: CUANDO responde 200 a `GET /api/v1/metadatos`, EL SISTEMA incluye `Cache-Control: public, max-age=3600`.

### Contrato

- RF-35: EL SISTEMA documenta en `openapi.json` la ruta `/api/v1/eps/{epsId}` con `epsId` como parámetro de ruta obligatorio de tipo texto, `semestre` como parámetro de consulta opcional (`required: false`) de tipo texto, la respuesta 200 con el esquema de la ficha (que reutiliza los esquemas de indicador, serie, motivos y riesgo de 004) y las respuestas 400, 404 y 500 con tipo `application/problem+json` y el esquema del problema, sin 422.
- RF-36: EL SISTEMA documenta en `openapi.json` la ruta `/api/v1/metadatos` con la respuesta 200 y su esquema, y la respuesta 500 como `application/problem+json`, sin 422.
- RF-37: CUANDO se reciben `GET /api/v1/salud`, `GET /api/v1/panorama/medellin` o `GET /api/v1/panorama/comparacion`, EL SISTEMA responde exactamente igual que antes de esta spec.

## Requisitos no funcionales

- RNF-1: La ficha la arma un servicio en la capa de aplicación con reglas del dominio y el puerto `RepositorioDatos` inyectado; los metadatos salen del mismo puerto. Las rutas solo leen parámetros, llaman al servicio, traducen errores a 400 o 404 y ponen las cabeceras.
- RNF-2: Las reglas nuevas (motivos específicos principales, frases de RF-19 a RF-22, minúscula inicial, textos de periodo y de fecha, orden de las EPS) son funciones puras del dominio; las de 004 se reutilizan, no se copian.
- RNF-3: Responder no lee archivos: todo sale de los datos en memoria (003, RF-1). El puerto `RepositorioDatos` no cambia.
- RNF-4: No se agregan dependencias.
- RNF-5: El contrato cambia (`app/http/esquemas.py` y `openapi.json`): el mismo pull request regenera `openapi.json` y avisa al front con las dos formas nuevas.
- RNF-6: Las pruebas del servicio usan un repositorio falso en memoria; las de "datos reales" usan `data/processed/` y los ejemplos de esta spec.
- RNF-7: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` terminan sin errores.

## Casos límite

- `/eps/savia` sin `semestre` → `2026-S1`, `semestreBase` `"2025-S1"`, `+48,1 %` y la frase de RF-19.
- `/eps/savia?semestre=2025-S2` o `2025-S1` → `semestreBase` `null` y `variacion` `null`.
- `/eps/epm`, `/eps/Savia`, `/eps/savia%20` → 404 de RF-3; `detail` sin el id. `instance` sí lleva la ruta (`/api/v1/eps/epm`), como todo problema de 001.
- `/eps/epm?semestre=2026-S3` → 400 de RF-4; `/eps/epm?semestre=2024-S1` → 404 de EPS (RF-3); `/eps/savia?semestre=2024-S1` → 404 de semestre (RF-5).
- `/eps/savia?semestre=2024-S1&semestre=2026-S1` → 200 de `2026-S1` (RF-7).
- `GET /api/v1/eps` o `GET /api/v1/eps/savia/extra` → 404 de ruta inexistente de 001 (RF-10 de 001), no el de RF-3.
- `epsId` con `/`, también escrita como `%2F` (`/api/v1/eps/sa%2Fvia`) → 404 de ruta inexistente de 001 (`"La ruta pedida no existe."`); `instance` es la ruta decodificada (`/api/v1/eps/sa/via`).
- `/api/v1/eps/savia/` y `/api/v1/metadatos/` (barra final) → 307 hacia la ruta sin barra, comportamiento por defecto del framework; no se prueba ni se cambia en esta spec.
- `/eps/coosalud?semestre=2025-S1` → riesgo solo `simple` con `71,5 %` y la `nota` de RF-17 (RF-18). Igual con Sanitas.
- Un motivo específico con reclamos `null` o ausente (repositorio falso) → no entra en `motivosEspecificos.principales` (RF-14, RF-24).
- EPS con menos de 5 motivos específicos con cifra conocida > 0 → menos de 5 elementos; con ninguno → `principales` vacío (RF-16).
- EPS con reclamos `null` en el semestre (repositorio falso) → `indicador` con `valor` `null`, `texto` `"sin dato"`, `reclamosTexto` `"menos de 5"`; porcentajes `null` y `"sin dato"`; frase de RF-21.
- EPS con reclamos 0 en el semestre (repositorio falso) → porcentajes `null`; sin motivos principales; frase de RF-22.
- EPS con un solo motivo general principal (repositorio falso) → frase de RF-20.
- Dos motivos con los mismos reclamos (repositorio falso) → primero el de código menor (RF-13, RF-14).
- Un motivo principal con `porcentajeTexto` `"0,0 %"` aunque tenga reclamos > 0 (porcentaje redondeado) es válido, como en 004.
- Dos meses `null` de la EPS en un semestre (repositorio falso) → esos dos puntos con `null` y `"sin dato"` (RF-12).
- `/metadatos?eps=savia` → igual que sin parámetros (RF-25).
- Metadatos con `afiliados_descargados` = `"diciembre"`, `"20261201"`, `"2026-13-01"` o `"2026-02-30"` (repositorio falso) → `afiliadosDescargadosTexto` igual al valor recibido (RF-28).
- EPS con total `null` y sin motivos principales → frase de RF-21, no la de RF-22.
- Metadatos con `desde` `"2025-07"` y `hasta` `"2025-12"` (repositorio falso) → `"Julio de 2025 a diciembre de 2025"` (RF-26).

## Fuera de alcance

- Puesto de la EPS en el ranking y comparación de la EPS con el total de Medellín en la ficha (están en el panorama, 004).
- Serie de Medellín junto a la de la EPS en la ficha.
- Motivos específicos agrupados bajo su motivo general, o más de 5 por serie.
- Enlaces (URL) de fuentes y licencias en `/metadatos`; método, objetivo y equipo (contenido fijo del front, BRIEF).
- Límites del chatbot (asesoría, clasificación de riesgo): van con el chat (007) y el front.
- Cambiar `meta.json`, `scripts/limpiar.py` o el puerto `RepositorioDatos`.
- Herramientas del chat (007); solo reutilizarán el servicio de la ficha.
- Normalizar mayúsculas o espacios en `epsId`.
- Caché en memoria del servidor, `ETag` o 304.
- Cambios en `docs/proyecto/arquitectura.md` distintos de la tabla "Endpoints", el árbol del back y la línea que remite a esta spec (ver "Notas para el plan").

## Criterios de finalización

- Pruebas HTTP de la ficha: 200 con y sin `semestre`; `Cache-Control` de RF-9; 404 de RF-3 (con `detail` exacto y sin el id en `detail`); 400 de RF-4 con `errores` exacto; 404 de RF-5; precedencia de RF-6; parámetro repetido de RF-7; ningún 422; errores sin `Cache-Control` público.
- Pruebas HTTP de metadatos: 200 con la forma completa, `Cache-Control` de RF-34, parámetros ignorados (RF-25).
- Pruebas del servicio con repositorio falso: EPS con total `null` y 0 (RF-21, RF-22), un solo motivo principal (RF-20), empate de motivos por código (RF-13, RF-14), motivo específico `null` y ausente (RF-14, RF-24), `principales` vacío (RF-16), clasificación `null` y ausente con su `nota` (RF-17), meses `null` (RF-12), fecha de descarga no válida (RF-28), periodo de otro rango (RF-26).
- Pruebas con datos reales: ficha de Savia `2026-S1` con los valores de RF-11, RF-13, RF-14 y la frase de RF-19; `semestre=2025-S2` y `semestre=2025-S1` → `semestreBase` `null` y `indicador.variacion` `null`; 18 puntos con `ene 2025` y `jun 2026`; Coosalud `2025-S1` con `71,5 %` y la `nota` (RF-18); metadatos con los valores de RF-26 a RF-33.
- Prueba de `limites`: igual carácter por carácter a los cinco textos de RF-32, en su orden.
- Prueba de RF-28 con `"20261201"`, `"2026-13-01"` y `"2026-02-30"` → texto igual al valor.
- Prueba de RF-21 frente a RF-22: total `null` sin motivos → frase de RF-21.
- Prueba de privacidad (RF-24): para cada EPS y cada semestre, ningún campo `reclamos` de la ficha vale entre 1 y 4.
- Pruebas del dominio para las reglas nuevas (RNF-2), incluidas las cuatro frases.
- `openapi.json` regenerado: rutas, parámetros y respuestas de RF-35 y RF-36; la prueba de contrato al día pasa.
- Las pruebas de 001 a 004 siguen en verde (RF-37); ruff sin errores.
- El pull request avisa al front de las dos formas nuevas (y de que `porcentajeTexto` puede ser `"0,0 %"`), enlaza esta spec y no se fusiona sin su visto bueno (constitución, principio 6).
- La tabla "Endpoints" de `docs/proyecto/arquitectura.md` usa los nombres reales (`ServicioPanorama`, `ServicioFicha`, `armar_metadatos`, `RespuestaPanorama`, `RespuestaFicha`, `RespuestaMetadatos`), en una tarea de esta spec.

## Dudas abiertas

Ninguna bloqueante. Andrés pidió hacer la spec sin consultas y revisarla después; las dudas se resolvieron con la opción más conservadora y quedan abajo para su revisión. Las aclaraciones del revisor (precedencia de RF-21 sobre RF-22, barra final, `%2F`, forma exacta de la fecha en RF-28, orden de comprobaciones de RF-6 y RF-7, criterios de `2025-S2`, `2025-S1` y `limites`) se aplicaron con su opción recomendada.

### Decisiones tomadas sin consulta (revisar)

- D-1. Contenido de la ficha. (a) Indicador de la EPS (tasa, reclamos, afiliados y variación), serie mensual, motivos generales, motivos específicos, riesgo y frase (elegida: la tarea pide tendencia, motivos, riesgo y frase; la tasa es la cifra base y ya existe en 004); (b) sin indicador; (c) además puesto en el ranking y diferencia con Medellín. RF-11, fuera de alcance.
- D-2. Piezas del contrato. (a) Reutilizar `IndicadorDto`, `SerieDto`, `SerieMotivosDto` y `SerieRiesgoDto` de 004 con `serieId` = `epsId` (elegida: el front reusa componentes y tipos; `nota` de motivos siempre `null`); (b) esquemas propios de la ficha. Forma de la ficha, RF-15.
- D-3. Motivos específicos. (a) Lista plana de hasta 5 principales, con porcentaje sobre el total del semestre de la EPS y la misma forma que los generales (elegida); (b) agrupados bajo cada motivo general; (c) todos los específicos. RF-14.
- D-4. Frase de la ficha. (a) Concentración en los dos motivos generales principales con su porcentaje (elegida: cumple "explica en una frase en qué se concentran" con cifras ya presentes en la respuesta); (b) incluir además el motivo específico principal; (c) frase de la tasa frente a Medellín como en 004. RF-19 a RF-23.
- D-5. Frases sin datos. (a) Total `null` → `"No hay dato de <nombre> en el <semestre>."` (misma plantilla que 002 en la comparación); total 0 o sin motivos → `"No hay motivos con cifra publicada de …"` (elegida); (b) una sola frase para todo. RF-21, RF-22.
- D-6. Orden de errores de la ficha. (a) Forma de `semestre` (400) primero, luego EPS inexistente (404) y luego semestre no disponible (404) (elegida: como 004, las validaciones de forma van primero); (b) EPS inexistente antes que todo. RF-6.
- D-7. `instance` en el 404 de EPS. (a) La ruta pedida, que incluye el id, como manda 001 RF-16; el id no va en `detail` (elegida); (b) `instance` sin el id, apartándose de 001. RF-3.
- D-8. Tendencia de la ficha. (a) Todos los meses de los datos, como 004 D-7 (elegida); (b) solo los del semestre pedido. RF-12.
- D-9. Fuentes de `/metadatos`. (a) Solo nombre y licencia de `meta.json`, sin enlaces (elegida: no se inventan enlaces y el puerto no cambia); (b) agregar las URL de `docs/proyecto/datos.md` como constantes del back; (c) agregar `url` a `meta.json` desde `scripts/limpiar.py` (cambia 003). RF-30.
- D-10. Fecha de corte. (a) El corte de los reclamos es `periodo.hasta` (= `meta.datosHasta`) y se entrega aparte la fecha de descarga de afiliados con su texto (elegida); (b) un campo `corte` adicional que repite `hasta`. Definiciones, RF-26, RF-28.
- D-11. Límites. (a) Textos fijos tomados de `docs/proyecto/resumen.md` ("Límites que declaramos" y "Decisiones tomadas"), sin cifras que no salgan del dominio: el del DANE sin sus números (2.897.271 no coincide con los 2.892.394 afiliados de las seis EPS) y el de afiliados dice "todos los semestres" en vez de "los tres semestres"; sin el límite del chatbot (elegida); (b) copiar los cuatro textos tal cual, con cifras. Se conserva el límite del DANE y de los afiliados. "Noviembre de 2026" es texto declarado en `resumen.md`, no sale de `meta.json` (la descarga de afiliados fue el 1 de diciembre de 2026): **Andrés debe confirmar ese mes**. RF-32.
- D-12. Orden de las EPS en `/metadatos`. (a) Por nombre ascendente sin distinguir mayúsculas, con afiliados del último semestre (elegida: mismo criterio de desempate que el ranking de 004); (b) orden fijo de los ids. RF-31.
- D-13. `meta` de `/metadatos`. (a) Solo `datosHasta` (elegida: no hay tasas en la respuesta); (b) también `unidad`. RF-33.
- D-14. Fecha de descarga no válida. (a) Texto igual al valor recibido (elegida: 003 solo valida que sea texto y la API no debe caerse); (b) error al arrancar (cambia 003). RF-28.

### Notas para el plan

- Nombres en español, como el código de 004: `ServicioFicha` (en lugar de `FichaEpsService.obtener`) y, si se justifica (constitución, principio 7), una función o servicio de metadatos (en lugar de `CatalogoService.metadatos`). Esquemas del contrato: `FichaDto`/`RespuestaFicha` y `MetadatosDto`/`RespuestaMetadatos` (en lugar de `FichaEpsResponse` y `MetadatosResponse`).
- Pendiente de `MEMORY.md`: una tarea de esta spec corrige en la tabla "Endpoints" de `docs/proyecto/arquitectura.md` `PanoramaService` por `ServicioPanorama` y pone los nombres reales de la ficha y los metadatos.
- Las funciones privadas de `app/application/panorama.py` (`_indicador_eps`, `_punto`, `_motivos`, `_clasificaciones`) y las constantes de notas y etiquetas de riesgo se comparten con la ficha sin copiarlas (RNF-2). `principales` de `app/domain/panorama.py` hoy solo acepta `ConteoMotivo`: debe servir también para `ConteoMotivoEspecifico`.
- RF-4, RF-5 y RF-7 reutilizan `leer_semestre` y `DETALLE_SEMESTRE_NO_DISPONIBLE` de `app/http/parametros.py`; la ruta de la ficha debe declarar en `openapi.json` el parámetro de ruta como `epsId` (RF-35), no `eps_id`.
- `specs/002-dominio-estadisticas/spec.md` ya remite la frase de la ficha a esta spec; no hace falta cambiarla.

# Spec 002 — Dominio de estadísticas
Estado: implementada
Responsable: Gerson (la trabaja Andrés, que también es su pareja de revisión) · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: 001

## Contexto y objetivo

La API debe entregar cifras y textos listos (constitución, principios 3 y 4): tasas por 10.000 afiliados, variación frente al mismo semestre del año anterior con su tendencia, números en formato es-CO y una frase de resumen. Esta spec define esas reglas como funciones puras del dominio, sin archivos, sin HTTP y sin IA, para que las usen después la ACL de datos (003), el panorama (004), la ficha (005), la guía de reclamo (006) y las herramientas del chat (007). Así cada cifra que llega al usuario sale de una sola regla probada y nunca del modelo.

Fuentes de las reglas: `docs/proyecto/datos.md` (reglas aprobadas y tabla de resultados), sección "Dominio" de `docs/proyecto/arquitectura.md` y skill `reglas-de-datos`.

## Usuarios

- Equipo del back: usa estas reglas desde la ACL, los servicios y las herramientas del chat.
- Indirectamente, quien usa la app: ve las cifras, variaciones y frases que producen estas reglas.

## Historias de usuario

- HU-1. Como integrante del back, quiero una sola función para la tasa por 10.000 afiliados para que el panorama, la ficha y el chat muestren el mismo número.
- HU-2. Como persona que usa la app, quiero ver si la tasa de mi EPS subió, bajó o se mantuvo frente al mismo semestre del año anterior, con un texto como `+48,1 %`.
- HU-3. Como responsable de privacidad, quiero que los conteos de 1 a 4 nunca se publiquen y que un dato suprimido nunca se confunda con cero.
- HU-4. Como persona que usa la app, quiero leer los números como se escriben en Colombia (`2.892.394`, `440,9`).
- HU-5. Como persona que usa la app, quiero una frase corta que resuma lo que muestra el panorama.

## Definiciones

- **Tasa por 10.000 (`tasa_10k`)**: reclamos del periodo / afiliados × 10.000.
- **Variación (`variacion`)**: cambio porcentual de un valor actual frente a un valor base: (actual − base) / base × 100.
- **Variación redondeada**: la variación redondeada a 1 decimal con la regla de RF-20; es la que decide `porcentaje`, `texto` y `tendencia`.
- **Tendencia**: `sube`, `baja` o `estable`; es `estable` cuando la variación redondeada está entre −5,0 y +5,0, ambos incluidos.
- **Semestre**: texto `AAAA-S1` (enero a junio) o `AAAA-S2` (julio a diciembre). En las frases se escribe `primer semestre de AAAA` o `segundo semestre de AAAA`.
- **Semestre base (`semestre_base`)**: el mismo semestre del año anterior (`2026-S1` → `2025-S1`).
- **Conteo suprimido (`suprimir`)**: un conteo entre 1 y 4 se publica como `null`; `null` significa "menos de 5", nunca 0.
- **EPS incluidas**: `sura`, `savia`, `salud-total`, `nueva-eps`, `sanitas`, `coosalud`; cada una con id, nombre y afiliados (foto de noviembre de 2026, la misma para los tres semestres).
- **Indicador de una EPS**: EPS, semestre, reclamos (entero o `null`) y su tasa por 10.000.
- **Diferencia frente a Medellín**: (tasa de la EPS − tasa de Medellín) / tasa de Medellín × 100, con las tasas sin redondear.
- **Formato es-CO**: miles con punto, decimales con coma, un espacio antes de `%`.

## Requisitos funcionales (EARS)

### Tasa por 10.000

- RF-1: EL SISTEMA calcula la tasa como reclamos / afiliados × 10.000 sin redondear; con 14.672 reclamos y 493.017 afiliados devuelve 297,596… (no 297,6).
- RF-2: SI los reclamos son `null` (conteo suprimido), ENTONCES EL SISTEMA devuelve la tasa `null`.
- RF-3: SI los afiliados son 0 o menos, ENTONCES EL SISTEMA rechaza el cálculo con un error del dominio (12 reclamos y 0 afiliados → error), porque es un dato roto y no un conteo suprimido.

### Variación y tendencia

- RF-4: CUANDO recibe un valor actual y un valor base, EL SISTEMA calcula la variación como (actual − base) / base × 100 con los valores sin redondear; con las tasas de Savia Salud (21.736 y 14.672 reclamos sobre 493.017 afiliados) da 48,146… y su texto es `"+48,1 %"`, no `"+48,2 %"` (que saldría de dividir las tasas ya redondeadas 440,9 / 297,6).
- RF-5: SI el valor base o el actual es `null`, ENTONCES EL SISTEMA devuelve la variación `null`, sin porcentaje, texto ni tendencia.
- RF-6: SI el valor base es 0, ENTONCES EL SISTEMA devuelve la variación `null` (de 0 a 30 → `null`).
- RF-7: CUANDO la variación no es `null`, EL SISTEMA entrega tres datos: `porcentaje` (número), `texto` y `tendencia`.
- RF-8: EL SISTEMA escribe el texto de una variación redondeada positiva con signo `+`, un decimal con coma, un espacio y `%` (`"+48,1 %"`, `"+8,4 %"`), y el de una negativa con signo `-` (`"-28,9 %"`, `"-0,7 %"`).
- RF-9: CUANDO la variación redondeada es 0,0, EL SISTEMA escribe `"0,0 %"`, sin signo (−0,04 → `"0,0 %"`, +0,04 → `"0,0 %"`).
- RF-10: EL SISTEMA entrega como `porcentaje` la variación redondeada a 1 decimal (48,146… → 48.1; −0,04 → 0.0).
- RF-11: EL SISTEMA asigna la tendencia con la variación redondeada: `estable` si está entre −5,0 y +5,0 incluidos, `sube` si es mayor que 5,0 y `baja` si es menor que −5,0 (Coosalud +4,8 → `estable`; Sura +10,7 → `sube`; Nueva EPS −28,9 → `baja`; exacta 5,04 → 5,0 → `estable`; exacta 5,06 → 5,1 → `sube`; exacta −5,04 → `estable`; exacta −5,06 → `baja`).

### Semestre

- RF-12: EL SISTEMA acepta semestres con el formato `AAAA-S1` o `AAAA-S2` (`"2026-S1"`, `"2025-S2"`).
- RF-13: CUANDO se pide el semestre base, EL SISTEMA devuelve el mismo semestre del año anterior: `"2026-S1"` → `"2025-S1"`, `"2025-S2"` → `"2024-S2"`, aunque no existan datos de ese semestre.
- RF-14: SI el texto no cumple el formato (`"2026-S3"`, `"2026S1"`, `"26-S1"`, `""`), ENTONCES EL SISTEMA rechaza el valor con un error del dominio.
- RF-15: CUANDO se escribe un semestre en una frase, EL SISTEMA usa `"primer semestre de 2026"` para `2026-S1` y `"segundo semestre de 2025"` para `2025-S2`.

### Supresión

- RF-16: CUANDO un conteo está entre 1 y 4, EL SISTEMA lo devuelve como `null` (4 → `null`, 1 → `null`).
- RF-17: CUANDO un conteo es 0 o mayor o igual a 5, EL SISTEMA lo devuelve igual (0 → 0, 5 → 5).
- RF-18: SI el conteo ya es `null`, ENTONCES EL SISTEMA devuelve `null`; SI el conteo es negativo, ENTONCES EL SISTEMA lo rechaza con un error del dominio (−3 → error).
- RF-19: EL SISTEMA nunca convierte `null` en 0 dentro de las reglas de esta spec.

### Formato es-CO

- RF-20: EL SISTEMA redondea solo al formatear o al entregar `porcentaje`, al valor más cercano; el empate se decide sobre la representación decimal más corta del número (la que se escribe, no la binaria interna) y se redondea alejándose de cero, como una calculadora (0,25 → `"0,3"`; 0,35 → `"0,4"`; −0,25 → `"-0,3"`; 37,5 a entero → `"38"`).
- RF-21: EL SISTEMA escribe los enteros con punto de miles: 2892394 → `"2.892.394"`, 1000 → `"1.000"`, 999 → `"999"`, 0 → `"0"`.
- RF-22: EL SISTEMA escribe los decimales con un decimal, coma decimal y punto de miles: 440,876 → `"440,9"`, 246 → `"246,0"`, 1234,56 → `"1.234,6"`.
- RF-23: CUANDO se formatea un conteo `null`, EL SISTEMA devuelve `"menos de 5"`.
- RF-24: CUANDO se formatea una tasa `null`, EL SISTEMA devuelve `"sin dato"`.

### Entidades

- RF-25: EL SISTEMA representa una EPS con id, nombre y afiliados.
- RF-26: SI el id de una EPS no es una de las seis EPS incluidas o sus afiliados son menos de 1.000, ENTONCES EL SISTEMA la rechaza con un error del dominio (`"epm"` → error; `savia` con 999 afiliados → error; `savia` con 1.000 → válida).
- RF-27: EL SISTEMA representa el indicador de una EPS en un semestre con la EPS, el semestre y los reclamos (entero ≥ 0 o `null`), y obtiene su tasa con RF-1 y RF-2 a partir de esos reclamos y de los afiliados de la EPS.
- RF-27a: CUANDO se crea un indicador, EL SISTEMA aplica la supresión de RF-16 a RF-18 a los reclamos recibidos (3 reclamos → reclamos `null` y tasa `null`; 5 reclamos → 5 y su tasa).
- RF-28: SI los reclamos de un indicador son negativos, ENTONCES EL SISTEMA lo rechaza con un error del dominio.

### Frase de resumen

- RF-29: EL SISTEMA arma la frase de resumen del panorama solo con las plantillas de RF-30 a RF-37, sin texto libre ni IA, a partir del alcance (`medellin` o `comparacion` con 1 a 6 EPS), el semestre, la tasa y la variación de Medellín y los indicadores de las EPS elegidas; toda cifra se escribe con RF-8 a RF-11, RF-20 y RF-22, y todo semestre con RF-15.
- RF-30: CUANDO el alcance es `medellin` y hay variación, EL SISTEMA devuelve `"En el <semestre>, las seis EPS juntas tuvieron <tasa> reclamos por cada 10.000 afiliados, <variación sin signo> más que en el <semestre base>."` si la variación redondeada es positiva, y con `menos` si es negativa. Ejemplo: `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."`
- RF-30a: CUANDO el alcance es `medellin` y la variación redondeada es 0,0, EL SISTEMA termina la frase con `", igual que en el <semestre base>."` Ejemplo: `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, igual que en el primer semestre de 2025."`
- RF-31: CUANDO el alcance es `medellin` y la variación es `null` (sin semestre base o sin datos de la base), EL SISTEMA devuelve la misma frase sin la parte final: `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados."`
- RF-31b: SI el alcance es `medellin` y la tasa de Medellín es `null`, ENTONCES EL SISTEMA devuelve `"No hay dato de las seis EPS juntas en el <semestre>."` (`"No hay dato de las seis EPS juntas en el primer semestre de 2026."`). (Agregado por la spec 004, RF-30.)
- RF-32: CUANDO el alcance es `comparacion`, queda exactamente una EPS con tasa (RF-34) y la tasa de Medellín no es 0 ni `null`, EL SISTEMA calcula la diferencia frente a Medellín y devuelve `"<nombre> está <diferencia entera sin signo> % por encima del total de Medellín."` si la diferencia redondeada a 1 decimal es mayor que 5,0, `"<nombre> está <diferencia entera sin signo> % por debajo del total de Medellín."` si es menor que −5,0, y `"<nombre> está en línea con el total de Medellín."` si está entre −5,0 y +5,0 incluidos. Ejemplo: Savia 440,876… frente a 319,445… → `"Savia Salud está 38 % por encima del total de Medellín."`
- RF-32a: EL SISTEMA obtiene la diferencia entera de RF-32 redondeando una sola vez a entero la diferencia sin redondear (37,46 → `"37 %"`, no 37,5 → 38); el valor a 1 decimal solo decide entre por encima, por debajo y en línea.
- RF-32b: SI el alcance es `comparacion`, queda exactamente una EPS con tasa y la tasa de Medellín es 0 o `null`, ENTONCES EL SISTEMA devuelve `"<nombre> tuvo <tasa> reclamos por cada 10.000 afiliados en el <semestre>."` sin dividir entre la tasa de Medellín (`"Savia Salud tuvo 440,9 reclamos por cada 10.000 afiliados en el primer semestre de 2026."`). (Agregado por la spec 004, RF-32.)
- RF-33: CUANDO el alcance es `comparacion` y quedan 2 o más EPS con tasa (RF-34), EL SISTEMA devuelve `"De las <n> EPS elegidas, <nombre> tiene la tasa más alta: <tasa> reclamos por cada 10.000 afiliados."`, donde `<n>` cuenta solo las EPS con tasa y `<nombre>` es la de mayor tasa sin redondear. Ejemplo con Savia y Nueva EPS en 2026-S1: `"De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: 488,5 reclamos por cada 10.000 afiliados."`
- RF-34: EL SISTEMA ignora en la frase las EPS elegidas con tasa `null`; si de 3 elegidas una no tiene tasa, `<n>` vale 2, y si de varias elegidas solo una tiene tasa, usa la plantilla de RF-32 con esa EPS.
- RF-35: SI dos o más EPS empatan exactamente en la tasa más alta sin redondear, ENTONCES EL SISTEMA nombra la primera en el orden en que se recibieron.
- RF-36: SI el alcance es `comparacion` con una sola EPS elegida y su tasa es `null`, ENTONCES EL SISTEMA devuelve `"No hay dato de <nombre> en el <semestre>."` (`"No hay dato de Coosalud en el primer semestre de 2026."`); SI se eligieron varias y ninguna tiene tasa, ENTONCES devuelve `"No hay dato de las EPS elegidas en el <semestre>."`
- RF-37: SI el alcance es `comparacion` con 0 EPS, con más de 6 o con EPS repetidas (`["savia", "savia"]`), ENTONCES EL SISTEMA rechaza la petición de frase con un error del dominio.

## Requisitos no funcionales

- RNF-1: Las reglas son puras: no leen archivos ni variables de entorno, no importan FastAPI, Pydantic de la capa HTTP ni LangChain, y con la misma entrada devuelven siempre lo mismo.
- RNF-2: Nombres de negocio en español sin tildes (`tasa_10k`, `variacion`, `semestre_base`, `suprimir`).
- RNF-3: No se agregan dependencias.
- RNF-4: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` terminan sin errores.
- RNF-5: El contrato (`app/http/esquemas.py` y `openapi.json`) no cambia en esta spec.

## Casos límite

- Afiliados 0 → error (RF-3); base 0 → variación `null` (RF-6).
- Conteo 4 → `null`; conteo 5 → 5; conteo 0 → 0; conteo −3 → error.
- Variación exacta +5,04 → `estable`; +5,06 → `sube`; −5,04 → `estable`; −5,06 → `baja`.
- Variación −0,04 → `porcentaje` 0.0, `"0,0 %"`, `estable`.
- Empate exacto al redondear: 0,25 → `"0,3"`; 0,35 → `"0,4"` aunque internamente el número binario sea 0,34999…. `scripts/limpiar.py` usa el redondeo de Python (0,25 → 0,2); solo difiere en empates exactos, que casi no ocurren al dividir conteos reales.
- `"2025-S2"` → base `"2024-S2"`, que no está en los datos v1; la regla responde igual y la ausencia de datos la maneja quien la usa (variación `null` por RF-5, frase de RF-31).
- Tasas grandes con miles: 1234,56 → `"1.234,6"`.
- Una EPS con diferencia frente a Medellín de +5,0 exacta → "en línea"; de +5,3 → "5 % por encima"; de 37,46 → "37 % por encima".
- Indicador creado con 3 reclamos → reclamos `null`, tasa `null`.
- Comparación de 3 EPS con una sin tasa → "De las 2 EPS elegidas…"; de 2 con una sin tasa → plantilla de una EPS; de 2 sin tasa → "No hay dato de las EPS elegidas en el …".
- Dos EPS con la misma tasa exacta más alta → la primera recibida.
- Comparación con 0 EPS, 7 EPS o `["savia", "savia"]` → error.
- Medellín (las seis EPS juntas) no es una EPS: su tasa y su variación llegan ya calculadas a la frase (la suma es de la 004).

## Fuera de alcance

- Leer `data/processed/`, validar archivos y traducir columnas (spec 003).
- Sumar las seis EPS para obtener el total de Medellín y decidir qué hacer con `null` al sumar (spec 004, decidido).
- Orden del ranking y desempates del ranking (spec 004, decidido).
- Entidades de motivos y riesgo (`Motivo`, `MotivoEspecifico`) y catálogo de etiquetas (spec 003).
- Frase de resumen de la ficha de una EPS (spec 005).
- `clasificar_riesgo` y `guia_reclamo` (spec 006).
- Supresión complementaria (impedir deducir un conteo suprimido restando de un total): no está en las reglas aprobadas de `docs/proyecto/datos.md`.
- Formato de fechas (`junio de 2026`).
- Cambios en el contrato HTTP.

## Criterios de finalización

- Pruebas unitarias en verde para cada RF, con estos casos mínimos: tasa 14.672 / 493.017 sin redondear, con reclamos `null` y con afiliados 0 (error); variación de Savia `48.1` `"+48,1 %"` `sube`, Nueva EPS `"-28,9 %"` `baja`, Coosalud `"+4,8 %"` `estable`, exactas ±5,04 y ±5,06, −0,04 → `"0,0 %"`, base `null` y base 0 → `null`; semestre base de `2026-S1` y `2025-S2`, formatos inválidos y nombre del semestre en frase; `suprimir` con 0, 1, 4, 5, `null` y −3; formato de `2892394`, `1000`, `999`, `0`, `440,876`, `246`, `1234,56`, 0,25 y 0,35; `"menos de 5"` y `"sin dato"`; EPS `epm`, `savia` con 999 y con 1.000 afiliados; indicador con 3 reclamos → `null` y tasa `null`; una frase por cada plantilla de RF-30 a RF-36 con los ejemplos de esta spec, diferencia 37,46 → `"37 %"`, empate en la tasa más alta y los errores de RF-37.
- Ninguna regla de esta spec importa módulos de `app/http/`, `app/infrastructure/` ni LangChain (verificable con una prueba o con búsqueda en el código).
- `uv run ruff check .` y `uv run ruff format --check .` sin errores.

## Dudas abiertas

Ninguna.

### Decisiones tomadas (4 de diciembre de 2026, Andrés)

- D-1. Frase de resumen con tres plantillas, semestre en palabras, diferencia frente a Medellín en porcentaje entero y "en línea" entre −5 % y +5 % (RF-15, RF-29 a RF-33).
- D-2. `porcentaje`, `texto` y `tendencia` salen de la variación redondeada a 1 decimal (RF-10, RF-11).
- D-3. Afiliados 0 → error; base 0 → variación `null`; tasa `null` → `"sin dato"` (RF-3, RF-6, RF-24).
- D-4. Variación que redondea a cero → `"0,0 %"` sin signo; empates se redondean alejándose de cero (RF-9, RF-20).
- D-5. El dominio rechaza EPS fuera de las seis, EPS con menos de 1.000 afiliados y conteos negativos (RF-18, RF-26, RF-28).
- D-6. Medellín con variación 0,0 → "igual que en el <semestre base>"; empate en la tasa más alta → la primera recibida; EPS sin tasa se ignoran y `<n>` cuenta solo las que tienen tasa; mensajes "No hay dato…" para una o varias sin tasa (RF-30a, RF-33 a RF-36).
- D-7. El indicador aplica la supresión al crearse (RF-27a).
- D-8. La diferencia entera de la frase se redondea una sola vez desde el valor sin redondear; el valor a 1 decimal solo decide la banda (RF-32a).
- D-9. El empate de redondeo se decide sobre la representación decimal más corta (RF-20).
- D-10. Comparación con 0 EPS, más de 6 o repetidas → error del dominio (RF-37).
- Alcance: la suma de las seis EPS y el orden del ranking quedan para la 004.
- D-11 (spec 004, 4 de diciembre de 2026). Las dos frases aceptan una tasa de Medellín `null`; con tasa de Medellín `null` o 0 no se divide (RF-31b, RF-32b).

### Notas para el plan

- `tareas/gerson.md` llama `IndicadorEps` a lo que `docs/proyecto/arquitectura.md` llama `IndicadorReclamos`; el plan elige un solo nombre.
- Los pendientes de Gerson (`docs/ejemplos/` y la regeneración ampliada de `data/processed/`) no bloquean esta spec: las reglas no leen archivos y las pruebas usan números literales de `docs/proyecto/datos.md`.

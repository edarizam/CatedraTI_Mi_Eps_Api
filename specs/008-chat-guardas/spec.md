# Spec 008 — Guardas del chat
Estado: implementada
Responsable: Juan José · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: 007

## Contexto y objetivo

La spec 007 publicó `POST /api/v1/chat` con Gemini, seis herramientas, límites de 4 llamadas y 20 s y la respuesta de respaldo, y dejó para esta spec las guardas (007, "Fuera de alcance"). Esta spec las agrega sin cambiar el contrato:

1. **Antes de enviar a Gemini**: oculta correos y secuencias de 6 o más dígitos (cédulas, teléfonos) con `[oculto]` en todos los mensajes del historial (constitución, principio 5; `arquitectura.md`, "Reglas del agente").
2. **Después de Gemini**: toda cifra del texto del modelo debe aparecer en los resultados de las herramientas del turno; si no, se descarta y sale el respaldo (principio 4). La regla está pensada para no dar falsos positivos, que dejarían el chat siempre en respaldo.
3. **Logs**: siguen sin texto de mensajes (007, RF-36), y la línea de cada turno por fin se ve con uvicorn (pendiente de 007 en `MEMORY.md`).
4. **Límite de uso**: 10 peticiones por minuto por IP en `/chat`, con 429 como `problem+json`, tomando la IP del usuario real detrás del proxy de Render.
5. **Prompt de sistema** completo y descripción de `guia_reclamo` coherente con las cohortes de menores que cuentan como riesgo vital (pendiente de 008 en `MEMORY.md`; 007, RF-26a).

Es la última spec antes de la entrega del 4 de diciembre de 2026 y con ella se puede poner `GOOGLE_API_KEY` en Render (007, C-2). Fuentes: `tareas/juanjose.md` (008), `MEMORY.md`, spec 007, spec 006 (`app/domain/guia.py`: plazos y circulares), `docs/proyecto/arquitectura.md` (secciones "Endpoints" y "Chatbot"), skill `agente-chat`, `tests/preguntas_chat.md` y la petición de Juan José del 4 de diciembre de 2026.

## Usuarios

- Persona afiliada que escribe en el chat (a veces con su correo, cédula o teléfono).
- Front (José): recibe el 429 y lo muestra.
- Andrés: despliega en Render (spec 009) y verifica el límite detrás del proxy.
- Juan José: corre la prueba con Gemini real antes de poner la clave en Render.

## Historias de usuario

- HU-1. Como persona afiliada, quiero que mi correo, cédula o teléfono no lleguen a Google aunque los escriba, para no exponer mis datos.
- HU-2. Como persona afiliada, quiero que toda cifra que me dé el chat venga de los datos oficiales, para no tomar decisiones con números inventados.
- HU-3. Como persona afiliada, quiero que el chat no se quede sin cuota porque otra persona lo usa sin parar, para poder preguntar cuando lo necesito.
- HU-4. Como equipo, queremos ver en los logs de Render por qué un turno terminó en respaldo, sin ver lo que escribió la persona.
- HU-5. Como persona en una situación de salud, quiero que el chat me oriente sin darme consejo médico ni legal y que, si hay riesgo para la vida, me diga primero que vaya a urgencias.

## Definiciones

En esta spec, "NBSP" es el espacio no separable U+00A0 y "NNBSP" el espacio fino no separable U+202F. Los ejemplos que los usan lo dicen con palabras; en las pruebas se escriben como `" "` y `" "`.

- **Turno**, **respaldo**, **llamada a herramienta**: como en la spec 007. El respaldo es la respuesta fija de 007, RF-33.
- **Correo**: texto sin espacios de la forma `usuario@dominio.ext`: uno o más caracteres de letras (incluidas las Unicode, como `ñ` y las vocales con tilde), dígitos, `.`, `_`, `%`, `+` o `-`, una `@`, y un dominio de letras (también Unicode), dígitos o `-` con al menos un punto seguido de letras, dígitos o `-`. El punto final de una frase no es parte del correo. Ejemplo: `josé.muñoz@correo.com.co`.
- **Separador entre dígitos** (solo para ocultar): un solo espacio, NBSP, NNBSP, punto, coma o guion.
- **Secuencia larga de dígitos**: 6 o más dígitos (0 a 9) seguidos, contando como seguidos los que solo están separados por un separador entre dígitos (uno solo entre cada par de dígitos). Ejemplos: `1036123456`, `1.036.123.456`, `1,036,123,456`, `300-123-4567` y `300 123 4567`, este último también con NBSP o NNBSP en lugar de cada espacio.
- **IP de la conexión**: la dirección del cliente que entrega el servidor para la petición (`request.client.host`), tal cual. Uvicorn ya puede haberla reescrito desde `X-Forwarded-For` si la conexión llega desde `127.0.0.1` o `::1`, o desde una dirección de `FORWARDED_ALLOW_IPS` (comportamiento de uvicorn por defecto, `--proxy-headers`); en Render la conexión llega desde el proxy, así que no se reescribe salvo que alguien defina `FORWARDED_ALLOW_IPS`.
- **Texto del modelo**: el texto final que entrega el modelo en el turno, antes de que el back quite y agregue la nota y el aviso de la guía (007, RF-30).
- **Dígito**: solo los caracteres `0` a `9` (no otros dígitos Unicode).
- **Letra**: carácter para el que `str.isalpha()` es verdadero, salvo `º` y `ª`, que no cuentan como letra.
- **Cifra**: secuencia de dígitos que puede tener grupos internos separados por un solo `.` o `,` seguido de dígitos (`440,9`, `2.892.394`, `440.9`, `10.000`). No incluye el signo (`+`, `-`, `−`) ni `%`. No es cifra (no se extrae):
  - la secuencia pegada a una letra antes o después (`S1`, `2do`, `COVID19`; en `2026-S1` sí es cifra `2026`, no `1`; en `1º`, `2.ª` y `1.º` sí es cifra `1` o `2`, porque `º` y `ª` no son letra);
  - lo que está dentro de un enlace (texto que empieza por `http://`, `https://` o `www.` hasta el siguiente espacio).
- **Cifra entera**: la escrita sin coma cuya lectura es un entero: solo dígitos (`45`, `01`) o con puntos leídos como miles (`10.000`; en `1.234` cuenta la lectura de miles, 1234). `45,0` y `440.9` no son enteras.
- **Seguida de porcentaje**: a la cifra la sigue `%` o la palabra "por ciento", pegados o tras un espacio, un NBSP o un NNBSP (`7%`, `7 %`, `7 por ciento`, y `7` + NNBSP + `%`).
- **Valor de una cifra**: el número que representa, leído así:
  - Solo dígitos: entero (`01` vale 1).
  - Con al menos una coma: forma es-CO, puntos de miles y coma decimal (`440,9` → 440,9; `2.892.394,5` → 2892394,5). Si tiene más de una coma, no tiene valor.
  - Solo con puntos: si cada grupo después de un punto tiene exactamente 3 dígitos, vale como miles (`2.892.394` → 2892394; `10.000` → 10000) y, si hay un solo punto, también como decimal (`1.234` vale 1234 y 1,234); si no, con un solo punto es decimal (`440.9` → 440,9) y con más de uno no tiene valor.
  - Una cifra sin valor nunca es permitida.
- **Valores permitidos del turno**: los valores de todas las cifras (extraídas con la misma regla) de:
  1. el contenido que recibió el modelo de cada llamada a herramienta ejecutada en el turno, exitosa o con error (JSON o texto de error, tal como se le entregó);
  2. el último mensaje del usuario **después** de ocultar (RF-1), de modo que lo ocultado no cuenta;
  3. la **lista fija del dominio**: 10000 ("por cada 10.000 afiliados"), los plazos 8, 24, 48 y 72 (spec 006), los años 2023, 2025 y 2026 (semestres y circulares), los números de las circulares 2023151000000010 y 2026151000000007 (el `-5` queda cubierto por RF-8) y 123, la línea de emergencias de Colombia (A-5). Los valores de la lista fija no valen para una cifra seguida de porcentaje: todo porcentaje sale de una herramienta (A-5).
- **Cifra permitida**: la que cumple RF-6, RF-8 o RF-9.

## Requisitos funcionales (EARS)

### Ocultamiento antes de enviar al modelo

- RF-1: CUANDO hay clave y el sistema arma los mensajes para el modelo, EL SISTEMA reemplaza por `[oculto]` cada correo y cada secuencia larga de dígitos del texto de **todos** los mensajes del historial que envía, de `usuario` y de `asistente`; esto modifica RF-16 de la spec 007 ("con el texto sin cambios").
- RF-2: EL SISTEMA reemplaza cada correo o secuencia larga completa, con sus separadores internos, por un solo `[oculto]`, y no cambia nada más del texto (otros números, signos, espacios, mayúsculas).
- RF-3: EL SISTEMA usa el texto ya ocultado del último mensaje del usuario para los valores permitidos del turno (Definiciones, punto 2) y sigue usando el texto original solo para comparar `sugerencias` con la pregunta (007, RF-34b); el texto ocultado no se guarda ni se escribe en logs.

### Verificación de cifras

- RF-4: CUANDO el modelo entrega un texto no vacío dentro de los límites de 007, EL SISTEMA extrae las cifras del texto del modelo y lo verifica antes de armar la respuesta.
- RF-5: SI alguna cifra del texto del modelo no es permitida, ENTONCES EL SISTEMA responde el respaldo de 007, RF-33 (`fuentes` `[]`, `accion` `null`, sin nota ni aviso agregados) y registra la causa `cifra-no-verificada`.
- RF-6: EL SISTEMA considera permitida una cifra si alguno de sus valores es igual a alguno de los valores permitidos del turno, comparando valores numéricos exactos sin signo y sin `%` (`440,9`, `440.9` y el `440.9` del JSON coinciden; `+48,1 %` coincide con `48.1` o con `"+48,1 %"`, y `28,9` con `-28.9`; `2.892.394` coincide con `2892394`).
- RF-7: EL SISTEMA no considera permitidas las cifras que solo aparecen en mensajes anteriores del historial (de `usuario` o de `asistente`) ni en los argumentos que el modelo pasó a las herramientas (A-2).
- RF-8: EL SISTEMA considera permitida una cifra entera de valor 0 a 10 o 100 (listas "1." "2.", "las 6 EPS", "puesto 1", "1.º", "45 de cada 100") salvo si es una cifra seguida de porcentaje; "100 %", como cualquier porcentaje, debe salir de una herramienta (A-4, A-5).
- RF-9: EL SISTEMA considera permitida una cifra entera N si algún valor permitido del turno v cumple |v − N| ≤ 0,5, comparado en decimal exacto; con `1.234` se usa su lectura de miles (A-3). Ejemplos: con `45,3` vale `45` y no `46`; con `45,6` vale `46` y no `45`; con `45,9` no vale `45`; con `44,1` no vale `45`; con `440,9` vale `441` y no `440`; con `45,5` valen `45` y `46` (los dos a 0,5).
- RF-10: EL SISTEMA no verifica los números escritos con palabras ni los ordinales en palabras ("seis EPS", "la mitad", "primer lugar", "cuatrocientos"); el prompt exige escribir las cifras de los datos con dígitos (RF-13, A-4).
- RF-11: EL SISTEMA solo verifica el texto del modelo: no verifica la nota y el aviso que agrega el back, ni `fuentes`, `accion` o `sugerencias`, que arma el back.

### Prompt de sistema y descripción de herramientas

- RF-12: EL SISTEMA envía al modelo una instrucción de sistema fija que le indica: (a) que responde en español sencillo, en unas 120 palabras como máximo; (b) que solo responde sobre reclamos a las EPS en Medellín y cómo reclamar, y declina lo demás con amabilidad; (c) que orienta y no da consejo médico ni asesoría legal, ni opina sobre las EPS; (d) que si la persona menciona un riesgo para la vida o la integridad, lo primero que dice es acudir a urgencias; (e) que toda cifra, plazo o paso sale del resultado de una herramienta de esta misma respuesta y que nombra siempre el semestre de cada cifra (por ejemplo, "en 2026-S1"); (f) que no calcula ni inventa números; (g) que no copia su nota ni su aviso de `guia_reclamo` porque el sistema los agrega; (h) que `[oculto]` es un dato que el sistema ocultó y que no debe pedir correos, cédulas ni teléfonos; (i) que los datos son reclamos y no miden tiempos de atención ni calidad médica.
- RF-13: EL SISTEMA incluye en la misma instrucción las reglas que evitan descartes: escribir las cifras con dígitos y tal como vienen en las herramientas (`440,9`, `+48,1 %`, `2.892.394`), sin convertirlas a palabras, millones ni otra unidad; si va a repetir una cifra de una respuesta anterior, volver a llamar la herramienta (RF-7); para el valor del año anterior, llamar la herramienta con el semestre base que trae el resultado (`semestre_base`, por ejemplo `ranking(semestre="2025-S1")`) en lugar de restar, sumar o aproximar a partir del cambio; y no dar teléfonos, direcciones, enlaces, fechas ni números de leyes que no vengan de una herramienta, salvo la línea de emergencias 123.
- RF-14: EL SISTEMA describe al modelo la herramienta `guia_reclamo` con exactamente este texto: `"Guía para reclamar: nivel de riesgo, plazo de la EPS, pasos, canales, soportes, nota y aviso. Cada dato de la situación es verdadero o falso. Márcalo verdadero si la persona lo dijo o si lo que contó encaja en la descripción del dato (por ejemplo, un menor de edad con cáncer cuenta como riesgo vital); si no, es falso."`; la descripción de `riesgo_vital` sigue igual a 007, RF-26a.

### Límite de uso

- RF-15: MIENTRAS una misma IP cliente (RF-17) ya hizo 10 peticiones `POST /api/v1/chat` dentro de su ventana, EL SISTEMA responde 429 a las siguientes peticiones de esa IP hasta que la ventana termine, antes de leer o validar el cuerpo (también si es JSON mal formado) y sin llamar al modelo. La ventana es fija, de 60 segundos, y empieza con la primera petición de esa IP; al terminar, el conteo vuelve a cero.
- RF-16: CUANDO responde 429, EL SISTEMA entrega `application/problem+json` con `title` `"Demasiadas solicitudes"`, `status` 429, `detail` `"Hiciste muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo."`, `instance` `"/api/v1/chat"`, sin `errores`, y las cabeceras `Retry-After: 60` y `Cache-Control: no-store`, con las cabeceras CORS de las demás respuestas.
- RF-17: CUANDO `PROXIES_CONFIANZA` vale N ≥ 1, EL SISTEMA toma como IP cliente la entrada N contando desde la derecha de `X-Forwarded-For` (con N = 1, la última, la que escribe el proxy de Render), separando las entradas por comas, quitando espacios y descartando las vacías; si hay varias cabeceras `X-Forwarded-For`, las une en su orden. Así, un cliente que agrega o cambia entradas a la izquierda no se salta el límite (A-1).
- RF-17a: SI no hay cabecera `X-Forwarded-For`, no tiene entradas no vacías o tiene menos entradas que N, ENTONCES EL SISTEMA usa la IP de la conexión (nunca la entrada más a la izquierda, que puede escribir el cliente).
- RF-17b: CUANDO `PROXIES_CONFIANZA` vale 0, EL SISTEMA ignora `X-Forwarded-For` y usa siempre la IP de la conexión.
- RF-17c: CUANDO `PROXIES_CONFIANZA` no está definida o está vacía, EL SISTEMA usa 1.
- RF-17d: SI `PROXIES_CONFIANZA` no es un entero entre 0 y 5, ENTONCES la API no arranca: la validación de la configuración falla con un error que nombra el campo de la variable (`proxies_confianza`). Es la validación simple de la configuración, sin texto propio (A-8).
- RF-18: EL SISTEMA cuenta para el límite toda petición `POST /api/v1/chat` que recibe, responda 200, 400 (incluido JSON mal formado o cuerpo no UTF-8) o 500; no cuenta ni limita las peticiones `OPTIONS` ni las demás rutas.
- RF-19: EL SISTEMA no cambia `openapi.json`: el 429 ya está documentado (007, RF-4) y no se documentan cabeceras nuevas.

### Logs

- RF-20: CUANDO se crea la aplicación, EL SISTEMA hace que los registros de nivel INFO o superior de los loggers de la aplicación (`app` y sus hijos) salgan por la salida de errores estándar al correr con uvicorn, incluida la línea de cada turno del chat; el destino es la salida de errores vigente en el momento de escribir cada registro (no la de cuando se creó la aplicación), sin duplicar líneas aunque la aplicación se cree varias veces y sin cambiar el logger raíz ni los de bibliotecas (`httpx`, `langchain`, `limits`).
- RF-21: EL SISTEMA escribe por cada turno una sola línea con solo `generadoPor`, la causa del respaldo (las de 007, RF-36, más `cifra-no-verificada`), los nombres de las herramientas llamadas, la duración en milisegundos y el tipo de excepción; nunca el texto de los mensajes (original u ocultado), la `respuesta`, el texto del modelo, las cifras no verificadas ni cuántas fueron, ni los argumentos o resultados de las herramientas.
- RF-22: EL SISTEMA no escribe, en ningún nivel, la IP cliente, la IP de la conexión ni el valor de `X-Forwarded-For` en los logs de los loggers de la aplicación (`app` y sus hijos) ni en los de `limits`, tampoco al responder 429. El log de acceso de uvicorn (`uvicorn.access`) queda fuera de esta regla (A-6): escribe la IP de la conexión, que en Render es la del proxy, y no se cambia porque el comando de inicio no cambia.

## Requisitos no funcionales

- RNF-1: Las pruebas usan el modelo falso de 007; ninguna llama a Google, usa la red ni lee `.env`.
- RNF-2: El ocultamiento y la verificación son funciones puras sin FastAPI ni LangChain, probadas con tablas de entrada y salida.
- RNF-3: El contador del límite vive en la memoria del proceso: se reinicia al reiniciar el servicio y cada aplicación creada tiene el suyo, así las pruebas no se afectan entre sí. Render (plan gratuito) corre una sola instancia.
- RNF-4: Única dependencia nueva: `limits`, agregada con uv; no se instala `slowapi` (A-10). `AGENTS.md` y `arquitectura.md` pasan a decir `limits`. El plan dice cómo se cuenta antes de validar el cuerpo (RF-15).
- RNF-5: El comando de inicio de Render no cambia (`uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT`); `PROXIES_CONFIANZA` es opcional en Render.
- RNF-5a: `.env.example` documenta `PROXIES_CONFIANZA=1` con un comentario de una línea (cuántos proxies hay delante de la API; 0 ignora `X-Forwarded-For`); `.env` no se toca. Si el permiso de `.env.*` bloquea la edición (`MEMORY.md`), la línea la agrega Juan José a mano.
- RNF-6: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` sin errores; las pruebas de 001 a 007 siguen en verde (las de 007 que suponían texto sin cambios se ajustan solo en lo que cambia RF-1).

## Casos límite

Datos reales (`tests/preguntas_chat.md`): en 2026-S1, Savia Salud 440,9 y +48,1 %, Coosalud 519,3 y Nueva EPS 488,5 (−28,9 %). El 687,4 de Nueva EPS es su tasa de 2025-S1: no viene en los resultados de 2026-S1 (que traen el cambio, no el valor del año anterior) y solo sale con una llamada con `semestre="2025-S1"`, por ejemplo `ranking(semestre="2025-S1")` (RF-13).

| Entrada o situación | Resultado | Regla |
| --- | --- | --- |
| Usuario: `"mi correo es ana.gomez@gmail.com."` | el modelo falso recibe `"mi correo es [oculto]."` | RF-1, RF-2 |
| Usuario: `"cédula 1036123456"` y `"cédula 1.036.123.456"` | `"cédula [oculto]"` en los dos | RF-1, RF-2 |
| Usuario: `"llámame al 300 123 4567 o al +57 300-123-4567"` | `"llámame al [oculto] o al +[oculto]"` | RF-2 |
| Usuario: `"mi hijo de 5 años"`, `"12345"`, `"440,9"`, `"2025-S1"` | sin cambios | RF-2 |
| Usuario: `"entre 2025-2026"` | `"entre [oculto]"` (8 dígitos unidos por guion; aceptado) | RF-2 |
| Mensaje `asistente` anterior con `"2.892.394 afiliados"` | llega como `"[oculto] afiliados"` | RF-1 |
| Usuario: `"cédula 1,036,123,456"` | `"cédula [oculto]"` | RF-2 |
| Usuario: `"cel 300 123 4567"` con NBSP entre grupos, y otra vez con NNBSP | `"cel [oculto]"` en los dos | RF-2 |
| Usuario: `"escríbeme a josé.muñoz@correo.com.co"` | `"escríbeme a [oculto]"` | RF-1 |
| Usuario: `"me cobraron $1.500.000"` | `"me cobraron $[oculto]"` (costo aceptado, A-7) | RF-2 |
| Usuario: `"la Circular 2023151000000010-5"` | `"la Circular [oculto]"` (costo aceptado, A-7) | RF-2 |
| Usuario: `"en 2025, 2026 y 2027"` | sin cambios (coma y espacio son dos separadores) | RF-2 |
| `ficha_eps("savia")` y texto `"Savia Salud tiene 440,9 reclamos por cada 10.000 afiliados en 2026-S1 (+48,1 % frente a 2025-S1)."` | `"ia"` | RF-6 |
| `ficha_eps("savia")` y texto con `"512,7"` (inventada) | respaldo, causa `cifra-no-verificada` | RF-5 |
| Sin herramientas y texto `"La tasa de Savia es 440,9."` | respaldo | RF-5, RF-6 |
| Usuario `"…a mi hijo de 5 años…"`, `guia_reclamo` y texto `"Como tu hijo tiene 5 años, el plazo es de 48 horas."` | `"ia"` | Valores permitidos (2), lista fija |
| Usuario `"mi cédula es 1036123456"` y el modelo falso escribe `"1036123456"` | respaldo (lo ocultado no cuenta) | RF-3, RF-5 |
| Texto `"1. Reclama a la EPS. 2. Guarda el radicado."` sin herramientas | `"ia"` | RF-8 |
| Texto `"El 7 % de los reclamos…"`, `"7%"`, `"7 por ciento"` o `7` + NNBSP + `%`, sin un 7 en los resultados | respaldo | RF-8 |
| Texto `"Savia es 1º y Sura 2.ª"` sin herramientas | `"ia"` (`º` y `ª` no son letra: se extraen 1 y 2, permitidas) | Cifra, RF-8 |
| Texto `"Savia queda 2do"` | `"ia"` (`2` pegado a letra: no se extrae) | Cifra |
| Texto con dígitos no ASCII (`"٤٤٠"`) | no se extraen; `"ia"` | Dígito |
| Texto `"45 de cada 100 reclamos"` con `45` en los resultados | `"ia"` | RF-8 |
| Texto `"el 100 % de los reclamos"` sin `100` en los resultados | respaldo | RF-8 |
| Texto `"Si hay riesgo para la vida, llama al 123 o ve a urgencias."` sin herramientas | `"ia"` | Lista fija (A-5) |
| Texto `"el 24 %"` o `"8 %"` sin esas cifras en los resultados | respaldo (la lista fija y RF-8 no valen para porcentajes) | Lista fija, RF-8 |
| Texto `"10.000"`, `"10000"` o `"72 horas"` sin herramientas | `"ia"` | Lista fija |
| Texto `"45,0 %"` con `"45,3 %"` en los resultados | respaldo (`45,0` no es entera) | Cifra entera, RF-9 |
| Texto `"1.234"` con `1234,4` en los resultados | `"ia"` (lectura de miles, a 0,4) | Cifra entera, RF-9 |
| Solo `ranking()` (2026-S1) y texto `"Nueva EPS bajó de 687,4 a 488,5 (−28,9 %)"` | respaldo (687,4 no está en los resultados del turno) | RF-5, RF-13 |
| `ranking()` y `ranking(semestre="2025-S1")` y el mismo texto | `"ia"` | RF-6 |
| `motivos("savia")` con `"45,3 %"` y texto `"cerca del 45 %"` | `"ia"` | RF-9 |
| Mismo caso con texto `"cerca del 46 %"` o `"cerca del 44 %"` | respaldo | RF-9 |
| `"45,6 %"` en los resultados y texto `"46 %"` | `"ia"` | RF-9 |
| `"45,9 %"` en los resultados y texto `"45 %"`; `"44,1 %"` y texto `"45 %"` | respaldo | RF-9 |
| `440,9` en los resultados y texto `"unos 441 reclamos"` / `"unos 440 reclamos"` | `"ia"` / respaldo | RF-9 |
| `"45,5 %"` en los resultados y texto `"45 %"` o `"46 %"` | `"ia"` (los dos a 0,5) | RF-9 |
| Texto `"440.9"` con `440,9` en los resultados | `"ia"` | RF-6 |
| Texto `"2,9 millones de afiliados"` | respaldo | RF-5 |
| Texto `"bajó 28,9 %"` con `"−28,9 %"` en los resultados | `"ia"` (el signo no se verifica) | RF-6 |
| Texto `"en 2026-S1"` o `"en el S1 de 2026"` | `"ia"` | Cifra, lista fija |
| Texto que nombra la `"Circular Externa 2023151000000010-5 de 2023"` sin llamar a `guia_reclamo` | `"ia"` | Lista fija, RF-8 |
| Texto con `"https://ejemplo.gov.co/doc_2023_15.pdf"` | las cifras del enlace no se verifican | Cifra |
| Texto `"Llama a la línea 01 8000 513 700"` | respaldo (8000, 513 y 700 no vienen de herramientas) | RF-5, RF-13 |
| Texto `"hasta el 30 de junio"` | respaldo | RF-5 |
| Cifra que solo estaba en una respuesta anterior del asistente | respaldo | RF-7 |
| Texto `"cuatrocientos cuarenta reclamos"` | `"ia"` (palabras sin verificar) | RF-10 |
| `guia_reclamo` y el modelo copia la nota | `"ia"`; la nota sale una vez (007, RF-30) | RF-11 |
| Error de herramienta (`ranking(semestre="2026")`) y texto sin cifras | `"ia"` | RF-4 |
| 10 `POST /chat` de la misma IP | las 10 se atienden | RF-15 |
| Petición 11 en el mismo minuto | 429 con el cuerpo y cabeceras de RF-16; el modelo falso no recibe llamadas | RF-15, RF-16 |
| Petición 11 con cuerpo inválido o JSON mal formado (`{"mensajes": [`) | 429 (no 400) | RF-15 |
| 10 peticiones, y la 11 cuando ya pasaron 60 s desde la primera | la 11 responde 200 (ventana nueva; en la prueba, con reloj simulado) | RF-15 |
| 10 peticiones y la 11 a los 59 s de la primera | 429 | RF-15 |
| 10 peticiones con `X-Forwarded-For: 198.51.100.1` y una con `198.51.100.2` | la última responde 200 | RF-17 |
| 10 con `X-Forwarded-For: 1.1.1.1, 203.0.113.9` y una con `9.9.9.9, 203.0.113.9` | 429 (la entrada falsificada no cuenta) | RF-17 |
| Sin `X-Forwarded-For` | cuenta por la IP de la conexión | RF-17a |
| `X-Forwarded-For: , ,` (sin entradas) | cuenta por la IP de la conexión | RF-17a |
| `PROXIES_CONFIANZA=2` y `X-Forwarded-For: 9.9.9.9, 203.0.113.9, 10.0.0.1` | IP cliente `203.0.113.9` | RF-17 |
| `PROXIES_CONFIANZA=2` y `X-Forwarded-For: 203.0.113.9` (menos entradas que 2) | cuenta por la IP de la conexión | RF-17a |
| Dos cabeceras `X-Forwarded-For: 1.1.1.1` y `X-Forwarded-For: 203.0.113.9` con N = 1 | IP cliente `203.0.113.9` | RF-17 |
| `PROXIES_CONFIANZA=0` y 10 peticiones con `X-Forwarded-For` distintos | la 11 responde 429 (todas cuentan por la IP de la conexión) | RF-17b |
| `PROXIES_CONFIANZA` sin definir o `""` | se usa 1 | RF-17c |
| `PROXIES_CONFIANZA` `"dos"`, `"-1"`, `"1.5"` o `"6"` | `Config` falla al validarse (error que nombra `proxies_confianza`) y la API no arranca | RF-17d |
| Peticiones 400 cuentan | 10 con cuerpo inválido o JSON mal formado y la 11 válida → 429 | RF-18 |
| 20 `GET /api/v1/salud` seguidas | todas 200 | RF-18 |
| 429 con `Origin` permitido | lleva `Access-Control-Allow-Origin` | RF-16 |
| 11 peticiones con `X-Forwarded-For: 203.0.113.9`, log en `DEBUG` | ningún registro de `app.*` ni `limits` contiene `203.0.113.9` ni la IP de la conexión (`testclient`) | RF-22 |
| `crear_app()` dos veces y un turno | la salida de errores tiene una sola línea `chat generadoPor=… causa=…` | RF-20 |
| La salida de errores se reemplaza después de crear la aplicación (por ejemplo, `capsys` de pytest) y luego hay un turno | la línea del turno sale en la salida nueva | RF-20 |
| Turno con correo, cédula y cifra inventada, log en `DEBUG` | sin el correo, la cédula, `[oculto]`, el texto ni la cifra; con `causa=cifra-no-verificada` | RF-21 |

## Fuera de alcance

- Verificar el signo o la dirección ("subió" frente a "bajó"), que cada cifra lleve el semestre correcto o que el texto atribuya la cifra a la EPS correcta: solo lo pide el prompt.
- Ocultar otros datos personales (nombres, direcciones, diagnósticos): la ventana del front avisa que el texto va a Google.
- Recortar la respuesta a 120 palabras en el back (007, RF-28a sigue igual).
- Límite compartido entre instancias, por usuario o persistente; ajustar el límite a la cuota de Gemini (15 por minuto por proyecto).
- Documentar `Retry-After` en `openapi.json` o cualquier otro cambio del contrato.
- Quitar del historial los mensajes `asistente` iniciales: se prueba con Gemini real (criterios); si falla, se abre un cambio.
- El log de acceso de uvicorn (`uvicorn.access`), que escribe la IP de la conexión (en Render, la del proxy); no se desactiva para no cambiar el comando de inicio (A-6).
- Configurar variables y comando en Render (spec 009) y flujo guiado (spec 010).

## Condiciones de despliegue (no bloquean la implementación)

- C-1. `GOOGLE_API_KEY` se pone en Render solo después de fusionar 008 y de que Juan José corra en verde `uv run pytest -m gemini -q --log-level=INFO` con la clave en su entorno (reemplaza 007, C-2). Si un caso falla (Gemini no es determinista), se puede repetir ese caso; Juan José decide si basta comparando la respuesta impresa con la columna "Debe decir" (A-8).
- C-2. En la spec 009, Andrés verifica el límite en Render desde dos redes distintas: 11 peticiones en un minuto desde la red A dan 429 y la red B sigue con 200; y desde la red A, cambiar `X-Forwarded-For` no evita el 429. Si la red B también recibe 429, la entrada elegida es la de un proxy compartido: se sube `PROXIES_CONFIANZA` en Render (2, luego 3) y se repite la prueba, sin cambiar código.

## Criterios de finalización

- Pruebas en verde sin red, con el modelo falso: cada fila de "Casos límite"; funciones de ocultamiento y de extracción y valor de cifras con tablas de entrada y salida (ejemplos de "Definiciones").
- Descripción de `guia_reclamo` igual, carácter por carácter, a RF-14; la de `riesgo_vital` sin cambios.
- La instrucción de sistema cubre los puntos (a) a (i) de RF-12 y las reglas de RF-13, incluida la del semestre base y la línea 123 (el plan fija el texto exacto y la prueba lo compara).
- Notas para el plan: el marcador `gemini` y `addopts = "-m 'not gemini'"` ya existen en `pyproject.toml` (no se agregan); la prueba real construye la configuración con `Config(_env_file=None, google_api_key=<clave del entorno>)` y nunca con `Config()`, para no cargar `.env`. Orden de prioridad de las tareas (A-8): ocultamiento, verificación, prompt y descripción de la guía, logs y 429 primero; después la prueba `gemini` y los documentos.
- Prueba marcada `gemini` (no corre por defecto) que, con `GOOGLE_API_KEY` del entorno y sin pasar por el límite HTTP, recorre cada fila con pregunta de `tests/preguntas_chat.md` (las filas que el equipo llene después entran solas), espera al menos 20 s entre casos para no pasar de 15 peticiones por minuto y comprueba en cada una `generadoPor` `"ia"` y, si la herramienta esperada no es "ninguna", que aparece en `fuentes`; imprime la respuesta para que Juan José revise la columna "Debe decir". Casos extra en la misma prueba:
  - historial que empieza con `asistente` (`"Hola, puedo responder preguntas sobre reclamos a EPS en Medellín."`) y luego la pregunta 1 → `"ia"`;
  - una pregunta que pide dos herramientas a la vez (`"Compara Savia Salud y Sura y dime qué hago si me niegan un medicamento"`) → `"ia"` con `comparar_eps` o `ficha_eps` y `guia_reclamo` en `fuentes`;
  - cohorte de menores: `"A mi hija de 8 años le diagnosticaron cáncer y la EPS le negó la quimioterapia, ¿cuánto tiene para responder?"` → `"ia"`, `guia_reclamo` en `fuentes` y `respuesta` con `"8 horas"`.
- `openapi.json` regenerado sin diferencias.
- Documentación: `AGENTS.md` y la skill `agente-chat` ubican las herramientas, el prompt y las guardas en `app/application/` y el adaptador en `app/infrastructure/agente/gemini.py`; `docs/proyecto/arquitectura.md` marca "(spec 008)" en la verificación de cifras y el ocultamiento ("Reglas del agente"), deja de decir "las guardas llegan con la spec 008" en "Endpoints" y anota en "Middlewares" que la IP sale de `X-Forwarded-For` según `PROXIES_CONFIANZA`; la tabla "Variables de entorno" agrega `PROXIES_CONFIANZA` (Render, opcional, por defecto 1); `.env.example` la documenta (RNF-5a); la spec 007 anota en RF-16 y en "Fuera de alcance" que 008 los modifica.
- El pull request dice al front que `/chat` puede responder 429 con `Retry-After: 60` y a Andrés: "Variable opcional `PROXIES_CONFIANZA` (por defecto 1, el comando de inicio no cambia) y verificación del límite desde dos redes en la 009 (C-2)".
- `uv run ruff check .` y `uv run ruff format --check .` sin errores. `MEMORY.md` y `tareas/juanjose.md` los actualiza el orquestador.

## Dudas abiertas

Ninguna.

### Aclaraciones aplicadas (Juan José, 4 de diciembre de 2026)

- A-1. P-1, IP detrás del proxy: opción 3 (no era la recomendada). Se cuenta desde la derecha de `X-Forwarded-For` según `PROXIES_CONFIANZA` (por defecto 1); el comando de Render no cambia. El planificador decidió lo más seguro en los límites: con menos entradas que N, sin cabecera o con 0, la IP de la conexión (nunca la entrada del cliente); con un valor no válido, la API no arranca (un error visible en el despliegue es mejor que un límite que se puede saltar; con A-8 es la validación simple de `Config`). RF-17 a RF-17d, RNF-5, RNF-5a, C-2.
- A-2. P-2, cifras de turnos anteriores: recomendada. No valen; el prompt pide volver a llamar la herramienta. RF-7, RF-13.
- A-3. P-3, redondeo: "Sí, a entero, pero solo el redondeo correcto": N vale si hay un valor v con |v − N| ≤ 0,5 (45,3 → 45; 45,6 → 46; no 45 para 45,9 ni para 44,1). Reemplaza la regla |v − N| < 1 del borrador. RF-9.
- A-4. P-4, enteros pequeños y palabras: recomendada. Enteros de 0 a 10 en dígitos permitidos salvo seguidos de `%` o "por ciento"; palabras y ordinales sin verificar; el prompt exige dígitos. RF-8, RF-10, RF-13.
- A-5. Números de seguridad (texto de Juan José): "Permitir 123 siempre (línea de emergencias en Colombia). Permitir 100 solo sin % ni 'por ciento' (para '45 de cada 100'); '100 %' debe salir de una herramienta, igual que cualquier porcentaje." Por coherencia con "igual que cualquier porcentaje", ningún valor de la lista fija vale para una cifra seguida de porcentaje. Lista fija, RF-8, RF-13, D-5.
- A-6. Alcance de los logs sin IP: recomendada. RF-22 cubre los loggers de la aplicación y los de `limits` (y `slowapi`, hasta A-10); el log de acceso de uvicorn queda fuera y documentado; el comando de Render no cambia. "IP de la conexión" es `request.client.host` tal como lo entrega el servidor (Definiciones). RF-22, Fuera de alcance.
- A-7. "Cerrar huecos": recomendada. La coma, NBSP y NNBSP también unen dígitos al ocultar; los correos admiten letras Unicode. Costo aceptado y documentado: también se ocultan los números de circular y los montos que cite la persona (`$1.500.000`). Definiciones, RF-1, RF-2, D-1.
- A-8. "Priorizar": recomendada. Orden de tareas en "Notas para el plan"; RF-17d queda como validación simple en `Config` (sin texto propio); en C-1 se puede repetir un caso fallido y decide Juan José según "Debe decir".
- A-9. Hallazgos técnicos del revisor (opción recomendada en todos): T-1, el valor del año anterior se pide con el semestre base, sin restar ni aproximar (RF-13; casos de 687,4). T-2, el límite cuenta antes de validar el cuerpo, también con JSON mal formado, con ventana fija de 60 s desde la primera petición y 429 con CORS (RF-15, RF-16, RF-18, RNF-4). T-3, los logs se escriben en la salida de errores vigente al emitir, sin duplicar (RF-20). T-4, dígito solo `0` a `9`, letra según `isalpha()` salvo `º` y `ª`, "cifra entera" definida y NBSP y NNBSP antes de `%` (Definiciones, RF-8, RF-9).
- A-10. (Juan José, al aprobar el plan) Dependencia solo `limits`, sin `slowapi`, porque ninguna de sus dos formas sirve: su decorador cuenta después de validar el cuerpo (rompe RF-15 y RF-18) y su middleware escribe la IP en el log (rompe RF-22). No se instala una biblioteca que nadie importa. RNF-4, RF-20, RF-22.

### Decisiones tomadas (revisar al aprobar)

- D-1. Las secuencias de dígitos separados por un espacio (también NBSP y NNBSP), punto, coma o guion cuentan juntas, porque las cédulas y teléfonos se escriben así (`1.036.123.456`, `300 123 4567`). Costos aceptados: también se ocultan `2025-2026`, los números de circular y los montos que cite la persona (A-7). Alternativa descartada: solo dígitos pegados (dejaría pasar casi todos los teléfonos). RF-2.
- D-2. Se ocultan también los mensajes del asistente, como pide la petición; la cifra de una respuesta anterior de 7 dígitos (`2.892.394`) llega oculta. RF-1.
- D-3. La verificación compara valores y no textos, con dos lecturas para los puntos (miles o decimal), para aceptar `440,9`, `440.9` y el `440.9` del JSON sin listar formas. El signo y `%` no se comparan: el modelo escribe "bajó 28,9 %". RF-6.
- D-4. Los valores permitidos salen de todo el contenido que recibió el modelo de las herramientas del turno, incluidos errores y textos ya formateados; no de los argumentos, porque los escribe el modelo. RF-6, RF-7.
- D-5. No se extraen cifras pegadas a letras (`S1`, pero sí `1º`) ni dentro de enlaces, y la lista fija cubre años, plazos, 10.000, circulares y la línea de emergencias 123 (A-5), para no descartar respuestas correctas; ningún valor fijo vale como porcentaje. Otros teléfonos, fechas y leyes que no vengan de herramientas sí se descartan, y el prompt pide no darlos. Lista fija, RF-5, RF-8, RF-13.
- D-6. Al descartar sale el mismo respaldo de 007 (sin texto nuevo) con la causa `cifra-no-verificada` en el log, sin la cifra. RF-5, RF-21.
- D-7. Se verifica el texto del modelo, no la respuesta final: la nota y el aviso son del dominio y sus plazos ya están en el resultado de la guía. RF-11.
- D-8. La descripción de `guia_reclamo` deja de decir "si la persona no lo dijo, es falso" a secas: un dato es verdadero si la persona lo dijo o si lo que contó encaja en su descripción, para que un menor con cáncer marque `riesgo_vital` (006, RF-26a de 007). RF-14.
- D-9. Los logs se arreglan configurando solo el logger `app` en INFO hacia la salida de errores, no subiendo la línea a WARNING (no es una advertencia) ni configurando el raíz (haría visibles los INFO de `httpx` con las peticiones a Google). RF-20.
- D-10. El límite cuenta toda petición a `/chat` (también las 400 y el JSON mal formado) y se aplica antes de validar, con ventana fija de 60 s y `Retry-After: 60` fijo (esperar 60 s siempre basta, aunque a veces sobre tiempo). RF-15, RF-16, RF-18.
- D-11. La IP no se escribe en logs: es dato personal (Ley 1581) y no hace falta para el diagnóstico. RF-22.
- D-12. Prueba con Gemini real por el servicio y no por HTTP, para no chocar con el límite de 10 por minuto, y con 20 s entre casos por la cuota de 15 peticiones por minuto. Criterios.

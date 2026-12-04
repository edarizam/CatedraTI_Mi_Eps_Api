# Spec 001 — Esqueleto de la API
Estado: implementada
Responsable: Andrés · Repositorio: CatedraTI_Mi_Eps_Api · Depende de: ninguna

## Contexto y objetivo

Todavía no hay código de la API. Esta spec deja la base sobre la que se construyen las demás (panorama, ficha, chat) y lo mínimo para publicar en Render (spec 009): configuración por variables de entorno, el endpoint `GET /api/v1/salud`, errores uniformes `application/problem+json`, CORS, compresión GZip, alias camelCase en el contrato y el archivo `openapi.json` que consume el front.

`/salud` es la primera llamada del front al abrir. Sirve para despertar el servidor de Render, que en el plan gratuito se apaga tras 15 minutos sin tráfico, y con `version` el front decide si su copia de Medellín en el navegador sigue vigente (ver `docs/proyecto/arquitectura.md`, "Caché en el navegador y arranque"). Ese mismo valor le sirve al equipo para saber si los datos desplegados ya se actualizaron.

## Usuarios

- Front (`CatedraTI_Mi_Eps_Web`): llama a `/salud` y lee los errores `problem+json`.
- Equipo del back: construye las siguientes specs sobre esta base y consulta `/salud` para ver qué datos están desplegados.
- Render: arranca el servicio y lo usa para comprobar que está vivo.

## Historias de usuario

- HU-1. Como front, quiero consultar `/api/v1/salud` para despertar el back en Render, saber cuándo ya responde y qué versión de datos tiene, y así decidir si refresco mi copia de Medellín.
- HU-2. Como front, quiero que todo error de la API llegue con la misma forma `problem+json` para manejarlo en un solo lugar (única excepción: la verificación previa de CORS rechazada, RF-15).
- HU-3. Como front, quiero un `openapi.json` siempre al día para generar mis tipos sin adivinar campos.
- HU-4. Como integrante del back, quiero la configuración centralizada en variables de entorno para desplegar en Render sin tocar código ni subir secretos.

## Definiciones

- **`datosHasta`**: versión de los datos publicada por el back; es el valor del campo `hasta` de `meta.json`, tal cual (con los datos v1 vale `"2026-06"`).
- **Problema**: cuerpo de error según RFC 9457 con `type`, `title`, `status`, `detail` e `instance` (y `errores` opcional), servido con `Content-Type: application/problem+json`.
- **Orígenes permitidos**: los valores de `CORS_ORIGIN`, una lista separada por comas.
- **Verificación previa (preflight)**: petición `OPTIONS` del navegador con `Origin` y `Access-Control-Request-Method`.

## Requisitos funcionales (EARS)

### Salud

- RF-1: CUANDO se recibe `GET /api/v1/salud`, EL SISTEMA responde 200 con el cuerpo `{"data": {"estado": "ok", "version": <datosHasta>}, "meta": {"datosHasta": <datosHasta>}}`.
- RF-2: CUANDO responde `GET /api/v1/salud`, EL SISTEMA incluye la cabecera `Cache-Control: no-store`.
- RF-3: EL SISTEMA toma `datosHasta` del campo `hasta` de `meta.json` dentro de la carpeta `DATOS_DIR`, sin validar su formato; con los datos v1 del repositorio, `/salud` devuelve `"version": "2026-06"`.
- RF-4: CUANDO arranca, EL SISTEMA lee `meta.json` una sola vez y lo conserva en memoria; responder `/salud` no lee archivos ni llama servicios externos (incluido Gemini).
- RF-5: SI al arrancar `meta.json` no existe, no es JSON válido o no tiene el campo `hasta`, ENTONCES EL SISTEMA no arranca y escribe en el log un mensaje que nombra la ruta del archivo y el problema.

### Configuración

- RF-6: EL SISTEMA lee su configuración de las variables de entorno `GOOGLE_API_KEY`, `LLM_MODEL`, `CORS_ORIGIN` y `DATOS_DIR`; cuando no están definidas, `DATOS_DIR` vale `data/processed` y `CORS_ORIGIN` vale `http://localhost:3000` (puerto por defecto de Next.js).
- RF-7: EL SISTEMA interpreta `CORS_ORIGIN` como una lista de orígenes separados por comas, sin espacios alrededor de cada valor (`"https://a.vercel.app, http://localhost:3000"` permite los dos).
- RF-8: SI `GOOGLE_API_KEY` o `LLM_MODEL` no están definidas, ENTONCES EL SISTEMA arranca igual y `/salud` responde 200.
- RF-9: EL SISTEMA nunca incluye el valor de `GOOGLE_API_KEY` en respuestas HTTP, en el log ni en `openapi.json`.

### Errores `problem+json`

- RF-10: SI se pide una ruta que no existe, ENTONCES EL SISTEMA responde 404 con `Content-Type: application/problem+json` y un cuerpo con `type`, `title`, `status` (404), `detail` e `instance`.
- RF-11: SI la validación de parámetros o cuerpo de una petición falla, ENTONCES EL SISTEMA responde 400 (nunca 422) como problema, con un campo adicional `errores`: lista con un elemento `{campo, mensaje}` por cada error, donde `campo` es la ruta del dato (por ejemplo, `query.semestre`) y `mensaje` es el mensaje del validador.
- RF-12: EL SISTEMA nunca repite en `errores` ni en `detail` el valor recibido en la petición; si el mensaje del validador lo contiene, se quita del mensaje.
- RF-13: SI ocurre una excepción no controlada, ENTONCES EL SISTEMA responde 500 como problema con un `detail` genérico en español, sin traza, sin nombres de clases internas y sin texto enviado por el usuario.
- RF-14: SI se produce cualquier otro error HTTP (por ejemplo, 405 por método no permitido), ENTONCES EL SISTEMA responde como problema con ese mismo código de estado.
- RF-15: SI llega una verificación previa de CORS desde un origen no permitido, ENTONCES EL SISTEMA responde con la respuesta por defecto del framework, sin `Access-Control-Allow-Origin`; es la única respuesta de error que no es `problem+json`.
- RF-16: EL SISTEMA llena los problemas así: `type` = `"about:blank"`; `title` = frase en español fija por código (400 "Solicitud inválida", 404 "No encontrado", 405 "Método no permitido", 500 "Error interno") y `"Error"` para cualquier otro código; `status` = código HTTP; `instance` = ruta pedida sin la cadena de consulta.

### CORS y compresión

- RF-17: CUANDO llega una petición con cabecera `Origin` igual a un origen permitido, EL SISTEMA responde con `Access-Control-Allow-Origin` igual a ese origen, también en las respuestas de error 404, 400 y 500.
- RF-18: CUANDO llega una verificación previa desde un origen permitido, EL SISTEMA la acepta para los métodos `GET` y `POST` y la cabecera `Content-Type`.
- RF-19: SI una petición que no es verificación previa trae un `Origin` no permitido, ENTONCES EL SISTEMA la atiende normalmente y responde sin la cabecera `Access-Control-Allow-Origin`.
- RF-20: CUANDO el cliente envía `Accept-Encoding: gzip` y el cuerpo de la respuesta supera 1.000 bytes, EL SISTEMA responde comprimido con `Content-Encoding: gzip`; con 1.000 bytes o menos, responde sin comprimir.

### Contrato

- RF-21: EL SISTEMA expone todos los campos JSON de sus esquemas en camelCase; los nombres con números quedan en minúscula (`tasa_10k` → `tasa10k`, `datos_hasta` → `datosHasta`).
- RF-22: EL SISTEMA documenta en su especificación OpenAPI `GET /api/v1/salud` con su esquema de respuesta 200 y su respuesta 500 con tipo `application/problem+json` y el esquema del problema (`type`, `title`, `status`, `detail`, `instance` y `errores` opcional).
- RF-23: CUANDO se ejecuta `uv run python scripts/exportar_openapi.py`, EL SISTEMA escribe `openapi.json` en la raíz del repositorio con la especificación OpenAPI de la aplicación; ejecutarlo dos veces seguidas deja el archivo idéntico.
- RF-24: SI el `openapi.json` del repositorio difiere de la especificación que genera la aplicación, ENTONCES la suite de pruebas falla.

## Requisitos no funcionales

- RNF-1: Python 3.12 y dependencias gestionadas con uv; `uv sync` instala todo y `uv.lock` va al repositorio.
- RNF-2: `uv run pytest -q`, `uv run ruff check .` y `uv run ruff format --check .` terminan sin errores.
- RNF-3: El servicio arranca con el comando de Render de `docs/proyecto/arquitectura.md` (`uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
- RNF-4: Existe `.env.example` con las cuatro variables, sin valores secretos; ningún `.env` real entra al repositorio.
- RNF-5: Solo se crean los módulos que esta spec usa; no se crean capas vacías (constitución, principio 7).
- RNF-6: Lo que `/salud` no permite verificar (400, 500, GZip y camelCase con `tasa_10k`) se prueba con rutas y esquemas que existen solo en las pruebas; no forman parte de la aplicación ni aparecen en `openapi.json`.
- RNF-7: La documentación interactiva del framework (`/docs`) queda activa tal como viene por defecto.

## Casos límite

- `CORS_ORIGIN` con barra final (`https://x.vercel.app/`): se compara sin la barra final, porque el navegador envía `Origin` sin ella.
- `meta.json` con campos adicionales a `hasta`: se ignoran.
- `hasta` con un formato distinto de `AAAA-MM`: se publica tal cual; no se valida.
- `DATOS_DIR` relativo: se resuelve desde el directorio donde se ejecuta el servicio (la raíz del repositorio en local y en Render).
- `/salud` responde menos de 1.000 bytes: nunca va comprimida.
- `POST /api/v1/salud`: 405 como problema (RF-14).
- `GET /api/v1/salud/` (con barra final): se acepta el comportamiento por defecto del framework (redirección a `/api/v1/salud`).

## Fuera de alcance

- Endpoints de panorama, ficha, metadatos y chat (specs 004, 005 y las de chat).
- Límite de peticiones con slowapi y el 429 (spec del chat).
- Qué se escribe en el log cuando ocurre una excepción (cuerpos, mensajes): se define en la spec del chat.
- Títulos propios para otros códigos (429 y los que hagan falta): se agregan en las specs que los usen.
- Carga y validación de los demás archivos de `data/processed/` (solo se lee `meta.json`).
- Cabeceras `Cache-Control` de los demás endpoints.
- Despliegue en Render y configuración de variables allí (spec 009).
- Generación de `api-types.ts` en el front.

## Criterios de finalización

- Pruebas en verde que cubren: `/salud` con su cuerpo y `Cache-Control` (RF-1 a RF-3); arranque fallido sin `meta.json`, con JSON inválido y sin `hasta` (RF-5); lista de `CORS_ORIGIN` (RF-7); 404, 405, 400 sin el valor recibido y 500 como problema (RF-10 a RF-14, RF-16); CORS con origen permitido, incluido un 500, preflight permitido y origen no permitido (RF-15, RF-17 a RF-19); GZip (RF-20); alias `tasa_10k` → `tasa10k` (RF-21); problema en la respuesta 500 de `openapi.json` (RF-22) y `openapi.json` al día (RF-24).
- `openapi.json` generado y en el repositorio, sin rutas de prueba.
- `uv run uvicorn app.main:app --reload` y `curl localhost:8000/api/v1/salud` devuelven `{"data":{"estado":"ok","version":"2026-06"},"meta":{"datosHasta":"2026-06"}}`.
- `uv run ruff check .` y `uv run ruff format --check .` sin errores.
- Pull request avisa al front que ya existe `openapi.json`.

## Dudas abiertas

- Pendiente de integración (no bloquea esta spec): la URL real del front en Vercel para `CORS_ORIGIN` todavía no se conoce; se configura en Render en la spec 009.

### Decisiones tomadas

- D-1. `datosHasta` y `version` salen del campo `hasta` de `meta.json`. Consecuencia aceptada: si se regeneran los datos sin cambiar `hasta`, la versión no cambia y el navegador no refresca su copia.
- D-2. Si `meta.json` no carga o no tiene `hasta`, el servicio no arranca (RF-5). No se valida el formato de `hasta`.
- D-3. `CORS_ORIGIN` es una lista separada por comas; por defecto `http://localhost:3000` (RF-6, RF-7).
- D-4. Cada elemento de `errores` es `{campo, mensaje}` con el mensaje del validador; nunca se repite el valor recibido (RF-11, RF-12).
- D-5. La verificación previa rechazada usa la respuesta por defecto del framework, como excepción declarada a `problem+json` (RF-15).
- D-6. Las rutas y los esquemas que solo sirven para probar viven en las pruebas (RNF-6).

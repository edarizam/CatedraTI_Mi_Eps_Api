# Mi EPS en cifras — API (back)

Cátedra Industria TI · Universidad Nacional de Colombia, Sede Medellín.
Equipo: Andrés, Juan José, Gerson, Camila y José.

API que entrega, ya calculadas y formateadas, las cifras de reclamos a las EPS de Medellín y un chatbot ("Pregúntale a los datos") que responde con Gemini usando solo cifras de funciones. El front está en [CatedraTI_Mi_Eps_Web](https://github.com/edarizam/CatedraTI_Mi_Eps_Web).

> **Pregunta:** ¿Qué EPS acumulan más reclamos por cada 10.000 afiliados en Medellín y mejoraron o empeoraron entre el primer semestre de 2025 y el de 2026?
>
> **Hallazgo:** la tasa de reclamos de Savia Salud subió 48 % (de 297,6 a 440,9 por cada 10.000 afiliados).

| | |
| --- | --- |
| URL de la API | https://catedrati-mi-eps-api.onrender.com/api/v1 |
| App pública | https://miepswebcatedrati.vercel.app |
| Video | _pendiente_ |

## Datos

| Fuente | Licencia | Corte |
| --- | --- | --- |
| Supersalud, base de reclamos en salud | CC BY 4.0 | Junio de 2026 |
| ADRES, BDUA contributivo y subsidiado (datos.gov.co `tq4m-hmg2`, `d7a5-cnra`) | CC BY-SA 4.0 | Descarga del 1 de diciembre de 2026 |

Limpieza reproducible en `scripts/limpiar.py`; reglas y resultados en `docs/proyecto/datos.md`. Solo se publican totales y no se muestran conteos entre 1 y 4.

## Endpoints

Todos bajo `/api/v1`:

- `GET /salud`
- `GET /panorama/medellin`
- `GET /panorama/comparacion`
- `GET /eps/{epsId}`
- `GET /metadatos`
- `POST /chat`

## Cómo correrlo

```bash
cp .env.example .env        # pon tu GOOGLE_API_KEY de Google AI Studio
uv sync
uv run uvicorn app.main:app --reload
uv run pytest -q
```

Documentación interactiva en `http://localhost:8000/docs`. Sin clave de Gemini el chat responde en modo respaldo.

## Despliegue

- URL base: `https://catedrati-mi-eps-api.onrender.com`. La API vive en `/api/v1` y la documentación interactiva en `/docs`; la raíz `/` responde 404.
- El plan gratuito de Render apaga el servicio tras 15 minutos sin tráfico; la primera petición puede tardar cerca de un minuto (tiempo estimado según la documentación, aún no medido).
- **Variables de entorno:** `GOOGLE_API_KEY` activa el modelo de Gemini; sin ella el chat responde con el respaldo fijo, sin IA. `PROXIES_CONFIANZA` (entero de 0 a 5, por defecto 1) indica cuántos proxies hay delante de la API: con 1, la IP del cliente es la última entrada de `X-Forwarded-For`, que escribe el proxy de Render; con 0, se usa siempre la IP de la conexión. Es opcional en Render. Un valor fuera de rango impide que la API arranque.
- **Logs:** la aplicación no escribe IPs ni el texto de los mensajes. El log de acceso de uvicorn sí escribe la IP de la conexión, que en Render es la del proxy.

## Cómo usamos la IA

- **En el producto:** Gemini (Google AI Studio) con LangChain elige herramientas y redacta; las cifras, plazos y pasos salen de funciones probadas. Sin `GOOGLE_API_KEY` el chat responde con el respaldo fijo, sin IA.
- **Antes de enviar al modelo:** el back reemplaza los correos y las secuencias de 6 o más dígitos (cédulas, teléfonos, con puntos, comas, guiones o espacios entre grupos) por `[oculto]`, en todos los mensajes del historial. No oculta nombres, direcciones ni números de menos de 6 dígitos.
- **Después del modelo:** el back verifica las cifras de la respuesta. Si una cifra no aparece en los resultados de las herramientas del turno ni en el último mensaje de la persona, descarta la respuesta y entrega el respaldo. Es una verificación con límites: no revisa palabras ni fechas escritas en letras; acepta los enteros del 0 al 10, el 100 y una lista fija de valores de la guía; y tolera una diferencia de media unidad en los valores enteros. Por eso reduce las cifras inventadas, pero no garantiza que la respuesta sea correcta.
- **Límite de uso:** cada IP puede hacer 10 `POST /api/v1/chat` por minuto (ventana fija de 60 s desde la primera petición). La undécima responde 429 como `problem+json`, con `Retry-After: 60`, sin llamar al modelo. Cuentan también las peticiones con cuerpo inválido.
- **Logs del chat:** cada turno deja una línea con el modo de respuesta, la causa del respaldo, las herramientas usadas y la duración. Nunca incluye el texto de los mensajes, las cifras ni la IP.
- **Para construirlo:** desarrollo guiado por especificaciones (SDD) con agentes de Claude Code. Ver abajo.

## Cómo trabajamos

| Documento | Para qué |
| --- | --- |
| `docs/constitution.md` | Principios que mandan sobre todo |
| `BRIEF.md` | Qué construimos (aprobado) |
| `docs/proyecto/` | Resumen, arquitectura, datos, reparto y entrega |
| `docs/flujo-de-trabajo.md` | **Empieza aquí:** cómo usar los agentes y los comandos `/sdd-*` |
| `tareas/<persona>.md` | Qué le toca a cada quien, con casillas |
| `specs/` | Una carpeta por funcionalidad: spec, plan y tareas |
| `AGENTS.md` | Instrucciones para cualquier agente de código |

Primera vez: instala [Claude Code](https://code.claude.com/docs), corre `bash scripts/instalar-skills.sh`, abre `claude` en esta carpeta y escribe "hola, soy <tu nombre>".

## Arquitectura

FastAPI en capas: `domain` (reglas puras) → `application` (servicios y puertos) → `infrastructure` (datos y Gemini) → `http` (contrato y rutas). El contrato se publica en `openapi.json` y el front genera sus tipos desde ahí. Detalle en `docs/proyecto/arquitectura.md`.

## Límites

- Los afiliados son una foto de noviembre de 2026 y se usan para los tres semestres. Si una EPS ganó o perdió afiliados, el cambio de su tasa se distorsiona.
- Los afiliados superan la población que proyecta el DANE para 2026 (2.897.271 frente a 2.526.795); las tasas sirven para comparar EPS, no como porcentaje de la población.
- Más reclamos puede reflejar peor servicio o más uso del canal de Supersalud.
- El chatbot orienta; no es asesoría legal ni médica, y su clasificación de riesgo es una aproximación.

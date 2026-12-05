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
| App pública | _pendiente_ |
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

## Cómo usamos la IA

- **En el producto:** Gemini (Google AI Studio) con LangChain elige herramientas y redacta; las cifras, plazos y pasos salen de funciones probadas. La verificación que descarta respuestas con cifras que no vienen de una herramienta está prevista en la spec 008 y aún no está implementada; en la API desplegada, el chat responde en modo respaldo, sin IA, hasta que se active.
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

# MEMORY — estado del back

Lo actualiza el orquestador al cerrar cada spec. Máximo ~40 líneas: solo lo que la próxima sesión necesita saber.

## Estado actual (4 de diciembre de 2026)
- `001` a `007` implementadas: salud, dominio, datos, panorama, ficha, metadatos, guía y chat.
  761 pruebas (la de Gemini real, marca `gemini`, no corre por defecto y aún no se ha corrido).
- R-1 a R-5 de la spec 006 resueltas (4 de diciembre, Juan José): cambian la nota, la fuente de la
  circular de 2026 y la descripción de `riesgo_vital` para Gemini; niveles y plazos iguales.
- `009` cerrada sin spec propia: https://catedrati-mi-eps-api.onrender.com (Render, Virginia, auto-deploy
  desde `main`). Arranque en frío sin medir (estimado ~1 min).
- Siguiente: `008-chat-guardas` (Juan José).

## Decisiones vigentes
- Seis EPS: sura, savia, salud-total, nueva-eps, sanitas, coosalud. Semestres `2025-S1`, `2025-S2`, `2026-S1`.
- Comparación contra el mismo semestre del año anterior; "estable" si la variación está entre -5 % y +5 %.
- El contrato de la etapa anterior (asistente guiado) no se reutiliza: ahora es chat de preguntas.
- Modelo del chat: gemini-3.5-flash-lite (plan gratuito: 15 peticiones por minuto, 250.000 tokens por minuto y 500 peticiones por día; verificado en Google AI Studio el 2 de diciembre). Se descartó Gemini 3.8 Flash porque su plan gratuito solo permite 20 peticiones por día.
- Cada pregunta al chat gasta de 2 a 5 peticiones a Gemini. La cuota es por proyecto de Google y la comparten todos los que usen el chat (pruebas, video y demo).

## Specs cerradas
- `001` salud (Andrés). `002` dominio y `003` datos (de Gerson, hechas con Andrés): `app/domain/` y
  puerto `RepositorioDatos` en `app/application/puertos.py`.
- `004-panorama` (Andrés). `ServicioPanorama`. La PR necesita visto bueno del front.
- `005-ficha-y-metadatos` (Andrés). `ServicioFicha`. Andrés debe revisar D-1 a D-14 y confirmar
  "noviembre de 2026" (D-11). El front aún no la aprueba.
- `006-guia-reclamo` (de Gerson, hecha por Andrés). `app/domain/guia.py`. Andrés debe revisar D-1 a D-11.
- `007-chat-agente` (Juan José, modo autónomo). `ServicioChat` y herramientas en `app/application/`,
  adaptador en `app/infrastructure/agente/gemini.py`. Modelo `gemini-3.5-flash-lite`, razonamiento `low`.

## Pendientes para specs siguientes
- DESPLIEGUE: sin `GOOGLE_API_KEY` en Render hasta fusionar 008. `/chat` se despliega y solo responde
  respaldo. Sin trazas de LangSmith.
- 008: revisar que "si la persona no lo dijo, es falso" (descripción de `guia_reclamo`) conviva con las
  cohortes de menores que cuentan como riesgo vital (RF-26a de 007).
- Antes de poner la clave: `uv run pytest -m gemini -q --log-level=INFO` con la clave exportada; probar
  también historial que empiece con `asistente` y un turno con dos herramientas a la vez.
- 008: con uvicorn el INFO de `app.application.chat` no se ve (línea `causa=`): usar WARNING o configurar
  logs. En `arquitectura.md` marcar "(spec 008)" en verificación de cifras y ocultamiento de datos.
- Avisar al front: `fuentes[].herramienta` es el identificador; el back no recorta `respuesta` (recorta
  `mensajesParaEnviar`); su contrato provisional difiere en salud, panorama, ficha y metadatos.
- Avisar al front: `porcentajeTexto` puede ser "0,0 %" con reclamos > 0.
- Render: sin variables aún (CORS por defecto `http://localhost:3000`). Agregar la URL de Vercel a
  `CORS_ORIGIN` y medir el arranque en frío después de la entrega.
- 008: `riesgo_vital` (y la nota) omiten el caso de "rápido deterioro" sin el servicio (Circular 2023);
  corregir empezando por la spec, antes de poner la clave.
- RF-15 de 001: un preflight con método no permitido también responde texto plano.

## Pendientes fuera de specs
- 005: puede haber celdas ausentes (porcentajes sobre el total del semestre); en coosalud y sanitas
  solo se publica riesgo `simple`: no mostrar "100 % simple".
- Riesgos de privacidad aceptados y documentados en `docs/proyecto/datos.md` (no se reescribe el historial).
- Skill `api-fastapi` desfasada (alias, GZip `minimum_size=1001` y orden de middlewares): seguir el código.
- `.claude/settings.json`: el bloqueo `.env.*` anula el permiso de `.env.example`.
- Revisar a mano en `.env.example`: `LLM_MODEL=gemini-3.5-flash-lite` y `GOOGLE_API_KEY=` vacío.
- `AGENTS.md` y la skill `agente-chat` aún ubican las herramientas en `infrastructure/agente/`.
- Preguntas de prueba del chat en `tests/preguntas_chat.md` (todos).

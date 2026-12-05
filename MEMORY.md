# MEMORY — estado del back

Lo actualiza el orquestador al cerrar cada spec. Máximo ~40 líneas: solo lo que la próxima sesión necesita saber.

## Estado actual (4 de diciembre de 2026)
- `001` a `008` implementadas: salud, dominio, datos, panorama, ficha, metadatos, guía, chat y guardas.
- `009` cerrada sin spec propia: https://catedrati-mi-eps-api.onrender.com (Render, Virginia, auto-deploy
  desde `main`). Arranque en frío sin medir (estimado ~1 min).
- R-1 a R-5 de la spec 006 resueltas (Juan José): niveles y plazos iguales.
- PR #9 y #10 fusionadas y desplegadas; `GOOGLE_API_KEY` en Render y chat respondiendo con IA (4 dic).
- `010-flujo-guiado` es v2 opcional. Falta probar el 429 desde dos redes (decidido no hacerlo por ahora).

## Decisiones vigentes
- Seis EPS: sura, savia, salud-total, nueva-eps, sanitas, coosalud. Semestres `2025-S1`, `2025-S2`, `2026-S1`.
- Comparación contra el mismo semestre del año anterior; "estable" si la variación está entre -5 % y +5 %.
- El contrato de la etapa anterior (asistente guiado) no se reutiliza: ahora es chat de preguntas.
- Modelo: gemini-3.5-flash-lite, razonamiento `low` (plan gratuito: 15 peticiones/min, 250.000 tokens/min,
  500/día; verificado el 2 de diciembre). Cada pregunta gasta de 2 a 5 peticiones; la cuota es compartida.
- 008: se usa `limits` (no slowapi) en un middleware propio; la IP sale de `X-Forwarded-For` contando desde
  la derecha según `PROXIES_CONFIANZA` (1 por defecto). El log de acceso de uvicorn sí escribe IP (aceptado).

## Specs cerradas
- `001` salud (Andrés). `002` dominio y `003` datos (de Gerson, con Andrés). `004-panorama` y
  `005-ficha-y-metadatos` (Andrés; falta visto bueno del front).
- `006-guia-reclamo` (Andrés). El 4 dic Andrés aprobó las decisiones D de 005 y 006 y confirmó que los
  afiliados son de noviembre de 2026 (descargados de nuevo el 1 dic, sin cambios en la fuente).
- `007-chat-agente` y `008-chat-guardas` (Juan José): chat, `ocultar.py` y `cifras.py` en `app/application/`,
  límite en `app/http/limite.py`, adaptador en `app/infrastructure/agente/gemini.py`.

## Pendientes antes de poner la clave en Render
- Fusionar 008 antes de poner `GOOGLE_API_KEY`. Sin trazas de LangSmith.
- `.env.example` (a mano): `PROXIES_CONFIANZA=1` con su comentario, `LLM_MODEL=gemini-3.5-flash-lite`
  y `GOOGLE_API_KEY=` vacío.
- Juan José reporta en la PR #9 las 8 preguntas reales en verde. Faltan las filas 9 a 13 (Gerson) en esa prueba; Camila y José aún no escriben las suyas.

## Pendientes de despliegue y front
- Render: comando de inicio sin cambios; probar el 429 desde dos redes (si la segunda también lo recibe,
  subir `PROXIES_CONFIANZA`). URL del front en `CORS_ORIGIN`; medir arranque en frío.
- Front: `Retry-After` no está en `expose_headers` de CORS (asumir 60 s); `fuentes[].herramienta` es el
  identificador; el back no recorta `respuesta`; `porcentajeTexto` puede ser "0,0 %" con reclamos > 0;
  su contrato provisional difiere en salud, panorama, ficha y metadatos.

## Pendientes fuera de specs
- v2: Gemini marcó riesgo vital a un menor sin que se dijera; a veces se cuela una palabra en inglés.
- Mejoras opcionales de guardas: `**24**%` o "porciento" no cuentan como porcentaje; correos con tildes en
  NFD se ocultan a medias; "15años" pegado en la pregunta no habilita el 15.
- RF-15 de 001: un preflight con método no permitido también responde texto plano.
- 005: puede haber celdas ausentes; en coosalud y sanitas solo se publica riesgo `simple`.
- Riesgos de privacidad aceptados y documentados en `docs/proyecto/datos.md`.
- Skill `api-fastapi` puede seguir desfasada (alias, GZip): seguir el código.
- `.claude/settings.json`: el bloqueo `.env.*` anula el permiso de `.env.example`.

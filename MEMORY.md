# MEMORY — estado del back

Lo actualiza el orquestador al cerrar cada spec. Máximo ~40 líneas: solo lo que la próxima sesión necesita saber.

## Estado actual (4 de diciembre de 2026)
- `001` a `008` implementadas: salud, dominio, datos, panorama, ficha, metadatos, guía, chat y guardas.
  910 pruebas en verde; las 4 marcadas `gemini` (clave real) no corren por defecto y aún no se han corrido.
- Siguiente: `009-despliegue-render` (Andrés). `010-flujo-guiado` es v2 opcional.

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
  `005-ficha-y-metadatos` (Andrés; falta visto bueno del front; revisar D-1 a D-14 y "noviembre de 2026").
- `006-guia-reclamo` (Andrés; R-1 a R-5 resueltas por Juan José; Andrés debe revisar D-1 a D-11).
- `007-chat-agente` y `008-chat-guardas` (Juan José): chat, `ocultar.py` y `cifras.py` en `app/application/`,
  límite en `app/http/limite.py`, adaptador en `app/infrastructure/agente/gemini.py`.

## Pendientes antes de poner la clave en Render
- Juan José: agregar a mano a `.env.example` (bloqueado por permisos) el comentario
  `# Cuántos proxies hay delante de la API (Render: 1). 0 ignora X-Forwarded-For.` y `PROXIES_CONFIANZA=1`;
  revisar ahí `LLM_MODEL=gemini-3.5-flash-lite` y `GOOGLE_API_KEY=` vacío.
- Juan José: con la clave exportada, `uv run pytest -m gemini -q -s --log-level=INFO` (5 a 7 min). Un caso
  fallido se puede repetir; decide según "Debe decir". Mirar la pregunta 5 (cifra del semestre base).
- Fusionar 008 antes de poner `GOOGLE_API_KEY` en Render. Sin trazas de LangSmith.

## Pendientes para 009 y el front
- 009 (Andrés): comando de inicio sin cambios; `PROXIES_CONFIANZA` opcional; probar el 429 desde dos redes
  (si la segunda también lo recibe, subir la variable). URL del front en `CORS_ORIGIN`; cuándo se duerme Render.
- Front: `Retry-After` no está en `expose_headers` de CORS (asumir 60 s); `fuentes[].herramienta` es el
  identificador; el back no recorta `respuesta`; `porcentajeTexto` puede ser "0,0 %" con reclamos > 0;
  su contrato provisional difiere en salud, panorama, ficha y metadatos.
- RF-15 de 001: un preflight con método no permitido también responde texto plano.

## Pendientes fuera de specs
- Mejoras opcionales de guardas: `**24**%` o "porciento" no cuentan como porcentaje; correos con tildes en
  NFD se ocultan a medias; "15años" pegado en la pregunta no habilita el 15.
- 005: puede haber celdas ausentes; en coosalud y sanitas solo se publica riesgo `simple`.
- Riesgos de privacidad aceptados y documentados en `docs/proyecto/datos.md`.
- Skill `api-fastapi` puede seguir desfasada (alias, GZip): seguir el código.
- `.claude/settings.json`: el bloqueo `.env.*` anula el permiso de `.env.example`.
- Preguntas de prueba del chat en `tests/preguntas_chat.md` (todos).

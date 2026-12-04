# MEMORY — estado del back

Lo actualiza el orquestador al cerrar cada spec. Máximo ~40 líneas: solo lo que la próxima sesión necesita saber.

## Estado actual (4 de diciembre de 2026)
- `001` a `006` implementadas: salud, dominio, datos, panorama, ficha, metadatos y guía de reclamo. 626 pruebas.
- Siguiente: `007-chat-agente` (Juan José) o `009-despliegue-render` (Andrés).

## Decisiones vigentes
- Seis EPS: sura, savia, salud-total, nueva-eps, sanitas, coosalud. Semestres `2025-S1`, `2025-S2`, `2026-S1`.
- Comparación contra el mismo semestre del año anterior; "estable" si la variación está entre -5 % y +5 %.
- El contrato de la etapa anterior (asistente guiado) no se reutiliza: ahora es chat de preguntas.
- Modelo del chat: gemini-3.5-flash-lite (plan gratuito: 15 peticiones por minuto, 250.000 tokens por minuto y 500 peticiones por día; verificado en Google AI Studio el 2 de diciembre). Se descartó Gemini 3.8 Flash porque su plan gratuito solo permite 20 peticiones por día.
- Cada pregunta al chat gasta de 2 a 5 peticiones a Gemini. La cuota es por proyecto de Google y la comparten todos los que usen el chat (pruebas, video y demo).

## Specs cerradas
- `001-esqueleto-api` (Andrés).
- `002-dominio-estadisticas` (de Gerson, hecha con Andrés). `app/domain/`; 156 pruebas.
- `003-acl-datos` (de Gerson, hecha con Andrés). Puerto `RepositorioDatos` en `app/application/puertos.py`.
- `004-panorama` (Andrés). `ServicioPanorama`, `app/http/dependencias.py`. La PR necesita visto bueno del front.
- `005-ficha-y-metadatos` (Andrés, modo autónomo). `ServicioFicha` y `armar_metadatos`. Andrés debe
  revisar las decisiones D-1 a D-14 y confirmar "noviembre de 2026" (D-11). El front aún no la aprueba.
- `006-guia-reclamo` (de Gerson, hecha por Andrés en modo autónomo). `app/domain/guia.py`. Andrés debe
  revisar las decisiones D-1 a D-11.

## Pendientes para specs siguientes
- R-1 a R-5 de la spec 006 pendientes (Juan José): no desplegar POST /chat con guia_reclamo hasta resolverlas
- 007: la respuesta con guía debe mostrar siempre `nota` y `aviso` (ahí está la indicación de urgencias).
- Avisar al front: `porcentajeTexto` puede ser "0,0 %" con reclamos > 0.
- 009: URL del front en `CORS_ORIGIN`; confirmar cuándo se duerme Render.
- Chat: reglas del log de excepciones; claves del cliente en `campo`; cuerpo no UTF-8 responde con `detail` en inglés.
- RF-15 de 001: un preflight con método no permitido también responde texto plano.

## Pendientes fuera de specs
- 005: puede haber celdas ausentes (porcentajes sobre el total del semestre); en coosalud y sanitas
  solo se publica riesgo `simple`: no mostrar "100 % simple".
- Riesgos de privacidad aceptados y documentados en `docs/proyecto/datos.md` (no se reescribe el historial).
- Skill `api-fastapi` desfasada (alias, GZip `minimum_size=1001` y orden de middlewares): seguir el código.
- `.claude/settings.json`: el bloqueo `.env.*` anula el permiso de `.env.example`.
- Revisar la tabla de riesgo contra la Circular 2023151000000010-5 (Juan José y Gerson).
- Preguntas de prueba del chat en `tests/preguntas_chat.md` (todos).

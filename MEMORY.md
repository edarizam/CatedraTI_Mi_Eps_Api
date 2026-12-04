# MEMORY — estado del back

Lo actualiza el orquestador al cerrar cada spec. Máximo ~40 líneas: solo lo que la próxima sesión necesita saber.

## Estado actual (4 de diciembre de 2026)
- Base de la API (`001`) y dominio de estadísticas (`002`) listos. 156 pruebas.
- Siguiente: Andrés puede adelantar `009` (solo `/salud`); `004` espera 003. Datos v2 listos para `003`.

## Decisiones vigentes
- Seis EPS: sura, savia, salud-total, nueva-eps, sanitas, coosalud. Semestres `2025-S1`, `2025-S2`, `2026-S1`.
- Comparación contra el mismo semestre del año anterior; "estable" si la variación está entre -5 % y +5 %.
- El contrato de la etapa anterior (asistente guiado) no se reutiliza: ahora es chat de preguntas.

## Specs cerradas
- `001-esqueleto-api` (Andrés).
- `002-dominio-estadisticas` (de Gerson, hecha con Andrés). `app/domain/`; 156 pruebas. Rama apilada sobre `001` (PR #2).

## Pendientes para specs siguientes
- 004: si la tasa de Medellín fuera 0, `resumen_comparacion` divide por cero (cambiar spec antes).
- Actualizar `docs/proyecto/arquitectura.md` (`IndicadorEps`, dos funciones de resumen).
- 004: documentar el 400 con `ProblemaDto` en lugar del 422 de FastAPI.
- 009: URL del front en `CORS_ORIGIN`; confirmar cuándo se duerme Render.
- Chat: reglas del log de excepciones; claves del cliente en `campo`; cuerpo no UTF-8 responde con `detail` en inglés.
- RF-15 de 001: un preflight con método no permitido también responde texto plano.

## Pendientes fuera de specs
- Pendientes de datos de Gerson hechos en rama `chore/pendientes-gerson` (datos v2, `docs/ejemplos/`), en PR contra `main`.
- 003: hay celdas ausentes por supresión complementaria (porcentajes sobre el total del semestre);
  riesgo llega como `RIESGO VITAL`/`PRIORIZADO`/`SIMPLE`; en coosalud y sanitas solo se publica `SIMPLE`.
- Riesgos de privacidad aceptados y documentados en `docs/proyecto/datos.md` (no se reescribe el historial).
- Skill `api-fastapi` desfasada (alias, GZip `minimum_size=1001` y orden de middlewares): seguir el código.
- `.claude/settings.json`: el bloqueo `.env.*` anula el permiso de `.env.example`.
- Revisar la tabla de riesgo contra la Circular 2023151000000010-5 (Juan José y Gerson).
- Preguntas de prueba del chat en `tests/preguntas_chat.md` (todos).

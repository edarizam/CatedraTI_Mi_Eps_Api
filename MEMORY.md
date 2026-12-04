# MEMORY — estado del back

Lo actualiza el orquestador al cerrar cada spec. Máximo ~40 líneas: solo lo que la próxima sesión necesita saber.

## Estado actual (4 de diciembre de 2026)
- `001` a `004` implementadas: salud, dominio, datos y los dos endpoints de panorama. 446 pruebas.
- Siguiente: `005-ficha-y-metadatos` o `009-despliegue-render` (Andrés).

## Decisiones vigentes
- Seis EPS: sura, savia, salud-total, nueva-eps, sanitas, coosalud. Semestres `2025-S1`, `2025-S2`, `2026-S1`.
- Comparación contra el mismo semestre del año anterior; "estable" si la variación está entre -5 % y +5 %.
- El contrato de la etapa anterior (asistente guiado) no se reutiliza: ahora es chat de preguntas.

## Specs cerradas
- `001-esqueleto-api` (Andrés).
- `002-dominio-estadisticas` (de Gerson, hecha con Andrés). `app/domain/`; 156 pruebas.
- `003-acl-datos` (de Gerson, hecha con Andrés). Puerto `RepositorioDatos` en `app/application/puertos.py`.
- `004-panorama` (Andrés). `ServicioPanorama`, `app/http/dependencias.py`. La PR necesita visto bueno del front.

## Pendientes para specs siguientes
- 005: corregir en `arquitectura.md` el nombre `PanoramaService` de la tabla de endpoints.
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

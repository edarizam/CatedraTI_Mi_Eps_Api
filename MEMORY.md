# MEMORY — estado del back

Lo actualiza el orquestador al cerrar cada spec. Máximo ~40 líneas: solo lo que la próxima sesión necesita saber.

## Estado actual (2 de diciembre de 2026)
- Repositorio creado con estructura SDD, agentes, skills y datos v1. Aún no hay código de la API.
- Siguiente: Andrés con `001-esqueleto-api`; Gerson regenera datos con `scripts/limpiar.py`.

## Decisiones vigentes
- Seis EPS: sura, savia, salud-total, nueva-eps, sanitas, coosalud. Semestres `2025-S1`, `2025-S2`, `2026-S1`.
- Comparación contra el mismo semestre del año anterior; "estable" si la variación está entre -5 % y +5 %.
- El contrato de la etapa anterior (asistente guiado) no se reutiliza: ahora es chat de preguntas.
- Modelo del chat: gemini-3.5-flash-lite (plan gratuito: 15 peticiones por minuto, 250.000 tokens por minuto y 500 peticiones por día; verificado en Google AI Studio el 2 de diciembre). Se descartó Gemini 3.8 Flash porque su plan gratuito solo permite 20 peticiones por día.
- Cada pregunta al chat gasta de 2 a 5 peticiones a Gemini. La cuota es por proyecto de Google y la comparten todos los que usen el chat (pruebas, video y demo).

## Specs cerradas
(ninguna)

## Pendientes fuera de specs
- Revisar la tabla de riesgo contra la Circular 2023151000000010-5 (Juan José y Gerson).
- Preguntas de prueba del chat en `tests/preguntas_chat.md` (todos).

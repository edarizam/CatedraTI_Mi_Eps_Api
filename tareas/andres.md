# Andrés — back, API y coordinación

## Specs

- [x] **001-esqueleto-api** · Depende de: ninguna
  Proyecto con uv (Python 3.12), FastAPI y ruff. `app/config.py` con pydantic-settings (`GOOGLE_API_KEY`, `LLM_MODEL`, `CORS_ORIGIN`, `DATOS_DIR`). `GET /api/v1/salud` devuelve `{data: {estado, version}, meta}` donde `version` = `datosHasta` de `meta.json`. Errores `application/problem+json` (404, 400, 500) y 422 convertido en 400. CORS al origen configurado, GZip. `scripts/exportar_openapi.py` escribe `openapi.json`. Alias camelCase en todos los esquemas (cuidado: `tasa_10k` → `tasa10k`). Pruebas de salud, problema 404 y openapi al día.

- [x] **004-panorama** · Depende de: 002, 003
  `GET /api/v1/panorama/medellin?semestre=` y `GET /api/v1/panorama/comparacion?eps=a,b&semestre=` con **la misma forma**: `alcance`, `titulo`, `resumen`, `semestre`, `semestreBase`, `semestresDisponibles`, `indicadores` (valor + texto es-CO + variación {porcentaje, texto, tendencia}), `ranking`, `series` mensuales, `motivos` (top 5), `riesgo`, `meta.datosHasta`. Medellín con `Cache-Control: max-age=3600`. 400 si `eps` vacío o desconocido. Servicio en `application/` que usa el puerto `RepositorioDatos`; la ruta solo traduce.

- [x] **005-ficha-y-metadatos** · Depende de: 004
  `GET /api/v1/eps/{epsId}`: tendencia mensual, motivos generales y específicos más frecuentes, riesgo y una frase de resumen. 404 `problem+json` si no existe. `GET /api/v1/metadatos`: fuentes, licencias, fecha de corte, periodo, EPS incluidas y límites.

- [x] **009-despliegue-render** · Depende de: 001 (se puede adelantar con solo `/salud`)
  Servicio web en Render desde `main`, variables de entorno, `CORS_ORIGIN` con la URL de Vercel. Documentar URL en `README.md` y avisar a José. Verificar arranque en frío.

## Otras tareas

- [ ] Completar `README.md` final (pregunta, fuentes, licencias, corte, cómo correr, cómo usamos la IA, integrantes, video).
- [ ] Guion y grabación del video de 2 minutos (`docs/proyecto/entrega.md`).
- [ ] Texto de "Sobre el proyecto" para José.
- [ ] Revisar los pull requests de Gerson.
- [x] 5 preguntas de prueba en `tests/preguntas_chat.md`.

## Recordatorios (anotados el 4 de diciembre)

- [ ] Con la 008 fusionada y `GOOGLE_API_KEY` en Render: probar las preguntas de `tests/preguntas_chat.md` y verificar las respuestas.
- [x] Antes de poner la clave: fusionar el "rápido deterioro" (006 T10) y correr la prueba real con Gemini.
- [ ] Cuando el front esté en Vercel: agregar su URL a `CORS_ORIGIN` y ponerla en `README.md`.
- [ ] Cuando el chat y el video estén listos: terminar `README.md` y elegir la variante del guion.
- [x] Arranque en frío: no se mide; se declara "cerca de un minuto" como estimado (README).
- [x] Enviar a José `sobre-el-proyecto.md` y el JSON de respaldo (carpeta `../entregables/`).
- [x] Revisar las preguntas de Gerson (filas 9 a 13): cifras verificadas contra la API desplegada.
- [ ] Si se implementa la 010: agregar el flujo guiado a "Sobre el proyecto" (avisar a José), al `README.md` y al guion.

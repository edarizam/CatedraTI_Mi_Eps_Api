# Gerson — datos y dominio

Sin Claude Code: usa `AGENTS.md` con otro agente (OpenCode, Gemini CLI) o sigue el flujo a mano (`docs/flujo-de-trabajo.md`). Andrés es tu pareja de revisión. Tus tareas son las más definidas: cada plan trae pasos exactos.

## Antes de las specs

- [x] Correr la versión ampliada de `scripts/limpiar.py` con los tres semestres (ver `data/README.md`) y subir `data/processed/` completo.
- [x] Guardar en `docs/ejemplos/` un JSON de ejemplo de cada archivo procesado (5 filas) para que el planificador no lea los archivos grandes.

## Specs

- [x] **002-dominio-estadisticas** · Depende de: 001
  Funciones puras en `app/domain/`: `tasa_10k(reclamos, afiliados)`, `variacion(actual, base)` → porcentaje, texto es-CO (`"+48,1 %"`) y tendencia (`sube` / `baja` / `estable` si |v| ≤ 5 %), `semestre_base("2026-S1") = "2025-S1"`, `suprimir(conteo)` → `None` si 1 a 4, formato de números es-CO (`"440,9"`, `"2.892.394"`), plantillas del resumen en una frase. Entidades `Eps`, `Semestre`, `IndicadorEps`. Pruebas unitarias de cada regla, incluidos bordes (afiliados 0, conteo 4 y 5, variación exacta de 5 %).

- [x] **003-acl-datos** · Depende de: 002
  Puerto `RepositorioDatos` (Protocol) en `application/` y su adaptador en `infrastructure/datos/` que lee `DATOS_DIR`, valida con Pydantic al arrancar (falla claro si falta un archivo o un campo), traduce `eps_id` y semestres al dominio y deja todo en memoria. Pruebas: la suma mensual coincide con el semestre; todo motivo tiene etiqueta del catálogo; un `null` se mantiene `null` (no 0).

- [x] **006-guia-reclamo** · Depende de: 002 · Juan José revisa contra la circular
  `clasificar_riesgo(situacion)` y `guia_reclamo(situacion)` en el dominio: vital 24 h (menor de edad en riesgo vital 8 h), priorizado 48 h, simple 72 h; priorizado = menores, gestantes, adultos mayores, discapacidad, alto costo. Pasos: reclamar a la EPS, guardar radicado, escalar a Supersalud si vence el plazo. Devuelve texto y fuentes (circulares con enlace). Sin consejo médico ni legal. Pruebas por cada caso de la tabla.

## Otras tareas

- [x] Generar la copia de respaldo de Medellín para el front (`/api/v1/panorama/medellin` guardado como JSON) cuando 004 esté lista, y pasarla a José.
- [x] 5 preguntas de prueba en `tests/preguntas_chat.md`.

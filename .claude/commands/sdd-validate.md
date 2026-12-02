---
description: SDD · Valida una spec RF por RF y corrige hasta 2 vueltas
argument-hint: [NNN-nombre]
---
Fase de validación de `specs/$0/`. Usa la skill `sdd`.

1. Pide al subagente `revisor` que valide la implementación en modo validación.
2. Si el veredicto es `CAMBIOS NECESARIOS`, pasa la lista exacta al `implementador` y vuelve al revisor. Máximo 2 vueltas.
3. Con `VEREDICTO: APROBADO`: marca la spec como `implementada`, marca la casilla en `tareas/<persona>.md`, actualiza `MEMORY.md` y propone mensaje de commit y descripción del pull request.

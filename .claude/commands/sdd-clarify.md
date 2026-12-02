---
description: SDD · Aclara una spec - el revisor detecta y la persona decide con opción múltiple
argument-hint: [NNN-nombre]
---
Fase de aclaración de `specs/$0/spec.md`. Usa la skill `sdd`.

1. Pide al subagente `revisor` que revise la spec en modo aclaración.
2. Convierte sus hallazgos en preguntas de opción múltiple (máximo 4 por ronda, la recomendada primero, "Aceptar todas las recomendadas" al final).
3. Pide al `planificador` que aplique las respuestas a la spec.
4. Cuando no queden `[NECESITA ACLARACIÓN]`, pide a la persona aprobar la spec (puerta 1) y cambia su estado a `aprobada`.

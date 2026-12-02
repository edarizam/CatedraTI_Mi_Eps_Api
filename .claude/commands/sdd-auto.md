---
description: SDD · Flujo completo de una spec con solo dos puertas humanas (uso - /sdd-auto 004-panorama)
argument-hint: [NNN-nombre] [detalles opcionales]
---
Ejecuta el flujo SDD completo para `specs/$0/` con la skill `sdd`. Detalles de la persona: $ARGUMENTS

1. Spec con el `planificador` (preguntas de opción múltiple si hacen falta).
2. Aclaración con el `revisor`; resuelve con opción múltiple. **Puerta 1:** aprobar la spec.
3. Plan y tareas con el `planificador`. **Puerta 2:** aprobar y elegir modo.
4. En modo autónomo: implementa todas las tareas, valida y corrige hasta 2 vueltas sin preguntar.
5. Cierre: estado `implementada`, casilla en `tareas/<persona>.md`, `MEMORY.md`, mensaje de commit y pull request.

Informa en una línea al empezar cada fase. Para solo en las puertas, ante un `BLOQUEADO`, ante pruebas que fallan dos veces o si hace falta una decisión del equipo.

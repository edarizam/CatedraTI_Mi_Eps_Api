---
description: SDD · Implementa una tarea (uso - /sdd-implement 004-panorama T3) o todas en modo autónomo (/sdd-implement 004-panorama todas)
argument-hint: [NNN-nombre] [Tn | todas]
---
Fase de implementación de `specs/$0/`. Usa la skill `sdd`.

- Si `$1` es una tarea (por ejemplo `T3`): llama al subagente `implementador` solo para esa tarea y muestra su resumen.
- Si `$1` es `todas`: modo autónomo. Llama al `implementador` una vez por cada tarea pendiente, en orden. Para si una tarea responde `BLOQUEADO` o falla dos veces, y explica a la persona qué pasó.

Al terminar todas las tareas, ofrece pasar a `/sdd-validate $0`.

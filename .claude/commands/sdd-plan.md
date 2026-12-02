---
description: SDD · Genera plan.md y tasks.md de una spec aprobada
argument-hint: [NNN-nombre]
---
Fase de plan y tareas de `specs/$0/`. Usa la skill `sdd`.

1. Si la spec no está `aprobada` o tiene dudas abiertas, para y avisa.
2. Pide al subagente `planificador` `plan.md` y `tasks.md`, recordándole que las tareas las hará un modelo pequeño y deben poder hacerse sin decidir nada.
3. Muestra un resumen del plan en 5 líneas y la lista de tareas.
4. Puerta 2: pregunta con opción múltiple: "Aprobar y seguir en modo autónomo (Recomendado)", "Aprobar y seguir en modo guiado", "Pedir cambios".

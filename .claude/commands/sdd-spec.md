---
description: SDD · Crea la spec de una tarea de tareas/<persona>.md (uso - /sdd-spec 004-panorama idea opcional)
argument-hint: [NNN-nombre] [idea o detalles opcionales]
---
Fase de especificación de `specs/$0/`. Usa la skill `sdd`.

Detalles que agrega la persona: $ARGUMENTS

1. Busca `$0` en `tareas/*.md` para saber responsable, dependencias y alcance.
2. Pide al subagente `planificador` que redacte `specs/$0/spec.md`, pasándole rutas y lo que dijo la persona.
3. Si devuelve preguntas, házselas a la persona con opción múltiple (la recomendada primero y "Aceptar todas las recomendadas" al final) y vuelve a llamarlo.
4. Muestra un resumen de la spec en 5 líneas y pregunta si pasamos a la aclaración.

No escribas código.

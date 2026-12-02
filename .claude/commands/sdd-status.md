---
description: SDD · Dónde estoy - tareas de una persona o fase de una spec
argument-hint: [persona | NNN-nombre]
---
No modifiques archivos. Usa la skill `sdd`.

- Si `$0` es un nombre de persona: lee `tareas/$0.md` y dime en 5 líneas qué tiene hecho, qué sigue y con qué comando empezar.
- Si `$0` es una spec: lee `specs/$0/` y dime la fase, el estado, las tareas hechas (x de y) y el siguiente comando exacto.
- Sin argumento: resume `MEMORY.md` y el estado de todas las specs en `specs/`.

# Specs

Cada funcionalidad vive en `specs/NNN-nombre/` con tres archivos que crea el flujo SDD (skill `sdd`):

| Archivo | Lo escribe | Lo aprueba |
| --- | --- | --- |
| `spec.md` | planificador (`/sdd-spec`) | la persona responsable |
| `plan.md` | planificador (`/sdd-plan`) | la persona responsable |
| `tasks.md` | planificador (`/sdd-plan`) | se ejecuta con `/sdd-implement` |

El número y el nombre de cada spec ya están fijados en `tareas/<persona>.md`. No se inventan specs nuevas sin acordarlo con el equipo.

**Estados** (línea `Estado:` al inicio de `spec.md`): `borrador` → `aprobada` → `implementada`.

La spec manda: si el código y la spec no coinciden, se corrige el código o se cambia la spec con `/sdd-change`, nunca se deja la diferencia.

@AGENTS.md

## Notas para Claude Code

- La sesión principal es el agente `orquestador` (`.claude/settings.json`). Él coordina a `planificador` (Opus), `implementador` (Haiku) y `revisor` (Sonnet).
- Flujo de trabajo: skill `sdd` y comandos `/sdd-*`. Guía para humanos en `docs/flujo-de-trabajo.md`.
- Skills del proyecto: `api-fastapi`, `reglas-de-datos`, `agente-chat`. Cárgalas solo cuando la tarea toque ese tema.
- Pasa contexto por rutas, no pegues archivos completos. Una spec por sesión; `/clear` al terminar.

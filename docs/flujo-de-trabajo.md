# Cómo trabajamos

Desarrollo guiado por agentes con SDD (*spec-anchored* y requisitos en EARS). La idea: que cada quien pueda delegar la implementación a los agentes sin perder el control de lo que se construye.

## Primera vez

1. Clona el repositorio y abre Claude Code en la carpeta.
2. Instala las skills externas una vez: `bash scripts/instalar-skills.sh` (quedan en `.claude/skills/`; súbelas en un pull request para que el equipo las tenga).
3. Copia `.env.example` a `.env` y completa tus valores. Nunca subas el `.env`.
4. Escribe "hola, soy <tu nombre>". El orquestador te muestra qué te toca.

## El equipo de agentes

| Agente | Modelo | Qué hace |
| --- | --- | --- |
| `orquestador` (sesión principal) | Sonnet, esfuerzo medio | Conversa contigo, enseña, decide qué agente llamar y pasa el contexto. No escribe código. |
| `planificador` | Opus, esfuerzo alto | Escribe spec, plan y tareas muy detallados. Solo edita `specs/`. |
| `implementador` | Haiku | Hace una tarea a la vez, con pruebas primero. |
| `revisor` | Sonnet, esfuerzo medio | Aclara specs y valida RF por RF. No edita archivos. |

El orquestador queda como sesión principal por `.claude/settings.json` (`"agent": "orquestador"`). Para cambiar un modelo, edita la línea `model:` del agente en `.claude/agents/`.

**Por qué así:** el modelo caro (Opus) piensa una vez y deja todo escrito; el barato (Haiku) ejecuta muchas veces sin decidir; Sonnet coordina y revisa. Si Haiku se traba dos veces con una tarea, la solución no es subirle el modelo, sino pedir al planificador que la detalle mejor.

## Comandos

| Comando | Para qué |
| --- | --- |
| `/sdd-status <persona>` | Qué me toca y con qué empiezo |
| `/sdd-auto NNN-nombre` | Flujo completo con solo dos aprobaciones (recomendado) |
| `/sdd-spec NNN-nombre` | Solo la spec |
| `/sdd-clarify NNN-nombre` | Aclarar la spec con preguntas de opción múltiple |
| `/sdd-plan NNN-nombre` | Plan y tareas |
| `/sdd-implement NNN-nombre T3` o `todas` | Una tarea o todas |
| `/sdd-validate NNN-nombre` | Validación RF por RF y correcciones |
| `/sdd-change NNN-nombre <cambio>` | Cambiar un requisito (spec primero) |
| `/aprender <tema>` | Que el orquestador te explique algo del código o del flujo |

Las preguntas siempre vienen con opciones; la primera es la recomendada y siempre está "Aceptar todas las recomendadas".

## Un día normal

1. `git switch main && git pull`, luego `git switch -c spec/NNN-nombre`.
2. `/sdd-auto NNN-nombre`. Aprueba la spec y el plan; elige modo autónomo si confías en el plan.
3. Cuando el revisor diga `VEREDICTO: APROBADO`, haz commit, sube la rama y abre el pull request con la descripción que te propone el orquestador.
4. Otra persona revisa el pull request (puede pedirle al revisor un segundo vistazo).
5. `/clear` y siguiente spec.

## Para que no se acaben los tokens

- Una spec por sesión; al terminar, `/clear`. Si la sesión se alarga, `/compact`.
- No pidas "lee todo el proyecto". Los agentes leen por rutas y `docs/proyecto/` por secciones.
- Usa `/sdd-auto` en vez de ir fase por fase conversando: ahorra idas y vueltas.
- Revisa el uso con `/usage` antes de empezar una spec grande. Si estás cerca del límite, deja la spec con el plan aprobado; otra persona puede implementarla.
- Las skills externas se cargan solo cuando hacen falta; no las invoques a mano en cada mensaje.

## Si no tienes Claude Code (Gerson)

`AGENTS.md` funciona con cualquier agente (OpenCode, Gemini CLI, Antigravity). Sigue el mismo flujo a mano con la plantilla de `.claude/skills/sdd/SKILL.md` y los textos de `.claude/commands/` como prompts. También puedes pedir a un compañero que corra `/sdd-implement` por ti sobre tu rama: el plan ya deja todo decidido.

## Ramas y pull requests

- Nadie trabaja en `main`. Rama por spec: `spec/NNN-nombre`.
- Cada pull request incluye la carpeta `specs/NNN-nombre/` actualizada.
- Si cambias el contrato (`esquemas.py` → `openapi.json`), lo aprueban Andrés y el front.

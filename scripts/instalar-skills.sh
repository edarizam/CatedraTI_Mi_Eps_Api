#!/usr/bin/env bash
# Instala las skills externas del back en .claude/skills/ (una vez por persona o subirlas en un PR).
set -euo pipefail
npx -y skills add obra/superpowers --skill systematic-debugging --agent claude-code
echo "Listo. Skills del proyecto ya incluidas: sdd, api-fastapi, reglas-de-datos, agente-chat."

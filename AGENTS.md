# AGENTS.md — CatedraTI_Mi_Eps_Api (back)

API de "Mi EPS en cifras": reclamos a EPS en Medellín (Supersalud + ADRES) y chatbot con Gemini. Lee también `docs/constitution.md` (manda sobre todo) y `BRIEF.md`.

## Stack
Python 3.12, FastAPI, Pydantic v2, LangChain + `langchain-google-genai` (Gemini), limits, pytest. Dependencias con **uv** (nunca pip directo). Despliegue en Render (plan gratuito).

## Comandos
- Instalar: `uv sync`
- Correr: `uv run uvicorn app.main:app --reload`
- Probar: `uv run pytest -q`
- Lint y formato: `uv run ruff check . && uv run ruff format --check .`
- Contrato: `uv run python scripts/exportar_openapi.py` (actualiza `openapi.json`)

## Verificación antes de dar una tarea por hecha
1. `uv run pytest -q` en verde.
2. `uv run ruff check .` sin errores.
3. Si cambió `app/http/esquemas.py`: regenerar `openapi.json` y avisar al front en el pull request.

## Capas (ver `docs/proyecto/arquitectura.md`)
- `app/domain/`: reglas puras, sin FastAPI, sin LangChain, sin archivos.
- `app/application/`: servicios y puertos (`typing.Protocol`) `RepositorioDatos` y `ModeloChat`; el chat (`chat.py`), sus herramientas (`herramientas_chat.py`, llaman servicios), la respuesta (`respuesta_chat.py`) y las guardas (`ocultar.py`, `cifras.py`).
- `app/infrastructure/datos/`: ACL que lee `data/processed/*.json` y entrega objetos del dominio.
- `app/infrastructure/agente/`: adaptador de LangChain y Gemini (`gemini.py`); da un solo paso del modelo.
- `app/http/`: `esquemas.py` (contrato), rutas, errores `problem+json`, middlewares.

## Límites
- Nunca leas, imprimas ni subas `.env`. Las claves solo por variables de entorno (`app/config.py`).
- Nunca subas archivos originales de Supersalud ni datos por persona; conteos de 1 a 4 se publican como `null`.
- Ninguna cifra sale del modelo: la calculan funciones del dominio.
- Los mensajes del chat no se guardan ni se escriben en logs.
- No agregues dependencias que el plan no nombre.
- Nombres de negocio en español sin tildes (`tasa_10k`, `clasificar_riesgo`); JSON en camelCase.

## Datos
`data/processed/` son totales listos (v1, corrida del 1 de diciembre). Se regeneran con `scripts/limpiar.py` (ver `data/README.md`).

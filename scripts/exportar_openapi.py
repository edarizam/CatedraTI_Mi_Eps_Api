"""Escribe el contrato OpenAPI de la API en openapi.json.

Uso: uv run python scripts/exportar_openapi.py [destino]
Por defecto escribe openapi.json en la raíz del repositorio.
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.main import app  # noqa: E402


def exportar(destino: Path) -> None:
    destino.write_text(
        json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "openapi.json"
    exportar(destino)
    print(f"Contrato escrito en {destino}")

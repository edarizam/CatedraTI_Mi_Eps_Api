"""Lee la tabla de tests/preguntas_chat.md (spec 008)."""

from pathlib import Path


def leer_preguntas(ruta: Path) -> list[tuple[str, str]]:
    filas: list[tuple[str, str]] = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.split("|")]
        if len(celdas) < 7 or not celdas[1].isdigit() or not celdas[3]:
            continue
        filas.append((celdas[3], celdas[4].strip("`")))
    return filas

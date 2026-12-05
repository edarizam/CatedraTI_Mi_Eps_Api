"""Pruebas del lector de tests/preguntas_chat.md (spec 008). Sin red."""

from pathlib import Path

from preguntas_md import leer_preguntas

PREGUNTAS = Path("tests/preguntas_chat.md")


def test_lee_las_preguntas_del_equipo():
    filas = leer_preguntas(PREGUNTAS)
    assert len(filas) >= 8
    assert filas[0] == ("¿Qué EPS tiene la tasa de reclamos más alta en Medellín?", "ranking")
    assert filas[2][1] == "ninguna"
    assert filas[6][1] == "guia_reclamo"


def test_ignora_filas_vacias(tmp_path):
    ruta = tmp_path / "preguntas.md"
    ruta.write_text(
        "# Preguntas\n\n"
        "| # | Autor | Pregunta | Herramienta esperada | Debe decir |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| 9 | Gerson | | | |\n",
        encoding="utf-8",
    )
    assert leer_preguntas(ruta) == []

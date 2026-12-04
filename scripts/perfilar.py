"""Perfil de las bases de reclamos: vacíos, valores distintos, rangos y codificación.

Uso, desde la raíz del repositorio:  python3 scripts/perfilar.py archivo1.zip [archivo2.zip ...]
Salida: perfil.md, solo con estadísticas por columna (ninguna fila ni identificador).
"""

import csv
import io
import sys
from collections import Counter

from limpiar import flujos as abrir


def codificacion(abre):
    try:
        with abre() as f:
            for linea in f:
                linea.decode("utf-8")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "latin-1"


# Solo de estas columnas se listan valores; ninguna describe a la persona.
LISTAR = {
    "periodo",
    "mes",
    "pqr_canal",
    "afec_regafiliacion",
    "macromotivo",
    "clasificacion_de_riesgo",
}


def perfilar(abre, nombre):
    enc = codificacion(abre)
    with abre() as b:
        sep = ";" if ";" in io.TextIOWrapper(b, encoding=enc, newline="").readline() else ","
    with abre() as b:
        filas = csv.reader(io.TextIOWrapper(b, encoding=enc, newline=""), delimiter=sep)
        cols = [c.strip().lower() for c in next(filas)]
        n, malas, vacios = 0, 0, Counter()
        distintos = {c: set() for c in cols}
        frec = {c: Counter() for c in cols if c in LISTAR}
        edades = Counter()
        for fila in filas:
            if len(fila) != len(cols):
                malas += 1
                continue
            n += 1
            for c, v in zip(cols, fila):
                v = v.strip()
                if not v:
                    vacios[c] += 1
                    continue
                if len(distintos[c]) < 1000:
                    distintos[c].add(v)
                if c in frec:
                    frec[c][v] += 1
                if c == "afec_edad":
                    edades[
                        "no numérica"
                        if not v.isdigit()
                        else "fuera de 0-110"
                        if int(v) > 110
                        else "válida"
                    ] += 1
    out = [
        f"## {nombre}",
        f"- Codificación: {enc}; separador: `{sep}`",
        f"- Filas: {n}; filas mal formadas: {malas}; columnas: {len(cols)}",
        f"- Edad: {dict(edades)}",
        "",
        "| Columna | % vacíos | Distintos |",
        "| --- | --- | --- |",
    ]
    out += [
        f"| {c} | {100 * vacios[c] / max(n, 1):.1f} | "
        f"{len(distintos[c]) if len(distintos[c]) < 1000 else '1000 o más'} |"
        for c in cols
    ]
    for c, f in frec.items():
        out += ["", f"**{c}:** " + "; ".join(f"{v} ({k})" for v, k in f.most_common(15))]
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    partes = [perfilar(a, f"{r} ({i + 1})") for r in sys.argv[1:] for i, a in enumerate(abrir(r))]
    with open("perfil.md", "w", encoding="utf-8") as f:
        f.write("\n\n".join(partes) + "\n")
    print("Listo: perfil.md")

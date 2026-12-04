"""Genera los datos limpios de "Mi EPS en cifras" (Medellín).

Uso, desde la raíz del repositorio:
    python3 scripts/limpiar.py /ruta/fuera/del/repo/*.zip

Entradas: TXT de reclamos de Supersalud (zip, gz o txt) y afiliados BDUA (API de datos.gov.co,
guardados en data/raw/ la primera vez; borrar ese archivo para volver a descargarlos).
Salidas en data/processed/: solo totales, sin datos por persona. El catálogo de motivos se arma
con todas las filas del país (solo códigos y textos oficiales).
"""

import csv
import gzip
import io
import json
import sys
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

MEDELLIN = "05001"
REGIMENES = {"CONTRIBUTIVO", "SUBSIDIADO"}  # los mismos que cubre el denominador
MIN_AFILIADOS = 1000
MIN_CELDA = 5  # los conteos entre 1 y 4 no se publican

# id: (nombre visible, alias en reclamos, códigos en BDUA)
EPS = {
    "sura": ("EPS Sura", "EPS SURA", ["EPS010", "EPSS10"]),
    "savia": ("Savia Salud", "SAVIA SALUD EPS", ["EPS040", "EPSS40"]),
    "salud-total": ("Salud Total", "SALUD TOTAL", ["EPS002", "EPSS02"]),
    "nueva-eps": ("Nueva EPS", "NUEVA EPS", ["EPS037", "EPSS37", "EPS041", "EPSS41"]),
    "sanitas": ("Sanitas", "SANITAS", ["EPS005", "EPSS05"]),
    "coosalud": ("Coosalud", "COOSALUD", ["EPS042", "EPSS42", "ESSC24", "ESS024"]),
}
FUENTES_AFILIADOS = {"tq4m-hmg2": "sum(cantidad)", "d7a5-cnra": "sum(cantidad::number)"}

RAW = Path("data/raw/afiliados_medellin.json")
OUT = Path("data/processed")


def descargar_afiliados():
    if RAW.exists():
        return json.loads(RAW.read_text(encoding="utf-8"))
    filas = []
    for conjunto, suma in FUENTES_AFILIADOS.items():
        consulta = urllib.parse.urlencode(
            {
                "$select": f"ent_id,{suma} AS total",
                "$where": "mnc_nombre='MEDELLIN'",
                "$group": "ent_id",
            }
        )
        url = f"https://www.datos.gov.co/resource/{conjunto}.json?{consulta}"
        with urllib.request.urlopen(url, timeout=120) as r:
            filas += [{"conjunto": conjunto, **f} for f in json.load(r)]
    datos = {"fecha_descarga": date.today().isoformat(), "filas": filas}
    RAW.parent.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return datos


def flujos(ruta):
    if ruta.lower().endswith(".zip"):
        with zipfile.ZipFile(ruta) as z:
            for n in z.namelist():
                if n.lower().endswith((".txt", ".csv")):
                    yield lambda n=n: z.open(n)
    elif ruta.lower().endswith(".gz"):
        yield lambda: gzip.open(ruta, "rb")
    else:
        yield lambda: open(ruta, "rb")


def filas_de(abre):
    enc = "utf-8-sig"
    try:
        with abre() as f:
            for linea in f:
                linea.decode("utf-8")
    except UnicodeDecodeError:
        enc = "latin-1"
    with abre() as f:
        sep = ";" if ";" in io.TextIOWrapper(f, encoding=enc, newline="").readline() else ","
    with abre() as f:
        lector = csv.DictReader(io.TextIOWrapper(f, encoding=enc, newline=""), delimiter=sep)
        lector.fieldnames = [c.strip().lower() for c in lector.fieldnames]
        yield from lector


def semestre(anio, mes):
    return f"{anio}-S{1 if mes <= 6 else 2}"


def redondear_decimal(valor):
    # Igual que app/domain/formato.redondear(valor, 1): mitad hacia arriba sobre str(valor),
    # para que 0,25 dé 0,3 y 0,35 dé 0,4 (el round() de Python redondea el empate al par).
    return float(Decimal(str(valor)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def tasa_10k(reclamos, afiliados):
    return redondear_decimal(reclamos / afiliados * 10000)


def publicable(v):
    return None if 0 < v < MIN_CELDA else v


def tasa_publicada(v, afiliados):
    return None if publicable(v) is None else tasa_10k(v, afiliados)


def residual_seguro(total, suma_publicada, ocultas):
    # La resta total - publicadas no debe revelar un conteo de 1 a 4: sirve si es 0 (nada
    # oculto) o si hay al menos 2 ocultas y la suma de ellas es 5 o más.
    residual = total - suma_publicada
    return residual == 0 or (ocultas >= 2 and residual >= MIN_CELDA)


def publicar_con_complementaria(total, celdas):
    """Celdas publicables de un grupo (semestre y EPS, o motivo general).

    Además de las de 1 a 4, oculta la celda publicada más pequeña mientras la resta
    total - publicadas pueda revelar un conteo de 1 a 4. No agrega filas: solo omite.
    Si el total es None o está entre 1 y 4, el grupo no se publica.
    """
    if total is None or publicable(total) is None:
        return {}
    visibles = {k: v for k, v in celdas.items() if v >= MIN_CELDA}
    while visibles:
        ocultas = len(celdas) - len(visibles)
        if residual_seguro(total, sum(visibles.values()), ocultas):
            return visibles
        del visibles[min(visibles, key=lambda k: (visibles[k], k))]
    return {}


def publicar_grupos(celdas, totales, grupo_de):
    """Aplica publicar_con_complementaria a cada grupo. totales: grupo -> total (o None)."""
    por_grupo = {}
    for clave, v in celdas.items():
        por_grupo.setdefault(grupo_de(clave), {})[clave] = v
    publicado = {}
    for grupo, cs in por_grupo.items():
        publicado.update(publicar_con_complementaria(totales.get(grupo), cs))
    return publicado


def verificar_meses(totales, meses):
    """totales: (semestre, eps) -> total; meses: (semestre, eps, periodo) -> reclamos.

    Sale sin escribir nada si la supresión mensual dejaría revelar un conteo de 1 a 4.
    No imprime valores ocultos.
    """
    for (sem, eps), total in totales.items():
        valores = [v for k, v in meses.items() if k[:2] == (sem, eps)]
        visibles = sum(v for v in valores if v >= MIN_CELDA)
        ocultas = sum(1 for v in valores if v < MIN_CELDA)
        if publicable(total) is None:
            ok = visibles == 0
        else:
            ok = residual_seguro(total, visibles, ocultas)
        if not ok:
            sys.exit(
                f"Supresión mensual incumple la regla en {sem} / {eps}. "
                "No se escribe ningún archivo."
            )


def guardar(nombre, datos):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


def main(rutas):
    alias = {a: i for i, (_, a, _) in EPS.items()}
    codigo = {c: i for i, (_, _, cs) in EPS.items() for c in cs}
    bdua = descargar_afiliados()
    afiliados = Counter()
    for f in bdua["filas"]:
        if f["ent_id"] in codigo:
            afiliados[codigo[f["ent_id"]]] += int(float(f["total"]))

    mensual, motivos, excluidas = Counter(), Counter(), Counter()
    especificos, riesgo, catalogo = Counter(), Counter(), {}
    meses, leidas = {}, 0
    for i_ruta, ruta in enumerate(rutas):
        for n, abre in enumerate(flujos(ruta)):
            origen = (i_ruta, n)
            for fila in filas_de(abre):
                leidas += 1
                anio, mes = int(fila["periodo"]), int(fila["mes"])
                if meses.setdefault((anio, mes), origen) != origen:
                    sys.exit(
                        f"El mes {anio}-{mes:02d} viene en dos archivos: "
                        "revisa que no estén repetidos."
                    )
                motivo = (fila["cod_motgen"].strip(), fila["motivo_general"].strip())
                especifico = (fila["cod_motesp"].strip(), fila["motivo_especifico"].strip())
                catalogo.setdefault(especifico, motivo)
                if fila["afec_cod_mpio"].strip().zfill(5) != MEDELLIN:
                    continue
                if fila["afec_regafiliacion"].strip().upper() not in REGIMENES:
                    continue
                nombre = fila["ent_alias_sn"].strip().upper()
                if nombre not in alias:
                    excluidas[nombre] += 1
                    continue
                eps = alias[nombre]
                mensual[(anio, mes, eps)] += 1
                sem = semestre(anio, mes)
                motivos[(sem, eps, *motivo)] += 1
                especificos[(sem, eps, motivo[0], *especifico)] += 1
                riesgo[(sem, eps, fila["clasificacion_de_riesgo"].strip().upper())] += 1

    validas = [e for e in EPS if afiliados[e] >= MIN_AFILIADOS]
    semestres = sorted({semestre(*m) for m in meses})
    for s in semestres:
        n = sum(semestre(*m) == s for m in meses)
        if n != 6:
            print(f"AVISO: {s} tiene {n} meses de 6")

    resumen = []
    for s in semestres:
        for e in validas:
            v = sum(c for (a, m, i), c in mensual.items() if i == e and semestre(a, m) == s)
            resumen.append(
                {
                    "semestre": s,
                    "eps_id": e,
                    "eps_nombre": EPS[e][0],
                    "reclamos": publicable(v),
                    "afiliados": afiliados[e],
                    "tasa_10k": tasa_publicada(v, afiliados[e]),
                }
            )
    # Supresión complementaria: todo se calcula antes de escribir, por si una regla falla.
    totales = Counter()
    for (sem_m, eps_m, _, _), v in motivos.items():
        totales[(sem_m, eps_m)] += v
    totales_validos = {k: t for k, t in totales.items() if k[1] in validas}
    verificar_meses(
        totales_validos,
        {
            (semestre(a, m), e, f"{a}-{m:02d}"): v
            for (a, m, e), v in mensual.items()
            if e in validas
        },
    )
    motivos_pub = publicar_grupos(
        {k: v for k, v in motivos.items() if k[1] in validas},
        totales,
        lambda k: k[:2],
    )
    riesgo_pub = publicar_grupos(
        {k: v for k, v in riesgo.items() if k[1] in validas},
        totales,
        lambda k: k[:2],
    )
    # Un específico solo se publica si su motivo general está publicado completo (todas sus
    # filas en motivos.json); su total es el del general.
    general_ok, total_general = {}, Counter()
    for fila_m in motivos:
        clave = fila_m[:3]
        total_general[clave] += motivos[fila_m]
        general_ok[clave] = general_ok.get(clave, True) and fila_m in motivos_pub
    especificos_pub = publicar_grupos(
        {k: v for k, v in especificos.items() if k[1] in validas},
        {k: (total_general[k] if general_ok[k] else None) for k in total_general},
        lambda k: k[:3],
    )
    suprimidos = {
        "motivos.json": (motivos, motivos_pub),
        "motivos_especificos.json": (especificos, especificos_pub),
        "riesgo.json": (riesgo, riesgo_pub),
    }
    guardar("eps_semestre.json", resumen)
    guardar(
        "eps_mes.json",
        [
            {
                "periodo": f"{a}-{m:02d}",
                "eps_id": e,
                "reclamos": publicable(mensual[(a, m, e)]),
                "tasa_10k": tasa_publicada(mensual[(a, m, e)], afiliados[e]),
            }
            for a, m in sorted(meses)
            for e in validas
        ],
    )
    guardar(
        "motivos.json",
        [
            {"semestre": s, "eps_id": e, "cod_motgen": c, "motivo": mo, "reclamos": v}
            for (s, e, c, mo), v in sorted(motivos_pub.items())
        ],
    )
    guardar(
        "motivos_especificos.json",
        [
            {
                "semestre": s,
                "eps_id": e,
                "cod_motgen": cg,
                "cod_motesp": c,
                "motivo_especifico": mo,
                "reclamos": v,
            }
            for (s, e, cg, c, mo), v in sorted(especificos_pub.items())
        ],
    )
    guardar(
        "riesgo.json",
        [
            {"semestre": s, "eps_id": e, "clasificacion": c, "reclamos": v}
            for (s, e, c), v in sorted(riesgo_pub.items())
        ],
    )
    guardar(
        "catalogo_motivos.json",
        [
            {
                "cod_motgen": g[0],
                "motivo_general": g[1],
                "cod_motesp": esp[0],
                "motivo_especifico": esp[1],
            }
            for esp, g in sorted(catalogo.items(), key=lambda x: (x[1][0], x[0][0]))
        ],
    )
    ultimo = max(meses)
    guardar(
        "meta.json",
        {
            "territorio": "Medellín (05001)",
            "desde": "%d-%02d" % min(meses),
            "hasta": "%d-%02d" % ultimo,
            "filas_leidas": leidas,
            "afiliados_descargados": bdua["fecha_descarga"],
            "fuentes": [
                {"nombre": "Supersalud, base de reclamos en salud", "licencia": "CC BY 4.0"},
                {
                    "nombre": "ADRES, afiliados BDUA (datos.gov.co: tq4m-hmg2, d7a5-cnra)",
                    "licencia": "CC BY-SA 4.0",
                },
            ],
        },
    )

    print(f"Filas leídas: {leidas}")
    for r in resumen:
        print(
            f"{r['semestre']}  {r['eps_nombre']:<12} reclamos={r['reclamos']} "
            f"afiliados={r['afiliados']} tasa={r['tasa_10k']}"
        )
    for nombre, (crudo, pub) in suprimidos.items():
        extra = sum(
            1 for k, v in crudo.items() if k[1] in validas and v >= MIN_CELDA and k not in pub
        )
        print(f"Supresión complementaria, celdas adicionales ocultas en {nombre}: {extra}")
    print(
        "Entidades fuera (100 o más reclamos):",
        {k: v for k, v in excluidas.most_common() if v >= 100},
    )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])

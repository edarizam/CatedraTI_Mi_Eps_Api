"""Pruebas de scripts/limpiar.py con datos sintéticos (sin red ni archivos de Supersalud)."""

import csv
import importlib.util
import itertools
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("limpiar", RAIZ / "scripts" / "limpiar.py")
limpiar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(limpiar)

COLUMNAS = [
    "periodo",
    "mes",
    "afec_cod_mpio",
    "afec_regafiliacion",
    "ent_alias_sn",
    "cod_motgen",
    "motivo_general",
    "cod_motesp",
    "motivo_especifico",
    "clasificacion_de_riesgo",
]
MOTIVO_UNO = ("1", "Atención", "101", "Demora")


def test_redondeo_mitad_hacia_arriba_sobre_representacion_decimal():
    assert limpiar.redondear_decimal(0.25) == 0.3
    assert limpiar.redondear_decimal(0.35) == 0.4
    assert limpiar.redondear_decimal(-0.25) == -0.3
    assert limpiar.redondear_decimal(0.04) == 0.0


def test_tasa_10k_coincide_con_la_spec_002():
    assert limpiar.tasa_10k(14672, 493017) == 297.6
    assert limpiar.tasa_10k(21736, 493017) == 440.9
    assert limpiar.tasa_10k(0, 493017) == 0.0


def test_conteos_de_1_a_4_no_se_publican():
    assert limpiar.publicable(0) == 0
    assert limpiar.publicable(1) is None
    assert limpiar.publicable(4) is None
    assert limpiar.publicable(5) == 5
    assert limpiar.tasa_publicada(1, 20000) is None
    assert limpiar.tasa_publicada(5, 20000) == 2.5


# Supresión complementaria: la resta total - publicadas no debe revelar 1 a 4.


def test_residual_seguro_solo_con_cero_o_dos_ocultas_y_al_menos_5():
    assert limpiar.residual_seguro(10, 10, 0)  # nada oculto, residual 0
    assert not limpiar.residual_seguro(10, 7, 1)  # una oculta: la resta da su valor
    assert not limpiar.residual_seguro(10, 8, 2)  # dos ocultas que suman 2: residual <5
    assert limpiar.residual_seguro(10, 5, 2)  # dos ocultas, residual 5


def test_una_sola_celda_oculta_obliga_a_ocultar_otra():
    # 7 y 3 quedan fuera; si se publicara 20, la resta daría 3.
    celdas = {"A": 7, "B": 3, "C": 20}
    assert limpiar.publicar_con_complementaria(30, celdas) == {"C": 20}


def test_dos_ocultas_que_suman_menos_de_5_ocultan_tambien_la_visible():
    celdas = {"A": 20, "B": 2, "C": 2}
    assert limpiar.publicar_con_complementaria(24, celdas) == {}


def test_residual_cero_no_oculta_nada():
    assert limpiar.publicar_con_complementaria(30, {"A": 10, "B": 20}) == {"A": 10, "B": 20}


def test_dos_ocultas_que_suman_5_o_mas_no_obligan_a_ocultar_mas():
    celdas = {"A": 3, "B": 4, "C": 30}
    assert limpiar.publicar_con_complementaria(37, celdas) == {"C": 30}


def test_desempate_determinista_por_clave():
    # Al quitar la pequeña (6 en A y en B), se quita la de clave menor.
    assert limpiar.publicar_con_complementaria(14, {"A": 6, "B": 6, "C": 2}) == {"B": 6}


def test_grupo_con_total_suprimido_no_publica_desglose():
    assert limpiar.publicar_con_complementaria(3, {"A": 3}) == {}
    assert limpiar.publicar_con_complementaria(None, {"A": 7, "B": 9}) == {}


def test_general_oculto_oculta_todos_sus_especificos():
    especificos = {
        ("2025-S1", "sura", "2", "201", "Cobro indebido"): 12,
        ("2025-S1", "sura", "2", "202", "Otro cobro"): 8,
    }
    publicado = limpiar.publicar_grupos(
        especificos, {("2025-S1", "sura", "2"): None}, lambda k: k[:3]
    )
    assert publicado == {}


def test_general_publicado_aplica_la_misma_regla_a_sus_especificos():
    # general 20 publicado; 12, 3 y 5 en específicos: se oculta el 5 y queda 12 (residual 8).
    especificos = {
        ("2025-S1", "sura", "1", "101", "x"): 12,
        ("2025-S1", "sura", "1", "102", "y"): 3,
        ("2025-S1", "sura", "1", "103", "z"): 5,
    }
    publicado = limpiar.publicar_grupos(
        especificos, {("2025-S1", "sura", "1"): 20}, lambda k: k[:3]
    )
    assert publicado == {("2025-S1", "sura", "1", "101", "x"): 12}


def test_ninguna_resta_revela_1_a_4():
    casos = itertools.chain(
        itertools.product([1, 2, 3, 4, 5, 7, 12], repeat=3),
        itertools.product([1, 2, 4, 6], repeat=4),
    )
    for valores in casos:
        celdas = {f"c{i}": v for i, v in enumerate(valores)}
        total = sum(valores)
        if total < limpiar.MIN_CELDA:  # el total del grupo no se publica: no hay resta posible
            assert limpiar.publicar_con_complementaria(total, celdas) == {}
            continue
        publicado = limpiar.publicar_con_complementaria(total, celdas)
        ocultas = len(celdas) - len(publicado)
        residual = total - sum(publicado.values())
        assert all(v >= limpiar.MIN_CELDA for v in publicado.values()), valores
        assert residual == 0 or (ocultas >= 2 and residual >= limpiar.MIN_CELDA), valores


def test_mensual_que_revelaria_un_conteo_sale_sin_escribir():
    with pytest.raises(SystemExit) as error:
        # total 10; publicado 7 y oculto 3: la resta daría 3.
        limpiar.verificar_meses(
            {("2025-S1", "sura"): 10},
            {("2025-S1", "sura", "2025-01"): 3, ("2025-S1", "sura", "2025-02"): 7},
        )
    assert "3" not in str(error.value)


def test_mensual_con_dos_ocultas_que_suman_5_es_valido():
    limpiar.verificar_meses(
        {("2025-S1", "sura"): 20},
        {
            ("2025-S1", "sura", "2025-01"): 3,
            ("2025-S1", "sura", "2025-02"): 2,
            ("2025-S1", "sura", "2025-03"): 15,
        },
    )


def _fila(
    anio,
    mes,
    *,
    mpio="05001",
    regimen="CONTRIBUTIVO",
    eps="EPS SURA",
    motivo=MOTIVO_UNO,
    riesgo="SIMPLE",
):
    cod_mg, nombre_mg, cod_me, nombre_me = motivo
    return {
        "periodo": str(anio),
        "mes": str(mes),
        "afec_cod_mpio": mpio,
        "afec_regafiliacion": regimen,
        "ent_alias_sn": eps,
        "cod_motgen": cod_mg,
        "motivo_general": nombre_mg,
        "cod_motesp": cod_me,
        "motivo_especifico": nombre_me,
        "clasificacion_de_riesgo": riesgo,
    }


def _preparar(tmp_path, monkeypatch, filas):
    reclamos = tmp_path / "Reclamos_sinteticos.txt"
    with reclamos.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=";")
        escritor.writeheader()
        escritor.writerows(filas)

    raw = tmp_path / "afiliados.json"
    raw.write_text(
        json.dumps(
            {
                "fecha_descarga": "2026-12-01",
                "filas": [
                    {"conjunto": "tq4m-hmg2", "ent_id": "EPS010", "total": "20000"},
                    {"conjunto": "tq4m-hmg2", "ent_id": "EPS040", "total": "1000"},
                    {"conjunto": "tq4m-hmg2", "ent_id": "EPS002", "total": "999"},
                ],
            }
        ),
        encoding="utf-8",
    )
    salida = tmp_path / "processed"
    monkeypatch.setattr(limpiar, "RAW", raw)
    monkeypatch.setattr(limpiar, "OUT", salida)
    return reclamos, salida


@pytest.fixture
def corrida(tmp_path, monkeypatch):
    filas = [_fila(2025, 1) for _ in range(7)]
    filas += [
        _fila(2025, 1, mpio="05002"),  # otro municipio: fuera
        _fila(2025, 1, regimen="ESPECIAL"),  # régimen especial: fuera
        _fila(2025, 1, eps="EPM"),  # EPS fuera de la lista
    ]
    filas += [_fila(2025, 2) for _ in range(3)]  # 3 reclamos: se suprimen en el mes
    filas += [_fila(2025, 3) for _ in range(2)]  # 2 más: 3 + 2 ocultos suman 5, la resta es segura
    ruta, salida = _preparar(tmp_path, monkeypatch, filas)
    return ruta, salida, len(filas)


@pytest.fixture
def corrida_complementaria(tmp_path, monkeypatch):
    # Sura, 2025-S1: motivo 1 con 20 reclamos, motivo 2 con 3 y motivo 3 con 7.
    otro = ("2", "Cobro", "201", "Cobro indebido")
    tercero = ("3", "Otro", "301", "Otro asunto")
    filas = [_fila(2025, 1, riesgo="SIMPLE") for _ in range(20)]
    filas += [_fila(2025, 1, motivo=otro, riesgo="PRIORIZADO") for _ in range(3)]
    filas += [_fila(2025, 1, motivo=tercero, riesgo="VITAL") for _ in range(7)]
    return _preparar(tmp_path, monkeypatch, filas)


def _leer(salida, nombre):
    return json.loads((salida / nombre).read_text(encoding="utf-8"))


def test_corrida_sintetica_genera_los_archivos(corrida):
    ruta, salida, _ = corrida
    limpiar.main([str(ruta)])
    esperados = {
        "eps_semestre.json",
        "eps_mes.json",
        "motivos.json",
        "motivos_especificos.json",
        "riesgo.json",
        "catalogo_motivos.json",
        "meta.json",
    }
    assert {p.name for p in salida.iterdir()} == esperados


def test_corrida_sintetica_totales_y_supresion(corrida):
    ruta, salida, total_filas = corrida
    limpiar.main([str(ruta)])

    semestre = {(r["semestre"], r["eps_id"]): r for r in _leer(salida, "eps_semestre.json")}
    sura = semestre[("2025-S1", "sura")]
    # 7 + 3 + 2; las filas de otro municipio, régimen y EPM no cuentan
    assert sura["reclamos"] == 12
    assert sura["afiliados"] == 20000
    assert sura["tasa_10k"] == 6.0
    assert ("2025-S1", "salud-total") not in semestre  # 999 afiliados: fuera

    mes = {(r["periodo"], r["eps_id"]): r for r in _leer(salida, "eps_mes.json")}
    assert mes[("2025-01", "sura")]["reclamos"] == 7
    assert mes[("2025-01", "sura")]["tasa_10k"] == 3.5
    assert mes[("2025-02", "sura")]["reclamos"] is None  # 3 se suprime
    assert mes[("2025-02", "sura")]["tasa_10k"] is None
    assert mes[("2025-03", "sura")]["reclamos"] is None  # 2 se suprime

    datos = _leer(salida, "meta.json")
    assert datos["filas_leidas"] == total_filas


def test_ningun_conteo_entre_1_y_4_se_publica(corrida):
    ruta, salida, _ = corrida
    limpiar.main([str(ruta)])
    for archivo in salida.glob("*.json"):
        if archivo.name == "meta.json":
            continue
        for fila in _leer(salida, archivo.name):
            valor = fila.get("reclamos")
            assert valor is None or valor == 0 or valor >= 5, archivo.name


def test_supresion_complementaria_en_motivos_riesgo_y_especificos(corrida_complementaria):
    ruta, salida = corrida_complementaria
    limpiar.main([str(ruta)])

    total = {f["eps_id"]: f["reclamos"] for f in _leer(salida, "eps_semestre.json")}
    assert total["sura"] == 30

    # Motivo 2 (3) se oculta por ser 1 a 4; motivo 3 (7) se oculta para que la resta no revele 3.
    motivos = [
        (f["cod_motgen"], f["reclamos"])
        for f in _leer(salida, "motivos.json")
        if f["eps_id"] == "sura"
    ]
    assert motivos == [("1", 20)]

    # Riesgo: PRIORIZADO (3) se oculta; VITAL (7) se oculta por la misma razón.
    riesgo = [
        (f["clasificacion"], f["reclamos"])
        for f in _leer(salida, "riesgo.json")
        if f["eps_id"] == "sura"
    ]
    assert riesgo == [("SIMPLE", 20)]

    # Específicos de los motivos generales ocultos (2 y 3) no se publican.
    especificos = [
        (f["cod_motesp"], f["reclamos"])
        for f in _leer(salida, "motivos_especificos.json")
        if f["eps_id"] == "sura"
    ]
    assert especificos == [("101", 20)]


def test_catalogo_solo_codigos_y_textos_oficiales(corrida):
    ruta, salida, _ = corrida
    limpiar.main([str(ruta)])
    for fila in _leer(salida, "catalogo_motivos.json"):
        assert set(fila) == {"cod_motgen", "motivo_general", "cod_motesp", "motivo_especifico"}

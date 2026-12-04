"""Carpeta de datos mínima y válida para las pruebas de la ACL (spec 003)."""

import json
from pathlib import Path
from typing import Any

EPS = ("sura", "savia", "salud-total", "nueva-eps", "sanitas", "coosalud")
NOMBRES = {
    "sura": "EPS Sura",
    "savia": "Savia Salud",
    "salud-total": "Salud Total",
    "nueva-eps": "Nueva EPS",
    "sanitas": "Sanitas",
    "coosalud": "Coosalud",
}
AFILIADOS = 100_000
RECLAMOS_MES = 100
TEXTO_101 = (
    "FALTA DE OPORTUNIDAD EN LA PRESTACIÓN DE TECNOLOGÍAS EN SALUD Y OTROS ELEMENTOS "
    "COMPLEMENTARIOS PARA LA ATENCIÓN DEL USUARIO"
)
TEXTO_102 = (
    "NEGACIÓN DE TECNOLOGÍAS EN SALUD Y OTROS ELEMENTOS COMPLEMENTARIOS PARA LA "
    "ATENCIÓN DEL USUARIO"
)
TEXTO_10101 = "FALTA DE OPORTUNIDAD EN LAS CITAS O CONSULTAS"
TEXTO_10103 = "FALTA DE OPORTUNIDAD EN LA ATENCIÓN EN OTROS SERVICIOS DE SALUD"
TEXTO_10201 = "NEGACIÓN EN LA ASIGNACIÓN DE CITAS O CONSULTAS"


def periodos(semestre: str) -> list[str]:
    inicio = 1 if semestre.endswith("S1") else 7
    return [f"{semestre[:4]}-{mes:02d}" for mes in range(inicio, inicio + 6)]


def _especifico(semestre: str, general: str, codigo: str, texto: str, n: int) -> dict:
    return {
        "semestre": semestre,
        "eps_id": "savia",
        "cod_motgen": general,
        "cod_motesp": codigo,
        "motivo_especifico": texto,
        "reclamos": n,
    }


def datos_minimos(semestres: tuple[str, ...] = ("2026-S1",)) -> dict[str, Any]:
    """Seis EPS con 100 reclamos al mes; motivos, específicos y riesgo solo de Savia."""
    eps_semestre: list[dict] = []
    eps_mes: list[dict] = []
    motivos: list[dict] = []
    especificos: list[dict] = []
    riesgo: list[dict] = []
    for s in semestres:
        for e in EPS:
            eps_semestre.append(
                {
                    "semestre": s,
                    "eps_id": e,
                    "eps_nombre": NOMBRES[e],
                    "reclamos": 6 * RECLAMOS_MES,
                    "afiliados": AFILIADOS,
                    "tasa_10k": 60.0,
                }
            )
        for p in periodos(s):
            for e in EPS:
                eps_mes.append(
                    {"periodo": p, "eps_id": e, "reclamos": RECLAMOS_MES, "tasa_10k": 10.0}
                )
        motivos += [
            {
                "semestre": s,
                "eps_id": "savia",
                "cod_motgen": "102",
                "motivo": TEXTO_102,
                "reclamos": 200,
            },
            {
                "semestre": s,
                "eps_id": "savia",
                "cod_motgen": "101",
                "motivo": TEXTO_101,
                "reclamos": 300,
            },
        ]
        especificos += [
            _especifico(s, "101", "10101", TEXTO_10101, 120),
            _especifico(s, "101", "10103", TEXTO_10103, 150),
            _especifico(s, "102", "10201", TEXTO_10201, 90),
        ]
        riesgo += [
            {"semestre": s, "eps_id": "savia", "clasificacion": "RIESGO VITAL", "reclamos": 30},
            {"semestre": s, "eps_id": "savia", "clasificacion": "SIMPLE", "reclamos": 400},
            {"semestre": s, "eps_id": "savia", "clasificacion": "PRIORIZADO", "reclamos": 150},
        ]
    catalogo = [
        {
            "cod_motgen": "101",
            "motivo_general": TEXTO_101,
            "cod_motesp": "10101",
            "motivo_especifico": TEXTO_10101,
        },
        {
            "cod_motgen": "101",
            "motivo_general": TEXTO_101,
            "cod_motesp": "10103",
            "motivo_especifico": TEXTO_10103,
        },
        {
            "cod_motgen": "102",
            "motivo_general": TEXTO_102,
            "cod_motesp": "10201",
            "motivo_especifico": TEXTO_10201,
        },
    ]
    todos = sorted(p for s in semestres for p in periodos(s))
    meta = {
        "territorio": "Medellín (05001)",
        "desde": todos[0],
        "hasta": todos[-1],
        "filas_leidas": 1000,
        "afiliados_descargados": "2026-12-01",
        "fuentes": [
            {"nombre": "Supersalud", "licencia": "CC BY 4.0"},
            {"nombre": "ADRES", "licencia": "CC BY-SA 4.0"},
        ],
    }
    return {
        "eps_semestre.json": eps_semestre,
        "eps_mes.json": eps_mes,
        "motivos.json": motivos,
        "motivos_especificos.json": especificos,
        "riesgo.json": riesgo,
        "catalogo_motivos.json": catalogo,
        "meta.json": meta,
    }


def escribir(carpeta: Path, datos: dict[str, Any]) -> Path:
    for nombre, contenido in datos.items():
        texto = json.dumps(contenido, ensure_ascii=False)
        (carpeta / nombre).write_text(texto, encoding="utf-8")
    return carpeta

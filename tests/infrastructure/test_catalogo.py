import pytest

from app.infrastructure.datos.catalogo import (
    CLASIFICACIONES,
    ETIQUETAS_GENERALES,
    OTRO_MOTIVO,
    en_oracion,
)


def test_doce_etiquetas_por_codigo():
    assert sorted(ETIQUETAS_GENERALES) == [
        "101", "102", "103", "201", "202", "301", "302",
        "401", "402", "403", "404", "405",
    ]  # fmt: skip
    assert ETIQUETAS_GENERALES["101"] == "Demora en servicios o entregas"
    assert ETIQUETAS_GENERALES["405"] == "Pago de incapacidades y licencias"


def test_otro_motivo():
    assert OTRO_MOTIVO == "Otro motivo"


@pytest.mark.parametrize(
    ("entrada", "salida"),
    [
        (
            "FALTA DE OPORTUNIDAD EN LAS CITAS O CONSULTAS",
            "Falta de oportunidad en las citas o consultas",
        ),
        ("NEGACIÓN DEL TRASLADO EN AMBULANCIA", "Negación del traslado en ambulancia"),
        ("ÁREA", "Área"),
        ("", ""),
    ],
)
def test_en_oracion(entrada, salida):
    assert en_oracion(entrada) == salida


def test_clasificaciones():
    assert CLASIFICACIONES == {
        "SIMPLE": "simple",
        "PRIORIZADO": "priorizado",
        "RIESGO VITAL": "vital",
    }

"""Pruebas de la verificación de cifras del modelo (spec 008, RF-4, RF-6, RF-8 a RF-11)."""

from decimal import Decimal

import pytest

from app.application.cifras import (
    cifras_verificadas,
    extraer_cifras,
    valor_entero,
    valores,
)


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("Savia es 1º y Sura 2.ª", [("1", False), ("2", False)]),
        ("Savia queda 2do", []),
        ("en 2026-S1", [("2026", False)]),
        ("٤٤٠", []),
        ("ver https://ejemplo.gov.co/doc_2023_15.pdf hoy", []),
        ("COVID19", []),
        ("el 7 %", [("7", True)]),
        ("7%", [("7", True)]),
        ("7\xa0%", [("7", True)]),
        ("7\u202f%", [("7", True)]),
        ("7 por ciento", [("7", True)]),
        ("7 reclamos", [("7", False)]),
        ("+48,1 %", [("48,1", True)]),
    ],
)
def test_extraer(texto: str, esperado: list[tuple[str, bool]]) -> None:
    resultado = [(c.texto, c.porcentaje) for c in extraer_cifras(texto)]
    assert resultado == esperado


@pytest.mark.parametrize(
    "cifra, esperado",
    [
        ("440,9", (Decimal("440.9"),)),
        ("2.892.394", (Decimal("2892394"),)),
        ("1.234", (Decimal("1234"), Decimal("1.234"))),
        ("440.9", (Decimal("440.9"),)),
        ("01", (Decimal("1"),)),
        ("2.892.394,5", (Decimal("2892394.5"),)),
        ("1,2,3", ()),
        ("1.2.3", ()),
        ("1,234.5", ()),
        ("1,2.3", ()),
        ("440,9.2", ()),
        ("2,892.394", ()),
    ],
)
def test_valores(cifra: str, esperado: tuple[Decimal, ...]) -> None:
    assert valores(cifra) == esperado


@pytest.mark.parametrize(
    "cifra, esperado",
    [
        ("45", Decimal(45)),
        ("01", Decimal(1)),
        ("10.000", Decimal(10000)),
        ("1.234", Decimal(1234)),
        ("45,0", None),
        ("440.9", None),
    ],
)
def test_valor_entero(cifra: str, esperado: Decimal | None) -> None:
    assert valor_entero(cifra) == esperado


CASOS_VERIFICADAS: list[tuple[str, list[str], str, bool]] = [
    (
        "Savia Salud tiene 440,9 reclamos por cada 10.000 afiliados "
        "en 2026-S1 (+48,1 % frente a 2025-S1).",
        ['{"texto": "440,9", "variacion": "+48,1 %"}'],
        "¿Cómo va Savia?",
        True,
    ),
    ("Savia tiene 512,7.", ['{"texto": "440,9"}'], "", False),
    ("La tasa de Savia es 440,9.", [], "", False),
    (
        "Como tu hijo tiene 5 años, el plazo es de 48 horas.",
        [],
        "a mi hijo de 5 años",
        True,
    ),
    ("Tu hijo de 15 años puede reclamar.", [], "mi hijo de 15 años", True),
    ("Tu cédula 1036123456 quedó.", [], "mi cédula es [oculto]", False),
    ("1. Reclama a la EPS. 2. Guarda el radicado.", [], "", True),
    ("El 7\xa0% de los reclamos", [], "", False),
    ("El 7% de los reclamos", [], "", False),
    ("El 7\u202f% de los reclamos", [], "", False),
    ("El 7 por ciento", [], "", False),
    (
        "cerca del 45 %",
        ['{"porcentaje": 45.3, "porcentaje_texto": "45,3 %"}'],
        "",
        True,
    ),
    (
        "cerca del 46 %",
        ['{"porcentaje": 45.3, "porcentaje_texto": "45,3 %"}'],
        "",
        False,
    ),
    (
        "cerca del 44 %",
        ['{"porcentaje": 45.3, "porcentaje_texto": "45,3 %"}'],
        "",
        False,
    ),
    ("46 %", ['"45,6 %"'], "", True),
    ("45 %", ['"45,9 %"'], "", False),
    ("45 %", ['"44,1 %"'], "", False),
    ("unos 441 reclamos", ['"440,9"'], "", True),
    ("unos 440 reclamos", ['"440,9"'], "", False),
    ("45 %", ['"45,5 %"'], "", True),
    ("46 %", ['"45,5 %"'], "", True),
    ("440.9", ['"440,9"'], "", True),
    ("2,9 millones de afiliados", ['{"afiliados": 2892394}'], "", False),
    (
        "bajó 28,9 %",
        ['{"variacion": -28.9, "texto": "−28,9 %"}'],
        "",
        True,
    ),
    ("en 2026-S1", [], "", True),
    ("en el S1 de 2026", [], "", True),
    ("Circular Externa 2023151000000010-5 de 2023", [], "", True),
    ("ver https://ejemplo.gov.co/doc_2023_15.pdf", [], "", True),
    ("Llama a la línea 01 8000 513 700", [], "", False),
    ("hasta el 30 de junio", [], "", False),
    ("cuatrocientos cuarenta reclamos", [], "", True),
    ("Savia es 1º y Sura 2.ª", [], "", True),
    ("Savia queda 2do", [], "", True),
    ("٤٤٠", [], "", True),
    ("45 de cada 100 reclamos", ['"45"'], "", True),
    ("el 100 % de los reclamos", [], "", False),
    ("Si hay riesgo para la vida, llama al 123 o ve a urgencias.", [], "", True),
    ("el 24 %", [], "", False),
    ("el 8 %", [], "", False),
    ("10.000", [], "", True),
    ("10000", [], "", True),
    ("72 horas", [], "", True),
    ("45,0 %", ['"45,3 %"'], "", False),
    ("1.234", ["1234.4"], "", True),
    (
        "Nueva EPS bajó de 687,4 a 488,5 (−28,9 %)",
        ['{"texto": "488,5", "variacion_texto": "−28,9 %"}'],
        "",
        False,
    ),
    (
        "Nueva EPS bajó de 687,4 a 488,5 (−28,9 %)",
        [
            '{"texto": "488,5", "variacion_texto": "−28,9 %"}',
            '{"texto": "687,4"}',
        ],
        "",
        True,
    ),
    (
        "Sin cifras.",
        ["Error: el semestre debe tener la forma AAAA-S1 o AAAA-S2."],
        "",
        True,
    ),
    ("Claro.", [], "puntos 1,2.3", True),
    ("Son 2,892.394", [], "", False),
]


@pytest.mark.parametrize("texto, resultados, ultimo, esperado", CASOS_VERIFICADAS)
def test_cifras_verificadas(texto: str, resultados: list[str], ultimo: str, esperado: bool) -> None:
    assert cifras_verificadas(texto, resultados, ultimo) is esperado

import pytest

from app.domain.entidades import Eps
from app.domain.errores import ErrorDominio
from app.domain.metadatos import (
    LIMITES,
    MESES_COMPLETOS,
    ordenar_por_nombre,
    texto_fecha,
    texto_periodo,
)


@pytest.mark.parametrize(
    ("desde", "hasta", "texto"),
    [
        ("2025-01", "2026-06", "Enero de 2025 a junio de 2026"),
        ("2025-07", "2025-12", "Julio de 2025 a diciembre de 2025"),
        ("2026-09", "2026-11", "Septiembre de 2026 a noviembre de 2026"),
    ],
)
def test_texto_periodo(desde: str, hasta: str, texto: str) -> None:
    assert texto_periodo(desde, hasta) == texto


@pytest.mark.parametrize(("desde", "hasta"), [("2026-13", "2026-06"), ("2025-01", "junio")])
def test_texto_periodo_invalido(desde: str, hasta: str) -> None:
    with pytest.raises(ErrorDominio):
        texto_periodo(desde, hasta)


@pytest.mark.parametrize(
    ("valor", "texto"),
    [
        ("2026-12-01", "1 de diciembre de 2026"),
        ("2025-01-09", "9 de enero de 2025"),
        ("2024-02-29", "29 de febrero de 2024"),
        ("2026-10-31", "31 de octubre de 2026"),
    ],
)
def test_texto_fecha(valor: str, texto: str) -> None:
    assert texto_fecha(valor) == texto


@pytest.mark.parametrize(
    "valor",
    [
        "diciembre",
        "20261201",
        "2026-13-01",
        "2026-02-30",
        "2026-12-1",
        "2026-12-01 ",
        "",
        "٢٠٢٦-12-01",
    ],
)
def test_texto_fecha_respaldo(valor: str) -> None:
    assert texto_fecha(valor) == valor


def test_meses_completos() -> None:
    assert len(MESES_COMPLETOS) == 12
    assert MESES_COMPLETOS[0] == "enero"
    assert MESES_COMPLETOS[8] == "septiembre"
    assert MESES_COMPLETOS[11] == "diciembre"


def test_ordenar_por_nombre() -> None:
    lista = [
        Eps("savia", "Savia Salud", 1000),
        Eps("sura", "EPS Sura", 1000),
        Eps("coosalud", "Coosalud", 1000),
        Eps("nueva-eps", "Nueva EPS", 1000),
        Eps("sanitas", "Sanitas", 1000),
        Eps("salud-total", "Salud Total", 1000),
    ]
    assert [e.id for e in ordenar_por_nombre(lista)] == [
        "coosalud",
        "sura",
        "nueva-eps",
        "salud-total",
        "sanitas",
        "savia",
    ]


def test_ordenar_sin_mayusculas() -> None:
    orden = ordenar_por_nombre([Eps("savia", "B", 1000), Eps("sura", "aa", 1000)])
    assert [e.id for e in orden] == ["sura", "savia"]


def test_limites_exactos() -> None:
    assert LIMITES == (
        "Solo incluye reclamos de residentes de Medellín a las seis EPS con 1.000 afiliados "
        "o más, en los regímenes contributivo y subsidiado.",
        "Los afiliados son una foto de noviembre de 2026 y se usan para todos los semestres. "
        "Si una EPS ganó o perdió afiliados, el cambio de su tasa se distorsiona.",
        "Los afiliados superan la población que proyecta el DANE para 2026; las tasas sirven "
        "para comparar EPS, no como porcentaje de la población.",
        "Más reclamos puede reflejar peor servicio o más uso del canal de Supersalud.",
        "No se publican conteos de reclamos entre 1 y 4.",
    )

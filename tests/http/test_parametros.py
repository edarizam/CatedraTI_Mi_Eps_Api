import pytest

from app.domain.entidades import Semestre
from app.http.parametros import leer_eps, leer_semestre


def test_semestre_ausente() -> None:
    assert leer_semestre(None) == (None, [])


def test_semestre_valido() -> None:
    assert leer_semestre("2025-S2") == (Semestre("2025-S2"), [])


@pytest.mark.parametrize("texto", ["", "2026-S3", "2026s1", "2026-S1 "])
def test_semestre_invalido(texto: str) -> None:
    semestre, errores = leer_semestre(texto)
    assert semestre is None
    assert [e.model_dump() for e in errores] == [
        {
            "campo": "query.semestre",
            "mensaje": "El semestre debe tener la forma AAAA-S1 o AAAA-S2.",
        }
    ]


def test_eps_validas() -> None:
    assert leer_eps("sura,savia") == (("sura", "savia"), [])


@pytest.mark.parametrize(
    ("texto", "mensaje"),
    [
        (None, "Elige de 1 a 6 EPS."),
        ("", "Elige de 1 a 6 EPS."),
        ("savia,", "Elige de 1 a 6 EPS."),
        ("savia,,sura", "Elige de 1 a 6 EPS."),
        ("epm", "Hay una EPS que no existe."),
        ("Savia", "Hay una EPS que no existe."),
        ("savia ", "Hay una EPS que no existe."),
        ("savia,savia", "Hay EPS repetidas."),
        ("epm,epm", "Hay una EPS que no existe."),
    ],
)
def test_eps_error(texto: str | None, mensaje: str) -> None:
    ids, errores = leer_eps(texto)
    assert ids == ()
    assert [e.model_dump() for e in errores] == [{"campo": "query.eps", "mensaje": mensaje}]

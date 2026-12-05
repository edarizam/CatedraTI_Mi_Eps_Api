"""Pruebas de ocultar_datos (spec 008, RF-1 y RF-2)."""

import pytest

from app.application.ocultar import ocultar_datos


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("mi correo es ana.gomez@gmail.com.", "mi correo es [oculto]."),
        ("escríbeme a josé.muñoz@correo.com.co", "escríbeme a [oculto]"),
        ("cédula 1036123456", "cédula [oculto]"),
        ("cédula 1.036.123.456", "cédula [oculto]"),
        ("cédula 1,036,123,456", "cédula [oculto]"),
        ("llámame al 300 123 4567 o al +57 300-123-4567", "llámame al [oculto] o al +[oculto]"),
        ("cel 300\xa0123\xa04567", "cel [oculto]"),
        ("cel 300\N{NARROW NO-BREAK SPACE}123\N{NARROW NO-BREAK SPACE}4567", "cel [oculto]"),
        ("me cobraron $1.500.000", "me cobraron $[oculto]"),
        ("la Circular 2023151000000010-5", "la Circular [oculto]"),
        ("entre 2025-2026", "entre [oculto]"),
        ("2.892.394 afiliados", "[oculto] afiliados"),
        ("123456", "[oculto]"),
        ("mi hijo de 5 años", "mi hijo de 5 años"),
        ("12345", "12345"),
        ("12 345", "12 345"),
        ("440,9", "440,9"),
        ("2025-S1", "2025-S1"),
        ("en 2025, 2026 y 2027", "en 2025, 2026 y 2027"),
        ("Hola", "Hola"),
        ("", ""),
    ],
)
def test_ocultar_datos(entrada: str, esperado: str) -> None:
    assert ocultar_datos(entrada) == esperado

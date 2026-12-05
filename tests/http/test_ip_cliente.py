"""Pruebas de ip_cliente y de Config.proxies_confianza (spec 008, T6)."""

import pytest
from pydantic import ValidationError

from app.config import Config
from app.http.limite import ip_cliente

C = "10.0.0.5"


@pytest.mark.parametrize(
    "cabeceras, n, esperado",
    [
        ([], 1, C),
        (["198.51.100.1"], 1, "198.51.100.1"),
        (["1.1.1.1, 203.0.113.9"], 1, "203.0.113.9"),
        (["9.9.9.9, 203.0.113.9"], 1, "203.0.113.9"),
        ([" , ,"], 1, C),
        (["9.9.9.9, 203.0.113.9, 10.0.0.1"], 2, "203.0.113.9"),
        (["203.0.113.9"], 2, C),
        (["1.1.1.1", "203.0.113.9"], 1, "203.0.113.9"),
        (["1.1.1.1", "203.0.113.9"], 2, "1.1.1.1"),
        (["203.0.113.9"], 0, C),
        (["  203.0.113.9  "], 1, "203.0.113.9"),
    ],
)
def test_ip_cliente(cabeceras, n, esperado):
    assert ip_cliente(cabeceras, C, n) == esperado


def test_proxies_por_defecto(monkeypatch):
    monkeypatch.delenv("PROXIES_CONFIANZA", raising=False)
    assert Config(_env_file=None).proxies_confianza == 1


@pytest.mark.parametrize(
    "valor, esperado",
    [("", 1), ("0", 0), ("2", 2), ("5", 5)],
)
def test_proxies_desde_entorno(monkeypatch, valor, esperado):
    monkeypatch.setenv("PROXIES_CONFIANZA", valor)
    assert Config(_env_file=None).proxies_confianza == esperado


@pytest.mark.parametrize("valor", ["dos", "-1", "1.5", "6"])
def test_proxies_invalido(monkeypatch, valor):
    monkeypatch.setenv("PROXIES_CONFIANZA", valor)
    with pytest.raises(ValidationError) as error:
        Config(_env_file=None)
    assert "proxies_confianza" in str(error.value)

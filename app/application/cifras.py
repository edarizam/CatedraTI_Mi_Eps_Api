"""Verificación de las cifras del texto del modelo (spec 008)."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal

CIFRA = re.compile(r"[0-9]+(?:[.,][0-9]+)*")
ENLACE = re.compile(r"(?:https?://|www\.)\S*", re.IGNORECASE)
PORCENTAJE = re.compile(r"[ \xa0\u202f]?(?:%|por ciento)", re.IGNORECASE)
NO_SON_LETRA = frozenset("ºª")
MEDIO = Decimal("0.5")
LISTA_FIJA = frozenset(
    Decimal(valor)
    for valor in (
        "10000",
        "8",
        "24",
        "48",
        "72",
        "2023",
        "2025",
        "2026",
        "2023151000000010",
        "2026151000000007",
        "123",
    )
)
ENTEROS_LIBRES = frozenset([*(Decimal(n) for n in range(11)), Decimal(100)])


@dataclass(frozen=True)
class Cifra:
    texto: str
    porcentaje: bool


def es_letra(caracter: str) -> bool:
    return caracter.isalpha() and caracter not in NO_SON_LETRA


def extraer_cifras(texto: str) -> list[Cifra]:
    limpio = ENLACE.sub(" ", texto)
    cifras: list[Cifra] = []
    for m in CIFRA.finditer(limpio):
        antes = limpio[m.start() - 1] if m.start() > 0 else ""
        despues = limpio[m.end()] if m.end() < len(limpio) else ""
        if es_letra(antes) or es_letra(despues):
            continue
        cifras.append(Cifra(m.group(0), PORCENTAJE.match(limpio, m.end()) is not None))
    return cifras


def valores(cifra: str) -> tuple[Decimal, ...]:
    if "," in cifra:
        if cifra.count(",") > 1 or "." in cifra.split(",", 1)[1]:
            return ()
        entero, decimales = cifra.split(",")
        return (Decimal(entero.replace(".", "") + "." + decimales),)
    if "." in cifra:
        grupos = cifra.split(".")
        resultado: list[Decimal] = []
        if all(len(g) == 3 for g in grupos[1:]):
            resultado.append(Decimal("".join(grupos)))
        if len(grupos) == 2:
            resultado.append(Decimal(cifra))
        return tuple(resultado)
    return (Decimal(cifra),)


def valor_entero(cifra: str) -> Decimal | None:
    if "," in cifra:
        return None
    if "." not in cifra:
        return Decimal(cifra)
    grupos = cifra.split(".")
    if all(len(g) == 3 for g in grupos[1:]):
        return Decimal("".join(grupos))
    return None


def valores_permitidos(textos: Iterable[str]) -> frozenset[Decimal]:
    return frozenset(v for t in textos for c in extraer_cifras(t) for v in valores(c.texto))


def cifra_permitida(cifra: Cifra, permitidos: frozenset[Decimal]) -> bool:
    vals = valores(cifra.texto)
    if not vals:
        return False
    if any(v in permitidos for v in vals):
        return True
    if not cifra.porcentaje and any(v in LISTA_FIJA for v in vals):
        return True
    entera = valor_entero(cifra.texto)
    if entera is None:
        return False
    if not cifra.porcentaje and entera in ENTEROS_LIBRES:
        return True
    return any(abs(p - entera) <= MEDIO for p in permitidos)


def cifras_verificadas(texto_modelo: str, resultados: Sequence[str], ultimo_usuario: str) -> bool:
    permitidos = valores_permitidos([*resultados, ultimo_usuario])
    return all(cifra_permitida(c, permitidos) for c in extraer_cifras(texto_modelo))

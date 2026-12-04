"""Modelo de chat falso: devuelve pasos guionizados y guarda lo que recibe (spec 007)."""

import asyncio
from collections.abc import Sequence

from app.application.puertos import EntradaConversacion, LlamadaHerramienta, PasoModelo


class ModeloFalso:
    def __init__(
        self, pasos: Sequence[PasoModelo | BaseException] = (), demora: float = 0.0
    ) -> None:
        self.pasos = list(pasos)
        self.demora = demora
        self.recibido: list[list[EntradaConversacion]] = []

    async def paso(self, conversacion: Sequence[EntradaConversacion]) -> PasoModelo:
        self.recibido.append(list(conversacion))
        if self.demora:
            await asyncio.sleep(self.demora)
        siguiente = self.pasos.pop(0)
        if isinstance(siguiente, BaseException):
            raise siguiente
        return siguiente


def paso_texto(texto: str) -> PasoModelo:
    return PasoModelo(texto=texto, llamadas=())


def paso_llamadas(*llamadas: tuple[str, dict[str, object]]) -> PasoModelo:
    return PasoModelo(
        texto="",
        llamadas=tuple(
            LlamadaHerramienta(id=f"{nombre}-{i}", nombre=nombre, argumentos=argumentos)
            for i, (nombre, argumentos) in enumerate(llamadas)
        ),
    )

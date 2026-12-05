"""Logs de la aplicación visibles con uvicorn (spec 008, RF-20)."""

import logging
import sys

FORMATO = "%(levelname)s %(name)s: %(message)s"
NOMBRE_LOGGER = "app"


class ManejadorErrorEstandar(logging.StreamHandler):
    """Escribe en el sys.stderr vigente en el momento de cada registro."""

    def emit(self, record: logging.LogRecord) -> None:
        self.stream = sys.stderr
        super().emit(record)


def configurar_logs() -> None:
    logger = logging.getLogger(NOMBRE_LOGGER)
    logger.setLevel(logging.INFO)
    if any(isinstance(h, ManejadorErrorEstandar) for h in logger.handlers):
        return
    manejador = ManejadorErrorEstandar()
    manejador.setFormatter(logging.Formatter(FORMATO))
    logger.addHandler(manejador)

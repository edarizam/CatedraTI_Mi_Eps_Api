"""Límite de peticiones a /chat por IP cliente (spec 008)."""

from collections.abc import Sequence

from limits import RateLimitItemPerSecond
from limits.storage import MemoryStorage
from limits.strategies import FixedWindowRateLimiter
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.http.errores import RUTA_CHAT, respuesta_problema

MAXIMO_PETICIONES = 10
VENTANA_SEGUNDOS = 60
CLAVE = "chat"


def ip_cliente(cabeceras_xff: Sequence[str], ip_conexion: str, proxies_confianza: int) -> str:
    if proxies_confianza == 0:
        return ip_conexion
    entradas = [
        entrada.strip()
        for valor in cabeceras_xff
        for entrada in valor.split(",")
        if entrada.strip()
    ]
    if len(entradas) < proxies_confianza:
        return ip_conexion
    return entradas[-proxies_confianza]


class MiddlewareLimiteChat(BaseHTTPMiddleware):
    """Cuenta cada POST /api/v1/chat por IP antes de leer el cuerpo (RF-15, RF-18)."""

    def __init__(
        self,
        app: ASGIApp,
        proxies_confianza: int = 1,
        maximo: int = MAXIMO_PETICIONES,
        ventana_segundos: int = VENTANA_SEGUNDOS,
    ) -> None:
        super().__init__(app)
        self._proxies = proxies_confianza
        self._limite = RateLimitItemPerSecond(maximo, ventana_segundos)
        self._limitador = FixedWindowRateLimiter(MemoryStorage())
        self._retry_after = str(ventana_segundos)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method == "POST" and request.url.path == RUTA_CHAT:
            conexion = request.client.host if request.client else ""
            ip = ip_cliente(request.headers.getlist("x-forwarded-for"), conexion, self._proxies)
            if not self._limitador.hit(self._limite, CLAVE, ip):
                return respuesta_problema(
                    429,
                    request.url.path,
                    headers={"Retry-After": self._retry_after, "Cache-Control": "no-store"},
                )
        return await call_next(request)

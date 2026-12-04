"""Dependencias de FastAPI: entregan el puerto y los servicios a las rutas."""

from fastapi import Request

from app.application.ficha import ServicioFicha
from app.application.panorama import ServicioPanorama
from app.application.puertos import RepositorioDatos


def obtener_repositorio(request: Request) -> RepositorioDatos:
    return request.app.state.repositorio


def obtener_servicio_panorama(request: Request) -> ServicioPanorama:
    return ServicioPanorama(obtener_repositorio(request))


def obtener_servicio_ficha(request: Request) -> ServicioFicha:
    return ServicioFicha(obtener_repositorio(request))

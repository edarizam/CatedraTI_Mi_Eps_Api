"""Fábrica de la aplicación: único lugar que arma la API."""

import logging
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.config import Config
from app.http.contrato import openapi_con_problemas
from app.http.errores import registrar_errores
from app.http.limite import MiddlewareLimiteChat
from app.http.rutas import chat, ficha, metadatos, panorama, salud
from app.infrastructure.agente.gemini import crear_modelo_chat
from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.repositorio_json import RepositorioJson
from app.logs import configurar_logs

logger = logging.getLogger(__name__)


def crear_app(config: Config | None = None) -> FastAPI:
    configurar_logs()
    config = config or Config()
    try:
        repositorio = RepositorioJson.cargar(config.datos_dir)
    except ErrorDatos as error:
        logger.error("No se pudo arrancar la API: %s", error)
        raise

    app = FastAPI(title="Mi EPS en cifras API", version="0.1.0")
    app.state.repositorio = repositorio
    app.state.datos_hasta = repositorio.metadatos().hasta
    app.state.modelo_chat = crear_modelo_chat(config)
    app.add_middleware(GZipMiddleware, minimum_size=1001)
    registrar_errores(app)
    app.add_middleware(MiddlewareLimiteChat, proxies_confianza=config.proxies_confianza)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.origenes_cors,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(salud.router)
    app.include_router(panorama.router)
    app.include_router(ficha.router)
    app.include_router(metadatos.router)
    app.include_router(chat.router)

    def _openapi() -> dict[str, Any]:
        return openapi_con_problemas(app)

    app.openapi = _openapi  # type: ignore[method-assign]
    return app


app = crear_app()

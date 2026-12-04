"""Rutas y esquemas SOLO de prueba. Nunca se importan desde app/."""

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, field_validator, model_validator

from app.http.esquemas import Esquema


class EsquemaPrueba(Esquema):
    tasa_10k: float
    datos_hasta: str


class CuerpoPrueba(BaseModel):
    codigo: str

    @field_validator("codigo")
    @classmethod
    def validar_codigo(cls, valor: str) -> str:
        raise ValueError(f"el codigo {valor} no es valido")


class CuerpoModeloPrueba(BaseModel):
    datos: dict[str, str]
    lista: list[str]

    @model_validator(mode="after")
    def validar(self) -> "CuerpoModeloPrueba":
        raise ValueError(f"el codigo {self.datos['codigo']} no es valido")


router_prueba = APIRouter(prefix="/prueba")


@router_prueba.get("/error")
def ruta_error() -> None:
    raise RuntimeError("fallo con texto-del-usuario")


@router_prueba.get("/numero")
def ruta_numero(numero: int) -> dict[str, int]:
    return {"numero": numero}


@router_prueba.post("/cuerpo")
def ruta_cuerpo(cuerpo: CuerpoPrueba) -> dict[str, str]:
    return {"codigo": cuerpo.codigo}


@router_prueba.get("/tetera")
def ruta_tetera() -> None:
    raise HTTPException(status_code=418)


@router_prueba.get("/no-encontrado")
def ruta_no_encontrado() -> None:
    raise HTTPException(status_code=404, detail="No existe la EPS pedida.")


@router_prueba.get("/texto/{n}")
def ruta_texto(n: int) -> PlainTextResponse:
    return PlainTextResponse("a" * n)


@router_prueba.get("/esquema", response_model=EsquemaPrueba)
def ruta_esquema() -> EsquemaPrueba:
    return EsquemaPrueba(tasa_10k=1.5, datos_hasta="2026-06")


@router_prueba.post("/cuerpo-modelo")
def ruta_cuerpo_modelo(cuerpo: CuerpoModeloPrueba) -> dict[str, Any]:
    return cuerpo.model_dump()

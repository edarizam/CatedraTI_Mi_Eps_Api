"""Lee los siete archivos de data/processed y valida su forma y sus tipos."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.esquemas import (
    FilaCatalogo,
    FilaEpsSemestre,
    FilaMes,
    FilaMotivo,
    FilaMotivoEspecifico,
    FilaRiesgo,
    FuenteArchivo,
    MetaArchivo,
    esperado,
)

ARCHIVOS: tuple[str, ...] = (
    "eps_semestre.json",
    "eps_mes.json",
    "motivos.json",
    "motivos_especificos.json",
    "riesgo.json",
    "catalogo_motivos.json",
    "meta.json",
)

M = TypeVar("M", bound=BaseModel)


@dataclass(frozen=True)
class Archivos:
    eps_semestre: list[FilaEpsSemestre]
    eps_mes: list[FilaMes]
    motivos: list[FilaMotivo]
    motivos_especificos: list[FilaMotivoEspecifico]
    riesgo: list[FilaRiesgo]
    catalogo: list[FilaCatalogo]
    meta: MetaArchivo


# Regla de privacidad (RF-23, RF-24): todo ErrorDatos se lanza FUERA del bloque except,
# para que no quede encadenado al error original (que puede llevar el valor de entrada).


_MODELOS_CON_CAMPOS: tuple[type[BaseModel], ...] = (
    FilaCatalogo,
    FilaEpsSemestre,
    FilaMes,
    FilaMotivo,
    FilaMotivoEspecifico,
    FilaRiesgo,
    FuenteArchivo,
    MetaArchivo,
)
_CAMPOS_CONOCIDOS: frozenset[str] = frozenset(
    campo for modelo in _MODELOS_CON_CAMPOS for campo in modelo.model_fields
)


def _no_json(constante: str) -> object:
    # NaN, Infinity y -Infinity no son JSON válido (RF-3).
    raise ValueError("constante no válida en JSON")


def _leer_json(ruta: Path) -> object:
    try:
        return json.loads(ruta.read_text(encoding="utf-8"), parse_constant=_no_json)
    except OSError:
        error = f"{ruta}: no se pudo leer"
    except (ValueError, RecursionError):  # JSONDecodeError, UnicodeDecodeError, límite de dígitos
        error = f"{ruta}: no es JSON válido"
    raise ErrorDatos(error)


def _campo_de(loc: tuple[int | str, ...]) -> tuple[str, str]:
    """Ruta del campo ('fuentes.1.licencia') y su nombre base ('licencia').

    Solo usa nombres de campo conocidos del esquema y posiciones; cualquier otra
    clave que venga del archivo se reemplaza por '?' (RF-23).
    """
    partes = [str(p) if isinstance(p, int) else (p if p in _CAMPOS_CONOCIDOS else "?") for p in loc]
    nombres = [p for p in partes if not p.isdigit() and p != "?"]
    base = nombres[-1] if nombres else "?"
    return ".".join(partes) if partes else "?", base


def _validar(modelo: type[M], elemento: object, donde: str) -> M:
    error_validacion: ValidationError | None = None
    try:
        return modelo.model_validate(elemento)
    except ValidationError as error:
        error_validacion = error
    # Se lanza fuera del except para no encadenar el error de Pydantic (RF-24).
    detalle_error: ErrorDetails = error_validacion.errors(
        include_url=False, include_context=False, include_input=False
    )[0]
    campo, base = _campo_de(detalle_error["loc"])
    if detalle_error["type"] == "missing":
        detalle = "falta el campo"
    else:
        detalle = f"se esperaba {esperado(base)}"
    raise ErrorDatos(f"{donde}, campo '{campo}': {detalle}")


def _filas(ruta: Path, contenido: object, modelo: type[M]) -> list[M]:
    if not isinstance(contenido, list):
        raise ErrorDatos(f"{ruta}: forma inesperada")
    filas: list[M] = []
    for i, elemento in enumerate(contenido):
        if not isinstance(elemento, dict):
            raise ErrorDatos(f"{ruta.name}, fila {i}: la fila no es un objeto")
        filas.append(_validar(modelo, elemento, f"{ruta.name}, fila {i}"))
    return filas


def leer_archivos(datos_dir: Path) -> Archivos:
    rutas = {nombre: datos_dir / nombre for nombre in ARCHIVOS}
    for ruta in rutas.values():  # en el orden de ARCHIVOS (RF-2)
        if not ruta.is_file():
            raise ErrorDatos(f"{ruta}: el archivo no existe")
    crudo = {nombre: _leer_json(ruta) for nombre, ruta in rutas.items()}
    if not isinstance(crudo["meta.json"], dict):
        raise ErrorDatos(f"{rutas['meta.json']}: forma inesperada")

    def filas(nombre: str, modelo: type[M]) -> list[M]:
        return _filas(rutas[nombre], crudo[nombre], modelo)

    archivos = Archivos(
        eps_semestre=filas("eps_semestre.json", FilaEpsSemestre),
        eps_mes=filas("eps_mes.json", FilaMes),
        motivos=filas("motivos.json", FilaMotivo),
        motivos_especificos=filas("motivos_especificos.json", FilaMotivoEspecifico),
        riesgo=filas("riesgo.json", FilaRiesgo),
        catalogo=filas("catalogo_motivos.json", FilaCatalogo),
        meta=_validar(MetaArchivo, crudo["meta.json"], "meta.json"),
    )
    for nombre in ("eps_semestre.json", "catalogo_motivos.json"):
        if not crudo[nombre]:
            raise ErrorDatos(f"{nombre}: no tiene filas")
    return archivos

"""Modelos Pydantic de los archivos de data/processed. Solo la ACL los conoce."""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _entero(valor: object) -> object:
    # type() y no isinstance(): isinstance(True, int) es True. "5" y 5.0 tampoco valen.
    if type(valor) is not int:
        raise ValueError("se esperaba un entero")
    return valor


def _numero(valor: object) -> object:
    if type(valor) not in (int, float):
        raise ValueError("se esperaba un número")
    return valor


def _texto(valor: object) -> object:
    if type(valor) is not str:
        raise ValueError("se esperaba texto")
    return valor


Entero = Annotated[int, BeforeValidator(_entero)]
Numero = Annotated[float, BeforeValidator(_numero)]
Texto = Annotated[str, BeforeValidator(_texto)]


class _Modelo(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class FilaEpsSemestre(_Modelo):
    semestre: Texto
    eps_id: Texto
    eps_nombre: Texto
    reclamos: Entero | None
    afiliados: Entero
    tasa_10k: Numero | None


class FilaMes(_Modelo):
    periodo: Texto
    eps_id: Texto
    reclamos: Entero | None
    tasa_10k: Numero | None


class FilaMotivo(_Modelo):
    semestre: Texto
    eps_id: Texto
    cod_motgen: Texto
    motivo: Texto
    reclamos: Entero | None


class FilaMotivoEspecifico(_Modelo):
    semestre: Texto
    eps_id: Texto
    cod_motgen: Texto
    cod_motesp: Texto
    motivo_especifico: Texto
    reclamos: Entero | None


class FilaRiesgo(_Modelo):
    semestre: Texto
    eps_id: Texto
    clasificacion: Texto
    reclamos: Entero | None


class FilaCatalogo(_Modelo):
    cod_motgen: Texto
    motivo_general: Texto
    cod_motesp: Texto
    motivo_especifico: Texto


class FuenteArchivo(_Modelo):
    nombre: Texto
    licencia: Texto


class MetaArchivo(_Modelo):
    territorio: Texto
    desde: Texto
    hasta: Texto
    filas_leidas: Entero
    afiliados_descargados: Texto
    fuentes: Annotated[list[FuenteArchivo], Field(min_length=1)]


_ESPERADO: dict[str, str] = {
    "reclamos": "entero o null",
    "afiliados": "entero",
    "filas_leidas": "entero",
    "tasa_10k": "número o null",
    "fuentes": "una lista con al menos una fuente con nombre y licencia",
}


def esperado(campo: str) -> str:
    return _ESPERADO.get(campo, "texto")

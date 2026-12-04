"""Revisa los valores de cada fila: EPS, semestres, periodos, conteos y claves repetidas."""

from collections.abc import Sequence

from app.domain.conteos import semestre_de_periodo
from app.domain.entidades import AFILIADOS_MINIMOS, EPS_INCLUIDAS, Semestre
from app.domain.errores import ErrorDominio
from app.infrastructure.datos.catalogo import CLASIFICACIONES
from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.lectura import Archivos


def es_semestre(texto: str) -> bool:
    try:
        Semestre(texto)
    except ErrorDominio:
        return False
    return True


def es_periodo(texto: str) -> bool:
    try:
        semestre_de_periodo(texto)
    except ErrorDominio:
        return False
    return True


def _falla(archivo: str, fila: int, campo: str) -> ErrorDatos:
    return ErrorDatos(f"{archivo}, fila {fila}, campo '{campo}': valor no válido")


def _comunes(archivo: str, fila: int, eps_id: str, reclamos: int | None) -> None:
    if eps_id not in EPS_INCLUIDAS:
        raise _falla(archivo, fila, "eps_id")
    if reclamos is not None and reclamos < 0:
        raise _falla(archivo, fila, "reclamos")


def _semestrales(archivo: str, filas: Sequence) -> None:
    for i, fila in enumerate(filas):
        _comunes(archivo, i, fila.eps_id, fila.reclamos)
        if not es_semestre(fila.semestre):
            raise _falla(archivo, i, "semestre")


def _sin_repetidas(archivo: str, claves: list[tuple[str, ...]]) -> None:
    vistas: dict[tuple[str, ...], int] = {}
    for i, clave in enumerate(claves):
        if clave in vistas:
            raise ErrorDatos(
                f"{archivo}: las filas {vistas[clave]} y {i} repiten la clave {'/'.join(clave)}"
            )
        vistas[clave] = i


def revisar_valores(a: Archivos) -> None:
    _semestrales("eps_semestre.json", a.eps_semestre)
    _semestrales("motivos.json", a.motivos)
    _semestrales("motivos_especificos.json", a.motivos_especificos)
    _semestrales("riesgo.json", a.riesgo)
    for i, f in enumerate(a.eps_semestre):
        if f.afiliados < AFILIADOS_MINIMOS:
            raise _falla("eps_semestre.json", i, "afiliados")
    for i, f in enumerate(a.eps_mes):
        _comunes("eps_mes.json", i, f.eps_id, f.reclamos)
        if not es_periodo(f.periodo):
            raise _falla("eps_mes.json", i, "periodo")
    for i, f in enumerate(a.riesgo):
        if f.clasificacion not in CLASIFICACIONES:
            raise _falla("riesgo.json", i, "clasificacion")
    if a.meta.filas_leidas < 0:
        raise ErrorDatos("meta.json, campo 'filas_leidas': valor no válido")
    _sin_repetidas("eps_semestre.json", [(f.semestre, f.eps_id) for f in a.eps_semestre])
    _sin_repetidas("eps_mes.json", [(f.periodo, f.eps_id) for f in a.eps_mes])
    _sin_repetidas("motivos.json", [(f.semestre, f.eps_id, f.cod_motgen) for f in a.motivos])
    _sin_repetidas(
        "motivos_especificos.json",
        [(f.semestre, f.eps_id, f.cod_motesp) for f in a.motivos_especificos],
    )
    _sin_repetidas("riesgo.json", [(f.semestre, f.eps_id, f.clasificacion) for f in a.riesgo])
    _sin_repetidas("catalogo_motivos.json", [(f.cod_motesp,) for f in a.catalogo])

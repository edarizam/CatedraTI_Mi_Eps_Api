"""Revisa que los archivos cuadren entre sí: completos, cruces, sumas y meta.json."""

from collections import defaultdict

from app.domain.conteos import semestre_de_periodo
from app.domain.entidades import EPS_INCLUIDAS
from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.lectura import Archivos
from app.infrastructure.datos.validacion import es_periodo

Totales = dict[tuple[str, str], int | None]  # (semestre, eps_id) -> reclamos del semestre

# Las sumas usan los valores tal como vienen, antes de ocultar los 1 a 4 (RF-16), y los
# mensajes de sumas nunca escriben cifras (RF-23).


def periodos_de(semestre: str) -> list[str]:
    inicio = 1 if semestre.endswith("S1") else 7
    return [f"{semestre[:4]}-{mes:02d}" for mes in range(inicio, inicio + 6)]


def revisar_coherencia(a: Archivos) -> None:
    disponibles = {f.semestre for f in a.eps_semestre}
    _semestres_conocidos(a, disponibles)
    _completos(a, disponibles)
    _cruce_catalogo(a)
    totales: Totales = {(f.semestre, f.eps_id): f.reclamos for f in a.eps_semestre}
    _sumas_mensuales(a, totales)
    _sumas_por_eps(a, totales)
    _sumas_especificos(a)
    _meta(a)


def _no_disponible(archivo: str, fila: int, semestre: str) -> ErrorDatos:
    return ErrorDatos(f"{archivo}, fila {fila}: el semestre {semestre} no está disponible")


def _semestres_conocidos(a: Archivos, disponibles: set[str]) -> None:
    for i, f in enumerate(a.eps_mes):
        semestre = semestre_de_periodo(f.periodo).codigo
        if semestre not in disponibles:
            raise _no_disponible("eps_mes.json", i, semestre)
    for archivo, filas in (
        ("motivos.json", a.motivos),
        ("motivos_especificos.json", a.motivos_especificos),
        ("riesgo.json", a.riesgo),
    ):
        for i, f in enumerate(filas):
            if f.semestre not in disponibles:
                raise _no_disponible(archivo, i, f.semestre)


def _completos(a: Archivos, disponibles: set[str]) -> None:
    claves_semestre = {(f.semestre, f.eps_id) for f in a.eps_semestre}
    claves_mes = {(f.periodo, f.eps_id) for f in a.eps_mes}
    for semestre in sorted(disponibles):
        for eps_id in EPS_INCLUIDAS:
            if (semestre, eps_id) not in claves_semestre:
                raise ErrorDatos(
                    f"eps_semestre.json: falta la EPS {eps_id} en el semestre {semestre}"
                )
            for periodo in periodos_de(semestre):
                if (periodo, eps_id) not in claves_mes:
                    raise ErrorDatos(f"eps_mes.json: falta el periodo {periodo} de la EPS {eps_id}")


def _cruce_catalogo(a: Archivos) -> None:
    general_de = {f.cod_motesp: f.cod_motgen for f in a.catalogo}
    for i, f in enumerate(a.motivos_especificos):
        del_catalogo = general_de.get(f.cod_motesp)
        if del_catalogo is not None and del_catalogo != f.cod_motgen:
            raise ErrorDatos(
                f"motivos_especificos.json, fila {i}: el código {f.cod_motesp} es del motivo "
                f"general {del_catalogo} en el catálogo y la fila dice {f.cod_motgen}"
            )


def _sumas_mensuales(a: Archivos, totales: Totales) -> None:
    meses: dict[tuple[str, str], list[int | None]] = defaultdict(list)
    for f in a.eps_mes:
        meses[(semestre_de_periodo(f.periodo).codigo, f.eps_id)].append(f.reclamos)
    for (semestre, eps_id), valores in sorted(meses.items()):
        total = totales[(semestre, eps_id)]
        if total is None:
            continue
        publicados = [v for v in valores if v is not None]
        if len(publicados) == len(valores) and sum(publicados) != total:
            raise ErrorDatos(
                f"eps_mes.json: la suma mensual no coincide con el semestre en {eps_id} {semestre}"
            )
        if sum(publicados) > total:
            raise ErrorDatos(
                f"eps_mes.json: la suma mensual supera el semestre en {eps_id} {semestre}"
            )


def _sumas_por_eps(a: Archivos, totales: Totales) -> None:
    for archivo, filas in (("motivos.json", a.motivos), ("riesgo.json", a.riesgo)):
        sumas: dict[tuple[str, str], int] = defaultdict(int)
        for f in filas:
            if f.reclamos is not None:
                sumas[(f.semestre, f.eps_id)] += f.reclamos
        for (semestre, eps_id), suma in sorted(sumas.items()):
            total = totales.get((semestre, eps_id))
            if total is not None and suma > total:
                raise ErrorDatos(
                    f"{archivo}: la suma supera el total de la EPS en {eps_id} {semestre}"
                )


def _sumas_especificos(a: Archivos) -> None:
    generales = {(f.semestre, f.eps_id, f.cod_motgen): f.reclamos for f in a.motivos}
    sumas: dict[tuple[str, str, str], int] = defaultdict(int)
    for f in a.motivos_especificos:
        if f.reclamos is not None:
            sumas[(f.semestre, f.eps_id, f.cod_motgen)] += f.reclamos
    for (semestre, eps_id, cod), suma in sorted(sumas.items()):
        general = generales.get((semestre, eps_id, cod))  # sin fila del general: no se compara
        if general is not None and suma > general:
            raise ErrorDatos(
                f"motivos_especificos.json: los específicos superan su motivo general {cod} "
                f"en {eps_id} {semestre}"
            )


def _meta(a: Archivos) -> None:
    periodos = sorted(f.periodo for f in a.eps_mes)
    for campo, valor, esperado, cual in (
        ("desde", a.meta.desde, periodos[0], "primer"),
        ("hasta", a.meta.hasta, periodos[-1], "último"),
    ):
        if not es_periodo(valor):
            raise ErrorDatos(f"meta.json, campo '{campo}': no tiene la forma AAAA-MM")
        if valor != esperado:
            raise ErrorDatos(
                f"meta.json, campo '{campo}': no coincide con el {cual} mes de eps_mes.json"
            )

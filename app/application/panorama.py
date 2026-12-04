"""Servicio del panorama: arma Medellín y la comparación con el dominio y el puerto."""

from collections.abc import Mapping, Sequence

from app.application.modelos_panorama import (
    Alcance,
    ClasificacionRiesgo,
    Indicador,
    MotivoPrincipal,
    OpcionSemestre,
    Panorama,
    PuestoRanking,
    Punto,
    Serie,
    SerieMotivos,
    SerieRiesgo,
    TipoAlcance,
)
from app.application.puertos import EpsDesconocida, RepositorioDatos, SemestreNoDisponible
from app.domain.conteos import ConteoRiesgo, semestre_de_periodo
from app.domain.entidades import EPS_INCLUIDAS, IndicadorEps, Semestre
from app.domain.formato import (
    formatear_conteo,
    formatear_entero,
    formatear_porcentaje,
    formatear_tasa,
)
from app.domain.panorama import (
    ConteoDeMotivo,
    TotalMedellin,
    etiqueta_mes,
    etiqueta_semestre,
    meses_medellin,
    motivos_incompletos,
    ordenar_ranking,
    porcentaje,
    principales,
    redondear_tasa,
    riesgo_incompleto,
    sumar_motivos,
    sumar_riesgo,
    total_medellin,
)
from app.domain.reglas import Variacion, variacion
from app.domain.resumen import resumen_comparacion, resumen_medellin

SERIE_MEDELLIN = "medellin"
ETIQUETA_MEDELLIN = "Medellín"
TITULO_MEDELLIN = "Todo Medellín"
SIN_DATO = "sin dato"
ETIQUETAS_RIESGO = {"simple": "Simple", "priorizado": "Priorizado", "vital": "Vital"}
NOTA_RIESGO_EPS = (
    "Algunas clasificaciones no tienen cifra publicada; "
    "los porcentajes son sobre el total de reclamos del semestre."
)
NOTA_MEDELLIN = (
    "Las cifras de Medellín suman solo lo publicado por cada EPS; "
    "los porcentajes son sobre el total de reclamos del semestre."
)

Indicadores = Mapping[str, IndicadorEps]


def elegir_semestre(disponibles: Sequence[Semestre], semestre: Semestre | None) -> Semestre:
    """El pedido si está disponible; sin pedido, el último. Lanza SemestreNoDisponible."""
    if semestre is None:
        return disponibles[-1]
    if semestre not in disponibles:
        raise SemestreNoDisponible(semestre.codigo)
    return semestre


def base_disponible(semestre: Semestre, disponibles: Sequence[Semestre]) -> Semestre | None:
    """El mismo semestre del año anterior si está entre los disponibles (004 RF-20)."""
    return semestre.base if semestre.base in disponibles else None


def opciones_semestre(disponibles: Sequence[Semestre]) -> tuple[OpcionSemestre, ...]:
    """Disponibles del más reciente al más antiguo, con su etiqueta (004 RF-20)."""
    return tuple(OpcionSemestre(s.codigo, etiqueta_semestre(s)) for s in reversed(disponibles))


def _variacion_eps(indicador: IndicadorEps, previos: Indicadores) -> Variacion | None:
    previo = previos.get(indicador.eps.id)
    return variacion(indicador.tasa, previo.tasa if previo else None)


def _indicador_medellin(total: TotalMedellin, var: Variacion | None) -> Indicador:
    reclamos = total.reclamos
    return Indicador(
        serie_id=SERIE_MEDELLIN,
        etiqueta=ETIQUETA_MEDELLIN,
        valor=redondear_tasa(total.tasa),
        texto=formatear_tasa(total.tasa),
        reclamos=reclamos,
        reclamos_texto=SIN_DATO if reclamos is None else formatear_entero(reclamos),
        afiliados=total.afiliados,
        afiliados_texto=formatear_entero(total.afiliados),
        variacion=var,
    )


def indicador_eps(indicador: IndicadorEps, previos: Indicadores) -> Indicador:
    return Indicador(
        serie_id=indicador.eps.id,
        etiqueta=indicador.eps.nombre,
        valor=redondear_tasa(indicador.tasa),
        texto=formatear_tasa(indicador.tasa),
        reclamos=indicador.reclamos,
        reclamos_texto=formatear_conteo(indicador.reclamos),
        afiliados=indicador.eps.afiliados,
        afiliados_texto=formatear_entero(indicador.eps.afiliados),
        variacion=_variacion_eps(indicador, previos),
    )


def _ranking(
    actuales: Indicadores, previos: Indicadores, eps_ids: tuple[str, ...]
) -> tuple[PuestoRanking, ...]:
    return tuple(
        PuestoRanking(
            eps_id=i.eps.id,
            nombre=i.eps.nombre,
            posicion=posicion,
            valor=redondear_tasa(i.tasa),
            texto=formatear_tasa(i.tasa),
            variacion=_variacion_eps(i, previos),
            elegida=i.eps.id in eps_ids,
        )
        for i, posicion in ordenar_ranking(list(actuales.values()))
    )


def punto(periodo: str, tasa: float | None) -> Punto:
    return Punto(
        periodo=periodo,
        etiqueta=etiqueta_mes(periodo),
        semestre=semestre_de_periodo(periodo).codigo,
        valor=redondear_tasa(tasa),
        texto=formatear_tasa(tasa),
    )


def motivos_principales(
    conteos: Sequence[ConteoDeMotivo], total: int | None
) -> tuple[MotivoPrincipal, ...]:
    resultado: list[MotivoPrincipal] = []
    for conteo in principales(conteos):
        reclamos = conteo.reclamos or 0  # principales() solo deja cifras conocidas > 0
        parte = porcentaje(reclamos, total)
        resultado.append(
            MotivoPrincipal(
                codigo=conteo.motivo.codigo,
                etiqueta=conteo.motivo.etiqueta,
                reclamos=reclamos,
                reclamos_texto=formatear_entero(reclamos),
                porcentaje=parte,
                porcentaje_texto=formatear_porcentaje(parte),
            )
        )
    return tuple(resultado)


def clasificaciones_riesgo(
    conteos: Sequence[ConteoRiesgo], total: int | None
) -> tuple[ClasificacionRiesgo, ...]:
    resultado: list[ClasificacionRiesgo] = []
    for conteo in conteos:
        parte = porcentaje(conteo.reclamos, total)
        resultado.append(
            ClasificacionRiesgo(
                clasificacion=conteo.clasificacion,
                etiqueta=ETIQUETAS_RIESGO[conteo.clasificacion],
                reclamos=conteo.reclamos,
                reclamos_texto=formatear_conteo(conteo.reclamos),
                porcentaje=parte,
                porcentaje_texto=formatear_porcentaje(parte),
            )
        )
    return tuple(resultado)


class ServicioPanorama:
    """Arma el panorama; recibe el puerto de datos inyectado (RNF-1)."""

    def __init__(self, repositorio: RepositorioDatos) -> None:
        self._repo = repositorio

    def medellin(self, semestre: Semestre | None = None) -> Panorama:
        return self._armar(self._elegir(semestre), (), "medellin")

    def comparar(self, eps_ids: Sequence[str], semestre: Semestre | None = None) -> Panorama:
        for eps_id in eps_ids:
            if eps_id not in EPS_INCLUIDAS:
                raise EpsDesconocida(eps_id)
        return self._armar(self._elegir(semestre), tuple(eps_ids), "comparacion")

    def _elegir(self, semestre: Semestre | None) -> Semestre:
        return elegir_semestre(self._repo.semestres(), semestre)

    def _armar(self, semestre: Semestre, eps_ids: tuple[str, ...], tipo: TipoAlcance) -> Panorama:
        disponibles = self._repo.semestres()
        base = base_disponible(semestre, disponibles)
        actuales = {i.eps.id: i for i in self._repo.indicadores(semestre)}
        previos = {i.eps.id: i for i in self._repo.indicadores(base)} if base else {}
        total = total_medellin(list(actuales.values()))
        total_base = total_medellin(list(previos.values())) if previos else None
        var_medellin = variacion(total.tasa, total_base.tasa if total_base else None)
        if tipo == "medellin":
            titulo = TITULO_MEDELLIN
            resumen = resumen_medellin(semestre, total.tasa, var_medellin)
        else:
            titulo = f"Comparación de {len(eps_ids)} EPS"
            elegidos = [actuales[e] for e in eps_ids]
            resumen = resumen_comparacion(semestre, total.tasa, elegidos)
        indicadores = (_indicador_medellin(total, var_medellin),) + tuple(
            indicador_eps(actuales[e], previos) for e in eps_ids
        )
        return Panorama(
            alcance=Alcance(tipo=tipo, eps=eps_ids),
            titulo=titulo,
            resumen=resumen,
            semestre=semestre.codigo,
            semestre_base=base.codigo if base else None,
            semestres_disponibles=opciones_semestre(disponibles),
            indicadores=indicadores,
            ranking=_ranking(actuales, previos, eps_ids),
            series=self._series(disponibles, actuales, eps_ids),
            motivos=self._series_motivos(semestre, total, actuales, eps_ids),
            riesgo=self._series_riesgo(semestre, total, actuales, eps_ids),
        )

    def _series(
        self, disponibles: Sequence[Semestre], actuales: Indicadores, eps_ids: tuple[str, ...]
    ) -> tuple[Serie, ...]:
        afiliados = {
            s.codigo: total_medellin(self._repo.indicadores(s)).afiliados for s in disponibles
        }
        meses = {e: self._repo.meses(e) for e in EPS_INCLUIDAS}
        puntos = meses_medellin(list(meses.values()), afiliados)
        medellin = Serie(SERIE_MEDELLIN, ETIQUETA_MEDELLIN, tuple(punto(p, t) for p, t in puntos))
        return (medellin,) + tuple(
            Serie(e, actuales[e].eps.nombre, tuple(punto(m.periodo, m.tasa) for m in meses[e]))
            for e in eps_ids
        )

    def _series_motivos(
        self,
        semestre: Semestre,
        total: TotalMedellin,
        actuales: Indicadores,
        eps_ids: tuple[str, ...],
    ) -> tuple[SerieMotivos, ...]:
        por_eps = {e: self._repo.motivos(e, semestre) for e in EPS_INCLUIDAS}
        incompleto = any(
            motivos_incompletos(por_eps[e], actuales[e].reclamos) for e in EPS_INCLUIDAS
        )
        medellin = SerieMotivos(
            SERIE_MEDELLIN,
            ETIQUETA_MEDELLIN,
            motivos_principales(sumar_motivos(list(por_eps.values())), total.reclamos),
            NOTA_MEDELLIN if incompleto else None,
        )
        return (medellin,) + tuple(
            SerieMotivos(
                e,
                actuales[e].eps.nombre,
                motivos_principales(por_eps[e], actuales[e].reclamos),
                None,
            )
            for e in eps_ids
        )

    def _series_riesgo(
        self,
        semestre: Semestre,
        total: TotalMedellin,
        actuales: Indicadores,
        eps_ids: tuple[str, ...],
    ) -> tuple[SerieRiesgo, ...]:
        por_eps = {e: self._repo.riesgo(e, semestre) for e in EPS_INCLUIDAS}
        incompleto = any(riesgo_incompleto(por_eps[e]) for e in EPS_INCLUIDAS)
        medellin = SerieRiesgo(
            SERIE_MEDELLIN,
            ETIQUETA_MEDELLIN,
            clasificaciones_riesgo(sumar_riesgo(list(por_eps.values())), total.reclamos),
            NOTA_MEDELLIN if incompleto else None,
        )
        return (medellin,) + tuple(
            SerieRiesgo(
                e,
                actuales[e].eps.nombre,
                clasificaciones_riesgo(por_eps[e], actuales[e].reclamos),
                NOTA_RIESGO_EPS if riesgo_incompleto(por_eps[e]) else None,
            )
            for e in eps_ids
        )

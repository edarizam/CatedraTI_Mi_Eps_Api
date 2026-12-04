"""Servicio de la ficha de una EPS: tendencia, motivos, riesgo y frase (spec 005)."""

from dataclasses import dataclass

from app.application.modelos_panorama import (
    Indicador,
    OpcionSemestre,
    Serie,
    SerieMotivos,
    SerieRiesgo,
)
from app.application.panorama import (
    NOTA_RIESGO_EPS,
    base_disponible,
    clasificaciones_riesgo,
    elegir_semestre,
    indicador_eps,
    motivos_principales,
    opciones_semestre,
    punto,
)
from app.application.puertos import EpsDesconocida, RepositorioDatos
from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.panorama import riesgo_incompleto
from app.domain.resumen import resumen_ficha


@dataclass(frozen=True)
class Ficha:
    eps_id: str
    nombre: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: tuple[OpcionSemestre, ...]
    indicador: Indicador
    serie: Serie
    motivos: SerieMotivos
    motivos_especificos: SerieMotivos
    riesgo: SerieRiesgo


class ServicioFicha:
    """Arma la ficha de una EPS; recibe el puerto de datos inyectado (RNF-1)."""

    def __init__(self, repositorio: RepositorioDatos) -> None:
        self._repo = repositorio

    def obtener(self, eps_id: str, semestre: Semestre | None = None) -> Ficha:
        if eps_id not in EPS_INCLUIDAS:  # primero la EPS y luego el semestre (RF-6)
            raise EpsDesconocida(eps_id)
        disponibles = self._repo.semestres()
        elegido = elegir_semestre(disponibles, semestre)
        base = base_disponible(elegido, disponibles)
        actual = next(i for i in self._repo.indicadores(elegido) if i.eps.id == eps_id)
        previos = {i.eps.id: i for i in self._repo.indicadores(base)} if base else {}
        nombre = actual.eps.nombre
        total = actual.reclamos
        generales = motivos_principales(self._repo.motivos(eps_id, elegido), total)
        especificos = motivos_principales(self._repo.motivos_especificos(eps_id, elegido), total)
        riesgo = self._repo.riesgo(eps_id, elegido)
        frase = resumen_ficha(
            elegido, nombre, total, [(m.etiqueta, m.porcentaje_texto) for m in generales[:2]]
        )
        return Ficha(
            eps_id=eps_id,
            nombre=nombre,
            resumen=frase,
            semestre=elegido.codigo,
            semestre_base=base.codigo if base else None,
            semestres_disponibles=opciones_semestre(disponibles),
            indicador=indicador_eps(actual, previos),
            serie=Serie(
                eps_id, nombre, tuple(punto(m.periodo, m.tasa) for m in self._repo.meses(eps_id))
            ),
            motivos=SerieMotivos(eps_id, nombre, generales, None),
            motivos_especificos=SerieMotivos(eps_id, nombre, especificos, None),
            riesgo=SerieRiesgo(
                eps_id,
                nombre,
                clasificaciones_riesgo(riesgo, total),
                NOTA_RIESGO_EPS if riesgo_incompleto(riesgo) else None,
            ),
        )

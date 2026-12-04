"""Adaptador de RepositorioDatos: lee data/processed una vez y lo sirve desde memoria."""

import logging
from pathlib import Path

from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.conteos import (
    ORDEN_CLASIFICACION,
    ConteoMotivo,
    ConteoMotivoEspecifico,
    ConteoRiesgo,
    MesEps,
    Motivo,
    MotivoEspecifico,
    semestre_de_periodo,
)
from app.domain.entidades import EPS_INCLUIDAS, Eps, IndicadorEps, Semestre
from app.domain.metadatos import Fuente, Metadatos
from app.infrastructure.datos.catalogo import (
    CLASIFICACIONES,
    ETIQUETAS_GENERALES,
    OTRO_MOTIVO,
    en_oracion,
)
from app.infrastructure.datos.coherencia import revisar_coherencia
from app.infrastructure.datos.esquemas import (
    FilaCatalogo,
    FilaMotivo,
    FilaMotivoEspecifico,
    FilaRiesgo,
)
from app.infrastructure.datos.lectura import Archivos, leer_archivos
from app.infrastructure.datos.validacion import revisar_valores

logger = logging.getLogger(__name__)


def publicable(archivo: str, fila: int, reclamos: int | None) -> int | None:
    """Un conteo de 1 a 4 se guarda como null y deja un aviso sin el valor (RF-15)."""
    if reclamos is not None and 1 <= reclamos <= 4:
        logger.warning(
            "%s, fila %d, campo 'reclamos': conteo de 1 a 4 guardado como null", archivo, fila
        )
        return None
    return reclamos


Clave = tuple[str, str]  # (eps_id, semestre)


def _orden(reclamos: int | None, codigo: str) -> tuple[bool, int, str]:
    # de más a menos reclamos, empate por código, null al final (RF-31)
    return (reclamos is None, -(reclamos or 0), codigo)


def _avisar_otro(avisados: set[str], archivo: str, codigo: str) -> None:
    if codigo not in avisados:  # un aviso por archivo y código (RF-34)
        avisados.add(codigo)
        logger.warning("%s: el código %s no tiene etiqueta; se usa 'Otro motivo'", archivo, codigo)


def construir_motivos(filas: list[FilaMotivo]) -> dict[Clave, tuple[ConteoMotivo, ...]]:
    grupos: dict[Clave, list[ConteoMotivo]] = {}
    avisados: set[str] = set()
    for i, f in enumerate(filas):
        etiqueta = ETIQUETAS_GENERALES.get(f.cod_motgen)
        if etiqueta is None:
            etiqueta = OTRO_MOTIVO
            _avisar_otro(avisados, "motivos.json", f.cod_motgen)
        motivo = Motivo(f.cod_motgen, etiqueta, f.motivo)
        conteo = ConteoMotivo(motivo, publicable("motivos.json", i, f.reclamos))
        grupos.setdefault((f.eps_id, f.semestre), []).append(conteo)
    return {
        clave: tuple(sorted(lista, key=lambda c: _orden(c.reclamos, c.motivo.codigo)))
        for clave, lista in grupos.items()
    }


def construir_especificos(
    filas: list[FilaMotivoEspecifico], catalogo: list[FilaCatalogo]
) -> dict[Clave, tuple[ConteoMotivoEspecifico, ...]]:
    textos = {c.cod_motesp: c.motivo_especifico for c in catalogo}
    grupos: dict[Clave, list[ConteoMotivoEspecifico]] = {}
    avisados: set[str] = set()
    for i, f in enumerate(filas):
        texto_catalogo = textos.get(f.cod_motesp)
        if texto_catalogo is None:
            etiqueta = OTRO_MOTIVO
            _avisar_otro(avisados, "motivos_especificos.json", f.cod_motesp)
        else:
            etiqueta = en_oracion(texto_catalogo)
        # el texto oficial sale de la fila; la etiqueta, del catálogo (RF-32, RF-33)
        motivo = MotivoEspecifico(f.cod_motesp, f.cod_motgen, etiqueta, f.motivo_especifico)
        reclamos = publicable("motivos_especificos.json", i, f.reclamos)
        grupos.setdefault((f.eps_id, f.semestre), []).append(
            ConteoMotivoEspecifico(motivo, reclamos)
        )
    return {
        clave: tuple(sorted(lista, key=lambda c: _orden(c.reclamos, c.motivo.codigo)))
        for clave, lista in grupos.items()
    }


def construir_riesgo(filas: list[FilaRiesgo]) -> dict[Clave, tuple[ConteoRiesgo, ...]]:
    grupos: dict[Clave, list[ConteoRiesgo]] = {}
    for i, f in enumerate(filas):
        conteo = ConteoRiesgo(
            CLASIFICACIONES[f.clasificacion], publicable("riesgo.json", i, f.reclamos)
        )
        grupos.setdefault((f.eps_id, f.semestre), []).append(conteo)
    return {
        clave: tuple(sorted(lista, key=lambda c: ORDEN_CLASIFICACION.index(c.clasificacion)))
        for clave, lista in grupos.items()
    }


class RepositorioJson:
    """Implementa RepositorioDatos con los siete archivos ya validados, en memoria."""

    def __init__(self, archivos: Archivos) -> None:
        codigos = sorted({f.semestre for f in archivos.eps_semestre})
        self._semestres = tuple(Semestre(codigo) for codigo in codigos)
        eps_de: dict[tuple[str, str], Eps] = {}
        reclamos_de: dict[tuple[str, str], int | None] = {}
        for i, f in enumerate(archivos.eps_semestre):
            eps_de[(f.semestre, f.eps_id)] = Eps(f.eps_id, f.eps_nombre, f.afiliados)
            reclamos_de[(f.semestre, f.eps_id)] = publicable("eps_semestre.json", i, f.reclamos)
        self._eps = {
            s.codigo: tuple(eps_de[(s.codigo, eps_id)] for eps_id in EPS_INCLUIDAS)
            for s in self._semestres
        }
        self._indicadores = {
            s.codigo: tuple(
                IndicadorEps(e, s, reclamos_de[(s.codigo, e.id)]) for e in self._eps[s.codigo]
            )
            for s in self._semestres
        }
        meses: dict[str, list[MesEps]] = {eps_id: [] for eps_id in EPS_INCLUIDAS}
        for i, f in enumerate(archivos.eps_mes):
            eps = eps_de[(semestre_de_periodo(f.periodo).codigo, f.eps_id)]
            reclamos = publicable("eps_mes.json", i, f.reclamos)
            meses[f.eps_id].append(MesEps(eps, f.periodo, reclamos))
        self._meses = {
            eps_id: tuple(sorted(lista, key=lambda m: m.periodo)) for eps_id, lista in meses.items()
        }
        meta = archivos.meta
        self._metadatos = Metadatos(
            territorio=meta.territorio,
            desde=meta.desde,
            hasta=meta.hasta,
            filas_leidas=meta.filas_leidas,
            afiliados_descargados=meta.afiliados_descargados,
            fuentes=tuple(Fuente(x.nombre, x.licencia) for x in meta.fuentes),
        )
        self._motivos = construir_motivos(archivos.motivos)
        self._especificos = construir_especificos(archivos.motivos_especificos, archivos.catalogo)
        self._riesgo = construir_riesgo(archivos.riesgo)

    @classmethod
    def cargar(cls, datos_dir: Path) -> "RepositorioJson":
        archivos = leer_archivos(datos_dir)
        revisar_valores(archivos)
        revisar_coherencia(archivos)
        return cls(archivos)

    def _revisar_semestre(self, semestre: Semestre) -> None:
        if semestre not in self._semestres:
            raise SemestreNoDisponible(semestre.codigo)

    def _revisar_eps(self, eps_id: str) -> None:
        if eps_id not in EPS_INCLUIDAS:
            raise EpsDesconocida(eps_id)

    def semestres(self) -> tuple[Semestre, ...]:
        return self._semestres

    def eps(self, semestre: Semestre) -> tuple[Eps, ...]:
        self._revisar_semestre(semestre)
        return self._eps[semestre.codigo]

    def indicadores(self, semestre: Semestre) -> tuple[IndicadorEps, ...]:
        self._revisar_semestre(semestre)
        return self._indicadores[semestre.codigo]

    def meses(self, eps_id: str) -> tuple[MesEps, ...]:
        self._revisar_eps(eps_id)
        return self._meses[eps_id]

    def motivos(self, eps_id: str, semestre: Semestre) -> tuple[ConteoMotivo, ...]:
        self._revisar_eps(eps_id)
        self._revisar_semestre(semestre)
        return self._motivos.get((eps_id, semestre.codigo), ())

    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]:
        self._revisar_eps(eps_id)
        self._revisar_semestre(semestre)
        return self._especificos.get((eps_id, semestre.codigo), ())

    def riesgo(self, eps_id: str, semestre: Semestre) -> tuple[ConteoRiesgo, ...]:
        self._revisar_eps(eps_id)
        self._revisar_semestre(semestre)
        return self._riesgo.get((eps_id, semestre.codigo), ())

    def metadatos(self) -> Metadatos:
        return self._metadatos

"""RepositorioDatos falso en memoria para probar el servicio del panorama (spec 004)."""

from dataclasses import dataclass, field

from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.conteos import ConteoMotivo, ConteoMotivoEspecifico, ConteoRiesgo, MesEps
from app.domain.entidades import EPS_INCLUIDAS, Eps, IndicadorEps, Semestre
from app.domain.metadatos import Fuente, Metadatos

NOMBRES = {
    "sura": "EPS Sura",
    "savia": "Savia Salud",
    "salud-total": "Salud Total",
    "nueva-eps": "Nueva EPS",
    "sanitas": "Sanitas",
    "coosalud": "Coosalud",
}
AFILIADOS = 100_000
RECLAMOS_SEMESTRE = 600
RECLAMOS_MES = 100


def periodos(codigo: str) -> list[str]:
    inicio = 1 if codigo.endswith("S1") else 7
    return [f"{codigo[:4]}-{mes:02d}" for mes in range(inicio, inicio + 6)]


def meta_por_defecto() -> Metadatos:
    fuentes = (Fuente("Supersalud", "CC BY 4.0"),)
    return Metadatos("Medellín (05001)", "2025-01", "2026-06", 1000, "2026-12-01", fuentes)


@dataclass
class RepositorioFalso:
    """Seis EPS con 100.000 afiliados, 600 reclamos por semestre y 100 por mes.

    reclamos[(semestre, eps_id)] cambia un total; meses_null lleva (periodo, eps_id) en None;
    motivos_de y riesgo_de van por (eps_id, semestre); lo que no está es una tupla vacía.
    especificos_de va por (eps_id, semestre); meta reemplaza los metadatos.
    """

    codigos: tuple[str, ...] = ("2025-S1", "2026-S1")
    reclamos: dict[tuple[str, str], int | None] = field(default_factory=dict)
    meses_null: set[tuple[str, str]] = field(default_factory=set)
    motivos_de: dict[tuple[str, str], tuple[ConteoMotivo, ...]] = field(default_factory=dict)
    riesgo_de: dict[tuple[str, str], tuple[ConteoRiesgo, ...]] = field(default_factory=dict)
    especificos_de: dict[tuple[str, str], tuple[ConteoMotivoEspecifico, ...]] = field(
        default_factory=dict
    )
    meta: Metadatos = field(default_factory=meta_por_defecto)

    def _revisar(self, semestre: Semestre) -> None:
        if semestre.codigo not in self.codigos:
            raise SemestreNoDisponible(semestre.codigo)

    def _eps(self, eps_id: str) -> Eps:
        if eps_id not in EPS_INCLUIDAS:
            raise EpsDesconocida(eps_id)
        return Eps(eps_id, NOMBRES[eps_id], AFILIADOS)

    def semestres(self) -> tuple[Semestre, ...]:
        return tuple(Semestre(c) for c in self.codigos)

    def eps(self, semestre: Semestre) -> tuple[Eps, ...]:
        self._revisar(semestre)
        return tuple(self._eps(e) for e in EPS_INCLUIDAS)

    def indicadores(self, semestre: Semestre) -> tuple[IndicadorEps, ...]:
        return tuple(
            IndicadorEps(e, semestre, self.reclamos.get((semestre.codigo, e.id), RECLAMOS_SEMESTRE))
            for e in self.eps(semestre)
        )

    def meses(self, eps_id: str) -> tuple[MesEps, ...]:
        eps = self._eps(eps_id)
        return tuple(
            MesEps(eps, p, None if (p, eps_id) in self.meses_null else RECLAMOS_MES)
            for c in self.codigos
            for p in periodos(c)
        )

    def motivos(self, eps_id: str, semestre: Semestre) -> tuple[ConteoMotivo, ...]:
        self._eps(eps_id)
        self._revisar(semestre)
        return self.motivos_de.get((eps_id, semestre.codigo), ())

    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]:
        self._eps(eps_id)
        self._revisar(semestre)
        return self.especificos_de.get((eps_id, semestre.codigo), ())

    def riesgo(self, eps_id: str, semestre: Semestre) -> tuple[ConteoRiesgo, ...]:
        self._eps(eps_id)
        self._revisar(semestre)
        return self.riesgo_de.get((eps_id, semestre.codigo), ())

    def metadatos(self) -> Metadatos:
        return self.meta

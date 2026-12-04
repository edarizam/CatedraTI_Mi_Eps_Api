"""Puertos de la capa de aplicación y sus errores de consulta."""

from typing import Protocol, runtime_checkable

from app.domain.conteos import ConteoMotivo, ConteoMotivoEspecifico, ConteoRiesgo, MesEps
from app.domain.entidades import Eps, IndicadorEps, Semestre
from app.domain.metadatos import Metadatos


class EpsDesconocida(LookupError):
    """La EPS pedida no es una de las seis. El id va en el atributo, no en el mensaje."""

    def __init__(self, eps_id: str) -> None:
        super().__init__("La EPS pedida no existe.")
        self.eps_id = eps_id


class SemestreNoDisponible(LookupError):
    """El semestre pedido no está en los datos. El código va en el atributo."""

    def __init__(self, semestre: str) -> None:
        super().__init__("El semestre pedido no está disponible.")
        self.semestre = semestre


@runtime_checkable
class RepositorioDatos(Protocol):
    """Datos ya traducidos al dominio. Lanza EpsDesconocida o SemestreNoDisponible."""

    def semestres(self) -> tuple[Semestre, ...]: ...

    def eps(self, semestre: Semestre) -> tuple[Eps, ...]: ...

    def indicadores(self, semestre: Semestre) -> tuple[IndicadorEps, ...]: ...

    def meses(self, eps_id: str) -> tuple[MesEps, ...]: ...

    def motivos(self, eps_id: str, semestre: Semestre) -> tuple[ConteoMotivo, ...]: ...

    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]: ...

    def riesgo(self, eps_id: str, semestre: Semestre) -> tuple[ConteoRiesgo, ...]: ...

    def metadatos(self) -> Metadatos: ...

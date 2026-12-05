"""Clasificación del riesgo de un reclamo y guía para reclamar (spec 006)."""

from dataclasses import dataclass, fields

from app.domain.conteos import Clasificacion, Motivo
from app.domain.errores import ErrorDominio


@dataclass(frozen=True)
class FuenteNormativa:
    nombre: str
    enlace: str


CIRCULAR_2023 = FuenteNormativa(
    "Circular Externa 2023151000000010-5 de 2023",
    (
        "https://normograma.supersalud.gov.co/compilacion/docs/"
        "circular_supersalud_20231510000000105_2023.htm"
    ),
)
CIRCULAR_2026 = FuenteNormativa(
    "Circular Externa 2026151000000007-5 de 2026",
    (
        "https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/"
        "CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf"
    ),
)
PASO_URGENCIAS = "Acudir primero a urgencias."
CANALES: tuple[str, ...] = ("Canales de atención de la EPS", "Supersalud")
SOPORTES: tuple[str, ...] = ("Número de radicado del reclamo ante la EPS",)
NOTA = (
    "Si hay riesgo para la vida o la integridad, acudir primero a urgencias, "
    "sin esperar el plazo del reclamo. "
    "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, "
    "24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. "
    "Los plazos se cuentan en horas corridas (incluye noches y fines de semana) "
    "desde que radicas el reclamo. "
    "Hay riesgo vital si la vida o la integridad de la persona afectada están en "
    "riesgo inminente; esto incluye que pueda perder un miembro u órgano sin atención "
    "inmediata, que tenga dolor extremo o que, sin el servicio que necesita en poco "
    "tiempo, su salud pueda empeorar rápido y poner en riesgo su integridad o incluso "
    "su vida. "
    "Sin riesgo vital, es priorizado si hay un riesgo para la integridad que no es "
    "inminente o si la persona afectada pertenece a una población vulnerable, por "
    "ejemplo, si es menor de edad, gestante, adulta mayor, tiene alguna discapacidad "
    "o una enfermedad de alto costo. "
    "En menores de edad, cuentan siempre como riesgo vital, entre otros, los "
    "trasplantados y quienes tienen enfermedades cardiovasculares, cáncer, "
    "enfermedades huérfanas, enfermedades respiratorias crónicas o VIH."
)
AVISO = (
    "La clasificación es una aproximación: la clasificación final la hace la EPS "
    "o Supersalud. Esta guía orienta y no es consejo médico ni asesoría legal."
)
# Plazo en horas -> cómo se nombra el nivel en la frase de RF-12.
_DESCRIPCION: dict[int, str] = {
    8: "de riesgo vital de un menor de edad",
    24: "de riesgo vital",
    48: "priorizado",
    72: "simple",
}


@dataclass(frozen=True)
class Situacion:
    riesgo_vital: bool = False
    menor_de_edad: bool = False
    gestante: bool = False
    adulto_mayor: bool = False
    discapacidad: bool = False
    alto_costo: bool = False

    def __post_init__(self) -> None:
        for campo in fields(self):
            if not isinstance(getattr(self, campo.name), bool):
                raise ErrorDominio("Cada dato de la situación debe ser sí o no.")


@dataclass(frozen=True)
class Riesgo:
    nivel: Clasificacion
    plazo_horas: int
    plazo_texto: str
    fuentes: tuple[FuenteNormativa, ...]


@dataclass(frozen=True)
class GuiaReclamo:
    nivel: Clasificacion
    plazo_horas: int
    plazo_texto: str
    motivo: str | None
    texto: str
    pasos: tuple[str, ...]
    canales: tuple[str, ...]
    soportes: tuple[str, ...]
    nota: str
    aviso: str
    fuentes: tuple[FuenteNormativa, ...]


def _situacion_valida(situacion: object) -> Situacion:
    if not isinstance(situacion, Situacion):
        raise ErrorDominio("La situación debe ser una situación del dominio.")
    return situacion


def _nivel_y_plazo(situacion: Situacion) -> tuple[Clasificacion, int]:
    """Primera fila de la tabla de riesgo que se cumple (RF-1 a RF-4)."""
    if situacion.riesgo_vital and situacion.menor_de_edad:
        return "vital", 8
    if situacion.riesgo_vital:
        return "vital", 24
    if (
        situacion.menor_de_edad
        or situacion.gestante
        or situacion.adulto_mayor
        or situacion.discapacidad
        or situacion.alto_costo
    ):
        return "priorizado", 48
    return "simple", 72


def clasificar_riesgo(situacion: Situacion) -> Riesgo:
    nivel, horas = _nivel_y_plazo(_situacion_valida(situacion))
    fuentes = (CIRCULAR_2023, CIRCULAR_2026) if horas == 8 else (CIRCULAR_2023,)
    return Riesgo(nivel, horas, f"{horas} horas", fuentes)


def guia_reclamo(motivo: Motivo | None, situacion: Situacion) -> GuiaReclamo:
    if motivo is not None and not isinstance(motivo, Motivo):
        raise ErrorDominio("El motivo debe ser un motivo general del dominio.")
    riesgo = clasificar_riesgo(situacion)
    texto = (
        f"El caso se aproxima a un reclamo {_DESCRIPCION[riesgo.plazo_horas]}: "
        f"para ese nivel, el plazo de la EPS para resolverlo es de {riesgo.plazo_texto}."
    )
    etiqueta = None if motivo is None else motivo.etiqueta
    if etiqueta is not None:
        texto = f"Motivo del reclamo: {etiqueta}. {texto}"
    pasos: tuple[str, ...] = (
        "Presentar el reclamo ante la EPS por sus canales de atención.",
        "Guardar el número de radicado que entregue la EPS.",
        f"Si la EPS no resuelve el reclamo en {riesgo.plazo_texto}, escalarlo ante Supersalud.",
    )
    if riesgo.nivel == "vital":
        pasos = (PASO_URGENCIAS, *pasos)
    return GuiaReclamo(
        nivel=riesgo.nivel,
        plazo_horas=riesgo.plazo_horas,
        plazo_texto=riesgo.plazo_texto,
        motivo=etiqueta,
        texto=texto,
        pasos=pasos,
        canales=CANALES,
        soportes=SOPORTES,
        nota=NOTA,
        aviso=AVISO,
        fuentes=(CIRCULAR_2023, CIRCULAR_2026),
    )

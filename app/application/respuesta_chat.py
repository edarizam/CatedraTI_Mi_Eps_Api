"""Arma la respuesta del chat: guía, fuentes, acción, sugerencias y respaldo (spec 007)."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.application.herramientas_chat import Ejecucion

GeneradoPor = Literal["ia", "respaldo"]
TipoAccion = Literal["ver-ficha", "comparar"]


@dataclass(frozen=True)
class FuenteRespuesta:
    herramienta: str
    semestre: str


@dataclass(frozen=True)
class AccionSugerida:
    tipo: TipoAccion
    eps: tuple[str, ...]
    texto: str


@dataclass(frozen=True)
class RespuestaChat:
    respuesta: str
    fuentes: tuple[FuenteRespuesta, ...]
    sugerencias: tuple[str, ...]
    accion: AccionSugerida | None
    generado_por: GeneradoPor


TEXTO_RESPALDO = (
    "Ahora no puedo responder tu pregunta. Puedes ver las cifras de Medellín y de cada EPS "
    "en el panel o intentar de nuevo más tarde. Si hay riesgo para la vida o la integridad, "
    "acude primero a urgencias."
)
PREGUNTA_TASA_ALTA = "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?"
PREGUNTA_MEDICAMENTO = "¿Qué hago si me niegan un medicamento?"
PREGUNTA_MOTIVOS_SAVIA = "¿En qué se concentran los reclamos de Savia Salud?"
PREGUNTA_COMPARA_SAVIA = "¿Cómo se compara Savia Salud con las demás EPS?"
GENERALES = (
    PREGUNTA_TASA_ALTA,
    PREGUNTA_MEDICAMENTO,
    PREGUNTA_MOTIVOS_SAVIA,
    PREGUNTA_COMPARA_SAVIA,
)
SUGERENCIAS_RESPALDO = GENERALES[:3]
MAXIMO_SUGERENCIAS = 3
BANCO: dict[str, tuple[str, str]] = {
    "panorama_medellin": (PREGUNTA_TASA_ALTA, "¿En qué se concentran los reclamos en Medellín?"),
    "comparar_eps": ("¿En qué se concentran los reclamos de <nombre>?", PREGUNTA_TASA_ALTA),
    "ficha_eps": (
        "¿Cómo se compara <nombre> con las demás EPS?",
        "¿En qué se concentran los reclamos de <nombre>?",
    ),
    "ranking": (
        "¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?",
        "¿En qué se concentran los reclamos en Medellín?",
    ),
    "motivos_eps": ("¿Cómo se compara <nombre> con las demás EPS?", PREGUNTA_MEDICAMENTO),
    "motivos_medellin": (PREGUNTA_TASA_ALTA, PREGUNTA_MEDICAMENTO),
    "guia_reclamo": ("¿Qué hago si la EPS no responde en el plazo?", PREGUNTA_TASA_ALTA),
}


def respaldo() -> RespuestaChat:
    return RespuestaChat(TEXTO_RESPALDO, (), SUGERENCIAS_RESPALDO, None, "respaldo")


def agregar_guia(texto: str, nota: str, aviso: str) -> str:
    limpio = texto.replace(nota, "").replace(aviso, "").strip()
    return "\n\n".join(parte for parte in (limpio, nota, aviso) if parte)


def armar_fuentes(exitosas: Sequence[Ejecucion]) -> tuple[FuenteRespuesta, ...]:
    fuentes: list[FuenteRespuesta] = []
    guia_vista = False
    for e in exitosas:
        if e.herramienta == "guia_reclamo":
            if guia_vista or e.guia is None:
                continue
            guia_vista = True
            fuentes.extend(FuenteRespuesta("guia_reclamo", f.nombre) for f in e.guia.fuentes)
            continue
        fuente = FuenteRespuesta(e.herramienta, e.semestre or "")
        if fuente not in fuentes:
            fuentes.append(fuente)
    return tuple(fuentes)


def unir_nombres(nombres: Sequence[str]) -> str:
    if len(nombres) == 1:
        return nombres[0]
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


def armar_accion(exitosas: Sequence[Ejecucion]) -> AccionSugerida | None:
    candidatas = [e for e in exitosas if e.herramienta in ("ficha_eps", "comparar_eps")]
    if not candidatas:
        return None
    e = candidatas[-1]
    if e.herramienta == "ficha_eps":
        return AccionSugerida("ver-ficha", e.eps, f"Ver la ficha de {e.nombres[0]}")
    if len(e.nombres) == 1:
        return AccionSugerida("comparar", e.eps, f"Ver {e.nombres[0]} en el panel")
    return AccionSugerida("comparar", e.eps, f"Comparar {unir_nombres(e.nombres)} en el panel")


def armar_sugerencias(exitosas: Sequence[Ejecucion], ultimo_mensaje: str) -> tuple[str, ...]:
    primeras: dict[str, Ejecucion] = {}
    for e in exitosas:
        primeras.setdefault(e.herramienta, e)

    candidatas: list[str] = []
    for herramienta, e in primeras.items():
        if herramienta == "motivos":
            clave = "motivos_eps" if e.eps else "motivos_medellin"
        else:
            clave = herramienta
        for pregunta in BANCO[clave]:
            if "<nombre>" in pregunta and e.nombres:
                pregunta = pregunta.replace("<nombre>", e.nombres[0])
            candidatas.append(pregunta)
    candidatas.extend(GENERALES)

    referencia = ultimo_mensaje.strip().lower()
    sugerencias: list[str] = []
    for candidata in candidatas:
        if candidata in sugerencias or candidata.strip().lower() == referencia:
            continue
        sugerencias.append(candidata)
        if len(sugerencias) == MAXIMO_SUGERENCIAS:
            break
    return tuple(sugerencias)


def armar_respuesta(
    texto_modelo: str, ejecuciones: Sequence[Ejecucion], ultimo_mensaje: str
) -> RespuestaChat:
    exitosas = [e for e in ejecuciones if e.exito]
    texto = texto_modelo.strip()
    guias = [e.guia for e in exitosas if e.guia is not None]
    if guias:
        texto = agregar_guia(texto, guias[0].nota, guias[0].aviso)
    return RespuestaChat(
        texto,
        armar_fuentes(exitosas),
        armar_sugerencias(exitosas, ultimo_mensaje),
        armar_accion(exitosas),
        "ia",
    )

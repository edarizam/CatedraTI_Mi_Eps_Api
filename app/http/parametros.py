"""Lectura de eps y semestre del panorama con mensajes en español (RF-6 a RF-11)."""

from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.errores import ErrorDominio
from app.http.esquemas import ErrorCampoDto

MENSAJE_EPS_VACIO = "Elige de 1 a 6 EPS."
MENSAJE_EPS_DESCONOCIDA = "Hay una EPS que no existe."
MENSAJE_EPS_REPETIDA = "Hay EPS repetidas."
MENSAJE_SEMESTRE = "El semestre debe tener la forma AAAA-S1 o AAAA-S2."
DETALLE_SEMESTRE_NO_DISPONIBLE = "El semestre pedido no está disponible."


def leer_semestre(texto: str | None) -> tuple[Semestre | None, list[ErrorCampoDto]]:
    """None si no vino; un error si no tiene la forma AAAA-S1 o AAAA-S2 (incluido "")."""
    if texto is None:
        return None, []
    try:
        return Semestre(texto), []
    except ErrorDominio:
        return None, [ErrorCampoDto(campo="query.semestre", mensaje=MENSAJE_SEMESTRE)]


def leer_eps(texto: str | None) -> tuple[tuple[str, ...], list[ErrorCampoDto]]:
    """Ids separados por coma, exactos y en el orden recibido; nunca repite el valor."""
    ids = tuple(texto.split(",")) if texto else ()
    if not ids or "" in ids:
        mensaje = MENSAJE_EPS_VACIO
    elif any(eps_id not in EPS_INCLUIDAS for eps_id in ids):
        mensaje = MENSAJE_EPS_DESCONOCIDA
    elif len(set(ids)) != len(ids):
        mensaje = MENSAJE_EPS_REPETIDA
    else:
        return ids, []
    return (), [ErrorCampoDto(campo="query.eps", mensaje=mensaje)]

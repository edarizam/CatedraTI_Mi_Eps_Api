"""Etiquetas cortas de los motivos y traducción de la clasificación de riesgo."""

from app.domain.conteos import Clasificacion

OTRO_MOTIVO = "Otro motivo"

ETIQUETAS_GENERALES: dict[str, str] = {
    "101": "Demora en servicios o entregas",
    "102": "Negación de servicios o medicamentos",
    "103": "Demora en autorizaciones",
    "201": "Demora en la atención médica",
    "202": "Trato del personal de salud",
    "301": "Instalaciones",
    "302": "Logística",
    "401": "Información recibida",
    "402": "Líneas de atención",
    "403": "Trato del personal administrativo",
    "404": "Trámites administrativos",
    "405": "Pago de incapacidades y licencias",
}

CLASIFICACIONES: dict[str, Clasificacion] = {
    "SIMPLE": "simple",
    "PRIORIZADO": "priorizado",
    "RIESGO VITAL": "vital",
}


def en_oracion(texto: str) -> str:
    minusculas = texto.lower()
    return minusculas[:1].upper() + minusculas[1:]

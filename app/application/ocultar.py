"""Oculta correos y secuencias largas de dígitos antes de enviar al modelo (spec 008)."""

import re

OCULTO = "[oculto]"
MINIMO_DIGITOS = 6
CORREO = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+")
SECUENCIA_DIGITOS = re.compile(r"[0-9](?:[ \xa0\u202f.,-]?[0-9])*")


def _reemplazar_digitos(coincidencia: re.Match[str]) -> str:
    texto = coincidencia.group(0)
    digitos = sum(1 for caracter in texto if "0" <= caracter <= "9")
    return OCULTO if digitos >= MINIMO_DIGITOS else texto


def ocultar_datos(texto: str) -> str:
    sin_correos = CORREO.sub(OCULTO, texto)
    return SECUENCIA_DIGITOS.sub(_reemplazar_digitos, sin_correos)

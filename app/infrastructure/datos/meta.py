import json
from pathlib import Path


class ErrorDatos(Exception):
    """meta.json no se pudo usar."""


def cargar_datos_hasta(datos_dir: Path) -> str:
    ruta = datos_dir / "meta.json"
    if not ruta.is_file():
        raise ErrorDatos(f"{ruta}: el archivo no existe")
    try:
        contenido = json.loads(ruta.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ErrorDatos(f"{ruta}: no es JSON válido") from error
    if not isinstance(contenido, dict) or contenido.get("hasta") is None:
        raise ErrorDatos(f"{ruta}: falta el campo 'hasta'")
    return str(contenido["hasta"])

import ast
from pathlib import Path

DOMINIO = Path(__file__).resolve().parents[2] / "app" / "domain"
PROHIBIDOS = (
    "fastapi",
    "starlette",
    "pydantic",
    "pydantic_settings",
    "langchain",
    "langchain_google_genai",
    "slowapi",
    "app.http",
    "app.application",
    "app.infrastructure",
    "app.config",
    "os",
    "pathlib",
    "json",
    "io",
)


def _modulos(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            modulos.add(nodo.module or "")
    return modulos


def _archivos() -> list[Path]:
    return sorted(DOMINIO.glob("*.py"))


def test_dominio_tiene_sus_modulos():
    nombres = [archivo.name for archivo in _archivos()]
    assert nombres == [
        "__init__.py",
        "conteos.py",
        "entidades.py",
        "errores.py",
        "formato.py",
        "guia.py",
        "metadatos.py",
        "panorama.py",
        "reglas.py",
        "resumen.py",
    ]


def test_dominio_no_importa_otras_capas():
    for archivo in _archivos():
        for modulo in _modulos(archivo):
            for p in PROHIBIDOS:
                assert not (modulo == p or modulo.startswith(p + ".")), (
                    f"{archivo.name} importa {modulo}"
                )


def test_dominio_no_abre_archivos():
    for archivo in _archivos():
        assert "open(" not in archivo.read_text(encoding="utf-8"), archivo.name


def test_dominio_no_usa_round():
    for archivo in _archivos():
        assert "round(" not in archivo.read_text(encoding="utf-8"), archivo.name


def test_guia_no_usa_fecha_ni_hora():
    modulos = _modulos(DOMINIO / "guia.py")
    assert not modulos & {"datetime", "time"}

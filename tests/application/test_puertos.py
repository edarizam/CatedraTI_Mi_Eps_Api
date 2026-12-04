import ast
from pathlib import Path

from app.application.puertos import EpsDesconocida, RepositorioDatos, SemestreNoDisponible
from app.domain.errores import ErrorDominio

APLICACION = Path(__file__).resolve().parents[2] / "app" / "application"
PROHIBIDOS = ("app.infrastructure", "app.http", "fastapi", "pydantic", "langchain")
SIN_COLUMNAS = ("cod_motgen", "cod_motesp", "eps_nombre", "RIESGO VITAL", "PRIORIZADO")


def _modulos(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            modulos.add(nodo.module or "")
    return modulos


def test_eps_desconocida_lleva_el_id():
    e = EpsDesconocida("epm")
    assert e.eps_id == "epm"
    assert isinstance(e, LookupError)
    assert not isinstance(e, ErrorDominio)
    assert "epm" not in str(e)
    assert str(e) == "La EPS pedida no existe."


def test_semestre_no_disponible_lleva_el_codigo():
    e = SemestreNoDisponible("2024-S1")
    assert e.semestre == "2024-S1"
    assert isinstance(e, LookupError)
    assert "2024-S1" not in str(e)
    assert str(e) == "El semestre pedido no está disponible."


class Falso:
    def semestres(self):
        return None

    def eps(self, semestre):
        return None

    def indicadores(self, semestre):
        return None

    def meses(self, eps_id):
        return None

    def motivos(self, eps_id, semestre):
        return None

    def motivos_especificos(self, eps_id, semestre):
        return None

    def riesgo(self, eps_id, semestre):
        return None

    def metadatos(self):
        return None


def test_puerto_reconoce_una_clase_que_lo_cumple():
    assert isinstance(Falso(), RepositorioDatos)
    assert not isinstance(object(), RepositorioDatos)


def test_aplicacion_no_importa_otras_capas():
    for archivo in sorted(APLICACION.glob("*.py")):
        for modulo in _modulos(archivo):
            for p in PROHIBIDOS:
                assert not (modulo == p or modulo.startswith(p + ".")), (
                    f"{archivo.name} importa {modulo}"
                )


def test_nadie_fuera_de_la_acl_conoce_columnas():
    carpetas = [Path(__file__).resolve().parents[2] / "app" / "domain", APLICACION]
    for carpeta in carpetas:
        for archivo in sorted(carpeta.glob("*.py")):
            texto = archivo.read_text(encoding="utf-8")
            for columna in SIN_COLUMNAS:
                assert columna not in texto, f"{archivo.name} contiene {columna}"

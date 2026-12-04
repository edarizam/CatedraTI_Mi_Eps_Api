import pytest
from fakes import RepositorioFalso

from app.application.metadatos import EpsIncluida, Periodo, armar_metadatos
from app.domain.metadatos import LIMITES, Fuente, Metadatos


def meta(
    desde="2025-01",
    hasta="2026-06",
    fecha="2026-12-01",
    fuentes=(Fuente("Supersalud", "CC BY 4.0"),),
) -> Metadatos:
    return Metadatos("Medellín (05001)", desde, hasta, 1000, fecha, fuentes)


def test_metadatos_base():
    m = armar_metadatos(RepositorioFalso())

    assert m.territorio == "Medellín (05001)"
    assert m.periodo == Periodo("2025-01", "2026-06", "Enero de 2025 a junio de 2026")
    assert [(o.codigo, o.etiqueta) for o in m.semestres] == [
        ("2026-S1", "Primer semestre de 2026"),
        ("2025-S1", "Primer semestre de 2025"),
    ]
    assert m.afiliados_descargados == "2026-12-01"
    assert m.afiliados_descargados_texto == "1 de diciembre de 2026"
    assert m.filas_leidas == 1000
    assert m.filas_leidas_texto == "1.000"
    assert m.fuentes == (Fuente("Supersalud", "CC BY 4.0"),)
    assert m.limites == LIMITES


def test_metadatos_eps_por_nombre():
    m = armar_metadatos(RepositorioFalso())

    assert [(e.eps_id, e.nombre) for e in m.eps] == [
        ("coosalud", "Coosalud"),
        ("sura", "EPS Sura"),
        ("nueva-eps", "Nueva EPS"),
        ("salud-total", "Salud Total"),
        ("sanitas", "Sanitas"),
        ("savia", "Savia Salud"),
    ]
    assert m.eps[0] == EpsIncluida("coosalud", "Coosalud", 100_000, "100.000")


@pytest.mark.parametrize("valor", ["diciembre", "20261201", "2026-13-01", "2026-02-30"])
def test_metadatos_fecha_respaldo(valor):
    m = armar_metadatos(RepositorioFalso(meta=meta(fecha=valor)))

    assert m.afiliados_descargados == valor
    assert m.afiliados_descargados_texto == valor


def test_metadatos_otro_periodo():
    m = armar_metadatos(RepositorioFalso(meta=meta(desde="2025-07", hasta="2025-12")))

    assert m.periodo.texto == "Julio de 2025 a diciembre de 2025"


def test_metadatos_fuentes_en_orden():
    m = armar_metadatos(RepositorioFalso(meta=meta(fuentes=(Fuente("B", "x"), Fuente("A", "y")))))

    assert m.fuentes == (Fuente("B", "x"), Fuente("A", "y"))

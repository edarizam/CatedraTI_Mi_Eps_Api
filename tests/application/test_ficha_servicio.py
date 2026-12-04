import pytest
from fakes import RepositorioFalso

from app.application.ficha import ServicioFicha
from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.conteos import (
    ConteoMotivo,
    ConteoMotivoEspecifico,
    ConteoRiesgo,
    Motivo,
    MotivoEspecifico,
)
from app.domain.entidades import Semestre
from app.domain.reglas import Variacion

S1 = Semestre("2026-S1")
M101 = Motivo("101", "Demora en servicios o entregas", "T101")
M102 = Motivo("102", "Negación de servicios o medicamentos", "T102")
M103 = Motivo("103", "Demora en autorizaciones", "T103")
NOTA_EPS = (
    "Algunas clasificaciones no tienen cifra publicada; "
    "los porcentajes son sobre el total de reclamos del semestre."
)
RES_SIN = "No hay motivos con cifra publicada de Savia Salud en el primer semestre de 2026."


def esp(codigo: str, reclamos: int | None) -> ConteoMotivoEspecifico:
    return ConteoMotivoEspecifico(
        MotivoEspecifico(codigo, codigo[:3], f"Específico {codigo}", "T"), reclamos
    )


def _t(c):
    return (
        c.clasificacion,
        c.etiqueta,
        c.reclamos,
        c.reclamos_texto,
        c.porcentaje,
        c.porcentaje_texto,
    )


def test_ficha_base():
    s = ServicioFicha(RepositorioFalso())
    f = s.obtener("savia")
    assert f.eps_id == "savia"
    assert f.nombre == "Savia Salud"
    assert f.semestre == "2026-S1"
    assert f.semestre_base == "2025-S1"
    assert [(o.codigo, o.etiqueta) for o in f.semestres_disponibles] == [
        ("2026-S1", "Primer semestre de 2026"),
        ("2025-S1", "Primer semestre de 2025"),
    ]
    i = f.indicador
    assert i.serie_id == "savia"
    assert i.etiqueta == "Savia Salud"
    assert i.valor == 60.0
    assert i.texto == "60,0"
    assert i.reclamos == 600
    assert i.reclamos_texto == "600"
    assert i.afiliados == 100_000
    assert i.afiliados_texto == "100.000"
    assert i.variacion == Variacion(0.0, "0,0 %", "estable")


def test_ficha_otra_eps():
    f = ServicioFicha(RepositorioFalso()).obtener("coosalud")
    assert f.nombre == "Coosalud"
    assert f.indicador.serie_id == "coosalud"
    assert f.serie.serie_id == "coosalud"
    assert f.riesgo.etiqueta == "Coosalud"


def test_ficha_sin_base():
    f = ServicioFicha(RepositorioFalso()).obtener("savia", Semestre("2025-S1"))
    assert f.semestre_base is None
    assert f.indicador.variacion is None


@pytest.mark.parametrize("eps", ["epm", "Savia", "savia "])
def test_ficha_eps_desconocida(eps):
    with pytest.raises(EpsDesconocida):
        ServicioFicha(RepositorioFalso()).obtener(eps)


def test_ficha_eps_antes_que_semestre():
    with pytest.raises(EpsDesconocida):
        ServicioFicha(RepositorioFalso()).obtener("epm", Semestre("2024-S1"))


def test_ficha_semestre_no_disponible():
    with pytest.raises(SemestreNoDisponible):
        ServicioFicha(RepositorioFalso()).obtener("savia", Semestre("2024-S1"))


def test_ficha_serie():
    f = ServicioFicha(RepositorioFalso()).obtener("savia")
    assert f.serie.etiqueta == "Savia Salud"
    assert len(f.serie.puntos) == 12
    p = f.serie.puntos[0]
    assert p.periodo == "2025-01"
    assert p.etiqueta == "ene 2025"
    assert p.semestre == "2025-S1"
    assert p.valor == 10.0
    assert p.texto == "10,0"
    assert f.serie.puntos[-1].etiqueta == "jun 2026"


def test_ficha_meses_none():
    repo = RepositorioFalso(meses_null={("2026-01", "savia"), ("2026-02", "savia")})
    f = ServicioFicha(repo).obtener("savia")
    por_periodo = {p.periodo: p for p in f.serie.puntos}
    assert por_periodo["2026-01"].valor is None
    assert por_periodo["2026-01"].texto == "sin dato"
    assert por_periodo["2026-02"].valor is None
    assert por_periodo["2026-02"].texto == "sin dato"
    assert por_periodo["2026-03"].valor == 10.0


def test_ficha_motivos_y_resumen():
    repo = RepositorioFalso(
        motivos_de={
            ("savia", "2026-S1"): (
                ConteoMotivo(M101, 300),
                ConteoMotivo(M102, 200),
                ConteoMotivo(M103, None),
            )
        }
    )
    f = ServicioFicha(repo).obtener("savia")
    assert [
        (m.codigo, m.reclamos, m.reclamos_texto, m.porcentaje, m.porcentaje_texto)
        for m in f.motivos.principales
    ] == [
        ("101", 300, "300", 50.0, "50,0 %"),
        ("102", 200, "200", 33.3, "33,3 %"),
    ]
    assert f.motivos.serie_id == "savia"
    assert f.motivos.nota is None
    assert f.resumen == (
        "En el primer semestre de 2026, el 50,0 % de los reclamos a Savia Salud fueron por "
        "demora en servicios o entregas y el 33,3 % por negación de servicios o medicamentos."
    )


def test_ficha_un_motivo():
    repo = RepositorioFalso(motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 300),)})
    f = ServicioFicha(repo).obtener("savia")
    assert f.resumen == (
        "En el primer semestre de 2026, el 50,0 % de los reclamos a Savia Salud fueron por "
        "demora en servicios o entregas."
    )


def test_ficha_sin_motivos():
    f = ServicioFicha(RepositorioFalso()).obtener("savia")
    assert f.motivos.principales == ()
    assert f.motivos_especificos.principales == ()
    assert f.resumen == RES_SIN


def test_ficha_total_none():
    repo = RepositorioFalso(
        reclamos={("2026-S1", "savia"): None},
        motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 300),)},
    )
    f = ServicioFicha(repo).obtener("savia")
    assert f.indicador.valor is None
    assert f.indicador.texto == "sin dato"
    assert f.indicador.reclamos is None
    assert f.indicador.reclamos_texto == "menos de 5"
    assert f.indicador.variacion is None
    m = f.motivos.principales[0]
    assert m.porcentaje is None
    assert m.porcentaje_texto == "sin dato"
    assert f.resumen == "No hay dato de Savia Salud en el primer semestre de 2026."


def test_ficha_total_none_sin_motivos():
    repo = RepositorioFalso(reclamos={("2026-S1", "savia"): None})
    f = ServicioFicha(repo).obtener("savia")
    assert f.resumen == "No hay dato de Savia Salud en el primer semestre de 2026."


def test_ficha_total_cero():
    repo = RepositorioFalso(
        reclamos={("2026-S1", "savia"): 0},
        motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 50),)},
    )
    f = ServicioFicha(repo).obtener("savia")
    assert f.indicador.valor == 0.0
    assert f.indicador.texto == "0,0"
    assert f.motivos.principales[0].porcentaje is None
    assert f.resumen == RES_SIN


def test_ficha_especificos():
    repo = RepositorioFalso(
        especificos_de={
            ("savia", "2026-S1"): (
                esp("10101", 120),
                esp("10103", 150),
                esp("10104", 150),
                esp("10201", None),
                esp("10202", 0),
            )
        }
    )
    f = ServicioFicha(repo).obtener("savia")
    assert [
        (m.codigo, m.etiqueta, m.reclamos, m.porcentaje, m.porcentaje_texto)
        for m in f.motivos_especificos.principales
    ] == [
        ("10103", "Específico 10103", 150, 25.0, "25,0 %"),
        ("10104", "Específico 10104", 150, 25.0, "25,0 %"),
        ("10101", "Específico 10101", 120, 20.0, "20,0 %"),
    ]
    assert f.motivos_especificos.serie_id == "savia"
    assert f.motivos_especificos.nota is None


def test_ficha_especificos_hasta_cinco():
    repo = RepositorioFalso(
        especificos_de={("savia", "2026-S1"): tuple(esp(f"1010{n}", n * 10) for n in range(1, 7))}
    )
    f = ServicioFicha(repo).obtener("savia")
    assert [m.codigo for m in f.motivos_especificos.principales] == [
        "10106",
        "10105",
        "10104",
        "10103",
        "10102",
    ]


def test_ficha_riesgo_incompleto():
    repo = RepositorioFalso(
        riesgo_de={
            ("savia", "2026-S1"): (ConteoRiesgo("simple", 400), ConteoRiesgo("priorizado", None))
        }
    )
    f = ServicioFicha(repo).obtener("savia")
    assert [_t(c) for c in f.riesgo.clasificaciones] == [
        ("simple", "Simple", 400, "400", 66.7, "66,7 %"),
        ("priorizado", "Priorizado", None, "menos de 5", None, "sin dato"),
    ]
    assert f.riesgo.nota == NOTA_EPS


def test_ficha_riesgo_solo_simple():
    repo = RepositorioFalso(riesgo_de={("savia", "2026-S1"): (ConteoRiesgo("simple", 300),)})
    f = ServicioFicha(repo).obtener("savia")
    assert [_t(c) for c in f.riesgo.clasificaciones] == [
        ("simple", "Simple", 300, "300", 50.0, "50,0 %")
    ]
    assert f.riesgo.nota == NOTA_EPS


def test_ficha_riesgo_completo():
    repo = RepositorioFalso(
        riesgo_de={
            ("savia", "2026-S1"): (
                ConteoRiesgo("simple", 300),
                ConteoRiesgo("priorizado", 200),
                ConteoRiesgo("vital", 100),
            )
        }
    )
    f = ServicioFicha(repo).obtener("savia")
    assert f.riesgo.nota is None
    assert [c.porcentaje for c in f.riesgo.clasificaciones] == [50.0, 33.3, 16.7]

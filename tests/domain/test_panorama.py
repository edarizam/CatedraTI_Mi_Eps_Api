import pytest

from app.domain.conteos import (
    ConteoMotivo,
    ConteoMotivoEspecifico,
    ConteoRiesgo,
    MesEps,
    Motivo,
    MotivoEspecifico,
)
from app.domain.entidades import EPS_INCLUIDAS, Eps, IndicadorEps, Semestre
from app.domain.errores import ErrorDominio
from app.domain.panorama import (
    etiqueta_mes,
    etiqueta_semestre,
    meses_medellin,
    motivos_incompletos,
    ordenar_ranking,
    porcentaje,
    principales,
    redondear_tasa,
    riesgo_incompleto,
    sumar_motivos,
    sumar_riesgo,
    total_medellin,
)

S1 = Semestre("2026-S1")
M101 = Motivo("101", "Demora en servicios o entregas", "T101")
M102 = Motivo("102", "Negación de servicios o medicamentos", "T102")


def ind(eps_id: str, nombre: str, reclamos: int | None) -> IndicadorEps:
    return IndicadorEps(Eps(eps_id, nombre, 100_000), S1, reclamos)


def test_total_medellin():
    indicadores = [ind(e, e, 600) for e in EPS_INCLUIDAS]
    total = total_medellin(indicadores)
    assert total.reclamos == 3600
    assert total.afiliados == 600_000
    assert total.tasa == pytest.approx(60.0)


def test_total_medellin_con_none():
    indicadores = [ind(e, e, 600) for e in EPS_INCLUIDAS if e != "savia"]
    indicadores.append(ind("savia", "savia", None))
    total = total_medellin(indicadores)
    assert total.reclamos is None
    assert total.afiliados == 600_000
    assert total.tasa is None


def test_meses_medellin():
    a = Eps("sura", "EPS Sura", 100_000)
    b = Eps("savia", "Savia Salud", 100_000)
    meses = [
        [MesEps(a, "2026-01", 100), MesEps(a, "2026-02", 100)],
        [MesEps(b, "2026-01", 100), MesEps(b, "2026-02", None)],
    ]
    assert meses_medellin(meses, {"2026-S1": 200_000}) == [
        ("2026-01", pytest.approx(10.0)),
        ("2026-02", None),
    ]


def test_redondear_tasa():
    assert redondear_tasa(440.876) == 440.9
    assert redondear_tasa(None) is None


@pytest.mark.parametrize(
    ("parte", "total", "esperado"),
    [(995, 1392, 71.5), (1, 3, 33.3), (None, 10, None), (5, None, None), (5, 0, None)],
)
def test_porcentaje(parte, total, esperado):
    assert porcentaje(parte, total) == esperado


def test_ranking_por_tasa():
    resultado = ordenar_ranking(
        [
            ind("sura", "EPS Sura", 100),
            ind("savia", "Savia Salud", 300),
            ind("coosalud", "Coosalud", None),
        ]
    )
    assert [(i.eps.id, p) for i, p in resultado] == [
        ("savia", 1),
        ("sura", 2),
        ("coosalud", None),
    ]


def test_ranking_empate_sin_mayusculas():
    resultado = ordenar_ranking([ind("savia", "B", 50), ind("sura", "aa", 50)])
    assert [(i.eps.id, p) for i, p in resultado] == [("sura", 1), ("savia", 2)]


def test_ranking_sin_tasa_por_nombre():
    resultado = ordenar_ranking(
        [ind("savia", "Savia Salud", None), ind("coosalud", "Coosalud", None)]
    )
    assert [(i.eps.id, p) for i, p in resultado] == [("coosalud", None), ("savia", None)]


def test_sumar_motivos():
    r = sumar_motivos(
        [
            (ConteoMotivo(M101, 300), ConteoMotivo(M102, None)),
            (ConteoMotivo(M101, 100), ConteoMotivo(M102, 50)),
            (),
        ]
    )
    assert {c.motivo.codigo: c.reclamos for c in r} == {"101": 400, "102": 50}


def test_principales():
    reclamos = {
        "101": 50,
        "102": 80,
        "103": 80,
        "104": None,
        "105": 0,
        "106": 20,
        "107": 10,
        "108": 30,
    }
    conteos = [ConteoMotivo(Motivo(c, c, "T"), r) for c, r in reclamos.items()]
    assert [c.motivo.codigo for c in principales(conteos)] == ["102", "103", "101", "108", "106"]


def test_principales_vacio():
    assert principales([ConteoMotivo(M101, 0), ConteoMotivo(M102, None)]) == ()


@pytest.mark.parametrize(
    ("conteos", "total", "esperado"),
    [
        ((ConteoMotivo(M101, 300),), 300, False),
        ((ConteoMotivo(M101, 300),), 600, True),
        ((ConteoMotivo(M101, None),), 0, True),
        ((), None, True),
        ((), 0, False),
    ],
)
def test_motivos_incompletos(conteos, total, esperado):
    assert motivos_incompletos(conteos, total) is esperado


def test_sumar_riesgo():
    r = sumar_riesgo(
        [
            (ConteoRiesgo("simple", 400), ConteoRiesgo("priorizado", None)),
            (
                ConteoRiesgo("simple", 300),
                ConteoRiesgo("priorizado", 200),
                ConteoRiesgo("vital", 100),
            ),
        ]
    )
    assert [(c.clasificacion, c.reclamos) for c in r] == [
        ("simple", 700),
        ("priorizado", 200),
        ("vital", 100),
    ]
    assert sumar_riesgo([(ConteoRiesgo("vital", None),)]) == ()


def test_riesgo_incompleto():
    tres = (
        ConteoRiesgo("simple", 10),
        ConteoRiesgo("priorizado", 10),
        ConteoRiesgo("vital", 10),
    )
    assert riesgo_incompleto(tres) is False
    assert riesgo_incompleto((ConteoRiesgo("simple", 10),)) is True
    assert (
        riesgo_incompleto(
            (
                ConteoRiesgo("simple", 10),
                ConteoRiesgo("priorizado", None),
                ConteoRiesgo("vital", 10),
            )
        )
        is True
    )
    assert riesgo_incompleto(()) is True


@pytest.mark.parametrize(
    ("periodo", "esperado"),
    [
        ("2025-01", "ene 2025"),
        ("2025-02", "feb 2025"),
        ("2025-03", "mar 2025"),
        ("2025-04", "abr 2025"),
        ("2025-05", "may 2025"),
        ("2025-06", "jun 2025"),
        ("2025-07", "jul 2025"),
        ("2025-08", "ago 2025"),
        ("2025-09", "sep 2025"),
        ("2025-10", "oct 2025"),
        ("2025-11", "nov 2025"),
        ("2026-12", "dic 2026"),
    ],
)
def test_etiqueta_mes(periodo, esperado):
    assert etiqueta_mes(periodo) == esperado


def test_etiqueta_mes_invalida():
    with pytest.raises(ErrorDominio):
        etiqueta_mes("2026-13")


def test_etiqueta_semestre():
    assert etiqueta_semestre(Semestre("2026-S1")) == "Primer semestre de 2026"
    assert etiqueta_semestre(Semestre("2025-S2")) == "Segundo semestre de 2025"


def esp(codigo: str, reclamos: int | None) -> ConteoMotivoEspecifico:
    return ConteoMotivoEspecifico(
        MotivoEspecifico(codigo, codigo[:3], f"Específico {codigo}", "T"), reclamos
    )


def test_principales_especificos():
    conteos = [
        esp("10101", 120),
        esp("10103", 150),
        esp("10104", 150),
        esp("10201", None),
        esp("10202", 0),
    ]
    assert [c.motivo.codigo for c in principales(conteos)] == ["10103", "10104", "10101"]


def test_principales_especificos_hasta_cinco():
    conteos = [esp(f"1010{n}", n * 10) for n in range(1, 7)]
    assert [c.motivo.codigo for c in principales(conteos)] == [
        "10106",
        "10105",
        "10104",
        "10103",
        "10102",
    ]

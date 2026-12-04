import pytest
from fakes import RepositorioFalso

from app.application.modelos_panorama import Alcance
from app.application.panorama import (
    ServicioPanorama,
    base_disponible,
    elegir_semestre,
    opciones_semestre,
)
from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.conteos import (
    ConteoMotivo,
    ConteoMotivoEspecifico,
    ConteoRiesgo,
    Motivo,
    MotivoEspecifico,
)
from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.reglas import Variacion

S1 = Semestre("2026-S1")
S1_25 = Semestre("2025-S1")
D = (Semestre("2025-S1"), Semestre("2026-S1"))


def esp(codigo: str, reclamos: int | None) -> ConteoMotivoEspecifico:
    return ConteoMotivoEspecifico(
        MotivoEspecifico(codigo, codigo[:3], f"Específico {codigo}", "T"), reclamos
    )


M101 = Motivo("101", "Demora en servicios o entregas", "T101")
M102 = Motivo("102", "Negación de servicios o medicamentos", "T102")
NOTA_MED = (
    "Las cifras de Medellín suman solo lo publicado por cada EPS; "
    "los porcentajes son sobre el total de reclamos del semestre."
)
NOTA_EPS = (
    "Algunas clasificaciones no tienen cifra publicada; "
    "los porcentajes son sobre el total de reclamos del semestre."
)


def test_medellin_ultimo_semestre():
    s = ServicioPanorama(RepositorioFalso())
    p = s.medellin()
    assert p.semestre == "2026-S1"
    assert p.semestre_base == "2025-S1"
    assert p.alcance == Alcance("medellin", ())
    assert p.titulo == "Todo Medellín"
    ids = ["medellin"]
    assert [x.serie_id for x in p.indicadores] == ids
    assert [x.serie_id for x in p.series] == ids
    assert [x.serie_id for x in p.motivos] == ids
    assert [x.serie_id for x in p.riesgo] == ids


def test_medellin_cifras():
    s = ServicioPanorama(RepositorioFalso())
    i = s.medellin().indicadores[0]
    assert i.etiqueta == "Medellín"
    assert i.valor == 60.0
    assert i.texto == "60,0"
    assert i.reclamos == 3600
    assert i.reclamos_texto == "3.600"
    assert i.afiliados == 600_000
    assert i.afiliados_texto == "600.000"
    assert i.variacion == Variacion(0.0, "0,0 %", "estable")


def test_medellin_resumen():
    s = ServicioPanorama(RepositorioFalso())
    assert s.medellin().resumen == (
        "En el primer semestre de 2026, las seis EPS juntas tuvieron 60,0 reclamos "
        "por cada 10.000 afiliados, igual que en el primer semestre de 2025."
    )


def test_semestres_disponibles():
    s = ServicioPanorama(RepositorioFalso())
    assert [(o.codigo, o.etiqueta) for o in s.medellin().semestres_disponibles] == [
        ("2026-S1", "Primer semestre de 2026"),
        ("2025-S1", "Primer semestre de 2025"),
    ]


def test_semestre_sin_base():
    s = ServicioPanorama(RepositorioFalso())
    p = s.medellin(S1_25)
    assert p.semestre_base is None
    assert p.indicadores[0].variacion is None
    assert all(r.variacion is None for r in p.ranking)
    assert p.resumen == (
        "En el primer semestre de 2025, las seis EPS juntas tuvieron 60,0 reclamos "
        "por cada 10.000 afiliados."
    )


def test_semestre_no_disponible():
    s = ServicioPanorama(RepositorioFalso())
    with pytest.raises(SemestreNoDisponible):
        s.medellin(Semestre("2024-S1"))
    with pytest.raises(SemestreNoDisponible):
        s.comparar(["savia"], Semestre("2024-S1"))


def test_comparar_orden_recibido():
    s = ServicioPanorama(RepositorioFalso())
    p = s.comparar(["sura", "savia"])
    assert p.alcance == Alcance("comparacion", ("sura", "savia"))
    assert p.titulo == "Comparación de 2 EPS"
    ids = ["medellin", "sura", "savia"]
    assert [x.serie_id for x in p.indicadores] == ids
    assert [x.serie_id for x in p.series] == ids
    assert [x.serie_id for x in p.motivos] == ids
    assert [x.serie_id for x in p.riesgo] == ids
    assert p.indicadores[2].etiqueta == "Savia Salud"
    assert {r.eps_id for r in p.ranking if r.elegida} == {"sura", "savia"}


def test_comparar_seis():
    s = ServicioPanorama(RepositorioFalso())
    p = s.comparar(list(EPS_INCLUIDAS))
    assert len(p.series) == 7
    assert p.titulo == "Comparación de 6 EPS"


def test_comparar_eps_desconocida():
    s = ServicioPanorama(RepositorioFalso())
    with pytest.raises(EpsDesconocida):
        s.comparar(["epm"])


def test_ranking_seis_y_empate():
    s = ServicioPanorama(RepositorioFalso())
    p = s.medellin()
    assert [(r.eps_id, r.posicion) for r in p.ranking] == [
        ("coosalud", 1),
        ("sura", 2),
        ("nueva-eps", 3),
        ("salud-total", 4),
        ("sanitas", 5),
        ("savia", 6),
    ]
    assert not any(r.elegida for r in p.ranking)


def test_series_meses():
    s = ServicioPanorama(RepositorioFalso())
    serie = s.medellin().series[0]
    assert len(serie.puntos) == 12
    primero = serie.puntos[0]
    assert primero.periodo == "2025-01"
    assert primero.etiqueta == "ene 2025"
    assert primero.semestre == "2025-S1"
    assert primero.valor == 10.0
    assert primero.texto == "10,0"
    assert serie.puntos[-1].etiqueta == "jun 2026"


def test_medellin_none_si_una_eps_none():
    s = ServicioPanorama(RepositorioFalso(reclamos={("2026-S1", "savia"): None}))
    p = s.medellin()
    i = p.indicadores[0]
    assert i.valor is None
    assert i.texto == "sin dato"
    assert i.reclamos is None
    assert i.reclamos_texto == "sin dato"
    assert i.variacion is None
    assert p.resumen == "No hay dato de las seis EPS juntas en el primer semestre de 2026."
    ultimo = p.ranking[-1]
    assert ultimo.eps_id == "savia"
    assert ultimo.posicion is None
    assert ultimo.texto == "sin dato"
    assert ultimo.variacion is None


def test_eps_none_en_comparacion():
    s = ServicioPanorama(RepositorioFalso(reclamos={("2026-S1", "savia"): None}))
    p = s.comparar(["savia"])
    assert p.indicadores[1].reclamos_texto == "menos de 5"
    assert p.resumen == "No hay dato de Savia Salud en el primer semestre de 2026."


def test_tasa_medellin_cero():
    repo = RepositorioFalso(
        reclamos={("2026-S1", e): 0 for e in EPS_INCLUIDAS},
        motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 50),)},
    )
    p = ServicioPanorama(repo).comparar(["savia"])
    assert p.resumen == (
        "Savia Salud tuvo 0,0 reclamos por cada 10.000 afiliados en el primer semestre de 2026."
    )
    m = p.motivos[1].principales[0]
    assert m.porcentaje is None
    assert m.porcentaje_texto == "sin dato"


def test_dos_meses_none():
    repo = RepositorioFalso(meses_null={("2026-01", "savia"), ("2026-02", "savia")})
    p = ServicioPanorama(repo).comparar(["savia"])
    for serie in (p.series[1], p.series[0]):
        por_periodo = {pt.periodo: pt for pt in serie.puntos}
        for periodo in ("2026-01", "2026-02"):
            assert por_periodo[periodo].valor is None
            assert por_periodo[periodo].texto == "sin dato"
        assert por_periodo["2026-03"].valor == 10.0


def test_ranking_por_tasa_y_variacion():
    s = ServicioPanorama(RepositorioFalso(reclamos={("2026-S1", "sura"): 900}))
    r = s.medellin().ranking[0]
    assert r.eps_id == "sura"
    assert r.posicion == 1
    assert r.valor == 90.0
    assert r.texto == "90,0"
    assert r.variacion == Variacion(50.0, "+50,0 %", "sube")


def test_motivos_medellin_suma_conocidos():
    repo = RepositorioFalso(
        motivos_de={
            ("savia", "2026-S1"): (ConteoMotivo(M101, 300), ConteoMotivo(M102, None)),
            ("sura", "2026-S1"): (ConteoMotivo(M101, 100), ConteoMotivo(M102, 50)),
        }
    )
    p = ServicioPanorama(repo).comparar(["savia"])
    assert [
        (m.codigo, m.reclamos, m.reclamos_texto, m.porcentaje, m.porcentaje_texto)
        for m in p.motivos[0].principales
    ] == [("101", 400, "400", 11.1, "11,1 %"), ("102", 50, "50", 1.4, "1,4 %")]
    assert p.motivos[0].nota == NOTA_MED
    assert [(m.codigo, m.porcentaje) for m in p.motivos[1].principales] == [("101", 50.0)]
    assert p.motivos[1].nota is None


def test_motivos_sin_nota_si_completos():
    repo = RepositorioFalso(
        motivos_de={(e, "2026-S1"): (ConteoMotivo(M101, 600),) for e in EPS_INCLUIDAS}
    )
    p = ServicioPanorama(repo).medellin()
    assert p.motivos[0].nota is None
    principal = p.motivos[0].principales
    assert len(principal) == 1
    m = principal[0]
    assert (m.codigo, m.reclamos, m.porcentaje, m.porcentaje_texto) == (
        "101",
        3600,
        100.0,
        "100,0 %",
    )


def test_motivos_vacios():
    p = ServicioPanorama(RepositorioFalso()).medellin()
    assert p.motivos[0].principales == ()
    assert p.motivos[0].nota == NOTA_MED


def _t(c):
    return (
        c.clasificacion,
        c.etiqueta,
        c.reclamos,
        c.reclamos_texto,
        c.porcentaje,
        c.porcentaje_texto,
    )


def test_riesgo():
    repo = RepositorioFalso(
        riesgo_de={
            ("savia", "2026-S1"): (ConteoRiesgo("simple", 400), ConteoRiesgo("priorizado", None)),
            ("sura", "2026-S1"): (
                ConteoRiesgo("simple", 300),
                ConteoRiesgo("priorizado", 200),
                ConteoRiesgo("vital", 100),
            ),
        }
    )
    p = ServicioPanorama(repo).comparar(["savia", "sura"])
    assert [_t(c) for c in p.riesgo[0].clasificaciones] == [
        ("simple", "Simple", 700, "700", 19.4, "19,4 %"),
        ("priorizado", "Priorizado", 200, "200", 5.6, "5,6 %"),
        ("vital", "Vital", 100, "100", 2.8, "2,8 %"),
    ]
    assert p.riesgo[0].nota == NOTA_MED
    assert [_t(c) for c in p.riesgo[1].clasificaciones] == [
        ("simple", "Simple", 400, "400", 66.7, "66,7 %"),
        ("priorizado", "Priorizado", None, "menos de 5", None, "sin dato"),
    ]
    assert p.riesgo[1].nota == NOTA_EPS
    assert [_t(c) for c in p.riesgo[2].clasificaciones] == [
        ("simple", "Simple", 300, "300", 50.0, "50,0 %"),
        ("priorizado", "Priorizado", 200, "200", 33.3, "33,3 %"),
        ("vital", "Vital", 100, "100", 16.7, "16,7 %"),
    ]
    assert p.riesgo[2].nota is None


def test_riesgo_ausente_no_aparece():
    repo = RepositorioFalso(riesgo_de={("savia", "2026-S1"): (ConteoRiesgo("simple", 400),)})
    p = ServicioPanorama(repo).comparar(["savia"])
    assert [c.clasificacion for c in p.riesgo[1].clasificaciones] == ["simple"]
    assert p.riesgo[1].nota == NOTA_EPS


def test_elegir_semestre():
    assert elegir_semestre(D, None) == Semestre("2026-S1")
    assert elegir_semestre(D, Semestre("2025-S1")) == Semestre("2025-S1")
    with pytest.raises(SemestreNoDisponible):
        elegir_semestre(D, Semestre("2024-S1"))


def test_base_disponible():
    assert base_disponible(Semestre("2026-S1"), D) == Semestre("2025-S1")
    assert base_disponible(Semestre("2025-S1"), D) is None


def test_opciones_semestre():
    assert [(o.codigo, o.etiqueta) for o in opciones_semestre(D)] == [
        ("2026-S1", "Primer semestre de 2026"),
        ("2025-S1", "Primer semestre de 2025"),
    ]


def test_falso_especificos():
    assert RepositorioFalso().motivos_especificos("savia", S1) == ()
    r = RepositorioFalso(especificos_de={("savia", "2026-S1"): (esp("10101", 120),)})
    assert r.motivos_especificos("savia", S1) == (esp("10101", 120),)
    with pytest.raises(EpsDesconocida):
        RepositorioFalso().motivos_especificos("epm", S1)


def test_falso_meta():
    assert RepositorioFalso().metadatos().afiliados_descargados == "2026-12-01"

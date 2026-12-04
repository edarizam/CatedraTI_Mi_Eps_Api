"""Pruebas de ejecución de las herramientas contra los servicios (spec 007, T3)."""

import json
from dataclasses import asdict

import pytest
from fakes import NOMBRES, RepositorioFalso

from app.application.ficha import ServicioFicha
from app.application.herramientas_chat import (
    ERROR_COMPARAR,
    ERROR_EPS,
    ERROR_SEMESTRE,
    ERROR_SEMESTRE_NO_DISPONIBLE,
    ERROR_SITUACION,
    Ejecucion,
    HerramientaInexistente,
    HerramientasChat,
)
from app.application.panorama import ServicioPanorama
from app.domain.guia import Situacion, guia_reclamo

CLAVES_SIN_SERIE = ("series", "serie", "semestres_disponibles")


@pytest.fixture
def repo():
    return RepositorioFalso()


@pytest.fixture
def h(repo):
    return HerramientasChat(ServicioPanorama(repo), ServicioFicha(repo))


def normal(x):
    return json.loads(json.dumps(x, ensure_ascii=False))


def esperado(obj):
    return normal({k: v for k, v in asdict(obj).items() if k not in CLAVES_SIN_SERIE})


def test_panorama_medellin(h, repo):
    e = h.ejecutar("panorama_medellin", {})
    assert e.exito
    assert e.semestre == "2026-S1"
    assert json.loads(e.contenido) == esperado(ServicioPanorama(repo).medellin())
    assert "series" not in json.loads(e.contenido)


def test_panorama_con_semestre(h):
    e = h.ejecutar("panorama_medellin", {"semestre": "2025-S1"})
    assert e.semestre == "2025-S1"


def test_comparar_eps(h, repo):
    e = h.ejecutar("comparar_eps", {"eps": ["sura", "savia"]})
    assert e.exito
    assert json.loads(e.contenido) == esperado(ServicioPanorama(repo).comparar(("sura", "savia")))
    assert e.eps == ("sura", "savia")
    assert e.nombres == ("EPS Sura", "Savia Salud")


def test_ficha_eps(h, repo):
    e = h.ejecutar("ficha_eps", {"eps": "savia"})
    assert e.exito
    assert json.loads(e.contenido) == esperado(ServicioFicha(repo).obtener("savia"))
    assert "serie" not in json.loads(e.contenido)
    assert e.eps == ("savia",)
    assert e.nombres == ("Savia Salud",)


def test_ranking(h, repo):
    e = h.ejecutar("ranking", {})
    assert e.exito
    assert json.loads(e.contenido) == {
        "semestre": "2026-S1",
        "ranking": normal([asdict(x) for x in ServicioPanorama(repo).medellin().ranking]),
    }


def test_motivos_de_una_eps(h, repo):
    e = h.ejecutar("motivos", {"eps": "savia"})
    assert e.exito
    contenido = json.loads(e.contenido)
    assert set(contenido) == {"semestre", "eps_id", "nombre", "motivos", "motivos_especificos"}
    ficha = ServicioFicha(repo).obtener("savia")
    assert contenido["motivos"] == normal(asdict(ficha.motivos))
    assert e.eps == ("savia",)


def test_motivos_de_medellin(h, repo):
    e = h.ejecutar("motivos", {})
    assert e.exito
    assert json.loads(e.contenido) == {
        "semestre": "2026-S1",
        "motivos": normal(asdict(ServicioPanorama(repo).medellin().motivos[0])),
    }
    assert e.eps == ()


def test_guia_ignora_motivo(h):
    e = h.ejecutar("guia_reclamo", {"gestante": True, "motivo": "102"})
    assert e.exito
    assert e.guia == guia_reclamo(None, Situacion(gestante=True))
    assert e.guia.nivel == "priorizado"
    assert e.guia.plazo_horas == 48
    assert json.loads(e.contenido) == normal(asdict(e.guia))
    assert e.semestre is None


def test_guia_sin_datos(h):
    e = h.ejecutar("guia_reclamo", {})
    assert e.guia.nivel == "simple"
    assert e.guia.plazo_horas == 72


@pytest.mark.parametrize(
    ("nombre", "argumentos", "texto"),
    [
        ("ficha_eps", {}, ERROR_EPS),
        ("ficha_eps", {"eps": ["savia"]}, ERROR_EPS),
        ("motivos", {"eps": "otra"}, ERROR_EPS),
        ("comparar_eps", {"eps": "savia"}, ERROR_COMPARAR),
        ("comparar_eps", {"eps": ["sura", "sura"]}, ERROR_COMPARAR),
        ("ranking", {"semestre": "2026"}, ERROR_SEMESTRE),
        ("ranking", {"semestre": ""}, ERROR_SEMESTRE),
        ("ranking", {"semestre": "2024-S1"}, ERROR_SEMESTRE_NO_DISPONIBLE),
        ("ficha_eps", {"eps": "otra", "semestre": "2026"}, ERROR_EPS),
        ("guia_reclamo", {"gestante": "sí"}, ERROR_SITUACION),
        ("guia_reclamo", {"riesgo_vital": 1}, ERROR_SITUACION),
    ],
)
def test_errores(h, nombre, argumentos, texto):
    assert h.ejecutar(nombre, argumentos) == Ejecucion(nombre, False, texto)


def test_semestre_null_es_omitido(h):
    e = h.ejecutar("ranking", {"semestre": None})
    assert e.exito
    assert e.semestre == "2026-S1"


def test_comparar_repetidas_no_llama_al_servicio(repo):
    class PanoramaEspia(ServicioPanorama):
        def __init__(self, repositorio):
            super().__init__(repositorio)
            self.veces = 0

        def comparar(self, eps_ids, semestre=None):
            self.veces += 1
            return super().comparar(eps_ids, semestre)

    espia = PanoramaEspia(repo)
    h = HerramientasChat(espia, ServicioFicha(repo))
    h.ejecutar("comparar_eps", {"eps": ["sura", "sura"]})
    assert espia.veces == 0


def test_herramienta_inexistente(h):
    with pytest.raises(HerramientaInexistente) as error:
        h.ejecutar("borrar_todo", {})
    assert "borrar_todo" not in str(error.value)


def test_nombres(h):
    assert h.nombres(("savia", "sura")) == ("Savia Salud", "EPS Sura")
    assert h.nombres(("savia", "sura")) == (NOMBRES["savia"], NOMBRES["sura"])

"""Pruebas de la respuesta del chat: guía, fuentes, acción, sugerencias y respaldo (T4)."""

import pytest

from app.application.herramientas_chat import Ejecucion
from app.application.respuesta_chat import (
    GENERALES,
    TEXTO_RESPALDO,
    AccionSugerida,
    FuenteRespuesta,
    RespuestaChat,
    agregar_guia,
    armar_accion,
    armar_fuentes,
    armar_respuesta,
    armar_sugerencias,
    respaldo,
)
from app.domain.guia import Situacion, guia_reclamo


def ej(h, semestre="2026-S1", eps=(), nombres=(), guia=None):
    return Ejecucion(h, True, "{}", semestre, eps, nombres, guia)


GUIA = guia_reclamo(None, Situacion())
N = GUIA.nota
A = GUIA.aviso
C23 = "Circular Externa 2023151000000010-5 de 2023"
C26 = "Circular Externa 2026151000000007-5 de 2026 (reseña de ConsultorSalud)"
G1, G2, G3, G4 = GENERALES[0], GENERALES[1], GENERALES[2], GENERALES[3]

FICHA_SAVIA = ej("ficha_eps", eps=("savia",), nombres=("Savia Salud",))
COMPARAR_SURA_SAVIA = ej("comparar_eps", eps=("sura", "savia"), nombres=("EPS Sura", "Savia Salud"))


def test_respaldo():
    assert respaldo() == RespuestaChat(
        TEXTO_RESPALDO,
        (),
        (
            "¿Qué EPS tiene la tasa de reclamos más alta en Medellín?",
            "¿Qué hago si me niegan un medicamento?",
            "¿En qué se concentran los reclamos de Savia Salud?",
        ),
        None,
        "respaldo",
    )
    assert TEXTO_RESPALDO == (
        "Ahora no puedo responder tu pregunta. Puedes ver las cifras de Medellín y de cada EPS "
        "en el panel o intentar de nuevo más tarde. Si hay riesgo para la vida o la integridad, "
        "acude primero a urgencias."
    )


def test_agregar_guia():
    assert agregar_guia("Hola", N, A) == f"Hola\n\n{N}\n\n{A}"
    assert agregar_guia(f"Hola {N}", N, A) == f"Hola\n\n{N}\n\n{A}"
    assert agregar_guia(f"{N}\n\n{A}", N, A) == f"{N}\n\n{A}"
    for texto in ("Hola", f"Hola {N}", f"{N}\n\n{A}"):
        resultado = agregar_guia(texto, N, A)
        assert resultado.count(N) == 1
        assert resultado.count(A) == 1


def test_fuentes_sin_repetir():
    assert armar_fuentes([ej("ranking"), ej("ranking")]) == (FuenteRespuesta("ranking", "2026-S1"),)
    assert armar_fuentes([]) == ()


def test_fuentes_con_guia_en_su_posicion():
    exitosas = [
        ej("ranking"),
        ej("guia_reclamo", semestre=None, guia=GUIA),
        ej("ficha_eps", eps=("savia",), nombres=("Savia Salud",)),
    ]
    assert armar_fuentes(exitosas) == (
        FuenteRespuesta("ranking", "2026-S1"),
        FuenteRespuesta("guia_reclamo", C23),
        FuenteRespuesta("guia_reclamo", C26),
        FuenteRespuesta("ficha_eps", "2026-S1"),
    )


def test_guia_dos_veces_una_sola_vez():
    exitosas = [
        ej("guia_reclamo", semestre=None, guia=GUIA),
        ej("guia_reclamo", semestre=None, guia=GUIA),
    ]
    assert armar_fuentes(exitosas) == (
        FuenteRespuesta("guia_reclamo", C23),
        FuenteRespuesta("guia_reclamo", C26),
    )


def test_accion():
    assert armar_accion([]) is None
    assert armar_accion([ej("ranking")]) is None
    assert armar_accion([FICHA_SAVIA]) == AccionSugerida(
        "ver-ficha", ("savia",), "Ver la ficha de Savia Salud"
    )
    assert armar_accion([FICHA_SAVIA, COMPARAR_SURA_SAVIA]) == AccionSugerida(
        "comparar", ("sura", "savia"), "Comparar EPS Sura y Savia Salud en el panel"
    )
    assert armar_accion([COMPARAR_SURA_SAVIA, FICHA_SAVIA]) == AccionSugerida(
        "ver-ficha", ("savia",), "Ver la ficha de Savia Salud"
    )
    tres = ej(
        "comparar_eps",
        eps=("sura", "savia", "sanitas"),
        nombres=("EPS Sura", "Savia Salud", "Sanitas"),
    )
    assert armar_accion([tres]) == AccionSugerida(
        "comparar",
        ("sura", "savia", "sanitas"),
        "Comparar EPS Sura, Savia Salud y Sanitas en el panel",
    )
    una = ej("comparar_eps", eps=("savia",), nombres=("Savia Salud",))
    assert armar_accion([una]) == AccionSugerida(
        "comparar", ("savia",), "Ver Savia Salud en el panel"
    )


SUGERENCIAS = [
    pytest.param([], "Hola", (G1, G2, G3), id="sin-herramientas"),
    pytest.param(
        [],
        " ¿qué hago si me niegan un medicamento? ",
        (G1, G3, G4),
        id="sin-herramientas-repetida",
    ),
    pytest.param(
        [ej("ranking")],
        "Hola",
        (
            "¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?",
            "¿En qué se concentran los reclamos en Medellín?",
            G1,
        ),
        id="ranking",
    ),
    pytest.param(
        [FICHA_SAVIA, ej("guia_reclamo", semestre=None, guia=GUIA)],
        "Hola",
        (
            "¿Cómo se compara Savia Salud con las demás EPS?",
            "¿En qué se concentran los reclamos de Savia Salud?",
            "¿Qué hago si la EPS no responde en el plazo?",
        ),
        id="ficha-y-guia",
    ),
    pytest.param(
        [ej("panorama_medellin"), ej("ranking")],
        "Hola",
        (
            G1,
            "¿En qué se concentran los reclamos en Medellín?",
            "¿Cómo cambió la tasa de reclamos de Medellín frente al año anterior?",
        ),
        id="panorama-y-ranking",
    ),
    pytest.param(
        [ej("motivos", eps=("savia",), nombres=("Savia Salud",))],
        "Hola",
        ("¿Cómo se compara Savia Salud con las demás EPS?", G2, G1),
        id="motivos-con-eps",
    ),
    pytest.param([ej("motivos")], "Hola", (G1, G2, G3), id="motivos-medellin"),
    pytest.param(
        [COMPARAR_SURA_SAVIA],
        "Hola",
        ("¿En qué se concentran los reclamos de EPS Sura?", G1, G2),
        id="comparar",
    ),
    pytest.param(
        [FICHA_SAVIA, ej("ficha_eps", eps=("sura",), nombres=("EPS Sura",))],
        "Hola",
        (
            "¿Cómo se compara Savia Salud con las demás EPS?",
            "¿En qué se concentran los reclamos de Savia Salud?",
            G1,
        ),
        id="dos-fichas-solo-la-primera",
    ),
]


@pytest.mark.parametrize(("exitosas", "ultimo", "esperadas"), SUGERENCIAS)
def test_sugerencias(exitosas, ultimo, esperadas):
    assert armar_sugerencias(exitosas, ultimo) == esperadas


def test_armar_respuesta_sin_herramientas():
    assert armar_respuesta("  Texto  ", [], "Hola") == RespuestaChat(
        "Texto", (), (G1, G2, G3), None, "ia"
    )


def test_armar_respuesta_con_guia():
    resultado = armar_respuesta(
        "Reclama así.", [ej("guia_reclamo", semestre=None, guia=GUIA)], "Hola"
    )
    assert resultado.respuesta == f"Reclama así.\n\n{N}\n\n{A}"


def test_armar_respuesta_solo_nota_y_aviso():
    resultado = armar_respuesta(f"{N} {A}", [ej("guia_reclamo", semestre=None, guia=GUIA)], "Hola")
    assert resultado.respuesta == f"{N}\n\n{A}"
    assert resultado.generado_por == "ia"


def test_armar_respuesta_ignora_fallidas():
    resultado = armar_respuesta("Texto", [Ejecucion("ficha_eps", False, "Error: x")], "Hola")
    assert resultado.fuentes == ()
    assert resultado.accion is None
    assert resultado.sugerencias == (G1, G2, G3)


def test_respuesta_de_mas_de_mil_caracteres_sale_completa():
    texto = "a" * 1200
    resultado = armar_respuesta(texto, [], "Hola")
    assert resultado.respuesta == texto


def test_fuente_de_ranking_con_semestre_pedido():
    resultado = armar_fuentes([ej("ranking", semestre="2025-S1")])
    assert resultado == (FuenteRespuesta("ranking", "2025-S1"),)

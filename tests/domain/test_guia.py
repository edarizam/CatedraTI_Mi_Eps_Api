import dataclasses
import inspect
import re
from collections import Counter
from itertools import product

import pytest

from app.domain.conteos import Motivo, MotivoEspecifico
from app.domain.errores import ErrorDominio
from app.domain.guia import Situacion, clasificar_riesgo, guia_reclamo

CAMPOS = (
    "riesgo_vital",
    "menor_de_edad",
    "gestante",
    "adulto_mayor",
    "discapacidad",
    "alto_costo",
)
F2023 = (
    "Circular Externa 2023151000000010-5 de 2023",
    (
        "https://normograma.supersalud.gov.co/compilacion/docs/"
        "circular_supersalud_20231510000000105_2023.htm"
    ),
)
F2026 = (
    "Circular Externa 2026151000000007-5 de 2026",
    (
        "https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/"
        "CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf"
    ),
)
VITAL_MENOR = Situacion(riesgo_vital=True, menor_de_edad=True)
VITAL = Situacion(riesgo_vital=True)
PRIORIZADO = Situacion(gestante=True)
SIMPLE = Situacion()
T_VM = (
    "El caso se aproxima a un reclamo de riesgo vital de un menor de edad: "
    "para ese nivel, el plazo de la EPS para resolverlo es de 8 horas."
)
T_V = (
    "El caso se aproxima a un reclamo de riesgo vital: "
    "para ese nivel, el plazo de la EPS para resolverlo es de 24 horas."
)
T_P = (
    "El caso se aproxima a un reclamo priorizado: "
    "para ese nivel, el plazo de la EPS para resolverlo es de 48 horas."
)
T_S = (
    "El caso se aproxima a un reclamo simple: "
    "para ese nivel, el plazo de la EPS para resolverlo es de 72 horas."
)
URGENCIAS = (
    "Si hay riesgo para la vida o la integridad, acudir primero a urgencias, "
    "sin esperar el plazo del reclamo. "
)
NOTA = URGENCIAS + (
    "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, "
    "24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. "
    "Los plazos se cuentan en horas corridas (incluye noches y fines de semana) "
    "desde que radicas el reclamo. "
    "Hay riesgo vital si la vida o la integridad de la persona afectada están en "
    "riesgo inminente; esto incluye que pueda perder un miembro u órgano sin atención "
    "inmediata, que tenga dolor extremo o que, sin el servicio que necesita en poco "
    "tiempo, su salud pueda empeorar rápido y poner en riesgo su integridad o incluso "
    "su vida. "
    "Sin riesgo vital, es priorizado si hay un riesgo para la integridad que no es "
    "inminente o si la persona afectada pertenece a una población vulnerable, por "
    "ejemplo, si es menor de edad, gestante, adulta mayor, tiene alguna discapacidad "
    "o una enfermedad de alto costo. "
    "En menores de edad, cuentan siempre como riesgo vital, entre otros, los "
    "trasplantados y quienes tienen enfermedades cardiovasculares, cáncer, "
    "enfermedades huérfanas, enfermedades respiratorias crónicas o VIH."
)
AVISO = (
    "La clasificación es una aproximación: la clasificación final la hace la EPS "
    "o Supersalud. Esta guía orienta y no es consejo médico ni asesoría legal."
)
P1 = "Presentar el reclamo ante la EPS por sus canales de atención."
P2 = "Guardar el número de radicado que entregue la EPS."


def p3(plazo: str) -> str:
    return f"Si la EPS no resuelve el reclamo en {plazo}, escalarlo ante Supersalud."


PU = "Acudir primero a urgencias."
M102 = Motivo("102", "Negación de servicios o medicamentos", "T102")
M405 = Motivo("405", "Pago de incapacidades y licencias", "T405")
CUATRO = [(VITAL_MENOR, T_VM), (VITAL, T_V), (PRIORIZADO, T_P), (SIMPLE, T_S)]


def todas_las_situaciones() -> list[Situacion]:
    return [Situacion(**dict(zip(CAMPOS, valores))) for valores in product((False, True), repeat=6)]


def esperado(s: Situacion) -> tuple[str, int]:
    if s.riesgo_vital and s.menor_de_edad:
        return ("vital", 8)
    if s.riesgo_vital:
        return ("vital", 24)
    if s.menor_de_edad or s.gestante or s.adulto_mayor or s.discapacidad or s.alto_costo:
        return ("priorizado", 48)
    return ("simple", 72)


def _f(fuentes) -> list[tuple[str, str]]:
    return [(f.nombre, f.enlace) for f in fuentes]


@pytest.mark.parametrize(
    ("datos", "nivel", "horas"),
    [
        ({"riesgo_vital": True, "menor_de_edad": True}, "vital", 8),
        ({"riesgo_vital": True}, "vital", 24),
        ({"menor_de_edad": True}, "priorizado", 48),
        ({}, "simple", 72),
    ],
)
def test_tabla_de_riesgo(datos, nivel, horas):
    r = clasificar_riesgo(Situacion(**datos))
    assert (r.nivel, r.plazo_horas) == (nivel, horas)


@pytest.mark.parametrize(
    ("datos", "nivel", "horas"),
    [
        (dict.fromkeys(CAMPOS, True), "vital", 8),
        ({"riesgo_vital": True, "gestante": True}, "vital", 24),
        ({"riesgo_vital": True, "menor_de_edad": True, "gestante": True}, "vital", 8),
        ({"riesgo_vital": True, "adulto_mayor": True, "alto_costo": True}, "vital", 24),
        ({"gestante": True}, "priorizado", 48),
        ({"adulto_mayor": True}, "priorizado", 48),
        ({"discapacidad": True}, "priorizado", 48),
        ({"alto_costo": True}, "priorizado", 48),
        ({"menor_de_edad": True, "gestante": True}, "priorizado", 48),
        ({"menor_de_edad": True, "adulto_mayor": True}, "priorizado", 48),
    ],
)
def test_casos_limite(datos, nivel, horas):
    r = clasificar_riesgo(Situacion(**datos))
    assert (r.nivel, r.plazo_horas) == (nivel, horas)


def test_las_64_combinaciones():
    situaciones = todas_las_situaciones()
    assert len(situaciones) == 64
    for s in situaciones:
        r = clasificar_riesgo(s)
        assert (r.nivel, r.plazo_horas) == esperado(s)


def test_conteo_por_plazo():
    conteo = Counter(clasificar_riesgo(s).plazo_horas for s in todas_las_situaciones())
    assert conteo == {8: 16, 24: 16, 48: 31, 72: 1}


def test_situacion_sin_datos():
    assert dataclasses.astuple(Situacion()) == (False,) * 6
    r = clasificar_riesgo(Situacion())
    assert (r.nivel, r.plazo_horas) == ("simple", 72)


@pytest.mark.parametrize("valor", [None, 1, "si"])
def test_dato_no_booleano_es_error(valor):
    with pytest.raises(ErrorDominio):
        Situacion(gestante=valor)


@pytest.mark.parametrize("valor", [None, {}, "vital"])
def test_situacion_no_del_dominio_es_error(valor):
    with pytest.raises(ErrorDominio):
        clasificar_riesgo(valor)


@pytest.mark.parametrize(
    ("situacion", "texto"),
    [
        (VITAL_MENOR, "8 horas"),
        (VITAL, "24 horas"),
        (PRIORIZADO, "48 horas"),
        (SIMPLE, "72 horas"),
    ],
)
def test_plazo_texto(situacion, texto):
    assert clasificar_riesgo(situacion).plazo_texto == texto


def test_fuentes_con_8_horas():
    assert _f(clasificar_riesgo(VITAL_MENOR).fuentes) == [F2023, F2026]


@pytest.mark.parametrize("situacion", [VITAL, PRIORIZADO, SIMPLE])
def test_fuentes_sin_8_horas(situacion):
    assert _f(clasificar_riesgo(situacion).fuentes) == [F2023]


def test_situacion_y_riesgo_inmutables():
    with pytest.raises(dataclasses.FrozenInstanceError):
        SIMPLE.gestante = True
    with pytest.raises(dataclasses.FrozenInstanceError):
        clasificar_riesgo(SIMPLE).nivel = "vital"


def test_guia_misma_clasificacion():
    for s in todas_las_situaciones():
        g = guia_reclamo(None, s)
        r = clasificar_riesgo(s)
        assert (g.nivel, g.plazo_horas, g.plazo_texto) == (
            r.nivel,
            r.plazo_horas,
            r.plazo_texto,
        )


@pytest.mark.parametrize("valor", [None, {}, "vital"])
def test_guia_situacion_no_del_dominio_es_error(valor):
    with pytest.raises(ErrorDominio):
        guia_reclamo(None, valor)


def test_guia_firma_sin_valores_por_defecto():
    parametros = inspect.signature(guia_reclamo).parameters
    assert list(parametros) == ["motivo", "situacion"]
    assert all(p.default is inspect.Parameter.empty for p in parametros.values())


def test_guia_sin_motivo_o_sin_situacion_falla():
    with pytest.raises(TypeError):
        guia_reclamo(SIMPLE)
    with pytest.raises(TypeError):
        guia_reclamo(situacion=SIMPLE)


def test_guia_motivo_none():
    assert guia_reclamo(None, SIMPLE).motivo is None


@pytest.mark.parametrize(("situacion", "texto"), CUATRO)
def test_texto_sin_motivo(situacion, texto):
    assert guia_reclamo(None, situacion).texto == texto


def test_texto_con_motivo():
    g = guia_reclamo(M102, SIMPLE)
    assert g.motivo == "Negación de servicios o medicamentos"
    assert g.texto == ("Motivo del reclamo: Negación de servicios o medicamentos. " + T_S)


def test_texto_con_motivo_vital_menor():
    g = guia_reclamo(M102, VITAL_MENOR)
    assert g.texto == ("Motivo del reclamo: Negación de servicios o medicamentos. " + T_VM)
    assert len(g.pasos) == 4
    assert g.pasos[0] == PU
    assert "en 8 horas" in g.pasos[-1]


def test_motivo_otro():
    g = guia_reclamo(Motivo("999", "Otro motivo", "T"), SIMPLE)
    assert g.texto == ("Motivo del reclamo: Otro motivo. " + T_S)


@pytest.mark.parametrize("situacion", [VITAL_MENOR, VITAL, PRIORIZADO, SIMPLE])
def test_motivo_no_cambia_lo_demas(situacion):
    base = guia_reclamo(None, situacion)
    for motivo in (M102, M405):
        g = guia_reclamo(motivo, situacion)
        assert g.texto == f"Motivo del reclamo: {motivo.etiqueta}. {base.texto}"
        assert dataclasses.replace(g, motivo=None, texto=base.texto) == base


@pytest.mark.parametrize("motivo", ["102", MotivoEspecifico("10201", "102", "Específico", "T")])
def test_motivo_invalido_es_error(motivo):
    with pytest.raises(ErrorDominio):
        guia_reclamo(motivo, SIMPLE)


@pytest.mark.parametrize(
    ("situacion", "pasos"),
    [
        (VITAL_MENOR, (PU, P1, P2, p3("8 horas"))),
        (VITAL, (PU, P1, P2, p3("24 horas"))),
        (PRIORIZADO, (P1, P2, p3("48 horas"))),
        (SIMPLE, (P1, P2, p3("72 horas"))),
    ],
)
def test_pasos(situacion, pasos):
    assert guia_reclamo(None, situacion).pasos == pasos


@pytest.mark.parametrize("situacion", [VITAL_MENOR, VITAL, PRIORIZADO, SIMPLE])
def test_partes_fijas(situacion):
    g = guia_reclamo(None, situacion)
    assert g.canales == ("Canales de atención de la EPS", "Supersalud")
    assert g.soportes == ("Número de radicado del reclamo ante la EPS",)
    assert g.nota == NOTA
    assert g.aviso == AVISO
    assert _f(g.fuentes) == [F2023, F2026]


def test_guia_inmutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        guia_reclamo(None, SIMPLE).texto = "x"


PROHIBIDAS = (
    "tutela",
    "demanda",
    "abogado",
    "derecho de petición",
    "diagnóstico",
    "tratamiento",
    "medicamento",
    "dosis",
)


def _textos(g) -> list[str]:
    return [g.texto, *g.pasos, *g.canales, *g.soportes, g.nota, g.aviso]


def test_sin_palabras_prohibidas():
    for s in todas_las_situaciones():
        g = guia_reclamo(None, s)
        for t in _textos(g):
            for palabra in PROHIBIDAS:
                assert palabra not in t.casefold()


def test_sin_enlaces_correos_ni_numeros_extra():
    for s in todas_las_situaciones():
        g = guia_reclamo(None, s)
        for t in _textos(g):
            assert "http" not in t
            assert "@" not in t
            assert set(re.findall(r"[0-9]+", t)) <= {"72", "48", "24", "8"}


def test_nota_empieza_con_urgencias():
    for s in todas_las_situaciones():
        g = guia_reclamo(None, s)
        assert g.nota.startswith(URGENCIAS)


def test_paso_de_urgencias_solo_en_vital():
    for s in todas_las_situaciones():
        g = guia_reclamo(None, s)
        if g.nivel == "vital":
            assert g.pasos[0] == PU
        else:
            assert PU not in g.pasos

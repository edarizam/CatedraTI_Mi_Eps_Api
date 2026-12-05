"""Herramientas del chat: validan argumentos, llaman a los servicios y entregan su resultado (spec 007)."""  # noqa: E501

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from app.application.ficha import ServicioFicha
from app.application.panorama import ServicioPanorama
from app.application.puertos import SemestreNoDisponible
from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.errores import ErrorDominio
from app.domain.guia import GuiaReclamo, Situacion, guia_reclamo

NOMBRES_HERRAMIENTAS = (
    "panorama_medellin",
    "comparar_eps",
    "ficha_eps",
    "ranking",
    "motivos",
    "guia_reclamo",
)
DATOS_SITUACION = (
    "riesgo_vital",
    "menor_de_edad",
    "gestante",
    "adulto_mayor",
    "discapacidad",
    "alto_costo",
)
LISTA_EPS = "sura, savia, salud-total, nueva-eps, sanitas, coosalud"
ERROR_EPS = (
    "Error: la EPS no es válida. Usa una de: "
    "sura, savia, salud-total, nueva-eps, sanitas, coosalud."
)
ERROR_COMPARAR = (
    "Error: comparar_eps necesita una lista de EPS distintas, entre una y seis, de: "
    "sura, savia, salud-total, nueva-eps, sanitas, coosalud."
)
ERROR_SEMESTRE = "Error: el semestre debe tener la forma AAAA-S1 o AAAA-S2."
ERROR_SEMESTRE_NO_DISPONIBLE = (
    "Error: el semestre pedido no está disponible; omite el semestre para usar el último."
)
ERROR_SITUACION = "Error: cada dato de la situación debe ser verdadero o falso."
CLAVES_OMITIDAS = ("series", "serie", "semestres_disponibles")
MAXIMO_EPS = 6


class ArgumentoInvalido(Exception):
    """Un argumento de herramienta no es válido; `texto` es uno de los ERROR_*."""

    def __init__(self, texto: str) -> None:
        super().__init__(texto)
        self.texto = texto


class HerramientaInexistente(LookupError):
    """El modelo pidió una herramienta que no existe."""

    def __init__(self) -> None:
        super().__init__("La herramienta pedida no existe.")


@dataclass(frozen=True)
class Ejecucion:
    herramienta: str
    exito: bool
    contenido: str  # lo que recibe el modelo: JSON o texto de error
    semestre: str | None = None  # código usado por el servicio; None en la guía y en errores
    eps: tuple[str, ...] = ()  # EPS pedidas (ficha_eps, comparar_eps, motivos con EPS)
    nombres: tuple[str, ...] = ()  # nombres de esas EPS según el servicio, mismo orden
    guia: GuiaReclamo | None = None  # solo en guia_reclamo exitosa


def leer_semestre(valor: object) -> Semestre | None:
    if valor is None:
        return None
    try:
        return Semestre(valor)
    except ErrorDominio as error:
        raise ArgumentoInvalido(ERROR_SEMESTRE) from error


def leer_eps(valor: object, obligatoria: bool) -> str | None:
    if valor is None:
        if obligatoria:
            raise ArgumentoInvalido(ERROR_EPS)
        return None
    if not isinstance(valor, str) or valor not in EPS_INCLUIDAS:
        raise ArgumentoInvalido(ERROR_EPS)
    return valor


def leer_lista_eps(valor: object) -> tuple[str, ...]:
    if not isinstance(valor, (list, tuple)):
        raise ArgumentoInvalido(ERROR_COMPARAR)
    if not 1 <= len(valor) <= MAXIMO_EPS:
        raise ArgumentoInvalido(ERROR_COMPARAR)
    for eps in valor:
        if not isinstance(eps, str) or eps not in EPS_INCLUIDAS:
            raise ArgumentoInvalido(ERROR_COMPARAR)
    if len(set(valor)) != len(valor):
        raise ArgumentoInvalido(ERROR_COMPARAR)
    return tuple(valor)


def leer_situacion(argumentos: Mapping[str, object]) -> Situacion:
    datos: dict[str, bool] = {}
    for campo in DATOS_SITUACION:
        valor = argumentos.get(campo)
        if valor is None:
            datos[campo] = False
        elif isinstance(valor, bool):
            datos[campo] = valor
        else:
            raise ArgumentoInvalido(ERROR_SITUACION)
    return Situacion(**datos)


def a_json(datos: object) -> str:
    return json.dumps(datos, ensure_ascii=False)


def compactar(objeto: Any) -> dict[str, Any]:
    return {clave: valor for clave, valor in asdict(objeto).items() if clave not in CLAVES_OMITIDAS}


def _herramienta(
    nombre: str,
    descripcion: str,
    propiedades: dict[str, Any],
    obligatorios: Sequence[str] = (),
) -> dict[str, Any]:
    parametros: dict[str, Any] = {"type": "object", "properties": propiedades}
    if obligatorios:
        parametros["required"] = list(obligatorios)
    return {
        "type": "function",
        "function": {"name": nombre, "description": descripcion, "parameters": parametros},
    }


_SEMESTRE = {
    "type": "string",
    "description": "Semestre AAAA-S1 o AAAA-S2. Si no se da, el último disponible.",
}
_EPS = {"type": "string", "enum": list(EPS_INCLUIDAS), "description": "Identificador de la EPS."}

_DESCRIPCIONES_SITUACION = {
    "riesgo_vital": (
        "La situación pone en riesgo inminente la vida o la integridad. Incluye poder perder "
        "un miembro u órgano sin atención inmediata, el dolor extremo y una condición de "
        "salud que, sin el servicio que necesita en poco tiempo, puede empeorar rápido y "
        "poner en riesgo la integridad o incluso la vida. En menores de edad cuentan "
        "siempre como riesgo vital, entre otros, los trasplantados y quienes tienen "
        "enfermedades cardiovasculares, cáncer, enfermedades huérfanas, enfermedades "
        "respiratorias crónicas o VIH."
    ),
    "menor_de_edad": "La persona afectada es menor de edad.",
    "gestante": "La persona afectada está en embarazo.",
    "adulto_mayor": "La persona afectada es adulta mayor.",
    "discapacidad": "La persona afectada tiene alguna discapacidad.",
    "alto_costo": "La persona afectada tiene una enfermedad de alto costo.",
}

ESQUEMAS_HERRAMIENTAS: tuple[dict[str, Any], ...] = (
    _herramienta(
        "panorama_medellin",
        "Cifras generales de reclamos de Medellín en un semestre: tasa por cada 10.000 afiliados, "
        "cambio frente al año anterior, ranking, motivos y riesgo.",
        {"semestre": _SEMESTRE},
    ),
    _herramienta(
        "comparar_eps",
        "Compara de una a seis EPS en un semestre: tasas, cambios frente al año anterior "
        "y motivos.",
        {
            "eps": {
                "type": "array",
                "items": _EPS,
                "description": "De una a seis EPS distintas.",
            },
            "semestre": _SEMESTRE,
        },
        ("eps",),
    ),
    _herramienta(
        "ficha_eps",
        "Detalle de una EPS en un semestre: tasa, cambio frente al año anterior, motivos generales "
        "y específicos y riesgo.",
        {"eps": _EPS, "semestre": _SEMESTRE},
        ("eps",),
    ),
    _herramienta(
        "ranking",
        "Orden de las seis EPS por tasa de reclamos en un semestre.",
        {"semestre": _SEMESTRE},
    ),
    _herramienta(
        "motivos",
        "Motivos de reclamo más frecuentes de una EPS o, sin EPS, de todo Medellín.",
        {"eps": _EPS, "semestre": _SEMESTRE},
    ),
    _herramienta(
        "guia_reclamo",
        "Guía para reclamar: nivel de riesgo, plazo de la EPS, pasos, canales, soportes, nota y "
        "aviso. Cada dato de la situación es verdadero o falso. Márcalo verdadero si la persona lo"
        " dijo o si lo que contó encaja en la descripción del dato (por ejemplo, un menor de edad "
        "con cáncer cuenta como riesgo vital); si no, es falso.",
        {
            dato: {"type": "boolean", "description": _DESCRIPCIONES_SITUACION[dato]}
            for dato in DATOS_SITUACION
        },
    ),
)


class HerramientasChat:
    """Ejecuta las herramientas del modelo contra los servicios de panorama y ficha."""

    def __init__(self, panorama: ServicioPanorama, ficha: ServicioFicha) -> None:
        self._panorama = panorama
        self._ficha = ficha
        self._funciones: dict[str, Callable[[Mapping[str, object]], Ejecucion]] = {
            "panorama_medellin": self._panorama_medellin,
            "comparar_eps": self._comparar_eps,
            "ficha_eps": self._ficha_eps,
            "ranking": self._ranking,
            "motivos": self._motivos,
            "guia_reclamo": self._guia_reclamo,
        }

    def nombres(self, eps_ids: Sequence[str]) -> tuple[str, ...]:
        mapa = {p.eps_id: p.nombre for p in self._panorama.medellin().ranking}
        return tuple(mapa[eps] for eps in eps_ids)

    def ejecutar(self, nombre: str, argumentos: Mapping[str, object]) -> Ejecucion:
        if nombre not in NOMBRES_HERRAMIENTAS:
            raise HerramientaInexistente()
        try:
            return self._funciones[nombre](argumentos)
        except ArgumentoInvalido as error:
            return Ejecucion(nombre, False, error.texto)
        except SemestreNoDisponible:
            return Ejecucion(nombre, False, ERROR_SEMESTRE_NO_DISPONIBLE)

    def _panorama_medellin(self, argumentos: Mapping[str, object]) -> Ejecucion:
        semestre = leer_semestre(argumentos.get("semestre"))
        panorama = self._panorama.medellin(semestre)
        return Ejecucion(
            "panorama_medellin",
            True,
            a_json(compactar(panorama)),
            semestre=panorama.semestre,
        )

    def _comparar_eps(self, argumentos: Mapping[str, object]) -> Ejecucion:
        eps = leer_lista_eps(argumentos.get("eps"))
        semestre = leer_semestre(argumentos.get("semestre"))
        panorama = self._panorama.comparar(eps, semestre)
        return Ejecucion(
            "comparar_eps",
            True,
            a_json(compactar(panorama)),
            semestre=panorama.semestre,
            eps=eps,
            nombres=tuple(indicador.etiqueta for indicador in panorama.indicadores[1:]),
        )

    def _ficha_eps(self, argumentos: Mapping[str, object]) -> Ejecucion:
        eps = leer_eps(argumentos.get("eps"), obligatoria=True)
        semestre = leer_semestre(argumentos.get("semestre"))
        ficha = self._ficha.obtener(eps, semestre)  # type: ignore[arg-type]
        return Ejecucion(
            "ficha_eps",
            True,
            a_json(compactar(ficha)),
            semestre=ficha.semestre,
            eps=(eps,),  # type: ignore[arg-type]
            nombres=(ficha.nombre,),
        )

    def _ranking(self, argumentos: Mapping[str, object]) -> Ejecucion:
        semestre = leer_semestre(argumentos.get("semestre"))
        panorama = self._panorama.medellin(semestre)
        contenido = {
            "semestre": panorama.semestre,
            "ranking": [asdict(puesto) for puesto in panorama.ranking],
        }
        return Ejecucion("ranking", True, a_json(contenido), semestre=panorama.semestre)

    def _motivos(self, argumentos: Mapping[str, object]) -> Ejecucion:
        eps = leer_eps(argumentos.get("eps"), obligatoria=False)
        semestre = leer_semestre(argumentos.get("semestre"))
        if eps is None:
            panorama = self._panorama.medellin(semestre)
            contenido = {
                "semestre": panorama.semestre,
                "motivos": asdict(panorama.motivos[0]),
            }
            return Ejecucion("motivos", True, a_json(contenido), semestre=panorama.semestre)
        ficha = self._ficha.obtener(eps, semestre)
        contenido = {
            "semestre": ficha.semestre,
            "eps_id": ficha.eps_id,
            "nombre": ficha.nombre,
            "motivos": asdict(ficha.motivos),
            "motivos_especificos": asdict(ficha.motivos_especificos),
        }
        return Ejecucion(
            "motivos",
            True,
            a_json(contenido),
            semestre=ficha.semestre,
            eps=(eps,),
            nombres=(ficha.nombre,),
        )

    def _guia_reclamo(self, argumentos: Mapping[str, object]) -> Ejecucion:
        guia = guia_reclamo(None, leer_situacion(argumentos))
        return Ejecucion("guia_reclamo", True, a_json(asdict(guia)), guia=guia)

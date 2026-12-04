# Plan 004 — Panorama de Medellín y comparación de EPS

Spec: `specs/004-panorama/spec.md` (aprobada). Skills: `sdd` siempre; `reglas-de-datos` en dominio y servicio (T1 a T4, T8); `api-fastapi` en HTTP (T5 a T8). La skill `api-fastapi` está desfasada en GZip y alias (ver `MEMORY.md`): ante cualquier diferencia, manda el código actual y este plan.

## 1. Resumen

Reglas puras nuevas en `app/domain/panorama.py` (suma de Medellín, ranking, principales, riesgo, porcentajes y etiquetas) y dos frases nuevas en `resumen.py`. Un servicio `ServicioPanorama` en `app/application/` arma un `Panorama` (dataclasses) con el puerto `RepositorioDatos` inyectado. Las rutas en `app/http/rutas/panorama.py` leen los parámetros a mano (mensajes en español), llaman al servicio, traducen a DTO Pydantic y ponen `Cache-Control`; `openapi.json` se regenera.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `app/domain/resumen.py` | modificar | Frases con tasa de Medellín `None` o 0 | RF-29 a RF-32 |
| `app/domain/formato.py` | modificar | `formatear_porcentaje` | RF-41, RF-42, RF-48 |
| `app/domain/panorama.py` | crear | Reglas puras del panorama | RF-22 a RF-25, RF-34, RF-35, RF-37, RF-39 a RF-43a, RF-47 a RF-49a |
| `app/application/modelos_panorama.py` | crear | Dataclasses del resultado del servicio | RF-17 |
| `app/application/panorama.py` | crear | `ServicioPanorama`: arma Medellín y la comparación | RF-1 a RF-3, RF-12, RF-18 a RF-50 |
| `app/http/esquemas.py` | modificar | DTO del panorama (contrato) | RF-17, RF-21 |
| `app/http/parametros.py` | crear | Leer `eps` y `semestre` con mensajes en español | RF-4 a RF-11 |
| `app/http/dependencias.py` | crear | Entregar repositorio y servicio a las rutas | RNF-1 |
| `app/http/rutas/panorama.py` | crear | Dos rutas: leen, llaman, traducen, cabeceras | RF-1 a RF-16, RF-51, RF-52 |
| `app/http/contrato.py` | modificar | Quitar cualquier 422 del OpenAPI | RF-13, RF-51 |
| `app/main.py` | modificar | Incluir el router del panorama | RF-1, RF-3 |
| `openapi.json` | regenerar | Contrato | RF-51, RF-52 |
| `tests/fakes.py` | crear | `RepositorioFalso` en memoria | RNF-6 |
| `tests/domain/test_resumen.py`, `tests/domain/test_formato.py` | modificar | Frases y porcentaje | RF-30, RF-32, RF-41 |
| `tests/domain/test_panorama.py` | crear | Reglas puras | RNF-2 |
| `tests/domain/test_pureza_dominio.py` | modificar | Lista de módulos con `panorama.py` | RNF-2 |
| `tests/application/test_panorama_servicio.py` | crear | Servicio con repositorio falso | RF-18 a RF-49a |
| `tests/http/test_esquemas.py` | modificar | DTO desde el servicio | RF-17, RF-21 |
| `tests/http/test_parametros.py` | crear | Lectura de parámetros | RF-6 a RF-11 |
| `tests/http/test_panorama_http.py` | crear | Rutas, errores, caché y OpenAPI | RF-1 a RF-17, RF-51 a RF-53 |
| `tests/http/test_panorama_datos_reales.py` | crear | Cifras reales y privacidad | RF-20, RF-23, RF-27, RF-29, RF-31, RF-34, RF-37, RF-48 a RF-50 |
| `docs/proyecto/arquitectura.md` | modificar (T-doc) | Forma real de la respuesta | — |

## 3. Interfaces

```python
# app/domain/resumen.py (cambian los tipos de tasa_medellin)
def resumen_medellin(semestre: Semestre, tasa_medellin: float | None,
                     variacion_medellin: Variacion | None) -> str
def resumen_comparacion(semestre: Semestre, tasa_medellin: float | None,
                        indicadores: Sequence[IndicadorEps]) -> str

# app/domain/formato.py
def formatear_porcentaje(valor: float | None) -> str

# app/domain/panorama.py
UNIDAD: str; MAXIMO_PRINCIPALES: int; MESES: tuple[str, ...]
class TotalMedellin: reclamos: int | None; afiliados: int; tasa -> float | None
def total_medellin(indicadores: Sequence[IndicadorEps]) -> TotalMedellin
def meses_medellin(meses_por_eps: Sequence[Sequence[MesEps]],
                   afiliados: Mapping[str, int]) -> list[tuple[str, float | None]]
def redondear_tasa(tasa: float | None) -> float | None
def porcentaje(parte: int | None, total: int | None) -> float | None
def ordenar_ranking(indicadores: Sequence[IndicadorEps]) -> list[tuple[IndicadorEps, int | None]]
def sumar_motivos(grupos: Sequence[Sequence[ConteoMotivo]]) -> tuple[ConteoMotivo, ...]
def principales(conteos: Sequence[ConteoMotivo]) -> tuple[ConteoMotivo, ...]
def motivos_incompletos(conteos: Sequence[ConteoMotivo], total: int | None) -> bool
def sumar_riesgo(grupos: Sequence[Sequence[ConteoRiesgo]]) -> tuple[ConteoRiesgo, ...]
def riesgo_incompleto(conteos: Sequence[ConteoRiesgo]) -> bool
def etiqueta_mes(periodo: str) -> str
def etiqueta_semestre(semestre: Semestre) -> str

# app/application/panorama.py
class ServicioPanorama:
    def __init__(self, repositorio: RepositorioDatos) -> None
    def medellin(self, semestre: Semestre | None = None) -> Panorama
    def comparar(self, eps_ids: Sequence[str], semestre: Semestre | None = None) -> Panorama
    # Lanza SemestreNoDisponible y EpsDesconocida (de app.application.puertos).

# app/http/parametros.py
def leer_semestre(texto: str | None) -> tuple[Semestre | None, list[ErrorCampoDto]]
def leer_eps(texto: str | None) -> tuple[tuple[str, ...], list[ErrorCampoDto]]

# app/http/dependencias.py
def obtener_repositorio(request: Request) -> RepositorioDatos
def obtener_servicio_panorama(request: Request) -> ServicioPanorama
```

## 4. Código de referencia (copiar tal cual)

### 4.1 `app/domain/resumen.py` (cambios)

Reemplaza `resumen_medellin` y `resumen_comparacion` completas; agrega `_frase_sin_medellin` antes de `resumen_comparacion`. `_frase_una_eps` no cambia.

```python
def resumen_medellin(
    semestre: Semestre, tasa_medellin: float | None, variacion_medellin: Variacion | None
) -> str:
    if tasa_medellin is None:  # RF-31b de 002
        return f"No hay dato de las seis EPS juntas en el {semestre.nombre}."
    inicio = (
        f"En el {semestre.nombre}, las seis EPS juntas tuvieron "
        f"{formatear_decimal(tasa_medellin)} {_UNIDAD}"
    )
    if variacion_medellin is None:
        return f"{inicio}."
    base = semestre.base.nombre
    if variacion_medellin.porcentaje == 0:
        return f"{inicio}, igual que en el {base}."
    palabra = "más" if variacion_medellin.porcentaje > 0 else "menos"
    cifra = variacion_medellin.texto.lstrip("+-")
    return f"{inicio}, {cifra} {palabra} que en el {base}."


def _frase_sin_medellin(nombre: str, tasa: float, semestre: Semestre) -> str:
    # RF-32b de 002: sin tasa de Medellín (None o 0) no se divide
    return f"{nombre} tuvo {formatear_decimal(tasa)} {_UNIDAD} en el {semestre.nombre}."


def resumen_comparacion(
    semestre: Semestre, tasa_medellin: float | None, indicadores: Sequence[IndicadorEps]
) -> str:
    if not 1 <= len(indicadores) <= len(EPS_INCLUIDAS):
        raise ErrorDominio("La comparación necesita de 1 a 6 EPS.")
    ids = [indicador.eps.id for indicador in indicadores]
    if len(set(ids)) != len(ids):
        raise ErrorDominio("La comparación no admite EPS repetidas.")
    con_tasa = [(i, i.tasa) for i in indicadores if i.tasa is not None]
    if not con_tasa:
        if len(indicadores) == 1:
            return f"No hay dato de {indicadores[0].eps.nombre} en el {semestre.nombre}."
        return f"No hay dato de las EPS elegidas en el {semestre.nombre}."
    if len(con_tasa) == 1:
        indicador, tasa = con_tasa[0]
        if tasa_medellin is None or tasa_medellin == 0:
            return _frase_sin_medellin(indicador.eps.nombre, tasa, semestre)
        return _frase_una_eps(indicador.eps.nombre, tasa, tasa_medellin)
    mayor, tasa_mayor = con_tasa[0]
    for indicador, tasa in con_tasa[1:]:
        if tasa > tasa_mayor:  # ">" estricto: en empate se queda la primera (RF-35)
            mayor, tasa_mayor = indicador, tasa
    return (
        f"De las {len(con_tasa)} EPS elegidas, {mayor.eps.nombre} tiene la tasa más alta: "
        f"{formatear_decimal(tasa_mayor)} {_UNIDAD}."
    )
```

### 4.2 `app/domain/formato.py` (agregar al final)

```python
def formatear_porcentaje(valor: float | None) -> str:
    return "sin dato" if valor is None else f"{formatear_decimal(valor)} %"
```

### 4.3 `app/domain/panorama.py` (crear)

```python
"""Reglas del panorama: Medellín, ranking, motivos principales, riesgo y etiquetas."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.domain.conteos import (
    ORDEN_CLASIFICACION,
    ConteoMotivo,
    ConteoRiesgo,
    MesEps,
    Motivo,
    semestre_de_periodo,
)
from app.domain.entidades import IndicadorEps, Semestre
from app.domain.formato import redondear
from app.domain.reglas import tasa_10k

UNIDAD = "reclamos por cada 10.000 afiliados"
MAXIMO_PRINCIPALES = 5
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


@dataclass(frozen=True)
class TotalMedellin:
    """Las seis EPS juntas: reclamos (None si alguna es None) y afiliados."""

    reclamos: int | None
    afiliados: int

    @property
    def tasa(self) -> float | None:
        return tasa_10k(self.reclamos, self.afiliados)


def _suma_o_none(valores: Sequence[int | None]) -> int | None:
    if any(v is None for v in valores):
        return None
    return sum(v for v in valores if v is not None)


def total_medellin(indicadores: Sequence[IndicadorEps]) -> TotalMedellin:
    reclamos = _suma_o_none([i.reclamos for i in indicadores])
    return TotalMedellin(reclamos, sum(i.eps.afiliados for i in indicadores))


def meses_medellin(
    meses_por_eps: Sequence[Sequence[MesEps]], afiliados: Mapping[str, int]
) -> list[tuple[str, float | None]]:
    """(periodo, tasa) de las seis EPS juntas; afiliados por código de semestre (RF-25)."""
    por_periodo: dict[str, list[int | None]] = {}
    for meses in meses_por_eps:
        for mes in meses:
            por_periodo.setdefault(mes.periodo, []).append(mes.reclamos)
    resultado: list[tuple[str, float | None]] = []
    for periodo in sorted(por_periodo):
        codigo = semestre_de_periodo(periodo).codigo
        total = TotalMedellin(_suma_o_none(por_periodo[periodo]), afiliados[codigo])
        resultado.append((periodo, total.tasa))
    return resultado


def redondear_tasa(tasa: float | None) -> float | None:
    return None if tasa is None else float(redondear(tasa, 1))


def porcentaje(parte: int | None, total: int | None) -> float | None:
    """Parte sobre el total del semestre, a 1 decimal; None si falta o el total es 0."""
    if parte is None or total is None or total == 0:
        return None
    return float(redondear(parte / total * 100, 1))


def ordenar_ranking(
    indicadores: Sequence[IndicadorEps],
) -> list[tuple[IndicadorEps, int | None]]:
    """Mayor tasa primero; empate por nombre sin mayúsculas; sin tasa al final."""
    con_tasa = [i for i in indicadores if i.tasa is not None]
    sin_tasa = [i for i in indicadores if i.tasa is None]
    con_tasa.sort(key=lambda i: (-(i.tasa or 0.0), i.eps.nombre.casefold()))
    sin_tasa.sort(key=lambda i: i.eps.nombre.casefold())
    puestos: list[tuple[IndicadorEps, int | None]] = [
        (indicador, n) for n, indicador in enumerate(con_tasa, start=1)
    ]
    return puestos + [(indicador, None) for indicador in sin_tasa]


def sumar_motivos(grupos: Sequence[Sequence[ConteoMotivo]]) -> tuple[ConteoMotivo, ...]:
    """Suma por código solo las cifras conocidas; None y ausentes no suman (RF-40)."""
    motivos: dict[str, Motivo] = {}
    sumas: dict[str, int] = {}
    for conteos in grupos:
        for conteo in conteos:
            if conteo.reclamos is None:
                continue
            codigo = conteo.motivo.codigo
            motivos.setdefault(codigo, conteo.motivo)
            sumas[codigo] = sumas.get(codigo, 0) + conteo.reclamos
    return tuple(ConteoMotivo(motivos[codigo], suma) for codigo, suma in sumas.items())


def principales(conteos: Sequence[ConteoMotivo]) -> tuple[ConteoMotivo, ...]:
    """Hasta 5 motivos con cifra conocida > 0, de más a menos; empate por código (RF-39)."""
    conocidos = [c for c in conteos if c.reclamos is not None and c.reclamos > 0]
    conocidos.sort(key=lambda c: (-(c.reclamos or 0), c.motivo.codigo))
    return tuple(conocidos[:MAXIMO_PRINCIPALES])


def motivos_incompletos(conteos: Sequence[ConteoMotivo], total: int | None) -> bool:
    """True si hay un motivo None o los conocidos suman menos que el total (RF-43a)."""
    if total is None or any(c.reclamos is None for c in conteos):
        return True
    return sum(c.reclamos or 0 for c in conteos) < total


def sumar_riesgo(grupos: Sequence[Sequence[ConteoRiesgo]]) -> tuple[ConteoRiesgo, ...]:
    """Suma por clasificación las cifras conocidas; solo las que tienen alguna (RF-47)."""
    sumas: dict[str, int] = {}
    for conteos in grupos:
        for conteo in conteos:
            if conteo.reclamos is not None:
                clave = conteo.clasificacion
                sumas[clave] = sumas.get(clave, 0) + conteo.reclamos
    return tuple(ConteoRiesgo(c, sumas[c]) for c in ORDEN_CLASIFICACION if c in sumas)


def riesgo_incompleto(conteos: Sequence[ConteoRiesgo]) -> bool:
    """True si alguna de las tres clasificaciones falta o es None (RF-49, RF-49a)."""
    publicadas = {c.clasificacion for c in conteos if c.reclamos is not None}
    return len(publicadas) < len(ORDEN_CLASIFICACION)


def etiqueta_mes(periodo: str) -> str:
    semestre_de_periodo(periodo)  # valida AAAA-MM; lanza ErrorDominio
    return f"{MESES[int(periodo[5:]) - 1]} {periodo[:4]}"


def etiqueta_semestre(semestre: Semestre) -> str:
    nombre = semestre.nombre
    return nombre[:1].upper() + nombre[1:]
```

### 4.4 `app/application/modelos_panorama.py` (crear)

```python
"""Resultado del servicio de panorama: dataclasses con la misma forma que el contrato."""

from dataclasses import dataclass
from typing import Literal

from app.domain.reglas import Variacion

TipoAlcance = Literal["medellin", "comparacion"]


@dataclass(frozen=True)
class Alcance:
    tipo: TipoAlcance
    eps: tuple[str, ...]


@dataclass(frozen=True)
class OpcionSemestre:
    codigo: str
    etiqueta: str


@dataclass(frozen=True)
class Indicador:
    serie_id: str
    etiqueta: str
    valor: float | None
    texto: str
    reclamos: int | None
    reclamos_texto: str
    afiliados: int
    afiliados_texto: str
    variacion: Variacion | None


@dataclass(frozen=True)
class PuestoRanking:
    eps_id: str
    nombre: str
    posicion: int | None
    valor: float | None
    texto: str
    variacion: Variacion | None
    elegida: bool


@dataclass(frozen=True)
class Punto:
    periodo: str
    etiqueta: str
    semestre: str
    valor: float | None
    texto: str


@dataclass(frozen=True)
class Serie:
    serie_id: str
    etiqueta: str
    puntos: tuple[Punto, ...]


@dataclass(frozen=True)
class MotivoPrincipal:
    codigo: str
    etiqueta: str
    reclamos: int
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


@dataclass(frozen=True)
class SerieMotivos:
    serie_id: str
    etiqueta: str
    principales: tuple[MotivoPrincipal, ...]
    nota: str | None


@dataclass(frozen=True)
class ClasificacionRiesgo:
    clasificacion: str
    etiqueta: str
    reclamos: int | None
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


@dataclass(frozen=True)
class SerieRiesgo:
    serie_id: str
    etiqueta: str
    clasificaciones: tuple[ClasificacionRiesgo, ...]
    nota: str | None


@dataclass(frozen=True)
class Panorama:
    alcance: Alcance
    titulo: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: tuple[OpcionSemestre, ...]
    indicadores: tuple[Indicador, ...]
    ranking: tuple[PuestoRanking, ...]
    series: tuple[Serie, ...]
    motivos: tuple[SerieMotivos, ...]
    riesgo: tuple[SerieRiesgo, ...]
```

### 4.5 `app/application/panorama.py` (crear)

```python
"""Servicio del panorama: arma Medellín y la comparación con el dominio y el puerto."""

from collections.abc import Mapping, Sequence

from app.application.modelos_panorama import (
    Alcance,
    ClasificacionRiesgo,
    Indicador,
    MotivoPrincipal,
    OpcionSemestre,
    Panorama,
    PuestoRanking,
    Punto,
    Serie,
    SerieMotivos,
    SerieRiesgo,
    TipoAlcance,
)
from app.application.puertos import EpsDesconocida, RepositorioDatos, SemestreNoDisponible
from app.domain.conteos import ConteoMotivo, ConteoRiesgo, semestre_de_periodo
from app.domain.entidades import EPS_INCLUIDAS, IndicadorEps, Semestre
from app.domain.formato import (
    formatear_conteo,
    formatear_entero,
    formatear_porcentaje,
    formatear_tasa,
)
from app.domain.panorama import (
    TotalMedellin,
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
from app.domain.reglas import Variacion, variacion
from app.domain.resumen import resumen_comparacion, resumen_medellin

SERIE_MEDELLIN = "medellin"
ETIQUETA_MEDELLIN = "Medellín"
TITULO_MEDELLIN = "Todo Medellín"
SIN_DATO = "sin dato"
ETIQUETAS_RIESGO = {"simple": "Simple", "priorizado": "Priorizado", "vital": "Vital"}
NOTA_RIESGO_EPS = (
    "Algunas clasificaciones no tienen cifra publicada; "
    "los porcentajes son sobre el total de reclamos del semestre."
)
NOTA_MEDELLIN = (
    "Las cifras de Medellín suman solo lo publicado por cada EPS; "
    "los porcentajes son sobre el total de reclamos del semestre."
)

Indicadores = Mapping[str, IndicadorEps]


def _variacion_eps(indicador: IndicadorEps, previos: Indicadores) -> Variacion | None:
    previo = previos.get(indicador.eps.id)
    return variacion(indicador.tasa, previo.tasa if previo else None)


def _indicador_medellin(total: TotalMedellin, var: Variacion | None) -> Indicador:
    reclamos = total.reclamos
    return Indicador(
        serie_id=SERIE_MEDELLIN,
        etiqueta=ETIQUETA_MEDELLIN,
        valor=redondear_tasa(total.tasa),
        texto=formatear_tasa(total.tasa),
        reclamos=reclamos,
        reclamos_texto=SIN_DATO if reclamos is None else formatear_entero(reclamos),
        afiliados=total.afiliados,
        afiliados_texto=formatear_entero(total.afiliados),
        variacion=var,
    )


def _indicador_eps(indicador: IndicadorEps, previos: Indicadores) -> Indicador:
    return Indicador(
        serie_id=indicador.eps.id,
        etiqueta=indicador.eps.nombre,
        valor=redondear_tasa(indicador.tasa),
        texto=formatear_tasa(indicador.tasa),
        reclamos=indicador.reclamos,
        reclamos_texto=formatear_conteo(indicador.reclamos),
        afiliados=indicador.eps.afiliados,
        afiliados_texto=formatear_entero(indicador.eps.afiliados),
        variacion=_variacion_eps(indicador, previos),
    )


def _ranking(
    actuales: Indicadores, previos: Indicadores, eps_ids: tuple[str, ...]
) -> tuple[PuestoRanking, ...]:
    return tuple(
        PuestoRanking(
            eps_id=i.eps.id,
            nombre=i.eps.nombre,
            posicion=posicion,
            valor=redondear_tasa(i.tasa),
            texto=formatear_tasa(i.tasa),
            variacion=_variacion_eps(i, previos),
            elegida=i.eps.id in eps_ids,
        )
        for i, posicion in ordenar_ranking(list(actuales.values()))
    )


def _punto(periodo: str, tasa: float | None) -> Punto:
    return Punto(
        periodo=periodo,
        etiqueta=etiqueta_mes(periodo),
        semestre=semestre_de_periodo(periodo).codigo,
        valor=redondear_tasa(tasa),
        texto=formatear_tasa(tasa),
    )


def _motivos(conteos: Sequence[ConteoMotivo], total: int | None) -> tuple[MotivoPrincipal, ...]:
    resultado: list[MotivoPrincipal] = []
    for conteo in principales(conteos):
        reclamos = conteo.reclamos or 0  # principales() solo deja cifras conocidas > 0
        parte = porcentaje(reclamos, total)
        resultado.append(
            MotivoPrincipal(
                codigo=conteo.motivo.codigo,
                etiqueta=conteo.motivo.etiqueta,
                reclamos=reclamos,
                reclamos_texto=formatear_entero(reclamos),
                porcentaje=parte,
                porcentaje_texto=formatear_porcentaje(parte),
            )
        )
    return tuple(resultado)


def _clasificaciones(
    conteos: Sequence[ConteoRiesgo], total: int | None
) -> tuple[ClasificacionRiesgo, ...]:
    resultado: list[ClasificacionRiesgo] = []
    for conteo in conteos:
        parte = porcentaje(conteo.reclamos, total)
        resultado.append(
            ClasificacionRiesgo(
                clasificacion=conteo.clasificacion,
                etiqueta=ETIQUETAS_RIESGO[conteo.clasificacion],
                reclamos=conteo.reclamos,
                reclamos_texto=formatear_conteo(conteo.reclamos),
                porcentaje=parte,
                porcentaje_texto=formatear_porcentaje(parte),
            )
        )
    return tuple(resultado)


class ServicioPanorama:
    """Arma el panorama; recibe el puerto de datos inyectado (RNF-1)."""

    def __init__(self, repositorio: RepositorioDatos) -> None:
        self._repo = repositorio

    def medellin(self, semestre: Semestre | None = None) -> Panorama:
        return self._armar(self._elegir(semestre), (), "medellin")

    def comparar(self, eps_ids: Sequence[str], semestre: Semestre | None = None) -> Panorama:
        for eps_id in eps_ids:
            if eps_id not in EPS_INCLUIDAS:
                raise EpsDesconocida(eps_id)
        return self._armar(self._elegir(semestre), tuple(eps_ids), "comparacion")

    def _elegir(self, semestre: Semestre | None) -> Semestre:
        disponibles = self._repo.semestres()
        if semestre is None:
            return disponibles[-1]
        if semestre not in disponibles:
            raise SemestreNoDisponible(semestre.codigo)
        return semestre

    def _armar(self, semestre: Semestre, eps_ids: tuple[str, ...], tipo: TipoAlcance) -> Panorama:
        disponibles = self._repo.semestres()
        base = semestre.base if semestre.base in disponibles else None
        actuales = {i.eps.id: i for i in self._repo.indicadores(semestre)}
        previos = {i.eps.id: i for i in self._repo.indicadores(base)} if base else {}
        total = total_medellin(list(actuales.values()))
        total_base = total_medellin(list(previos.values())) if previos else None
        var_medellin = variacion(total.tasa, total_base.tasa if total_base else None)
        if tipo == "medellin":
            titulo = TITULO_MEDELLIN
            resumen = resumen_medellin(semestre, total.tasa, var_medellin)
        else:
            titulo = f"Comparación de {len(eps_ids)} EPS"
            elegidos = [actuales[e] for e in eps_ids]
            resumen = resumen_comparacion(semestre, total.tasa, elegidos)
        indicadores = (_indicador_medellin(total, var_medellin),) + tuple(
            _indicador_eps(actuales[e], previos) for e in eps_ids
        )
        return Panorama(
            alcance=Alcance(tipo=tipo, eps=eps_ids),
            titulo=titulo,
            resumen=resumen,
            semestre=semestre.codigo,
            semestre_base=base.codigo if base else None,
            semestres_disponibles=tuple(
                OpcionSemestre(s.codigo, etiqueta_semestre(s)) for s in reversed(disponibles)
            ),
            indicadores=indicadores,
            ranking=_ranking(actuales, previos, eps_ids),
            series=self._series(disponibles, actuales, eps_ids),
            motivos=self._series_motivos(semestre, total, actuales, eps_ids),
            riesgo=self._series_riesgo(semestre, total, actuales, eps_ids),
        )

    def _series(
        self, disponibles: Sequence[Semestre], actuales: Indicadores, eps_ids: tuple[str, ...]
    ) -> tuple[Serie, ...]:
        afiliados = {
            s.codigo: total_medellin(self._repo.indicadores(s)).afiliados for s in disponibles
        }
        meses = {e: self._repo.meses(e) for e in EPS_INCLUIDAS}
        puntos = meses_medellin(list(meses.values()), afiliados)
        medellin = Serie(SERIE_MEDELLIN, ETIQUETA_MEDELLIN, tuple(_punto(p, t) for p, t in puntos))
        return (medellin,) + tuple(
            Serie(e, actuales[e].eps.nombre, tuple(_punto(m.periodo, m.tasa) for m in meses[e]))
            for e in eps_ids
        )

    def _series_motivos(
        self,
        semestre: Semestre,
        total: TotalMedellin,
        actuales: Indicadores,
        eps_ids: tuple[str, ...],
    ) -> tuple[SerieMotivos, ...]:
        por_eps = {e: self._repo.motivos(e, semestre) for e in EPS_INCLUIDAS}
        incompleto = any(
            motivos_incompletos(por_eps[e], actuales[e].reclamos) for e in EPS_INCLUIDAS
        )
        medellin = SerieMotivos(
            SERIE_MEDELLIN,
            ETIQUETA_MEDELLIN,
            _motivos(sumar_motivos(list(por_eps.values())), total.reclamos),
            NOTA_MEDELLIN if incompleto else None,
        )
        return (medellin,) + tuple(
            SerieMotivos(
                e, actuales[e].eps.nombre, _motivos(por_eps[e], actuales[e].reclamos), None
            )
            for e in eps_ids
        )

    def _series_riesgo(
        self,
        semestre: Semestre,
        total: TotalMedellin,
        actuales: Indicadores,
        eps_ids: tuple[str, ...],
    ) -> tuple[SerieRiesgo, ...]:
        por_eps = {e: self._repo.riesgo(e, semestre) for e in EPS_INCLUIDAS}
        incompleto = any(riesgo_incompleto(por_eps[e]) for e in EPS_INCLUIDAS)
        medellin = SerieRiesgo(
            SERIE_MEDELLIN,
            ETIQUETA_MEDELLIN,
            _clasificaciones(sumar_riesgo(list(por_eps.values())), total.reclamos),
            NOTA_MEDELLIN if incompleto else None,
        )
        return (medellin,) + tuple(
            SerieRiesgo(
                e,
                actuales[e].eps.nombre,
                _clasificaciones(por_eps[e], actuales[e].reclamos),
                NOTA_RIESGO_EPS if riesgo_incompleto(por_eps[e]) else None,
            )
            for e in eps_ids
        )
```

### 4.6 `app/http/esquemas.py` (agregar al final)

```python
class VariacionDto(Esquema):
    porcentaje: float
    texto: str
    tendencia: Literal["sube", "baja", "estable"]


class AlcanceDto(Esquema):
    tipo: Literal["medellin", "comparacion"]
    eps: list[str]


class OpcionSemestreDto(Esquema):
    codigo: str
    etiqueta: str


class IndicadorDto(Esquema):
    serie_id: str
    etiqueta: str
    valor: float | None
    texto: str
    reclamos: int | None
    reclamos_texto: str
    afiliados: int
    afiliados_texto: str
    variacion: VariacionDto | None


class PuestoRankingDto(Esquema):
    eps_id: str
    nombre: str
    posicion: int | None
    valor: float | None
    texto: str
    variacion: VariacionDto | None
    elegida: bool


class PuntoDto(Esquema):
    periodo: str
    etiqueta: str
    semestre: str
    valor: float | None
    texto: str


class SerieDto(Esquema):
    serie_id: str
    etiqueta: str
    puntos: list[PuntoDto]


class MotivoPrincipalDto(Esquema):
    codigo: str
    etiqueta: str
    reclamos: int
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


class SerieMotivosDto(Esquema):
    serie_id: str
    etiqueta: str
    principales: list[MotivoPrincipalDto]
    nota: str | None


class ClasificacionRiesgoDto(Esquema):
    clasificacion: Literal["simple", "priorizado", "vital"]
    etiqueta: str
    reclamos: int | None
    reclamos_texto: str
    porcentaje: float | None
    porcentaje_texto: str


class SerieRiesgoDto(Esquema):
    serie_id: str
    etiqueta: str
    clasificaciones: list[ClasificacionRiesgoDto]
    nota: str | None


class PanoramaDto(Esquema):
    alcance: AlcanceDto
    titulo: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: list[OpcionSemestreDto]
    indicadores: list[IndicadorDto]
    ranking: list[PuestoRankingDto]
    series: list[SerieDto]
    motivos: list[SerieMotivosDto]
    riesgo: list[SerieRiesgoDto]


class MetaPanorama(Meta):
    unidad: str


class RespuestaPanorama(Esquema):
    """Respuesta de GET /api/v1/panorama/medellin y /api/v1/panorama/comparacion."""

    data: PanoramaDto
    meta: MetaPanorama
```

### 4.7 `app/http/parametros.py` (crear)

```python
"""Lectura de eps y semestre del panorama con mensajes en español (RF-6 a RF-11)."""

from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.errores import ErrorDominio
from app.http.esquemas import ErrorCampoDto

MENSAJE_EPS_VACIO = "Elige de 1 a 6 EPS."
MENSAJE_EPS_DESCONOCIDA = "Hay una EPS que no existe."
MENSAJE_EPS_REPETIDA = "Hay EPS repetidas."
MENSAJE_SEMESTRE = "El semestre debe tener la forma AAAA-S1 o AAAA-S2."
DETALLE_SEMESTRE_NO_DISPONIBLE = "El semestre pedido no está disponible."


def leer_semestre(texto: str | None) -> tuple[Semestre | None, list[ErrorCampoDto]]:
    """None si no vino; un error si no tiene la forma AAAA-S1 o AAAA-S2 (incluido "")."""
    if texto is None:
        return None, []
    try:
        return Semestre(texto), []
    except ErrorDominio:
        return None, [ErrorCampoDto(campo="query.semestre", mensaje=MENSAJE_SEMESTRE)]


def leer_eps(texto: str | None) -> tuple[tuple[str, ...], list[ErrorCampoDto]]:
    """Ids separados por coma, exactos y en el orden recibido; nunca repite el valor."""
    ids = tuple(texto.split(",")) if texto else ()
    if not ids or "" in ids:
        mensaje = MENSAJE_EPS_VACIO
    elif any(eps_id not in EPS_INCLUIDAS for eps_id in ids):
        mensaje = MENSAJE_EPS_DESCONOCIDA
    elif len(set(ids)) != len(ids):
        mensaje = MENSAJE_EPS_REPETIDA
    else:
        return ids, []
    return (), [ErrorCampoDto(campo="query.eps", mensaje=mensaje)]
```

### 4.8 `app/http/dependencias.py` (crear)

```python
"""Dependencias de FastAPI: entregan el puerto y los servicios a las rutas."""

from fastapi import Request

from app.application.panorama import ServicioPanorama
from app.application.puertos import RepositorioDatos


def obtener_repositorio(request: Request) -> RepositorioDatos:
    return request.app.state.repositorio


def obtener_servicio_panorama(request: Request) -> ServicioPanorama:
    return ServicioPanorama(obtener_repositorio(request))
```

### 4.9 `app/http/rutas/panorama.py` (crear)

Los parámetros se leen de `request.query_params` (Starlette devuelve el último valor si se repite, RF-4a) y se documentan con `openapi_extra`; así FastAPI no valida ni agrega 422, y `eps` figura como `required: true` aunque su ausencia responda el 400 en español (RF-52).

```python
"""Rutas del panorama: leen parámetros, llaman al servicio y traducen la respuesta."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.application.modelos_panorama import Panorama
from app.application.panorama import ServicioPanorama
from app.application.puertos import SemestreNoDisponible
from app.domain.panorama import UNIDAD
from app.http.dependencias import obtener_servicio_panorama
from app.http.errores import respuesta_problema
from app.http.esquemas import MetaPanorama, PanoramaDto, ProblemaDto, RespuestaPanorama
from app.http.parametros import DETALLE_SEMESTRE_NO_DISPONIBLE, leer_eps, leer_semestre

router = APIRouter(prefix="/api/v1/panorama", tags=["panorama"])

CACHE_MEDELLIN = "public, max-age=3600"
CACHE_COMPARACION = "public, max-age=600"
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemaDto, "description": "Solicitud inválida"},
    404: {"model": ProblemaDto, "description": "Semestre no disponible"},
    500: {"model": ProblemaDto, "description": "Error interno"},
}
PARAMETRO_SEMESTRE: dict[str, Any] = {
    "name": "semestre",
    "in": "query",
    "required": False,
    "description": "Semestre AAAA-S1 o AAAA-S2; por defecto, el último disponible.",
    "schema": {"type": "string"},
}
PARAMETRO_EPS: dict[str, Any] = {
    "name": "eps",
    "in": "query",
    "required": True,
    "description": "De 1 a 6 EPS separadas por coma, por ejemplo savia,sura.",
    "schema": {"type": "string"},
}


def _respuesta(panorama: Panorama, request: Request) -> RespuestaPanorama:
    return RespuestaPanorama(
        data=PanoramaDto.model_validate(asdict(panorama)),
        meta=MetaPanorama(datos_hasta=request.app.state.datos_hasta, unidad=UNIDAD),
    )


@router.get(
    "/medellin",
    response_model=RespuestaPanorama,
    responses=RESPUESTAS_ERROR,
    openapi_extra={"parameters": [PARAMETRO_SEMESTRE]},
)
def panorama_medellin(
    request: Request,
    response: Response,
    servicio: ServicioPanorama = Depends(obtener_servicio_panorama),
) -> Any:
    semestre, errores = leer_semestre(request.query_params.get("semestre"))
    if errores:
        return respuesta_problema(400, request.url.path, errores=errores)
    try:
        panorama = servicio.medellin(semestre)
    except SemestreNoDisponible:
        return respuesta_problema(404, request.url.path, detail=DETALLE_SEMESTRE_NO_DISPONIBLE)
    response.headers["Cache-Control"] = CACHE_MEDELLIN
    return _respuesta(panorama, request)


@router.get(
    "/comparacion",
    response_model=RespuestaPanorama,
    responses=RESPUESTAS_ERROR,
    openapi_extra={"parameters": [PARAMETRO_EPS, PARAMETRO_SEMESTRE]},
)
def panorama_comparacion(
    request: Request,
    response: Response,
    servicio: ServicioPanorama = Depends(obtener_servicio_panorama),
) -> Any:
    eps_ids, errores_eps = leer_eps(request.query_params.get("eps"))
    semestre, errores_semestre = leer_semestre(request.query_params.get("semestre"))
    errores = errores_eps + errores_semestre
    if errores:
        return respuesta_problema(400, request.url.path, errores=errores)
    try:
        panorama = servicio.comparar(eps_ids, semestre)
    except SemestreNoDisponible:
        return respuesta_problema(404, request.url.path, detail=DETALLE_SEMESTRE_NO_DISPONIBLE)
    response.headers["Cache-Control"] = CACHE_COMPARACION
    return _respuesta(panorama, request)
```

### 4.10 `app/http/contrato.py` (cambio)

Dentro de `for operacion in operaciones.values():`, como **primera** línea (antes del `for codigo, respuesta ...`):

```python
                operacion.get("responses", {}).pop("422", None)  # el 422 se responde como 400
```

### 4.11 `app/main.py` (cambio)

`from app.http.rutas import panorama, salud` y, después de `app.include_router(salud.router)`, `app.include_router(panorama.router)`.

### 4.12 `tests/fakes.py` (crear)

```python
"""RepositorioDatos falso en memoria para probar el servicio del panorama (spec 004)."""

from dataclasses import dataclass, field

from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.conteos import ConteoMotivo, ConteoMotivoEspecifico, ConteoRiesgo, MesEps
from app.domain.entidades import EPS_INCLUIDAS, Eps, IndicadorEps, Semestre
from app.domain.metadatos import Fuente, Metadatos

NOMBRES = {
    "sura": "EPS Sura",
    "savia": "Savia Salud",
    "salud-total": "Salud Total",
    "nueva-eps": "Nueva EPS",
    "sanitas": "Sanitas",
    "coosalud": "Coosalud",
}
AFILIADOS = 100_000
RECLAMOS_SEMESTRE = 600
RECLAMOS_MES = 100


def periodos(codigo: str) -> list[str]:
    inicio = 1 if codigo.endswith("S1") else 7
    return [f"{codigo[:4]}-{mes:02d}" for mes in range(inicio, inicio + 6)]


@dataclass
class RepositorioFalso:
    """Seis EPS con 100.000 afiliados, 600 reclamos por semestre y 100 por mes.

    reclamos[(semestre, eps_id)] cambia un total; meses_null lleva (periodo, eps_id) en None;
    motivos_de y riesgo_de van por (eps_id, semestre); lo que no está es una tupla vacía.
    """

    codigos: tuple[str, ...] = ("2025-S1", "2026-S1")
    reclamos: dict[tuple[str, str], int | None] = field(default_factory=dict)
    meses_null: set[tuple[str, str]] = field(default_factory=set)
    motivos_de: dict[tuple[str, str], tuple[ConteoMotivo, ...]] = field(default_factory=dict)
    riesgo_de: dict[tuple[str, str], tuple[ConteoRiesgo, ...]] = field(default_factory=dict)

    def _revisar(self, semestre: Semestre) -> None:
        if semestre.codigo not in self.codigos:
            raise SemestreNoDisponible(semestre.codigo)

    def _eps(self, eps_id: str) -> Eps:
        if eps_id not in EPS_INCLUIDAS:
            raise EpsDesconocida(eps_id)
        return Eps(eps_id, NOMBRES[eps_id], AFILIADOS)

    def semestres(self) -> tuple[Semestre, ...]:
        return tuple(Semestre(c) for c in self.codigos)

    def eps(self, semestre: Semestre) -> tuple[Eps, ...]:
        self._revisar(semestre)
        return tuple(self._eps(e) for e in EPS_INCLUIDAS)

    def indicadores(self, semestre: Semestre) -> tuple[IndicadorEps, ...]:
        return tuple(
            IndicadorEps(e, semestre, self.reclamos.get((semestre.codigo, e.id), RECLAMOS_SEMESTRE))
            for e in self.eps(semestre)
        )

    def meses(self, eps_id: str) -> tuple[MesEps, ...]:
        eps = self._eps(eps_id)
        return tuple(
            MesEps(eps, p, None if (p, eps_id) in self.meses_null else RECLAMOS_MES)
            for c in self.codigos
            for p in periodos(c)
        )

    def motivos(self, eps_id: str, semestre: Semestre) -> tuple[ConteoMotivo, ...]:
        self._eps(eps_id)
        self._revisar(semestre)
        return self.motivos_de.get((eps_id, semestre.codigo), ())

    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]:
        return ()

    def riesgo(self, eps_id: str, semestre: Semestre) -> tuple[ConteoRiesgo, ...]:
        self._eps(eps_id)
        self._revisar(semestre)
        return self.riesgo_de.get((eps_id, semestre.codigo), ())

    def metadatos(self) -> Metadatos:
        fuentes = (Fuente("Supersalud", "CC BY 4.0"),)
        return Metadatos("Medellín (05001)", "2025-01", "2026-06", 1000, "2026-12-01", fuentes)
```

Con el falso por defecto: cada EPS tasa 60,0; Medellín 3.600 reclamos, 600.000 afiliados, tasa 60,0; cada mes 10,0; variación `2026-S1` frente a `2025-S1` = `Variacion(0.0, "0,0 %", "estable")`.

## 5. Decisiones

| Decisión | Alternativa descartada | Por qué |
| --- | --- | --- |
| Parámetros leídos de `request.query_params` y documentados con `openapi_extra` | `Query(...)` de FastAPI | Con `Query`, la ausencia de `eps` da "Field required" en inglés y FastAPI agrega 422; RF-6, RF-13 y RF-52 piden lo contrario. |
| El servicio devuelve dataclasses de `app/application/modelos_panorama.py`; la ruta las pasa a DTO con `PanoramaDto.model_validate(asdict(...))` | Que el servicio devuelva los DTO | `application` no puede importar `app.http` (prueba de capas de 003). `asdict` + `validate_by_name=True` evita escribir el mapeo a mano. |
| Servicio en `app/application/panorama.py` | `app/application/servicios/panorama.py` (skill) | Un solo servicio por ahora; sin carpetas vacías (constitución, principio 7). |
| `TotalMedellin` y las sumas en el dominio | Sumar en el servicio | Son reglas con cifras (constitución, principio 4); el chat las reutiliza. |
| Validación de forma (`eps`, `semestre`) en `app/http/parametros.py`; disponibilidad en el servicio | Todo en el servicio | Los mensajes y `campo` son del contrato HTTP; el servicio sigue lanzando `SemestreNoDisponible` y `EpsDesconocida` para el chat. |
| Servicio nuevo por petición en `obtener_servicio_panorama` | Guardarlo en `app.state` | No guarda estado y es barato; permite `dependency_overrides` en pruebas. |
| `MetaPanorama(Meta)` con `unidad` | Cambiar `Meta` | `/salud` no cambia (RF-53). |
| Quitar `422` en `contrato.py` aunque hoy no aparezca | No tocar | Garantía de RF-13/RF-51 si una ruta futura declara parámetros. |

## 6. Pruebas (por RF)

- Dominio (`tests/domain/test_panorama.py`, `test_resumen.py`, `test_formato.py`): RF-22 a RF-25, RF-30, RF-32, RF-34, RF-35, RF-37, RF-39 a RF-43a, RF-47 a RF-49a. Casos exactos en T1 y T2.
- Servicio (`tests/application/test_panorama_servicio.py`, repositorio falso): RF-1 a RF-3, RF-12, RF-18 a RF-49a. Casos en T3 y T4.
- Contrato (`tests/http/test_esquemas.py`): RF-17, RF-21. Caso en T5.
- Parámetros (`tests/http/test_parametros.py`): RF-6 a RF-11. Casos en T6.
- HTTP (`tests/http/test_panorama_http.py`, carpeta de `datos_minimos()`): RF-1 a RF-17, RF-4a, RF-51 a RF-53. Casos en T7.
- Datos reales y privacidad (`tests/http/test_panorama_datos_reales.py`): RF-20, RF-23, RF-27, RF-29, RF-31, RF-34, RF-37, RF-48 a RF-50. Casos en T8.
- Chrome DevTools: no aplica (back). El front verifica con su propia spec.

## 7. Riesgos

- `asdict` + `model_validate` falla si un nombre de campo de dataclass difiere del DTO: se nota en la prueba de T5 (`ValidationError`). Los nombres de 4.4 y 4.6 son idénticos.
- `openapi.json` desactualizado: falla `test_openapi_json_coincide_con_app` (T7 lo regenera).
- La prueba de pureza del dominio lista los módulos: si no se agrega `panorama.py`, falla (T2).
- Las cifras reales cambian si se regeneran los datos: fallan las pruebas de T8 con valores fijos (319,4, 71,5 %…); se actualizan junto con los datos.
- Rendimiento: cada petición recorre seis EPS × 18 meses y los motivos en memoria; es despreciable, sin caché de servidor (fuera de alcance).

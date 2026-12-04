# Plan 005 — Ficha de una EPS y metadatos

Spec: `specs/005-ficha-y-metadatos/spec.md` (aprobada en modo autónomo). Skills: `sdd` siempre; `reglas-de-datos` en dominio y servicios (T1 a T5, T8); `api-fastapi` en HTTP (T6 a T8). La skill `api-fastapi` está desfasada en GZip y alias (ver `MEMORY.md`): ante cualquier diferencia mandan el código actual y este plan.

## 1. Resumen

Reglas puras nuevas: frase de la ficha (`resumen.py`), minúscula inicial (`formato.py`), textos de periodo y fecha, orden de EPS y límites (`metadatos.py`); `principales` acepta también motivos específicos. En `app/application/` las piezas del panorama se vuelven públicas para reutilizarlas; `ServicioFicha` arma la ficha y `armar_metadatos` arma los metadatos, ambos con el puerto `RepositorioDatos` sin cambios. Dos rutas nuevas (`/api/v1/eps/{epsId}`, `/api/v1/metadatos`) traducen a DTO, ponen `Cache-Control` y se regenera `openapi.json`.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `app/domain/formato.py` | modificar | `minuscula_inicial` | RF-19, RF-20 |
| `app/domain/resumen.py` | modificar | `resumen_ficha` | RF-19 a RF-23 |
| `app/domain/panorama.py` | modificar | `principales` genérico (generales y específicos) | RF-13, RF-14, RF-16, RF-24 |
| `app/domain/metadatos.py` | modificar | `texto_periodo`, `texto_fecha`, `ordenar_por_nombre`, `LIMITES` | RF-26, RF-28, RF-31, RF-32 |
| `app/application/panorama.py` | modificar | Piezas públicas reutilizables (sin cambiar el panorama) | RF-10 a RF-17, RF-37 |
| `app/application/ficha.py` | crear | `Ficha` y `ServicioFicha` | RF-1 a RF-3, RF-5, RF-6, RF-10 a RF-24 |
| `app/application/metadatos.py` | crear | Dataclasses y `armar_metadatos` | RF-25 a RF-32 |
| `app/http/esquemas.py` | modificar | DTO de la ficha y de los metadatos | RF-10, RF-25, RF-33, RF-35, RF-36 |
| `app/http/dependencias.py` | modificar | `obtener_servicio_ficha` | RNF-1 |
| `app/http/rutas/ficha.py` | crear | Ruta de la ficha: lee, llama, traduce, cabeceras | RF-1 a RF-9, RF-35 |
| `app/http/rutas/metadatos.py` | crear | Ruta de metadatos | RF-25, RF-33, RF-34, RF-36 |
| `app/main.py` | modificar | Incluir los dos routers | RF-1, RF-25 |
| `openapi.json` | regenerar (T6, T7, T9) | Contrato | RF-35, RF-36 |
| `tests/fakes.py` | modificar | `especificos_de` y `meta` configurables | RNF-6 |
| `tests/domain/test_formato.py`, `test_resumen.py`, `test_panorama.py` | modificar | Reglas nuevas | RNF-2 |
| `tests/domain/test_metadatos.py` | crear | Reglas de metadatos y `LIMITES` exactos | RF-26, RF-28, RF-31, RF-32 |
| `tests/application/test_panorama_servicio.py` | modificar | Piezas públicas | RF-10 |
| `tests/application/test_ficha_servicio.py` | crear | Servicio de la ficha con repositorio falso | RF-3, RF-5, RF-6, RF-10 a RF-24 |
| `tests/application/test_metadatos_servicio.py` | crear | `armar_metadatos` con repositorio falso | RF-26 a RF-32 |
| `tests/http/test_ficha_http.py` | crear | Ruta, errores, caché, OpenAPI de la ficha | RF-1 a RF-9, RF-35 |
| `tests/http/test_metadatos_http.py` | crear | Ruta, caché, OpenAPI de metadatos | RF-25, RF-33, RF-34, RF-36 |
| `tests/http/test_ficha_datos_reales.py` | crear | Cifras reales y privacidad | RF-11 a RF-19, RF-24, RF-26 a RF-33 |
| `docs/proyecto/arquitectura.md` | modificar (T9) | Nombres reales en "Endpoints" y árbol | — |

RF-37 (salud y panorama sin cambios) lo cubren las pruebas existentes de 001 a 004, que deben seguir en verde en cada tarea.

## 3. Interfaces

```python
# app/domain/formato.py
def minuscula_inicial(texto: str) -> str

# app/domain/resumen.py
def resumen_ficha(semestre: Semestre, nombre: str, total: int | None,
                  motivos: Sequence[tuple[str, str]]) -> str  # (etiqueta, porcentaje_texto)

# app/domain/panorama.py
ConteoDeMotivo = TypeVar("ConteoDeMotivo", ConteoMotivo, ConteoMotivoEspecifico)
def principales(conteos: Sequence[ConteoDeMotivo]) -> tuple[ConteoDeMotivo, ...]

# app/domain/metadatos.py
MESES_COMPLETOS: tuple[str, ...]; LIMITES: tuple[str, ...]
def texto_periodo(desde: str, hasta: str) -> str          # ErrorDominio si no son AAAA-MM
def texto_fecha(valor: str) -> str                         # respaldo: el valor tal cual
def ordenar_por_nombre(eps: Sequence[Eps]) -> tuple[Eps, ...]

# app/application/panorama.py (nuevas públicas; las privadas se renombran)
def elegir_semestre(disponibles: Sequence[Semestre], semestre: Semestre | None) -> Semestre
def base_disponible(semestre: Semestre, disponibles: Sequence[Semestre]) -> Semestre | None
def opciones_semestre(disponibles: Sequence[Semestre]) -> tuple[OpcionSemestre, ...]
def indicador_eps(indicador: IndicadorEps, previos: Mapping[str, IndicadorEps]) -> Indicador
def punto(periodo: str, tasa: float | None) -> Punto
def motivos_principales(conteos: Sequence[ConteoDeMotivo], total: int | None) -> tuple[MotivoPrincipal, ...]
def clasificaciones_riesgo(conteos: Sequence[ConteoRiesgo], total: int | None) -> tuple[ClasificacionRiesgo, ...]

# app/application/ficha.py
@dataclass(frozen=True) class Ficha: eps_id, nombre, resumen, semestre, semestre_base,
    semestres_disponibles, indicador, serie, motivos, motivos_especificos, riesgo
class ServicioFicha:
    def __init__(self, repositorio: RepositorioDatos) -> None
    def obtener(self, eps_id: str, semestre: Semestre | None = None) -> Ficha
    # Lanza EpsDesconocida (antes que nada) y SemestreNoDisponible.

# app/application/metadatos.py
@dataclass(frozen=True) class Periodo: desde: str; hasta: str; texto: str
@dataclass(frozen=True) class EpsIncluida: eps_id: str; nombre: str; afiliados: int; afiliados_texto: str
@dataclass(frozen=True) class MetadatosPublicos: territorio, periodo, semestres, afiliados_descargados,
    afiliados_descargados_texto, filas_leidas, filas_leidas_texto, fuentes, eps, limites
def armar_metadatos(repositorio: RepositorioDatos) -> MetadatosPublicos

# app/http/esquemas.py
class FichaDto(Esquema); class RespuestaFicha(Esquema)            # data: FichaDto; meta: MetaPanorama
class PeriodoDto, FuenteDto, EpsIncluidaDto, MetadatosDto(Esquema)
class RespuestaMetadatos(Esquema)                                  # data: MetadatosDto; meta: Meta

# app/http/dependencias.py
def obtener_servicio_ficha(request: Request) -> ServicioFicha

# app/http/rutas/ficha.py     GET /api/v1/eps/{epsId}  -> ficha_eps(request, response, servicio)
# app/http/rutas/metadatos.py GET /api/v1/metadatos    -> obtener_metadatos(request, response, repositorio)
```

## 4. Código de referencia (copiar tal cual)

### 4.1 `app/domain/formato.py` (agregar al final)

```python
def minuscula_inicial(texto: str) -> str:
    return texto[:1].lower() + texto[1:]
```

### 4.2 `app/domain/resumen.py` (cambios)

Cambia la importación de formato a:

```python
from app.domain.formato import formatear_decimal, formatear_entero, minuscula_inicial, redondear
```

Agrega al final:

```python
def resumen_ficha(
    semestre: Semestre, nombre: str, total: int | None, motivos: Sequence[tuple[str, str]]
) -> str:
    """Frase de la ficha (005 RF-19 a RF-22); motivos: (etiqueta, porcentaje_texto)."""
    if total is None:  # RF-21 manda sobre RF-22
        return f"No hay dato de {nombre} en el {semestre.nombre}."
    if total == 0 or not motivos:
        return f"No hay motivos con cifra publicada de {nombre} en el {semestre.nombre}."
    etiqueta, texto = motivos[0]
    frase = (
        f"En el {semestre.nombre}, el {texto} de los reclamos a {nombre} "
        f"fueron por {minuscula_inicial(etiqueta)}"
    )
    if len(motivos) == 1:
        return f"{frase}."
    etiqueta_2, texto_2 = motivos[1]
    return f"{frase} y el {texto_2} por {minuscula_inicial(etiqueta_2)}."
```

### 4.3 `app/domain/panorama.py` (cambios)

1. Agrega `from typing import TypeVar` a las importaciones de la biblioteca estándar.
2. En la importación de `app.domain.conteos`, agrega `ConteoMotivoEspecifico`.
3. Debajo de `MESES = (...)` agrega:

```python
ConteoDeMotivo = TypeVar("ConteoDeMotivo", ConteoMotivo, ConteoMotivoEspecifico)
```

4. Reemplaza solo la línea de la firma de `principales` (el cuerpo no cambia):

```python
def principales(conteos: Sequence[ConteoDeMotivo]) -> tuple[ConteoDeMotivo, ...]:
```

### 4.4 `app/domain/metadatos.py` (archivo completo)

```python
"""Metadatos de los datos publicados: territorio, periodo, fuentes y límites."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.domain.conteos import semestre_de_periodo
from app.domain.entidades import Eps

MESES_COMPLETOS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
# [0-9] y no \d: \d acepta dígitos de otros alfabetos.
_PATRON_FECHA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
LIMITES: tuple[str, ...] = (
    "Solo incluye reclamos de residentes de Medellín a las seis EPS con 1.000 afiliados "
    "o más, en los regímenes contributivo y subsidiado.",
    "Los afiliados son una foto de noviembre de 2026 y se usan para todos los semestres. "
    "Si una EPS ganó o perdió afiliados, el cambio de su tasa se distorsiona.",
    "Los afiliados superan la población que proyecta el DANE para 2026; las tasas sirven "
    "para comparar EPS, no como porcentaje de la población.",
    "Más reclamos puede reflejar peor servicio o más uso del canal de Supersalud.",
    "No se publican conteos de reclamos entre 1 y 4.",
)


@dataclass(frozen=True)
class Fuente:
    nombre: str
    licencia: str


@dataclass(frozen=True)
class Metadatos:
    territorio: str
    desde: str
    hasta: str
    filas_leidas: int
    afiliados_descargados: str
    fuentes: tuple[Fuente, ...]


def _mes_y_anio(periodo: str) -> str:
    semestre_de_periodo(periodo)  # valida AAAA-MM; lanza ErrorDominio
    return f"{MESES_COMPLETOS[int(periodo[5:]) - 1]} de {periodo[:4]}"


def texto_periodo(desde: str, hasta: str) -> str:
    """'Enero de 2025 a junio de 2026' (005 RF-26)."""
    inicio = _mes_y_anio(desde)
    return f"{inicio[:1].upper()}{inicio[1:]} a {_mes_y_anio(hasta)}"


def texto_fecha(valor: str) -> str:
    """'1 de diciembre de 2026' si es AAAA-MM-DD del calendario; si no, el valor (RF-28)."""
    if _PATRON_FECHA.fullmatch(valor) is None:
        return valor
    try:
        fecha = date.fromisoformat(valor)
    except ValueError:
        return valor
    return f"{fecha.day} de {MESES_COMPLETOS[fecha.month - 1]} de {fecha.year}"


def ordenar_por_nombre(eps: Sequence[Eps]) -> tuple[Eps, ...]:
    """Por nombre ascendente sin distinguir mayúsculas (005 RF-31)."""
    return tuple(sorted(eps, key=lambda e: e.nombre.casefold()))
```

Nota: el patrón va antes de `date.fromisoformat` porque desde Python 3.11 esta acepta `"20261201"`.

### 4.5 `app/application/panorama.py` (archivo completo)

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
from app.domain.conteos import ConteoRiesgo, semestre_de_periodo
from app.domain.entidades import EPS_INCLUIDAS, IndicadorEps, Semestre
from app.domain.formato import (
    formatear_conteo,
    formatear_entero,
    formatear_porcentaje,
    formatear_tasa,
)
from app.domain.panorama import (
    ConteoDeMotivo,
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


def elegir_semestre(disponibles: Sequence[Semestre], semestre: Semestre | None) -> Semestre:
    """El pedido si está disponible; sin pedido, el último. Lanza SemestreNoDisponible."""
    if semestre is None:
        return disponibles[-1]
    if semestre not in disponibles:
        raise SemestreNoDisponible(semestre.codigo)
    return semestre


def base_disponible(semestre: Semestre, disponibles: Sequence[Semestre]) -> Semestre | None:
    """El mismo semestre del año anterior si está entre los disponibles (004 RF-20)."""
    return semestre.base if semestre.base in disponibles else None


def opciones_semestre(disponibles: Sequence[Semestre]) -> tuple[OpcionSemestre, ...]:
    """Disponibles del más reciente al más antiguo, con su etiqueta (004 RF-20)."""
    return tuple(OpcionSemestre(s.codigo, etiqueta_semestre(s)) for s in reversed(disponibles))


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


def indicador_eps(indicador: IndicadorEps, previos: Indicadores) -> Indicador:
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


def punto(periodo: str, tasa: float | None) -> Punto:
    return Punto(
        periodo=periodo,
        etiqueta=etiqueta_mes(periodo),
        semestre=semestre_de_periodo(periodo).codigo,
        valor=redondear_tasa(tasa),
        texto=formatear_tasa(tasa),
    )


def motivos_principales(
    conteos: Sequence[ConteoDeMotivo], total: int | None
) -> tuple[MotivoPrincipal, ...]:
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


def clasificaciones_riesgo(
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
        return elegir_semestre(self._repo.semestres(), semestre)

    def _armar(self, semestre: Semestre, eps_ids: tuple[str, ...], tipo: TipoAlcance) -> Panorama:
        disponibles = self._repo.semestres()
        base = base_disponible(semestre, disponibles)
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
            indicador_eps(actuales[e], previos) for e in eps_ids
        )
        return Panorama(
            alcance=Alcance(tipo=tipo, eps=eps_ids),
            titulo=titulo,
            resumen=resumen,
            semestre=semestre.codigo,
            semestre_base=base.codigo if base else None,
            semestres_disponibles=opciones_semestre(disponibles),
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
        medellin = Serie(SERIE_MEDELLIN, ETIQUETA_MEDELLIN, tuple(punto(p, t) for p, t in puntos))
        return (medellin,) + tuple(
            Serie(e, actuales[e].eps.nombre, tuple(punto(m.periodo, m.tasa) for m in meses[e]))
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
            motivos_principales(sumar_motivos(list(por_eps.values())), total.reclamos),
            NOTA_MEDELLIN if incompleto else None,
        )
        return (medellin,) + tuple(
            SerieMotivos(
                e,
                actuales[e].eps.nombre,
                motivos_principales(por_eps[e], actuales[e].reclamos),
                None,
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
            clasificaciones_riesgo(sumar_riesgo(list(por_eps.values())), total.reclamos),
            NOTA_MEDELLIN if incompleto else None,
        )
        return (medellin,) + tuple(
            SerieRiesgo(
                e,
                actuales[e].eps.nombre,
                clasificaciones_riesgo(por_eps[e], actuales[e].reclamos),
                NOTA_RIESGO_EPS if riesgo_incompleto(por_eps[e]) else None,
            )
            for e in eps_ids
        )
```

### 4.6 `app/application/ficha.py` (crear)

```python
"""Servicio de la ficha de una EPS: tendencia, motivos, riesgo y frase (spec 005)."""

from dataclasses import dataclass

from app.application.modelos_panorama import (
    Indicador,
    OpcionSemestre,
    Serie,
    SerieMotivos,
    SerieRiesgo,
)
from app.application.panorama import (
    NOTA_RIESGO_EPS,
    base_disponible,
    clasificaciones_riesgo,
    elegir_semestre,
    indicador_eps,
    motivos_principales,
    opciones_semestre,
    punto,
)
from app.application.puertos import EpsDesconocida, RepositorioDatos
from app.domain.entidades import EPS_INCLUIDAS, Semestre
from app.domain.panorama import riesgo_incompleto
from app.domain.resumen import resumen_ficha


@dataclass(frozen=True)
class Ficha:
    eps_id: str
    nombre: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: tuple[OpcionSemestre, ...]
    indicador: Indicador
    serie: Serie
    motivos: SerieMotivos
    motivos_especificos: SerieMotivos
    riesgo: SerieRiesgo


class ServicioFicha:
    """Arma la ficha de una EPS; recibe el puerto de datos inyectado (RNF-1)."""

    def __init__(self, repositorio: RepositorioDatos) -> None:
        self._repo = repositorio

    def obtener(self, eps_id: str, semestre: Semestre | None = None) -> Ficha:
        if eps_id not in EPS_INCLUIDAS:  # primero la EPS y luego el semestre (RF-6)
            raise EpsDesconocida(eps_id)
        disponibles = self._repo.semestres()
        elegido = elegir_semestre(disponibles, semestre)
        base = base_disponible(elegido, disponibles)
        actual = next(i for i in self._repo.indicadores(elegido) if i.eps.id == eps_id)
        previos = {i.eps.id: i for i in self._repo.indicadores(base)} if base else {}
        nombre = actual.eps.nombre
        total = actual.reclamos
        generales = motivos_principales(self._repo.motivos(eps_id, elegido), total)
        especificos = motivos_principales(self._repo.motivos_especificos(eps_id, elegido), total)
        riesgo = self._repo.riesgo(eps_id, elegido)
        frase = resumen_ficha(
            elegido, nombre, total, [(m.etiqueta, m.porcentaje_texto) for m in generales[:2]]
        )
        return Ficha(
            eps_id=eps_id,
            nombre=nombre,
            resumen=frase,
            semestre=elegido.codigo,
            semestre_base=base.codigo if base else None,
            semestres_disponibles=opciones_semestre(disponibles),
            indicador=indicador_eps(actual, previos),
            serie=Serie(
                eps_id, nombre, tuple(punto(m.periodo, m.tasa) for m in self._repo.meses(eps_id))
            ),
            motivos=SerieMotivos(eps_id, nombre, generales, None),
            motivos_especificos=SerieMotivos(eps_id, nombre, especificos, None),
            riesgo=SerieRiesgo(
                eps_id,
                nombre,
                clasificaciones_riesgo(riesgo, total),
                NOTA_RIESGO_EPS if riesgo_incompleto(riesgo) else None,
            ),
        )
```

### 4.7 `app/application/metadatos.py` (crear)

```python
"""Metadatos públicos para "Sobre el proyecto" (spec 005)."""

from dataclasses import dataclass

from app.application.modelos_panorama import OpcionSemestre
from app.application.panorama import opciones_semestre
from app.application.puertos import RepositorioDatos
from app.domain.formato import formatear_entero
from app.domain.metadatos import (
    LIMITES,
    Fuente,
    ordenar_por_nombre,
    texto_fecha,
    texto_periodo,
)


@dataclass(frozen=True)
class Periodo:
    desde: str
    hasta: str
    texto: str


@dataclass(frozen=True)
class EpsIncluida:
    eps_id: str
    nombre: str
    afiliados: int
    afiliados_texto: str


@dataclass(frozen=True)
class MetadatosPublicos:
    territorio: str
    periodo: Periodo
    semestres: tuple[OpcionSemestre, ...]
    afiliados_descargados: str
    afiliados_descargados_texto: str
    filas_leidas: int
    filas_leidas_texto: str
    fuentes: tuple[Fuente, ...]
    eps: tuple[EpsIncluida, ...]
    limites: tuple[str, ...]


def armar_metadatos(repositorio: RepositorioDatos) -> MetadatosPublicos:
    meta = repositorio.metadatos()
    disponibles = repositorio.semestres()
    eps = ordenar_por_nombre(repositorio.eps(disponibles[-1]))
    return MetadatosPublicos(
        territorio=meta.territorio,
        periodo=Periodo(meta.desde, meta.hasta, texto_periodo(meta.desde, meta.hasta)),
        semestres=opciones_semestre(disponibles),
        afiliados_descargados=meta.afiliados_descargados,
        afiliados_descargados_texto=texto_fecha(meta.afiliados_descargados),
        filas_leidas=meta.filas_leidas,
        filas_leidas_texto=formatear_entero(meta.filas_leidas),
        fuentes=meta.fuentes,
        eps=tuple(
            EpsIncluida(e.id, e.nombre, e.afiliados, formatear_entero(e.afiliados)) for e in eps
        ),
        limites=LIMITES,
    )
```

### 4.8 `app/http/esquemas.py` (agregar al final, T6)

```python
class FichaDto(Esquema):
    eps_id: str
    nombre: str
    resumen: str
    semestre: str
    semestre_base: str | None
    semestres_disponibles: list[OpcionSemestreDto]
    indicador: IndicadorDto
    serie: SerieDto
    motivos: SerieMotivosDto
    motivos_especificos: SerieMotivosDto
    riesgo: SerieRiesgoDto


class RespuestaFicha(Esquema):
    """Respuesta de GET /api/v1/eps/{epsId}."""

    data: FichaDto
    meta: MetaPanorama
```

### 4.9 `app/http/esquemas.py` (agregar al final, T7)

```python
class PeriodoDto(Esquema):
    desde: str
    hasta: str
    texto: str


class FuenteDto(Esquema):
    nombre: str
    licencia: str


class EpsIncluidaDto(Esquema):
    eps_id: str
    nombre: str
    afiliados: int
    afiliados_texto: str


class MetadatosDto(Esquema):
    territorio: str
    periodo: PeriodoDto
    semestres: list[OpcionSemestreDto]
    afiliados_descargados: str
    afiliados_descargados_texto: str
    filas_leidas: int
    filas_leidas_texto: str
    fuentes: list[FuenteDto]
    eps: list[EpsIncluidaDto]
    limites: list[str]


class RespuestaMetadatos(Esquema):
    """Respuesta de GET /api/v1/metadatos."""

    data: MetadatosDto
    meta: Meta
```

### 4.10 `app/http/dependencias.py` (cambios, T6)

Agrega `from app.application.ficha import ServicioFicha` a las importaciones y al final:

```python
def obtener_servicio_ficha(request: Request) -> ServicioFicha:
    return ServicioFicha(obtener_repositorio(request))
```

### 4.11 `app/http/rutas/ficha.py` (crear, T6)

El parámetro de ruta no se declara en la función: se lee de `request.path_params` y se documenta con `openapi_extra`, así el nombre en `openapi.json` es `epsId` y nunca hay 422.

```python
"""Ruta de la ficha de una EPS: lee parámetros, llama al servicio y traduce la respuesta."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.application.ficha import ServicioFicha
from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.panorama import UNIDAD
from app.http.dependencias import obtener_servicio_ficha
from app.http.errores import respuesta_problema
from app.http.esquemas import FichaDto, MetaPanorama, ProblemaDto, RespuestaFicha
from app.http.parametros import DETALLE_SEMESTRE_NO_DISPONIBLE, leer_semestre
from app.http.rutas.panorama import PARAMETRO_SEMESTRE

router = APIRouter(prefix="/api/v1/eps", tags=["ficha"])

CACHE_FICHA = "public, max-age=600"
DETALLE_EPS_NO_EXISTE = "La EPS pedida no existe."
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemaDto, "description": "Solicitud inválida"},
    404: {"model": ProblemaDto, "description": "EPS o semestre no encontrado"},
    500: {"model": ProblemaDto, "description": "Error interno"},
}
PARAMETRO_EPS_ID: dict[str, Any] = {
    "name": "epsId",
    "in": "path",
    "required": True,
    "description": "Identificador de la EPS, por ejemplo savia.",
    "schema": {"type": "string"},
}


@router.get(
    "/{epsId}",
    response_model=RespuestaFicha,
    responses=RESPUESTAS_ERROR,
    openapi_extra={"parameters": [PARAMETRO_EPS_ID, PARAMETRO_SEMESTRE]},
)
def ficha_eps(
    request: Request,
    response: Response,
    servicio: ServicioFicha = Depends(obtener_servicio_ficha),
) -> Any:
    semestre, errores = leer_semestre(request.query_params.get("semestre"))
    if errores:  # RF-4 va antes que RF-3 y RF-5 (RF-6)
        return respuesta_problema(400, request.url.path, errores=errores)
    try:
        ficha = servicio.obtener(request.path_params["epsId"], semestre)
    except EpsDesconocida:
        return respuesta_problema(404, request.url.path, detail=DETALLE_EPS_NO_EXISTE)
    except SemestreNoDisponible:
        return respuesta_problema(404, request.url.path, detail=DETALLE_SEMESTRE_NO_DISPONIBLE)
    response.headers["Cache-Control"] = CACHE_FICHA
    return RespuestaFicha(
        data=FichaDto.model_validate(asdict(ficha)),
        meta=MetaPanorama(datos_hasta=request.app.state.datos_hasta, unidad=UNIDAD),
    )
```

### 4.12 `app/http/rutas/metadatos.py` (crear, T7)

```python
"""Ruta de metadatos: fuentes, licencias, periodo, EPS incluidas y límites."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.application.metadatos import armar_metadatos
from app.application.puertos import RepositorioDatos
from app.http.dependencias import obtener_repositorio
from app.http.esquemas import Meta, MetadatosDto, ProblemaDto, RespuestaMetadatos

router = APIRouter(prefix="/api/v1", tags=["metadatos"])

CACHE_METADATOS = "public, max-age=3600"
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    500: {"model": ProblemaDto, "description": "Error interno"},
}


@router.get("/metadatos", response_model=RespuestaMetadatos, responses=RESPUESTAS_ERROR)
def obtener_metadatos(
    request: Request,
    response: Response,
    repositorio: RepositorioDatos = Depends(obtener_repositorio),
) -> Any:
    info = armar_metadatos(repositorio)
    response.headers["Cache-Control"] = CACHE_METADATOS
    return RespuestaMetadatos(
        data=MetadatosDto.model_validate(asdict(info)),
        meta=Meta(datos_hasta=request.app.state.datos_hasta),
    )
```

### 4.13 `app/main.py` (cambios)

- T6: la importación de rutas pasa a `from app.http.rutas import ficha, panorama, salud` y, después de `app.include_router(panorama.router)`, agrega `app.include_router(ficha.router)`.
- T7: la importación pasa a `from app.http.rutas import ficha, metadatos, panorama, salud` y, después de `app.include_router(ficha.router)`, agrega `app.include_router(metadatos.router)`.

### 4.14 `tests/fakes.py` (cambios, T3)

1. En la importación de `app.domain.conteos` ya están `ConteoMotivoEspecifico`; no cambia.
2. Antes de `@dataclass class RepositorioFalso`, agrega:

```python
def meta_por_defecto() -> Metadatos:
    fuentes = (Fuente("Supersalud", "CC BY 4.0"),)
    return Metadatos("Medellín (05001)", "2025-01", "2026-06", 1000, "2026-12-01", fuentes)
```

3. En el docstring de la clase agrega la línea `especificos_de va por (eps_id, semestre); meta reemplaza los metadatos.` y debajo del campo `riesgo_de` agrega:

```python
    especificos_de: dict[tuple[str, str], tuple[ConteoMotivoEspecifico, ...]] = field(
        default_factory=dict
    )
    meta: Metadatos = field(default_factory=meta_por_defecto)
```

4. Reemplaza los métodos `motivos_especificos` y `metadatos` por:

```python
    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]:
        self._eps(eps_id)
        self._revisar(semestre)
        return self.especificos_de.get((eps_id, semestre.codigo), ())

    def metadatos(self) -> Metadatos:
        return self.meta
```

### 4.15 `docs/proyecto/arquitectura.md` (T9)

| Dónde | Texto actual | Texto nuevo |
| --- | --- | --- |
| Árbol "Back", línea de `app/application/` | `...; ServicioPanorama (panorama.py, modelos_panorama.py); ficha, guía y chat (planeados)` | `...; ServicioPanorama (panorama.py, modelos_panorama.py); ServicioFicha (ficha.py); armar_metadatos (metadatos.py); guía y chat (planeados)` |
| "Endpoints", primer párrafo | `Hoy solo existe \`GET /salud\`; el resto de la tabla es el plan de las specs siguientes.` | `Existen \`GET /salud\`, el panorama, la ficha y los metadatos; \`POST /chat\` es el plan de las specs siguientes.` |
| Fila `GET /panorama/medellin?semestre=` | `PanoramaService.medellin` · `PanoramaResponse` | `ServicioPanorama.medellin` · `RespuestaPanorama` |
| Fila `GET /panorama/comparacion?...` | `PanoramaService.comparar` · `PanoramaResponse` (misma forma) | `ServicioPanorama.comparar` · `RespuestaPanorama` (misma forma) |
| Fila `GET /eps/{epsId}?semestre=` | `FichaEpsService.obtener` · `FichaEpsResponse` | `ServicioFicha.obtener` · `RespuestaFicha` |
| Fila `GET /metadatos` | `CatalogoService.metadatos` · `MetadatosResponse` · errores vacío | `armar_metadatos` · `RespuestaMetadatos` · `500` |
| Debajo de la viñeta "- `eps` acepta de 1 a 6 identificadores; …" | — | nueva viñeta: `- Ficha y metadatos: forma completa y reglas en \`specs/005-ficha-y-metadatos/spec.md\`; la ficha responde 404 si la EPS no existe.` |

## 5. Decisiones

- Piezas del panorama públicas en `app/application/panorama.py` en vez de un módulo nuevo de "piezas": se usan en dos servicios y ya están probadas; mover archivos agrandaría el diff sin ganancia (constitución, principio 7).
- `armar_metadatos` es una función, no una clase de servicio: no tiene estado y solo se usa en una ruta (principio 7). Descartado `CatalogoService` de `arquitectura.md`.
- `principales` se vuelve genérica con un `TypeVar` restringido en vez de duplicarla para motivos específicos (RNF-2).
- `Ficha` vive en `ficha.py` y los modelos de metadatos en `metadatos.py`: son pocos y solo los usa ese módulo; `modelos_panorama.py` no se toca.
- El `epsId` se lee de `request.path_params` y se documenta con `openapi_extra`, como 004 hace con los parámetros de consulta: el nombre en el contrato es `epsId` y FastAPI no valida nada (sin 422). Descartado `Path(alias=...)`, que depende de detalles de FastAPI.
- `PARAMETRO_SEMESTRE` se importa de `app/http/rutas/panorama.py` en vez de copiarse.
- `texto_fecha` aplica primero el patrón y luego `date.fromisoformat` (que desde 3.11 acepta `20261201`), según la aclaración de RF-28.
- `LIMITES` es una constante del dominio con los textos exactos de RF-32 y una prueba de igualdad carácter por carácter.

## 6. Pruebas (resumen por RF; casos exactos en `tasks.md`)

- Dominio (T1, T2): `minuscula_inicial`; las cuatro frases y la precedencia de RF-21; `principales` con específicos; `texto_periodo`, `texto_fecha` (válidas y respaldo), `ordenar_por_nombre`, `LIMITES` exactos.
- Aplicación (T3 a T5): `elegir_semestre`, `base_disponible`, `opciones_semestre`; ficha con repositorio falso (EPS antes que semestre, base, serie, meses `null`, motivos, específicos, frase, total `null` y 0, riesgo con nota); metadatos con repositorio falso (orden, fecha no válida, otro periodo).
- HTTP (T6, T7) con `datos_minimos()`: 200, caché, 400, 404 de EPS y de semestre, precedencia, repetidos, `%2F`, ningún 422, misma forma que el panorama, OpenAPI; metadatos completos e ignorando parámetros.
- Datos reales (T8): valores de RF-11, RF-13, RF-14, RF-19, `2025-S2` y `2025-S1` sin base, Coosalud `71,5 %`, Sanitas solo `simple`, metadatos reales y privacidad para las seis EPS y los tres semestres.
- No hay verificación con Chrome DevTools: es el back.

## 7. Riesgos

- Renombrar las piezas de `panorama.py` rompe 004 si queda un nombre viejo: lo detectan las pruebas de 004 (T3 corre toda la suite).
- `openapi.json` desactualizado: lo detecta `test_openapi_json_coincide_con_app`; T6 y T7 lo regeneran.
- Si `request.url.path` no se decodifica como se espera con `%2F`, falla `test_barra_codificada` de T6: la tarea indica parar y reportar en vez de cambiar la prueba.
- Las cifras reales de la spec se calcularon a mano: si una prueba de T8 falla, se para y se reporta (no se ajustan los valores).
- El mes "noviembre de 2026" de `LIMITES` está pendiente de confirmación de Andrés (spec, D-11).

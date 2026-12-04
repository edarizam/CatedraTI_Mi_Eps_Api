# Plan 003 — ACL de datos

Spec: `specs/003-acl-datos/spec.md` (aprobada). Skills para el implementador: `sdd` y `reglas-de-datos` en todas las tareas; además `api-fastapi` en T2 (puerto) y T9 (arranque). No se usa `agente-chat`.

## 1. Resumen

Se agregan al dominio los meses, motivos, riesgo y metadatos (`conteos.py`, `metadatos.py`), el puerto `RepositorioDatos` con dos errores de consulta en `app/application/puertos.py` y la ACL en `app/infrastructure/datos/`, que lee, valida, revisa la coherencia y traduce los siete archivos a objetos del dominio en memoria.
La validación usa Pydantic, que ya está instalado, con validadores propios de tipo; los mensajes se arman solo con archivo, fila, campo y claves, y se lanzan fuera de cualquier `except`, así que no arrastran el valor recibido. **No se agrega ninguna dependencia.**
`crear_app` carga el repositorio al arrancar y deja `app.state.repositorio`; `/salud` sigue igual, pero toma `hasta` de los metadatos. Se retiran `app/infrastructure/datos/meta.py` y `tests/test_meta.py`.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF / RNF |
| --- | --- | --- | --- |
| `app/domain/conteos.py` | crear | `semestre_de_periodo`, `MesEps`, `Motivo`, `MotivoEspecifico`, `ConteoMotivo`, `ConteoMotivoEspecifico`, `ConteoRiesgo`, `Clasificacion` | RF-18, RF-29, RF-30, RF-37, RNF-3 |
| `app/domain/metadatos.py` | crear | `Fuente`, `Metadatos` | RF-39, RNF-3 |
| `app/application/__init__.py` | crear vacío | Paquete | — |
| `app/application/puertos.py` | crear | `RepositorioDatos` (Protocol), `EpsDesconocida`, `SemestreNoDisponible` | RF-26, RNF-1 |
| `app/infrastructure/datos/catalogo.py` | crear | Etiquetas de motivos generales, `en_oracion`, traducción de la clasificación | RF-33, RF-34, RF-37 |
| `app/infrastructure/datos/errores.py` | crear | `ErrorDatos` | RF-2 a RF-21 |
| `app/infrastructure/datos/esquemas.py` | crear | Modelos Pydantic de cada archivo y texto del tipo esperado | RF-7 |
| `app/infrastructure/datos/lectura.py` | crear | Leer los siete archivos y validar forma y tipos | RF-1 a RF-7, RF-23, RF-24 |
| `app/infrastructure/datos/validacion.py` | crear | Valores por fila y claves repetidas | RF-8 a RF-11 |
| `app/infrastructure/datos/coherencia.py` | crear | Completitud, cruces, sumas y `meta.json` frente a `eps_mes.json` | RF-12 a RF-14, RF-16 a RF-21 |
| `app/infrastructure/datos/repositorio_json.py` | crear | `RepositorioJson`: traduce al dominio, oculta 1 a 4, avisa y responde consultas | RF-1, RF-15, RF-25 a RF-39 |
| `app/infrastructure/datos/meta.py` | modificar (T4) y borrar (T9) | — | D-5 |
| `app/main.py` | modificar | Cargar el repositorio al arrancar | RF-22, RF-40 |
| `tests/datos_prueba.py` | crear | Carpeta de datos mínima y válida para las pruebas | RNF-6 |
| `tests/conftest.py` | modificar | `dir_datos` escribe los siete archivos | RNF-6 |
| `tests/domain/test_conteos.py` | crear | Pruebas de `conteos.py` y `metadatos.py` | RF-18, RF-29, RF-30, RF-39 |
| `tests/domain/test_pureza_dominio.py` | modificar | Lista de módulos del dominio | RNF-3 |
| `tests/application/test_puertos.py` | crear | Errores de consulta, protocolo y capas | RF-26, RNF-1 |
| `tests/infrastructure/test_catalogo.py` | crear | Etiquetas y traducciones | RF-33, RF-37 |
| `tests/infrastructure/test_esquemas_datos.py` | crear | Tipos estrictos | RF-7 |
| `tests/infrastructure/test_lectura.py` | crear | Errores de RF-2 a RF-7 | RF-2 a RF-7 |
| `tests/infrastructure/test_validacion.py` | crear | Errores de RF-8 a RF-11 | RF-8 a RF-11 |
| `tests/infrastructure/test_coherencia.py` | crear | Errores de RF-12 a RF-21 | RF-12 a RF-21 |
| `tests/infrastructure/test_repositorio_json.py` | crear | Semestres, EPS, indicadores, meses, metadatos, memoria | RF-1, RF-15, RF-25 a RF-30, RF-39 |
| `tests/infrastructure/test_repositorio_motivos.py` | crear | Motivos, específicos y riesgo | RF-15, RF-31 a RF-38 |
| `tests/infrastructure/test_datos_reales.py` | crear | Carga de `data/processed/` | Criterios de finalización |
| `tests/infrastructure/test_privacidad_datos.py` | crear | Ningún dato en la salida de un fallo | RF-23, RF-24 |
| `tests/http/test_salud.py` | modificar | Nuevo arranque y prefijo del log | RF-22, RF-40 |
| `tests/test_meta.py` | borrar (T9) | — | D-5 |

`tests/application/` y `tests/infrastructure/` **no** llevan `__init__.py` (igual que `tests/domain/` y `tests/http/`); los nombres de archivo de prueba son únicos en todo `tests/` (por eso `test_esquemas_datos.py` y no `test_esquemas.py`). `tests/datos_prueba.py` se importa como `from datos_prueba import ...`, igual que `rutas_prueba`: pytest pone `tests/` en `sys.path` porque ahí está `conftest.py` sin `__init__.py`.

Orden de importación (sin ciclos): dominio ← `application/puertos` ← `catalogo`, `errores`, `esquemas` ← `lectura` ← `validacion` ← `coherencia` ← `repositorio_json` ← `main`.

## 3. Interfaces (firmas exactas)

### Dominio

```python
# app/domain/conteos.py
Clasificacion = Literal["simple", "priorizado", "vital"]
ORDEN_CLASIFICACION: tuple[Clasificacion, ...] = ("simple", "priorizado", "vital")
def semestre_de_periodo(periodo: str) -> Semestre: ...   # ErrorDominio si no es AAAA-MM (mes 01 a 12)

@dataclass(frozen=True)
class MesEps:            eps: Eps; periodo: str; reclamos: int | None   # semestre y tasa: property
@dataclass(frozen=True)
class Motivo:            codigo: str; etiqueta: str; texto: str
@dataclass(frozen=True)
class MotivoEspecifico:  codigo: str; codigo_general: str; etiqueta: str; texto: str
@dataclass(frozen=True)
class ConteoMotivo:      motivo: Motivo; reclamos: int | None
@dataclass(frozen=True)
class ConteoMotivoEspecifico: motivo: MotivoEspecifico; reclamos: int | None
@dataclass(frozen=True)
class ConteoRiesgo:      clasificacion: Clasificacion; reclamos: int | None

# app/domain/metadatos.py
@dataclass(frozen=True)
class Fuente:     nombre: str; licencia: str
@dataclass(frozen=True)
class Metadatos:  territorio: str; desde: str; hasta: str; filas_leidas: int
                  afiliados_descargados: str; fuentes: tuple[Fuente, ...]
```

### Puerto (`app/application/puertos.py`)

```python
class EpsDesconocida(LookupError):        eps_id: str      # __init__(self, eps_id: str)
class SemestreNoDisponible(LookupError):  semestre: str    # __init__(self, semestre: str)

@runtime_checkable
class RepositorioDatos(Protocol):
    def semestres(self) -> tuple[Semestre, ...]: ...
    def eps(self, semestre: Semestre) -> tuple[Eps, ...]: ...
    def indicadores(self, semestre: Semestre) -> tuple[IndicadorEps, ...]: ...
    def meses(self, eps_id: str) -> tuple[MesEps, ...]: ...
    def motivos(self, eps_id: str, semestre: Semestre) -> tuple[ConteoMotivo, ...]: ...
    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]: ...
    def riesgo(self, eps_id: str, semestre: Semestre) -> tuple[ConteoRiesgo, ...]: ...
    def metadatos(self) -> Metadatos: ...
```

### ACL (`app/infrastructure/datos/`)

```python
# errores.py
class ErrorDatos(Exception): ...

# catalogo.py
OTRO_MOTIVO: str
ETIQUETAS_GENERALES: dict[str, str]
CLASIFICACIONES: dict[str, Clasificacion]
def en_oracion(texto: str) -> str: ...

# esquemas.py
class FilaEpsSemestre, FilaMes, FilaMotivo, FilaMotivoEspecifico, FilaRiesgo, FilaCatalogo,
      FuenteArchivo, MetaArchivo  (BaseModel)
def esperado(campo: str) -> str: ...

# lectura.py
ARCHIVOS: tuple[str, ...]
@dataclass(frozen=True)
class Archivos: eps_semestre: list[FilaEpsSemestre]; eps_mes: list[FilaMes]; motivos: list[FilaMotivo]
                motivos_especificos: list[FilaMotivoEspecifico]; riesgo: list[FilaRiesgo]
                catalogo: list[FilaCatalogo]; meta: MetaArchivo
def leer_archivos(datos_dir: Path) -> Archivos: ...

# validacion.py
def es_semestre(texto: str) -> bool: ...
def es_periodo(texto: str) -> bool: ...
def revisar_valores(a: Archivos) -> None: ...

# coherencia.py
def periodos_de(semestre: str) -> list[str]: ...
def revisar_coherencia(a: Archivos) -> None: ...

# repositorio_json.py
def publicable(archivo: str, fila: int, reclamos: int | None) -> int | None: ...
class RepositorioJson:   # cumple RepositorioDatos
    def __init__(self, archivos: Archivos) -> None: ...
    @classmethod
    def cargar(cls, datos_dir: Path) -> "RepositorioJson": ...
```

### Mensajes exactos

| RF | Mensaje de `ErrorDatos` |
| --- | --- |
| RF-2 | `f"{ruta}: el archivo no existe"` |
| RF-3 | `f"{ruta}: no es JSON válido"` |
| RF-4 | `f"{ruta}: forma inesperada"` |
| RF-5 | `f"{nombre}, fila {i}: la fila no es un objeto"` |
| RF-6 | `f"{nombre}: no tiene filas"` |
| RF-7 | `f"{nombre}, fila {i}, campo '{campo}': falta el campo"` o `...: se esperaba {esperado(base)}`; en meta: `f"meta.json, campo '{campo}': ..."`, con `campo` la ruta completa (`fuentes.1.licencia`, nunca un valor ni una clave inventada) |
| RF-8 a RF-10 | `f"{nombre}, fila {i}, campo '{campo}': valor no válido"`; `"meta.json, campo 'filas_leidas': valor no válido"` |
| RF-11 | `f"{nombre}: las filas {j} y {i} repiten la clave {'/'.join(clave)}"` |
| RF-12 | `f"eps_semestre.json: falta la EPS {eps_id} en el semestre {semestre}"`; `f"eps_mes.json: falta el periodo {periodo} de la EPS {eps_id}"` |
| RF-13 | `f"{nombre}, fila {i}: el semestre {semestre} no está disponible"` |
| RF-14 | `f"motivos_especificos.json, fila {i}: el código {cod_motesp} es del motivo general {del_catalogo} en el catálogo y la fila dice {de_la_fila}"` |
| RF-17 | `f"eps_mes.json: la suma mensual no coincide con el semestre en {eps_id} {semestre}"` |
| RF-18 | `f"eps_mes.json: la suma mensual supera el semestre en {eps_id} {semestre}"` |
| RF-19 | `f"{nombre}: la suma supera el total de la EPS en {eps_id} {semestre}"` |
| RF-20 | `f"motivos_especificos.json: los específicos superan su motivo general {cod} en {eps_id} {semestre}"` |
| RF-21 | `f"meta.json, campo '{campo}': no tiene la forma AAAA-MM"`; `f"meta.json, campo '{campo}': no coincide con el {primer|último} mes de eps_mes.json"` |

| RF | Aviso (`logger.warning` de `repositorio_json`) |
| --- | --- |
| RF-15 | `"%s, fila %d, campo 'reclamos': conteo de 1 a 4 guardado como null"` con `(archivo, fila)` |
| RF-34 | `"%s: el código %s no tiene etiqueta; se usa 'Otro motivo'"` con `(archivo, codigo)`, uno por archivo y código |
| RF-22 | (en `app/main.py`, `logger.error`) `"No se pudo arrancar la API: %s"` con el error |

`EpsDesconocida` dice `"La EPS pedida no existe."` y `SemestreNoDisponible` dice `"El semestre pedido no está disponible."`; el valor va solo en el atributo.

## 4. Algoritmo (código de referencia; copiarlo tal cual)

### `app/domain/conteos.py`

```python
"""Conteos del dominio: meses, motivos y clasificación de riesgo."""

import re
from dataclasses import dataclass
from typing import Literal

from app.domain.entidades import Eps, Semestre
from app.domain.errores import ErrorDominio
from app.domain.reglas import suprimir, tasa_10k

Clasificacion = Literal["simple", "priorizado", "vital"]
ORDEN_CLASIFICACION: tuple[Clasificacion, ...] = ("simple", "priorizado", "vital")

# [0-9] y no \d: \d acepta dígitos de otros alfabetos.
_PATRON_PERIODO = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")


def semestre_de_periodo(periodo: str) -> Semestre:
    if not isinstance(periodo, str) or _PATRON_PERIODO.fullmatch(periodo) is None:
        raise ErrorDominio("El periodo debe tener la forma AAAA-MM.")
    numero = 1 if int(periodo[5:]) <= 6 else 2
    return Semestre(f"{periodo[:4]}-S{numero}")


@dataclass(frozen=True)
class MesEps:
    eps: Eps
    periodo: str
    reclamos: int | None

    def __post_init__(self) -> None:
        semestre_de_periodo(self.periodo)  # valida la forma
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))

    @property
    def semestre(self) -> Semestre:
        return semestre_de_periodo(self.periodo)

    @property
    def tasa(self) -> float | None:
        return tasa_10k(self.reclamos, self.eps.afiliados)


@dataclass(frozen=True)
class Motivo:
    codigo: str
    etiqueta: str
    texto: str


@dataclass(frozen=True)
class MotivoEspecifico:
    codigo: str
    codigo_general: str
    etiqueta: str
    texto: str


@dataclass(frozen=True)
class ConteoMotivo:
    motivo: Motivo
    reclamos: int | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))


@dataclass(frozen=True)
class ConteoMotivoEspecifico:
    motivo: MotivoEspecifico
    reclamos: int | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))


@dataclass(frozen=True)
class ConteoRiesgo:
    clasificacion: Clasificacion
    reclamos: int | None

    def __post_init__(self) -> None:
        if self.clasificacion not in ORDEN_CLASIFICACION:
            raise ErrorDominio("La clasificación debe ser simple, priorizado o vital.")
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))
```

### `app/domain/metadatos.py`

```python
"""Metadatos de los datos publicados: territorio, periodo y fuentes."""

from dataclasses import dataclass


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
```

### `app/application/puertos.py`

```python
"""Puertos de la capa de aplicación y sus errores de consulta."""

from typing import Protocol, runtime_checkable

from app.domain.conteos import ConteoMotivo, ConteoMotivoEspecifico, ConteoRiesgo, MesEps
from app.domain.entidades import Eps, IndicadorEps, Semestre
from app.domain.metadatos import Metadatos


class EpsDesconocida(LookupError):
    """La EPS pedida no es una de las seis. El id va en el atributo, no en el mensaje."""

    def __init__(self, eps_id: str) -> None:
        super().__init__("La EPS pedida no existe.")
        self.eps_id = eps_id


class SemestreNoDisponible(LookupError):
    """El semestre pedido no está en los datos. El código va en el atributo."""

    def __init__(self, semestre: str) -> None:
        super().__init__("El semestre pedido no está disponible.")
        self.semestre = semestre


@runtime_checkable
class RepositorioDatos(Protocol):
    """Datos ya traducidos al dominio. Lanza EpsDesconocida o SemestreNoDisponible."""

    def semestres(self) -> tuple[Semestre, ...]: ...

    def eps(self, semestre: Semestre) -> tuple[Eps, ...]: ...

    def indicadores(self, semestre: Semestre) -> tuple[IndicadorEps, ...]: ...

    def meses(self, eps_id: str) -> tuple[MesEps, ...]: ...

    def motivos(self, eps_id: str, semestre: Semestre) -> tuple[ConteoMotivo, ...]: ...

    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]: ...

    def riesgo(self, eps_id: str, semestre: Semestre) -> tuple[ConteoRiesgo, ...]: ...

    def metadatos(self) -> Metadatos: ...
```

### `app/infrastructure/datos/catalogo.py`

```python
"""Etiquetas cortas de los motivos y traducción de la clasificación de riesgo."""

from app.domain.conteos import Clasificacion

OTRO_MOTIVO = "Otro motivo"

ETIQUETAS_GENERALES: dict[str, str] = {
    "101": "Demora en servicios o entregas",
    "102": "Negación de servicios o medicamentos",
    "103": "Demora en autorizaciones",
    "201": "Demora en la atención médica",
    "202": "Trato del personal de salud",
    "301": "Instalaciones",
    "302": "Logística",
    "401": "Información recibida",
    "402": "Líneas de atención",
    "403": "Trato del personal administrativo",
    "404": "Trámites administrativos",
    "405": "Pago de incapacidades y licencias",
}

CLASIFICACIONES: dict[str, Clasificacion] = {
    "SIMPLE": "simple",
    "PRIORIZADO": "priorizado",
    "RIESGO VITAL": "vital",
}


def en_oracion(texto: str) -> str:
    minusculas = texto.lower()
    return minusculas[:1].upper() + minusculas[1:]
```

### `app/infrastructure/datos/errores.py`

```python
"""Error de carga de data/processed."""


class ErrorDatos(Exception):
    """Los archivos de datos no se pueden usar; la API no arranca."""
```

### `app/infrastructure/datos/esquemas.py`

```python
"""Modelos Pydantic de los archivos de data/processed. Solo la ACL los conoce."""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _entero(valor: object) -> object:
    # type() y no isinstance(): isinstance(True, int) es True. "5" y 5.0 tampoco valen.
    if type(valor) is not int:
        raise ValueError("se esperaba un entero")
    return valor


def _numero(valor: object) -> object:
    if type(valor) not in (int, float):
        raise ValueError("se esperaba un número")
    return valor


def _texto(valor: object) -> object:
    if type(valor) is not str:
        raise ValueError("se esperaba texto")
    return valor


Entero = Annotated[int, BeforeValidator(_entero)]
Numero = Annotated[float, BeforeValidator(_numero)]
Texto = Annotated[str, BeforeValidator(_texto)]


class _Modelo(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class FilaEpsSemestre(_Modelo):
    semestre: Texto
    eps_id: Texto
    eps_nombre: Texto
    reclamos: Entero | None
    afiliados: Entero
    tasa_10k: Numero | None


class FilaMes(_Modelo):
    periodo: Texto
    eps_id: Texto
    reclamos: Entero | None
    tasa_10k: Numero | None


class FilaMotivo(_Modelo):
    semestre: Texto
    eps_id: Texto
    cod_motgen: Texto
    motivo: Texto
    reclamos: Entero | None


class FilaMotivoEspecifico(_Modelo):
    semestre: Texto
    eps_id: Texto
    cod_motgen: Texto
    cod_motesp: Texto
    motivo_especifico: Texto
    reclamos: Entero | None


class FilaRiesgo(_Modelo):
    semestre: Texto
    eps_id: Texto
    clasificacion: Texto
    reclamos: Entero | None


class FilaCatalogo(_Modelo):
    cod_motgen: Texto
    motivo_general: Texto
    cod_motesp: Texto
    motivo_especifico: Texto


class FuenteArchivo(_Modelo):
    nombre: Texto
    licencia: Texto


class MetaArchivo(_Modelo):
    territorio: Texto
    desde: Texto
    hasta: Texto
    filas_leidas: Entero
    afiliados_descargados: Texto
    fuentes: Annotated[list[FuenteArchivo], Field(min_length=1)]


_ESPERADO: dict[str, str] = {
    "reclamos": "entero o null",
    "afiliados": "entero",
    "filas_leidas": "entero",
    "tasa_10k": "número o null",
    "fuentes": "una lista con al menos una fuente con nombre y licencia",
}


def esperado(campo: str) -> str:
    return _ESPERADO.get(campo, "texto")
```

### `app/infrastructure/datos/lectura.py`

```python
"""Lee los siete archivos de data/processed y valida su forma y sus tipos."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.esquemas import (
    FilaCatalogo,
    FilaEpsSemestre,
    FilaMes,
    FilaMotivo,
    FilaMotivoEspecifico,
    FilaRiesgo,
    MetaArchivo,
    esperado,
)

ARCHIVOS: tuple[str, ...] = (
    "eps_semestre.json",
    "eps_mes.json",
    "motivos.json",
    "motivos_especificos.json",
    "riesgo.json",
    "catalogo_motivos.json",
    "meta.json",
)

M = TypeVar("M", bound=BaseModel)


@dataclass(frozen=True)
class Archivos:
    eps_semestre: list[FilaEpsSemestre]
    eps_mes: list[FilaMes]
    motivos: list[FilaMotivo]
    motivos_especificos: list[FilaMotivoEspecifico]
    riesgo: list[FilaRiesgo]
    catalogo: list[FilaCatalogo]
    meta: MetaArchivo


# Regla de privacidad (RF-23, RF-24): todo ErrorDatos se lanza FUERA del bloque except,
# para que no quede encadenado al error original (que puede llevar el valor de entrada).


def _leer_json(ruta: Path) -> object:
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        pass
    raise ErrorDatos(f"{ruta}: no es JSON válido")


def _validar(modelo: type[M], elemento: object, donde: str) -> M:
    try:
        return modelo.model_validate(elemento)
    except ValidationError as error:
        errores = error.errors(include_url=False, include_context=False, include_input=False)
        campo, base = _campo_de(errores[0]["loc"])  # ruta 'fuentes.1.licencia' y nombre base
        if errores[0]["type"] == "missing":
            detalle = "falta el campo"
        else:
            detalle = f"se esperaba {esperado(base)}"
    raise ErrorDatos(f"{donde}, campo '{campo}': {detalle}")


def _filas(ruta: Path, contenido: object, modelo: type[M]) -> list[M]:
    if not isinstance(contenido, list):
        raise ErrorDatos(f"{ruta}: forma inesperada")
    filas: list[M] = []
    for i, elemento in enumerate(contenido):
        if not isinstance(elemento, dict):
            raise ErrorDatos(f"{ruta.name}, fila {i}: la fila no es un objeto")
        filas.append(_validar(modelo, elemento, f"{ruta.name}, fila {i}"))
    return filas


def leer_archivos(datos_dir: Path) -> Archivos:
    rutas = {nombre: datos_dir / nombre for nombre in ARCHIVOS}
    for ruta in rutas.values():  # en el orden de ARCHIVOS (RF-2)
        if not ruta.is_file():
            raise ErrorDatos(f"{ruta}: el archivo no existe")
    crudo = {nombre: _leer_json(ruta) for nombre, ruta in rutas.items()}
    if not isinstance(crudo["meta.json"], dict):
        raise ErrorDatos(f"{rutas['meta.json']}: forma inesperada")

    def filas(nombre: str, modelo: type[M]) -> list[M]:
        return _filas(rutas[nombre], crudo[nombre], modelo)

    archivos = Archivos(
        eps_semestre=filas("eps_semestre.json", FilaEpsSemestre),
        eps_mes=filas("eps_mes.json", FilaMes),
        motivos=filas("motivos.json", FilaMotivo),
        motivos_especificos=filas("motivos_especificos.json", FilaMotivoEspecifico),
        riesgo=filas("riesgo.json", FilaRiesgo),
        catalogo=filas("catalogo_motivos.json", FilaCatalogo),
        meta=_validar(MetaArchivo, crudo["meta.json"], "meta.json"),
    )
    for nombre in ("eps_semestre.json", "catalogo_motivos.json"):
        if not crudo[nombre]:
            raise ErrorDatos(f"{nombre}: no tiene filas")
    return archivos
```

`errores[0]["loc"]` es una tupla como `("reclamos",)` o `("fuentes", 1, "licencia")`. `_campo_de(loc)` devuelve la ruta completa para el mensaje (`fuentes.1.licencia`) y el nombre base (`licencia`) para `esperado()`. Solo usa nombres de campo conocidos del esquema y posiciones; cualquier otra clave que venga del archivo se escribe como `?` (RF-23). Un fallo por falta de campo dice `falta el campo`; uno de tipo dice `se esperaba {esperado(base)}`.

### `app/infrastructure/datos/validacion.py`

```python
"""Revisa los valores de cada fila: EPS, semestres, periodos, conteos y claves repetidas."""

from collections.abc import Sequence

from app.domain.conteos import semestre_de_periodo
from app.domain.entidades import AFILIADOS_MINIMOS, EPS_INCLUIDAS, Semestre
from app.domain.errores import ErrorDominio
from app.infrastructure.datos.catalogo import CLASIFICACIONES
from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.lectura import Archivos


def es_semestre(texto: str) -> bool:
    try:
        Semestre(texto)
    except ErrorDominio:
        return False
    return True


def es_periodo(texto: str) -> bool:
    try:
        semestre_de_periodo(texto)
    except ErrorDominio:
        return False
    return True


def _falla(archivo: str, fila: int, campo: str) -> ErrorDatos:
    return ErrorDatos(f"{archivo}, fila {fila}, campo '{campo}': valor no válido")


def _comunes(archivo: str, fila: int, eps_id: str, reclamos: int | None) -> None:
    if eps_id not in EPS_INCLUIDAS:
        raise _falla(archivo, fila, "eps_id")
    if reclamos is not None and reclamos < 0:
        raise _falla(archivo, fila, "reclamos")


def _semestrales(archivo: str, filas: Sequence) -> None:
    for i, fila in enumerate(filas):
        _comunes(archivo, i, fila.eps_id, fila.reclamos)
        if not es_semestre(fila.semestre):
            raise _falla(archivo, i, "semestre")


def _sin_repetidas(archivo: str, claves: list[tuple[str, ...]]) -> None:
    vistas: dict[tuple[str, ...], int] = {}
    for i, clave in enumerate(claves):
        if clave in vistas:
            raise ErrorDatos(
                f"{archivo}: las filas {vistas[clave]} y {i} "
                f"repiten la clave {'/'.join(clave)}"
            )
        vistas[clave] = i


def revisar_valores(a: Archivos) -> None:
    _semestrales("eps_semestre.json", a.eps_semestre)
    _semestrales("motivos.json", a.motivos)
    _semestrales("motivos_especificos.json", a.motivos_especificos)
    _semestrales("riesgo.json", a.riesgo)
    for i, f in enumerate(a.eps_semestre):
        if f.afiliados < AFILIADOS_MINIMOS:
            raise _falla("eps_semestre.json", i, "afiliados")
    for i, f in enumerate(a.eps_mes):
        _comunes("eps_mes.json", i, f.eps_id, f.reclamos)
        if not es_periodo(f.periodo):
            raise _falla("eps_mes.json", i, "periodo")
    for i, f in enumerate(a.riesgo):
        if f.clasificacion not in CLASIFICACIONES:
            raise _falla("riesgo.json", i, "clasificacion")
    if a.meta.filas_leidas < 0:
        raise ErrorDatos("meta.json, campo 'filas_leidas': valor no válido")
    _sin_repetidas("eps_semestre.json", [(f.semestre, f.eps_id) for f in a.eps_semestre])
    _sin_repetidas("eps_mes.json", [(f.periodo, f.eps_id) for f in a.eps_mes])
    _sin_repetidas("motivos.json", [(f.semestre, f.eps_id, f.cod_motgen) for f in a.motivos])
    _sin_repetidas(
        "motivos_especificos.json",
        [(f.semestre, f.eps_id, f.cod_motesp) for f in a.motivos_especificos],
    )
    _sin_repetidas("riesgo.json", [(f.semestre, f.eps_id, f.clasificacion) for f in a.riesgo])
    _sin_repetidas("catalogo_motivos.json", [(f.cod_motesp,) for f in a.catalogo])
```

### `app/infrastructure/datos/coherencia.py`

```python
"""Revisa que los archivos cuadren entre sí: completos, cruces, sumas y meta.json."""

from collections import defaultdict

from app.domain.conteos import semestre_de_periodo
from app.domain.entidades import EPS_INCLUIDAS
from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.lectura import Archivos
from app.infrastructure.datos.validacion import es_periodo

Totales = dict[tuple[str, str], int | None]  # (semestre, eps_id) -> reclamos del semestre

# Las sumas usan los valores tal como vienen, antes de ocultar los 1 a 4 (RF-16), y los
# mensajes de sumas nunca escriben cifras (RF-23).


def periodos_de(semestre: str) -> list[str]:
    inicio = 1 if semestre.endswith("S1") else 7
    return [f"{semestre[:4]}-{mes:02d}" for mes in range(inicio, inicio + 6)]


def revisar_coherencia(a: Archivos) -> None:
    disponibles = {f.semestre for f in a.eps_semestre}
    _semestres_conocidos(a, disponibles)
    _completos(a, disponibles)
    _cruce_catalogo(a)
    totales: Totales = {(f.semestre, f.eps_id): f.reclamos for f in a.eps_semestre}
    _sumas_mensuales(a, totales)
    _sumas_por_eps(a, totales)
    _sumas_especificos(a)
    _meta(a)


def _no_disponible(archivo: str, fila: int, semestre: str) -> ErrorDatos:
    return ErrorDatos(f"{archivo}, fila {fila}: el semestre {semestre} no está disponible")


def _semestres_conocidos(a: Archivos, disponibles: set[str]) -> None:
    for i, f in enumerate(a.eps_mes):
        semestre = semestre_de_periodo(f.periodo).codigo
        if semestre not in disponibles:
            raise _no_disponible("eps_mes.json", i, semestre)
    for archivo, filas in (
        ("motivos.json", a.motivos),
        ("motivos_especificos.json", a.motivos_especificos),
        ("riesgo.json", a.riesgo),
    ):
        for i, f in enumerate(filas):
            if f.semestre not in disponibles:
                raise _no_disponible(archivo, i, f.semestre)


def _completos(a: Archivos, disponibles: set[str]) -> None:
    claves_semestre = {(f.semestre, f.eps_id) for f in a.eps_semestre}
    claves_mes = {(f.periodo, f.eps_id) for f in a.eps_mes}
    for semestre in sorted(disponibles):
        for eps_id in EPS_INCLUIDAS:
            if (semestre, eps_id) not in claves_semestre:
                raise ErrorDatos(
                    f"eps_semestre.json: falta la EPS {eps_id} en el semestre {semestre}"
                )
            for periodo in periodos_de(semestre):
                if (periodo, eps_id) not in claves_mes:
                    raise ErrorDatos(
                        f"eps_mes.json: falta el periodo {periodo} de la EPS {eps_id}"
                    )


def _cruce_catalogo(a: Archivos) -> None:
    general_de = {f.cod_motesp: f.cod_motgen for f in a.catalogo}
    for i, f in enumerate(a.motivos_especificos):
        del_catalogo = general_de.get(f.cod_motesp)
        if del_catalogo is not None and del_catalogo != f.cod_motgen:
            raise ErrorDatos(
                f"motivos_especificos.json, fila {i}: el código {f.cod_motesp} es del motivo "
                f"general {del_catalogo} en el catálogo y la fila dice {f.cod_motgen}"
            )


def _sumas_mensuales(a: Archivos, totales: Totales) -> None:
    meses: dict[tuple[str, str], list[int | None]] = defaultdict(list)
    for f in a.eps_mes:
        meses[(semestre_de_periodo(f.periodo).codigo, f.eps_id)].append(f.reclamos)
    for (semestre, eps_id), valores in sorted(meses.items()):
        total = totales[(semestre, eps_id)]
        if total is None:
            continue
        publicados = [v for v in valores if v is not None]
        if len(publicados) == len(valores) and sum(publicados) != total:
            raise ErrorDatos(
                "eps_mes.json: la suma mensual no coincide con el semestre "
                f"en {eps_id} {semestre}"
            )
        if sum(publicados) > total:
            raise ErrorDatos(
                f"eps_mes.json: la suma mensual supera el semestre en {eps_id} {semestre}"
            )


def _sumas_por_eps(a: Archivos, totales: Totales) -> None:
    for archivo, filas in (("motivos.json", a.motivos), ("riesgo.json", a.riesgo)):
        sumas: dict[tuple[str, str], int] = defaultdict(int)
        for f in filas:
            if f.reclamos is not None:
                sumas[(f.semestre, f.eps_id)] += f.reclamos
        for (semestre, eps_id), suma in sorted(sumas.items()):
            total = totales.get((semestre, eps_id))
            if total is not None and suma > total:
                raise ErrorDatos(
                    f"{archivo}: la suma supera el total de la EPS en {eps_id} {semestre}"
                )


def _sumas_especificos(a: Archivos) -> None:
    generales = {(f.semestre, f.eps_id, f.cod_motgen): f.reclamos for f in a.motivos}
    sumas: dict[tuple[str, str, str], int] = defaultdict(int)
    for f in a.motivos_especificos:
        if f.reclamos is not None:
            sumas[(f.semestre, f.eps_id, f.cod_motgen)] += f.reclamos
    for (semestre, eps_id, cod), suma in sorted(sumas.items()):
        general = generales.get((semestre, eps_id, cod))  # sin fila del general: no se compara
        if general is not None and suma > general:
            raise ErrorDatos(
                f"motivos_especificos.json: los específicos superan su motivo general {cod} "
                f"en {eps_id} {semestre}"
            )


def _meta(a: Archivos) -> None:
    periodos = sorted(f.periodo for f in a.eps_mes)
    for campo, valor, esperado, cual in (
        ("desde", a.meta.desde, periodos[0], "primer"),
        ("hasta", a.meta.hasta, periodos[-1], "último"),
    ):
        if not es_periodo(valor):
            raise ErrorDatos(f"meta.json, campo '{campo}': no tiene la forma AAAA-MM")
        if valor != esperado:
            raise ErrorDatos(
                f"meta.json, campo '{campo}': no coincide con el {cual} mes de eps_mes.json"
            )
```

### `app/infrastructure/datos/repositorio_json.py` (parte de T7)

```python
"""Adaptador de RepositorioDatos: lee data/processed una vez y lo sirve desde memoria."""

import logging
from pathlib import Path

from app.application.puertos import EpsDesconocida, SemestreNoDisponible
from app.domain.conteos import MesEps, semestre_de_periodo
from app.domain.entidades import EPS_INCLUIDAS, Eps, IndicadorEps, Semestre
from app.domain.metadatos import Fuente, Metadatos
from app.infrastructure.datos.coherencia import revisar_coherencia
from app.infrastructure.datos.lectura import Archivos, leer_archivos
from app.infrastructure.datos.validacion import revisar_valores

logger = logging.getLogger(__name__)


def publicable(archivo: str, fila: int, reclamos: int | None) -> int | None:
    """Un conteo de 1 a 4 se guarda como null y deja un aviso sin el valor (RF-15)."""
    if reclamos is not None and 1 <= reclamos <= 4:
        logger.warning(
            "%s, fila %d, campo 'reclamos': conteo de 1 a 4 guardado como null", archivo, fila
        )
        return None
    return reclamos


class RepositorioJson:
    """Implementa RepositorioDatos con los siete archivos ya validados, en memoria."""

    def __init__(self, archivos: Archivos) -> None:
        codigos = sorted({f.semestre for f in archivos.eps_semestre})
        self._semestres = tuple(Semestre(codigo) for codigo in codigos)
        eps_de: dict[tuple[str, str], Eps] = {}
        reclamos_de: dict[tuple[str, str], int | None] = {}
        for i, f in enumerate(archivos.eps_semestre):
            eps_de[(f.semestre, f.eps_id)] = Eps(f.eps_id, f.eps_nombre, f.afiliados)
            reclamos_de[(f.semestre, f.eps_id)] = publicable("eps_semestre.json", i, f.reclamos)
        self._eps = {
            s.codigo: tuple(eps_de[(s.codigo, eps_id)] for eps_id in EPS_INCLUIDAS)
            for s in self._semestres
        }
        self._indicadores = {
            s.codigo: tuple(
                IndicadorEps(e, s, reclamos_de[(s.codigo, e.id)]) for e in self._eps[s.codigo]
            )
            for s in self._semestres
        }
        meses: dict[str, list[MesEps]] = {eps_id: [] for eps_id in EPS_INCLUIDAS}
        for i, f in enumerate(archivos.eps_mes):
            eps = eps_de[(semestre_de_periodo(f.periodo).codigo, f.eps_id)]
            reclamos = publicable("eps_mes.json", i, f.reclamos)
            meses[f.eps_id].append(MesEps(eps, f.periodo, reclamos))
        self._meses = {
            eps_id: tuple(sorted(lista, key=lambda m: m.periodo))
            for eps_id, lista in meses.items()
        }
        meta = archivos.meta
        self._metadatos = Metadatos(
            territorio=meta.territorio,
            desde=meta.desde,
            hasta=meta.hasta,
            filas_leidas=meta.filas_leidas,
            afiliados_descargados=meta.afiliados_descargados,
            fuentes=tuple(Fuente(x.nombre, x.licencia) for x in meta.fuentes),
        )

    @classmethod
    def cargar(cls, datos_dir: Path) -> "RepositorioJson":
        archivos = leer_archivos(datos_dir)
        revisar_valores(archivos)
        revisar_coherencia(archivos)
        return cls(archivos)

    def _revisar_semestre(self, semestre: Semestre) -> None:
        if semestre not in self._semestres:
            raise SemestreNoDisponible(semestre.codigo)

    def _revisar_eps(self, eps_id: str) -> None:
        if eps_id not in EPS_INCLUIDAS:
            raise EpsDesconocida(eps_id)

    def semestres(self) -> tuple[Semestre, ...]:
        return self._semestres

    def eps(self, semestre: Semestre) -> tuple[Eps, ...]:
        self._revisar_semestre(semestre)
        return self._eps[semestre.codigo]

    def indicadores(self, semestre: Semestre) -> tuple[IndicadorEps, ...]:
        self._revisar_semestre(semestre)
        return self._indicadores[semestre.codigo]

    def meses(self, eps_id: str) -> tuple[MesEps, ...]:
        self._revisar_eps(eps_id)
        return self._meses[eps_id]

    def metadatos(self) -> Metadatos:
        return self._metadatos
```

### `repositorio_json.py`: motivos, específicos y riesgo (T8)

Agregar a los imports `ORDEN_CLASIFICACION`, `ConteoMotivo`, `ConteoMotivoEspecifico`, `ConteoRiesgo`, `Motivo`, `MotivoEspecifico` (de `app.domain.conteos`), `CLASIFICACIONES`, `ETIQUETAS_GENERALES`, `OTRO_MOTIVO`, `en_oracion` (de `app.infrastructure.datos.catalogo`) y `FilaCatalogo`, `FilaMotivo`, `FilaMotivoEspecifico`, `FilaRiesgo` (de `app.infrastructure.datos.esquemas`). Debajo de `publicable`:

```python
Clave = tuple[str, str]  # (eps_id, semestre)


def _orden(reclamos: int | None, codigo: str) -> tuple[bool, int, str]:
    # de más a menos reclamos, empate por código, null al final (RF-31)
    return (reclamos is None, -(reclamos or 0), codigo)


def _avisar_otro(avisados: set[str], archivo: str, codigo: str) -> None:
    if codigo not in avisados:  # un aviso por archivo y código (RF-34)
        avisados.add(codigo)
        logger.warning(
            "%s: el código %s no tiene etiqueta; se usa 'Otro motivo'", archivo, codigo
        )


def construir_motivos(filas: list[FilaMotivo]) -> dict[Clave, tuple[ConteoMotivo, ...]]:
    grupos: dict[Clave, list[ConteoMotivo]] = {}
    avisados: set[str] = set()
    for i, f in enumerate(filas):
        etiqueta = ETIQUETAS_GENERALES.get(f.cod_motgen)
        if etiqueta is None:
            etiqueta = OTRO_MOTIVO
            _avisar_otro(avisados, "motivos.json", f.cod_motgen)
        motivo = Motivo(f.cod_motgen, etiqueta, f.motivo)
        conteo = ConteoMotivo(motivo, publicable("motivos.json", i, f.reclamos))
        grupos.setdefault((f.eps_id, f.semestre), []).append(conteo)
    return {
        clave: tuple(sorted(lista, key=lambda c: _orden(c.reclamos, c.motivo.codigo)))
        for clave, lista in grupos.items()
    }


def construir_especificos(
    filas: list[FilaMotivoEspecifico], catalogo: list[FilaCatalogo]
) -> dict[Clave, tuple[ConteoMotivoEspecifico, ...]]:
    textos = {c.cod_motesp: c.motivo_especifico for c in catalogo}
    grupos: dict[Clave, list[ConteoMotivoEspecifico]] = {}
    avisados: set[str] = set()
    for i, f in enumerate(filas):
        texto_catalogo = textos.get(f.cod_motesp)
        if texto_catalogo is None:
            etiqueta = OTRO_MOTIVO
            _avisar_otro(avisados, "motivos_especificos.json", f.cod_motesp)
        else:
            etiqueta = en_oracion(texto_catalogo)
        # el texto oficial sale de la fila; la etiqueta, del catálogo (RF-32, RF-33)
        motivo = MotivoEspecifico(f.cod_motesp, f.cod_motgen, etiqueta, f.motivo_especifico)
        reclamos = publicable("motivos_especificos.json", i, f.reclamos)
        grupos.setdefault((f.eps_id, f.semestre), []).append(
            ConteoMotivoEspecifico(motivo, reclamos)
        )
    return {
        clave: tuple(sorted(lista, key=lambda c: _orden(c.reclamos, c.motivo.codigo)))
        for clave, lista in grupos.items()
    }


def construir_riesgo(filas: list[FilaRiesgo]) -> dict[Clave, tuple[ConteoRiesgo, ...]]:
    grupos: dict[Clave, list[ConteoRiesgo]] = {}
    for i, f in enumerate(filas):
        conteo = ConteoRiesgo(
            CLASIFICACIONES[f.clasificacion], publicable("riesgo.json", i, f.reclamos)
        )
        grupos.setdefault((f.eps_id, f.semestre), []).append(conteo)
    return {
        clave: tuple(sorted(lista, key=lambda c: ORDEN_CLASIFICACION.index(c.clasificacion)))
        for clave, lista in grupos.items()
    }
```

Al final de `RepositorioJson.__init__`:

```python
        self._motivos = construir_motivos(archivos.motivos)
        self._especificos = construir_especificos(archivos.motivos_especificos, archivos.catalogo)
        self._riesgo = construir_riesgo(archivos.riesgo)
```

Y estos métodos después de `meses`:

```python
    def motivos(self, eps_id: str, semestre: Semestre) -> tuple[ConteoMotivo, ...]:
        self._revisar_eps(eps_id)
        self._revisar_semestre(semestre)
        return self._motivos.get((eps_id, semestre.codigo), ())

    def motivos_especificos(
        self, eps_id: str, semestre: Semestre
    ) -> tuple[ConteoMotivoEspecifico, ...]:
        self._revisar_eps(eps_id)
        self._revisar_semestre(semestre)
        return self._especificos.get((eps_id, semestre.codigo), ())

    def riesgo(self, eps_id: str, semestre: Semestre) -> tuple[ConteoRiesgo, ...]:
        self._revisar_eps(eps_id)
        self._revisar_semestre(semestre)
        return self._riesgo.get((eps_id, semestre.codigo), ())
```

### `app/main.py` (T9)

Reemplazar el import de `meta` por:

```python
from app.infrastructure.datos.errores import ErrorDatos
from app.infrastructure.datos.repositorio_json import RepositorioJson
```

y el bloque de carga de `crear_app` por:

```python
    config = config or Config()
    try:
        repositorio = RepositorioJson.cargar(config.datos_dir)
    except ErrorDatos as error:
        logger.error("No se pudo arrancar la API: %s", error)
        raise

    app = FastAPI(title="Mi EPS en cifras API", version="0.1.0")
    app.state.repositorio = repositorio
    app.state.datos_hasta = repositorio.metadatos().hasta
```

El resto de `crear_app` (middlewares en el mismo orden, `registrar_errores`, router, `_openapi`) no cambia. `app/http/rutas/salud.py` no cambia: sigue leyendo `app.state.datos_hasta`.

### `tests/datos_prueba.py` (T3)

```python
"""Carpeta de datos mínima y válida para las pruebas de la ACL (spec 003)."""

import json
from pathlib import Path
from typing import Any

EPS = ("sura", "savia", "salud-total", "nueva-eps", "sanitas", "coosalud")
NOMBRES = {
    "sura": "EPS Sura",
    "savia": "Savia Salud",
    "salud-total": "Salud Total",
    "nueva-eps": "Nueva EPS",
    "sanitas": "Sanitas",
    "coosalud": "Coosalud",
}
AFILIADOS = 100_000
RECLAMOS_MES = 100
TEXTO_101 = (
    "FALTA DE OPORTUNIDAD EN LA PRESTACIÓN DE TECNOLOGÍAS EN SALUD Y OTROS ELEMENTOS "
    "COMPLEMENTARIOS PARA LA ATENCIÓN DEL USUARIO"
)
TEXTO_102 = (
    "NEGACIÓN DE TECNOLOGÍAS EN SALUD Y OTROS ELEMENTOS COMPLEMENTARIOS PARA LA "
    "ATENCIÓN DEL USUARIO"
)
TEXTO_10101 = "FALTA DE OPORTUNIDAD EN LAS CITAS O CONSULTAS"
TEXTO_10103 = "FALTA DE OPORTUNIDAD EN LA ATENCIÓN EN OTROS SERVICIOS DE SALUD"
TEXTO_10201 = "NEGACIÓN EN LA ASIGNACIÓN DE CITAS O CONSULTAS"


def periodos(semestre: str) -> list[str]:
    inicio = 1 if semestre.endswith("S1") else 7
    return [f"{semestre[:4]}-{mes:02d}" for mes in range(inicio, inicio + 6)]


def _especifico(semestre: str, general: str, codigo: str, texto: str, n: int) -> dict:
    return {
        "semestre": semestre,
        "eps_id": "savia",
        "cod_motgen": general,
        "cod_motesp": codigo,
        "motivo_especifico": texto,
        "reclamos": n,
    }


def datos_minimos(semestres: tuple[str, ...] = ("2026-S1",)) -> dict[str, Any]:
    """Seis EPS con 100 reclamos al mes; motivos, específicos y riesgo solo de Savia."""
    eps_semestre: list[dict] = []
    eps_mes: list[dict] = []
    motivos: list[dict] = []
    especificos: list[dict] = []
    riesgo: list[dict] = []
    for s in semestres:
        for e in EPS:
            eps_semestre.append(
                {
                    "semestre": s,
                    "eps_id": e,
                    "eps_nombre": NOMBRES[e],
                    "reclamos": 6 * RECLAMOS_MES,
                    "afiliados": AFILIADOS,
                    "tasa_10k": 60.0,
                }
            )
        for p in periodos(s):
            for e in EPS:
                eps_mes.append(
                    {"periodo": p, "eps_id": e, "reclamos": RECLAMOS_MES, "tasa_10k": 10.0}
                )
        motivos += [
            {"semestre": s, "eps_id": "savia", "cod_motgen": "102", "motivo": TEXTO_102,
             "reclamos": 200},
            {"semestre": s, "eps_id": "savia", "cod_motgen": "101", "motivo": TEXTO_101,
             "reclamos": 300},
        ]
        especificos += [
            _especifico(s, "101", "10101", TEXTO_10101, 120),
            _especifico(s, "101", "10103", TEXTO_10103, 150),
            _especifico(s, "102", "10201", TEXTO_10201, 90),
        ]
        riesgo += [
            {"semestre": s, "eps_id": "savia", "clasificacion": "RIESGO VITAL", "reclamos": 30},
            {"semestre": s, "eps_id": "savia", "clasificacion": "SIMPLE", "reclamos": 400},
            {"semestre": s, "eps_id": "savia", "clasificacion": "PRIORIZADO", "reclamos": 150},
        ]
    catalogo = [
        {"cod_motgen": "101", "motivo_general": TEXTO_101, "cod_motesp": "10101",
         "motivo_especifico": TEXTO_10101},
        {"cod_motgen": "101", "motivo_general": TEXTO_101, "cod_motesp": "10103",
         "motivo_especifico": TEXTO_10103},
        {"cod_motgen": "102", "motivo_general": TEXTO_102, "cod_motesp": "10201",
         "motivo_especifico": TEXTO_10201},
    ]
    todos = sorted(p for s in semestres for p in periodos(s))
    meta = {
        "territorio": "Medellín (05001)",
        "desde": todos[0],
        "hasta": todos[-1],
        "filas_leidas": 1000,
        "afiliados_descargados": "2026-12-01",
        "fuentes": [
            {"nombre": "Supersalud", "licencia": "CC BY 4.0"},
            {"nombre": "ADRES", "licencia": "CC BY-SA 4.0"},
        ],
    }
    return {
        "eps_semestre.json": eps_semestre,
        "eps_mes.json": eps_mes,
        "motivos.json": motivos,
        "motivos_especificos.json": especificos,
        "riesgo.json": riesgo,
        "catalogo_motivos.json": catalogo,
        "meta.json": meta,
    }


def escribir(carpeta: Path, datos: dict[str, Any]) -> Path:
    for nombre, contenido in datos.items():
        texto = json.dumps(contenido, ensure_ascii=False)
        (carpeta / nombre).write_text(texto, encoding="utf-8")
    return carpeta
```

**Posiciones en `datos_minimos()`** (un solo semestre, `2026-S1`), que usan las pruebas:

| Archivo | Posición → fila |
| --- | --- |
| `eps_semestre.json` | 0 sura, 1 savia, 2 salud-total, 3 nueva-eps, 4 sanitas, 5 coosalud (600 reclamos cada una) |
| `eps_mes.json` | posición = 6 × (mes − 1) + posición de la EPS: 1 = savia `2026-01`, 3 = nueva-eps `2026-01`, 7 = savia `2026-02`, 35 = coosalud `2026-06`; 36 filas |
| `motivos.json` | 0 = savia 102 (200), 1 = savia 101 (300) |
| `motivos_especificos.json` | 0 = 10101 (120), 1 = 10103 (150), 2 = 10201 (90); todos de savia |
| `riesgo.json` | 0 = `RIESGO VITAL` (30), 1 = `SIMPLE` (400), 2 = `PRIORIZADO` (150); todos de savia |
| `catalogo_motivos.json` | 0 = 10101, 1 = 10103, 2 = 10201 |

## 5. Decisiones

| # | Decisión | Alternativa descartada y por qué |
| --- | --- | --- |
| P-1 | La ACL se parte en `errores`, `esquemas`, `lectura`, `validacion`, `coherencia`, `catalogo` y `repositorio_json`; la traducción al dominio vive en `repositorio_json`. | El `mapeadores.py` de la arquitectura: sería un módulo que solo llama constructores. Cada módulo elegido tiene sus propias pruebas de error. |
| P-2 | Tipos con `BeforeValidator` que comprueba `type(valor)`. | `strict=True` de Pydantic: su trato de `bool` y de modelos anidados depende de la versión; `type()` deja explícito que `True`, `"5"` y `5.0` no son enteros. |
| P-3 | Los mensajes salen de `loc` y `type` de `errors(include_input=False)`, y todo `ErrorDatos` se lanza fuera del `except`. | `raise ... from error` o `str(ValidationError)`: muestran `input_value` y la fila (RF-23, RF-24). |
| P-4 | Los valores (EPS, semestre, periodo, negativos, afiliados, clasificación) se revisan después, en `validacion.py`, con un solo mensaje `valor no válido`. | Validadores de Pydantic por campo: mezclarían el error de tipo con el de valor y su texto incluye el valor. |
| P-5 | El dominio suprime 1 a 4 en `__post_init__` (como `IndicadorEps`) y la ACL además avisa en `publicable`. | Solo en la ACL: un objeto del dominio creado en otra parte podría llevar un 3. |
| P-6 | `EpsDesconocida` y `SemestreNoDisponible` heredan de `LookupError`, viven en `app/application/puertos.py` y no repiten el valor en el mensaje. | En infraestructura: los servicios tendrían que importarla. Heredar de `ErrorDominio`: la 004 no podría distinguirlos de un dato roto. |
| P-7 | `RepositorioDatos` es `@runtime_checkable`. | Sin él no se puede probar con `isinstance` que el adaptador cumple el puerto. |
| P-8 | `crear_app` guarda `app.state.repositorio` y `app.state.datos_hasta`; `/salud` no cambia. | Crear ya `app/http/dependencias.py` con `Depends`: lo necesita la 004, no esta spec; sería una capa sin uso. |
| P-9 | `Eps` se crea por semestre con los afiliados de su fila; los meses usan la EPS de su semestre. | Una sola `Eps` por id: rompería si los afiliados cambian por semestre (versión 2 del brief). |
| P-10 | `meses(eps_id)` devuelve todos los meses; filtrar por semestre es de los servicios (`m.semestre`). | `meses(eps_id, semestre)`: la tendencia mensual de la ficha usa los 18 meses. |
| P-11 | `ErrorDatos` pasa a `errores.py` en T4; `meta.py` lo importa de ahí hasta que T9 lo borra. | Borrar `meta.py` en T4: `main.py` y `test_salud.py` fallarían hasta T9. |
| P-12 | Datos de prueba generados por `tests/datos_prueba.py` con `semestre` 2026-S1 y `hasta` 2026-06. | Archivos JSON fijos: cada prueba necesita una variante; y `hasta` 2026-06 mantiene las pruebas HTTP de 001 sin cambios. |
| P-13 | Sin dependencias nuevas. | — |

## 6. Pruebas (entrada → salida esperada)

Los casos exactos están en cada tarea de `tasks.md`. Resumen por RF:

| RF | Caso | Esperado |
| --- | --- | --- |
| RF-1 | Cargar, borrar los siete archivos, consultar | Mismas respuestas |
| RF-2 | Carpeta vacía; faltan `motivos.json` y `meta.json` | `.../eps_semestre.json: el archivo no existe`; `.../motivos.json: el archivo no existe` |
| RF-3 | `{no es json`; bytes `\xff\xfe` | `.../riesgo.json: no es JSON válido` |
| RF-4 | `eps_mes.json` = `{}`; `meta.json` = `[1, 2]` | `.../eps_mes.json: forma inesperada`; `.../meta.json: forma inesperada` |
| RF-5 | `eps_mes.json` posición 2 = `5`, `"x"`, `[]`, `null` | `eps_mes.json, fila 2: la fila no es un objeto` |
| RF-6 | `eps_semestre.json` o `catalogo_motivos.json` = `[]` | `<archivo>: no tiene filas`; `riesgo.json` = `[]` carga |
| RF-7 | `reclamos` `"5"`, `true`, `5.0`; falta `reclamos`; `fuentes: []` | `eps_mes.json, fila 7, campo 'reclamos': se esperaba entero o null`; `... falta el campo`; `meta.json, campo 'fuentes': se esperaba una lista con al menos una fuente con nombre y licencia` |
| RF-8 a RF-10 | `epm`, `2026-S3`, −1, `2026-13`, 999, `VITAL` | `<archivo>, fila N, campo '<campo>': valor no válido` |
| RF-11 | Copia de `eps_mes[3]` al final | `eps_mes.json: las filas 3 y 36 repiten la clave 2026-01/nueva-eps` |
| RF-12 a RF-14 | Falta coosalud; falta `eps_mes[35]`; `2025-07`; `2024-S1`; 10201 con 101 | Mensajes de la sección 3 |
| RF-15, RF-16 | Motivo 202 con 3; motivos 98 + 3 que pasan el total | `null` y aviso sin el 3; error de RF-19 |
| RF-17 a RF-21 | Mes 99; mes `null` + mes 250; motivo 201 con 101; `SIMPLE` 421; 10101 con 151; `hasta` `junio`/`2026-05`; `desde` `2026-02` | Mensajes de la sección 3 |
| RF-22 | Arrancar con carpeta vacía | Registro que empieza con `No se pudo arrancar la API` |
| RF-23, RF-24 | `reclamos: "12345"` y `tasa_10k: 777.7`; mes con 12345 | Ni `12345`, ni `12845`, ni `777.7`, ni `{'`, ni `input_value` en el error, el log y el traceback |
| RF-25 a RF-30 | Semestres en desorden; orden de EPS; `tasa_10k` 999.9; `null`; meses al revés | Ordenados; tasa 60,0 calculada; `null`; meses `2026-01`…`2026-06` |
| RF-26 | `epm`; `2024-S1` | `EpsDesconocida(eps_id="epm")`; `SemestreNoDisponible(semestre="2024-S1")` |
| RF-31 a RF-38 | Datos mínimos | Motivos `101, 102`; específicos `10103, 10101, 10201`; riesgo `simple, priorizado, vital` |
| RF-39, RF-40 | Datos mínimos; `/salud` | Metadatos completos; `version` `2026-06` |
| Datos reales | `data/processed/` | Suma de meses = semestre; ningún `Otro motivo`; Savia 2026-S1 21.736; Nueva EPS y Coosalud 2025-S1 |

No hay verificación con Chrome DevTools: esta spec no cambia la interfaz ni el contrato.

## 7. Riesgos y cómo se notan

| Riesgo | Cómo se nota | Mitigación |
| --- | --- | --- |
| Los datos reales no pasan una regla nueva | Desde T9, `from app.main import app` falla al importar y **todas** las pruebas caen | T10 tiene pruebas directas sobre `data/processed/`; revisé con búsquedas que no hay `null`, que los 37 `cod_motesp` del catálogo son únicos y que Coosalud solo trae `SIMPLE` |
| `BeforeValidator` no se aplica dentro de `Entero \| None` como se espera | Falla `test_reclamos_null_valido` o `test_reclamos_booleano` de T3 | Las pruebas de T3 lo detectan antes de seguir; si falla, para y avisa (no cambies a `strict=True` por tu cuenta) |
| Se lanza un `ErrorDatos` dentro de un `except` | Aparece `During handling of the above exception` en el traceback | Prueba de T4 (`__context__ is None`) y de T10 (privacidad) |
| La ruta temporal de pytest contiene un número buscado | Falso positivo en la prueba de privacidad | Se buscan valores raros (`12345`, `12845`, `777.7`) |
| Las pruebas dependen de las posiciones de `datos_minimos()` | Una prueba modifica la fila equivocada | Tabla de posiciones de la sección 4 |
| Línea de más de 100 caracteres | `ruff check` marca E501 | `uv run ruff format .` y partir cadenas largas con concatenación entre paréntesis |
| `test_pureza_dominio.py` exige la lista exacta de módulos | Falla al crear `conteos.py` | T1 actualiza la lista |
| `docs/proyecto/arquitectura.md` desactualizada | La 004 busca `EstadisticasRepositorio` o `mapeadores.py` | Tarea marcada T-doc al final de `tasks.md` (la hace el orquestador) |

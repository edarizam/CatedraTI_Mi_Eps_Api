# Plan 006 — Guía de reclamo

Spec: `specs/006-guia-reclamo/spec.md` (aprobada en modo autónomo por delegación de Andrés). Skills: `sdd` siempre; `reglas-de-datos` en T1 a T3. No se usan `api-fastapi` ni `agente-chat`: no hay endpoint ni chat en esta spec.

## 1. Resumen

Un módulo nuevo y puro, `app/domain/guia.py`, con la situación (seis datos de sí o no), la fuente normativa, `clasificar_riesgo` (tabla de cuatro filas, plazo y fuentes) y `guia_reclamo` (texto, pasos, canales, soportes, nota, aviso y fuentes con textos fijos). Las pruebas están en `tests/domain/test_guia.py` y la prueba de pureza del dominio suma el módulo. Al final, `docs/proyecto/arquitectura.md` deja de marcar las dos funciones como planeadas. No cambian el contrato, el puerto ni las dependencias.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `app/domain/guia.py` | crear | Situación, fuente normativa, clasificación del riesgo y guía de reclamo | RF-1 a RF-25, RNF-1 a RNF-4 |
| `tests/domain/test_guia.py` | crear | Pruebas de todos los RF de la spec | RF-1 a RF-25, RNF-1 |
| `tests/domain/test_pureza_dominio.py` | modificar | Suma `guia.py` a la lista de módulos y prueba que no usa fecha ni hora | RNF-1 |
| `docs/proyecto/arquitectura.md` | modificar (T4) | Quitar "(planeado)" de las dos funciones y remitir a la spec | Criterio de finalización |

`MEMORY.md` lo actualiza el orquestador al cerrar la spec. Si Juan José no ha resuelto R-1 a R-5, anota exactamente: `R-1 a R-5 de la spec 006 pendientes (Juan José): no desplegar POST /chat con guia_reclamo hasta resolverlas`.

## 3. Interfaces

```python
# app/domain/guia.py
@dataclass(frozen=True)
class FuenteNormativa:
    nombre: str
    enlace: str

CIRCULAR_2023: FuenteNormativa
CIRCULAR_2026: FuenteNormativa
PASO_URGENCIAS: str
CANALES: tuple[str, ...]
SOPORTES: tuple[str, ...]
NOTA: str
AVISO: str

@dataclass(frozen=True)
class Situacion:
    riesgo_vital: bool = False
    menor_de_edad: bool = False
    gestante: bool = False
    adulto_mayor: bool = False
    discapacidad: bool = False
    alto_costo: bool = False          # ErrorDominio si un dato no es bool (RF-6)

@dataclass(frozen=True)
class Riesgo:
    nivel: Clasificacion              # de app.domain.conteos: "simple" | "priorizado" | "vital"
    plazo_horas: int                  # 72 | 48 | 24 | 8
    plazo_texto: str                  # "72 horas"
    fuentes: tuple[FuenteNormativa, ...]

@dataclass(frozen=True)
class GuiaReclamo:
    nivel: Clasificacion
    plazo_horas: int
    plazo_texto: str
    motivo: str | None                # etiqueta del motivo o None
    texto: str
    pasos: tuple[str, ...]
    canales: tuple[str, ...]
    soportes: tuple[str, ...]
    nota: str
    aviso: str
    fuentes: tuple[FuenteNormativa, ...]

def clasificar_riesgo(situacion: Situacion) -> Riesgo
    # ErrorDominio si situacion no es Situacion (RF-6a)
def guia_reclamo(motivo: Motivo | None, situacion: Situacion) -> GuiaReclamo
    # Sin valores por defecto (RF-11a). ErrorDominio si motivo no es None ni Motivo (RF-16)
    # o si situacion no es Situacion (RF-6a, RF-11).
```

## 4. Código de referencia (copiar tal cual en T1 y T2)

### 4.1 `app/domain/guia.py`: parte de T1

```python
"""Clasificación del riesgo de un reclamo y guía para reclamar (spec 006)."""

from dataclasses import dataclass, fields

from app.domain.conteos import Clasificacion
from app.domain.errores import ErrorDominio


@dataclass(frozen=True)
class FuenteNormativa:
    nombre: str
    enlace: str


CIRCULAR_2023 = FuenteNormativa(
    "Circular Externa 2023151000000010-5 de 2023",
    (
        "https://normograma.supersalud.gov.co/compilacion/docs/"
        "circular_supersalud_20231510000000105_2023.htm"
    ),
)
CIRCULAR_2026 = FuenteNormativa(
    "Circular Externa 2026151000000007-5 de 2026 (reseña de ConsultorSalud)",
    "https://consultorsalud.com/riesgo-vital-ninos-reclamos-adolescentes/",
)


@dataclass(frozen=True)
class Situacion:
    riesgo_vital: bool = False
    menor_de_edad: bool = False
    gestante: bool = False
    adulto_mayor: bool = False
    discapacidad: bool = False
    alto_costo: bool = False

    def __post_init__(self) -> None:
        for campo in fields(self):
            if not isinstance(getattr(self, campo.name), bool):
                raise ErrorDominio("Cada dato de la situación debe ser sí o no.")


@dataclass(frozen=True)
class Riesgo:
    nivel: Clasificacion
    plazo_horas: int
    plazo_texto: str
    fuentes: tuple[FuenteNormativa, ...]


def _situacion_valida(situacion: object) -> Situacion:
    if not isinstance(situacion, Situacion):
        raise ErrorDominio("La situación debe ser una situación del dominio.")
    return situacion


def _nivel_y_plazo(situacion: Situacion) -> tuple[Clasificacion, int]:
    """Primera fila de la tabla de riesgo que se cumple (RF-1 a RF-4)."""
    if situacion.riesgo_vital and situacion.menor_de_edad:
        return "vital", 8
    if situacion.riesgo_vital:
        return "vital", 24
    if (
        situacion.menor_de_edad
        or situacion.gestante
        or situacion.adulto_mayor
        or situacion.discapacidad
        or situacion.alto_costo
    ):
        return "priorizado", 48
    return "simple", 72


def clasificar_riesgo(situacion: Situacion) -> Riesgo:
    nivel, horas = _nivel_y_plazo(_situacion_valida(situacion))
    fuentes = (CIRCULAR_2023, CIRCULAR_2026) if horas == 8 else (CIRCULAR_2023,)
    return Riesgo(nivel, horas, f"{horas} horas", fuentes)
```

### 4.2 `app/domain/guia.py`: parte de T2

Cambia la importación de `conteos` por `from app.domain.conteos import Clasificacion, Motivo`. Agrega estas constantes **después de `CIRCULAR_2026`**:

```python
PASO_URGENCIAS = "Acudir primero a urgencias."
CANALES: tuple[str, ...] = ("Canales de atención de la EPS", "Supersalud")
SOPORTES: tuple[str, ...] = ("Número de radicado del reclamo ante la EPS",)
NOTA = (
    "Si hay riesgo para la vida o la integridad, acudir primero a urgencias, "
    "sin esperar el plazo del reclamo. "
    "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, "
    "24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. "
    "Sin riesgo vital, es priorizado si la persona afectada es menor de edad, gestante, "
    "adulta mayor, tiene alguna discapacidad o una enfermedad de alto costo."
)
AVISO = (
    "La clasificación es una aproximación: la clasificación final la hace la EPS "
    "o Supersalud. Esta guía orienta y no es consejo médico ni asesoría legal."
)
# Plazo en horas -> cómo se nombra el nivel en la frase de RF-12.
_DESCRIPCION: dict[int, str] = {
    8: "de riesgo vital de un menor de edad",
    24: "de riesgo vital",
    48: "priorizado",
    72: "simple",
}
```

Agrega esta clase **después de `Riesgo`**:

```python
@dataclass(frozen=True)
class GuiaReclamo:
    nivel: Clasificacion
    plazo_horas: int
    plazo_texto: str
    motivo: str | None
    texto: str
    pasos: tuple[str, ...]
    canales: tuple[str, ...]
    soportes: tuple[str, ...]
    nota: str
    aviso: str
    fuentes: tuple[FuenteNormativa, ...]
```

Agrega esta función **al final del archivo**:

```python
def guia_reclamo(motivo: Motivo | None, situacion: Situacion) -> GuiaReclamo:
    if motivo is not None and not isinstance(motivo, Motivo):
        raise ErrorDominio("El motivo debe ser un motivo general del dominio.")
    riesgo = clasificar_riesgo(situacion)
    texto = (
        f"El caso se aproxima a un reclamo {_DESCRIPCION[riesgo.plazo_horas]}: "
        f"para ese nivel, el plazo de la EPS para resolverlo es de {riesgo.plazo_texto}."
    )
    etiqueta = None if motivo is None else motivo.etiqueta
    if etiqueta is not None:
        texto = f"Motivo del reclamo: {etiqueta}. {texto}"
    pasos: tuple[str, ...] = (
        "Presentar el reclamo ante la EPS por sus canales de atención.",
        "Guardar el número de radicado que entregue la EPS.",
        f"Si la EPS no resuelve el reclamo en {riesgo.plazo_texto}, escalarlo ante Supersalud.",
    )
    if riesgo.nivel == "vital":
        pasos = (PASO_URGENCIAS, *pasos)
    return GuiaReclamo(
        nivel=riesgo.nivel,
        plazo_horas=riesgo.plazo_horas,
        plazo_texto=riesgo.plazo_texto,
        motivo=etiqueta,
        texto=texto,
        pasos=pasos,
        canales=CANALES,
        soportes=SOPORTES,
        nota=NOTA,
        aviso=AVISO,
        fuentes=(CIRCULAR_2023, CIRCULAR_2026),
    )
```

## 5. Algoritmo

```
clasificar_riesgo(s):
  si s no es Situacion -> ErrorDominio
  fila 1: riesgo_vital y menor_de_edad -> (vital, 8)
  fila 2: riesgo_vital                 -> (vital, 24)
  fila 3: cualquiera de los otros cinco -> (priorizado, 48)
  fila 4: ninguno                      -> (simple, 72)
  fuentes = [2023] + [2026 si 8 horas]
guia_reclamo(m, s):
  si m no es None ni Motivo -> ErrorDominio   (se valida antes que la situación)
  r = clasificar_riesgo(s)
  texto = frase de _DESCRIPCION[r.plazo_horas] (+ prefijo "Motivo del reclamo: <etiqueta>. ")
  pasos = 3 fijos con r.plazo_texto; en vital, "Acudir primero a urgencias." delante
  canales, soportes, nota, aviso constantes; fuentes = [2023, 2026] siempre
```

## 6. Decisiones

| Decisión | Alternativa descartada | Por qué |
| --- | --- | --- |
| Módulo propio `app/domain/guia.py` | Ponerlo en `conteos.py` o `reglas.py` | Una responsabilidad por módulo (constitución, principio 7); `conteos.py` es de datos. |
| `FuenteNormativa(nombre, enlace)` nueva | Reutilizar `metadatos.Fuente(nombre, licencia)` | Otra forma y otro significado; reutilizarla obligaría a meter el enlace en `licencia`. |
| `GuiaReclamo` plana (repite nivel y plazos) | Guardar un `Riesgo` dentro | Las fuentes de la guía (siempre dos) no son las del riesgo (RF-9 frente a RF-23); plana es más simple para la herramienta de 007. |
| Frase elegida por `plazo_horas` (`_DESCRIPCION`) | Guardar el número de fila en `Riesgo` | El plazo ya identifica la fila de forma única (8, 24, 48, 72); no hace falta otro campo. |
| `isinstance(valor, bool)` en `Situacion` | Convertir `1` o `"si"` a `bool` | RF-6 pide rechazar; convertir ocultaría errores de la herramienta del chat. |
| Reutilizar `Clasificacion` y `Motivo` de `conteos.py` y `ErrorDominio` | Tipos o errores nuevos | RNF-4. |
| Validar el motivo antes que la situación | Al revés | Ambos dan `ErrorDominio`; el orden solo importa si los dos son inválidos y no lo fija la spec. |
| Pruebas con textos literales | Comparar contra las constantes del módulo | Con literales, un cambio de texto rompe la prueba (RF-12 y RF-17 a RF-22 piden textos exactos). |
| Sin exportar nada en `app/domain/__init__.py` | Reexportar | Hoy está vacío; se importa desde el módulo, igual que el resto del dominio. |

## 7. Pruebas (todas en `tests/domain/test_guia.py`, salvo pureza)

| RF | Caso → esperado |
| --- | --- |
| RF-1 a RF-4 | Las cuatro filas de la tabla y las diez filas de "Casos límite" → nivel y plazo de la spec. |
| RF-1 a RF-4, RF-7 | Las 64 combinaciones contra la tabla; conteo por plazo `{8: 16, 24: 16, 48: 31, 72: 1}`. |
| RF-5 | `Situacion()` tiene los seis datos en `False` y da `("simple", 72)`. |
| RF-6 | `Situacion(gestante=None)`, `Situacion(gestante=1)` y `Situacion(gestante="si")` → `ErrorDominio`. |
| RF-6a, RF-11 | `clasificar_riesgo` y `guia_reclamo(None, ·)` con `None`, `{}` y `"vital"` → `ErrorDominio`. |
| RF-8 | `"8 horas"`, `"24 horas"`, `"48 horas"`, `"72 horas"`. |
| RF-9, RF-10 | Con 8 horas → `[F2023, F2026]` exactas; con 24, 48 y 72 → `[F2023]`. |
| RF-11 | En las 64 combinaciones, la guía tiene el mismo nivel, `plazo_horas` y `plazo_texto` que `clasificar_riesgo`. |
| RF-11a | Parámetros `["motivo", "situacion"]` sin valores por defecto; `guia_reclamo(SIMPLE)` y `guia_reclamo(situacion=SIMPLE)` → `TypeError`; `guia_reclamo(None, SIMPLE).motivo is None`. |
| RF-12 a RF-14 | Las cuatro frases; el ejemplo con `102`; el de `102` con vital y menor de edad; `"Otro motivo"`. |
| RF-15 | Con `102` y `405`, la guía es igual a la sin motivo salvo `motivo` y `texto`. |
| RF-16 | Motivo `"102"` y `MotivoEspecifico` → `ErrorDominio`. |
| RF-17, RF-18 | Pasos exactos de las cuatro filas. |
| RF-19 a RF-23 | `canales`, `soportes`, `nota`, `aviso` y `fuentes` exactos en las cuatro filas. |
| RF-21, RF-18 | En las 64: la `nota` empieza con la frase de urgencias; en vital el primer paso es `"Acudir primero a urgencias."` y fuera de vital ese paso no está. |
| RF-24, RF-25 | En las 64, sin motivo: sin palabras prohibidas, sin `http`, sin `@` y sin números distintos de 72, 48, 24 y 8. |
| RNF-1 | `Situacion`, `Riesgo` y `GuiaReclamo` congeladas (`FrozenInstanceError`); `guia.py` en la lista de módulos de pureza; `guia.py` no importa `datetime` ni `time`. |

No hay nada que verificar con Chrome DevTools: no hay endpoint ni front en esta spec.

## 8. Riesgos

- **Textos largos en las pruebas (E501).** Se escriben con concatenación implícita entre paréntesis; el texto resultante debe ser idéntico. Si falla una igualdad de texto, se compara carácter por carácter con la spec antes de tocar nada.
- **Prueba de las 64 combinaciones tautológica.** La función esperada de la prueba replica la tabla; el conteo por plazo (16, 16, 31, 1) la contrasta de forma independiente.
- **Revisión de Juan José (R-1 a R-5).** Si cambia la tabla, el cambio entra por `/sdd-change` y cambian `_nivel_y_plazo`, `NOTA` y sus pruebas. Se nota en `MEMORY.md` (texto del criterio de finalización).
- **`ruff format` reacomoda las cadenas partidas.** VERIFICAR corre `ruff format .` antes del chequeo; las cadenas no cambian de contenido.

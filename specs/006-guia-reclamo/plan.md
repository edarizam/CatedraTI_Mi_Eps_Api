# Plan 006 — Guía de reclamo

Spec: `specs/006-guia-reclamo/spec.md` (aprobada en modo autónomo por delegación de Andrés). Skills: `sdd` siempre; `reglas-de-datos` en T1 a T3. No se usan `api-fastapi` ni `agente-chat`: no hay endpoint ni chat en esta spec.

**Cambio del 4 de diciembre de 2026 (R-1 a R-5 resueltas por Juan José):** ver la sección 9, que manda sobre los textos de la sección 4. Tareas T5 a T9.

**Segundo cambio del 4 de diciembre de 2026 (R-6, rápido deterioro):** ver la sección 10, que manda sobre `NOTA` y la descripción de `riesgo_vital` de la sección 9.3. Tarea T10.

## 1. Resumen

Un módulo nuevo y puro, `app/domain/guia.py`, con la situación (seis datos de sí o no), la fuente normativa, `clasificar_riesgo` (tabla de cuatro filas, plazo y fuentes) y `guia_reclamo` (texto, pasos, canales, soportes, nota, aviso y fuentes con textos fijos). Las pruebas están en `tests/domain/test_guia.py` y la prueba de pureza del dominio suma el módulo. Al final, `docs/proyecto/arquitectura.md` deja de marcar las dos funciones como planeadas. No cambian el contrato, el puerto ni las dependencias.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `app/domain/guia.py` | crear | Situación, fuente normativa, clasificación del riesgo y guía de reclamo | RF-1 a RF-25, RNF-1 a RNF-4 |
| `tests/domain/test_guia.py` | crear | Pruebas de todos los RF de la spec | RF-1 a RF-25, RNF-1 |
| `tests/domain/test_pureza_dominio.py` | modificar | Suma `guia.py` a la lista de módulos y prueba que no usa fecha ni hora | RNF-1 |
| `docs/proyecto/arquitectura.md` | modificar (T4) | Quitar "(planeado)" de las dos funciones y remitir a la spec | Criterio de finalización |

`MEMORY.md` lo actualiza el orquestador al cerrar la spec. Si Juan José no ha resuelto R-1 a R-5, anota exactamente: `R-1 a R-5 de la spec 006 pendientes (Juan José): no desplegar POST /chat con guia_reclamo hasta resolverlas`. (Resueltas el 4 de diciembre de 2026: el orquestador borra esa línea; ver sección 9.)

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

Textos originales de T1 y T2. `CIRCULAR_2026` y `NOTA` cambian el 4 de diciembre de 2026: los vigentes están en la sección 9.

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
- **Revisión de Juan José (R-1 a R-5).** Si cambia la tabla, el cambio entra por `/sdd-change` y cambian `_nivel_y_plazo`, `NOTA` y sus pruebas. Se nota en `MEMORY.md` (texto del criterio de finalización). Resuelta el 4 de diciembre de 2026 sin cambiar la tabla: sección 9.
- **`ruff format` reacomoda las cadenas partidas.** VERIFICAR corre `ruff format .` antes del chequeo; las cadenas no cambian de contenido.

## 9. Cambio del 4 de diciembre de 2026 (R-1 a R-5, `/sdd-change`)

### 9.1 Resumen

Juan José resolvió R-1 a R-5. Cambian solo textos: la fuente F-2026 (nombre y enlace oficial), la `nota` de la guía y la descripción de `riesgo_vital` que el chat le da al modelo (RF-26a de la spec 007, A-9). La tabla de riesgo, los niveles, los plazos, los pasos, el aviso, las firmas y el contrato HTTP no cambian. Los documentos dejan de decir que la tabla está pendiente de revisión y dicen "menor de edad" en lugar de "niño".

Skills: `sdd` en todas las tareas; `reglas-de-datos` en T5, T6 y T8; `agente-chat` en T7. No se usa `api-fastapi`.

### 9.2 Archivos

| Archivo | Acción | Única responsabilidad del cambio | RF | Tarea |
| --- | --- | --- | --- | --- |
| `app/domain/guia.py` | modificar | `CIRCULAR_2026` con nombre y enlace nuevos | RF-9, RF-10, RF-23 | T5 |
| `tests/domain/test_guia.py` | modificar | Constante `F2026` con los valores nuevos | RF-9, RF-10, RF-23 | T5 |
| `tests/application/test_respuesta_chat.py` | modificar | Constante `C26` con el nombre nuevo | RF-31 (007) | T5 |
| `app/domain/guia.py` | modificar | `NOTA` nueva | RF-21, RF-24, RF-25 | T6 |
| `tests/domain/test_guia.py` | modificar | Constante `NOTA` nueva (`URGENCIAS` no cambia) | RF-21 | T6 |
| `app/application/herramientas_chat.py` | modificar | Descripción de `riesgo_vital` en `_DESCRIPCIONES_SITUACION` | RF-26a (007) | T7 |
| `tests/application/test_herramientas_chat_args.py` | modificar | Prueba nueva `test_esquema_guia_descripciones` | RF-26a (007) | T7 |
| `docs/proyecto/arquitectura.md`, `docs/proyecto/resumen.md`, `.claude/skills/reglas-de-datos/SKILL.md` | modificar | Quitar "pendiente de revisión", "niño" → "menor de edad", enlace oficial de F-2026 | Criterios de finalización | T8 |
| (ninguno) | verificar | Suite, ruff, búsqueda de "consultorsalud", `openapi.json` sin cambios | Todos | T9 |

Búsqueda hecha al planear: solo `tests/domain/test_guia.py` y `tests/application/test_respuesta_chat.py` copian el nombre de F-2026, y solo `tests/domain/test_guia.py` copia la `nota` (`test_respuesta_chat.py` usa `GUIA.nota`, calculada). Ninguna prueba compara hoy las descripciones de la situación. `openapi.json` no incluye las herramientas del chat. `MEMORY.md` (línea de R-1 a R-5 y la pendiente "Revisar la tabla de riesgo…") y la casilla de `tareas/juanjose.md` los edita el orquestador, no el implementador.

### 9.3 Textos nuevos (literales; vienen de la spec)

- F-2026: nombre `"Circular Externa 2026151000000007-5 de 2026"`; enlace `"https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf"` (spec 006, Definiciones).
- `NOTA`: texto de RF-21 de la spec 006.
- Descripción de `riesgo_vital`: texto de RF-26a de la spec 007.

Código partido para cumplir E501 (línea de 100), tal como lo copian las tareas:

```python
CIRCULAR_2026 = FuenteNormativa(
    "Circular Externa 2026151000000007-5 de 2026",
    (
        "https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/"
        "CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf"
    ),
)
```

```python
NOTA = (
    "Si hay riesgo para la vida o la integridad, acudir primero a urgencias, "
    "sin esperar el plazo del reclamo. "
    "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, "
    "24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. "
    "Los plazos se cuentan en horas corridas (incluye noches y fines de semana) "
    "desde que radicas el reclamo. "
    "Sin riesgo vital, es priorizado si hay un riesgo para la integridad que no es "
    "inminente o si la persona afectada pertenece a una población vulnerable, por "
    "ejemplo, si es menor de edad, gestante, adulta mayor, tiene alguna discapacidad "
    "o una enfermedad de alto costo. "
    "En menores de edad, cuentan siempre como riesgo vital, entre otros, los "
    "trasplantados y quienes tienen enfermedades cardiovasculares, cáncer, "
    "enfermedades huérfanas, enfermedades respiratorias crónicas o VIH."
)
```

```python
    "riesgo_vital": (
        "La situación pone en riesgo inminente la vida o la integridad (incluye perder "
        "un miembro u órgano o dolor extremo). En menores de edad cuentan siempre como "
        "riesgo vital, entre otros, los trasplantados y quienes tienen enfermedades "
        "cardiovasculares, cáncer, enfermedades huérfanas, enfermedades respiratorias "
        "crónicas o VIH."
    ),
```

### 9.4 Decisiones

| Decisión | Alternativa descartada | Por qué |
| --- | --- | --- |
| La tarea de la descripción de `riesgo_vital` (RF-26a de 007) va en `tasks.md` de 006 | Abrir tareas nuevas en `tasks.md` de 007 | Es parte del mismo `/sdd-change` y del mismo pull request; un solo lugar para seguirlo. `plan.md` de 007 (3.2.1) remite a T7. |
| Una tarea por texto (fuente, nota, descripción) | Un solo cambio con todo | Cada tarea deja la suite en verde por sí sola y el fallo, si lo hay, queda acotado. |
| La prueba de T7 compara las seis descripciones | Solo la de `riesgo_vital` | RF-26a pide también que las otras cinco no cambien. |
| Las pruebas siguen copiando los textos literales | Compararlas con las constantes | Decisión vigente del plan (sección 6). |
| Sin pruebas nuevas en `test_guia.py` | Una prueba por frase nueva de la nota | `test_partes_fijas` compara la nota completa en las cuatro filas y las pruebas de T3 recorren las 64 combinaciones (RF-24, RF-25); los casos límite nuevos ya los cubren `test_tabla_de_riesgo` y `test_casos_limite`. |

### 9.5 Pruebas

| RF | Caso → esperado |
| --- | --- |
| RF-9, RF-10 | `test_fuentes_con_8_horas` con `F2026` nueva → `[F2023, F2026]`. |
| RF-21, RF-23 | `test_partes_fijas` en las cuatro filas con `NOTA` nueva y `[F2023, F2026]` nuevas. |
| RF-21 | `test_nota_empieza_con_urgencias` sigue en verde (las dos primeras frases no cambian). |
| RF-24, RF-25 | `test_sin_palabras_prohibidas` y `test_sin_enlaces_correos_ni_numeros_extra` siguen en verde con la nota nueva. |
| RF-31 (007) | Pruebas de `tests/application/test_respuesta_chat.py` que usan `C26` en verde con el nombre nuevo. |
| RF-26a (007) | `test_esquema_guia_descripciones`: las seis descripciones del esquema de `guia_reclamo` iguales a los literales. |
| Criterios | `git grep -n -i consultorsalud -- app tests docs .claude/skills` sin resultados; `openapi.json` sin cambios. |

### 9.6 Riesgos

- **Un carácter distinto en un texto largo.** Se nota porque la prueba falla con el valor esperado; el implementador compara carácter por carácter con la sección 9.3 y no cambia los valores esperados.
- **`ruff format` junta o parte cadenas.** No cambia su contenido; VERIFICAR lo corre antes del chequeo.
- **La nota es más larga (unos 830 caracteres).** RF-28a de 007 ya admite respuestas largas; no hay límite de tamaño en el dominio.

## 10. Segundo cambio del 4 de diciembre de 2026 (R-6, rápido deterioro, `/sdd-change`)

### 10.1 Resumen

La `nota` (RF-21) gana una cuarta frase con los cuatro supuestos de riesgo vital del numeral 3.3 de la Circular Externa 2023151000000010-5, incluido el rápido deterioro sin el servicio, y la descripción de `riesgo_vital` para el modelo (RF-26a de 007) se reescribe con los mismos supuestos. La tabla de riesgo, `_nivel_y_plazo`, los pasos, el aviso, las fuentes, las firmas, el prompt de sistema y la descripción de `guia_reclamo` (RF-12 a RF-14 de 008), el contrato HTTP y `openapi.json` no cambian.

Cifras (spec 008): la frase nueva no tiene dígitos (RF-25), así que no agrega valores permitidos al resultado de `guia_reclamo` ni pide cambios en `LISTA_FIJA` de `app/application/cifras.py`; RF-11 de 008 tampoco verifica la `nota` que agrega el back. No se toca `cifras.py`.

Skills: `sdd`, `reglas-de-datos` y `agente-chat` (T10 toca el dominio, la herramienta del chat y la skill `reglas-de-datos`). No se usa `api-fastapi`.

### 10.2 Archivos (todos en T10)

| Archivo | Acción | Única responsabilidad del cambio | RF |
| --- | --- | --- | --- |
| `tests/domain/test_guia.py` | modificar | Constante `NOTA` con la frase nueva (`URGENCIAS` no cambia) | RF-21 |
| `app/domain/guia.py` | modificar | `NOTA` con la frase nueva | RF-21, RF-24, RF-25 |
| `tests/application/test_herramientas_chat_args.py` | modificar | Valor esperado de `riesgo_vital` en `test_esquema_guia_descripciones` | RF-26a (007) |
| `app/application/herramientas_chat.py` | modificar | `"riesgo_vital"` en `_DESCRIPCIONES_SITUACION` | RF-26a (007) |
| `.claude/skills/reglas-de-datos/SKILL.md` | modificar | Fila "Vital": agrega el rápido deterioro | Criterios de finalización |
| `docs/proyecto/arquitectura.md` | modificar | Frase "La spec 006 toma 'riesgo vital'…": agrega los supuestos | Criterios de finalización |

Búsqueda hecha al planear: solo `tests/domain/test_guia.py` copia la `nota` (`tests/application/test_respuesta_chat.py` usa `GUIA.nota`, calculada) y solo `tests/application/test_herramientas_chat_args.py` copia la descripción de `riesgo_vital`. `tests/application/test_prompt_chat.py` compara la descripción de `guia_reclamo`, que no cambia. `app/application/cifras.py`, `app/application/chat.py` (prompt) y `openapi.json` no cambian. `MEMORY.md` (línea "`riesgo_vital` (y la nota) omiten el 'rápido deterioro'…") la borra el orquestador.

### 10.3 Textos nuevos (literales; vienen de la spec)

Frase nueva de la `nota` (cuarta frase de RF-21 de 006):

> Hay riesgo vital si la vida o la integridad de la persona afectada están en riesgo inminente; esto incluye que pueda perder un miembro u órgano sin atención inmediata, que tenga dolor extremo o que, sin el servicio que necesita en poco tiempo, su salud pueda empeorar rápido y poner en riesgo su integridad o incluso su vida.

Descripción de `riesgo_vital`: texto de RF-26a de 007.

Código partido para cumplir E501 (línea de 100), tal como lo copia T10:

```python
NOTA = (
    "Si hay riesgo para la vida o la integridad, acudir primero a urgencias, "
    "sin esperar el plazo del reclamo. "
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
```

```python
    "riesgo_vital": (
        "La situación pone en riesgo inminente la vida o la integridad. Incluye poder perder "
        "un miembro u órgano sin atención inmediata, el dolor extremo y una condición de "
        "salud que, sin el servicio que necesita en poco tiempo, puede empeorar rápido y "
        "poner en riesgo la integridad o incluso la vida. En menores de edad cuentan "
        "siempre como riesgo vital, entre otros, los trasplantados y quienes tienen "
        "enfermedades cardiovasculares, cáncer, enfermedades huérfanas, enfermedades "
        "respiratorias crónicas o VIH."
    ),
```

### 10.4 Decisiones

| Decisión | Alternativa descartada | Por qué |
| --- | --- | --- |
| Una sola tarea (T10) con código, pruebas y documentos | Tres tareas (nota, descripción, documentos) | Son reemplazos exactos de texto y el máximo es de 10 tareas por spec; los pasos van numerados y con "Rojo" propio. |
| La frase nueva va entre "Los plazos se cuentan…" y "Sin riesgo vital…" | Al inicio de la nota | `URGENCIAS` (prefijo que exigen RF-21 y `test_nota_empieza_con_urgencias`) no cambia, y "Hay riesgo vital…" queda justo antes de "Sin riesgo vital…". |
| Los cuatro supuestos en la nota, no solo el rápido deterioro | Solo agregar el cuarto | La nota no definía riesgo vital; sin los otros tres, la frase parecería decir que el rápido deterioro es el único caso. |
| Sin pruebas nuevas | Una prueba por "empeorar rápido" | `test_partes_fijas` y `test_esquema_guia_descripciones` ya comparan los textos completos; RF-24 y RF-25 ya se prueban en las 64 combinaciones. |
| Sin cambios en `cifras.py` | Agregar valores a `LISTA_FIJA` | La frase nueva no tiene números. |

### 10.5 Pruebas

| RF | Caso → esperado |
| --- | --- |
| RF-21 | `test_partes_fijas` (cuatro filas) → `g.nota == NOTA` con la frase nueva. |
| RF-21 | `test_nota_empieza_con_urgencias` sigue en verde. |
| RF-24, RF-25 | `test_sin_palabras_prohibidas` y `test_sin_enlaces_correos_ni_numeros_extra` siguen en verde en las 64 combinaciones. |
| RF-26a (007) | `test_esquema_guia_descripciones` → `riesgo_vital` igual al texto nuevo y las otras cinco sin cambios. |
| RF-30, RF-31 (007); RF-4 a RF-11 (008) | Toda la suite de `tests/application/` sigue en verde (usa `GUIA.nota` calculada). |
| Criterios | `openapi.json` sin cambios; `git diff --stat -- app/application/cifras.py app/application/chat.py` vacío. |

### 10.6 Riesgos

- **Más marcas de `riesgo_vital` por el modelo.** El rápido deterioro es más amplio; la descripción lo acota con "en poco tiempo" y "empeorar rápido". Si en las preguntas reales de `tests/preguntas_chat.md` el modelo marca vital una negación sin urgencia, se anota en `MEMORY.md` (no bloquea esta tarea).
- **La nota pasa de unos 830 a unos 1.130 caracteres.** RF-28a de 007 ya admite respuestas largas.
- **Un carácter distinto en un texto largo.** El implementador compara con la sección 10.3 y no cambia los valores esperados.

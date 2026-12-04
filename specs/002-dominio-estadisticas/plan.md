# Plan 002 — Dominio de estadísticas

Spec: `specs/002-dominio-estadisticas/spec.md` (aprobada). Skills para el implementador en **todas** las tareas: `sdd` y `reglas-de-datos`. No se usa `api-fastapi` ni `agente-chat` (esta spec no toca HTTP ni el chat).

## 1. Resumen

Se crea el paquete `app/domain/` con cinco módulos puros: errores, formato es-CO con redondeo decimal, reglas (tasa, supresión, variación), entidades (`Semestre`, `Eps`, `IndicadorEps`) y frases de resumen.
Todo con la biblioteca estándar (`dataclasses`, `decimal`, `re`, `typing`, `collections.abc`): **no se agrega ninguna dependencia**. No se toca `app/http/`, `openapi.json` ni `scripts/`.
Una prueba con `ast` garantiza que el dominio no importa otras capas ni abre archivos.

## 2. Archivos

| Archivo | Acción | Única responsabilidad | RF |
| --- | --- | --- | --- |
| `app/domain/__init__.py` | crear vacío | Paquete | — |
| `app/domain/errores.py` | crear | `ErrorDominio` | RF-3, RF-14, RF-18, RF-26, RF-28, RF-37 |
| `app/domain/formato.py` | crear | Redondeo y textos es-CO | RF-20 a RF-24 |
| `app/domain/reglas.py` | crear | `tasa_10k`, `suprimir`, `Variacion`, `variacion` | RF-1 a RF-11, RF-16 a RF-19 |
| `app/domain/entidades.py` | crear | `Semestre`, `semestre_base`, `Eps`, `IndicadorEps` | RF-12 a RF-15, RF-25 a RF-28 (con RF-27a) |
| `app/domain/resumen.py` | crear | `resumen_medellin`, `resumen_comparacion` | RF-29 a RF-37 (con RF-30a y RF-32a) |
| `tests/domain/test_formato.py` | crear | Pruebas de `formato.py` | RF-20 a RF-24 |
| `tests/domain/test_reglas.py` | crear | Pruebas de `reglas.py` | RF-1 a RF-11, RF-16 a RF-19 |
| `tests/domain/test_entidades.py` | crear | Pruebas de `entidades.py` | RF-12 a RF-15, RF-25 a RF-28 |
| `tests/domain/test_resumen.py` | crear | Pruebas de `resumen.py` | RF-29 a RF-37 |
| `tests/domain/test_pureza_dominio.py` | crear | El dominio no importa otras capas ni abre archivos | RNF-1 |

`tests/domain/` **no** lleva `__init__.py` (igual que `tests/http/`); los nombres de archivo de prueba son únicos en todo `tests/`.

Orden de importación (sin ciclos): `errores` ← `formato` ← `reglas` ← `entidades` ← `resumen`.

## 3. Interfaces (firmas exactas)

### `app/domain/errores.py`

```python
class ErrorDominio(ValueError):
    """Un dato viola una regla del dominio."""
```

### `app/domain/formato.py`

```python
from decimal import ROUND_HALF_UP, Decimal

def redondear(valor: float | int, decimales: int) -> Decimal: ...
def formatear_entero(valor: int) -> str: ...
def decimal_a_texto(valor: Decimal) -> str: ...          # recibe un Decimal ya redondeado a 1 decimal
def formatear_decimal(valor: float | int) -> str: ...
def formatear_conteo(valor: int | None) -> str: ...
def formatear_tasa(valor: float | None) -> str: ...
```

### `app/domain/reglas.py`

```python
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

Tendencia = Literal["sube", "baja", "estable"]
UMBRAL_ESTABLE = Decimal("5.0")

def tasa_10k(reclamos: int | None, afiliados: int) -> float | None: ...
def suprimir(conteo: int | None) -> int | None: ...

@dataclass(frozen=True)
class Variacion:
    porcentaje: float
    texto: str
    tendencia: Tendencia

def variacion(actual: float | None, base: float | None) -> Variacion | None: ...
```

### `app/domain/entidades.py`

```python
EPS_INCLUIDAS: tuple[str, ...] = ("sura", "savia", "salud-total", "nueva-eps", "sanitas", "coosalud")
AFILIADOS_MINIMOS = 1000

@dataclass(frozen=True)
class Semestre:
    codigo: str
    anio: int        # property
    numero: int      # property, 1 o 2
    base: Semestre   # property
    nombre: str      # property, "primer semestre de 2026"
    def __str__(self) -> str: ...   # devuelve codigo

def semestre_base(codigo: str) -> str: ...

@dataclass(frozen=True)
class Eps:
    id: str
    nombre: str
    afiliados: int

@dataclass(frozen=True)
class IndicadorEps:
    eps: Eps
    semestre: Semestre
    reclamos: int | None
    tasa: float | None   # property
```

### `app/domain/resumen.py`

```python
from collections.abc import Sequence

def resumen_medellin(
    semestre: Semestre, tasa_medellin: float, variacion_medellin: Variacion | None
) -> str: ...

def resumen_comparacion(
    semestre: Semestre, tasa_medellin: float, indicadores: Sequence[IndicadorEps]
) -> str: ...
```

### Mensajes de `ErrorDominio` (exactos; nunca incluyen el valor recibido)

| Dónde | Mensaje |
| --- | --- |
| `tasa_10k` con afiliados ≤ 0 | `"Los afiliados deben ser mayores que 0."` |
| `suprimir` con conteo < 0 | `"Un conteo no puede ser negativo."` |
| `Semestre` inválido | `"El semestre debe tener la forma AAAA-S1 o AAAA-S2."` |
| `Eps` con id fuera de las seis | `"La EPS no está entre las seis incluidas."` |
| `Eps` con menos de 1.000 afiliados | `"La EPS debe tener 1.000 afiliados o más."` |
| `resumen_comparacion` con 0 o más de 6 | `"La comparación necesita de 1 a 6 EPS."` |
| `resumen_comparacion` con repetidas | `"La comparación no admite EPS repetidas."` |

## 4. Algoritmo (código de referencia; copiarlo tal cual)

### Redondeo y formato (RF-20 a RF-24)

```python
def redondear(valor: float | int, decimales: int) -> Decimal:
    # str(float) da la representación decimal más corta: str(0.35) == "0.35".
    # Decimal(0.35) daría 0.34999999999999997779... y redondearía mal.
    numero = Decimal(str(valor))
    resultado = numero.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
    if resultado == 0:
        resultado = abs(resultado)  # quita el signo de -0.0
    return resultado


def formatear_entero(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def decimal_a_texto(valor: Decimal) -> str:
    signo = "-" if valor < 0 else ""
    entero, fraccion = f"{abs(valor):.1f}".split(".")
    return f"{signo}{formatear_entero(int(entero))},{fraccion}"


def formatear_decimal(valor: float | int) -> str:
    return decimal_a_texto(redondear(valor, 1))


def formatear_conteo(valor: int | None) -> str:
    return "menos de 5" if valor is None else formatear_entero(valor)


def formatear_tasa(valor: float | None) -> str:
    return "sin dato" if valor is None else formatear_decimal(valor)
```

`ROUND_HALF_UP` del módulo `decimal` redondea los empates **alejándose de cero** (−0,25 → −0,3), que es lo que pide RF-20. Verificación con los ejemplos de la spec:

| Entrada | `str()` | `redondear(…, 1)` | Texto |
| --- | --- | --- | --- |
| 0.25 | `"0.25"` | `0.3` | `"0,3"` |
| 0.35 | `"0.35"` | `0.4` | `"0,4"` (con `round(0.35, 1)` daría 0,3) |
| −0.25 | `"-0.25"` | `-0.3` | `"-0,3"` |
| 37.5 (a 0 decimales) | `"37.5"` | `38` | `"38"` |
| −0.04 | `"-0.04"` | `0.0` (sin signo) | `"0,0"` |
| 440.876 | `"440.876"` | `440.9` | `"440,9"` |
| 246 | `"246"` | `246.0` | `"246,0"` |
| 1234.56 | `"1234.56"` | `1234.6` | `"1.234,6"` |
| 2.675 (a 2 decimales) | `"2.675"` | `2.68` | (con `round(2.675, 2)` daría 2,67) |

### Reglas (RF-1 a RF-11, RF-16 a RF-19)

```python
def tasa_10k(reclamos: int | None, afiliados: int) -> float | None:
    if afiliados <= 0:
        raise ErrorDominio("Los afiliados deben ser mayores que 0.")
    if reclamos is None:
        return None
    return reclamos / afiliados * 10_000


def suprimir(conteo: int | None) -> int | None:
    if conteo is None:
        return None
    if conteo < 0:
        raise ErrorDominio("Un conteo no puede ser negativo.")
    if 1 <= conteo <= 4:
        return None
    return conteo


def _tendencia(redondeada: Decimal) -> Tendencia:
    if redondeada > UMBRAL_ESTABLE:
        return "sube"
    if redondeada < -UMBRAL_ESTABLE:
        return "baja"
    return "estable"


def variacion(actual: float | None, base: float | None) -> Variacion | None:
    if actual is None or base is None or base == 0:
        return None
    exacta = (actual - base) / base * 100
    redondeada = redondear(exacta, 1)
    signo = "+" if redondeada > 0 else ""
    return Variacion(
        porcentaje=float(redondeada),
        texto=f"{signo}{decimal_a_texto(redondeada)} %",
        tendencia=_tendencia(redondeada),
    )
```

### Entidades (RF-12 a RF-15, RF-25 a RF-28)

```python
_PATRON_SEMESTRE = re.compile(r"[0-9]{4}-S[12]")   # [0-9] y no \d: \d acepta dígitos de otros alfabetos


@dataclass(frozen=True)
class Semestre:
    codigo: str

    def __post_init__(self) -> None:
        if not isinstance(self.codigo, str) or _PATRON_SEMESTRE.fullmatch(self.codigo) is None:
            raise ErrorDominio("El semestre debe tener la forma AAAA-S1 o AAAA-S2.")

    @property
    def anio(self) -> int:
        return int(self.codigo[:4])

    @property
    def numero(self) -> int:
        return int(self.codigo[-1])

    @property
    def base(self) -> "Semestre":
        return Semestre(f"{self.anio - 1:04d}-S{self.numero}")

    @property
    def nombre(self) -> str:
        orden = "primer" if self.numero == 1 else "segundo"
        return f"{orden} semestre de {self.anio}"

    def __str__(self) -> str:
        return self.codigo


def semestre_base(codigo: str) -> str:
    return Semestre(codigo).base.codigo


@dataclass(frozen=True)
class Eps:
    id: str
    nombre: str
    afiliados: int

    def __post_init__(self) -> None:
        if self.id not in EPS_INCLUIDAS:
            raise ErrorDominio("La EPS no está entre las seis incluidas.")
        if self.afiliados < AFILIADOS_MINIMOS:
            raise ErrorDominio("La EPS debe tener 1.000 afiliados o más.")


@dataclass(frozen=True)
class IndicadorEps:
    eps: Eps
    semestre: Semestre
    reclamos: int | None

    def __post_init__(self) -> None:
        # frozen=True impide self.reclamos = ...; por eso object.__setattr__ (RF-27a)
        object.__setattr__(self, "reclamos", suprimir(self.reclamos))

    @property
    def tasa(self) -> float | None:
        return tasa_10k(self.reclamos, self.eps.afiliados)
```

### Frases de resumen (RF-29 a RF-37)

```python
_UNIDAD = "reclamos por cada 10.000 afiliados"
_BANDA = Decimal("5.0")


def resumen_medellin(
    semestre: Semestre, tasa_medellin: float, variacion_medellin: Variacion | None
) -> str:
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


def _frase_una_eps(nombre: str, tasa: float, tasa_medellin: float) -> str:
    diferencia = (tasa - tasa_medellin) / tasa_medellin * 100
    banda = redondear(diferencia, 1)                                     # solo decide la banda
    entero = formatear_entero(int(abs(redondear(diferencia, 0))))       # un solo redondeo (RF-32a)
    if banda > _BANDA:
        return f"{nombre} está {entero} % por encima del total de Medellín."
    if banda < -_BANDA:
        return f"{nombre} está {entero} % por debajo del total de Medellín."
    return f"{nombre} está en línea con el total de Medellín."


def resumen_comparacion(
    semestre: Semestre, tasa_medellin: float, indicadores: Sequence[IndicadorEps]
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
        return _frase_una_eps(indicador.eps.nombre, tasa, tasa_medellin)
    mayor, tasa_mayor = con_tasa[0]
    for indicador, tasa in con_tasa[1:]:
        if tasa > tasa_mayor:          # ">" estricto: en empate se queda la primera (RF-35)
            mayor, tasa_mayor = indicador, tasa
    return (
        f"De las {len(con_tasa)} EPS elegidas, {mayor.eps.nombre} tiene la tasa más alta: "
        f"{formatear_decimal(tasa_mayor)} {_UNIDAD}."
    )
```

## 5. Decisiones

| # | Decisión | Alternativa descartada y por qué |
| --- | --- | --- |
| P-1 | La entidad se llama **`IndicadorEps`**. | `IndicadorReclamos` (arquitectura): la spec aprobada define "Indicador de una EPS" con la EPS obligatoria y `tareas/gerson.md` usa `IndicadorEps`; el nombre dice qué es y no se confunde con el total de Medellín, que no es una EPS (spec, casos límite). Hay que actualizar la tabla "Dominio" de `docs/proyecto/arquitectura.md` (fuera de `specs/`, lo hace el orquestador o Andrés). |
| P-2 | Redondeo con `Decimal(str(valor))` y `ROUND_HALF_UP`. | `round()` de Python: redondea empates al par y sobre el binario (`round(0.35, 1) == 0.3`). `Decimal(valor)` sin `str`: toma el binario exacto (0,3499…) y da 0,3. |
| P-3 | Entidades con `dataclass(frozen=True)` de la biblioteca estándar. | Modelos Pydantic: acoplan el dominio a la librería de validación del contrato; las reglas de validación son pocas y caben en `__post_init__`. |
| P-4 | Una sola excepción `ErrorDominio(ValueError)`, con mensajes fijos que no repiten el valor recibido. | Una excepción por regla: nadie las distingue todavía. Repetir el valor: la 004 podría filtrarlo a un `detail` (spec 001, RF-12). |
| P-5 | Dos funciones de resumen, `resumen_medellin` y `resumen_comparacion`. | Una `resumen_panorama(alcance, …)` como dice la arquitectura: cada alcance pide parámetros distintos y Medellín tendría que ignorar `indicadores`. La 004 llama a una u otra según `alcance`. |
| P-6 | La tasa del indicador es una `property` calculada, no un campo guardado. | Guardar la tasa del archivo (ya redondeada): podría no coincidir con los reclamos y romper RF-4. |
| P-7 | `semestre_base(codigo: str) -> str` existe además de `Semestre.base`. | Solo el método: la spec y `tareas/gerson.md` nombran `semestre_base` como regla del negocio. |
| P-8 | `tasa_10k` valida afiliados antes de mirar reclamos: `tasa_10k(None, 0)` da error. | Devolver `None`: escondería un dato roto (RF-3). |
| P-9 | Sin cambios en `scripts/limpiar.py` aunque redondee con `round()`. | Ajustarlo aquí: fuera del alcance pedido; solo difiere en empates exactos (spec, casos límite). |

## 6. Pruebas (entrada → salida esperada)

Constantes de prueba (datos v1, `docs/proyecto/datos.md`): Savia 14.672 → 21.736 reclamos con 493.017 afiliados; Nueva EPS 16.590 → 11.790 con 241.341; Coosalud 1.392 → 1.459 con 28.096; Sura 37.401 → 41.403 con 1.683.162; Salud Total 11.918 → 11.829 con 343.465; Medellín 85.238 → 92.396 con 2.892.394.

| RF | Caso | Esperado |
| --- | --- | --- |
| RF-20 | `redondear(0.25, 1)`, `(0.35, 1)`, `(-0.25, 1)`, `(37.5, 0)`, `(2.675, 2)` | `Decimal("0.3")`, `Decimal("0.4")`, `Decimal("-0.3")`, `Decimal("38")`, `Decimal("2.68")` |
| RF-20 | `str(redondear(-0.04, 1))` | `"0.0"` |
| RF-21 | `formatear_entero` 2892394, 1000, 999, 0 | `"2.892.394"`, `"1.000"`, `"999"`, `"0"` |
| RF-22 | `formatear_decimal` 440.876, 246, 1234.56, 1234567.89, 0.25, 0.35, -0.7, -0.04 | `"440,9"`, `"246,0"`, `"1.234,6"`, `"1.234.567,9"`, `"0,3"`, `"0,4"`, `"-0,7"`, `"0,0"` |
| RF-23 | `formatear_conteo(None)`, `formatear_conteo(2892394)` | `"menos de 5"`, `"2.892.394"` |
| RF-24 | `formatear_tasa(None)`, `formatear_tasa(440.876)` | `"sin dato"`, `"440,9"` |
| RF-1 | `tasa_10k(14672, 493017)` | ≈ 297,596 (`pytest.approx(297.596, abs=1e-3)`) y `!= 297.6` |
| RF-2 | `tasa_10k(None, 493017)` | `None` |
| RF-3 | `tasa_10k(12, 0)`, `tasa_10k(12, -5)`, `tasa_10k(None, 0)` | `ErrorDominio` |
| RF-16 a RF-18 | `suprimir` 0, 1, 4, 5, 2892394, None, −3 | 0, None, None, 5, 2892394, None, `ErrorDominio` |
| RF-4, RF-10, RF-11 | Savia | `porcentaje == 48.1`, `"+48,1 %"`, `sube` |
| RF-8, RF-11 | Nueva EPS; Sura; Coosalud; Salud Total | `"-28,9 %"` `baja`; `"+10,7 %"` `sube`; `"+4,8 %"` `estable`; `"-0,7 %"` `estable` |
| RF-11 | `variacion(105.0, 100.0)`, `(95.0, 100.0)` | `5.0` `"+5,0 %"` `estable`; `-5.0` `"-5,0 %"` `estable` |
| RF-11 | `(105.04, 100.0)`, `(105.06, 100.0)`, `(94.96, 100.0)`, `(94.94, 100.0)` | `estable` `"+5,0 %"`; `sube` `"+5,1 %"`; `estable` `"-5,0 %"`; `baja` `"-5,1 %"` |
| RF-9, RF-10 | `(99.96, 100.0)`, `(100.04, 100.0)` | `porcentaje == 0.0` con signo positivo, `"0,0 %"`, `estable` |
| RF-5, RF-6 | `(None, 100.0)`, `(100.0, None)`, `(30.0, 0.0)`, `(0.0, 0.0)` | `None` |
| RF-12, RF-14 | `Semestre` con `"2026-S1"`, `"2025-S2"`; con `"2026-S3"`, `"2026S1"`, `"26-S1"`, `""`, `" 2026-S1"` | válidos; `ErrorDominio` |
| RF-13 | `semestre_base("2026-S1")`, `semestre_base("2025-S2")` | `"2025-S1"`, `"2024-S2"` |
| RF-15 | `Semestre("2026-S1").nombre`, `Semestre("2025-S2").nombre` | `"primer semestre de 2026"`, `"segundo semestre de 2025"` |
| RF-25, RF-26 | `Eps("savia", "Savia Salud", 1000)`; `Eps("epm", "EPM", 50000)`; `Eps("savia", "Savia Salud", 999)` | válida; `ErrorDominio`; `ErrorDominio` |
| RF-27, RF-27a | Indicador Savia con 21736, 3, 5, 0, None | tasa ≈ 440,877; reclamos y tasa `None`; 5 y tasa ≈ 0,1014; 0 y tasa 0.0; `None` y `None` |
| RF-28 | Indicador con −3 | `ErrorDominio` |
| RF-30 | Medellín 2026-S1, tasa 92.396/2.892.394, variación frente a 85.238 | `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."` |
| RF-30 | Misma tasa, `variacion(90.0, 100.0)` | `"…, 10,0 % menos que en el primer semestre de 2025."` |
| RF-30a | Misma tasa, `variacion(100.02, 100.0)` | `"…, igual que en el primer semestre de 2025."` |
| RF-31 | `Semestre("2025-S2")`, 264.5, `None` | `"En el segundo semestre de 2025, las seis EPS juntas tuvieron 264,5 reclamos por cada 10.000 afiliados."` |
| RF-32 | Savia 21.736 frente a Medellín 92.396/2.892.394 | `"Savia Salud está 38 % por encima del total de Medellín."` |
| RF-32, RF-32a | EPS Sura con 1.000.000 afiliados y reclamos 13746, 10530, 10504, 10500, 9500, 9400; Medellín 100.0 | `"37 % por encima"`; `"5 % por encima"`; en línea; en línea; en línea; `"6 % por debajo"` |
| RF-33 | Savia y Nueva EPS | `"De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: 488,5 reclamos por cada 10.000 afiliados."` |
| RF-34 | Savia, Nueva EPS y Coosalud sin dato; Savia y Coosalud sin dato | `"De las 2 EPS elegidas, Nueva EPS…"`; frase de Savia 38 % |
| RF-35 | Sura y Savia con 1.000 afiliados y 50 reclamos cada una, en los dos órdenes | nombra la primera recibida, tasa `"500,0"` |
| RF-36 | Solo Coosalud con `None`; solo Coosalud con 3; Coosalud y Sanitas con `None` | `"No hay dato de Coosalud en el primer semestre de 2026."` (las dos primeras); `"No hay dato de las EPS elegidas en el primer semestre de 2026."` |
| RF-37 | `[]`; 7 indicadores; Savia dos veces | `ErrorDominio` |
| RNF-1 | `ast` sobre `app/domain/*.py` | sin imports prohibidos ni `open(` |

No hay verificación con Chrome DevTools: esta spec no tiene interfaz ni endpoint.

## 7. Riesgos y cómo se notan

| Riesgo | Cómo se nota | Mitigación |
| --- | --- | --- |
| Alguien usa `round()` o `f"{x:.1f}"` sobre un float en otra capa | Textos que difieren en empates (0,35 → "0,3") | Todo texto pasa por `formato.py`; el revisor busca `round(` y `:.1f}` fuera de `formato.py` |
| `tasa_medellin` igual a 0 en `resumen_comparacion` | `ZeroDivisionError` | No ocurre con los datos (suma de seis EPS); la spec no lo cubre. Si la 004 lo necesita, se cambia la spec |
| La 004 calcula la variación con tasas ya redondeadas del archivo | `"+48,2 %"` en lugar de `"+48,1 %"` para Savia | La 003/004 deben pasar tasas de `tasa_10k` (sin redondear); la prueba de Savia lo deja documentado |
| Línea de más de 100 caracteres (ruff E501) en frases largas | `ruff check` falla | Partir cadenas largas con concatenación implícita entre paréntesis, como en la sección 4 |
| `-0.0` en `porcentaje` | JSON con `-0.0` | `redondear` quita el signo; prueba con `math.copysign` |
| La arquitectura sigue diciendo `IndicadorReclamos` y `resumen_panorama` | Confusión en la 004 | Actualizar `docs/proyecto/arquitectura.md` (P-1, P-5) |

# Tareas 002 — Dominio de estadísticas

Plan: `specs/002-dominio-estadisticas/plan.md`. El código de referencia de cada función está en la **sección 4 del plan**: cópialo tal cual. Una tarea por llamada, en orden; **pruebas primero** (escribe el archivo de pruebas, córrelo y comprueba que falla; luego escribe el código).

Skills en todas las tareas: `sdd` y `reglas-de-datos`.

Verificación común al final de cada tarea (la llamamos **VERIFICAR**):

```
uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

Si solo falla el formato o el orden de imports, ejecuta `uv run ruff format . && uv run ruff check --fix .` y repite VERIFICAR. Si una cadena pasa de 100 caracteres (error E501), pártela con concatenación implícita entre paréntesis:

```python
esperado = (
    "En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos "
    "por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."
)
```

Reglas fijas: no agregues dependencias (`uv add` está prohibido en esta spec); no toques `app/http/`, `app/main.py`, `openapi.json` ni `scripts/`; nunca leas `.env`; en `tests/domain/` **no** crees `__init__.py`; en el dominio no uses `round(` ni `:.1f}` sobre floats (todo redondeo pasa por `redondear`).

---

- [x] **T1. Errores y redondeo.** RF-20
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/__init__.py` (vacío), `app/domain/errores.py`, `app/domain/formato.py`, `tests/domain/test_formato.py`.
  - Pasos:
    1. Crea `tests/domain/test_formato.py` con las pruebas de abajo (importa `from decimal import Decimal` y `from app.domain.formato import redondear`).
    2. Ejecuta `uv run pytest -q tests/domain/test_formato.py`: debe fallar con `ModuleNotFoundError`.
    3. Crea `app/domain/__init__.py` vacío y `app/domain/errores.py` con `class ErrorDominio(ValueError)` y su docstring `"""Un dato viola una regla del dominio."""` (plan, sección 3).
    4. Crea `app/domain/formato.py` con `from decimal import ROUND_HALF_UP, Decimal` y **solo** la función `redondear` del plan (sección 4, "Redondeo y formato"). Docstring del módulo: `"""Redondeo y textos en formato es-CO."""`.
  - Pruebas (en `tests/domain/test_formato.py`):
    - `test_redondear_empate_se_aleja_de_cero`: `redondear(0.25, 1) == Decimal("0.3")`.
    - `test_redondear_usa_representacion_decimal_corta`: `redondear(0.35, 1) == Decimal("0.4")` y `redondear(2.675, 2) == Decimal("2.68")`.
    - `test_redondear_empate_negativo`: `redondear(-0.25, 1) == Decimal("-0.3")`.
    - `test_redondear_a_entero`: `redondear(37.5, 0) == Decimal("38")` y `redondear(37.46, 0) == Decimal("37")`.
    - `test_redondear_quita_signo_de_cero`: `str(redondear(-0.04, 1)) == "0.0"`.
    - `test_redondear_entero_de_entrada`: `redondear(246, 1) == Decimal("246.0")`.
  - Comando: `uv run pytest -q tests/domain/test_formato.py` y luego VERIFICAR.
  - Hecho cuando: las 6 pruebas pasan y VERIFICAR termina sin errores.

- [x] **T2. Textos es-CO.** RF-21, RF-22, RF-23, RF-24
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/formato.py` (modificar), `tests/domain/test_formato.py` (modificar).
  - Pasos:
    1. Agrega a `tests/domain/test_formato.py` las pruebas de abajo (importa también `decimal_a_texto`, `formatear_conteo`, `formatear_decimal`, `formatear_entero`, `formatear_tasa`). Córrelas: deben fallar con `ImportError`.
    2. Agrega a `app/domain/formato.py`, debajo de `redondear` y en este orden, `formatear_entero`, `decimal_a_texto`, `formatear_decimal`, `formatear_conteo` y `formatear_tasa`, copiadas del plan (sección 4).
  - Pruebas:
    - `test_formatear_entero_con_punto_de_miles`: `2892394` → `"2.892.394"`; `1000` → `"1.000"`; `999` → `"999"`; `0` → `"0"`.
    - `test_formatear_decimal_con_coma`: `440.876` → `"440,9"`; `246` → `"246,0"`; `1234.56` → `"1.234,6"`; `1234567.89` → `"1.234.567,9"`.
    - `test_formatear_decimal_empates`: `0.25` → `"0,3"`; `0.35` → `"0,4"`.
    - `test_formatear_decimal_negativos`: `-0.7` → `"-0,7"`; `-0.04` → `"0,0"`.
    - `test_decimal_a_texto`: `decimal_a_texto(Decimal("-0.7")) == "-0,7"`; `decimal_a_texto(Decimal("1234.6")) == "1.234,6"`; `decimal_a_texto(Decimal("0.0")) == "0,0"`.
    - `test_formatear_conteo`: `formatear_conteo(None) == "menos de 5"`; `formatear_conteo(2892394) == "2.892.394"`.
    - `test_formatear_tasa`: `formatear_tasa(None) == "sin dato"`; `formatear_tasa(440.876) == "440,9"`.
  - Comando: `uv run pytest -q tests/domain/test_formato.py` y luego VERIFICAR.
  - Hecho cuando: las 13 pruebas de `test_formato.py` pasan y VERIFICAR termina sin errores.

- [x] **T3. Tasa por 10.000 y supresión.** RF-1, RF-2, RF-3, RF-16, RF-17, RF-18, RF-19
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/reglas.py` (crear), `tests/domain/test_reglas.py` (crear).
  - Pasos:
    1. Crea `tests/domain/test_reglas.py` con las pruebas de abajo (importa `pytest`, `from app.domain.errores import ErrorDominio` y `from app.domain.reglas import suprimir, tasa_10k`). Córrelas: deben fallar.
    2. Crea `app/domain/reglas.py` con docstring `"""Reglas de cálculo: tasa por 10.000, supresión y variación."""`, `from app.domain.errores import ErrorDominio` y las funciones `tasa_10k` y `suprimir` del plan (sección 4, "Reglas"). Todavía **no** agregues `Variacion` ni `variacion`.
  - Pruebas:
    - `test_tasa_sin_redondear`: `tasa_10k(14672, 493017) == pytest.approx(297.596, abs=1e-3)` y `tasa_10k(14672, 493017) != 297.6`.
    - `test_tasa_con_reclamos_suprimidos`: `tasa_10k(None, 493017) is None`.
    - `test_tasa_con_afiliados_cero_falla`: `tasa_10k(12, 0)` lanza `ErrorDominio`.
    - `test_tasa_con_afiliados_negativos_falla`: `tasa_10k(12, -5)` lanza `ErrorDominio`.
    - `test_tasa_sin_reclamos_y_sin_afiliados_falla`: `tasa_10k(None, 0)` lanza `ErrorDominio`.
    - `test_suprimir_de_1_a_4` (parametrizada con 1, 2, 3, 4): devuelve `None`.
    - `test_suprimir_deja_cero_y_cinco_o_mas` (parametrizada con 0, 5, 2892394): devuelve el mismo número.
    - `test_suprimir_null_sigue_null`: `suprimir(None) is None`.
    - `test_suprimir_negativo_falla`: `suprimir(-3)` lanza `ErrorDominio`.
  - Comando: `uv run pytest -q tests/domain/test_reglas.py` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `test_reglas.py` pasan y VERIFICAR termina sin errores.

- [x] **T4. Variación y tendencia.** RF-4, RF-5, RF-6, RF-7, RF-8, RF-9, RF-10, RF-11
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/reglas.py` (modificar), `tests/domain/test_reglas.py` (modificar).
  - Pasos:
    1. Agrega a `tests/domain/test_reglas.py` las pruebas de abajo (importa también `import math`, `variacion` y `Variacion`). Córrelas: deben fallar con `ImportError`.
    2. En `app/domain/reglas.py` agrega los imports `from dataclasses import dataclass`, `from decimal import Decimal`, `from typing import Literal` y `from app.domain.formato import decimal_a_texto, redondear`; luego `Tendencia`, `UMBRAL_ESTABLE`, la clase `Variacion` (plan, sección 3), `_tendencia` y `variacion` (plan, sección 4).
  - Pruebas (cada `variacion(...)` se compara campo por campo: `porcentaje`, `texto`, `tendencia`):
    - `test_variacion_savia_sin_redondear_tasas`: `variacion(tasa_10k(21736, 493017), tasa_10k(14672, 493017))` → `48.1`, `"+48,1 %"`, `"sube"`.
    - `test_variacion_nueva_eps_baja`: `variacion(tasa_10k(11790, 241341), tasa_10k(16590, 241341))` → `texto == "-28,9 %"`, `"baja"`.
    - `test_variacion_sura_sube`: `variacion(tasa_10k(41403, 1683162), tasa_10k(37401, 1683162))` → `"+10,7 %"`, `"sube"`.
    - `test_variacion_coosalud_estable`: `variacion(tasa_10k(1459, 28096), tasa_10k(1392, 28096))` → `"+4,8 %"`, `"estable"`.
    - `test_variacion_salud_total_estable`: `variacion(tasa_10k(11829, 343465), tasa_10k(11918, 343465))` → `"-0,7 %"`, `"estable"`.
    - `test_variacion_cinco_exacto_es_estable`: `variacion(105.0, 100.0)` → `5.0`, `"+5,0 %"`, `"estable"`; `variacion(95.0, 100.0)` → `-5.0`, `"-5,0 %"`, `"estable"`.
    - `test_tendencia_usa_valor_redondeado` (parametrizada `(actual, porcentaje, texto, tendencia)`): `(105.04, 5.0, "+5,0 %", "estable")`, `(105.06, 5.1, "+5,1 %", "sube")`, `(94.96, -5.0, "-5,0 %", "estable")`, `(94.94, -5.1, "-5,1 %", "baja")`; siempre con base `100.0`.
    - `test_variacion_que_redondea_a_cero` (parametrizada con `99.96` y `100.04`, base `100.0`): `porcentaje == 0.0`, `math.copysign(1.0, porcentaje) == 1.0`, `texto == "0,0 %"`, `tendencia == "estable"`.
    - `test_variacion_porcentaje_es_float`: `isinstance(variacion(105.0, 100.0).porcentaje, float)`.
    - `test_variacion_sin_dato` (parametrizada `(actual, base)`): `(None, 100.0)`, `(100.0, None)`, `(30.0, 0.0)`, `(0.0, 0.0)` → `None`.
  - Comando: `uv run pytest -q tests/domain/test_reglas.py` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `test_reglas.py` pasan y VERIFICAR termina sin errores.

- [x] **T5. Semestre.** RF-12, RF-13, RF-14, RF-15
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/entidades.py` (crear), `tests/domain/test_entidades.py` (crear).
  - Pasos:
    1. Crea `tests/domain/test_entidades.py` con las pruebas de abajo (importa `pytest`, `ErrorDominio`, `Semestre` y `semestre_base`). Córrelas: deben fallar.
    2. Crea `app/domain/entidades.py` con docstring `"""Entidades del dominio: semestre, EPS e indicador."""`, imports `import re`, `from dataclasses import dataclass` y `from app.domain.errores import ErrorDominio`, y copia `_PATRON_SEMESTRE`, la clase `Semestre` y `semestre_base` del plan (sección 4, "Entidades"). Todavía **no** agregues `Eps` ni `IndicadorEps`.
  - Pruebas:
    - `test_semestre_valido` (parametrizada con `"2026-S1"`, `"2025-S2"`): `str(Semestre(codigo)) == codigo`.
    - `test_semestre_invalido` (parametrizada con `"2026-S3"`, `"2026S1"`, `"26-S1"`, `""`, `" 2026-S1"`, `"2026-s1"`): `Semestre(codigo)` lanza `ErrorDominio`.
    - `test_semestre_base_mismo_semestre_anio_anterior`: `semestre_base("2026-S1") == "2025-S1"`; `semestre_base("2025-S2") == "2024-S2"`; `Semestre("2026-S1").base == Semestre("2025-S1")`.
    - `test_semestre_base_invalido_falla`: `semestre_base("2026-S3")` lanza `ErrorDominio`.
    - `test_semestre_nombre`: `Semestre("2026-S1").nombre == "primer semestre de 2026"`; `Semestre("2025-S2").nombre == "segundo semestre de 2025"`.
    - `test_semestre_anio_y_numero`: `Semestre("2025-S2").anio == 2025`; `Semestre("2025-S2").numero == 2`.
  - Comando: `uv run pytest -q tests/domain/test_entidades.py` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `test_entidades.py` pasan y VERIFICAR termina sin errores.

- [x] **T6. EPS e indicador.** RF-25, RF-26, RF-27, RF-27a, RF-28
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/entidades.py` (modificar), `tests/domain/test_entidades.py` (modificar).
  - Pasos:
    1. Agrega a `tests/domain/test_entidades.py` las pruebas de abajo (importa también `Eps`, `IndicadorEps` y `EPS_INCLUIDAS`). Córrelas: deben fallar con `ImportError`.
    2. En `app/domain/entidades.py` agrega `from app.domain.reglas import suprimir, tasa_10k`, las constantes `EPS_INCLUIDAS` y `AFILIADOS_MINIMOS` (plan, sección 3) y las clases `Eps` e `IndicadorEps` (plan, sección 4).
  - Pruebas (usa `SAVIA = Eps("savia", "Savia Salud", 493017)` y `S1 = Semestre("2026-S1")` como constantes del módulo de pruebas):
    - `test_eps_incluidas`: `EPS_INCLUIDAS == ("sura", "savia", "salud-total", "nueva-eps", "sanitas", "coosalud")`.
    - `test_eps_con_mil_afiliados_es_valida`: `Eps("savia", "Savia Salud", 1000).afiliados == 1000`.
    - `test_eps_fuera_de_las_seis_falla`: `Eps("epm", "EPM", 50000)` lanza `ErrorDominio`.
    - `test_eps_con_menos_de_mil_falla`: `Eps("savia", "Savia Salud", 999)` lanza `ErrorDominio`.
    - `test_indicador_tasa_sin_redondear`: `IndicadorEps(SAVIA, S1, 21736).tasa == pytest.approx(440.877, abs=1e-3)`.
    - `test_indicador_suprime_al_crearse`: `IndicadorEps(SAVIA, S1, 3)` tiene `reclamos is None` y `tasa is None`.
    - `test_indicador_cinco_se_publica`: `IndicadorEps(SAVIA, S1, 5)` tiene `reclamos == 5` y `tasa == pytest.approx(0.1014, abs=1e-4)`.
    - `test_indicador_cero`: `IndicadorEps(SAVIA, S1, 0)` tiene `reclamos == 0` y `tasa == 0.0`.
    - `test_indicador_sin_dato`: `IndicadorEps(SAVIA, S1, None)` tiene `reclamos is None` y `tasa is None`.
    - `test_indicador_negativo_falla`: `IndicadorEps(SAVIA, S1, -3)` lanza `ErrorDominio`.
  - Comando: `uv run pytest -q tests/domain/test_entidades.py` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `test_entidades.py` pasan y VERIFICAR termina sin errores.

- [x] **T7. Frase de resumen de Medellín.** RF-29, RF-30, RF-30a, RF-31
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/resumen.py` (crear), `tests/domain/test_resumen.py` (crear).
  - Pasos:
    1. Crea `tests/domain/test_resumen.py` con las pruebas de abajo (importa `Semestre` de `app.domain.entidades`, `tasa_10k` y `variacion` de `app.domain.reglas` y `resumen_medellin` de `app.domain.resumen`). Define en el módulo de pruebas `S1 = Semestre("2026-S1")`, `TASA_MED = tasa_10k(92396, 2892394)` y `TASA_MED_BASE = tasa_10k(85238, 2892394)`. Córrelas: deben fallar.
    2. Crea `app/domain/resumen.py` con docstring `"""Frases de resumen del panorama con plantillas fijas."""`, imports `from app.domain.entidades import Semestre`, `from app.domain.formato import formatear_decimal` y `from app.domain.reglas import Variacion`, la constante `_UNIDAD` y la función `resumen_medellin` del plan (sección 4, "Frases de resumen"). Todavía **no** agregues `from decimal import Decimal`, `_BANDA`, `_frase_una_eps` ni `resumen_comparacion` (ruff marcaría el import sin usar; van en T8).
  - Pruebas:
    - `test_medellin_sube`: `resumen_medellin(S1, TASA_MED, variacion(TASA_MED, TASA_MED_BASE))` == `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."`
    - `test_medellin_baja`: `resumen_medellin(S1, TASA_MED, variacion(90.0, 100.0))` == `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, 10,0 % menos que en el primer semestre de 2025."`
    - `test_medellin_igual`: `resumen_medellin(S1, TASA_MED, variacion(100.02, 100.0))` == `"En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, igual que en el primer semestre de 2025."`
    - `test_medellin_sin_base`: `resumen_medellin(Semestre("2025-S2"), 264.5, None)` == `"En el segundo semestre de 2025, las seis EPS juntas tuvieron 264,5 reclamos por cada 10.000 afiliados."`
  - Comando: `uv run pytest -q tests/domain/test_resumen.py` y luego VERIFICAR.
  - Hecho cuando: las 4 pruebas pasan y VERIFICAR termina sin errores.

- [x] **T8. Frase de resumen de la comparación.** RF-29, RF-32, RF-32a, RF-33, RF-34, RF-35, RF-36, RF-37
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/resumen.py` (modificar), `tests/domain/test_resumen.py` (modificar).
  - Pasos:
    1. Agrega a `tests/domain/test_resumen.py` las pruebas de abajo (importa también `pytest`, `ErrorDominio`, `EPS_INCLUIDAS`, `Eps`, `IndicadorEps` y `resumen_comparacion`). Constantes del módulo de pruebas: `SAVIA = Eps("savia", "Savia Salud", 493017)`, `NUEVA = Eps("nueva-eps", "Nueva EPS", 241341)`, `COOSALUD = Eps("coosalud", "Coosalud", 28096)`, `SANITAS = Eps("sanitas", "Sanitas", 103313)`, `SURA_MILLON = Eps("sura", "EPS Sura", 1_000_000)`. Córrelas: deben fallar con `ImportError`.
    2. En `app/domain/resumen.py` agrega `from collections.abc import Sequence`, `from decimal import Decimal`, `from app.domain.entidades import EPS_INCLUIDAS, IndicadorEps, Semestre`, `from app.domain.errores import ErrorDominio`, y `formatear_entero`, `redondear` al import de `app.domain.formato`; luego `_BANDA`, `_frase_una_eps` y `resumen_comparacion` del plan (sección 4).
  - Pruebas (en todas, `semestre = S1`; `TASA_MED` es la de T7 salvo que se diga `100.0`):
    - `test_una_eps_por_encima`: `[IndicadorEps(SAVIA, S1, 21736)]` → `"Savia Salud está 38 % por encima del total de Medellín."`
    - `test_una_eps_bandas` (parametrizada `(reclamos, esperado)` con `IndicadorEps(SURA_MILLON, S1, reclamos)` y tasa de Medellín `100.0`): `(13746, "EPS Sura está 37 % por encima del total de Medellín.")`, `(10530, "EPS Sura está 5 % por encima del total de Medellín.")`, `(10504, "EPS Sura está en línea con el total de Medellín.")`, `(10500, "EPS Sura está en línea con el total de Medellín.")`, `(9500, "EPS Sura está en línea con el total de Medellín.")`, `(9400, "EPS Sura está 6 % por debajo del total de Medellín.")`.
    - `test_varias_eps_la_mas_alta`: `[Savia 21736, Nueva 11790]` → `"De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: 488,5 reclamos por cada 10.000 afiliados."`
    - `test_varias_eps_ignora_sin_dato`: `[Savia 21736, Nueva 11790, Coosalud None]` → la misma frase de `test_varias_eps_la_mas_alta`.
    - `test_dos_eps_una_sin_dato_usa_plantilla_de_una`: `[Savia 21736, Coosalud None]` → `"Savia Salud está 38 % por encima del total de Medellín."`
    - `test_empate_nombra_la_primera`: con `A = Eps("sura", "EPS Sura", 1000)` y `B = Eps("savia", "Savia Salud", 1000)`, 50 reclamos cada una: `[A, B]` → `"De las 2 EPS elegidas, EPS Sura tiene la tasa más alta: 500,0 reclamos por cada 10.000 afiliados."`; `[B, A]` → `"De las 2 EPS elegidas, Savia Salud tiene la tasa más alta: 500,0 reclamos por cada 10.000 afiliados."`
    - `test_una_eps_sin_dato`: `[Coosalud None]` → `"No hay dato de Coosalud en el primer semestre de 2026."`
    - `test_una_eps_suprimida_sin_dato`: `[IndicadorEps(COOSALUD, S1, 3)]` → `"No hay dato de Coosalud en el primer semestre de 2026."`
    - `test_varias_eps_sin_dato`: `[Coosalud None, Sanitas None]` → `"No hay dato de las EPS elegidas en el primer semestre de 2026."`
    - `test_comparacion_sin_eps_falla`: `resumen_comparacion(S1, TASA_MED, [])` lanza `ErrorDominio`.
    - `test_comparacion_mas_de_seis_falla`: con `siete = [IndicadorEps(Eps(i, i, 1000), S1, 50) for i in EPS_INCLUIDAS] + [IndicadorEps(SAVIA, S1, 50)]`, `resumen_comparacion(S1, TASA_MED, siete)` lanza `ErrorDominio`.
    - `test_comparacion_repetidas_falla`: `[Savia 21736, Savia 21736]` lanza `ErrorDominio`.
  - Comando: `uv run pytest -q tests/domain/test_resumen.py` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `test_resumen.py` pasan y VERIFICAR termina sin errores.

- [x] **T9. Pureza del dominio y cierre.** RNF-1, RNF-3, RNF-4, RNF-5
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/domain/test_pureza_dominio.py` (crear).
  - Pasos:
    1. Crea `tests/domain/test_pureza_dominio.py` con:
       ```python
       import ast
       from pathlib import Path

       DOMINIO = Path(__file__).resolve().parents[2] / "app" / "domain"
       PROHIBIDOS = (
           "fastapi", "starlette", "pydantic", "pydantic_settings", "langchain",
           "langchain_google_genai", "slowapi", "app.http", "app.application",
           "app.infrastructure", "app.config", "os", "pathlib", "json", "io",
       )


       def _modulos(ruta: Path) -> set[str]:
           arbol = ast.parse(ruta.read_text(encoding="utf-8"))
           modulos: set[str] = set()
           for nodo in ast.walk(arbol):
               if isinstance(nodo, ast.Import):
                   modulos.update(alias.name for alias in nodo.names)
               elif isinstance(nodo, ast.ImportFrom):
                   modulos.add(nodo.module or "")
           return modulos


       def _archivos() -> list[Path]:
           return sorted(DOMINIO.glob("*.py"))
       ```
       y las pruebas de abajo. Ejecuta `uv run ruff format tests/domain/test_pureza_dominio.py`.
    2. Ejecuta VERIFICAR.
    3. Ejecuta `git diff --exit-code pyproject.toml uv.lock app/http openapi.json scripts`: no debe mostrar cambios.
    4. Ejecuta `uv run python -c "from app.domain.resumen import resumen_comparacion; from app.domain.entidades import Eps, IndicadorEps, Semestre; from app.domain.reglas import tasa_10k; s = Semestre('2026-S1'); print(resumen_comparacion(s, tasa_10k(92396, 2892394), [IndicadorEps(Eps('savia', 'Savia Salud', 493017), s, 21736)]))"`: debe imprimir `Savia Salud está 38 % por encima del total de Medellín.`
  - Pruebas:
    - `test_dominio_tiene_los_cinco_modulos`: los nombres de `_archivos()` son exactamente `["__init__.py", "entidades.py", "errores.py", "formato.py", "reglas.py", "resumen.py"]`.
    - `test_dominio_no_importa_otras_capas`: para cada archivo y cada módulo de `_modulos(archivo)`, ningún `p` de `PROHIBIDOS` cumple `modulo == p or modulo.startswith(p + ".")`; el mensaje del `assert` es `f"{archivo.name} importa {modulo}"`.
    - `test_dominio_no_abre_archivos`: ningún archivo contiene el texto `"open("`.
    - `test_dominio_no_usa_round`: ningún archivo contiene el texto `"round("` (sí puede contener `ROUND_HALF_UP`).
  - Comando: VERIFICAR, el `git diff` del paso 3 y el comando del paso 4.
  - Hecho cuando: VERIFICAR termina sin errores, el `git diff` no muestra cambios y el paso 4 imprime la frase esperada.

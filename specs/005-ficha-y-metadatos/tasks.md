# Tareas 005 — Ficha de una EPS y metadatos

Plan: `specs/005-ficha-y-metadatos/plan.md`. El código de referencia está en la **sección 4 del plan**: cópialo tal cual. Una tarea por llamada, en orden. **Pruebas primero**: escribe las pruebas, córrelas y comprueba que fallan; luego escribe el código; luego VERIFICAR.

Verificación común al final de cada tarea (**VERIFICAR**):

```
uv run ruff format . && uv run ruff check --fix . && uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

Si una línea pasa de 100 caracteres (E501) y es una cadena o un comentario, pártela con concatenación implícita entre paréntesis (el texto resultante debe quedar idéntico) o acorta el comentario.

Reglas fijas:
- No agregues dependencias (`uv add` está prohibido). Nunca leas `.env`.
- No crees `__init__.py` en `tests/` ni en sus subcarpetas.
- No toques `data/`, `scripts/` ni `specs/`.
- En las pruebas: `from fakes import RepositorioFalso`; las fixtures `cliente` (datos de `datos_minimos()`: solo `2026-S1`, seis EPS con 600 reclamos y 100.000 afiliados; motivos, específicos y riesgo solo de Savia) están en `tests/http/conftest.py`.
- Compara floats de `valor` y `porcentaje` con `==` (ya vienen redondeados a 1 decimal).
- Si una prueba falla y el código es igual al del plan, **para y repórtalo**: no cambies los valores esperados.
- Constantes de prueba comunes (defínelas en cada archivo que las use):
  - `S1 = Semestre("2026-S1")`, `S1_25 = Semestre("2025-S1")`
  - `M101 = Motivo("101", "Demora en servicios o entregas", "T101")`, `M102 = Motivo("102", "Negación de servicios o medicamentos", "T102")`
  - `NOTA_EPS = "Algunas clasificaciones no tienen cifra publicada; los porcentajes son sobre el total de reclamos del semestre."`
  - `def esp(codigo: str, reclamos: int | None) -> ConteoMotivoEspecifico: return ConteoMotivoEspecifico(MotivoEspecifico(codigo, codigo[:3], f"Específico {codigo}", "T"), reclamos)`
  - `def _t(c): return (c.clasificacion, c.etiqueta, c.reclamos, c.reclamos_texto, c.porcentaje, c.porcentaje_texto)`

---

- [x] **T1. Frase de la ficha, minúscula inicial y principales genérico.** RF-13, RF-14, RF-16, RF-19 a RF-23, RNF-2
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/formato.py`, `app/domain/resumen.py`, `app/domain/panorama.py`, `tests/domain/test_formato.py`, `tests/domain/test_resumen.py`, `tests/domain/test_panorama.py` (modificar los seis).
  - Pasos:
    1. Agrega las pruebas de abajo al final de los tres archivos de pruebas (agrega `minuscula_inicial` a la importación de `app.domain.formato`, `resumen_ficha` a la de `app.domain.resumen`, y `ConteoMotivoEspecifico`, `MotivoEspecifico` a la de `app.domain.conteos` en `test_panorama.py`; define `esp` como en el encabezado). Córrelas: deben fallar.
    2. Aplica 4.1, 4.2 y 4.3 del plan.
  - Pruebas en `tests/domain/test_formato.py`:
    - `test_minuscula_inicial` (parametrizada `(texto, esperado)`): `("Demora en servicios o entregas", "demora en servicios o entregas")`, `("Otro motivo", "otro motivo")`, `("", "")`.
  - Pruebas en `tests/domain/test_resumen.py` (usa `S1` existente; define `D101 = ("Demora en servicios o entregas", "45,0 %")` y `D102 = ("Negación de servicios o medicamentos", "42,1 %")`):
    - `test_ficha_dos_motivos`: `resumen_ficha(S1, "Savia Salud", 21736, [D101, D102]) == "En el primer semestre de 2026, el 45,0 % de los reclamos a Savia Salud fueron por demora en servicios o entregas y el 42,1 % por negación de servicios o medicamentos."`
    - `test_ficha_tres_motivos_usa_dos`: con `[D101, D102, ("Otro motivo", "1,0 %")]` → la misma frase de arriba.
    - `test_ficha_un_motivo`: `resumen_ficha(S1, "Savia Salud", 21736, [D101]) == "En el primer semestre de 2026, el 45,0 % de los reclamos a Savia Salud fueron por demora en servicios o entregas."`
    - `test_ficha_total_none` (parametrizada con `[D101]` y `[]`): `resumen_ficha(S1, "Savia Salud", None, motivos) == "No hay dato de Savia Salud en el primer semestre de 2026."`
    - `test_ficha_total_cero`: `resumen_ficha(S1, "Savia Salud", 0, [D101]) == "No hay motivos con cifra publicada de Savia Salud en el primer semestre de 2026."`
    - `test_ficha_sin_motivos`: `resumen_ficha(S1, "Savia Salud", 600, []) ==` la misma frase de `test_ficha_total_cero`.
    - `test_ficha_segundo_semestre`: `resumen_ficha(Semestre("2025-S2"), "Coosalud", 100, [("Demora en servicios o entregas", "50,0 %")]) == "En el segundo semestre de 2025, el 50,0 % de los reclamos a Coosalud fueron por demora en servicios o entregas."`
  - Pruebas en `tests/domain/test_panorama.py`:
    - `test_principales_especificos`: `[c.motivo.codigo for c in principales([esp("10101", 120), esp("10103", 150), esp("10104", 150), esp("10201", None), esp("10202", 0)])] == ["10103", "10104", "10101"]`.
    - `test_principales_especificos_hasta_cinco`: con `[esp(f"1010{n}", n * 10) for n in range(1, 7)]` → `["10106", "10105", "10104", "10103", "10102"]`.
  - Comando: `uv run pytest -q tests/domain` y luego VERIFICAR.
  - Hecho cuando: las pruebas nuevas y las anteriores de `tests/domain/` pasan y VERIFICAR termina sin errores.

- [x] **T2. Reglas de metadatos.** RF-26, RF-28, RF-31, RF-32
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/metadatos.py` (reemplazar completo), `tests/domain/test_metadatos.py` (crear).
  - Pasos:
    1. Crea `tests/domain/test_metadatos.py` con las pruebas de abajo. Importa `pytest`, `ErrorDominio` (de `app.domain.errores`), `Eps` (de `app.domain.entidades`) y de `app.domain.metadatos`: `LIMITES`, `MESES_COMPLETOS`, `ordenar_por_nombre`, `texto_fecha`, `texto_periodo`. Córrelas: deben fallar.
    2. Reemplaza `app/domain/metadatos.py` por 4.4 del plan (conserva `Fuente` y `Metadatos` tal como quedan en 4.4).
  - Pruebas:
    - `test_texto_periodo` (parametrizada `(desde, hasta, texto)`): `("2025-01", "2026-06", "Enero de 2025 a junio de 2026")`, `("2025-07", "2025-12", "Julio de 2025 a diciembre de 2025")`, `("2026-09", "2026-11", "Septiembre de 2026 a noviembre de 2026")`.
    - `test_texto_periodo_invalido` (parametrizada): `("2026-13", "2026-06")`, `("2025-01", "junio")` → `pytest.raises(ErrorDominio)`.
    - `test_texto_fecha` (parametrizada `(valor, texto)`): `("2026-12-01", "1 de diciembre de 2026")`, `("2025-01-09", "9 de enero de 2025")`, `("2024-02-29", "29 de febrero de 2024")`, `("2026-10-31", "31 de octubre de 2026")`.
    - `test_texto_fecha_respaldo` (parametrizada `valor`): `"diciembre"`, `"20261201"`, `"2026-13-01"`, `"2026-02-30"`, `"2026-12-1"`, `"2026-12-01 "`, `""`, `"٢٠٢٦-12-01"` → `texto_fecha(valor) == valor`.
    - `test_meses_completos`: `len(MESES_COMPLETOS) == 12`, `MESES_COMPLETOS[0] == "enero"`, `MESES_COMPLETOS[8] == "septiembre"`, `MESES_COMPLETOS[11] == "diciembre"`.
    - `test_ordenar_por_nombre`: con `[Eps("savia", "Savia Salud", 1000), Eps("sura", "EPS Sura", 1000), Eps("coosalud", "Coosalud", 1000), Eps("nueva-eps", "Nueva EPS", 1000), Eps("sanitas", "Sanitas", 1000), Eps("salud-total", "Salud Total", 1000)]` → `[e.id for e in ordenar_por_nombre(lista)] == ["coosalud", "sura", "nueva-eps", "salud-total", "sanitas", "savia"]`.
    - `test_ordenar_sin_mayusculas`: `[e.id for e in ordenar_por_nombre([Eps("savia", "B", 1000), Eps("sura", "aa", 1000)])] == ["sura", "savia"]`.
    - `test_limites_exactos`: `LIMITES ==` la tupla de los cinco textos de RF-32 de la spec, en orden y carácter por carácter: `"Solo incluye reclamos de residentes de Medellín a las seis EPS con 1.000 afiliados o más, en los regímenes contributivo y subsidiado."`, `"Los afiliados son una foto de noviembre de 2026 y se usan para todos los semestres. Si una EPS ganó o perdió afiliados, el cambio de su tasa se distorsiona."`, `"Los afiliados superan la población que proyecta el DANE para 2026; las tasas sirven para comparar EPS, no como porcentaje de la población."`, `"Más reclamos puede reflejar peor servicio o más uso del canal de Supersalud."`, `"No se publican conteos de reclamos entre 1 y 4."`
  - Comando: `uv run pytest -q tests/domain` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/domain/` pasan (incluida la pureza, que no cambia) y VERIFICAR termina sin errores.

- [x] **T3. Piezas públicas del panorama y repositorio falso ampliado.** RF-10, RF-37, RNF-2, RNF-6
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/application/panorama.py` (reemplazar completo), `tests/fakes.py` (modificar), `tests/application/test_panorama_servicio.py` (modificar).
  - Pasos:
    1. Agrega al final de `tests/application/test_panorama_servicio.py` las pruebas de abajo (importa `base_disponible`, `elegir_semestre`, `opciones_semestre` de `app.application.panorama`; `ConteoMotivoEspecifico`, `MotivoEspecifico` de `app.domain.conteos`; define `S1` y `esp`). Córrelas: deben fallar.
    2. Reemplaza `app/application/panorama.py` por 4.5 del plan y aplica 4.14 en `tests/fakes.py`.
  - Pruebas (usa `D = (Semestre("2025-S1"), Semestre("2026-S1"))`):
    - `test_elegir_semestre`: `elegir_semestre(D, None) == Semestre("2026-S1")`; `elegir_semestre(D, Semestre("2025-S1")) == Semestre("2025-S1")`; `elegir_semestre(D, Semestre("2024-S1"))` lanza `SemestreNoDisponible`.
    - `test_base_disponible`: `base_disponible(Semestre("2026-S1"), D) == Semestre("2025-S1")`; `base_disponible(Semestre("2025-S1"), D) is None`.
    - `test_opciones_semestre`: `[(o.codigo, o.etiqueta) for o in opciones_semestre(D)] == [("2026-S1", "Primer semestre de 2026"), ("2025-S1", "Primer semestre de 2025")]`.
    - `test_falso_especificos`: `RepositorioFalso().motivos_especificos("savia", S1) == ()`; con `RepositorioFalso(especificos_de={("savia", "2026-S1"): (esp("10101", 120),)})` devuelve `(esp("10101", 120),)`; `RepositorioFalso().motivos_especificos("epm", S1)` lanza `EpsDesconocida`.
    - `test_falso_meta`: `RepositorioFalso().metadatos().afiliados_descargados == "2026-12-01"`.
  - Comando: `uv run pytest -q` y luego VERIFICAR.
  - Hecho cuando: toda la suite pasa (las pruebas de 004 sin cambios), `grep -n "_indicador_eps\|_punto\|def _motivos\|_clasificaciones" app/application/panorama.py` no muestra nada y VERIFICAR termina sin errores.

- [x] **T4. Servicio de la ficha.** RF-1 a RF-3, RF-5, RF-6, RF-10 a RF-24, RNF-1, RNF-6
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/application/ficha.py` (crear), `tests/application/test_ficha_servicio.py` (crear).
  - Pasos:
    1. Crea `tests/application/test_ficha_servicio.py` con las pruebas de abajo. Importa `pytest`, `RepositorioFalso`, `ServicioFicha` (de `app.application.ficha`), `EpsDesconocida`, `SemestreNoDisponible` (de `app.application.puertos`), `ConteoMotivo`, `ConteoMotivoEspecifico`, `ConteoRiesgo`, `Motivo`, `MotivoEspecifico` (de `app.domain.conteos`), `Semestre`, `Variacion` (de `app.domain.reglas`). Define `S1`, `M101`, `M102`, `M103 = Motivo("103", "Demora en autorizaciones", "T103")`, `NOTA_EPS`, `esp`, `_t`, y `RES_SIN = "No hay motivos con cifra publicada de Savia Salud en el primer semestre de 2026."`. Córrelas: deben fallar.
    2. Crea `app/application/ficha.py` copiando 4.6 del plan.
  - Pruebas (en todas `s = ServicioFicha(RepositorioFalso(...))`; sin argumentos si no se dice):
    - `test_ficha_base`: `f = s.obtener("savia")` → `f.eps_id == "savia"`, `f.nombre == "Savia Salud"`, `f.semestre == "2026-S1"`, `f.semestre_base == "2025-S1"`, `[(o.codigo, o.etiqueta) for o in f.semestres_disponibles] == [("2026-S1", "Primer semestre de 2026"), ("2025-S1", "Primer semestre de 2025")]`; `i = f.indicador` con `i.serie_id == "savia"`, `i.etiqueta == "Savia Salud"`, `i.valor == 60.0`, `i.texto == "60,0"`, `i.reclamos == 600`, `i.reclamos_texto == "600"`, `i.afiliados == 100_000`, `i.afiliados_texto == "100.000"`, `i.variacion == Variacion(0.0, "0,0 %", "estable")`.
    - `test_ficha_otra_eps`: `f = s.obtener("coosalud")` → `f.nombre == "Coosalud"`, `f.indicador.serie_id == "coosalud"`, `f.serie.serie_id == "coosalud"`, `f.riesgo.etiqueta == "Coosalud"`.
    - `test_ficha_sin_base`: `f = s.obtener("savia", Semestre("2025-S1"))` → `f.semestre_base is None`, `f.indicador.variacion is None`.
    - `test_ficha_eps_desconocida` (parametrizada con `"epm"`, `"Savia"`, `"savia "`): `s.obtener(eps)` lanza `EpsDesconocida`.
    - `test_ficha_eps_antes_que_semestre`: `s.obtener("epm", Semestre("2024-S1"))` lanza `EpsDesconocida` (no `SemestreNoDisponible`).
    - `test_ficha_semestre_no_disponible`: `s.obtener("savia", Semestre("2024-S1"))` lanza `SemestreNoDisponible`.
    - `test_ficha_serie`: `f = s.obtener("savia")` → `f.serie.etiqueta == "Savia Salud"`, `len(f.serie.puntos) == 12`; `f.serie.puntos[0]` con `periodo == "2025-01"`, `etiqueta == "ene 2025"`, `semestre == "2025-S1"`, `valor == 10.0`, `texto == "10,0"`; `f.serie.puntos[-1].etiqueta == "jun 2026"`.
    - `test_ficha_meses_none`: `RepositorioFalso(meses_null={("2026-01", "savia"), ("2026-02", "savia")})` → en `f.serie.puntos`, los de `periodo` `"2026-01"` y `"2026-02"` tienen `valor is None` y `texto == "sin dato"`; el de `"2026-03"` tiene `valor == 10.0`.
    - `test_ficha_motivos_y_resumen`: `motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 300), ConteoMotivo(M102, 200), ConteoMotivo(M103, None))}` → `[(m.codigo, m.reclamos, m.reclamos_texto, m.porcentaje, m.porcentaje_texto) for m in f.motivos.principales] == [("101", 300, "300", 50.0, "50,0 %"), ("102", 200, "200", 33.3, "33,3 %")]`; `f.motivos.serie_id == "savia"`; `f.motivos.nota is None`; `f.resumen == "En el primer semestre de 2026, el 50,0 % de los reclamos a Savia Salud fueron por demora en servicios o entregas y el 33,3 % por negación de servicios o medicamentos."`
    - `test_ficha_un_motivo`: `motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 300),)}` → `f.resumen == "En el primer semestre de 2026, el 50,0 % de los reclamos a Savia Salud fueron por demora en servicios o entregas."`
    - `test_ficha_sin_motivos`: repositorio por defecto → `f.motivos.principales == ()`, `f.motivos_especificos.principales == ()`, `f.resumen == RES_SIN`.
    - `test_ficha_total_none`: `reclamos={("2026-S1", "savia"): None}`, `motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 300),)}` → `f.indicador.valor is None`, `f.indicador.texto == "sin dato"`, `f.indicador.reclamos is None`, `f.indicador.reclamos_texto == "menos de 5"`, `f.indicador.variacion is None`; `m = f.motivos.principales[0]` con `m.porcentaje is None` y `m.porcentaje_texto == "sin dato"`; `f.resumen == "No hay dato de Savia Salud en el primer semestre de 2026."`
    - `test_ficha_total_none_sin_motivos`: `reclamos={("2026-S1", "savia"): None}` → `f.resumen == "No hay dato de Savia Salud en el primer semestre de 2026."`
    - `test_ficha_total_cero`: `reclamos={("2026-S1", "savia"): 0}`, `motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 50),)}` → `f.indicador.valor == 0.0`, `f.indicador.texto == "0,0"`, `f.motivos.principales[0].porcentaje is None`, `f.resumen == RES_SIN`.
    - `test_ficha_especificos`: `especificos_de={("savia", "2026-S1"): (esp("10101", 120), esp("10103", 150), esp("10104", 150), esp("10201", None), esp("10202", 0))}` → `[(m.codigo, m.etiqueta, m.reclamos, m.porcentaje, m.porcentaje_texto) for m in f.motivos_especificos.principales] == [("10103", "Específico 10103", 150, 25.0, "25,0 %"), ("10104", "Específico 10104", 150, 25.0, "25,0 %"), ("10101", "Específico 10101", 120, 20.0, "20,0 %")]`; `f.motivos_especificos.serie_id == "savia"`; `f.motivos_especificos.nota is None`.
    - `test_ficha_especificos_hasta_cinco`: `especificos_de={("savia", "2026-S1"): tuple(esp(f"1010{n}", n * 10) for n in range(1, 7))}` → `[m.codigo for m in f.motivos_especificos.principales] == ["10106", "10105", "10104", "10103", "10102"]`.
    - `test_ficha_riesgo_incompleto`: `riesgo_de={("savia", "2026-S1"): (ConteoRiesgo("simple", 400), ConteoRiesgo("priorizado", None))}` → `[_t(c) for c in f.riesgo.clasificaciones] == [("simple", "Simple", 400, "400", 66.7, "66,7 %"), ("priorizado", "Priorizado", None, "menos de 5", None, "sin dato")]`; `f.riesgo.nota == NOTA_EPS`.
    - `test_ficha_riesgo_solo_simple`: `riesgo_de={("savia", "2026-S1"): (ConteoRiesgo("simple", 300),)}` → `[_t(c) for c in f.riesgo.clasificaciones] == [("simple", "Simple", 300, "300", 50.0, "50,0 %")]`; `f.riesgo.nota == NOTA_EPS`.
    - `test_ficha_riesgo_completo`: tres clasificaciones `simple` 300, `priorizado` 200, `vital` 100 → `f.riesgo.nota is None` y `[c.porcentaje for c in f.riesgo.clasificaciones] == [50.0, 33.3, 16.7]`.
  - Comando: `uv run pytest -q tests/application` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/application/` pasan (incluida `test_aplicacion_no_importa_otras_capas`) y VERIFICAR termina sin errores.

- [x] **T5. Metadatos en la capa de aplicación.** RF-26 a RF-32
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/application/metadatos.py` (crear), `tests/application/test_metadatos_servicio.py` (crear).
  - Pasos:
    1. Crea `tests/application/test_metadatos_servicio.py` con las pruebas de abajo. Importa `pytest`, `RepositorioFalso`, de `app.application.metadatos`: `EpsIncluida`, `Periodo`, `armar_metadatos`; de `app.domain.metadatos`: `LIMITES`, `Fuente`, `Metadatos`. Define `def meta(desde="2025-01", hasta="2026-06", fecha="2026-12-01", fuentes=(Fuente("Supersalud", "CC BY 4.0"),)) -> Metadatos: return Metadatos("Medellín (05001)", desde, hasta, 1000, fecha, fuentes)`. Córrelas: deben fallar.
    2. Crea `app/application/metadatos.py` copiando 4.7 del plan.
  - Pruebas (`m = armar_metadatos(RepositorioFalso())` salvo que se diga otra cosa):
    - `test_metadatos_base`: `m.territorio == "Medellín (05001)"`; `m.periodo == Periodo("2025-01", "2026-06", "Enero de 2025 a junio de 2026")`; `[(o.codigo, o.etiqueta) for o in m.semestres] == [("2026-S1", "Primer semestre de 2026"), ("2025-S1", "Primer semestre de 2025")]`; `m.afiliados_descargados == "2026-12-01"`; `m.afiliados_descargados_texto == "1 de diciembre de 2026"`; `m.filas_leidas == 1000`; `m.filas_leidas_texto == "1.000"`; `m.fuentes == (Fuente("Supersalud", "CC BY 4.0"),)`; `m.limites == LIMITES`.
    - `test_metadatos_eps_por_nombre`: `[(e.eps_id, e.nombre) for e in m.eps] == [("coosalud", "Coosalud"), ("sura", "EPS Sura"), ("nueva-eps", "Nueva EPS"), ("salud-total", "Salud Total"), ("sanitas", "Sanitas"), ("savia", "Savia Salud")]`; `m.eps[0] == EpsIncluida("coosalud", "Coosalud", 100_000, "100.000")`.
    - `test_metadatos_fecha_respaldo` (parametrizada `valor`: `"diciembre"`, `"20261201"`, `"2026-13-01"`, `"2026-02-30"`): `m = armar_metadatos(RepositorioFalso(meta=meta(fecha=valor)))` → `m.afiliados_descargados == valor` y `m.afiliados_descargados_texto == valor`.
    - `test_metadatos_otro_periodo`: `RepositorioFalso(meta=meta(desde="2025-07", hasta="2025-12"))` → `m.periodo.texto == "Julio de 2025 a diciembre de 2025"`.
    - `test_metadatos_fuentes_en_orden`: `RepositorioFalso(meta=meta(fuentes=(Fuente("B", "x"), Fuente("A", "y"))))` → `m.fuentes == (Fuente("B", "x"), Fuente("A", "y"))`.
  - Comando: `uv run pytest -q tests/application` y luego VERIFICAR.
  - Hecho cuando: las pruebas de `tests/application/` pasan y VERIFICAR termina sin errores.

- [x] **T6. Ruta de la ficha, esquemas y contrato.** RF-1 a RF-10, RF-35, RF-37, RNF-5
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: `app/http/esquemas.py`, `app/http/dependencias.py`, `app/main.py` (modificar), `app/http/rutas/ficha.py` (crear), `tests/http/test_ficha_http.py` (crear), `openapi.json` (regenerar).
  - Pasos:
    1. Crea `tests/http/test_ficha_http.py` con las pruebas de abajo. Usa la fixture `cliente`. Importa `pytest` y `from app.main import app as app_principal`. Define `FICHA = "/api/v1/eps"`, `NOTA_EPS`, `ERR_SEM = [{"campo": "query.semestre", "mensaje": "El semestre debe tener la forma AAAA-S1 o AAAA-S2."}]`. Córrelas: deben fallar.
    2. Agrega 4.8 al final de `app/http/esquemas.py`; aplica 4.10 en `app/http/dependencias.py`; crea `app/http/rutas/ficha.py` con 4.11; aplica la parte T6 de 4.13 en `app/main.py`.
    3. Ejecuta `uv run python scripts/exportar_openapi.py`.
  - Pruebas:
    - `test_ficha_200`: `r = cliente.get(f"{FICHA}/savia")` → 200; `r.headers["cache-control"] == "public, max-age=600"`; `d = r.json()["data"]`: `set(d) == {"epsId", "nombre", "resumen", "semestre", "semestreBase", "semestresDisponibles", "indicador", "serie", "motivos", "motivosEspecificos", "riesgo"}`, `d["epsId"] == "savia"`, `d["nombre"] == "Savia Salud"`, `d["semestre"] == "2026-S1"`, `d["semestreBase"] is None`, `d["semestresDisponibles"] == [{"codigo": "2026-S1", "etiqueta": "Primer semestre de 2026"}]`, `d["indicador"]["valor"] == 60.0`, `d["indicador"]["variacion"] is None`; `r.json()["meta"] == {"datosHasta": "2026-06", "unidad": "reclamos por cada 10.000 afiliados"}`.
    - `test_ficha_contenido`: `d = cliente.get(f"{FICHA}/savia").json()["data"]` → `[(m["codigo"], m["porcentajeTexto"]) for m in d["motivos"]["principales"]] == [("101", "50,0 %"), ("102", "33,3 %")]`; `[(m["codigo"], m["porcentajeTexto"]) for m in d["motivosEspecificos"]["principales"]] == [("10103", "25,0 %"), ("10101", "20,0 %"), ("10201", "15,0 %")]`; `d["motivosEspecificos"]["principales"][0]["etiqueta"] == "Falta de oportunidad en la atención en otros servicios de salud"`; `[(c["clasificacion"], c["porcentajeTexto"]) for c in d["riesgo"]["clasificaciones"]] == [("simple", "66,7 %"), ("priorizado", "25,0 %"), ("vital", "5,0 %")]`; `d["riesgo"]["nota"] is None`; `d["motivos"]["nota"] is None`; `len(d["serie"]["puntos"]) == 6`; `d["serie"]["puntos"][0]["etiqueta"] == "ene 2026"`; `d["resumen"] == "En el primer semestre de 2026, el 50,0 % de los reclamos a Savia Salud fueron por demora en servicios o entregas y el 33,3 % por negación de servicios o medicamentos."`
    - `test_ficha_sin_motivos`: `d = cliente.get(f"{FICHA}/sura").json()["data"]` → `d["motivos"]["principales"] == []`, `d["motivosEspecificos"]["principales"] == []`, `d["riesgo"]["clasificaciones"] == []`, `d["riesgo"]["nota"] == NOTA_EPS`, `d["resumen"] == "No hay motivos con cifra publicada de EPS Sura en el primer semestre de 2026."`
    - `test_ficha_misma_forma_que_panorama`: `d = cliente.get(f"{FICHA}/savia").json()["data"]`; `p = cliente.get("/api/v1/panorama/comparacion", params={"eps": "savia"}).json()["data"]` → `set(d["indicador"]) == set(p["indicadores"][1])`, `set(d["serie"]) == set(p["series"][1])`, `set(d["motivos"]) == set(p["motivos"][1])`, `set(d["motivosEspecificos"]) == set(p["motivos"][1])`, `set(d["riesgo"]) == set(p["riesgo"][1])`, `set(d["motivosEspecificos"]["principales"][0]) == set(p["motivos"][1]["principales"][0])`.
    - `test_ficha_semestre_valido`: `cliente.get(f"{FICHA}/savia", params={"semestre": "2026-S1"})` → 200 y `data.semestre == "2026-S1"`.
    - `test_ficha_eps_inexistente_404` (parametrizada `eps`: `"epm"`, `"Savia"`, `"savia%20"`, `"epmxyz"`): `r = cliente.get(f"{FICHA}/{eps}")` → 404; `r.headers["content-type"].startswith("application/problem+json")`; `r.json()["detail"] == "La EPS pedida no existe."`; `r.json()["title"] == "No encontrado"`; `"errores" not in r.json()`.
    - `test_ficha_404_sin_id_en_detail`: `r = cliente.get(f"{FICHA}/epmxyz")` → `"epmxyz" not in r.json()["detail"]` y `r.json()["instance"] == "/api/v1/eps/epmxyz"`.
    - `test_ficha_semestre_invalido_400` (parametrizada con `""`, `"2026-S3"`, `"2026s1"`): `r = cliente.get(f"{FICHA}/savia", params={"semestre": valor})` → `r.status_code == 400`, `r.status_code != 422`, `r.json()["errores"] == ERR_SEM`.
    - `test_ficha_semestre_no_disponible_404`: `r = cliente.get(f"{FICHA}/savia", params={"semestre": "2024-S1"})` → 404, `r.json()["detail"] == "El semestre pedido no está disponible."`, `"errores" not in r.json()`.
    - `test_ficha_precedencia`: `cliente.get(f"{FICHA}/epm", params={"semestre": "2026-S3"})` → 400 con `errores == ERR_SEM`; `cliente.get(f"{FICHA}/epm", params={"semestre": "2024-S1"})` → 404 con `detail == "La EPS pedida no existe."`.
    - `test_ficha_semestre_repetido`: `cliente.get(f"{FICHA}/savia?semestre=2024-S1&semestre=2026-S1")` → 200; `cliente.get(f"{FICHA}/savia?semestre=2026-S1&semestre=2024-S1")` → 404 con `detail == "El semestre pedido no está disponible."`; `cliente.get(f"{FICHA}/savia?semestre=2026-S3&semestre=2026-S1")` → 200.
    - `test_ficha_errores_sin_cache_publico`: para `f"{FICHA}/epm"`, `f"{FICHA}/savia?semestre=2026-S3"` y `f"{FICHA}/savia?semestre=2024-S1"`: `c = r.headers.get("cache-control", "")` → `"public" not in c` y `"max-age" not in c`.
    - `test_rutas_inexistentes`: para `f"{FICHA}/sa%2Fvia"`, `FICHA` y `f"{FICHA}/savia/extra"` → 404 con `detail == "La ruta pedida no existe."`; además `cliente.get(f"{FICHA}/sa%2Fvia").json()["instance"] == "/api/v1/eps/sa/via"`.
    - `test_openapi_ficha`: `esquema = app_principal.openapi()`; `op = esquema["paths"]["/api/v1/eps/{epsId}"]["get"]` → `set(op["responses"]) == {"200", "400", "404", "500"}`; `op["responses"]["200"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/RespuestaFicha"}`; para `c` en `("400", "404", "500")`: `list(op["responses"][c]["content"]) == ["application/problem+json"]` y su `schema == {"$ref": "#/components/schemas/ProblemaDto"}`; `{p["name"]: (p["in"], p["required"], p["schema"]) for p in op["parameters"]} == {"epsId": ("path", True, {"type": "string"}), "semestre": ("query", False, {"type": "string"})}`; `props = esquema["components"]["schemas"]["FichaDto"]["properties"]` con `props["indicador"] == {"$ref": "#/components/schemas/IndicadorDto"}` y `props["motivosEspecificos"] == {"$ref": "#/components/schemas/SerieMotivosDto"}`.
  - Comando: `uv run pytest -q tests/http` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/http/` pasan (incluidas `test_contrato.py` con el `openapi.json` regenerado y las de panorama y salud) y VERIFICAR termina sin errores. Si falla solo `test_rutas_inexistentes` por el `instance` de `%2F`, para y repórtalo.

- [x] **T7. Ruta de metadatos, esquemas y contrato.** RF-25, RF-33, RF-34, RF-36, RF-37, RNF-5
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: `app/http/esquemas.py`, `app/main.py` (modificar), `app/http/rutas/metadatos.py` (crear), `tests/http/test_metadatos_http.py` (crear), `openapi.json` (regenerar).
  - Pasos:
    1. Crea `tests/http/test_metadatos_http.py` con las pruebas de abajo. Usa la fixture `cliente`. Importa `from app.domain.metadatos import LIMITES` y `from app.main import app as app_principal`. Define `META = "/api/v1/metadatos"`. Córrelas: deben fallar.
    2. Agrega 4.9 al final de `app/http/esquemas.py`; crea `app/http/rutas/metadatos.py` con 4.12; aplica la parte T7 de 4.13 en `app/main.py`.
    3. Ejecuta `uv run python scripts/exportar_openapi.py`.
  - Pruebas:
    - `test_metadatos_200`: `r = cliente.get(META)` → 200; `r.headers["cache-control"] == "public, max-age=3600"`; `r.json() == {"data": {"territorio": "Medellín (05001)", "periodo": {"desde": "2026-01", "hasta": "2026-06", "texto": "Enero de 2026 a junio de 2026"}, "semestres": [{"codigo": "2026-S1", "etiqueta": "Primer semestre de 2026"}], "afiliadosDescargados": "2026-12-01", "afiliadosDescargadosTexto": "1 de diciembre de 2026", "filasLeidas": 1000, "filasLeidasTexto": "1.000", "fuentes": [{"nombre": "Supersalud", "licencia": "CC BY 4.0"}, {"nombre": "ADRES", "licencia": "CC BY-SA 4.0"}], "eps": [{"epsId": "coosalud", "nombre": "Coosalud", "afiliados": 100000, "afiliadosTexto": "100.000"}, {"epsId": "sura", "nombre": "EPS Sura", "afiliados": 100000, "afiliadosTexto": "100.000"}, {"epsId": "nueva-eps", "nombre": "Nueva EPS", "afiliados": 100000, "afiliadosTexto": "100.000"}, {"epsId": "salud-total", "nombre": "Salud Total", "afiliados": 100000, "afiliadosTexto": "100.000"}, {"epsId": "sanitas", "nombre": "Sanitas", "afiliados": 100000, "afiliadosTexto": "100.000"}, {"epsId": "savia", "nombre": "Savia Salud", "afiliados": 100000, "afiliadosTexto": "100.000"}], "limites": list(LIMITES)}, "meta": {"datosHasta": "2026-06"}}`.
    - `test_metadatos_ignora_parametros`: `cliente.get(META, params={"eps": "savia", "semestre": "2026-S3"}).json() == cliente.get(META).json()` y su `status_code == 200`.
    - `test_meta_igual_a_salud`: `cliente.get(META).json()["meta"]["datosHasta"] == cliente.get("/api/v1/salud").json()["data"]["version"]`.
    - `test_openapi_metadatos`: `op = app_principal.openapi()["paths"]["/api/v1/metadatos"]["get"]` → `set(op["responses"]) == {"200", "500"}`; `op["responses"]["200"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/RespuestaMetadatos"}`; `list(op["responses"]["500"]["content"]) == ["application/problem+json"]`; `op.get("parameters", []) == []`.
  - Comando: `uv run pytest -q tests/http` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/http/` pasan (incluida `test_contrato.py` con el `openapi.json` regenerado) y VERIFICAR termina sin errores.

- [x] **T8. Cifras reales y privacidad.** RF-11 a RF-19, RF-24, RF-26 a RF-33
  - Skills: `sdd`, `api-fastapi`, `reglas-de-datos`.
  - Archivos: `tests/http/test_ficha_datos_reales.py` (crear). No se cambia código; si una prueba falla, para y repórtalo (no ajustes los valores esperados).
  - Pasos:
    1. Crea el archivo con la fixture `@pytest.fixture(scope="module") def cliente_real() -> TestClient: return TestClient(crear_app(Config(_env_file=None, datos_dir=Path("data/processed"))))` (importa `Path`, `pytest`, `TestClient`, `Config` de `app.config`, `crear_app` de `app.main`, `EPS_INCLUIDAS` de `app.domain.entidades`) y las pruebas de abajo. Define `FICHA = "/api/v1/eps"`, `NOTA_EPS` y `def _conteos(x) -> list`: devuelve todos los valores de las claves `"reclamos"` en diccionarios y listas anidados (recursiva).
    2. Córrelas.
  - Pruebas:
    - `test_savia_indicador`: `d = cliente_real.get(f"{FICHA}/savia").json()["data"]` → `d["semestre"] == "2026-S1"`, `d["semestreBase"] == "2025-S1"`; `d["indicador"] == {"serieId": "savia", "etiqueta": "Savia Salud", "valor": 440.9, "texto": "440,9", "reclamos": 21736, "reclamosTexto": "21.736", "afiliados": 493017, "afiliadosTexto": "493.017", "variacion": {"porcentaje": 48.1, "texto": "+48,1 %", "tendencia": "sube"}}`.
    - `test_savia_motivos`: mismo `d` → `[(m["codigo"], m["reclamos"], m["porcentajeTexto"]) for m in d["motivos"]["principales"]] == [("101", 9791, "45,0 %"), ("102", 9158, "42,1 %"), ("103", 1872, "8,6 %"), ("404", 598, "2,8 %"), ("201", 130, "0,6 %")]`; `d["motivos"]["principales"][0]["etiqueta"] == "Demora en servicios o entregas"`; `d["motivos"]["principales"][1]["etiqueta"] == "Negación de servicios o medicamentos"`.
    - `test_savia_especificos`: `[(m["codigo"], m["reclamos"], m["porcentajeTexto"]) for m in d["motivosEspecificos"]["principales"]] == [("10101", 5161, "23,7 %"), ("10201", 5131, "23,6 %"), ("10103", 3284, "15,1 %"), ("10203", 2435, "11,2 %"), ("10204", 1475, "6,8 %")]`; `d["motivosEspecificos"]["principales"][0]["etiqueta"] == "Falta de oportunidad en las citas o consultas"`.
    - `test_savia_resumen`: `d["resumen"] == "En el primer semestre de 2026, el 45,0 % de los reclamos a Savia Salud fueron por demora en servicios o entregas y el 42,1 % por negación de servicios o medicamentos."`
    - `test_savia_serie`: `p = d["serie"]["puntos"]` → `len(p) == 18`, `p[0]["etiqueta"] == "ene 2025"`, `p[-1]["etiqueta"] == "jun 2026"`.
    - `test_sin_base` (parametrizada con `"2025-S2"`, `"2025-S1"`): `d = cliente_real.get(f"{FICHA}/savia", params={"semestre": s}).json()["data"]` → `d["semestre"] == s`, `d["semestreBase"] is None`, `d["indicador"]["variacion"] is None`.
    - `test_coosalud_riesgo`: `d = cliente_real.get(f"{FICHA}/coosalud", params={"semestre": "2025-S1"}).json()["data"]` → `d["riesgo"]["clasificaciones"] == [{"clasificacion": "simple", "etiqueta": "Simple", "reclamos": 995, "reclamosTexto": "995", "porcentaje": 71.5, "porcentajeTexto": "71,5 %"}]` y `d["riesgo"]["nota"] == NOTA_EPS`.
    - `test_solo_simple` (parametrizada con `eps` en `("coosalud", "sanitas")` y `s` en `("2025-S1", "2025-S2", "2026-S1")`): `r = cliente_real.get(f"{FICHA}/{eps}", params={"semestre": s}).json()["data"]["riesgo"]` → `[c["clasificacion"] for c in r["clasificaciones"]] == ["simple"]` y `r["nota"] == NOTA_EPS`.
    - `test_metadatos_reales`: `j = cliente_real.get("/api/v1/metadatos").json()`; `m = j["data"]` → `m["territorio"] == "Medellín (05001)"`; `m["periodo"] == {"desde": "2025-01", "hasta": "2026-06", "texto": "Enero de 2025 a junio de 2026"}`; `[s["codigo"] for s in m["semestres"]] == ["2026-S1", "2025-S2", "2025-S1"]`; `m["afiliadosDescargados"] == "2026-12-01"`; `m["afiliadosDescargadosTexto"] == "1 de diciembre de 2026"`; `m["filasLeidas"] == 3293183`; `m["filasLeidasTexto"] == "3.293.183"`; `m["fuentes"] == [{"nombre": "Supersalud, base de reclamos en salud", "licencia": "CC BY 4.0"}, {"nombre": "ADRES, afiliados BDUA (datos.gov.co: tq4m-hmg2, d7a5-cnra)", "licencia": "CC BY-SA 4.0"}]`; `[(e["epsId"], e["afiliados"]) for e in m["eps"]] == [("coosalud", 28096), ("sura", 1683162), ("nueva-eps", 241341), ("salud-total", 343465), ("sanitas", 103313), ("savia", 493017)]`; `len(m["limites"]) == 5`; `j["meta"] == {"datosHasta": "2026-06"}`; `cliente_real.get("/api/v1/salud").json()["data"]["version"] == "2026-06"`.
    - `test_privacidad_ficha` (parametrizada con `"2025-S1"`, `"2025-S2"`, `"2026-S1"`): para cada `e` en `EPS_INCLUIDAS`, `v = _conteos(cliente_real.get(f"{FICHA}/{e}", params={"semestre": s}).json())` → `v` no está vacía y ningún entero cumple `1 <= x <= 4`.
  - Comando: `uv run pytest -q tests/http/test_ficha_datos_reales.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan sin cambiar código ni valores esperados y VERIFICAR termina sin errores.

- [x] **T9. Arquitectura con nombres reales y contrato al día.** (documentación; RF-35, RF-36)
  - Skills: `sdd`.
  - Archivos: `docs/proyecto/arquitectura.md` (modificar solo lo que indica 4.15 del plan); `openapi.json` (regenerar).
  - Pasos:
    1. Aplica las siete ediciones de la tabla 4.15 del plan, una por una, sin cambiar otras secciones.
    2. Ejecuta `uv run python scripts/exportar_openapi.py`.
  - Comando: `uv run python scripts/exportar_openapi.py && uv run pytest -q && ! grep -n "PanoramaService\|FichaEpsService\|CatalogoService\|PanoramaResponse\|FichaEpsResponse\|MetadatosResponse" docs/proyecto/arquitectura.md`
  - Hecho cuando: el comando termina con código 0 (pruebas en verde, incluida `test_openapi_json_coincide_con_app` con el `openapi.json` recién regenerado, y ningún nombre viejo en `arquitectura.md`), y en esta tarea no cambió ningún archivo aparte de `docs/proyecto/arquitectura.md` y, si el exportador lo reescribió, `openapi.json`.

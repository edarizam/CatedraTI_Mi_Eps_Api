# Tareas 004 — Panorama de Medellín y comparación de EPS

Plan: `specs/004-panorama/plan.md`. El código de referencia está en la **sección 4 del plan**: cópialo tal cual. Una tarea por llamada, en orden; **pruebas primero** (escribe las pruebas, córrelas y comprueba que fallan; luego escribe el código; luego VERIFICAR).

Verificación común al final de cada tarea (**VERIFICAR**):

```
uv run ruff format . && uv run ruff check --fix . && uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

Si una línea pasa de 100 caracteres (E501) y es una cadena o un comentario, pártela con concatenación implícita entre paréntesis o acorta el comentario.

Reglas fijas:
- No agregues dependencias (`uv add` está prohibido). Nunca leas `.env`.
- No crees `__init__.py` en `tests/` ni en sus subcarpetas.
- No toques `data/`, `scripts/` ni specs.
- En las pruebas: `from fakes import RepositorioFalso` (y `NOMBRES` si se pide); `from datos_prueba import datos_minimos, escribir`.
- Compara floats de `valor` y `porcentaje` con `==` (ya vienen redondeados a 1 decimal); tasas sin redondear con `pytest.approx`.
- Constantes de prueba comunes (defínelas en cada archivo que las use):
  - `S1 = Semestre("2026-S1")`, `S1_25 = Semestre("2025-S1")`
  - `M101 = Motivo("101", "Demora en servicios o entregas", "T101")`, `M102 = Motivo("102", "Negación de servicios o medicamentos", "T102")`
  - `NOTA_MED = "Las cifras de Medellín suman solo lo publicado por cada EPS; los porcentajes son sobre el total de reclamos del semestre."`
  - `NOTA_EPS = "Algunas clasificaciones no tienen cifra publicada; los porcentajes son sobre el total de reclamos del semestre."`

---

- [x] **T1. Frases nuevas del resumen y porcentaje en texto.** RF-30, RF-32, RF-41, RF-42
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/resumen.py`, `app/domain/formato.py`, `tests/domain/test_resumen.py`, `tests/domain/test_formato.py` (modificar los cuatro).
  - Pasos:
    1. Agrega las pruebas de abajo al final de los dos archivos de pruebas (usa las constantes que ya existen en `test_resumen.py`: `S1`, `TASA_MED`, `SAVIA`, `NUEVA`). Córrelas: deben fallar.
    2. Aplica 4.1 del plan en `app/domain/resumen.py` y 4.2 en `app/domain/formato.py`.
  - Pruebas en `tests/domain/test_resumen.py`:
    - `test_medellin_sin_tasa`: `resumen_medellin(S1, None, None) == "No hay dato de las seis EPS juntas en el primer semestre de 2026."`
    - `test_una_eps_medellin_cero`: `resumen_comparacion(S1, 0.0, [IndicadorEps(SAVIA, S1, 21736)]) == "Savia Salud tuvo 440,9 reclamos por cada 10.000 afiliados en el primer semestre de 2026."`
    - `test_una_eps_medellin_none`: lo mismo con `None` en lugar de `0.0` → la misma frase.
    - `test_varias_eps_medellin_cero`: `resumen_comparacion(S1, 0.0, [IndicadorEps(SAVIA, S1, 21736), IndicadorEps(NUEVA, S1, 11790)]) == "De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: 488,5 reclamos por cada 10.000 afiliados."`
  - Pruebas en `tests/domain/test_formato.py` (importa `formatear_porcentaje`):
    - `test_formatear_porcentaje` (parametrizada `(valor, texto)`): `(71.5, "71,5 %")`, `(100.0, "100,0 %")`, `(0.0, "0,0 %")`, `(None, "sin dato")`.
  - Comando: `uv run pytest -q tests/domain` y luego VERIFICAR.
  - Hecho cuando: las pruebas nuevas y las anteriores de `tests/domain/` pasan y VERIFICAR termina sin errores.

- [x] **T2. Reglas puras del panorama.** RF-22 a RF-25, RF-34, RF-35, RF-37, RF-39, RF-40, RF-41, RF-43a, RF-47, RF-49, RF-49a, RNF-2
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/panorama.py` (crear), `tests/domain/test_panorama.py` (crear), `tests/domain/test_pureza_dominio.py` (modificar).
  - Pasos:
    1. Crea `tests/domain/test_panorama.py` con las pruebas de abajo. Importa `pytest`, `ErrorDominio`, de `app.domain.conteos`: `ConteoMotivo`, `ConteoRiesgo`, `MesEps`, `Motivo`; de `app.domain.entidades`: `EPS_INCLUIDAS`, `Eps`, `IndicadorEps`, `Semestre`; y de `app.domain.panorama` todas las funciones de la sección 3 del plan. Define `S1`, `M101`, `M102` y `def ind(eps_id: str, nombre: str, reclamos: int | None) -> IndicadorEps: return IndicadorEps(Eps(eps_id, nombre, 100_000), S1, reclamos)`. Córrelas: deben fallar.
    2. En `tests/domain/test_pureza_dominio.py`, agrega `"panorama.py"` a la lista esperada, entre `"metadatos.py"` y `"reglas.py"`.
    3. Crea `app/domain/panorama.py` copiando 4.3 del plan.
  - Pruebas:
    - `test_total_medellin`: con `[ind(e, e, 600) for e in EPS_INCLUIDAS]` → `reclamos == 3600`, `afiliados == 600_000`, `tasa == pytest.approx(60.0)`.
    - `test_total_medellin_con_none`: igual pero `savia` con `None` → `reclamos is None`, `afiliados == 600_000`, `tasa is None`.
    - `test_meses_medellin`: `a = Eps("sura", "EPS Sura", 100_000)`, `b = Eps("savia", "Savia Salud", 100_000)`; `meses_medellin([[MesEps(a, "2026-01", 100), MesEps(a, "2026-02", 100)], [MesEps(b, "2026-01", 100), MesEps(b, "2026-02", None)]], {"2026-S1": 200_000}) == [("2026-01", pytest.approx(10.0)), ("2026-02", None)]`.
    - `test_redondear_tasa`: `redondear_tasa(440.876) == 440.9`; `redondear_tasa(None) is None`.
    - `test_porcentaje` (parametrizada `(parte, total, esperado)`): `(995, 1392, 71.5)`, `(1, 3, 33.3)`, `(None, 10, None)`, `(5, None, None)`, `(5, 0, None)`.
    - `test_ranking_por_tasa`: `ordenar_ranking([ind("sura", "EPS Sura", 100), ind("savia", "Savia Salud", 300), ind("coosalud", "Coosalud", None)])` → ids y posiciones `[("savia", 1), ("sura", 2), ("coosalud", None)]` (usa `[(i.eps.id, p) for i, p in ...]`).
    - `test_ranking_empate_sin_mayusculas`: `ordenar_ranking([ind("savia", "B", 50), ind("sura", "aa", 50)])` → `[("sura", 1), ("savia", 2)]` (con `sorted` simple "B" iría antes).
    - `test_ranking_sin_tasa_por_nombre`: `ordenar_ranking([ind("savia", "Savia Salud", None), ind("coosalud", "Coosalud", None)])` → `[("coosalud", None), ("savia", None)]`.
    - `test_sumar_motivos`: `r = sumar_motivos([(ConteoMotivo(M101, 300), ConteoMotivo(M102, None)), (ConteoMotivo(M101, 100), ConteoMotivo(M102, 50)), ()])` → `{c.motivo.codigo: c.reclamos for c in r} == {"101": 400, "102": 50}`.
    - `test_principales`: con `Motivo(codigo, codigo, "T")` para los códigos y reclamos `101:50, 102:80, 103:80, 104:None, 105:0, 106:20, 107:10, 108:30` → `[c.motivo.codigo for c in principales(conteos)] == ["102", "103", "101", "108", "106"]`.
    - `test_principales_vacio`: `principales([ConteoMotivo(M101, 0), ConteoMotivo(M102, None)]) == ()`.
    - `test_motivos_incompletos` (parametrizada `(conteos, total, esperado)`): `((ConteoMotivo(M101, 300),), 300, False)`, `((ConteoMotivo(M101, 300),), 600, True)`, `((ConteoMotivo(M101, None),), 0, True)`, `((), None, True)`, `((), 0, False)`.
    - `test_sumar_riesgo`: `sumar_riesgo([(ConteoRiesgo("simple", 400), ConteoRiesgo("priorizado", None)), (ConteoRiesgo("simple", 300), ConteoRiesgo("priorizado", 200), ConteoRiesgo("vital", 100))])` → `[(c.clasificacion, c.reclamos) for c in r] == [("simple", 700), ("priorizado", 200), ("vital", 100)]`; `sumar_riesgo([(ConteoRiesgo("vital", None),)]) == ()`.
    - `test_riesgo_incompleto`: tres clasificaciones con 10 → `False`; solo `simple` 10 → `True`; tres con `priorizado` en `None` → `True`; `()` → `True`.
    - `test_etiqueta_mes` (parametrizada): `("2025-01", "ene 2025")`, `("2025-02", "feb 2025")`, `("2025-03", "mar 2025")`, `("2025-04", "abr 2025")`, `("2025-05", "may 2025")`, `("2025-06", "jun 2025")`, `("2025-07", "jul 2025")`, `("2025-08", "ago 2025")`, `("2025-09", "sep 2025")`, `("2025-10", "oct 2025")`, `("2025-11", "nov 2025")`, `("2026-12", "dic 2026")`.
    - `test_etiqueta_mes_invalida`: `etiqueta_mes("2026-13")` lanza `ErrorDominio`.
    - `test_etiqueta_semestre`: `Semestre("2026-S1")` → `"Primer semestre de 2026"`; `Semestre("2025-S2")` → `"Segundo semestre de 2025"`.
  - Comando: `uv run pytest -q tests/domain` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/domain/` pasan (incluida la pureza) y VERIFICAR termina sin errores.

- [x] **T3. Servicio del panorama: caso base.** RF-1 a RF-3, RF-12, RF-17 a RF-23, RF-26 a RF-29, RF-31, RF-33, RF-36, RF-37, RNF-1, RNF-6
  - Skills: `sdd`, `reglas-de-datos`, `api-fastapi`.
  - Archivos: `tests/fakes.py` (crear), `tests/application/test_panorama_servicio.py` (crear), `app/application/modelos_panorama.py` (crear), `app/application/panorama.py` (crear).
  - Pasos:
    1. Crea `tests/fakes.py` copiando 4.12 del plan.
    2. Crea `tests/application/test_panorama_servicio.py` con las pruebas de abajo. Importa `pytest`, `RepositorioFalso`, `Alcance` (de `app.application.modelos_panorama`), `ServicioPanorama` (de `app.application.panorama`), `EpsDesconocida`, `SemestreNoDisponible`, `Semestre`, `Variacion` (de `app.domain.reglas`). Córrelas: deben fallar.
    3. Crea `app/application/modelos_panorama.py` (4.4) y `app/application/panorama.py` (4.5).
  - Pruebas (en todas `s = ServicioPanorama(RepositorioFalso())` salvo que se diga otra cosa):
    - `test_medellin_ultimo_semestre`: `p = s.medellin()` → `p.semestre == "2026-S1"`, `p.semestre_base == "2025-S1"`, `p.alcance == Alcance("medellin", ())`, `p.titulo == "Todo Medellín"`, y `[x.serie_id for x in p.indicadores] == [x.serie_id for x in p.series] == [x.serie_id for x in p.motivos] == [x.serie_id for x in p.riesgo] == ["medellin"]`.
    - `test_medellin_cifras`: `i = s.medellin().indicadores[0]` → `i.etiqueta == "Medellín"`, `i.valor == 60.0`, `i.texto == "60,0"`, `i.reclamos == 3600`, `i.reclamos_texto == "3.600"`, `i.afiliados == 600_000`, `i.afiliados_texto == "600.000"`, `i.variacion == Variacion(0.0, "0,0 %", "estable")`.
    - `test_medellin_resumen`: `s.medellin().resumen == "En el primer semestre de 2026, las seis EPS juntas tuvieron 60,0 reclamos por cada 10.000 afiliados, igual que en el primer semestre de 2025."`
    - `test_semestres_disponibles`: `[(o.codigo, o.etiqueta) for o in s.medellin().semestres_disponibles] == [("2026-S1", "Primer semestre de 2026"), ("2025-S1", "Primer semestre de 2025")]`.
    - `test_semestre_sin_base`: `p = s.medellin(Semestre("2025-S1"))` → `p.semestre_base is None`, `p.indicadores[0].variacion is None`, todas las `r.variacion` de `p.ranking` son `None`, `p.resumen == "En el primer semestre de 2025, las seis EPS juntas tuvieron 60,0 reclamos por cada 10.000 afiliados."`
    - `test_semestre_no_disponible`: `s.medellin(Semestre("2024-S1"))` y `s.comparar(["savia"], Semestre("2024-S1"))` lanzan `SemestreNoDisponible`.
    - `test_comparar_orden_recibido`: `p = s.comparar(["sura", "savia"])` → `p.alcance == Alcance("comparacion", ("sura", "savia"))`, `p.titulo == "Comparación de 2 EPS"`, los `serie_id` de `indicadores`, `series`, `motivos` y `riesgo` son `["medellin", "sura", "savia"]`, `p.indicadores[2].etiqueta == "Savia Salud"`, `{r.eps_id for r in p.ranking if r.elegida} == {"sura", "savia"}`.
    - `test_comparar_seis`: `p = s.comparar(list(EPS_INCLUIDAS))` (importa `EPS_INCLUIDAS`) → `len(p.series) == 7`, `p.titulo == "Comparación de 6 EPS"`.
    - `test_comparar_eps_desconocida`: `s.comparar(["epm"])` lanza `EpsDesconocida`.
    - `test_ranking_seis_y_empate`: `p = s.medellin()` → `[(r.eps_id, r.posicion) for r in p.ranking] == [("coosalud", 1), ("sura", 2), ("nueva-eps", 3), ("salud-total", 4), ("sanitas", 5), ("savia", 6)]` y ninguna `elegida`.
    - `test_series_meses`: `serie = s.medellin().series[0]` → `len(serie.puntos) == 12`; `serie.puntos[0]` tiene `periodo == "2025-01"`, `etiqueta == "ene 2025"`, `semestre == "2025-S1"`, `valor == 10.0`, `texto == "10,0"`; `serie.puntos[-1].etiqueta == "jun 2026"`.
  - Comando: `uv run pytest -q tests/application` y luego VERIFICAR.
  - Hecho cuando: las pruebas de `tests/application/` pasan (incluida `test_aplicacion_no_importa_otras_capas`) y VERIFICAR termina sin errores.

- [x] **T4. Servicio del panorama: casos límite.** RF-24, RF-25, RF-30, RF-32, RF-34, RF-35, RF-38 a RF-49a
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/application/test_panorama_servicio.py` (modificar); `app/application/panorama.py` solo si una prueba falla y la causa es una diferencia con 4.5 del plan.
  - Pasos:
    1. Agrega las pruebas de abajo (importa además `ConteoMotivo`, `ConteoRiesgo`, `Motivo` de `app.domain.conteos` y define `S1`, `M101`, `M102`, `NOTA_MED`, `NOTA_EPS`). Córrelas.
    2. Si alguna falla, compara `app/application/panorama.py` con 4.5 del plan y corrige solo la diferencia. No cambies las pruebas.
  - Pruebas:
    - `test_medellin_none_si_una_eps_none`: `s = ServicioPanorama(RepositorioFalso(reclamos={("2026-S1", "savia"): None}))`; `p = s.medellin()` → indicador 0 con `valor is None`, `texto == "sin dato"`, `reclamos is None`, `reclamos_texto == "sin dato"`, `variacion is None`; `p.resumen == "No hay dato de las seis EPS juntas en el primer semestre de 2026."`; `p.ranking[-1]` tiene `eps_id == "savia"`, `posicion is None`, `texto == "sin dato"`, `variacion is None`.
    - `test_eps_none_en_comparacion`: mismo repositorio; `p = s.comparar(["savia"])` → `p.indicadores[1].reclamos_texto == "menos de 5"`, `p.resumen == "No hay dato de Savia Salud en el primer semestre de 2026."`
    - `test_tasa_medellin_cero`: `reclamos={("2026-S1", e): 0 for e in EPS_INCLUIDAS}` y `motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 50),)}`; `p = s.comparar(["savia"])` → `p.resumen == "Savia Salud tuvo 0,0 reclamos por cada 10.000 afiliados en el primer semestre de 2026."`; `m = p.motivos[1].principales[0]` con `m.porcentaje is None` y `m.porcentaje_texto == "sin dato"`.
    - `test_dos_meses_none`: `meses_null={("2026-01", "savia"), ("2026-02", "savia")}`; `p = s.comparar(["savia"])`; en `p.series[1].puntos` y `p.series[0].puntos`, los de `periodo` `"2026-01"` y `"2026-02"` tienen `valor is None` y `texto == "sin dato"`; el de `"2026-03"` tiene `valor == 10.0` en las dos series.
    - `test_ranking_por_tasa_y_variacion`: `reclamos={("2026-S1", "sura"): 900}`; `r = s.medellin().ranking[0]` → `r.eps_id == "sura"`, `r.posicion == 1`, `r.valor == 90.0`, `r.texto == "90,0"`, `r.variacion == Variacion(50.0, "+50,0 %", "sube")`.
    - `test_motivos_medellin_suma_conocidos`: `motivos_de={("savia", "2026-S1"): (ConteoMotivo(M101, 300), ConteoMotivo(M102, None)), ("sura", "2026-S1"): (ConteoMotivo(M101, 100), ConteoMotivo(M102, 50))}`; `p = s.comparar(["savia"])`; `[(m.codigo, m.reclamos, m.reclamos_texto, m.porcentaje, m.porcentaje_texto) for m in p.motivos[0].principales] == [("101", 400, "400", 11.1, "11,1 %"), ("102", 50, "50", 1.4, "1,4 %")]`; `p.motivos[0].nota == NOTA_MED`; savia: `[(m.codigo, m.porcentaje) for m in p.motivos[1].principales] == [("101", 50.0)]` y `p.motivos[1].nota is None`.
    - `test_motivos_sin_nota_si_completos`: `motivos_de={(e, "2026-S1"): (ConteoMotivo(M101, 600),) for e in EPS_INCLUIDAS}`; `p = s.medellin()` → `p.motivos[0].nota is None`; principal único `("101", 3600, 100.0, "100,0 %")` en `(codigo, reclamos, porcentaje, porcentaje_texto)`.
    - `test_motivos_vacios`: repositorio por defecto → `s.medellin().motivos[0].principales == ()` y `nota == NOTA_MED`.
    - `test_riesgo`: `riesgo_de={("savia", "2026-S1"): (ConteoRiesgo("simple", 400), ConteoRiesgo("priorizado", None)), ("sura", "2026-S1"): (ConteoRiesgo("simple", 300), ConteoRiesgo("priorizado", 200), ConteoRiesgo("vital", 100))}`; `p = s.comparar(["savia", "sura"])`; con `t = lambda c: (c.clasificacion, c.etiqueta, c.reclamos, c.reclamos_texto, c.porcentaje, c.porcentaje_texto)` (escríbela como función `def _t(c)`):
      - Medellín: `[_t(c) for c in p.riesgo[0].clasificaciones] == [("simple", "Simple", 700, "700", 19.4, "19,4 %"), ("priorizado", "Priorizado", 200, "200", 5.6, "5,6 %"), ("vital", "Vital", 100, "100", 2.8, "2,8 %")]` y `p.riesgo[0].nota == NOTA_MED`.
      - Savia: `[("simple", "Simple", 400, "400", 66.7, "66,7 %"), ("priorizado", "Priorizado", None, "menos de 5", None, "sin dato")]` y `nota == NOTA_EPS`.
      - Sura: `[("simple", "Simple", 300, "300", 50.0, "50,0 %"), ("priorizado", "Priorizado", 200, "200", 33.3, "33,3 %"), ("vital", "Vital", 100, "100", 16.7, "16,7 %")]` y `nota is None`.
    - `test_riesgo_ausente_no_aparece`: `riesgo_de={("savia", "2026-S1"): (ConteoRiesgo("simple", 400),)}`; `p = s.comparar(["savia"])` → `[c.clasificacion for c in p.riesgo[1].clasificaciones] == ["simple"]` y `p.riesgo[1].nota == NOTA_EPS`.
  - Comando: `uv run pytest -q tests/application` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/application/` pasan y VERIFICAR termina sin errores.

- [x] **T5. Esquemas del contrato del panorama.** RF-17, RF-21
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: `app/http/esquemas.py`, `tests/http/test_esquemas.py` (modificar los dos).
  - Pasos:
    1. Agrega a `tests/http/test_esquemas.py` las pruebas de abajo (importa `asdict` de `dataclasses`, `RepositorioFalso`, `ServicioPanorama`, `MetaPanorama`, `PanoramaDto`). Córrelas: deben fallar.
    2. Agrega 4.6 del plan al final de `app/http/esquemas.py`.
  - Pruebas:
    - `test_panorama_dto_desde_servicio`: `p = ServicioPanorama(RepositorioFalso()).comparar(["savia"])`; `d = PanoramaDto.model_validate(asdict(p)).model_dump(by_alias=True)` → `set(d) == {"alcance", "titulo", "resumen", "semestre", "semestreBase", "semestresDisponibles", "indicadores", "ranking", "series", "motivos", "riesgo"}`; `d["alcance"] == {"tipo": "comparacion", "eps": ["savia"]}`; `set(d["indicadores"][1]) == {"serieId", "etiqueta", "valor", "texto", "reclamos", "reclamosTexto", "afiliados", "afiliadosTexto", "variacion"}`; `d["indicadores"][0]["variacion"] == {"porcentaje": 0.0, "texto": "0,0 %", "tendencia": "estable"}`; `set(d["ranking"][0]) == {"epsId", "nombre", "posicion", "valor", "texto", "variacion", "elegida"}`; `set(d["series"][0]["puntos"][0]) == {"periodo", "etiqueta", "semestre", "valor", "texto"}`; `set(d["motivos"][0]) == {"serieId", "etiqueta", "principales", "nota"}`; `set(d["riesgo"][0]) == {"serieId", "etiqueta", "clasificaciones", "nota"}`.
    - `test_meta_panorama`: `MetaPanorama(datos_hasta="2026-06", unidad="reclamos por cada 10.000 afiliados").model_dump(by_alias=True) == {"datosHasta": "2026-06", "unidad": "reclamos por cada 10.000 afiliados"}`.
  - Comando: `uv run pytest -q tests/http/test_esquemas.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan, `test_openapi_json_coincide_con_app` sigue en verde (los esquemas aún no se usan en rutas) y VERIFICAR termina sin errores.

- [x] **T6. Lectura de parámetros.** RF-4, RF-6 a RF-11
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: `app/http/parametros.py` (crear), `tests/http/test_parametros.py` (crear).
  - Pasos:
    1. Crea `tests/http/test_parametros.py` con las pruebas de abajo (importa `pytest`, `Semestre`, `leer_eps`, `leer_semestre`). Córrelas: deben fallar.
    2. Crea `app/http/parametros.py` copiando 4.7 del plan.
  - Pruebas (para los errores compara `[e.model_dump() for e in errores]`):
    - `test_semestre_ausente`: `leer_semestre(None) == (None, [])`.
    - `test_semestre_valido`: `leer_semestre("2025-S2") == (Semestre("2025-S2"), [])`.
    - `test_semestre_invalido` (parametrizada con `""`, `"2026-S3"`, `"2026s1"`, `"2026-S1 "`): semestre `None` y errores `[{"campo": "query.semestre", "mensaje": "El semestre debe tener la forma AAAA-S1 o AAAA-S2."}]`.
    - `test_eps_validas`: `leer_eps("sura,savia") == (("sura", "savia"), [])`.
    - `test_eps_error` (parametrizada `(texto, mensaje)`): `(None, "Elige de 1 a 6 EPS.")`, `("", "Elige de 1 a 6 EPS.")`, `("savia,", "Elige de 1 a 6 EPS.")`, `("savia,,sura", "Elige de 1 a 6 EPS.")`, `("epm", "Hay una EPS que no existe.")`, `("Savia", "Hay una EPS que no existe.")`, `("savia ", "Hay una EPS que no existe.")`, `("savia,savia", "Hay EPS repetidas.")`, `("epm,epm", "Hay una EPS que no existe.")` → ids `()` y errores `[{"campo": "query.eps", "mensaje": mensaje}]`.
  - Comando: `uv run pytest -q tests/http/test_parametros.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan y VERIFICAR termina sin errores.

- [x] **T7. Rutas, dependencias y contrato OpenAPI.** RF-1 a RF-17, RF-4a, RF-51 a RF-53
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: `app/http/dependencias.py` (crear), `app/http/rutas/panorama.py` (crear), `app/http/contrato.py` (modificar), `app/main.py` (modificar), `tests/http/test_panorama_http.py` (crear), `openapi.json` (regenerar).
  - Pasos:
    1. Crea `tests/http/test_panorama_http.py` con las pruebas de abajo. Usa la fixture `cliente` de `tests/http/conftest.py` (datos de `datos_minimos()`: solo `2026-S1`, cada EPS 600 reclamos y 100.000 afiliados). Importa `pytest`, `TestClient`, y `from app.main import app as app_principal`. Define `MED = "/api/v1/panorama/medellin"`, `COMP = "/api/v1/panorama/comparacion"`. Córrelas: deben fallar.
    2. Crea `app/http/dependencias.py` (4.8) y `app/http/rutas/panorama.py` (4.9); aplica 4.10 en `app/http/contrato.py` y 4.11 en `app/main.py`.
    3. Ejecuta `uv run python scripts/exportar_openapi.py`.
  - Pruebas:
    - `test_medellin_200`: `r = cliente.get(MED)` → 200; `r.headers["cache-control"] == "public, max-age=3600"`; `d = r.json()["data"]`: `d["semestre"] == "2026-S1"`, `d["semestreBase"] is None`, `d["alcance"] == {"tipo": "medellin", "eps": []}`, `d["titulo"] == "Todo Medellín"`, `d["indicadores"][0]["valor"] == 60.0`, `d["indicadores"][0]["variacion"] is None`; `r.json()["meta"] == {"datosHasta": "2026-06", "unidad": "reclamos por cada 10.000 afiliados"}`.
    - `test_comparacion_200`: `r = cliente.get(COMP, params={"eps": "sura,savia"})` → 200; `cache-control == "public, max-age=600"`; `alcance == {"tipo": "comparacion", "eps": ["sura", "savia"]}`; `[x["serieId"] for x in d["indicadores"]] == ["medellin", "sura", "savia"]`.
    - `test_misma_forma`: `a = cliente.get(MED).json()["data"]`, `b = cliente.get(COMP, params={"eps": "savia"}).json()["data"]` → `set(a) == set(b)` y, para cada campo en `("indicadores", "ranking", "series", "motivos", "riesgo")`, `set(a[campo][0]) == set(b[campo][0])`.
    - `test_medellin_ignora_eps`: `cliente.get(MED, params={"eps": "savia"}).json() == cliente.get(MED).json()`.
    - `test_eps_ausente_400`: `r = cliente.get(COMP)` → 400; `r.headers["content-type"].startswith("application/problem+json")`; `r.json()["errores"] == [{"campo": "query.eps", "mensaje": "Elige de 1 a 6 EPS."}]`.
    - `test_eps_invalidas_400` (parametrizada `(eps, mensaje)`): `("", "Elige de 1 a 6 EPS.")`, `("savia,", "Elige de 1 a 6 EPS.")`, `("epm", "Hay una EPS que no existe.")`, `("savia ", "Hay una EPS que no existe.")`, `("savia,savia", "Hay EPS repetidas.")` → 400 y `errores == [{"campo": "query.eps", "mensaje": mensaje}]`.
    - `test_eps_desconocida_no_repite_valor`: `r = cliente.get(COMP, params={"eps": "epmxyz"})` → `"epmxyz" not in r.text`.
    - `test_semestre_invalido_400` (parametrizada con `""`, `"2026-S3"`, `"2026s1"`): en `MED` con `params={"semestre": valor}` y en `COMP` con `params={"eps": "savia", "semestre": valor}` → 400 y `errores == [{"campo": "query.semestre", "mensaje": "El semestre debe tener la forma AAAA-S1 o AAAA-S2."}]`.
    - `test_eps_y_semestre_invalidos`: `params={"eps": "epm", "semestre": "2026-S3"}` → 400 y `[e["campo"] for e in r.json()["errores"]] == ["query.eps", "query.semestre"]`.
    - `test_semestre_no_disponible_404`: `r = cliente.get(MED, params={"semestre": "2024-S1"})` → 404; `r.json()["detail"] == "El semestre pedido no está disponible."`; `"errores" not in r.json()`; lo mismo en `COMP` con `eps=savia`.
    - `test_400_antes_que_404`: `cliente.get(COMP, params={"eps": "epm", "semestre": "2024-S1"}).status_code == 400`.
    - `test_errores_sin_cache_publico`: para `cliente.get(COMP)` (400) y `cliente.get(MED, params={"semestre": "2024-S1"})` (404): `"public" not in r.headers.get("cache-control", "")` y `"max-age" not in r.headers.get("cache-control", "")`.
    - `test_parametros_repetidos`: `cliente.get(COMP + "?eps=epm&eps=savia")` → 200 con `alcance.eps == ["savia"]`; `cliente.get(COMP + "?eps=savia&eps=epm")` → 400; `cliente.get(MED + "?semestre=2024-S1&semestre=2026-S1")` → 200.
    - `test_nunca_422`: ninguna de las respuestas anteriores es 422 (cúbrelo con `assert r.status_code != 422` en `test_eps_invalidas_400` y `test_semestre_invalido_400`).
    - `test_openapi_panorama`: `paths = app_principal.openapi()["paths"]`; para `ruta` en `("/api/v1/panorama/medellin", "/api/v1/panorama/comparacion")`: `op = paths[ruta]["get"]`; `set(op["responses"]) == {"200", "400", "404", "500"}`; `op["responses"]["200"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/RespuestaPanorama"}`; para `c` en `("400", "404", "500")`: `list(op["responses"][c]["content"]) == ["application/problem+json"]` y su `schema == {"$ref": "#/components/schemas/ProblemaDto"}`.
    - `test_openapi_parametros`: en comparación, `{p["name"]: (p["required"], p["schema"]) for p in op["parameters"]} == {"eps": (True, {"type": "string"}), "semestre": (False, {"type": "string"})}`; en Medellín, `== {"semestre": (False, {"type": "string"})}`.
  - Comando: `uv run pytest -q tests/http` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/http/` pasan (incluidas `test_salud.py` y `test_contrato.py` con el `openapi.json` regenerado) y VERIFICAR termina sin errores.

- [x] **T8. Cifras reales y privacidad.** RF-20, RF-23, RF-27, RF-29, RF-31, RF-34, RF-37, RF-48 a RF-50
  - Skills: `sdd`, `api-fastapi`, `reglas-de-datos`.
  - Archivos: `tests/http/test_panorama_datos_reales.py` (crear). No se cambia código; si una prueba falla, para y repórtalo (no ajustes los valores esperados).
  - Pasos:
    1. Crea el archivo con una fixture `@pytest.fixture(scope="module") def cliente_real() -> TestClient: return TestClient(crear_app(Config(_env_file=None, datos_dir=Path("data/processed"))))` (importa `Path`, `pytest`, `TestClient`, `Config`, `crear_app`, `EPS_INCLUIDAS`) y las pruebas de abajo. Define `MED`, `COMP`, `NOTA_MED`, `NOTA_EPS` como en T7 y en el encabezado.
    2. Córrelas.
  - Pruebas:
    - `test_medellin_2026_s1`: `d = cliente_real.get(MED).json()["data"]`; `i = d["indicadores"][0]` → `i["valor"] == 319.4`, `i["texto"] == "319,4"`, `i["afiliados"] == 2892394`, `i["afiliadosTexto"] == "2.892.394"`, `i["variacion"] == {"porcentaje": 8.4, "texto": "+8,4 %", "tendencia": "sube"}`; `d["resumen"] == "En el primer semestre de 2026, las seis EPS juntas tuvieron 319,4 reclamos por cada 10.000 afiliados, 8,4 % más que en el primer semestre de 2025."`; `d["semestresDisponibles"] == [{"codigo": "2026-S1", "etiqueta": "Primer semestre de 2026"}, {"codigo": "2025-S2", "etiqueta": "Segundo semestre de 2025"}, {"codigo": "2025-S1", "etiqueta": "Primer semestre de 2025"}]`.
    - `test_medellin_2025_s1`: con `semestre=2025-S1` → `indicadores[0]["valor"] == 294.7` y `semestreBase is None`.
    - `test_2025_s2_sin_base`: con `semestre=2025-S2` → `semestreBase is None`; todas las `variacion` de `indicadores` y `ranking` son `None`; `resumen` empieza con `"En el segundo semestre de 2025, las seis EPS juntas tuvieron "` y termina con `" reclamos por cada 10.000 afiliados."`
    - `test_savia`: `d = cliente_real.get(COMP, params={"eps": "savia"}).json()["data"]` → `d["resumen"] == "Savia Salud está 38 % por encima del total de Medellín."`; `d["indicadores"][1]["valor"] == 440.9`; `d["indicadores"][1]["variacion"] == {"porcentaje": 48.1, "texto": "+48,1 %", "tendencia": "sube"}`.
    - `test_savia_y_nueva_eps`: `eps=savia,nueva-eps` → `resumen == "De las 2 EPS elegidas, Nueva EPS tiene la tasa más alta: 488,5 reclamos por cada 10.000 afiliados."`
    - `test_ranking_2026_s1`: con `d = cliente_real.get(MED).json()["data"]`, `[(r["epsId"], r["posicion"]) for r in d["ranking"]] == [("coosalud", 1), ("nueva-eps", 2), ("savia", 3), ("sanitas", 4), ("salud-total", 5), ("sura", 6)]`; la de `nueva-eps` tiene `variacion["texto"] == "-28,9 %"` y `tendencia == "baja"`.
    - `test_series_18_meses`: con `d = cliente_real.get(MED).json()["data"]`, `p = d["series"][0]["puntos"]` → `len(p) == 18`, `p[0]["etiqueta"] == "ene 2025"`, `p[-1]["etiqueta"] == "jun 2026"`, `p[-1]["periodo"] == "2026-06"`, `p[6]["semestre"] == "2025-S2"`.
    - `test_coosalud_riesgo`: `d = cliente_real.get(COMP, params={"eps": "coosalud", "semestre": "2025-S1"}).json()["data"]` → `d["riesgo"][1]["clasificaciones"] == [{"clasificacion": "simple", "etiqueta": "Simple", "reclamos": 995, "reclamosTexto": "995", "porcentaje": 71.5, "porcentajeTexto": "71,5 %"}]`; `d["riesgo"][1]["nota"] == NOTA_EPS`; `d["riesgo"][0]["nota"] == NOTA_MED`.
    - `test_privacidad_sin_conteos_1_a_4` (parametrizada con `"2025-S1"`, `"2025-S2"`, `"2026-S1"`): para `cliente_real.get(MED, params={"semestre": s})` y `cliente_real.get(COMP, params={"eps": ",".join(EPS_INCLUIDAS), "semestre": s})`, recorre el JSON con una función recursiva `_conteos(x)` que devuelve todos los valores de las claves `"reclamos"` en diccionarios y listas anidados; ningún valor entero cumple `1 <= v <= 4`, y la lista no está vacía.
  - Comando: `uv run pytest -q tests/http/test_panorama_datos_reales.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan sin cambiar código ni valores esperados y VERIFICAR termina sin errores.

- [x] **T-doc. Actualizar la arquitectura.** (documentación; sin RF)
  - Skills: `sdd`.
  - Archivos: `docs/proyecto/arquitectura.md` (modificar solo la sección "Respuesta del panorama" y la fila de `app/application/` del árbol "Back").
  - Pasos:
    1. En la tabla de "Respuesta del panorama": `indicadores` → "Una por serie: tasa (`valor`, `texto`), reclamos y afiliados con sus textos, y variación"; `semestresDisponibles` → "Objetos `{codigo, etiqueta}` del más reciente al más antiguo"; `ranking` → "Las seis EPS por tasa (empate por nombre), posición (`null` sin tasa), variación y `elegida`"; `series` → "Todos los meses de los datos, con etiqueta (`ene 2025`) y semestre"; `motivos` → "Hasta 5 por serie, porcentaje sobre el total del semestre y `nota`"; `riesgo` → "Solo clasificaciones publicadas, porcentaje sobre el total y `nota`"; `meta` → "`datosHasta` y `unidad`".
    2. Debajo de la tabla, una línea: "Forma completa y reglas: `specs/004-panorama/spec.md`. Errores: 400 con `errores[]` (`query.eps`, `query.semestre`) y 404 si el semestre no está disponible."
    3. En el árbol "Back", la línea de `app/application/` pasa a: "Puerto RepositorioDatos y errores de consulta (puertos.py); ServicioPanorama (panorama.py, modelos_panorama.py); ficha, guía y chat (planeados)".
    4. No cambies otras secciones.
  - Comando: `uv run pytest -q` (debe seguir en verde).
  - Hecho cuando: las tres ediciones están hechas, `uv run pytest -q` pasa y `git diff --stat` solo muestra `docs/proyecto/arquitectura.md` en esta tarea.

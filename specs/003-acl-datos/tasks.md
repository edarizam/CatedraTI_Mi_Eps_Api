# Tareas 003 — ACL de datos

Plan: `specs/003-acl-datos/plan.md`. El código de referencia de cada módulo está en la **sección 4 del plan**: cópialo tal cual. Los mensajes exactos están en la sección 3 y las posiciones de `datos_minimos()` en la tabla del final de la sección 4. Una tarea por llamada, en orden; **pruebas primero** (escribe el archivo de pruebas, córrelo y comprueba que falla; luego escribe el código).

Skills en todas las tareas: `sdd` y `reglas-de-datos`; además `api-fastapi` en T2 y T9.

Verificación común al final de cada tarea (la llamamos **VERIFICAR**):

```
uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

Si solo falla el formato o el orden de imports, ejecuta `uv run ruff format . && uv run ruff check --fix .` y repite VERIFICAR. Si una cadena pasa de 100 caracteres (E501), pártela con concatenación implícita entre paréntesis.

Reglas fijas:
- No agregues dependencias (`uv add` está prohibido).
- No toques `app/http/`, `openapi.json`, `scripts/` ni `data/`.
- Nunca leas `.env`.
- No crees `__init__.py` en `tests/` ni en sus subcarpetas.
- Ningún `ErrorDatos` se lanza dentro de un bloque `except`.
- En las pruebas, compara mensajes con `assert "<texto>" in str(info.value)` dentro de `with pytest.raises(ErrorDatos) as info:`, no con `match=`.
- En las pruebas de `tests/infrastructure/` importa los datos de prueba con `from datos_prueba import datos_minimos, escribir` (y las constantes `TEXTO_*` cuando se pidan). Cada prueba parte de `datos = datos_minimos()`, cambia lo indicado y llama `escribir(tmp_path, datos)`.

---

- [x] **T1. Entidades nuevas del dominio.** RF-18, RF-29, RF-30, RF-37, RF-39, RNF-3
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/domain/conteos.py` (crear), `app/domain/metadatos.py` (crear), `tests/domain/test_conteos.py` (crear), `tests/domain/test_pureza_dominio.py` (modificar).
  - Pasos:
    1. Crea `tests/domain/test_conteos.py` con las pruebas de abajo. Importa `dataclasses`, `pytest`, `ErrorDominio`, `Eps` y `Semestre` (de `app.domain.entidades`), y de `app.domain.conteos`: `ORDEN_CLASIFICACION`, `ConteoMotivo`, `ConteoMotivoEspecifico`, `ConteoRiesgo`, `MesEps`, `Motivo`, `MotivoEspecifico`, `semestre_de_periodo`. De `app.domain.metadatos`: `Fuente`, `Metadatos`. Constante del módulo: `SAVIA = Eps("savia", "Savia Salud", 100000)`. Córrelas: deben fallar.
    2. En `tests/domain/test_pureza_dominio.py`, cambia el nombre de `test_dominio_tiene_los_cinco_modulos` a `test_dominio_tiene_sus_modulos` y la lista esperada a `["__init__.py", "conteos.py", "entidades.py", "errores.py", "formato.py", "metadatos.py", "reglas.py", "resumen.py"]`.
    3. Crea `app/domain/conteos.py` y `app/domain/metadatos.py` copiando el plan (sección 4).
  - Pruebas:
    - `test_semestre_de_periodo` (parametrizada `(periodo, semestre)`): `("2025-01", "2025-S1")`, `("2025-06", "2025-S1")`, `("2025-07", "2025-S2")`, `("2026-12", "2026-S2")` → `semestre_de_periodo(periodo) == Semestre(semestre)`.
    - `test_periodo_invalido` (parametrizada con `"2026-13"`, `"2026-00"`, `"2026-1"`, `"26-01"`, `"2026/01"`, `""`): `semestre_de_periodo(p)` lanza `ErrorDominio`.
    - `test_mes_semestre_y_tasa`: `m = MesEps(SAVIA, "2026-01", 100)` → `m.semestre == Semestre("2026-S1")`, `m.tasa == pytest.approx(10.0)`.
    - `test_mes_suprime`: `MesEps(SAVIA, "2026-01", 3)` → `reclamos is None` y `tasa is None`; `MesEps(SAVIA, "2026-01", None)` → `reclamos is None`; `MesEps(SAVIA, "2026-01", 0)` → `reclamos == 0`.
    - `test_mes_invalido`: `MesEps(SAVIA, "2026-13", 100)` y `MesEps(SAVIA, "2026-01", -1)` lanzan `ErrorDominio`.
    - `test_conteo_motivo_suprime`: con `m = Motivo("101", "Demora en servicios o entregas", "TEXTO")`, `ConteoMotivo(m, 4).reclamos is None` y `ConteoMotivo(m, 5).reclamos == 5`.
    - `test_conteo_especifico_suprime`: con `e = MotivoEspecifico("10101", "101", "Falta de oportunidad", "TEXTO")`, `ConteoMotivoEspecifico(e, 1).reclamos is None` y `ConteoMotivoEspecifico(e, 120).reclamos == 120`; `e.codigo_general == "101"`.
    - `test_conteo_riesgo`: `ConteoRiesgo("vital", 30).reclamos == 30`; `ConteoRiesgo("simple", 2).reclamos is None`; `ConteoRiesgo("VITAL", 30)` lanza `ErrorDominio`.
    - `test_orden_clasificacion`: `ORDEN_CLASIFICACION == ("simple", "priorizado", "vital")`.
    - `test_metadatos_inmutables`: `md = Metadatos("Medellín (05001)", "2025-01", "2026-06", 1000, "2026-12-01", (Fuente("Supersalud", "CC BY 4.0"),))`; `md.fuentes[0].licencia == "CC BY 4.0"`; asignar `md.hasta = "x"` lanza `dataclasses.FrozenInstanceError`.
  - Comando: `uv run pytest -q tests/domain` y luego VERIFICAR.
  - Hecho cuando: las pruebas de `tests/domain/` pasan (incluida la pureza) y VERIFICAR termina sin errores.

- [x] **T2. Puerto, errores de consulta y catálogo de etiquetas.** RF-26, RF-33, RF-37, RNF-1, RNF-2
  - Skills: `sdd`, `api-fastapi`, `reglas-de-datos`.
  - Archivos: `app/application/__init__.py` (crear vacío), `app/application/puertos.py` (crear), `app/infrastructure/datos/catalogo.py` (crear), `tests/application/test_puertos.py` (crear), `tests/infrastructure/test_catalogo.py` (crear).
  - Pasos:
    1. Crea los dos archivos de pruebas con las pruebas de abajo. Córrelas: deben fallar.
    2. Crea `app/application/__init__.py` vacío, `app/application/puertos.py` y `app/infrastructure/datos/catalogo.py` copiando el plan (sección 4).
  - Pruebas en `tests/application/test_puertos.py` (importa `ast`, `Path`, `ErrorDominio`, `EpsDesconocida`, `RepositorioDatos`, `SemestreNoDisponible`):
    - `test_eps_desconocida_lleva_el_id`: `e = EpsDesconocida("epm")` → `e.eps_id == "epm"`, `isinstance(e, LookupError)`, `not isinstance(e, ErrorDominio)`, `"epm" not in str(e)`, `str(e) == "La EPS pedida no existe."`.
    - `test_semestre_no_disponible_lleva_el_codigo`: `e = SemestreNoDisponible("2024-S1")` → `e.semestre == "2024-S1"`, `isinstance(e, LookupError)`, `"2024-S1" not in str(e)`, `str(e) == "El semestre pedido no está disponible."`.
    - `test_puerto_reconoce_una_clase_que_lo_cumple`: define en la prueba una clase `Falso` con los ocho métodos `semestres`, `eps`, `indicadores`, `meses`, `motivos`, `motivos_especificos`, `riesgo`, `metadatos` (cada uno con `return None` y los parámetros de la sección 3 del plan) → `isinstance(Falso(), RepositorioDatos)`; `not isinstance(object(), RepositorioDatos)`.
    - `test_aplicacion_no_importa_otras_capas`: con `ast` (igual que `_modulos` de `tests/domain/test_pureza_dominio.py`), ningún archivo de `app/application/*.py` importa un módulo que sea o empiece por `app.infrastructure`, `app.http`, `fastapi`, `pydantic` o `langchain`.
    - `test_nadie_fuera_de_la_acl_conoce_columnas`: ningún archivo `*.py` de `app/domain/` ni de `app/application/` contiene los textos `cod_motgen`, `cod_motesp`, `eps_nombre`, `RIESGO VITAL` ni `PRIORIZADO`. (`eps_id` no se busca: es también el nombre del parámetro del puerto.)
  - Pruebas en `tests/infrastructure/test_catalogo.py` (importa `CLASIFICACIONES`, `ETIQUETAS_GENERALES`, `OTRO_MOTIVO`, `en_oracion`):
    - `test_doce_etiquetas_por_codigo`: `sorted(ETIQUETAS_GENERALES) == ["101", "102", "103", "201", "202", "301", "302", "401", "402", "403", "404", "405"]`; `ETIQUETAS_GENERALES["101"] == "Demora en servicios o entregas"`; `ETIQUETAS_GENERALES["405"] == "Pago de incapacidades y licencias"`.
    - `test_otro_motivo`: `OTRO_MOTIVO == "Otro motivo"`.
    - `test_en_oracion` (parametrizada `(entrada, salida)`): `("FALTA DE OPORTUNIDAD EN LAS CITAS O CONSULTAS", "Falta de oportunidad en las citas o consultas")`, `("NEGACIÓN DEL TRASLADO EN AMBULANCIA", "Negación del traslado en ambulancia")`, `("ÁREA", "Área")`, `("", "")`.
    - `test_clasificaciones`: `CLASIFICACIONES == {"SIMPLE": "simple", "PRIORIZADO": "priorizado", "RIESGO VITAL": "vital"}`.
  - Comando: `uv run pytest -q tests/application tests/infrastructure` y luego VERIFICAR.
  - Hecho cuando: las pruebas nuevas pasan y VERIFICAR termina sin errores.

- [x] **T3. Datos de prueba y modelos de los archivos.** RF-7, RNF-6
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/datos_prueba.py` (crear), `tests/conftest.py` (modificar), `app/infrastructure/datos/esquemas.py` (crear), `tests/infrastructure/test_esquemas_datos.py` (crear).
  - Pasos:
    1. Crea `tests/datos_prueba.py` copiando el plan (sección 4) y ejecuta `uv run ruff format tests/datos_prueba.py`.
    2. En `tests/conftest.py`, agrega `from datos_prueba import datos_minimos, escribir` y cambia el cuerpo de `dir_datos` por `return escribir(tmp_path, datos_minimos())`. Ejecuta `uv run pytest -q tests/http`: debe seguir en verde (la API de 001 solo lee `hasta`, que vale `2026-06`).
    3. Crea `tests/infrastructure/test_esquemas_datos.py` con las pruebas de abajo (importa `pytest`, `ValidationError` de `pydantic`, los ocho modelos y `esperado` de `app.infrastructure.datos.esquemas`, y `datos_minimos`). Constante: `MES = {"periodo": "2026-01", "eps_id": "sura", "reclamos": 100, "tasa_10k": 10.0}`. Córrelas: deben fallar.
    4. Crea `app/infrastructure/datos/esquemas.py` copiando el plan (sección 4).
  - Pruebas:
    - `test_datos_minimos_cumplen_los_modelos`: cada fila de `datos_minimos()` valida con su modelo (`eps_semestre.json` → `FilaEpsSemestre`, `eps_mes.json` → `FilaMes`, `motivos.json` → `FilaMotivo`, `motivos_especificos.json` → `FilaMotivoEspecifico`, `riesgo.json` → `FilaRiesgo`, `catalogo_motivos.json` → `FilaCatalogo`) y `meta.json` con `MetaArchivo`.
    - `test_reclamos_null_valido`: `FilaMes.model_validate({**MES, "reclamos": None}).reclamos is None`.
    - `test_reclamos_no_entero` (parametrizada con `"5"`, `True`, `5.0`): `FilaMes.model_validate({**MES, "reclamos": valor})` lanza `ValidationError`.
    - `test_reclamos_obligatorio`: sin la clave `reclamos` lanza `ValidationError` y `info.value.errors()[0]["type"] == "missing"`.
    - `test_tasa_acepta_entero_y_decimal`: `tasa_10k` `30` → `30.0`; `10.5` → `10.5`; `None` → `None`.
    - `test_tasa_rechaza_texto_y_booleano` (parametrizada con `"1"`, `True`): lanza `ValidationError`.
    - `test_texto_estricto`: `{**MES, "eps_id": 5}` lanza `ValidationError`.
    - `test_campos_extra_se_ignoran`: `{**MES, "otro": 1}` valida.
    - `test_afiliados_texto_falla`: una fila de `eps_semestre.json` de `datos_minimos()` con `"afiliados": "100000"` lanza `ValidationError`.
    - `test_meta_sin_fuentes_falla`: `meta.json` de `datos_minimos()` con `"fuentes": []` lanza `ValidationError`.
    - `test_esperado`: `esperado("reclamos") == "entero o null"`; `esperado("afiliados") == "entero"`; `esperado("tasa_10k") == "número o null"`; `esperado("eps_id") == "texto"`.
  - Comando: `uv run pytest -q tests/infrastructure/test_esquemas_datos.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan y VERIFICAR termina sin errores. Si `test_reclamos_null_valido` o `test_reclamos_no_entero` fallan con el código del plan, **para y avisa**: no cambies el diseño de tipos.

- [x] **T4. Lectura de los siete archivos.** RF-1 a RF-7, RF-24
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/infrastructure/datos/errores.py` (crear), `app/infrastructure/datos/lectura.py` (crear), `app/infrastructure/datos/meta.py` (modificar), `tests/infrastructure/test_lectura.py` (crear).
  - Pasos:
    1. Crea `tests/infrastructure/test_lectura.py` con las pruebas de abajo (importa `Path`, `pytest`, `ErrorDatos` de `app.infrastructure.datos.errores`, `leer_archivos` de `app.infrastructure.datos.lectura`, `datos_minimos`, `escribir`). Córrelas: deben fallar.
    2. Crea `app/infrastructure/datos/errores.py` y `app/infrastructure/datos/lectura.py` copiando el plan (sección 4).
    3. En `app/infrastructure/datos/meta.py`, borra la clase `ErrorDatos` y agrega `from app.infrastructure.datos.errores import ErrorDatos` (sigue usándose en ese archivo; se borra en T9).
  - Pruebas:
    - `test_lee_los_datos_minimos`: `a = leer_archivos(escribir(tmp_path, datos_minimos()))` → `len(a.eps_semestre) == 6`, `len(a.eps_mes) == 36`, `len(a.catalogo) == 3`, `a.meta.hasta == "2026-06"`, `a.meta.fuentes[1].licencia == "CC BY-SA 4.0"`.
    - `test_carpeta_vacia`: `leer_archivos(tmp_path)` → mensaje contiene `f"{tmp_path / 'eps_semestre.json'}: el archivo no existe"`.
    - `test_nombra_el_primer_archivo_que_falta`: escribe los datos y borra `motivos.json` y `meta.json` → mensaje contiene `f"{tmp_path / 'motivos.json'}: el archivo no existe"`.
    - `test_json_invalido`: escribe los datos y sobrescribe `riesgo.json` con el texto `{no es json` → mensaje contiene `f"{tmp_path / 'riesgo.json'}: no es JSON válido"`.
    - `test_no_utf8`: sobrescribe `riesgo.json` con `write_bytes(b"\xff\xfe")` → mensaje contiene `"no es JSON válido"`.
    - `test_lista_con_otra_forma`: `datos["eps_mes.json"] = {}` → mensaje contiene `f"{tmp_path / 'eps_mes.json'}: forma inesperada"`.
    - `test_meta_con_otra_forma`: `datos["meta.json"] = [1, 2]` → mensaje contiene `f"{tmp_path / 'meta.json'}: forma inesperada"`.
    - `test_elemento_que_no_es_objeto` (parametrizada con `5`, `"x"`, `[]`, `None`): `datos["eps_mes.json"][2] = valor` → mensaje == `"eps_mes.json, fila 2: la fila no es un objeto"`.
    - `test_lista_vacia_no_vale` (parametrizada con `"eps_semestre.json"`, `"catalogo_motivos.json"`): `datos[nombre] = []` → mensaje == `f"{nombre}: no tiene filas"`.
    - `test_listas_vacias_validas`: `motivos.json`, `motivos_especificos.json` y `riesgo.json` en `[]` → `leer_archivos` no falla y `a.riesgo == []`.
    - `test_campo_que_falta`: `del datos["eps_mes.json"][7]["reclamos"]` → mensaje == `"eps_mes.json, fila 7, campo 'reclamos': falta el campo"`.
    - `test_tipo_equivocado` (parametrizada con `"5"`, `True`, `5.0`): `datos["eps_mes.json"][7]["reclamos"] = valor` → mensaje == `"eps_mes.json, fila 7, campo 'reclamos': se esperaba entero o null"`.
    - `test_afiliados_como_texto`: `datos["eps_semestre.json"][1]["afiliados"] = "100000"` → mensaje == `"eps_semestre.json, fila 1, campo 'afiliados': se esperaba entero"`.
    - `test_meta_sin_hasta`: `del datos["meta.json"]["hasta"]` → mensaje == `"meta.json, campo 'hasta': falta el campo"`.
    - `test_meta_sin_fuentes`: `datos["meta.json"]["fuentes"] = []` → mensaje == `"meta.json, campo 'fuentes': se esperaba una lista con al menos una fuente con nombre y licencia"`.
    - `test_error_sin_excepcion_encadenada`: con `reclamos` `"5"` en `eps_mes[7]`, `info.value.__cause__ is None` y `info.value.__context__ is None`.
  - Comando: `uv run pytest -q tests/infrastructure/test_lectura.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan, VERIFICAR termina sin errores y `tests/test_meta.py` sigue en verde.

- [x] **T5. Valores por fila y claves repetidas.** RF-8, RF-9, RF-10, RF-11
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/infrastructure/datos/validacion.py` (crear), `tests/infrastructure/test_validacion.py` (crear).
  - Pasos:
    1. Crea `tests/infrastructure/test_validacion.py` con las pruebas de abajo. Importa `pytest`, `ErrorDatos`, `leer_archivos`, `es_periodo`, `es_semestre`, `revisar_valores`, `datos_minimos`, `escribir`. Define el ayudante `def _revisar(tmp_path, datos): revisar_valores(leer_archivos(escribir(tmp_path, datos)))`. Córrelas: deben fallar.
    2. Crea `app/infrastructure/datos/validacion.py` copiando el plan (sección 4).
  - Pruebas (los mensajes son `"<archivo>, fila <n>, campo '<campo>': valor no válido"`):
    - `test_datos_minimos_pasan`: `_revisar(tmp_path, datos_minimos())` no lanza.
    - `test_eps_desconocida` (parametrizada con `"eps_semestre.json"`, `"eps_mes.json"`, `"motivos.json"`, `"motivos_especificos.json"`, `"riesgo.json"`): `datos[archivo][0]["eps_id"] = "epm"` → `f"{archivo}, fila 0, campo 'eps_id': valor no válido"`.
    - `test_semestre_invalido` (parametrizada con `"eps_semestre.json"`, `"motivos.json"`, `"motivos_especificos.json"`, `"riesgo.json"`): `semestre` `"2026-S3"` en la fila 0 → `f"{archivo}, fila 0, campo 'semestre': valor no válido"`.
    - `test_reclamos_negativos` (parametrizada con los cinco archivos de `test_eps_desconocida`): `reclamos` `-1` en la fila 0 → `f"{archivo}, fila 0, campo 'reclamos': valor no válido"`.
    - `test_periodo_invalido` (parametrizada con `"2026-13"`, `"2026-1"`, `"26-01"`): en `eps_mes.json` fila 0 → `"eps_mes.json, fila 0, campo 'periodo': valor no válido"`.
    - `test_afiliados_menos_de_mil`: `datos["eps_semestre.json"][0]["afiliados"] = 999` → `"eps_semestre.json, fila 0, campo 'afiliados': valor no válido"`; con `1000` no lanza.
    - `test_clasificacion_desconocida`: `datos["riesgo.json"][0]["clasificacion"] = "VITAL"` → `"riesgo.json, fila 0, campo 'clasificacion': valor no válido"`.
    - `test_filas_leidas_negativas`: `datos["meta.json"]["filas_leidas"] = -1` → `"meta.json, campo 'filas_leidas': valor no válido"`.
    - `test_fila_repetida`: `datos["eps_mes.json"].append(dict(datos["eps_mes.json"][3]))` → `"eps_mes.json: las filas 3 y 36 repiten la clave 2026-01/nueva-eps"`.
    - `test_catalogo_repetido`: `datos["catalogo_motivos.json"].append(dict(datos["catalogo_motivos.json"][0]))` → `"catalogo_motivos.json: las filas 0 y 3 repiten la clave 10101"`.
    - `test_es_semestre_y_es_periodo`: `es_semestre("2026-S1")` y no `es_semestre("2026-S3")`; `es_periodo("2026-06")` y no `es_periodo("2026-13")`.
  - Comando: `uv run pytest -q tests/infrastructure/test_validacion.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan y VERIFICAR termina sin errores.

- [x] **T6. Coherencia entre archivos.** RF-12, RF-13, RF-14, RF-16, RF-17, RF-18, RF-19, RF-20, RF-21
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/infrastructure/datos/coherencia.py` (crear), `tests/infrastructure/test_coherencia.py` (crear).
  - Pasos:
    1. Crea `tests/infrastructure/test_coherencia.py` con las pruebas de abajo. Importa `pytest`, `ErrorDatos`, `leer_archivos`, `revisar_valores`, `periodos_de`, `revisar_coherencia`, `datos_minimos`, `escribir`. Ayudante: `def _revisar(tmp_path, datos): a = leer_archivos(escribir(tmp_path, datos)); revisar_valores(a); revisar_coherencia(a)`. Constante: `S = "2026-S1"`. Córrelas: deben fallar.
    2. Crea `app/infrastructure/datos/coherencia.py` copiando el plan (sección 4).
  - Pruebas:
    - `test_datos_minimos_pasan`: no lanza; tampoco con `datos_minimos(("2025-S1", "2025-S2", "2026-S1"))`.
    - `test_periodos_de`: `periodos_de("2026-S1") == ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]`; `periodos_de("2025-S2")[0] == "2025-07"` y `[-1] == "2025-12"`.
    - `test_falta_eps_en_semestre`: `del datos["eps_semestre.json"][5]` → `"eps_semestre.json: falta la EPS coosalud en el semestre 2026-S1"`.
    - `test_falta_mes`: `del datos["eps_mes.json"][35]` → `"eps_mes.json: falta el periodo 2026-06 de la EPS coosalud"`.
    - `test_mes_de_semestre_no_disponible`: agrega a `eps_mes.json` `{"periodo": "2025-07", "eps_id": "sura", "reclamos": 10, "tasa_10k": 1.0}` → `"eps_mes.json, fila 36: el semestre 2025-S2 no está disponible"`.
    - `test_semestre_no_disponible` (parametrizada con `"motivos.json"`, `"motivos_especificos.json"`, `"riesgo.json"`): `semestre` `"2024-S1"` en la fila 0 → `f"{archivo}, fila 0: el semestre 2024-S1 no está disponible"`.
    - `test_cruce_con_el_catalogo`: `datos["motivos_especificos.json"][2]["cod_motgen"] = "101"` → `"motivos_especificos.json, fila 2: el código 10201 es del motivo general 102 en el catálogo y la fila dice 101"`.
    - `test_codigo_fuera_del_catalogo_no_se_cruza`: agrega a `motivos_especificos.json` `{"semestre": S, "eps_id": "savia", "cod_motgen": "405", "cod_motesp": "99999", "motivo_especifico": "ALGO NUEVO", "reclamos": 10}` → no lanza.
    - `test_suma_mensual_distinta`: `datos["eps_mes.json"][1]["reclamos"] = 99` → `"eps_mes.json: la suma mensual no coincide con el semestre en savia 2026-S1"`.
    - `test_semestre_null_no_se_suma`: `eps_semestre[1]["reclamos"] = None` y `eps_mes[1]["reclamos"] = 99` → no lanza.
    - `test_mes_null_que_supera`: `eps_mes[1]["reclamos"] = None` y `eps_mes[7]["reclamos"] = 250` → `"eps_mes.json: la suma mensual supera el semestre en savia 2026-S1"`.
    - `test_mes_null_que_no_supera`: solo `eps_mes[1]["reclamos"] = None` → no lanza.
    - `test_motivos_superan_el_total`: agrega a `motivos.json` `{"semestre": S, "eps_id": "savia", "cod_motgen": "201", "motivo": "X", "reclamos": 101}` → `"motivos.json: la suma supera el total de la EPS en savia 2026-S1"`.
    - `test_riesgo_supera_el_total`: `datos["riesgo.json"][1]["reclamos"] = 421` → `"riesgo.json: la suma supera el total de la EPS en savia 2026-S1"`.
    - `test_suma_usa_valores_antes_de_ocultar`: agrega a `motivos.json` el código `"201"` con `98` y el código `"202"` con `3` (mismo formato que arriba) → `"motivos.json: la suma supera el total de la EPS en savia 2026-S1"`.
    - `test_especificos_superan_su_general`: `datos["motivos_especificos.json"][0]["reclamos"] = 151` → `"motivos_especificos.json: los específicos superan su motivo general 101 en savia 2026-S1"`.
    - `test_sin_fila_del_general_no_se_compara`: `del datos["motivos.json"][1]` y `motivos_especificos[0]["reclamos"] = 151` → no lanza.
    - `test_meta_hasta_sin_forma`: `meta["hasta"] = "junio"` → `"meta.json, campo 'hasta': no tiene la forma AAAA-MM"`.
    - `test_meta_hasta_distinto`: `meta["hasta"] = "2026-05"` → `"meta.json, campo 'hasta': no coincide con el último mes de eps_mes.json"`.
    - `test_meta_desde_distinto`: `meta["desde"] = "2026-02"` → `"meta.json, campo 'desde': no coincide con el primer mes de eps_mes.json"`.
    - `test_mensajes_de_suma_sin_cifras`: en `test_suma_mensual_distinta`, `"99"`, `"599"` y `"600"` no aparecen en `str(info.value)`.
  - Comando: `uv run pytest -q tests/infrastructure/test_coherencia.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan y VERIFICAR termina sin errores.

- [x] **T7. Repositorio: semestres, EPS, indicadores, meses y metadatos.** RF-1, RF-15, RF-25, RF-26, RF-27, RF-28, RF-29, RF-30, RF-39
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/infrastructure/datos/repositorio_json.py` (crear), `tests/infrastructure/test_repositorio_json.py` (crear).
  - Pasos:
    1. Crea `tests/infrastructure/test_repositorio_json.py` con las pruebas de abajo. Importa `logging`, `pytest`, `EpsDesconocida`, `RepositorioDatos`, `SemestreNoDisponible`, `EPS_INCLUIDAS`, `Semestre`, `Fuente`, `Metadatos`, `RepositorioJson`, `datos_minimos`, `escribir`. Ayudante: `def _repo(tmp_path, datos=None): return RepositorioJson.cargar(escribir(tmp_path, datos or datos_minimos()))`. Constante: `S = Semestre("2026-S1")`. Córrelas: deben fallar.
    2. Crea `app/infrastructure/datos/repositorio_json.py` copiando del plan la parte de T7 (sección 4); todavía **no** agregues `construir_motivos`, `construir_especificos`, `construir_riesgo` ni sus métodos.
  - Pruebas:
    - `test_cumple_el_puerto`: `isinstance(_repo(tmp_path), RepositorioDatos)` (falla hasta T8 porque faltan `motivos`, `motivos_especificos` y `riesgo`; márcala con `@pytest.mark.xfail(strict=True, reason="se completa en T8")`).
    - `test_semestres_ordenados`: con `datos_minimos(("2026-S1", "2025-S1", "2025-S2"))` → `[s.codigo for s in repo.semestres()] == ["2025-S1", "2025-S2", "2026-S1"]`.
    - `test_eps_en_orden`: `[e.id for e in repo.eps(S)] == list(EPS_INCLUIDAS)`; `repo.eps(S)[1].nombre == "Savia Salud"`.
    - `test_afiliados_del_semestre`: con `datos = datos_minimos(("2025-S2", "2026-S1"))` y `datos["eps_semestre.json"][7]["afiliados"] = 200000` → `repo.eps(Semestre("2025-S2"))[1].afiliados == 100000`, `repo.eps(S)[1].afiliados == 200000`; en `repo.meses("savia")`, el primer mes es `"2025-07"` con `semestre == Semestre("2025-S2")` y tasa `pytest.approx(10.0)`, y el último es `"2026-06"` con tasa `pytest.approx(5.0)`.
    - `test_tasa_calculada_y_no_leida`: `datos["eps_semestre.json"][1]["tasa_10k"] = 999.9` → el indicador de savia tiene `reclamos == 600` y `tasa == pytest.approx(60.0)`.
    - `test_indicador_null`: `datos["eps_semestre.json"][1]["reclamos"] = None` → `reclamos is None` y `tasa is None` (nunca 0).
    - `test_meses_en_orden`: `datos["eps_mes.json"].reverse()` → `[m.periodo for m in repo.meses("savia")] == ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]`; todos con `reclamos == 100` y `semestre == S`.
    - `test_mes_null`: `datos["eps_mes.json"][1]["reclamos"] = None` → `repo.meses("savia")[0]` tiene `reclamos is None` y `tasa is None`.
    - `test_mes_de_1_a_4_se_oculta_con_aviso` (con `caplog.set_level(logging.WARNING)`): `eps_mes[1]["reclamos"] = 3` y `eps_mes[7]["reclamos"] = 197` → `repo.meses("savia")[0].reclamos is None`; `"eps_mes.json, fila 1, campo 'reclamos': conteo de 1 a 4 guardado como null"` está en `[r.getMessage() for r in caplog.records]`.
    - `test_errores_de_consulta`: `repo.meses("epm")` lanza `EpsDesconocida` con `eps_id == "epm"`; `repo.indicadores(Semestre("2024-S1"))` y `repo.eps(Semestre("2024-S1"))` lanzan `SemestreNoDisponible` con `semestre == "2024-S1"`.
    - `test_metadatos`: `repo.metadatos() == Metadatos("Medellín (05001)", "2026-01", "2026-06", 1000, "2026-12-01", (Fuente("Supersalud", "CC BY 4.0"), Fuente("ADRES", "CC BY-SA 4.0")))`.
    - `test_consulta_tras_borrar_archivos`: carga, guarda `antes = (repo.indicadores(S), repo.meses("savia"), repo.metadatos())`, borra todos los archivos de `tmp_path` (`for f in tmp_path.iterdir(): f.unlink()`) y comprueba que la misma tupla es igual a `antes`.
  - Comando: `uv run pytest -q tests/infrastructure/test_repositorio_json.py` y luego VERIFICAR.
  - Hecho cuando: las pruebas pasan (la de `xfail` aparece como `xfailed`) y VERIFICAR termina sin errores.

- [x] **T8. Repositorio: motivos, específicos y riesgo.** RF-15, RF-26, RF-31, RF-32, RF-33, RF-34, RF-35, RF-36, RF-37, RF-38
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `app/infrastructure/datos/repositorio_json.py` (modificar), `tests/infrastructure/test_repositorio_json.py` (modificar), `tests/infrastructure/test_repositorio_motivos.py` (crear).
  - Pasos:
    1. Crea `tests/infrastructure/test_repositorio_motivos.py` con las pruebas de abajo (mismos imports y ayudante `_repo` que T7, más `TEXTO_101` de `datos_prueba` y `Motivo` de `app.domain.conteos`). Córrelas: deben fallar.
    2. En `repositorio_json.py` agrega los imports, `Clave`, `_orden`, `_avisar_otro`, `construir_motivos`, `construir_especificos`, `construir_riesgo`, las tres líneas al final de `__init__` y los tres métodos, todo copiado del plan (sección 4, "motivos, específicos y riesgo").
    3. En `tests/infrastructure/test_repositorio_json.py` quita el `@pytest.mark.xfail(...)` de `test_cumple_el_puerto`.
  - Pruebas (`S = Semestre("2026-S1")`; `filas(c)` significa `[(x.motivo.codigo, x.motivo.etiqueta, x.reclamos) for x in c]`):
    - `test_motivos_ordenados_con_etiqueta`: `filas(repo.motivos("savia", S)) == [("101", "Demora en servicios o entregas", 300), ("102", "Negación de servicios o medicamentos", 200)]`; `repo.motivos("savia", S)[0].motivo.texto == TEXTO_101`.
    - `test_motivos_empate_por_codigo`: `datos["motivos.json"][0]["reclamos"] = 300` → códigos `["101", "102"]`.
    - `test_motivo_null_al_final`: `datos["motivos.json"][1]["reclamos"] = None` → códigos `["102", "101"]` y el último con `reclamos is None`.
    - `test_motivo_de_1_a_4_se_oculta_con_aviso` (`caplog.set_level(logging.WARNING)`): agrega a `motivos.json` `{"semestre": "2026-S1", "eps_id": "savia", "cod_motgen": "202", "motivo": "X", "reclamos": 3}` → el último motivo de savia es `("202", "Trato del personal de salud", None)`; `"motivos.json, fila 2, campo 'reclamos': conteo de 1 a 4 guardado como null"` está entre los mensajes.
    - `test_codigo_desconocido_un_solo_aviso` (`caplog.set_level(logging.WARNING)`): agrega a `motivos.json` tres filas con `cod_motgen` `"999"`, `motivo` `"MOTIVO NUEVO"` y `reclamos` `10`, para `sura`, `sanitas` y `coosalud` → `repo.motivos("sura", S)[0].motivo` es `Motivo("999", "Otro motivo", "MOTIVO NUEVO")`; el mensaje `"motivos.json: el código 999 no tiene etiqueta; se usa 'Otro motivo'"` aparece **exactamente una vez**.
    - `test_especificos`: `[(x.motivo.codigo, x.motivo.codigo_general, x.motivo.etiqueta, x.reclamos) for x in repo.motivos_especificos("savia", S)] == [("10103", "101", "Falta de oportunidad en la atención en otros servicios de salud", 150), ("10101", "101", "Falta de oportunidad en las citas o consultas", 120), ("10201", "102", "Negación en la asignación de citas o consultas", 90)]`.
    - `test_especifico_texto_de_la_fila`: `datos["motivos_especificos.json"][0]["motivo_especifico"] = "TEXTO DE LA FILA"` → el específico `10101` tiene `texto == "TEXTO DE LA FILA"` y `etiqueta == "Falta de oportunidad en las citas o consultas"`.
    - `test_especifico_fuera_del_catalogo` (`caplog.set_level(logging.WARNING)`): agrega `{"semestre": "2026-S1", "eps_id": "savia", "cod_motgen": "405", "cod_motesp": "99999", "motivo_especifico": "ALGO NUEVO", "reclamos": 10}` → ese específico tiene `etiqueta == "Otro motivo"` y `texto == "ALGO NUEVO"`; el mensaje `"motivos_especificos.json: el código 99999 no tiene etiqueta; se usa 'Otro motivo'"` aparece una vez.
    - `test_riesgo_ordenado_y_traducido`: `[(c.clasificacion, c.reclamos) for c in repo.riesgo("savia", S)] == [("simple", 400), ("priorizado", 150), ("vital", 30)]`.
    - `test_riesgo_solo_simple`: `datos["riesgo.json"] = [datos["riesgo.json"][1]]` → `[("simple", 400)]`, sin `priorizado` ni `vital`.
    - `test_celda_ausente_no_aparece`: `del datos["motivos.json"][0]` → códigos de savia `["101"]` (ni 0 ni `None` para el 102).
    - `test_eps_sin_filas_devuelve_vacio`: `repo.motivos("sura", S) == ()`, `repo.motivos_especificos("sura", S) == ()`, `repo.riesgo("sura", S) == ()`; con `datos["riesgo.json"] = []`, `repo.riesgo("savia", S) == ()`.
    - `test_errores_de_consulta` (parametrizada con `"motivos"`, `"motivos_especificos"`, `"riesgo"`): `getattr(repo, metodo)("epm", S)` lanza `EpsDesconocida`; `getattr(repo, metodo)("savia", Semestre("2024-S1"))` lanza `SemestreNoDisponible`.
    - `test_consulta_tras_borrar_archivos`: como en T7, con `repo.motivos("savia", S)`, `repo.motivos_especificos("savia", S)` y `repo.riesgo("savia", S)`.
  - Comando: `uv run pytest -q tests/infrastructure` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas de `tests/infrastructure/` pasan (sin `xfailed`) y VERIFICAR termina sin errores.

- [x] **T9. Carga al arrancar la API.** RF-22, RF-40, D-5
  - Skills: `sdd`, `api-fastapi`.
  - Archivos: `app/main.py` (modificar), `app/infrastructure/datos/meta.py` (borrar), `tests/test_meta.py` (borrar), `tests/http/test_salud.py` (modificar).
  - Pasos:
    1. En `tests/http/test_salud.py`:
       - Cambia `from app.infrastructure.datos.meta import ErrorDatos` por `from app.infrastructure.datos.errores import ErrorDatos`.
       - Agrega `from datos_prueba import datos_minimos, escribir` y `from app.application.puertos import RepositorioDatos`.
       - Reescribe `test_salud_usa_campo_hasta`: `escribir(tmp_path, datos_minimos(("2030-S1",)))`; `version` y `datosHasta` deben ser `"2030-06"`.
       - Reescribe `test_no_arranca_sin_meta`: escribe `datos_minimos()`, borra `meta.json` y espera `ErrorDatos`; `str(tmp_path / "meta.json")` debe estar en `caplog.text`.
       - Reescribe `test_no_arranca_sin_hasta`: `del datos["meta.json"]["hasta"]`; espera `ErrorDatos`; `"meta.json, campo 'hasta': falta el campo"` debe estar en `caplog.text`.
       - Agrega las dos pruebas nuevas de abajo.
       - Córrelas: las nuevas deben fallar.
    2. Modifica `app/main.py` como dice el plan (sección 4, "`app/main.py`").
    3. Borra `app/infrastructure/datos/meta.py` y `tests/test_meta.py` (`git rm`).
    4. Ejecuta `grep -rn "datos.meta\|cargar_datos_hasta" app tests scripts`: no debe imprimir nada.
  - Pruebas nuevas:
    - `test_fallo_de_carga_con_prefijo(tmp_path, caplog)`: `crear_app(Config(_env_file=None, datos_dir=tmp_path))` con la carpeta vacía lanza `ErrorDatos`, y algún registro cumple `r.getMessage().startswith("No se pudo arrancar la API")`.
    - `test_repositorio_en_el_estado(config_prueba)`: `app = crear_app(config_prueba)` → `isinstance(app.state.repositorio, RepositorioDatos)` y `app.state.datos_hasta == app.state.repositorio.metadatos().hasta == "2026-06"`.
  - Comando: `uv run pytest -q tests/http` y luego VERIFICAR.
  - Hecho cuando: todas las pruebas pasan (también `test_salud_con_datos_reales` y `test_salud_no_vuelve_a_leer_meta`), el `grep` del paso 4 no imprime nada y VERIFICAR termina sin errores.

- [x] **T10. Datos reales, privacidad y cierre.** RF-23, RF-24, criterios de finalización, RNF-4, RNF-5
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/infrastructure/test_datos_reales.py` (crear), `tests/infrastructure/test_privacidad_datos.py` (crear).
  - Pasos:
    1. Crea `tests/infrastructure/test_datos_reales.py`. Usa un fixture de módulo: `@pytest.fixture(scope="module") def repo(): return RepositorioJson.cargar(Path("data/processed"))`. Escribe las pruebas de abajo.
    2. Crea `tests/infrastructure/test_privacidad_datos.py`. Importa `traceback`, `pytest`, `Config`, `crear_app`, `ErrorDatos`, `datos_minimos`, `escribir`. Ayudante:
       ```python
       def _salida(tmp_path, datos, caplog) -> tuple[str, str]:
           escribir(tmp_path, datos)
           with pytest.raises(ErrorDatos) as info:
               crear_app(Config(_env_file=None, datos_dir=tmp_path))
           texto = "".join(traceback.format_exception(info.value))
           return str(info.value), texto + caplog.text
       ```
       Escribe las pruebas de abajo.
    3. Ejecuta VERIFICAR.
    4. Ejecuta `git diff --exit-code main -- pyproject.toml uv.lock app/http openapi.json scripts data`: no debe mostrar cambios.
    5. Ejecuta `uv run python -c "from app.main import app; r = app.state.repositorio; print(r.metadatos().hasta, len(r.meses('savia')))"`: debe imprimir `2026-06 18`.
  - Pruebas en `test_datos_reales.py`:
    - `test_semestres_reales`: `[s.codigo for s in repo.semestres()] == ["2025-S1", "2025-S2", "2026-S1"]`.
    - `test_suma_mensual_igual_al_semestre`: para cada semestre y cada indicador, los meses de `repo.meses(ind.eps.id)` con `m.semestre == semestre` son 6 y `sum(m.reclamos for m in meses) == ind.reclamos`.
    - `test_todo_motivo_tiene_etiqueta`: para cada semestre y cada id de `EPS_INCLUIDAS`, ningún `c.motivo.etiqueta` de `repo.motivos(...)` ni de `repo.motivos_especificos(...)` es `"Otro motivo"`.
    - `test_savia_2026_s1`: el indicador de savia en `2026-S1` tiene `reclamos == 21736`.
    - `test_riesgo_real`: `[(c.clasificacion, c.reclamos) for c in repo.riesgo("nueva-eps", Semestre("2025-S1"))] == [("simple", 10554), ("priorizado", 6006), ("vital", 30)]`; para `coosalud` en `2025-S1`: `[("simple", 995)]`.
    - `test_metadatos_reales`: `territorio == "Medellín (05001)"`, `desde == "2025-01"`, `hasta == "2026-06"`, `filas_leidas == 3293183`, `afiliados_descargados == "2026-12-01"`, licencias `("CC BY 4.0", "CC BY-SA 4.0")`.
  - Pruebas en `test_privacidad_datos.py`:
    - `test_error_de_tipo_no_muestra_datos`: `datos["eps_mes.json"][7]["reclamos"] = "12345"` y `datos["eps_mes.json"][7]["tasa_10k"] = 777.7` → el mensaje == `"eps_mes.json, fila 7, campo 'reclamos': se esperaba entero o null"`; en toda la salida no aparecen `"12345"`, `"777.7"`, `"{'"`, `"input_value"` ni `"During handling"`.
    - `test_error_de_suma_no_muestra_datos`: `datos["eps_mes.json"][1]["reclamos"] = 12345` → el mensaje == `"eps_mes.json: la suma mensual no coincide con el semestre en savia 2026-S1"`; en toda la salida no aparecen `"12345"` ni `"12845"`.
    - `test_salida_empieza_con_prefijo`: en el caso anterior, `"No se pudo arrancar la API: eps_mes.json: la suma mensual"` está en `caplog.text`.
  - Comando: VERIFICAR, el `git diff` del paso 4 y el comando del paso 5.
  - Hecho cuando: VERIFICAR termina sin errores, el `git diff` no muestra cambios y el paso 5 imprime `2026-06 18`.

---

- [x] **T-doc (MARCADA: la hace el orquestador o Andrés, no el implementador; está fuera de `specs/` y no cuenta en las 10).** Actualizar `docs/proyecto/arquitectura.md`:
  - En la tabla "Dominio": `IndicadorEps` en lugar de `IndicadorReclamos`; `resumen_medellin` y `resumen_comparacion` en lugar de `resumen_panorama`; agregar `MesEps`, `Motivo`/`MotivoEspecifico` con `ConteoMotivo`/`ConteoMotivoEspecifico`, `ConteoRiesgo` y `Metadatos`.
  - En "ACL": puerto `RepositorioDatos` (con `EpsDesconocida` y `SemestreNoDisponible` en `app/application/puertos.py`); módulos `errores`, `esquemas`, `lectura`, `validacion`, `coherencia`, `catalogo` y `repositorio_json` en lugar de `mapeadores.py`.
  - En la tabla de etiquetas: agregar la columna `cod_motgen` (101 a 405, sección "Etiquetas cortas" de la spec) y decir que la unión es por código.
  - Hecho cuando: `grep -n "EstadisticasRepositorio\|IndicadorReclamos\|resumen_panorama\|mapeadores" docs/proyecto/arquitectura.md` no imprime nada.

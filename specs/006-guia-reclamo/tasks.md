# Tareas 006 — Guía de reclamo

Plan: `specs/006-guia-reclamo/plan.md`. El código de referencia está en la **sección 4 del plan**: cópialo tal cual. Haz una tarea por llamada y en orden. **Pruebas primero:** escribe las pruebas, córrelas y comprueba que fallan; luego escribe el código y al final corre VERIFICAR.

Verificación común al final de cada tarea (**VERIFICAR**):

```
uv run ruff format . && uv run ruff check --fix . && uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

Reglas fijas:
- No agregues dependencias (`uv add` está prohibido). Nunca leas `.env`.
- No crees `__init__.py` en `tests/` ni en sus subcarpetas, y no toques `app/domain/__init__.py`.
- No toques `data/`, `scripts/`, `specs/`, `app/http/`, `app/application/`, `app/infrastructure/` ni `openapi.json`. Excepción en T5 a T9: cada tarea solo toca los archivos de su línea "Archivos" (T7 sí toca `app/application/herramientas_chat.py`).
- Textos de más de 100 caracteres (E501): en el código y en las pruebas, pártelos con concatenación implícita entre paréntesis. El texto resultante debe quedar **idéntico**, con los espacios del final de cada trozo.
- Las pruebas comparan contra **textos literales** copiados de esta lista, nunca contra las constantes de `app/domain/guia.py`.
- Si una prueba falla y el código es igual al del plan, **para y repórtalo**: no cambies los valores esperados.

Textos exactos que usan las pruebas (cópialos carácter por carácter):

- `T_VM` = `"El caso se aproxima a un reclamo de riesgo vital de un menor de edad: para ese nivel, el plazo de la EPS para resolverlo es de 8 horas."`
- `T_V` = `"El caso se aproxima a un reclamo de riesgo vital: para ese nivel, el plazo de la EPS para resolverlo es de 24 horas."`
- `T_P` = `"El caso se aproxima a un reclamo priorizado: para ese nivel, el plazo de la EPS para resolverlo es de 48 horas."`
- `T_S` = `"El caso se aproxima a un reclamo simple: para ese nivel, el plazo de la EPS para resolverlo es de 72 horas."`
- `URGENCIAS` = `"Si hay riesgo para la vida o la integridad, acudir primero a urgencias, sin esperar el plazo del reclamo. "` (termina en espacio)
- `NOTA` (texto de T2; **T6 lo reemplaza**, usa el de T6) = `URGENCIAS + "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, 24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. Sin riesgo vital, es priorizado si la persona afectada es menor de edad, gestante, adulta mayor, tiene alguna discapacidad o una enfermedad de alto costo."`
- `AVISO` = `"La clasificación es una aproximación: la clasificación final la hace la EPS o Supersalud. Esta guía orienta y no es consejo médico ni asesoría legal."`
- `P1` = `"Presentar el reclamo ante la EPS por sus canales de atención."`
- `P2` = `"Guardar el número de radicado que entregue la EPS."`
- `def p3(plazo: str) -> str: return f"Si la EPS no resuelve el reclamo en {plazo}, escalarlo ante Supersalud."`
- `PU` = `"Acudir primero a urgencias."`

---

- [x] **T1. Situación y clasificación del riesgo.** RF-1 a RF-10, RF-6a, RNF-1
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/domain/test_guia.py` (crear), `tests/domain/test_pureza_dominio.py` (modificar), `app/domain/guia.py` (crear).
  - Pasos:
    1. Crea `tests/domain/test_guia.py` con este encabezado exacto y las pruebas de abajo:
       ```python
       import dataclasses
       from collections import Counter
       from itertools import product

       import pytest

       from app.domain.errores import ErrorDominio
       from app.domain.guia import Situacion, clasificar_riesgo

       CAMPOS = (
           "riesgo_vital",
           "menor_de_edad",
           "gestante",
           "adulto_mayor",
           "discapacidad",
           "alto_costo",
       )
       F2023 = (
           "Circular Externa 2023151000000010-5 de 2023",
           (
               "https://normograma.supersalud.gov.co/compilacion/docs/"
               "circular_supersalud_20231510000000105_2023.htm"
           ),
       )
       F2026 = (
           "Circular Externa 2026151000000007-5 de 2026 (reseña de ConsultorSalud)",
           "https://consultorsalud.com/riesgo-vital-ninos-reclamos-adolescentes/",
       )
       VITAL_MENOR = Situacion(riesgo_vital=True, menor_de_edad=True)
       VITAL = Situacion(riesgo_vital=True)
       PRIORIZADO = Situacion(gestante=True)
       SIMPLE = Situacion()


       def todas_las_situaciones() -> list[Situacion]:
           return [
               Situacion(**dict(zip(CAMPOS, valores)))
               for valores in product((False, True), repeat=6)
           ]


       def esperado(s: Situacion) -> tuple[str, int]:
           if s.riesgo_vital and s.menor_de_edad:
               return ("vital", 8)
           if s.riesgo_vital:
               return ("vital", 24)
           if s.menor_de_edad or s.gestante or s.adulto_mayor or s.discapacidad or s.alto_costo:
               return ("priorizado", 48)
           return ("simple", 72)


       def _f(fuentes) -> list[tuple[str, str]]:
           return [(f.nombre, f.enlace) for f in fuentes]
       ```
    2. En `tests/domain/test_pureza_dominio.py`: en `test_dominio_tiene_sus_modulos` agrega `"guia.py",` entre `"formato.py",` y `"metadatos.py",`. Al final del archivo agrega:
       ```python
       def test_guia_no_usa_fecha_ni_hora():
           modulos = _modulos(DOMINIO / "guia.py")
           assert not modulos & {"datetime", "time"}
       ```
    3. Corre `uv run pytest -q tests/domain/test_guia.py tests/domain/test_pureza_dominio.py`: deben fallar (no existe `app.domain.guia`).
    4. Crea `app/domain/guia.py` con el código de la sección 4.1 del plan, tal cual.
  - Pruebas en `tests/domain/test_guia.py`:
    - `test_tabla_de_riesgo` (parametrizada `(datos, nivel, horas)`, crea `Situacion(**datos)`): `({"riesgo_vital": True, "menor_de_edad": True}, "vital", 8)`, `({"riesgo_vital": True}, "vital", 24)`, `({"menor_de_edad": True}, "priorizado", 48)`, `({}, "simple", 72)`. Comprueba `(r.nivel, r.plazo_horas) == (nivel, horas)`.
    - `test_casos_limite` (parametrizada igual): seis en `True` → `("vital", 8)`; `riesgo_vital`+`gestante` → `("vital", 24)`; `riesgo_vital`+`menor_de_edad`+`gestante` → `("vital", 8)`; `riesgo_vital`+`adulto_mayor`+`alto_costo` → `("vital", 24)`; solo `gestante`, solo `adulto_mayor`, solo `discapacidad` y solo `alto_costo` → `("priorizado", 48)` (cuatro casos); `menor_de_edad`+`gestante` → `("priorizado", 48)`; `menor_de_edad`+`adulto_mayor` → `("priorizado", 48)`.
    - `test_las_64_combinaciones`: `len(todas_las_situaciones()) == 64` y, para cada `s`, `(r.nivel, r.plazo_horas) == esperado(s)` con `r = clasificar_riesgo(s)`.
    - `test_conteo_por_plazo`: `Counter(clasificar_riesgo(s).plazo_horas for s in todas_las_situaciones()) == {8: 16, 24: 16, 48: 31, 72: 1}`.
    - `test_situacion_sin_datos`: `dataclasses.astuple(Situacion()) == (False,) * 6` y `clasificar_riesgo(Situacion())` da `("simple", 72)`.
    - `test_dato_no_booleano_es_error` (parametrizada `valor` en `None`, `1`, `"si"`): `pytest.raises(ErrorDominio)` al crear `Situacion(gestante=valor)`.
    - `test_situacion_no_del_dominio_es_error` (parametrizada `valor` en `None`, `{}`, `"vital"`): `pytest.raises(ErrorDominio)` con `clasificar_riesgo(valor)`.
    - `test_plazo_texto` (parametrizada `(situacion, texto)`): `(VITAL_MENOR, "8 horas")`, `(VITAL, "24 horas")`, `(PRIORIZADO, "48 horas")`, `(SIMPLE, "72 horas")`.
    - `test_fuentes_con_8_horas`: `_f(clasificar_riesgo(VITAL_MENOR).fuentes) == [F2023, F2026]`.
    - `test_fuentes_sin_8_horas` (parametrizada `situacion` en `VITAL`, `PRIORIZADO`, `SIMPLE`): `_f(clasificar_riesgo(situacion).fuentes) == [F2023]`.
    - `test_situacion_y_riesgo_inmutables`: `pytest.raises(dataclasses.FrozenInstanceError)` al hacer `SIMPLE.gestante = True` y al hacer `clasificar_riesgo(SIMPLE).nivel = "vital"`.
  - Comando: VERIFICAR.
  - Hecho cuando: VERIFICAR termina sin errores y `tests/domain/test_guia.py` tiene las 11 pruebas de arriba en verde.

- [x] **T2. Guía de reclamo.** RF-11 a RF-23, RF-11a, RNF-1
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/domain/test_guia.py` (modificar), `app/domain/guia.py` (modificar).
  - Pasos:
    1. En `tests/domain/test_guia.py` agrega `import inspect` a las importaciones, `from app.domain.conteos import Motivo, MotivoEspecifico`, y `guia_reclamo` a la importación de `app.domain.guia`. Debajo de `SIMPLE` agrega las constantes `T_VM`, `T_V`, `T_P`, `T_S`, `URGENCIAS`, `NOTA`, `AVISO`, `P1`, `P2`, `PU` y la función `p3` de la lista del encabezado, además de:
       ```python
       M102 = Motivo("102", "Negación de servicios o medicamentos", "T102")
       M405 = Motivo("405", "Pago de incapacidades y licencias", "T405")
       CUATRO = [(VITAL_MENOR, T_VM), (VITAL, T_V), (PRIORIZADO, T_P), (SIMPLE, T_S)]
       ```
    2. Agrega las pruebas de abajo y córrelas: deben fallar (no existe `guia_reclamo`).
    3. Aplica la sección 4.2 del plan en `app/domain/guia.py`: importación, constantes, `GuiaReclamo` y `guia_reclamo`, en las posiciones indicadas.
  - Pruebas:
    - `test_guia_misma_clasificacion`: para cada `s` de `todas_las_situaciones()`, `(g.nivel, g.plazo_horas, g.plazo_texto) == (r.nivel, r.plazo_horas, r.plazo_texto)` con `g = guia_reclamo(None, s)` y `r = clasificar_riesgo(s)`.
    - `test_guia_situacion_no_del_dominio_es_error` (parametrizada `valor` en `None`, `{}`, `"vital"`): `pytest.raises(ErrorDominio)` con `guia_reclamo(None, valor)`.
    - `test_guia_firma_sin_valores_por_defecto`: `parametros = inspect.signature(guia_reclamo).parameters`; `list(parametros) == ["motivo", "situacion"]` y `all(p.default is inspect.Parameter.empty for p in parametros.values())`.
    - `test_guia_sin_motivo_o_sin_situacion_falla`: `pytest.raises(TypeError)` con `guia_reclamo(SIMPLE)` y con `guia_reclamo(situacion=SIMPLE)`.
    - `test_guia_motivo_none`: `guia_reclamo(None, SIMPLE).motivo is None`.
    - `test_texto_sin_motivo` (parametrizada con `CUATRO`, `(situacion, texto)`): `guia_reclamo(None, situacion).texto == texto`.
    - `test_texto_con_motivo`: `g = guia_reclamo(M102, SIMPLE)`; `g.motivo == "Negación de servicios o medicamentos"`; `g.texto == "Motivo del reclamo: Negación de servicios o medicamentos. " + T_S`.
    - `test_texto_con_motivo_vital_menor`: `g = guia_reclamo(M102, VITAL_MENOR)`; `g.texto == "Motivo del reclamo: Negación de servicios o medicamentos. " + T_VM`; `len(g.pasos) == 4`; `g.pasos[0] == PU`; `"en 8 horas" in g.pasos[-1]`.
    - `test_motivo_otro`: `guia_reclamo(Motivo("999", "Otro motivo", "T"), SIMPLE).texto == "Motivo del reclamo: Otro motivo. " + T_S`.
    - `test_motivo_no_cambia_lo_demas` (parametrizada `situacion` en `VITAL_MENOR`, `VITAL`, `PRIORIZADO`, `SIMPLE`): `base = guia_reclamo(None, situacion)`; para `motivo` en `(M102, M405)`: `g = guia_reclamo(motivo, situacion)`, `g.texto == f"Motivo del reclamo: {motivo.etiqueta}. {base.texto}"` y `dataclasses.replace(g, motivo=None, texto=base.texto) == base`.
    - `test_motivo_invalido_es_error` (parametrizada `motivo` en `"102"` y `MotivoEspecifico("10201", "102", "Específico", "T")`): `pytest.raises(ErrorDominio)` con `guia_reclamo(motivo, SIMPLE)`.
    - `test_pasos` (parametrizada `(situacion, pasos)`): `(VITAL_MENOR, (PU, P1, P2, p3("8 horas")))`, `(VITAL, (PU, P1, P2, p3("24 horas")))`, `(PRIORIZADO, (P1, P2, p3("48 horas")))`, `(SIMPLE, (P1, P2, p3("72 horas")))`. Comprueba `guia_reclamo(None, situacion).pasos == pasos`.
    - `test_partes_fijas` (parametrizada `situacion` en `VITAL_MENOR`, `VITAL`, `PRIORIZADO`, `SIMPLE`): con `g = guia_reclamo(None, situacion)`: `g.canales == ("Canales de atención de la EPS", "Supersalud")`, `g.soportes == ("Número de radicado del reclamo ante la EPS",)`, `g.nota == NOTA`, `g.aviso == AVISO`, `_f(g.fuentes) == [F2023, F2026]`.
    - `test_guia_inmutable`: `pytest.raises(dataclasses.FrozenInstanceError)` al hacer `guia_reclamo(None, SIMPLE).texto = "x"`.
  - Comando: VERIFICAR.
  - Hecho cuando: VERIFICAR termina sin errores y las 14 pruebas nuevas están en verde junto con las de T1.

- [x] **T3. Límites del contenido en las 64 combinaciones.** RF-18, RF-21, RF-24, RF-25
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/domain/test_guia.py` (modificar). No cambies `app/domain/guia.py`.
  - Pasos:
    1. Agrega `import re` a las importaciones y, al final del archivo:
       ```python
       PROHIBIDAS = (
           "tutela",
           "demanda",
           "abogado",
           "derecho de petición",
           "diagnóstico",
           "tratamiento",
           "medicamento",
           "dosis",
       )


       def _textos(g) -> list[str]:
           return [g.texto, *g.pasos, *g.canales, *g.soportes, g.nota, g.aviso]
       ```
    2. Agrega las cuatro pruebas de abajo. Son pruebas de verificación sobre código ya hecho: deben pasar al primer intento. Si alguna falla, **para y repórtalo** sin tocar `guia.py` ni los textos.
  - Pruebas (todas recorren `todas_las_situaciones()` con `g = guia_reclamo(None, s)`):
    - `test_sin_palabras_prohibidas`: para cada texto `t` de `_textos(g)` y cada `palabra` de `PROHIBIDAS`, `palabra not in t.casefold()`.
    - `test_sin_enlaces_correos_ni_numeros_extra`: para cada `t` de `_textos(g)`: `"http" not in t`, `"@" not in t` y `set(re.findall(r"[0-9]+", t)) <= {"72", "48", "24", "8"}`.
    - `test_nota_empieza_con_urgencias`: `g.nota.startswith(URGENCIAS)`.
    - `test_paso_de_urgencias_solo_en_vital`: si `g.nivel == "vital"`, `g.pasos[0] == PU`; si no, `PU not in g.pasos`.
  - Comando: VERIFICAR.
  - Hecho cuando: VERIFICAR termina sin errores, las 4 pruebas nuevas están en verde y `git diff --stat app/` no muestra cambios de esta tarea.

- [x] **T4. Arquitectura al día.** Criterio de finalización
  - Skills: `sdd`.
  - Archivos: `docs/proyecto/arquitectura.md` (modificar).
  - Pasos (reemplazos exactos; cada texto original aparece una sola vez):
    1. `resúmenes (riesgo y guía de reclamo, planeados)` → `resúmenes, riesgo y guía de reclamo (guia.py)`
    2. `armar_metadatos (metadatos.py); guía y chat (planeados)` → `armar_metadatos (metadatos.py); chat (planeado)`
    3. ``| `clasificar_riesgo(situacion)` (planeado) | Nivel y plazo, tabla abajo |`` → ``| `clasificar_riesgo(situacion)` | Nivel, plazo y fuentes; tabla abajo |``
    4. ``| `guia_reclamo(motivo, situacion)` (planeado) | Pasos, canales, plazos y soportes |`` → ``| `guia_reclamo(motivo, situacion)` | Nivel, plazo, pasos, canales, soportes, nota, aviso y fuentes; `motivo` puede ser `null`. Reglas y textos en `specs/006-guia-reclamo/spec.md` |``
    5. Después del párrafo que empieza con `La fila del nivel priorizado interpreta`, deja una línea en blanco y agrega este párrafo: `La spec 006 toma "riesgo vital" como riesgo para la vida o la integridad y deja las dudas R-1 a R-5 para esa revisión; mientras sigan abiertas, no se despliega POST /chat con guia_reclamo.`
  - Pruebas: ninguna nueva (solo documentación).
  - Comando: `grep -nE "clasificar_riesgo|guia_reclamo" docs/proyecto/arquitectura.md | grep -c planead` y después VERIFICAR.
  - Hecho cuando: el `grep` imprime `0`, VERIFICAR termina sin errores y `git diff --stat` solo muestra `docs/proyecto/arquitectura.md` en esta tarea.

---

## Cambio del 4 de diciembre de 2026 (R-1 a R-5 resueltas; plan, sección 9)

Reglas de T5 a T9 (además de las de arriba):
- Haz una tarea por llamada y en orden. No hagas commits ni push. No toques `specs/`, `MEMORY.md`, `tareas/` ni `openapi.json`.
- Cada reemplazo es exacto: busca el texto "Antes" (aparece una sola vez en el archivo) y cámbialo por el texto "Después", carácter por carácter, con la misma sangría. Los trozos de cadena terminan en espacio cuando así aparecen.
- Pruebas primero: cambia primero la prueba, corre el comando de "Rojo" y comprueba que falla; después cambia el código y corre VERIFICAR.
- Si una prueba falla con el código igual al de la tarea, **para y repórtalo**: no cambies los valores esperados.
- Hoy la suite tiene 760 pruebas en verde. T5, T6 y T8 no agregan pruebas; T7 agrega una (761).

- [x] **T5. Fuente F-2026 con el nombre y el enlace oficiales.** RF-9, RF-10, RF-23; RF-31 de 007
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/domain/test_guia.py`, `tests/application/test_respuesta_chat.py`, `app/domain/guia.py` (los tres, modificar).
  - Pasos:
    1. En `tests/domain/test_guia.py`, Antes:
       ```python
       F2026 = (
           "Circular Externa 2026151000000007-5 de 2026 (reseña de ConsultorSalud)",
           "https://consultorsalud.com/riesgo-vital-ninos-reclamos-adolescentes/",
       )
       ```
       Después:
       ```python
       F2026 = (
           "Circular Externa 2026151000000007-5 de 2026",
           (
               "https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/"
               "CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf"
           ),
       )
       ```
    2. En `tests/application/test_respuesta_chat.py`, Antes: `C26 = "Circular Externa 2026151000000007-5 de 2026 (reseña de ConsultorSalud)"`. Después: `C26 = "Circular Externa 2026151000000007-5 de 2026"`.
    3. Rojo: `uv run pytest -q tests/domain/test_guia.py tests/application/test_respuesta_chat.py`. Deben fallar, como mínimo, `test_fuentes_con_8_horas` y las cuatro de `test_partes_fijas`.
    4. En `app/domain/guia.py`, Antes:
       ```python
       CIRCULAR_2026 = FuenteNormativa(
           "Circular Externa 2026151000000007-5 de 2026 (reseña de ConsultorSalud)",
           "https://consultorsalud.com/riesgo-vital-ninos-reclamos-adolescentes/",
       )
       ```
       Después:
       ```python
       CIRCULAR_2026 = FuenteNormativa(
           "Circular Externa 2026151000000007-5 de 2026",
           (
               "https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/"
               "CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf"
           ),
       )
       ```
  - Pruebas (existentes, ahora con los valores nuevos): `test_fuentes_con_8_horas` → `[F2023, F2026]`; `test_partes_fijas` (cuatro filas) → `_f(g.fuentes) == [F2023, F2026]`; las de `test_respuesta_chat.py` que usan `C26`.
  - Comando: VERIFICAR.
  - Hecho cuando: VERIFICAR termina sin errores con 760 pruebas en verde y `git grep -n -i consultorsalud -- app tests` no imprime nada.

- [x] **T6. Nota nueva de la guía.** RF-21, RF-24, RF-25
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `tests/domain/test_guia.py`, `app/domain/guia.py` (los dos, modificar).
  - Pasos:
    1. En `tests/domain/test_guia.py`, Antes:
       ```python
       NOTA = URGENCIAS + (
           "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, "
           "24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. "
           "Sin riesgo vital, es priorizado si la persona afectada es menor de edad, gestante, "
           "adulta mayor, tiene alguna discapacidad o una enfermedad de alto costo."
       )
       ```
       Después:
       ```python
       NOTA = URGENCIAS + (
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
       No cambies `URGENCIAS`.
    2. Rojo: `uv run pytest -q tests/domain/test_guia.py`. Deben fallar las cuatro de `test_partes_fijas`.
    3. En `app/domain/guia.py`, Antes:
       ```python
       NOTA = (
           "Si hay riesgo para la vida o la integridad, acudir primero a urgencias, "
           "sin esperar el plazo del reclamo. "
           "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, "
           "24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. "
           "Sin riesgo vital, es priorizado si la persona afectada es menor de edad, gestante, "
           "adulta mayor, tiene alguna discapacidad o una enfermedad de alto costo."
       )
       ```
       Después: el bloque `NOTA = (...)` de la sección 9.3 de `plan.md`, tal cual (13 trozos de cadena; los dos primeros son los mismos de Antes).
  - Pruebas (existentes): `test_partes_fijas` (cuatro filas) → `g.nota == NOTA`; `test_nota_empieza_con_urgencias`, `test_sin_palabras_prohibidas` y `test_sin_enlaces_correos_ni_numeros_extra` siguen en verde en las 64 combinaciones; `tests/application/test_respuesta_chat.py` sigue en verde (usa `GUIA.nota`).
  - Comando: VERIFICAR.
  - Hecho cuando: VERIFICAR termina sin errores con 760 pruebas en verde y `uv run python -c "from app.domain.guia import NOTA; print('horas corridas' in NOTA, 'VIH' in NOTA)"` imprime `True True`.

- [x] **T7. Descripción de `riesgo_vital` para el modelo.** RF-26a de 007
  - Skills: `sdd`, `agente-chat`.
  - Archivos: `tests/application/test_herramientas_chat_args.py`, `app/application/herramientas_chat.py` (los dos, modificar).
  - Pasos:
    1. En `tests/application/test_herramientas_chat_args.py`, justo después de la función `test_esquema_guia_sin_motivo` (deja dos líneas en blanco antes y después), agrega:
       ```python
       def test_esquema_guia_descripciones():
           propiedades = _esquema("guia_reclamo")["function"]["parameters"]["properties"]
           descripciones = {dato: propiedades[dato]["description"] for dato in DATOS_SITUACION}
           assert descripciones == {
               "riesgo_vital": (
                   "La situación pone en riesgo inminente la vida o la integridad (incluye perder "
                   "un miembro u órgano o dolor extremo). En menores de edad cuentan siempre como "
                   "riesgo vital, entre otros, los trasplantados y quienes tienen enfermedades "
                   "cardiovasculares, cáncer, enfermedades huérfanas, enfermedades respiratorias "
                   "crónicas o VIH."
               ),
               "menor_de_edad": "La persona afectada es menor de edad.",
               "gestante": "La persona afectada está en embarazo.",
               "adulto_mayor": "La persona afectada es adulta mayor.",
               "discapacidad": "La persona afectada tiene alguna discapacidad.",
               "alto_costo": "La persona afectada tiene una enfermedad de alto costo.",
           }
       ```
    2. Rojo: `uv run pytest -q tests/application/test_herramientas_chat_args.py`. Debe fallar solo `test_esquema_guia_descripciones`.
    3. En `app/application/herramientas_chat.py`, dentro de `_DESCRIPCIONES_SITUACION`, Antes: `    "riesgo_vital": "La situación pone en riesgo la vida o la integridad.",`. Después: el bloque `"riesgo_vital": (...)` de la sección 9.3 de `plan.md`, tal cual, con 4 espacios de sangría en la clave y 8 en los trozos, y la coma final después del paréntesis de cierre. No cambies las otras cinco descripciones.
  - Pruebas: `test_esquema_guia_descripciones` (nueva): las seis descripciones del esquema de `guia_reclamo` → el diccionario literal de arriba.
  - Comando: VERIFICAR.
  - Hecho cuando: VERIFICAR termina sin errores con 761 pruebas en verde y `git diff --stat` de esta tarea solo muestra los dos archivos de "Archivos".

- [x] **T8. Documentos y skill al día.** Criterios de finalización de la spec (cambio del 4 de diciembre de 2026)
  - Skills: `sdd`, `reglas-de-datos`.
  - Archivos: `docs/proyecto/arquitectura.md`, `docs/proyecto/resumen.md`, `.claude/skills/reglas-de-datos/SKILL.md` (los tres, modificar).
  - Pasos (reemplazos exactos; cada "Antes" aparece una sola vez):
    1. `docs/proyecto/arquitectura.md`:
       1. Antes: `y de 8 horas para niños en riesgo vital (Circular Externa 2026151000000007-5 de 2026).` Después: `y de 8 horas para menores de edad en riesgo vital (Circular Externa 2026151000000007-5 de 2026). Son horas corridas, no hábiles, contadas desde la radicación del reclamo.`
       2. Antes: `| Riesgo para la vida y menor de edad | Vital | 8 horas |` Después: `| Riesgo inminente para la vida o la integridad y menor de edad | Vital | 8 horas |`
       3. Antes: `| Riesgo para la vida | Vital | 24 horas |` Después: `| Riesgo inminente para la vida o la integridad | Vital | 24 horas |`
       4. Antes: `La fila del nivel priorizado interpreta "poblaciones vulnerables"; Juan José y Gerson la revisan contra el texto de la circular antes de publicar.` Después: `Juan José revisó la tabla contra el texto de las dos circulares el 4 de diciembre de 2026 (spec 006, R-1 a R-5). La circular de 2023 no enumera las poblaciones vulnerables: las cinco condiciones de la fila del nivel priorizado son ejemplos, y también es priorizado el riesgo para la integridad que no es inminente. Para menores de edad, la circular de 2026 cuenta siempre como riesgo vital las cohortes de trasplantados, enfermedades cardiovasculares, cáncer, enfermedades huérfanas, respiratorias crónicas y VIH (lista no exhaustiva).`
       5. Antes (lleva comillas invertidas propias alrededor de GOOGLE_API_KEY y de POST /chat; cópialas): ``La spec 006 toma "riesgo vital" como riesgo para la vida o la integridad y deja las dudas R-1 a R-5 para esa revisión; mientras sigan abiertas, el back se despliega sin `GOOGLE_API_KEY` y `POST /chat` solo responde el respaldo (spec 007, condición C-1).`` Después: ``La spec 006 toma "riesgo vital" como riesgo inminente para la vida o la integridad. Hasta fusionar la spec 008, el back se despliega sin `GOOGLE_API_KEY` y `POST /chat` solo responde el respaldo (spec 007, condición C-2).``
    2. `docs/proyecto/resumen.md`: Antes: `y en 8 horas si se trata de un niño en riesgo vital ([Circular 2026151000000007-5](https://consultorsalud.com/riesgo-vital-ninos-reclamos-adolescentes/)).` Después: `y en 8 horas si se trata de un menor de edad en riesgo vital ([Circular Externa 2026151000000007-5](https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf)).`
    3. `.claude/skills/reglas-de-datos/SKILL.md`:
       1. Antes: `| Vital | 24 h (niño en riesgo vital: 8 h) | Riesgo para la vida o la integridad |` Después: `| Vital | 24 h (menor de edad en riesgo vital: 8 h) | Riesgo inminente para la vida o la integridad (perder un miembro u órgano, dolor extremo); en menores, también trasplantados, enfermedades cardiovasculares, cáncer, enfermedades huérfanas, respiratorias crónicas y VIH |`
       2. Antes: `| Priorizado | 48 h | Menores, gestantes, adultos mayores, discapacidad, alto costo |` Después: `| Priorizado | 48 h | Riesgo para la integridad no inminente; poblaciones vulnerables, por ejemplo menores, gestantes, adultos mayores, discapacidad, alto costo |`
       3. Antes: `Fuentes: Circular Externa 2023151000000010-5 y Circular 2026151000000007-5. La tabla está pendiente de revisión por Juan José y Gerson.` Después: `Fuentes: Circular Externa 2023151000000010-5 y Circular Externa 2026151000000007-5, revisadas por Juan José el 4 de diciembre de 2026 (spec 006, R-1 a R-5). Los plazos son horas corridas, no hábiles, contadas desde la radicación.`
  - Pruebas: ninguna nueva (solo documentación).
  - Comando: `git grep -n -i -e consultorsalud -e "pendiente de revisi" -e "niño" -- docs/proyecto/arquitectura.md docs/proyecto/resumen.md .claude/skills/reglas-de-datos/SKILL.md` y después VERIFICAR.
  - Hecho cuando: el `git grep` no imprime nada, VERIFICAR termina sin errores con 761 pruebas en verde y `git diff --stat` de esta tarea solo muestra los tres archivos de "Archivos".

- [x] **T9. Verificación final del cambio.** Todos los RF del cambio
  - Skills: `sdd`.
  - Archivos: ninguno se modifica. Si un comando falla, **para y repórtalo** con su salida; no corrijas nada.
  - Pasos (en este orden):
    1. `uv run pytest -q`: la última línea dice `761 passed` (o más) y ninguna `failed` ni `error`.
    2. `uv run ruff check .`: `All checks passed!`.
    3. `uv run ruff format --check .`: termina sin archivos por formatear.
    4. `git grep -n -i consultorsalud -- app tests docs .claude/skills`: no imprime nada.
    5. `uv run python scripts/exportar_openapi.py` y después `git diff --stat -- openapi.json`: no imprime nada (no se espera cambio). Si imprime algo, ejecuta `git checkout -- openapi.json` y repórtalo.
    6. `git status --short`: solo aparecen `app/domain/guia.py`, `app/application/herramientas_chat.py`, `tests/domain/test_guia.py`, `tests/application/test_respuesta_chat.py`, `tests/application/test_herramientas_chat_args.py`, `docs/proyecto/arquitectura.md`, `docs/proyecto/resumen.md`, `.claude/skills/reglas-de-datos/SKILL.md`, los archivos de `specs/` que ya venían cambiados y, si el orquestador ya los editó, `MEMORY.md` y `tareas/`. Cualquier otro archivo: repórtalo.
  - Pruebas: ninguna nueva.
  - Comando: los seis de "Pasos".
  - Hecho cuando: los seis pasos dan el resultado indicado. No hagas commit ni push.

---

## Segundo cambio del 4 de diciembre de 2026 (R-6, rápido deterioro; plan, sección 10)

Reglas de T10: las mismas de T5 a T9 (reemplazos exactos, "Antes" aparece una sola vez, pruebas primero, no cambiar valores esperados, sin commits ni push, no tocar `specs/`, `MEMORY.md`, `tareas/` ni `openapi.json`). Solo toca los seis archivos de "Archivos". No toques `app/application/cifras.py` ni `app/application/chat.py`.

- [x] **T10. Rápido deterioro en la nota, en la descripción de `riesgo_vital` y en los documentos.** RF-21, RF-24, RF-25; RF-26a de 007
  - Skills: `sdd`, `reglas-de-datos`, `agente-chat`.
  - Archivos (los seis, modificar): `tests/domain/test_guia.py`, `app/domain/guia.py`, `tests/application/test_herramientas_chat_args.py`, `app/application/herramientas_chat.py`, `.claude/skills/reglas-de-datos/SKILL.md`, `docs/proyecto/arquitectura.md`.
  - Pasos:
    0. Corre `uv run pytest -q | tail -1` y anota el número de pruebas que pasan (N). T10 no agrega ni quita pruebas.
    1. En `tests/domain/test_guia.py`, Antes (dentro de `NOTA = URGENCIAS + (`, dos trozos seguidos):
       ```python
           "desde que radicas el reclamo. "
           "Sin riesgo vital, es priorizado si hay un riesgo para la integridad que no es "
       ```
       Después:
       ```python
           "desde que radicas el reclamo. "
           "Hay riesgo vital si la vida o la integridad de la persona afectada están en "
           "riesgo inminente; esto incluye que pueda perder un miembro u órgano sin atención "
           "inmediata, que tenga dolor extremo o que, sin el servicio que necesita en poco "
           "tiempo, su salud pueda empeorar rápido y poner en riesgo su integridad o incluso "
           "su vida. "
           "Sin riesgo vital, es priorizado si hay un riesgo para la integridad que no es "
       ```
       No cambies `URGENCIAS` ni los demás trozos.
    2. En `tests/application/test_herramientas_chat_args.py`, dentro de `test_esquema_guia_descripciones`, Antes:
       ```python
               "riesgo_vital": (
                   "La situación pone en riesgo inminente la vida o la integridad (incluye perder "
                   "un miembro u órgano o dolor extremo). En menores de edad cuentan siempre como "
                   "riesgo vital, entre otros, los trasplantados y quienes tienen enfermedades "
                   "cardiovasculares, cáncer, enfermedades huérfanas, enfermedades respiratorias "
                   "crónicas o VIH."
               ),
       ```
       Después:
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
       No cambies las otras cinco descripciones.
    3. Rojo: `uv run pytest -q tests/domain/test_guia.py tests/application/test_herramientas_chat_args.py`. Deben fallar exactamente las cuatro de `test_partes_fijas` y `test_esquema_guia_descripciones` (5 fallos).
    4. En `app/domain/guia.py`, dentro de `NOTA = (`, Antes:
       ```python
           "desde que radicas el reclamo. "
           "Sin riesgo vital, es priorizado si hay un riesgo para la integridad que no es "
       ```
       Después: los mismos siete trozos del Después del paso 1, con la misma sangría de 4 espacios. El bloque completo debe quedar igual al `NOTA = (...)` de la sección 10.3 de `plan.md` (18 trozos de cadena).
    5. En `app/application/herramientas_chat.py`, dentro de `_DESCRIPCIONES_SITUACION`, Antes:
       ```python
           "riesgo_vital": (
               "La situación pone en riesgo inminente la vida o la integridad (incluye perder "
               "un miembro u órgano o dolor extremo). En menores de edad cuentan siempre como "
               "riesgo vital, entre otros, los trasplantados y quienes tienen enfermedades "
               "cardiovasculares, cáncer, enfermedades huérfanas, enfermedades respiratorias "
               "crónicas o VIH."
           ),
       ```
       Después: el bloque `"riesgo_vital": (...)` de la sección 10.3 de `plan.md`, tal cual (4 espacios de sangría en la clave, 8 en los trozos, coma final después del paréntesis de cierre). No cambies las otras cinco descripciones ni la descripción de la herramienta `guia_reclamo`.
    6. VERIFICAR. Debe terminar sin errores con N pruebas en verde.
    7. En `.claude/skills/reglas-de-datos/SKILL.md`, Antes: `(perder un miembro u órgano, dolor extremo);` Después: `(perder un miembro u órgano, dolor extremo o que, sin el servicio en poco tiempo, la salud pueda empeorar rápido);`
    8. En `docs/proyecto/arquitectura.md`, Antes: `La spec 006 toma "riesgo vital" como riesgo inminente para la vida o la integridad.` Después: `La spec 006 toma "riesgo vital" como riesgo inminente para la vida o la integridad: incluye perder un miembro u órgano sin atención inmediata, el dolor extremo y una condición de salud que, sin el servicio en poco tiempo, puede empeorar rápido (Circular Externa 2023151000000010-5, numeral 3.3).`
  - Pruebas (existentes, con los valores nuevos): `test_partes_fijas` (cuatro filas) → `g.nota == NOTA`; `test_esquema_guia_descripciones` → seis descripciones iguales al diccionario literal; `test_nota_empieza_con_urgencias`, `test_sin_palabras_prohibidas` y `test_sin_enlaces_correos_ni_numeros_extra` siguen en verde en las 64 combinaciones; `tests/application/test_respuesta_chat.py` y las pruebas de 008 siguen en verde.
  - Comandos (en este orden, después del paso 8):
    1. VERIFICAR.
    2. `uv run python -c "from app.domain.guia import NOTA; print('empeorar rápido' in NOTA, NOTA.count('Hay riesgo vital si'))"` → imprime `True 1`.
    3. `git grep -n -c "empeorar rápido" -- app tests docs/proyecto/arquitectura.md .claude/skills/reglas-de-datos/SKILL.md` → seis líneas, una por archivo y cada una terminada en `:1`: `app/domain/guia.py`, `app/application/herramientas_chat.py`, `tests/domain/test_guia.py`, `tests/application/test_herramientas_chat_args.py`, `docs/proyecto/arquitectura.md` y `.claude/skills/reglas-de-datos/SKILL.md`.
    4. `uv run python scripts/exportar_openapi.py` y después `git diff --stat -- openapi.json app/application/cifras.py app/application/chat.py`: no imprime nada. Si `openapi.json` cambió, ejecuta `git checkout -- openapi.json` y repórtalo.
    5. `git status --short`: solo los seis archivos de "Archivos" y los de `specs/` que ya venían cambiados (y `MEMORY.md` si el orquestador ya lo editó). Cualquier otro: repórtalo.
  - Hecho cuando: VERIFICAR termina sin errores con N pruebas en verde (las mismas del paso 0) y los comandos 2 a 5 dan el resultado indicado. No hagas commit ni push.

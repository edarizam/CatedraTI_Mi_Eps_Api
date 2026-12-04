# Tareas 006 — Guía de reclamo

Plan: `specs/006-guia-reclamo/plan.md`. El código de referencia está en la **sección 4 del plan**: cópialo tal cual. Haz una tarea por llamada y en orden. **Pruebas primero:** escribe las pruebas, córrelas y comprueba que fallan; luego escribe el código y al final corre VERIFICAR.

Verificación común al final de cada tarea (**VERIFICAR**):

```
uv run ruff format . && uv run ruff check --fix . && uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

Reglas fijas:
- No agregues dependencias (`uv add` está prohibido). Nunca leas `.env`.
- No crees `__init__.py` en `tests/` ni en sus subcarpetas, y no toques `app/domain/__init__.py`.
- No toques `data/`, `scripts/`, `specs/`, `app/http/`, `app/application/`, `app/infrastructure/` ni `openapi.json`.
- Textos de más de 100 caracteres (E501): en el código y en las pruebas, pártelos con concatenación implícita entre paréntesis. El texto resultante debe quedar **idéntico**, con los espacios del final de cada trozo.
- Las pruebas comparan contra **textos literales** copiados de esta lista, nunca contra las constantes de `app/domain/guia.py`.
- Si una prueba falla y el código es igual al del plan, **para y repórtalo**: no cambies los valores esperados.

Textos exactos que usan las pruebas (cópialos carácter por carácter):

- `T_VM` = `"El caso se aproxima a un reclamo de riesgo vital de un menor de edad: para ese nivel, el plazo de la EPS para resolverlo es de 8 horas."`
- `T_V` = `"El caso se aproxima a un reclamo de riesgo vital: para ese nivel, el plazo de la EPS para resolverlo es de 24 horas."`
- `T_P` = `"El caso se aproxima a un reclamo priorizado: para ese nivel, el plazo de la EPS para resolverlo es de 48 horas."`
- `T_S` = `"El caso se aproxima a un reclamo simple: para ese nivel, el plazo de la EPS para resolverlo es de 72 horas."`
- `URGENCIAS` = `"Si hay riesgo para la vida o la integridad, acudir primero a urgencias, sin esperar el plazo del reclamo. "` (termina en espacio)
- `NOTA` = `URGENCIAS + "Plazos según el riesgo: 72 horas si es simple, 48 horas si es priorizado, 24 horas si hay riesgo vital y 8 horas si hay riesgo vital de un menor de edad. Sin riesgo vital, es priorizado si la persona afectada es menor de edad, gestante, adulta mayor, tiene alguna discapacidad o una enfermedad de alto costo."`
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

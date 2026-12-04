# Datos: pasos 1 y 2 de la guía

## Paso 1: el dato

**Pregunta:** ¿Qué EPS acumulan más reclamos por cada 10.000 afiliados en Medellín y mejoraron o empeoraron entre el primer semestre de 2025 y el de 2026?

| Fuente | Uso | Licencia | Periodicidad | Corte |
| --- | --- | --- | --- | --- |
| [Supersalud, base de reclamos en salud](https://mapas.supersalud.gov.co/arcgisportal/apps/sites/#/datos-abiertos/search?groupIds=ac63f71077914a01859dc66f7bc1c082) | Reclamos (TXT por semestre) | CC BY 4.0 | Semestral | Junio de 2026 |
| [ADRES, BDUA contributivo](https://www.datos.gov.co/d/tq4m-hmg2) | Afiliados | CC BY-SA 4.0 | Mensual | Descarga del 1 de diciembre de 2026 |
| [ADRES, BDUA subsidiado](https://www.datos.gov.co/d/d7a5-cnra) | Afiliados | CC BY-SA 4.0 | Mensual | Descarga del 1 de diciembre de 2026 |

Descartados: PQRSD de MEData (son solicitudes a la Alcaldía, no reclamos a EPS), novedades de afiliados (no trae reclamos) y Clicsalud (corte de 2016). La consulta REST de Supersalud está bloqueada por su protección; se usan las descargas TXT.

## Paso 2: limpieza

Script reproducible: `scripts/limpiar.py` (Python 3, sin librerías externas). Se corre desde la raíz con los archivos de Supersalud fuera del repositorio:

```bash
python3 scripts/limpiar.py ../reclamos/Reclamos_2025_1.zip ../reclamos/Reclamos_2025_2.zip ../reclamos/Reclamos_2026_1.zip
```

### Reglas aprobadas

- Solo afectados residentes en Medellín (`afec_cod_mpio` = 05001).
- Solo régimen contributivo y subsidiado, para que coincidan con los afiliados.
- Solo las seis EPS que aparecen en BDUA con 1.000 afiliados o más; códigos de ambos regímenes unidos con una tabla de equivalencias en el script.
- Tasa = reclamos del periodo / afiliados × 10.000.
- Comparación: primer semestre de 2025 frente al primero de 2026; el segundo de 2025 es punto intermedio.
- No se publican conteos entre 1 y 4.
- Supresión complementaria: además de los de 1 a 4, se oculta la celda pequeña que permita deducir un conteo de 1 a 4 por resta del total del grupo (semestre y EPS, o motivo general); no agrega filas y los totales no cambian.

### Perfil (1 de diciembre)

| Medida | 2.º semestre 2025 | 1.er semestre 2026 |
| --- | --- | --- |
| Filas | 1.142.605 | 1.110.972 |
| Columnas | 38 | 38 |
| Filas mal formadas | 0 | 0 |
| Codificación | UTF-8, punto y coma | UTF-8, punto y coma |
| Edades fuera de 0 a 110 | 2 | 4 |

En total se leyeron 3.293.183 filas (enero 2025 a junio 2026).

### Diccionario de columnas que se usan

| Columna | Fuente | Significado |
| --- | --- | --- |
| `periodo`, `mes` | Reclamos | Año y mes |
| `afec_cod_mpio` | Reclamos | Municipio del afectado; 05001 es Medellín |
| `ent_cod_sns`, `ent_alias_sn` | Reclamos | Código y nombre corto de la entidad |
| `afec_regafiliacion` | Reclamos | Régimen de afiliación |
| `cod_motgen`, `motivo_general` | Reclamos | Motivo general (12 valores) |
| `cod_motesp`, `motivo_especifico` | Reclamos | Motivo específico (37 valores) |
| `clasificacion_de_riesgo` | Reclamos | Simple, priorizado o vital |
| `ent_id`, `ent_nombre` | Afiliados | Código y nombre de la EPS |
| `mnc_nombre` | Afiliados | Municipio |
| `cantidad` | Afiliados | Número de registros (texto en el subsidiado) |

La base trae por fila identificador, edad, género, educación, grupo étnico y diagnóstico: los originales nunca entran al repositorio.

### Archivos generados en `data/processed/`

| Archivo | Contenido |
| --- | --- |
| `eps_semestre.json` | semestre, eps_id, eps_nombre, reclamos, afiliados, tasa_10k |
| `eps_mes.json` | periodo (AAAA-MM), eps_id, reclamos, tasa_10k |
| `motivos.json` | semestre, eps_id, cod_motgen, motivo, reclamos |
| `motivos_especificos.json` | semestre, eps_id, cod_motgen, cod_motesp, motivo_especifico, reclamos |
| `riesgo.json` | semestre, eps_id, clasificacion, reclamos |
| `catalogo_motivos.json` | Motivos generales y específicos oficiales (todo el país) |
| `meta.json` | Territorio, rango de meses, filas leídas y fuentes |

Versión 2 (4 de diciembre de 2026): generada con el script ampliado, incluye `motivos_especificos.json`, `riesgo.json`, `catalogo_motivos.json` y `cod_motgen` en `motivos.json`.

## Resultado

Reclamos por cada 10.000 afiliados:

| EPS | Afiliados | 2025-S1 | 2025-S2 | 2026-S1 | Cambio 2025-S1 a 2026-S1 |
| --- | --- | --- | --- | --- | --- |
| Coosalud | 28.096 | 495,4 | 621,1 | 519,3 | +4,8 % |
| Nueva EPS | 241.341 | 687,4 | 693,8 | 488,5 | -28,9 % |
| Savia Salud | 493.017 | 297,6 | 377,9 | 440,9 | +48,1 % |
| Sanitas | 103.313 | 316,0 | 362,2 | 404,5 | +28,0 % |
| Salud Total | 343.465 | 347,0 | 368,2 | 344,4 | -0,7 % |
| EPS Sura | 1.683.162 | 222,2 | 264,5 | 246,0 | +10,7 % |
| Seis EPS juntas | 2.892.394 | 294,7 | — | 319,4 | +8,4 % |

## Límites de privacidad aceptados (4 de diciembre de 2026)

- La versión 1 de `data/processed/motivos.json` (1 de diciembre) quedó en el historial público sin supresión complementaria. El equipo acepta este riesgo y no reescribe el historial, porque son totales de una fuente abierta, sin datos por persona.
- La regla de no publicar conteos de 1 a 4 aplica a los conteos de reclamos. `data/raw/afiliados_medellin.json` son totales públicos de afiliados de ADRES y se conserva tal cual.

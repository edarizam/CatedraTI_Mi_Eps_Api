# Datos

| Carpeta | Contenido | ¿Va a GitHub? |
| --- | --- | --- |
| `processed/` | Totales por EPS, semestre, mes y motivo, listos para la API | Sí |
| `raw/afiliados_medellin.json` | Afiliados por EPS en Medellín (ADRES, descarga del 1 de diciembre de 2026) | Sí (son totales) |
| Archivos de Supersalud (`.zip`, `.txt`) | Una fila por reclamo, con datos de personas | **Nunca** |

## Versión actual: v2 (4 de diciembre de 2026)

Regenerada con la versión ampliada de `scripts/limpiar.py`. Incluye los siete archivos: `eps_semestre.json`, `eps_mes.json`, `motivos.json` (con `cod_motgen`), `motivos_especificos.json`, `riesgo.json`, `catalogo_motivos.json` y `meta.json`. Aplica supresión complementaria.

Notas de lectura:

- Algunas celdas pueden faltar: los conteos de 1 a 4 se publican como `null` y, por supresión complementaria, pueden faltar otras celdas.
- La suma de los motivos o de riesgo no siempre da el total de la EPS, por esa supresión.

La spec `003-acl-datos` usa esta versión.

## Cómo regenerar

1. Descarga los TXT/ZIP de reclamos de Supersalud (2025-1, 2025-2, 2026-1) a una carpeta **fuera** del repositorio, por ejemplo `../reclamos/`. Los nombres reales de los ZIP se pueden pasar como `../reclamos/*.zip`.
2. Desde la raíz del repositorio:

```bash
python3 scripts/perfilar.py ../reclamos/Reclamos_2026_1.zip   # opcional: revisar columnas y calidad
python3 scripts/limpiar.py ../reclamos/Reclamos_2025_1.zip ../reclamos/Reclamos_2025_2.zip ../reclamos/Reclamos_2026_1.zip
```

3. Revisa el resumen que imprime el script (filas, tasas) contra `docs/proyecto/datos.md` y haz commit de `data/processed/`.

Reglas de limpieza y diccionario: `docs/proyecto/datos.md`. Licencias: Supersalud CC BY 4.0, ADRES CC BY-SA 4.0.

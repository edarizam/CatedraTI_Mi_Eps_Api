# Datos

| Carpeta | Contenido | ¿Va a GitHub? |
| --- | --- | --- |
| `processed/` | Totales por EPS, semestre, mes y motivo, listos para la API | Sí |
| `raw/afiliados_medellin.json` | Afiliados por EPS en Medellín (ADRES, descarga del 1 de diciembre de 2026) | Sí (son totales) |
| Archivos de Supersalud (`.zip`, `.txt`) | Una fila por reclamo, con datos de personas | **Nunca** |

## Versión actual: v1 (1 de diciembre de 2026)

Incluye `eps_semestre.json`, `eps_mes.json`, `motivos.json` y `meta.json`, generados con la primera versión del script.

**Pendiente (Gerson):** correr la versión ampliada de `scripts/limpiar.py` para generar también `motivos_especificos.json`, `riesgo.json` y `catalogo_motivos.json`, y agregar `cod_motgen` a `motivos.json`. La spec `003-acl-datos` asume esa versión.

## Cómo regenerar

1. Descarga los TXT/ZIP de reclamos de Supersalud (2025-1, 2025-2, 2026-1) a una carpeta **fuera** del repositorio, por ejemplo `../reclamos/`.
2. Desde la raíz del repositorio:

```bash
python3 scripts/perfilar.py ../reclamos/Reclamos_2026_1.zip   # opcional: revisar columnas y calidad
python3 scripts/limpiar.py ../reclamos/Reclamos_2025_1.zip ../reclamos/Reclamos_2025_2.zip ../reclamos/Reclamos_2026_1.zip
```

3. Revisa el resumen que imprime el script (filas, tasas) contra `docs/proyecto/datos.md` y haz commit de `data/processed/`.

Reglas de limpieza y diccionario: `docs/proyecto/datos.md`. Licencias: Supersalud CC BY 4.0, ADRES CC BY-SA 4.0.

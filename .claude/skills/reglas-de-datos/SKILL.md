---
name: reglas-de-datos
description: Reglas de negocio y de datos de Mi EPS en cifras (tasas por 10.000, semestres, variación, supresión de conteos 1 a 4, EPS incluidas, formato es-CO, riesgo y plazos de Supersalud). Úsala al tocar el dominio, la ACL, el script de limpieza o cualquier cifra.
---

# Reglas de datos

Fuente completa: `docs/proyecto/datos.md` y la sección "Dominio" de `docs/proyecto/arquitectura.md`. Lee solo lo que la tarea necesite.

## Universo
- Medellín por residencia del afectado (`afec_cod_mpio = 05001`), régimen contributivo y subsidiado.
- Seis EPS con id fijo: `sura`, `savia`, `salud-total`, `nueva-eps`, `sanitas`, `coosalud`. EPM y regímenes especiales fuera.
- Periodo enero 2025 a junio 2026. Semestres `AAAA-S1` / `AAAA-S2`.

## Cálculos
- `tasa_10k = reclamos / afiliados * 10_000`, redondeo a 1 decimal **solo al formatear**.
- Variación contra el **mismo semestre del año anterior** (`2026-S1` vs `2025-S1`). Si no hay base, `variacion = None`.
- Tendencia: `estable` si |variación| ≤ 5 %; si no, `sube` o `baja`.
- Conteos de 1 a 4 → `None` (se muestra "menos de 5"). `None` ≠ 0: nunca sumar `None` como 0 sin decirlo.
- Afiliados: foto de noviembre de 2026 para los tres semestres (límite declarado).

## Formato es-CO
Decimales con coma, miles con punto: `440,9`, `2.892.394`, `+48,1 %` (espacio antes de `%`). Fechas `junio de 2026`.

## Riesgo y plazos (Supersalud)
| Riesgo | Plazo | Ejemplos |
| --- | --- | --- |
| Vital | 24 h (niño en riesgo vital: 8 h) | Riesgo para la vida o la integridad |
| Priorizado | 48 h | Menores, gestantes, adultos mayores, discapacidad, alto costo |
| Simple | 72 h | Lo demás |
Fuentes: Circular Externa 2023151000000010-5 y Circular 2026151000000007-5. La tabla está pendiente de revisión por Juan José y Gerson.

## Privacidad
Nunca datos por persona ni archivos originales en el repositorio; solo totales.

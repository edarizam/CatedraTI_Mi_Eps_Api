# Entrega final (paso 5 de la guía)

Se entregan la URL pública, el repositorio con su README, un video de 2 minutos y los nombres de los cinco integrantes.

## Lista de entrega

- [ ] La URL pública de Vercel funciona en celular y en escritorio
- [ ] El back responde en Render (`/api/v1/salud`)
- [ ] La app funciona con el back apagado y sin `localStorage`
- [ ] Los README tienen pregunta, fuentes, licencias, fecha de corte, cómo correrlo y cómo usamos la IA
- [ ] No hay llaves ni archivos `.env` en GitHub; hay `.env.example`
- [ ] No hay archivos originales de Supersalud en los repositorios
- [ ] Las pruebas pasan (`uv run pytest` en el back; verificación del front)
- [ ] Video de 2 minutos publicado y enlazado en los README
- [ ] Nombres de los cinco integrantes en los README

## Cómo nos califican

| Criterio | Peso | Cómo lo cubrimos |
| --- | --- | --- |
| Uso del dato | 25 % | Dos fuentes oficiales con licencia y fecha de corte; limpieza documentada y reproducible |
| Producto | 25 % | Panorama comparativo, ficha y chatbot con cifras verificables; diseño para celular y caché de Medellín |
| Hallazgo | 20 % | Savia Salud +48 %, con sus límites explicados |
| Calidad técnica | 15 % | API propia en FastAPI con capas, contrato OpenAPI, caché, errores estándar, llaves en variables de entorno, pruebas y respaldo |
| Video y README | 15 % | Guion de abajo y README completos |

## Guion del video (120 segundos)

| Tiempo | Bloque | Qué se muestra |
| --- | --- | --- |
| 0:00 a 0:15 | Problema | Si tu EPS te niega un servicio, ¿es solo tu caso o le pasa a muchos? |
| 0:15 a 0:35 | Dato | 3,3 millones de reclamos de Supersalud y los afiliados de ADRES, filtrados a Medellín, enero 2025 a junio 2026 |
| 0:35 a 1:30 | Demo | Panorama de Medellín, comparar Savia Salud con otras EPS y preguntarle al chatbot algo concreto ("¿qué hago si me niegan un medicamento?") |
| 1:30 a 1:50 | Hallazgo | La tasa de Savia Salud subió 48 % en un año; aclarar que se usan los afiliados de hoy |
| 1:50 a 2:00 | Cierre | URL, equipo y qué sigue en la versión 2 |

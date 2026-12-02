# Brief: Mi EPS en cifras

Cátedra Industria TI, Sede Medellín. Equipo: Andrés, Juan José, Gerson, Camila y José. **Aprobado** por el equipo el 1 de diciembre de 2026.

**1. Problema.** En Medellín, quien tiene un problema con su EPS no sabe si su caso es común, cómo se compara su EPS con las demás ni cómo reclamar y cuánto esperar.

**2. Usuario y decisión.** Una persona afiliada al régimen contributivo o subsidiado en Medellín, o quien cuida a un familiar. Decide si reclama, ante quién y cuándo escalar a Supersalud; también puede usar los datos para comparar EPS.

**3. Funcionalidades.**

1. **Panorama de Medellín:** al entrar se ven las cifras de toda la ciudad. Con una barra lateral (en celular, un panel inferior) se eligen una o varias de las seis EPS para compararlas: cifras clave, ranking, tendencia mensual y motivos. Sin selección, vuelve a Medellín. *Listo cuando* elegir o quitar una EPS toma un toque y se lee en el celular sin hacer zoom.
2. **Ficha de la EPS:** tendencia mensual, motivos generales y específicos más frecuentes y clasificación de riesgo. *Listo cuando* explica en una frase en qué se concentran los reclamos de esa EPS.
3. **Chatbot "Pregúntale a los datos" (Gemini):** responde preguntas como "¿qué EPS tiene más reclamos por medicamentos?" o "¿qué hago si me niegan un medicamento?". Gemini elige la herramienta; las cifras, plazos y pasos salen de funciones. *Listo cuando* responde bien las preguntas de prueba escritas por el equipo, cada cifra con su semestre.

**4. Pantallas y datos.**

| Pantalla | Ruta | Datos (endpoint) |
| --- | --- | --- |
| Panorama (inicio) | `/` | `GET /api/v1/panorama/medellin` (guardado en el navegador), `GET /api/v1/panorama/comparacion` |
| Ficha de la EPS | `/eps/[epsId]` | `GET /api/v1/eps/{epsId}` |
| Sobre el proyecto | `/sobre` | Contenido fijo (quiénes somos, objetivo, método) y `GET /api/v1/metadatos` |
| Chatbot (en todas las pantallas) | Botón inferior derecho, aviso discreto y "Mi reclamo" en el encabezado | `POST /api/v1/chat` |

**5. Hallazgo.** En Medellín, la tasa de reclamos de Savia Salud subió 48 % entre el primer semestre de 2025 y el de 2026 (de 297,6 a 440,9 por cada 10.000 afiliados).

**6. Versión 2.** Flujo guiado de reclamo dentro del chat (clasificación del caso, preguntas de opción múltiple y plan con fechas), afiliados por mes para corregir el denominador, más años y otros municipios del área metropolitana.

**Reglas que no se negocian.**

- El back entrega todo calculado y formateado; el front solo dibuja.
- Las cifras, los plazos y los pasos salen de funciones; Gemini solo elige herramientas y redacta.
- La app orienta: no da consejo médico ni asesoría legal.
- Los mensajes del chat no se guardan. Antes de enviarlos a Gemini se ocultan documentos, teléfonos y correos, y el chat avisa que el texto sale hacia Google.
- Sin inicio de sesión ni base de datos.

**Fuentes.** Supersalud (reclamos, CC BY 4.0) y ADRES en datos.gov.co (afiliados, CC BY-SA 4.0), enero de 2025 a junio de 2026. Detalle técnico en `docs/proyecto/arquitectura.md`; roles en `docs/proyecto/reparto.md`.

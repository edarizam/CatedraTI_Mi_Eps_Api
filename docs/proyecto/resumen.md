# Mi EPS en cifras — Resumen

Proyecto de la Cátedra Industria TI (UNAL, Sede Medellín): un MVP web con datos abiertos e IA, hecho por Andrés, Juan José, Gerson, Camila y José.

## En una frase

Una app web que muestra cómo les va a las EPS en reclamos en Medellín, deja comparar las que uno elija y tiene un chatbot que responde preguntas sobre esos datos y orienta para reclamar.

## Por qué importa

- Según la Defensoría del Pueblo, en 2025 hubo en Colombia 2.048.427 reclamos y 312.573 tutelas en salud ([Portafolio](https://www.portafolio.co/economia/gobierno/defensoria-del-pueblo-alerta-sobre-brechas-en-derechos-humanos-al-inicio-del-nuevo-gobierno-501042)).
- Con nuestros datos, las seis EPS principales acumularon 190.421 reclamos de residentes de Medellín entre julio de 2025 y junio de 2026.
- Supersalud ha dicho que algunas EPS reciben cerca del 75 % de sus quejas por los canales de la Superintendencia y solo el 25 % por los propios ([comunicado de 2024](https://ambitojuridico.com/sites/default/files/2024-02/COMUNICADO-EPSestanobligadas-2024.pdf)).
- Las EPS deben resolver en 72, 48 o 24 horas según el riesgo ([Circular Externa 2023151000000010-5](https://normograma.supersalud.gov.co/compilacion/docs/circular_supersalud_20231510000000105_2023.htm)), y en 8 horas si se trata de un menor de edad en riesgo vital ([Circular Externa 2026151000000007-5](https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/4_CIRCULARES/CIRCULARES%202026/Circular%20externa%202026151000000007-5%20de%202026.pdf)).

**Qué aportamos:** datos públicos que hoy están en archivos de millones de filas, convertidos en un panel que cualquiera entiende y en un chatbot que responde con cifras verificables y orienta sobre cómo reclamar.

## Pregunta

> ¿Qué EPS acumulan más reclamos por cada 10.000 afiliados en Medellín y mejoraron o empeoraron entre el primer semestre de 2025 y el de 2026?

## Hallazgo

En Medellín, la tasa de reclamos de Savia Salud subió 48 % entre el primer semestre de 2025 y el de 2026, de 297,6 a 440,9 por cada 10.000 afiliados. En las seis EPS juntas la tasa pasó de 294,7 a 319,4 (+8,4 %). Tabla completa en `datos.md`.

## Producto

1. **Panorama de Medellín:** al entrar se ve toda la ciudad; con una barra lateral se eligen EPS para compararlas.
2. **Ficha de cada EPS:** tendencia mensual, motivos más frecuentes y riesgo.
3. **Chatbot "Pregúntale a los datos" (Gemini):** responde preguntas sobre los datos y orienta para reclamar. Gemini elige la herramienta; las cifras, plazos y pasos salen de funciones.

Si sobra tiempo, el chatbot suma un flujo guiado para armar el reclamo paso a paso (versión 2).

**Arquitectura:** front en Next.js sobre Vercel (pnpm) y API propia en Python con FastAPI y LangChain sobre Render. El back entrega todo calculado; el front guarda en el navegador el panorama de Medellín. Sin base de datos ni inicio de sesión.

## Decisiones tomadas

- **Alcance:** Medellín, según el municipio de residencia del afectado (código 05001).
- **Periodo:** enero de 2025 a junio de 2026. No se va más atrás porque los afiliados son una foto actual y porque Supersalud cambió la clasificación de motivos en julio de 2023.
- **EPS:** las seis con 1.000 afiliados o más en Medellín (EPS Sura, Savia Salud, Salud Total, Nueva EPS, Sanitas y Coosalud). Solo reclamos de régimen contributivo y subsidiado; quedan fuera regímenes especiales, ARL, medicina prepagada, secretarías y el departamento médico de EPM.
- **Privacidad:** no se publican conteos entre 1 y 4, los archivos originales no salen del computador de quien los procesa y los mensajes del chat no se guardan.
- **Producto:** panorama, ficha y chatbot; el flujo guiado de reclamo queda para la versión 2.
- **Arquitectura:** Vercel con pnpm y Render con FastAPI y LangChain; Gemini con clave de Google AI Studio; sin Supabase, sin base de datos y sin inicio de sesión.
- **Forma de trabajo:** dos repositorios, SDD spec-anchored con EARS y agentes (orquestador, planificador, implementador, revisor).

## Límites que declaramos

- Los afiliados son una foto de noviembre de 2026 y se usan para los tres semestres. Si una EPS ganó o perdió afiliados, el cambio de su tasa se distorsiona.
- Los afiliados superan la población que proyecta el DANE para 2026 (2.897.271 frente a 2.526.795); las tasas sirven para comparar EPS, no como porcentaje de la población.
- Más reclamos puede reflejar peor servicio o más uso del canal de Supersalud.
- El chatbot orienta; no es asesoría legal ni médica, y su clasificación de riesgo es una aproximación.

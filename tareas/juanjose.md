# Juan José — chatbot con IA

## Antes de las specs

- [x] Crear la clave en Google AI Studio y probar Gemini con una herramienta de juguete en LangChain (fuera del repositorio o en una rama de prueba). Anotar en `MEMORY.md` el modelo elegido y su límite gratuito.
- [x] Revisar con Gerson la tabla de riesgo contra la Circular Externa 2023151000000010-5 y la 2026151000000007-5. (La revisión la hizo Juan José; quedó en la spec 006.)

## Specs

- [x] **007-chat-agente** · Depende de: 004, 005, 006
  `POST /api/v1/chat` con hasta 12 mensajes de ≤1.000 caracteres. Puerto `ModeloChat` en `application/`; adaptador LangChain `ChatGoogleGenerativeAI` con `bind_tools`. Herramientas que solo llaman servicios: `panorama_medellin`, `comparar_eps`, `ficha_eps`, `ranking`, `motivos`, `guia_reclamo`. Máximo 4 llamadas a herramientas y 20 s. Respuesta: `respuesta`, `fuentes`, `sugerencias`, `accion` opcional (abrir ficha o comparación), `generadoPor` (`ia` | `respaldo`). Sin clave o con error: respuesta de respaldo con preguntas sugeridas. Pruebas con un `ModeloChat` falso (sin llamar a Google).

- [x] **008-chat-guardas** · Depende de: 007
  Antes de enviar a Gemini: ocultar correos y secuencias de 6 o más dígitos. Después: toda cifra de la respuesta debe aparecer en los resultados de herramientas de ese turno; si no, se descarta y se usa respaldo. Nunca escribir mensajes en logs. slowapi 10/min por IP en `/chat` (429 `problem+json`). Prompt de sistema: orienta, no da consejo médico ni legal, siempre dice el semestre. Pruebas: cifra inventada → respaldo; correo oculto; logs sin mensajes; preguntas de `tests/preguntas_chat.md`.

- [ ] **010-flujo-guiado** (v2, opcional) · Depende de: 008
  Dentro del mismo chat: clasificar el relato en el catálogo de Supersalud, hasta 3 preguntas de opción múltiple de un banco fijo y plan con fechas con `guia_reclamo`. El estado viaja en cada turno, sin base de datos.

## Otras tareas

- [x] 5 preguntas de prueba en `tests/preguntas_chat.md`.

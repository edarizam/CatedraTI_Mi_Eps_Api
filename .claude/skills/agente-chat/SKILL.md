---
name: agente-chat
description: Cómo construir y probar el chatbot "Pregúntale a los datos" con LangChain y Gemini (herramientas, límites, guardas de cifras y privacidad, respaldo sin clave). Úsala en las specs 007, 008 y 010 o al tocar app/infrastructure/agente.
---

# Agente de chat

## Principio
Gemini **elige herramientas y redacta**. Toda cifra, plazo y paso sale de una herramienta, y cada herramienta solo llama un servicio de `application/` (no calcula).

## Estructura
- `app/application/puertos.py`: `ModeloChat` (Protocol) con `responder(mensajes, herramientas) -> ResultadoChat`.
- `app/application/servicios/chat.py`: limpia PII, llama al modelo, verifica cifras, arma `respuesta`, `fuentes`, `sugerencias`, `accion`, `generadoPor`.
- `app/infrastructure/agente/gemini.py`: `ChatGoogleGenerativeAI(model=settings.llm_model)` con `bind_tools`; bucle de herramientas con máximo 4 llamadas y 20 s en total.
- `app/infrastructure/agente/herramientas.py`: `panorama_medellin`, `comparar_eps`, `ficha_eps`, `ranking`, `motivos`, `guia_reclamo`. Docstrings cortas en español: el modelo las lee para elegir.
- `app/infrastructure/agente/prompt.py`: prompt de sistema corto (orienta, no da consejo médico ni legal, siempre nombra el semestre, responde en español sencillo, máximo ~120 palabras).

## Guardas
1. **Entrada:** ocultar correos y secuencias de 6+ dígitos antes de enviar (`[oculto]`).
2. **Cifras:** extraer números de la respuesta; cada uno debe aparecer en las salidas de herramientas del turno (comparando también su forma es-CO). Si alguno no aparece → descartar y usar respaldo.
3. **Logs:** nunca registrar mensajes; solo duración, herramientas usadas y `generadoPor`.
4. **Sin clave, error o tiempo agotado:** `generadoPor = "respaldo"`, texto fijo que lleva al panel y sugerencias.

## Pruebas (sin llamar a Google)
- `ModeloChatFalso` que devuelve llamadas a herramientas guionizadas y un texto final.
- Casos: cada herramienta devuelve lo mismo que su servicio; cifra inventada → respaldo; correo oculto; más de 4 herramientas → corta; logs sin el texto del usuario.
- Prueba manual opcional con clave real usando `tests/preguntas_chat.md` (marcada `@pytest.mark.gemini`, no corre en CI).

## Tokens y costos
Historial máximo 12 mensajes; resultados de herramientas compactos (sin series largas si no se pidieron).

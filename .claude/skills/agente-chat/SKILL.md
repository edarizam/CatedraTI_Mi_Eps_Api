---
name: agente-chat
description: Cómo construir y probar el chatbot "Pregúntale a los datos" con LangChain y Gemini (herramientas, límites, guardas de cifras y privacidad, respaldo sin clave). Úsala en las specs 007, 008 y 010 o al tocar el chat en app/application/ (chat.py, herramientas_chat.py, respuesta_chat.py, ocultar.py, cifras.py), app/http/limite.py o app/infrastructure/agente.
---

# Agente de chat

## Principio
Gemini **elige herramientas y redacta**. Toda cifra, plazo y paso sale de una herramienta, y cada herramienta solo llama un servicio de `application/` (no calcula).

## Estructura
- `app/application/puertos.py`: `ModeloChat` (Protocol) con `paso(conversacion) -> PasoModelo`: un solo paso del modelo.
- `app/application/chat.py`: `ServicioChat` (bucle de herramientas, máximo 4 llamadas y 20 s) e `INSTRUCCION_SISTEMA`; oculta datos antes del modelo y verifica cifras después.
- `app/application/herramientas_chat.py`: `panorama_medellin`, `comparar_eps`, `ficha_eps`, `ranking`, `motivos`, `guia_reclamo` y sus esquemas. Descripciones cortas en español: el modelo las lee para elegir.
- `app/application/respuesta_chat.py`: respaldo, fuentes, acción, sugerencias, y nota y aviso de la guía.
- `app/application/ocultar.py` y `app/application/cifras.py`: guardas puras (spec 008).
- `app/infrastructure/agente/gemini.py`: `ChatGoogleGenerativeAI` con `bind_tools`; solo traduce un paso.
- `app/http/limite.py`: 10 peticiones por minuto por IP en `/chat`; la IP sale de `X-Forwarded-For` según `PROXIES_CONFIANZA` (spec 008).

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

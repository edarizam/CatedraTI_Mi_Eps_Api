# Reparto del trabajo

Los roles trabajan en paralelo porque se comunican a través del contrato (`esquemas.py` → `openapi.json`). El detalle de cada persona, con sus specs numeradas, está en `tareas/<persona>.md` de cada repositorio.

| Persona | Repositorio | Rol |
| --- | --- | --- |
| Gerson | `CatedraTI_Mi_Eps_Api` | Datos y dominio: script de limpieza, reglas del dominio, ACL, guía de reclamo |
| Andrés | `CatedraTI_Mi_Eps_Api` | Back, API y coordinación: esqueleto, panorama, ficha, metadatos, Render, README y video |
| Juan José | `CatedraTI_Mi_Eps_Api` | Chatbot con IA: agente LangChain con Gemini, herramientas y guardas |
| Camila | `CatedraTI_Mi_Eps_Web` | Panorama, comparación y ficha |
| José | `CatedraTI_Mi_Eps_Web` | Cliente de API, caché, chat, "Sobre el proyecto" y despliegue en Vercel |

Camila y José hacen juntos el prototipo y la base del front. La división entre ellos se puede ajustar.

## Tareas compartidas

- Escribir 5 preguntas de prueba para el chatbot, con la respuesta esperada (todos). Van a `CatedraTI_Mi_Eps_Api/tests/preguntas_chat.md`.
- Revisar pull requests contra `BRIEF.md` y la constitución (al menos una persona distinta al autor).
- Probar en celular, con el back apagado y sin `localStorage` (Camila y José, con apoyo de todos).

## Apoyo a Gerson

Gerson no tiene suscripción a Claude. Su rol tiene las tareas más definidas. Puede usar `AGENTS.md` con otro agente (OpenCode, Gemini CLI) y Andrés es su pareja de revisión; cualquiera puede correr tareas por él sobre su rama.

## Orden de trabajo

1. **Base:** Gerson regenera los datos; Andrés publica `/salud` en Render (spec 001); Juan José prueba Gemini con una herramienta; Camila y José hacen el prototipo y la base del front.
2. **Construcción:** cada quien sus specs, en orden de dependencias.
3. **Integración:** el front apunta al back en Render y se prueba el chat con las preguntas de prueba.
4. **Entrega:** paso 5 de la guía (URL pública, README y video).

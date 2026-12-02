# Constitución — Mi EPS en cifras

Principios innegociables para los dos repositorios (`CatedraTI_Mi_Eps_Api` y `CatedraTI_Mi_Eps_Web`). Toda spec, plan, tarea, implementación y revisión debe cumplirlos. Si algo los contradice, se para y se pregunta al equipo.

1. **La spec manda (spec-anchored).** Nada se implementa sin una spec aprobada en `specs/NNN-nombre/`. Un cambio va primero a la spec, después al plan y las tareas, y al final al código. La spec se mantiene viva: si el comportamiento cambia, la spec cambia en el mismo pull request.
2. **Requisitos verificables en EARS.** Cada requisito funcional usa CUANDO, SI… ENTONCES, MIENTRAS o EL SISTEMA, describe un solo comportamiento y se puede comprobar con una prueba o con Chrome DevTools.
3. **El back entrega todo listo.** Cifras, porcentajes, textos formateados y frases resumen se calculan en el back. El front solo dibuja, navega y guarda en caché.
4. **Las cifras salen de funciones, nunca del modelo.** Gemini solo elige herramientas y redacta. Toda cifra que llega al usuario viene del dominio, lleva su semestre y se verifica antes de responder.
5. **Privacidad (Ley 1581 de 2012).** Solo datos agregados. Los conteos entre 1 y 4 no se publican. Los mensajes del chat no se guardan ni se escriben en logs. Los archivos originales de Supersalud nunca entran a un repositorio.
6. **El contrato es la frontera.** `esquemas.py` (back) → `openapi.json` → `api-types.ts` (front). Cambiarlo requiere acuerdo de Andrés y del front, y el mismo pull request regenera los dos artefactos.
7. **Diseño simple con responsabilidades claras.** Cada módulo hace una cosa. Los servicios dependen de interfaces (puertos) para los datos y para el modelo de IA, y las reciben inyectadas. Nada de arquitectura hexagonal completa ni capas vacías: si una abstracción no se usa dos veces o no se prueba, sobra.
8. **Las pruebas son la puerta.** La lógica del back se prueba con pytest; el front se verifica con Chrome DevTools (375 px y escritorio) y con pruebas donde haya lógica. No se marca una tarea ni se abre un pull request con pruebas en rojo.
9. **Secretos fuera del código.** Las llaves viven en variables de entorno. Ningún agente lee, imprime ni sube un archivo `.env`.
10. **Idioma.** Interfaz, documentación, specs y nombres del negocio en español (`panorama`, `reclamos`, `eps`), sin tildes en identificadores. Términos técnicos establecidos se quedan en inglés (`router`, `client`, `hook`).
11. **Economía de tokens.** Specs pequeñas (máximo 10 tareas), contexto por rutas y no por contenido, una spec por sesión de trabajo.

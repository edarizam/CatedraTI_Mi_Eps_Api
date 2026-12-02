---
name: sdd
description: Úsala siempre que trabajes con Spec-Driven Development en este repositorio, es decir con docs/constitution.md o cualquier archivo dentro de specs/. Sirve para redactar, aclarar o cambiar specs, planes y tareas, y para implementar o validar tareas de una spec.
---

# Spec-Driven Development (SDD) en Mi EPS en cifras

Modalidad **spec-anchored**: la spec vive mientras viva el código.

## Flujo

Spec → Aclaración → Plan → Tareas → Implementación → Validación → (Cambio: vuelve a la spec)

| Fase | Quién | Archivo | Puerta |
| --- | --- | --- | --- |
| Spec | planificador | `specs/NNN-nombre/spec.md` | La persona aprueba |
| Aclaración | revisor detecta, la persona decide | `spec.md` actualizada | Sin `[NECESITA ACLARACIÓN]` abiertas |
| Plan y tareas | planificador | `plan.md`, `tasks.md` | La persona aprueba |
| Implementación | implementador, una tarea por llamada | código y pruebas | Pruebas en verde |
| Validación | revisor | informe con veredicto | `VEREDICTO: APROBADO` |

- Solo hay **dos puertas humanas**: aprobar la spec y aprobar el plan con sus tareas. Todo lo demás puede correr solo.
- Si falta una decisión, no se supone: se pregunta.
- El número de spec de cada tarea está fijado en `tareas/<persona>.md`. No inventes números.
- Al cerrar una spec: estado `implementada` en `spec.md`, casilla marcada en `tareas/<persona>.md` y `MEMORY.md` actualizado.

## Modos

- **Guiado** (por defecto): el orquestador para en las dos puertas y entre fases cuenta en una línea qué sigue.
- **Autónomo**: tras aprobar el plan, implementa todas las tareas en orden, valida y corrige hasta 2 vueltas sin preguntar. Solo para si una prueba no pasa después de 2 intentos, si una tarea es imposible tal como está escrita o si hace falta una decisión del equipo.

## Preguntas a la persona

Siempre de opción múltiple (herramienta de preguntas), máximo 4 por ronda:

- Cada pregunta trae 2 a 4 opciones; la primera es la recomendada y termina en "(Recomendado)".
- La última pregunta de cada ronda ofrece "Aceptar todas las recomendadas".
- La persona siempre puede escribir otra respuesta.
- Nada de interrogatorios: solo lo que cambia el comportamiento o el diseño.

## Plantilla de spec (`spec.md`)

```
# Spec NNN — <Nombre>
Estado: borrador | aprobada | implementada
Responsable: <persona> · Repositorio: <CatedraTI_Mi_Eps_Api | CatedraTI_Mi_Eps_Web> · Depende de: <specs o ninguna>

## Contexto y objetivo
## Usuarios
## Historias de usuario
- HU-1. Como <rol>, quiero <acción> para <beneficio>.
## Definiciones (solo si hay términos ambiguos)
## Requisitos funcionales (EARS)
## Requisitos no funcionales
## Casos límite
## Fuera de alcance
## Criterios de finalización
## Dudas abiertas
- [NECESITA ACLARACIÓN] <duda>
```

La spec dice el QUÉ y el POR QUÉ. Las rutas de la API y los campos del contrato sí pueden aparecer, porque son comportamiento observable; el stack, los archivos y las clases no.

## Requisitos en EARS (en español)

- `RF-n: CUANDO <evento>, EL SISTEMA <respuesta verificable>.`
- `RF-n: SI <condición no deseada>, ENTONCES EL SISTEMA <respuesta>.`
- `RF-n: MIENTRAS <estado>, EL SISTEMA <respuesta>.`
- `RF-n: EL SISTEMA <comportamiento permanente>.`

Prohibido "rápido", "bonito", "intuitivo" o "robusto" sin un criterio medible.

## Plantilla de plan (`plan.md`)

1. **Resumen** en 3 líneas.
2. **Archivos**: tabla con archivo, si se crea o modifica, su única responsabilidad y los RF que cubre.
3. **Interfaces**: firmas exactas de funciones, clases, puertos y modelos, con tipos.
4. **Algoritmo** en pseudocódigo para la lógica que no sea obvia.
5. **Decisiones**: cada una con la alternativa descartada y por qué.
6. **Pruebas**: casos concretos (entrada → salida esperada) por RF, y qué se verifica con Chrome DevTools.
7. **Riesgos** y cómo se notan.

## Plantilla de tareas (`tasks.md`)

```
- [ ] **Tn. <Descripción>.** RF-x, RF-y
  - Archivos: <rutas exactas>
  - Pasos: <lista concreta; firmas y nombres exactos>
  - Pruebas: <casos con entrada y salida esperada>
  - Comando: <comando exacto para verificar>
  - Hecho cuando: <comprobación verificable>
```

Las tareas las ejecuta un modelo pequeño: deben poder hacerse **sin decidir nada**. Máximo 10 tareas por spec y unos 20 a 30 minutos cada una; si salen más, se propone dividir la spec.

## Implementación

Una tarea por llamada: pruebas primero (en rojo), luego el código, pruebas en verde, marcar la casilla y parar.

## Ahorro de tokens

- Pasar rutas, no contenidos. Cada subagente lee solo lo que su fase necesita.
- `docs/proyecto/` se consulta por secciones, nunca completo.
- Una spec por sesión; al terminarla, `/clear`.
- El revisor valida una vez al final, no después de cada tarea.

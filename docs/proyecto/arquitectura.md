# Arquitectura y contrato front-back

Actualizado el 2 de diciembre de 2026. Es la misma pestaña "Arquitectura" del documento, adaptada a dos repositorios: `CatedraTI_Mi_Eps_Api` (back) y `CatedraTI_Mi_Eps_Web` (front).

## Despliegue

| Parte | Tecnología | Dónde |
| --- | --- | --- |
| Front (`CatedraTI_Mi_Eps_Web`) | Next.js, TypeScript, Tailwind; dependencias con pnpm | Vercel |
| Back (`CatedraTI_Mi_Eps_Api`) | Python 3.12, FastAPI, Pydantic, LangChain con Gemini; dependencias con uv | Render (plan gratuito) |
| Datos | JSON en `data/processed/`, dentro del repositorio | Se empaquetan con el back |
| Base de datos | Ninguna | No se guarda nada del usuario |

## Principio: el back entrega todo listo

Cada pantalla recibe su información ya calculada y con los textos formateados (`"440,9"`, `"+48,1 %"`). El front no filtra, no cruza ni calcula: solo dibuja y guarda en caché.

## El contrato

La fuente de verdad son los modelos Pydantic de `app/http/esquemas.py` en el repositorio del back:

1. En el back, `uv run python scripts/exportar_openapi.py` escribe `openapi.json` en la raíz (va al repositorio).
2. En el front, `pnpm gen:api` descarga ese archivo desde la rama `main` del back (o lo lee de una ruta local con `OPENAPI_PATH`) y genera `src/lib/api-types.ts` con openapi-typescript.
3. El front solo usa esos tipos a través de `src/lib/api-client.ts`.

Un cambio en `esquemas.py` incluye el `openapi.json` y los tipos regenerados, y lo aprueban Andrés y el front. Convenciones: rutas en `/api/v1`, JSON en camelCase, respuestas `{ data, meta }`, errores `application/problem+json` (RFC 9457).

## Manejo de los datos

Los archivos de Supersalud (1,7 GB) **no se suben a ningún lado**:

1. Quien actualiza los datos descarga los TXT de Supersalud a su computador, fuera del repositorio.
2. `python3 scripts/limpiar.py ../reclamos/*.zip` filtra Medellín, une códigos de EPS, calcula tasas, suprime conteos de 1 a 4 y descarga los afiliados de datos.gov.co.
3. El script escribe en `data/processed/` solo totales. Esos archivos van a GitHub.
4. Render despliega el back con esa carpeta; al arrancar, el back la valida y la carga en memoria.
5. Cuando Supersalud publique un semestre nuevo, se repiten los pasos 1 a 3 y se hace commit.

| Archivo | Contenido |
| --- | --- |
| `eps_semestre.json` | Reclamos, afiliados y tasa por EPS y semestre |
| `eps_mes.json` | Reclamos y tasa por EPS y mes |
| `motivos.json` | Reclamos por EPS, semestre y motivo general (con código oficial) |
| `motivos_especificos.json` | Reclamos por EPS, semestre y motivo específico (con código oficial) |
| `riesgo.json` | Reclamos por EPS, semestre y clasificación de riesgo |
| `catalogo_motivos.json` | Motivos generales y específicos oficiales, armados con todas las filas del país |
| `meta.json` | Territorio, rango de meses, filas leídas y fuentes |

## Estructura del repositorio

**Back (`CatedraTI_Mi_Eps_Api`, Render):**

```
app/domain/                 Entidades y reglas puras: Semestre, Eps, IndicadorEps, conteos, metadatos, tasas, variación, resúmenes, riesgo y guía de reclamo (guia.py)
app/application/            Puerto RepositorioDatos y errores de consulta (puertos.py); ServicioPanorama (panorama.py, modelos_panorama.py); ServicioFicha (ficha.py); armar_metadatos (metadatos.py); ServicioChat (chat.py), herramientas del chat (herramientas_chat.py), respuesta y respaldo (respuesta_chat.py) y puerto ModeloChat (puertos.py)
app/infrastructure/datos/   ACL: data/processed -> dominio
app/infrastructure/agente/  Adaptador de ModeloChat con LangChain y Gemini (gemini.py); las herramientas viven en application/
app/http/                   esquemas.py (contrato), rutas, errores y middlewares
app/config.py  app/main.py
tests/  scripts/exportar_openapi.py  scripts/limpiar.py  scripts/perfilar.py
data/processed/  data/raw/afiliados_medellin.json
openapi.json  pyproject.toml  uv.lock  .env.example
specs/  tareas/  docs/  BRIEF.md  AGENTS.md  CLAUDE.md  MEMORY.md
```

**Front (`CatedraTI_Mi_Eps_Web`, Vercel):**

```
src/app/                    Rutas: /, /eps/[epsId], /sobre
src/components/             Componentes de UI
src/lib/api-types.ts        Generado; no se edita a mano
src/lib/api-client.ts       Único lugar que hace fetch
src/lib/cache-medellin.ts   Copia de Medellín en el navegador
src/lib/respaldo/           Copia de Medellín incluida en el build
specs/  tareas/  docs/  BRIEF.md  AGENTS.md  CLAUDE.md  MEMORY.md  .mcp.json
```

Reglas de dependencias: `domain` no importa nada de otras capas; `application` solo importa `domain` y sus puertos; las rutas y las herramientas del agente llaman servicios y no calculan cifras; el front solo usa `api-types.ts` mediante `api-client`.

**Render:** raíz del repositorio del back, región Virginia (US East), rama `main` con auto-deploy on commit, build `uv sync --frozen --no-dev`, inicio `uv run --no-sync uvicorn app.main:app --host 0.0.0.0 --port $PORT`; `data/processed` va dentro del repositorio. **Vercel:** raíz del repositorio del front, `"packageManager": "pnpm@<versión>"` en `package.json` e instalación con `pnpm install`. Ambos por verificar en el primer despliegue.

## Dominio

| Entidad o regla | Contenido |
| --- | --- |
| `Eps` | id, nombre, afiliados; solo EPS con 1.000 afiliados o más |
| `Semestre` | "2026-S1"; sabe cuál es el del año anterior |
| `IndicadorEps` | EPS, semestre y reclamos; null significa conteo entre 1 y 4 |
| `MesEps` | EPS, periodo (mes) y reclamos |
| `Motivo` y `MotivoEspecifico` | Código oficial, etiqueta corta y texto oficial |
| `ConteoMotivo` y `ConteoMotivoEspecifico` | Motivo (general o específico) con sus reclamos |
| `ConteoRiesgo` | Clasificación de riesgo (simple, priorizado, vital) con sus reclamos |
| `Metadatos` y `Fuente` | Territorio, rango de meses, filas leídas y fuentes |
| `Variacion` | Estable entre -5 % y +5 % |
| `resumen_medellin(...)` y `resumen_comparacion(...)` | Frases del panorama con plantillas fijas |
| `clasificar_riesgo(situacion)` | Nivel, plazo y fuentes; tabla abajo |
| `guia_reclamo(motivo, situacion)` | Nivel, plazo, pasos, canales, soportes, nota, aviso y fuentes; `motivo` puede ser `null`. Reglas y textos en `specs/006-guia-reclamo/spec.md` |

### Riesgo y plazos (para la guía de reclamo)

Supersalud fija plazos de 72, 48 y 24 horas para reclamos simples, priorizados y vitales (Circular Externa 2023151000000010-5 de 2023), y de 8 horas para menores de edad en riesgo vital (Circular Externa 2026151000000007-5 de 2026). Son horas corridas, no hábiles, contadas desde la radicación del reclamo. La app aproxima el nivel con preguntas directas; la clasificación final la hace la EPS o Supersalud.

| Situación | Nivel | Plazo |
| --- | --- | --- |
| Riesgo inminente para la vida o la integridad y menor de edad | Vital | 8 horas |
| Riesgo inminente para la vida o la integridad | Vital | 24 horas |
| Menor de edad, gestante, adulto mayor, discapacidad o enfermedad de alto costo | Priorizado | 48 horas |
| Ninguna de las anteriores | Simple | 72 horas |

Juan José revisó la tabla contra el texto de las dos circulares el 4 de diciembre de 2026 (spec 006, R-1 a R-5). La circular de 2023 no enumera las poblaciones vulnerables: las cinco condiciones de la fila del nivel priorizado son ejemplos, y también es priorizado el riesgo para la integridad que no es inminente. Para menores de edad, la circular de 2026 cuenta siempre como riesgo vital las cohortes de trasplantados, enfermedades cardiovasculares, cáncer, enfermedades huérfanas, respiratorias crónicas y VIH (lista no exhaustiva).

La spec 006 toma "riesgo vital" como riesgo inminente para la vida o la integridad: incluye perder un miembro u órgano sin atención inmediata, el dolor extremo y una condición de salud que, sin el servicio en poco tiempo, puede empeorar rápido (Circular Externa 2023151000000010-5, numeral 3.3). Hasta fusionar la spec 008, el back se despliega sin `GOOGLE_API_KEY` y `POST /chat` solo responde el respaldo (spec 007, condición C-2).

## ACL (capa anticorrupción)

Fuera de la ACL nadie conoce las columnas de Supersalud o ADRES.

1. **Fuera de línea (****scripts/limpiar.py****):** de columnas como `afec_cod_mpio`, `ent_alias_sn`, `cod_motesp` o `clasificacion_de_riesgo` al formato de `data/processed/`.
2. **En el back (****app/infrastructure/datos/****):**
   - `errores.py`: `ErrorDatos`, el error de carga (archivo, fila, campo, sin valores).
   - `esquemas.py`: modelos Pydantic de las filas de cada uno de los siete archivos.
   - `lectura.py`: `leer_archivos` lee los archivos una sola vez, al arrancar.
   - `validacion.py` y `coherencia.py`: valores por fila, claves repetidas y cruces entre archivos.
   - `catalogo.py`: etiquetas cortas por código (`cod_motgen`, `ETIQUETAS_GENERALES`) y `Otro motivo`.
   - `repositorio_json.py`: `RepositorioJson` implementa el puerto `RepositorioDatos` en memoria y entrega objetos del dominio.
3. **Puerto (****app/application/puertos.py****):** `RepositorioDatos` (Protocol) con `semestres`, `eps`, `indicadores`, `meses`, `motivos`, `motivos_especificos`, `riesgo` y `metadatos`. Lanza `EpsDesconocida` o `SemestreNoDisponible`.

La unión de motivos con su etiqueta es por código, no por texto: el código de `motivos.json` (`cod_motgen`) busca la etiqueta en `catalogo.py`, y cada texto oficial corresponde a un solo código en `catalogo_motivos.json`.

| Código (`cod_motgen`) | Etiqueta del motivo general | Texto oficial de Supersalud |
| --- | --- | --- |
| 102 | Negación de servicios o medicamentos | NEGACIÓN DE TECNOLOGÍAS EN SALUD Y OTROS ELEMENTOS COMPLEMENTARIOS… |
| 101 | Demora en servicios o entregas | FALTA DE OPORTUNIDAD EN LA PRESTACIÓN DE TECNOLOGÍAS EN SALUD… |
| 103 | Demora en autorizaciones | FALTA DE OPORTUNIDAD EN LA AUTORIZACIÓN DE TECNOLOGÍAS EN SALUD… |
| 201 | Demora en la atención médica | INSATISFACCIÓN RELACIONADA CON LA ATENCIÓN EN SALUD POR FALTA DE OPORTUNIDAD |
| 404 | Trámites administrativos | INSATISFACCIÓN RELACIONADA CON TRÁMITES ADMINISTRATIVOS |
| 405 | Pago de incapacidades y licencias | PROBLEMAS EN EL RECONOCIMIENTO Y/O PAGO DE PRESTACIONES ECONÓMICAS |
| 202 | Trato del personal de salud | INSATISFACCIÓN RELACIONADA CON LA ATENCIÓN DEL PERSONAL EN SALUD |
| 403 | Trato del personal administrativo | INSATISFACCIÓN RELACIONADA CON LA ATENCIÓN DEL PERSONAL ADMINISTRATIVO |
| 401 | Información recibida | INSATISFACCIÓN CON LA COMUNICACIÓN O INFORMACIÓN ENTREGADA POR PARTE DEL PERSONAL ADMINISTRATIVO |
| 402 | Líneas de atención | DIFICULTAD EN LA COMUNICACIÓN CON LAS LÍNEAS Y/O CANALES DE ATENCIÓN |
| 301 | Instalaciones | INSATISFACCIÓN RELACIONADA CON CONDICIONES INSUFICIENTES O INADECUADAS DEL RECURSO FÍSICO |
| 302 | Logística | INSATISFACCIÓN RELACIONADA CON PROCESOS LOGÍSTICOS QUE AFECTAN LA CALIDAD EN SALUD |

Un código no reconocido (`cod_motgen` fuera de la tabla o `cod_motesp` fuera de `catalogo_motivos.json`) se etiqueta "Otro motivo", conserva el texto oficial y deja un aviso en el log por archivo y código.

**Supresión:** un conteo de 1 a 4 se guarda como `null` y la fila se conserva (RF-15). Una celda ausente, es decir una combinación sin fila en el archivo, no aparece en la respuesta: no es 0 ni `null` (RF-35), porque la supresión complementaria puede haber ocultado un conteo de 5 o más.

## Endpoints

URL base en producción: `https://<servicio>.onrender.com/api/v1`. Existen `GET /salud`, el panorama, la ficha, los metadatos y `POST /chat` (spec 007, con las guardas de la spec 008).

| Método y ruta | Servicio | Respuesta | Errores | Caché |
| --- | --- | --- | --- | --- |
| `GET /salud` | (ninguno) | `SaludDto`: estado, versión de datos | 500 | `no-store` |
| `GET /panorama/medellin?semestre=` | `ServicioPanorama.medellin` | `RespuestaPanorama` | 400, 404 | `public, max-age=3600` |
| `GET /panorama/comparacion?eps=savia,sura&semestre=` | `ServicioPanorama.comparar` | `RespuestaPanorama` (misma forma) | 400, 404 | `public, max-age=600` |
| `GET /eps/{epsId}?semestre=` | `ServicioFicha.obtener` | `RespuestaFicha` | 400, 404 | `public, max-age=600` |
| `GET /metadatos` | `armar_metadatos` | `RespuestaMetadatos` | 500 | `public, max-age=3600` |
| `POST /chat` | `ServicioChat.responder` | `ChatResponse` | 400, 429, 500 | `no-store` |

- `semestre` es opcional (por defecto el último); la comparación es contra el mismo semestre del año anterior.
- `eps` acepta de 1 a 6 identificadores; vacío o desconocido responde 400.
- Ficha y metadatos: forma completa y reglas en `specs/005-ficha-y-metadatos/spec.md`; la ficha responde 404 si la EPS no existe.
- Middlewares: CORS solo para `CORS_ORIGIN`, GZip, límite de 10 mensajes por minuto por IP en `/chat` (spec 008: middleware propio con el almacén en memoria de `limits`; la IP sale de `X-Forwarded-For` según `PROXIES_CONFIANZA`, por defecto la última entrada) y manejadores que convierten toda excepción en `ProblemaDto`. FastAPI responde 422 a la validación; el manejador lo convierte en 400 con `errores[]`.

### Respuesta del panorama

Medellín y la comparación devuelven la misma forma, para que el front use los mismos componentes:

| Campo | Contenido |
| --- | --- |
| `alcance` | `medellin` o `comparacion`, y las EPS elegidas |
| `titulo` y `resumen` | "Todo Medellín" o "Comparación de 2 EPS", y una frase hecha con plantillas |
| `semestre`, `semestreBase` | Semestre pedido y su año anterior (`semestreBase` es `null` si no hay) |
| `semestresDisponibles` | Objetos `{codigo, etiqueta}` del más reciente al más antiguo |
| `indicadores` | Una por serie: tasa (`valor`, `texto`), reclamos y afiliados con sus textos, y variación |
| `ranking` | Las seis EPS por tasa (empate por nombre), posición (`null` sin tasa), variación y `elegida` |
| `series` | Todos los meses de los datos, con etiqueta (`ene 2025`) y semestre |
| `motivos` | Hasta 5 por serie, porcentaje sobre el total del semestre y `nota` |
| `riesgo` | Solo clasificaciones publicadas, porcentaje sobre el total y `nota` |
| `meta` | `datosHasta` (versión de los datos, usada por la caché del navegador) y `unidad` |

Forma completa y reglas: `specs/004-panorama/spec.md`. Errores: 400 con `errores[]` (`query.eps`, `query.semestre`) y 404 si el semestre no está disponible.

Para el front:
- `porcentajeTexto` puede ser `"0,0 %"` aunque `reclamos` sea mayor que 0 (el porcentaje redondeado da 0). `"sin dato"` aparece solo cuando `porcentaje` es `null`.
- Hay celdas ausentes: una combinación sin fila en los datos no aparece en la respuesta, ni como 0 ni como `null`. En riesgo, una clasificación con reclamos `null` sí aparece, con `reclamosTexto` `"menos de 5"` y `porcentajeTexto` `"sin dato"`.
- `nota` (en `motivos` y `riesgo`) es `null` o el texto que se muestra bajo la serie.
- La unidad va solo en `meta.unidad`; no se repite en cada indicador.

Ejemplo recortado de `GET /api/v1/panorama/comparacion?eps=savia`:

```json
{
  "data": {
    "alcance": { "tipo": "comparacion", "eps": ["savia"] },
    "titulo": "Comparación de 1 EPS",
    "resumen": "Savia Salud está 38 % por encima del total de Medellín.",
    "semestre": "2026-S1", "semestreBase": "2025-S1",
    "indicadores": [
      { "serieId": "medellin", "etiqueta": "Medellín", "valor": 319.4, "texto": "319,4",
        "variacion": { "porcentaje": 8.4, "texto": "+8,4 %", "tendencia": "sube" } },
      { "serieId": "savia", "etiqueta": "Savia Salud", "valor": 440.9, "texto": "440,9",
        "variacion": { "porcentaje": 48.1, "texto": "+48,1 %", "tendencia": "sube" } }
    ]
  },
  "meta": { "datosHasta": "2026-06", "unidad": "reclamos por cada 10.000 afiliados" }
}
```

## Chatbot "Pregúntale a los datos"

Es la función con IA (spec 007; forma completa y reglas en `specs/007-chat-agente/spec.md`). Un solo chat, sin pestañas, abierto desde el botón inferior derecho, el aviso discreto o "Mi reclamo" en el encabezado. Al abrirse dice qué sabe hacer y ofrece preguntas de ejemplo.

**Cómo funciona:** un agente de LangChain con `ChatGoogleGenerativeAI` (Gemini) y `bind_tools`. Gemini decide qué herramienta llamar; las herramientas llaman a los servicios del dominio y devuelven cifras ya calculadas. Máximo 4 llamadas a herramientas por pregunta y 20 segundos por respuesta. El bucle vive en `ServicioChat` (application); el adaptador de Gemini solo da un paso.

| Herramienta | Qué devuelve |
| --- | --- |
| `panorama_medellin(semestre)` | Cifras generales de la ciudad |
| `comparar_eps(eps, semestre)` | Tasas, cambios y motivos de varias EPS |
| `ficha_eps(eps, semestre)` | Detalle de una EPS |
| `ranking(semestre)` | Orden de las EPS por tasa |
| `motivos(eps, semestre)` | En qué se concentran los reclamos |
| `guia_reclamo(situacion)` | Nivel de riesgo, plazo, pasos, soportes, nota y aviso; sin motivo (llama `guia_reclamo(None, situacion)`) |

**Contrato:** `POST /chat` recibe los últimos mensajes (máximo 12, cada uno de hasta 1.000 caracteres) y, si hay, las EPS elegidas en el panel. Devuelve:

- `respuesta`: texto corto.
- `fuentes`: herramientas y semestres usados, para mostrarlos debajo de la respuesta.
- `sugerencias`: hasta 3 preguntas para seguir.
- `accion` (opcional): por ejemplo, seleccionar Savia y Sura en el panel.
- `generadoPor`: `ia` o `respaldo`.

El back no guarda la conversación: el front la envía en cada mensaje.

**Reglas del agente:**

- Solo responde sobre reclamos a EPS en Medellín y cómo reclamar; lo demás lo declina con amabilidad.
- Toda cifra sale de una herramienta y lleva su semestre. Si la respuesta trae un número que no vino de una herramienta, el back la descarta y responde con un mensaje de respaldo (spec 008).
- No da consejo médico ni asesoría legal. Si alguien menciona riesgo para la vida, primero indica acudir a urgencias.
- Antes de enviar el texto a Gemini se ocultan correos y secuencias de 6 o más dígitos (spec 008). Los mensajes no se guardan ni se escriben en logs, y la ventana avisa que el texto se envía a Google.
- Sin clave, con error o con tiempo agotado, responde con un mensaje que lleva al panel y ofrece las preguntas de ejemplo.

## Caché en el navegador y arranque

El plan gratuito de Render apaga el back tras 15 minutos sin tráfico y la primera petición puede tardar cerca de un minuto.

1. Al abrir, el front muestra de inmediato el panorama de Medellín guardado en el navegador (`localStorage`, clave `mieps:medellin`, con su `datosHasta`). En la primera visita usa la copia incluida en el build.
2. Llama a `GET /salud`. Si la versión de datos cambió, pide `/panorama/medellin` y reemplaza la copia guardada.
3. Si el back tarda, muestra un aviso discreto de "conectando" con contador; las comparaciones y el chat se habilitan cuando el back responde.
4. Sin ninguna EPS elegida, el panel vuelve a la copia de Medellín sin llamar al back.
5. El acceso a `localStorage` va dentro de `try/catch`: si el navegador no deja guardar, la app sigue funcionando sin la copia.

## Variables de entorno

| Variable | Dónde | Uso |
| --- | --- | --- |
| `GOOGLE_API_KEY` | Render | Clave de Google AI Studio; nunca en el front |
| `LLM_MODEL` | Render | Modelo de Gemini |
| `CORS_ORIGIN` | Render | URL de Vercel |
| `DATOS_DIR` | Render | Ruta de `data/processed` (por defecto `data/processed`) |
| `PROXIES_CONFIANZA` | Render (opcional) | Cuántos proxies hay delante de la API para leer la IP en `X-Forwarded-For` (por defecto 1; 0 la ignora) |
| `NEXT_PUBLIC_API_URL` | Vercel | URL base del back |

## Pruebas mínimas

- Dominio: variación, tendencia, orden, supresión, plantillas del resumen, `clasificar_riesgo` y `guia_reclamo`.
- ACL: la suma mensual coincide con el semestre y todo motivo tiene etiqueta.
- HTTP: 200, 400, 404, 429, forma `problem+json`, misma forma en los dos panoramas y `openapi.json` al día.
- Chat: cada herramienta devuelve lo mismo que el servicio; sin clave responde `respaldo`; una respuesta con cifras inventadas se descarta; los mensajes no aparecen en logs. Las preguntas de prueba escritas por el equipo, con su respuesta esperada, sirven de prueba de regresión.
- Front: la app funciona con el back apagado y sin `localStorage`.

## Versión 2: flujo guiado de reclamo

Si sobra tiempo, dentro del mismo chat: Gemini clasifica el relato en el catálogo de Supersalud, elige hasta 3 preguntas de opción múltiple de un banco escrito por el equipo, y `guia_reclamo` arma el plan con fechas. El estado viaja en cada turno, sin base de datos.


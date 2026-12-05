---
name: api-fastapi
description: Convenciones de la API de Mi EPS en cifras con FastAPI y Pydantic (rutas, esquemas camelCase, errores problem+json, capas y pruebas). Úsala al planear o implementar cualquier endpoint, esquema o middleware del back.
---

# API con FastAPI — convenciones del proyecto

## Capas y dependencias
- `app/http/rutas/*.py` reciben la petición, llaman **un** servicio y devuelven el esquema. No calculan ni leen archivos.
- `app/application/servicios/*.py` arman la respuesta usando el dominio y los puertos. Reciben los puertos por constructor (inversión de dependencias).
- `app/application/puertos.py`: `RepositorioDatos` y `ModeloChat` como `typing.Protocol`.
- `app/main.py` es el único lugar que crea adaptadores y los inyecta (con `Depends` y funciones `obtener_*` en `app/http/dependencias.py`). En pruebas se reemplazan con `app.dependency_overrides`.

## Esquemas (`app/http/esquemas.py`)
- Pydantic v2. Base común:

```python
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

def _alias(nombre: str) -> str:
    return to_camel(nombre).replace("10K", "10k")

class Esquema(BaseModel):
    model_config = ConfigDict(alias_generator=_alias, populate_by_name=True, frozen=True)
```

- Respuestas siempre `{data, meta}` con `Respuesta[T]` genérico; `meta.datosHasta` en todas.
- Rutas con `response_model_by_alias=True` (por defecto) y parámetros de ruta en camelCase (`{epsId}`).

## Errores
- `application/problem+json` (RFC 9457): `type`, `title`, `status`, `detail`, `instance`.
- `RequestValidationError` (422) se convierte en 400. 404 para EPS desconocida en ruta; 400 para `eps` vacío o desconocido en query. 429 del límite de /chat (app/http/limite.py, con limits) también como problema.
- Nunca incluir trazas ni texto del usuario en `detail`.

## Middlewares
CORS solo a `CORS_ORIGIN`, GZip (`minimum_size=1000`), límite propio con limits solo en `/chat` (app/http/limite.py). `Cache-Control: public, max-age=3600` en `/panorama/medellin`.

## Pruebas
- `TestClient` de FastAPI, un archivo por router en `tests/http/`.
- Servicios con un `RepositorioDatos` falso en memoria (`tests/fakes.py`).
- Una prueba compara `app.openapi()` con `openapi.json` para que el contrato esté al día.

## Contrato
Cualquier cambio en `esquemas.py` → `uv run python scripts/exportar_openapi.py` → commit de `openapi.json` → avisar al front en el pull request.

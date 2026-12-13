# FlyRank Widget Platform

Backend en Python para una plataforma de formularios insertables que capturan leads.
**Estado: etapas 1 y 2 implementadas. El capstone completo todavía está en construcción.**

Esta carpeta se creó sin inicializar Git por pedido del usuario. Cuando se convierta
en repositorio, debe ser independiente del resto de los ejercicios.

## Qué funciona

- FastAPI, SQLAlchemy 2, PostgreSQL 16 y migraciones con Alembic.
- Login con contraseña hasheada con Argon2id y tokens JWT de duración limitada.
- CRUD de widgets, validación de configuración y listado paginado.
- Aislamiento por cliente en cada operación privada; el cliente no elige su `tenant_id`.
- Dos clientes de ejemplo con usuarios y widgets, mediante un seed repetible.
- Esquemas de persistencia para leads y trabajos futuros, con claves foráneas compuestas.
- Pruebas de integración sobre PostgreSQL, incluidas migraciones y accesos entre clientes.

El endpoint público de captura, CORS, antispam, rate limiting, proveedores de ubicación,
worker, script insertable y estadísticas corresponden a las próximas etapas. Las tablas
`submissions` y `jobs` son la base de persistencia; su existencia no significa que esos
flujos ya estén implementados.

## Ejecutar con Docker

Requisitos: Docker con Compose y Python 3 para generar la configuración local.
Los comandos se ejecutan desde esta carpeta.

```bash
# Primera vez: genera credenciales aleatorias; nunca sobrescribe un .env existente.
python3 scripts/init_env.py

# Arranca PostgreSQL, aplica migraciones y levanta la API.
docker compose up --build -d api

# Carga los dos clientes de ejemplo. Se puede repetir sin duplicarlos.
docker compose exec api python -m app.seed
```

Si `.env` ya existe, empezá directamente por `docker compose up`.
Si cambiás credenciales de PostgreSQL después de crear el volumen, también tenés que
actualizarlas dentro de PostgreSQL: editar `.env` no modifica usuarios existentes.

- Documentación interactiva: <http://localhost:8000/docs>
- OpenAPI: <http://localhost:8000/openapi.json>
- Estado y conexión a la base: <http://localhost:8000/health>
- PostgreSQL para herramientas locales: `localhost:55432`.

Los puertos se pueden cambiar con `API_PORT` y `POSTGRES_PORT` en `.env`.
Si usás Python fuera de Docker, ajustá también `DATABASE_URL` cuando cambies el puerto.

```bash
docker compose logs api migrate
docker compose stop
docker compose up -d api
```

Los datos sobreviven a reinicios en el volumen `postgres_data`. No hace falta borrar
el volumen para desarrollar ni para ejecutar pruebas.

## Probar el login y el CRUD

El seed crea `admin.a@example.com` y `admin.b@example.com`. Sus contraseñas se generan
en `.env`, en `DEMO_PASSWORD_A` y `DEMO_PASSWORD_B`. No están fijadas en el código.

En `/docs`:

1. Ejecutá `POST /api/auth/login` con `email` y `password` en JSON.
2. Copiá `access_token` y usalo en el botón **Authorize** como token Bearer.
3. Probá `GET /api/auth/me` y `GET /api/widgets`.
4. Creá un widget con el ejemplo siguiente.
5. Autenticate como el segundo cliente e intentá consultar el ID del primero: responde `404`.

```json
{
  "kind": "contact",
  "title": "Solicitá información",
  "description": "Dejanos tus datos",
  "button_text": "Enviar consulta",
  "fields": [
    {"name": "name", "label": "Nombre", "type": "text", "max_length": 100},
    {"name": "email", "label": "Email", "type": "email"},
    {"name": "message", "label": "Mensaje", "type": "textarea", "max_length": 2000}
  ],
  "display_options": {"placement": "inline", "theme": "light"},
  "is_active": true
}
```

También hay una comprobación automática contra la API en ejecución:

```bash
docker compose exec api python scripts/smoke.py
```

El script no imprime contraseñas ni tokens; elimina su widget temporal al terminar.

## API disponible

| Método | Ruta | Resultado |
|---|---|---|
| GET | `/health` | `200` con conexión a DB; `503` si no está disponible. |
| POST | `/api/auth/login` | `200` con JWT; `401` para credenciales inválidas. |
| GET | `/api/auth/me` | Usuario y cliente autenticados. |
| POST | `/api/widgets` | `201` con widget y cabecera `Location`. |
| GET | `/api/widgets?limit=20&offset=0` | Lista del cliente; máximo 100 por página. |
| GET | `/api/widgets/{id}` | Widget propio; `404` si no existe o pertenece a otro. |
| PATCH | `/api/widgets/{id}` | Actualiza propiedades enviadas; rechaza `null` y cuerpo vacío. |
| DELETE | `/api/widgets/{id}` | `204`; `409` si ya tiene leads. Se puede desactivar con PATCH. |

Todas las rutas `/api/widgets` y `/api/auth/me` requieren `Authorization: Bearer <token>`.
Configuraciones inválidas devuelven `422` en JSON. Se rechazan propiedades desconocidas,
campos duplicados, tipos no admitidos y valores fuera de los límites. En PATCH,
`fields` y `display_options` se reemplazan como unidades completas.

Los errores no devuelven el cuerpo original de la solicitud ni las contraseñas.

## Arquitectura

```text
Cliente administrador
        |
        v
FastAPI: rutas + esquemas Pydantic + autenticación
        |
        v
Servicios: reglas de negocio + transacciones
        |
        v
Repositorios: consultas con filtro tenant_id
        |
        v
SQLAlchemy / PostgreSQL 16 <--- Alembic
        |
        +-- tenants / users / widgets
        +-- submissions / jobs: base para etapas siguientes
```

`tenant_id` proviene del usuario cargado de la base al validar el JWT. No se confía en
un tenant enviado en el cuerpo o en un identificador público. Un UUID público es un
identificador, no una credencial. No hay rutas públicas que expongan datos privados.

## Pruebas y calidad

```bash
docker compose --profile test run --build --rm test
docker compose exec api ruff check .
docker compose exec api ruff format --check .
docker compose exec api alembic check
```

Las pruebas usan `db_test`, una base separada y temporal. Aplican las migraciones,
comprueban downgrade y upgrade y verifican que no hay diferencias con los modelos.
Cada caso utiliza una transacción que se revierte. No se usa SQLite como sustituto.
La suite rechaza bases cuyo nombre no termina en `_test`.

## Desarrollo con Python local

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m pip install --no-deps -e .
python3 scripts/init_env.py  # Solo si todavía no existe .env.
docker compose up -d db
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed
.venv/bin/uvicorn app.main:app --reload
```

`requirements.lock` y `requirements-dev.lock` fijan las versiones usadas en la
verificación. `pyproject.toml` declara las dependencias directas y sus rangos.

## Documentos y siguientes pasos

- [Diseño de una página](docs/DESIGN.md).
- [Plan completo y estado de cada etapa](docs/PLAN.md).
- [Evidencias verificadas y requisitos pendientes](EVIDENCE.md).
- [Registro de trabajo asistido por IA](BUILDLOG.md).
- [Manifiesto del proyecto](capstone.yaml).

## Limitaciones actuales

Es un entorno local de desarrollo. Todavía no incluye alta pública de clientes,
recuperación de contraseña, refresh tokens, revocación individual de tokens, límites
de tráfico o tamaño de cuerpo, interfaz administrativa ni los endpoints públicos del
capstone. Un usuario desactivado pierde acceso incluso si conserva un JWT vigente.

Las notificaciones necesitarán un worker persistente, reintentos y alerta; no se
considerarán implementadas con tareas en memoria. La restricción de idempotencia ya
existe en la base, pero el protocolo HTTP y la comparación del contenido se implementan
en la etapa 3.

## Referencias técnicas

- [Autenticación JWT y hashing en FastAPI](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/).
- [Migraciones con Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html).
- [Cliente de pruebas de Starlette](https://www.starlette.io/testclient/) con HTTPX2.


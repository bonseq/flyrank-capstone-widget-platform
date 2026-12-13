# Diseño: plataforma de widgets y captura de leads

## Problema y alcance

Un cliente configura un formulario, pega un script en su sitio y recibe leads en una
plataforma que aísla sus datos de los de otros clientes. La primera entrega comprende
el entorno, la persistencia, la autenticación y el CRUD privado de widgets.

No objetivo explícito: construir un editor visual de formularios. Tampoco se requiere
hosting, dominio ni CDN real. Un único formulario configurable prueba el patrón.

## Arquitectura y límites

HTTP y validación en `app/api` y `app/schemas.py`; reglas y transacciones en
`app/services`; consultas en `app/repositories`; persistencia en `app/models.py`.
PostgreSQL es la fuente de verdad y Alembic controla su esquema. El worker futuro
leerá trabajos persistidos de la misma base, en un proceso independiente.

El JWT contiene el ID del usuario y tiene firma, emisor, audiencia y vencimiento.
La API carga al usuario activo y obtiene su tenant de PostgreSQL en cada solicitud.
Todos los accesos privados a widgets filtran por ID y tenant. Un recurso ajeno produce
la misma respuesta `404` que uno inexistente.

## Modelo de datos

```text
Tenant 1 ---- N User
Tenant 1 ---- N Widget 1 ---- N Submission 1 ---- N Job
```

- Tenant: UUID, nombre y slug único.
- User: UUID, tenant, email normalizado único global, hash Argon2id y estado activo.
- Widget: UUID privado, UUID público, tenant, tipo signup/contact, título, descripción,
  botón, definición JSONB de campos, opciones de presentación y estado activo.
- Submission: UUID, tenant, widget, datos JSONB, geo opcional, clave de idempotencia,
  hash de solicitud y fecha. La clave es única por widget cuando está presente.
- Job: UUID, tenant, submission, tipo, estado, intentos, máximo de intentos,
  próxima ejecución, bloqueo y último error saneado. Un trabajo por envío y tipo.

Claves foráneas compuestas impiden asociar una submission a un widget de otro tenant,
o un job a una submission ajena. Índices soportan listados por tenant/widget/fecha y
la selección futura de trabajos por estado/fecha. Borrar un widget con leads se
rechaza; se desactiva para conservar el historial.

## Contratos de las tres rutas de interacción

1. Administración, implementada: login JSON, `GET /api/auth/me` y CRUD en
   `/api/widgets`. Bearer obligatorio; `201/200/204`, `401`, `404`, `409` y `422`.
2. Entrega, planificada: snippet privado, JS público versionado y configuración
   pública mínima por `public_id`; caché larga para JS y corta para configuración.
3. Captura, planificada: `POST /public/widgets/{public_id}/submissions`; valida
   configuración, tamaño y origen, filtra spam y tráfico, intenta geo A/B, guarda lead
   y job atómicamente y devuelve `2xx`. Reintentos con la misma clave y contenido
   reutilizan el resultado; contenido distinto con igual clave devuelve conflicto.

Flujo final: `snippet -> configuración -> renderizado -> envío -> controles -> geo
-> persistencia -> respuesta`; el worker procesa la notificación fuera de la solicitud.
Si geo falla, se guarda sin ubicación. Si la notificación falla, se reintenta sin perder
el lead. Estos comportamientos todavía no forman parte de la entrega de etapa 2.

## Verificación y exclusiones de esta entrega

Pruebas con PostgreSQL real: autenticación, CRUD, ataques entre tenants, validación,
integridad referencial, seed repetible y migraciones reversibles. La suite usa una base
exclusiva de pruebas. Pendientes: CORS, captura, protección de tráfico, geo, worker,
script y dashboard. No se publicará ni se inicializará Git en esta entrega.


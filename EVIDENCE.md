# Evidencias - etapas 1 y 2

Verificación local: 2026-12-13. Python 3.12, PostgreSQL 16 y Docker Compose.
Los bloques siguientes corresponden a comandos ejecutados; no son resultados esperados.
Se omiten logs de construcción y arranque que no aportan a la comprobación.

## Ejecución completa de la suite

```text
$ docker compose --profile test run --rm test
...............................................                          [100%]
47 passed in 6.10s
```

La imagen se construyó previamente con `docker compose build api`. Para reproducir
desde el código fuente con reconstrucción: `docker compose --profile test run --build --rm test`.

La fixture de sesión ejecuta upgrade, downgrade a base, upgrade y comprobación de
consistencia de Alembic sobre `widget_platform_test`. Cada prueba revierte sus datos.

## Prueba contra la API en ejecución

```text
$ docker compose exec -T api python scripts/smoke.py
health=200; sin token=401; login A/B=200; crear=201; consultar/editar=200
acceso cruzado GET/PATCH/DELETE=404; eliminar=204; eliminado=404
Smoke de etapa 2: OK
```

El smoke autentica dos clientes distintos, crea y modifica un widget, intenta
operaciones desde el cliente ajeno y elimina únicamente su widget temporal.
No imprime credenciales ni tokens.

## Migraciones y calidad

```text
$ docker compose exec -T api alembic check
No new upgrade operations detected.

$ docker compose exec -T api ruff check .
All checks passed!

$ docker compose exec -T api ruff format --check .
31 files already formatted
```

La migración inicial `0001` crea las cinco tablas, claves foráneas, índices y
restricciones. El esquema no se crea automáticamente con `metadata.create_all`.

## Seed repetible y datos persistidos

Se ejecutó dos veces consecutivas:

```text
$ docker compose exec -T api python -m app.seed
Seed completo: dos clientes, dos usuarios y widgets de ejemplo.
Usuarios: admin.a@example.com y admin.b@example.com
Contraseñas: DEMO_PASSWORD_A y DEMO_PASSWORD_B en tu .env local.
```

Consulta posterior a las dos ejecuciones y al smoke:

```text
$ docker compose exec -T db psql -U widget_app -d widget_platform -c 'SELECT (SELECT count(*) FROM tenants) AS tenants, (SELECT count(*) FROM users) AS users, (SELECT count(*) FROM widgets) AS widgets;'
 tenants | users | widgets
---------+-------+---------
       2 |     2 |       2
(1 row)
```

`test_new_session_reads_saved_widget` verifica lectura desde otra sesión ORM.
`test_seed_is_repeatable_and_passwords_are_hashed` comprueba cantidades, hash Argon2id
y que repetir el seed no restablece la contraseña existente.

## Correspondencia con los requisitos del capstone

| Requisito | Estado y evidencia |
|---|---|
| CRUD autenticado; rechazo sin autenticación | Implementado: `test_private_endpoints_require_authentication`, `test_widget_crud_persists_and_deletes` y smoke. |
| Aislamiento entre clientes de widgets y submissions | Widgets implementado: `test_tenant_cannot_read_update_delete_or_list_foreign_widget`. Submissions: integridad de DB verificada por `test_database_rejects_submission_assigned_to_wrong_tenant`; consultas privadas pendientes de etapa 6. |
| Generar snippet por widget | Pendiente: etapa 5. |
| Configuración pública mínima con caché | Pendiente: etapa 5. |
| Bundle JavaScript versionado | Pendiente: etapa 5. |
| Renderizar widget en otro origen | Pendiente: etapa 5. |
| Captura con CORS y preflight | Pendiente: etapa 3. |
| Validación de captura y cuerpos demasiado grandes | Pendiente: etapa 3. La configuración privada ya se valida en `test_invalid_widget_configuration_is_rejected` y `test_invalid_patch_is_rejected_without_changes`. |
| Captura válida vinculada al widget y tenant | Tabla y FK compuesta implementadas; recepción HTTP pendiente de etapa 3. |
| Rate limiting con 429 | Pendiente: etapa 3. |
| Técnica antispam demostrable | Pendiente: etapa 3. |
| Geo: A falla y B responde | Pendiente: etapa 4. |
| Geo: ambos fallan y se guarda igual | Pendiente: etapa 4. |
| Email/webhook fallido no impide guardar | Pendiente: etapa 4. Solo existe el esquema de jobs. |
| README, arquitectura, ejecución y archivos requeridos | Presentes para el alcance actual; documentación del flujo público pendiente de sus implementaciones. |

## Requisitos compartidos

| Requisito | Estado y evidencia |
|---|---|
| Arquitectura por capas | Implementada: rutas/esquemas, servicios, repositorios y modelos separados. |
| Validación en la frontera | Implementada para administración: pruebas de configuración, PATCH y login; errores 422 JSON sin eco del password. Captura pendiente. |
| Trabajo en segundo plano con reintentos y alerta | Pendiente: etapa 4. La tabla `jobs` no constituye un worker implementado. |
| Persistencia, migraciones, índices y tenants | Implementados; pruebas de migraciones, integridad referencial y aislamiento. |
| Idempotencia | Restricción por widget probada en `test_database_enforces_widget_scoped_idempotency`; protocolo HTTP y hash de contenido pendientes de etapa 3. |
| Secretos fuera del código | `.env` generado, ignorado y excluido de la imagen; `.env.example` con marcadores seguros; contraseñas almacenadas como hashes. |
| Costes de IA atribuidos si el producto usa IA | No aplica: el producto no llama a modelos de IA. Uso de asistencia documentado en BUILDLOG. |

Las seis pruebas de aceptación del capstone completo siguen pendientes porque
dependen de la captura pública y de las etapas posteriores. No se presenta esta
entrega parcial como el capstone terminado.


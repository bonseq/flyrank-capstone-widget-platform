# Registro de construcción y uso de IA

## 2026-12-13 - Etapas 1 y 2

Solicitud: construir con Python hasta persistencia, autenticación y CRUD aislado,
en una carpeta nueva. El usuario inicializará el repositorio después. La planificación
anterior se adaptó de Node.js a FastAPI por preferencia del usuario.

La IA (Codex) redactó el diseño y el plan, implementó el backend, preparó Docker,
generó y revisó la migración con Alembic y escribió pruebas de integración. También
preparó los archivos de entrega y las instrucciones para reproducir el entorno.
No se delegó trabajo a otros agentes. No hay llamadas a modelos de IA dentro del
producto; el requisito de atribución de costes de inferencia no aplica por ahora.

Decisiones que el autor debe poder explicar:

- Cargar el tenant desde el usuario autenticado, sin aceptarlo del cuerpo del widget.
- Usar filtros de tenant y claves foráneas compuestas como defensas complementarias.
- Responder 404 para recursos ajenos sin revelar su existencia.
- Usar Argon2id para contraseñas y JWT con firma, vencimiento, emisor y audiencia.
- Mantener leads al impedir la eliminación de widgets que ya los referencian.
- Usar PostgreSQL real en pruebas y verificar migraciones reversibles.
- Separar la estructura persistente de jobs de su futura ejecución por un worker.

Incidentes y correcciones:

- El corte de luz dejó un entorno virtual incompleto. Se recreó y se reinstalaron las
  dependencias; no se consideró un comando sin salida como prueba de instalación.
- El entorno restringido bloqueó inicialmente la conexión local a PostgreSQL. Las
  verificaciones se ejecutaron con acceso autorizado a Docker y a la base del proyecto.
- Ruff detectó problemas de formato e imports en el primer borrador y la migración
  autogenerada. Se aplicó formato y se volvió a comprobar.
- La primera ejecución pasó 47 pruebas, con avisos sobre HTTPX deprecado y la caché
  de pytest en una carpeta sin permiso de escritura. Se adoptó HTTPX2 según Starlette
  y se desactivó la caché opcional de pytest para ejecutar como usuario sin privilegios.

El detalle verificable de resultados figura en EVIDENCE.md. Esta entrega no equivale
a completar el capstone: las etapas 3 a 7 siguen pendientes. No se inicializó Git,
no se publicaron archivos y no se modificó el proyecto task-api.


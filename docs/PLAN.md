# Plan de construcción

Estimación total orientativa: 35-46 horas. Etapas 1 y 2: implementadas; las demás
quedan planificadas. Los tiempos son estimaciones, no horas efectivamente registradas.
Este plan adapta la propuesta inicial a Python y al alcance solicitado por el usuario.

## 1. Diseño y entorno (3-4 h) - implementado

- [x] Crear carpeta independiente, sin inicializar Git.
- [x] Definir alcance y un no objetivo; documentar modelos, capas y contratos.
- [x] Preparar FastAPI, PostgreSQL, Docker Compose y dependencias fijadas.
- [x] Generar secretos locales y excluirlos del control de versiones y la imagen.
- [x] Preparar README, EVIDENCE, BUILDLOG y manifiesto.
- [ ] Usuario: crear el repositorio independiente y público más adelante.

Cierre técnico: proyecto arranca con Compose y aplica su esquema. El repositorio
público y el commit del diseño quedan a cargo del usuario por su instrucción explícita.
El worker solo se incorpora como servicio ejecutable cuando se implemente en etapa 4.

## 2. Persistencia, autenticación y aislamiento (6-8 h) - implementado

- [x] Migración inicial de tenants, users, widgets, submissions y jobs.
- [x] Índices, claves foráneas y restricciones para relaciones entre tenants.
- [x] Login, hashing Argon2id, JWT y verificación de usuario activo.
- [x] CRUD validado de widgets con listado paginado y filtro por tenant.
- [x] Seed repetible con dos clientes, dos usuarios y widgets de ejemplo.
- [x] Pruebas de accesos cruzados y comprobación sobre PostgreSQL real.

Cierre: ambos clientes administran sus propios widgets; no pueden acceder a los
ajenos. Las tablas de leads y jobs existen, pero sus APIs y procesamiento son futuros.

## 3. Captura pública (7-9 h) - pendiente

- Resolver el widget público y rechazar widgets inactivos.
- Validar campos contra la configuración y rechazar propiedades inesperadas.
- Limitar el cuerpo incluso si se transmite sin Content-Length; responder `413`.
- Configurar CORS y preflight, probados desde una página de otro origen.
- Agregar límites por IP/widget y demostrar `429` sin bloquear a otro cliente legítimo.
- Agregar honeypot y probar que el spam no se convierte en un lead.
- Exigir clave de idempotencia; devolver resultado previo si coincide el contenido.
- Comparar hash y responder conflicto si cambia el contenido de una clave existente.
- Resolver solicitudes concurrentes apoyándose en la unicidad de PostgreSQL.

Cierre: captura válida desde otro origen, errores limpios, spam bloqueado y reintentos
sin duplicados. La restricción de DB actual es solo la base de esta implementación.

## 4. Ubicación y trabajos persistentes (5-7 h) - pendiente

- Proveedores intercambiables A/B, timeout y manejo de respuestas inválidas.
- Proveedores simulados con fallos controlables para las evidencias.
- Persistir lead y job en una misma transacción.
- Worker independiente con reclamación segura, bloqueo recuperable y backoff.
- Reintentos acotados, error saneado y alerta en fallo definitivo.
- Idempotencia del efecto externo cuando el proveedor la soporte; documentar las
  limitaciones de entrega al menos una vez y la ventana de fallo tras enviar un email.

Cierre: A caído utiliza B; ambos caídos conservan el lead; notificación fallida no
altera la respuesta de captura; trabajos pendientes sobreviven al reinicio del worker.

## 5. Script insertable y caché (5-6 h) - pendiente

- Generar snippet por widget y servir JS con URL versionada.
- Configuración pública mínima con caché corta; bundle con caché larga.
- Renderizar textos de forma segura, enviar formulario y mostrar éxito/error.
- Servir HTML del cliente en un segundo puerto y verificar el flujo en navegador.

Cierre: pegar una línea de script permite mostrar y enviar el formulario.

## 6. Consultas y estadísticas (3-4 h) - pendiente

- API de submissions paginada y filtros de fechas.
- Estadísticas por fecha/país y aislamiento por cliente en cada consulta.

Cierre: el cliente consulta únicamente sus leads y estadísticas.

## 7. Entrega y pruebas de aceptación (6-8 h) - pendiente

- Completar las seis pruebas de aceptación del PDF y evidencias de cada requisito.
- Comprobar persistencia y arranque desde un entorno limpio.
- Completar documentación del protocolo público y la ejecución del worker.
- Actualizar capstone.yaml con los endpoints realmente implementados.
- Revisar secretos, límites conocidos y registro de uso de IA.
- Entregar enlace al repositorio público mediante el portal; sin archivos ZIP.

Cierre: un evaluador puede ejecutar, sembrar y reproducir la demostración siguiendo
solo el repositorio. Recién después considerar WebSockets, targeting o double opt-in.


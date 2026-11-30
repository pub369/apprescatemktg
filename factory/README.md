# APPRESCATES FACTORY · cuaderno de producción

## Diagnóstico de partida

Fuente: [pub369/apprescatemktg](https://github.com/pub369/apprescatemktg), repositorio público, `main` en `b2fe44d7ecd0758d4eedb753bd7f22fb02c5d6a8`. El catálogo no necesita un CMS. La portada (`index.html`, sección `#plantillas`) presenta dos plantillas con vista y descarga; el pie enlaza a `descargas.html`. La biblioteca tiene cinco tarjetas escritas a mano: web general, pastelería, FODA, diagnóstico de marca y plan de marketing. Son dos HTML y tres CSV; la descarga usa enlaces normales con atributo `download`. Se descargaron los cinco archivos desde el dominio canónico `www.apprescatesmktg.com`: corresponden a sus fuentes de Git tras normalizar finales de línea. El servidor transforma algunos enlaces `.html` en rutas limpias; el HTML servido no es idéntico byte por byte. La página pública no anuncia un ZIP de psicología.

`style.css` define Inter, fondo `#0b0d0f`, tarjetas `#161b1f`, acentos `#00c9ff` y `#4ade80`; el logotipo SVG, el GIF de portada y la galería pertenecen al sitio, no a los productos redistribuibles. En la biblioteca se reutilizan `.recursos-grid`, `.recurso-card`, `.recurso-formato` y `.btn-sm-primary`; la portada tiene su propia `.cat-card`. El formulario usa Netlify Forms. El contador combina `visit-counter.js`, una función Netlify y `@netlify/blobs`. No someter formularios ni invocar el contador como parte de las pruebas de Factory. El agente de soporte y su ZIP son un proyecto separado.

Herramientas comprobadas en el puesto de desarrollo: Git 2.53, GitHub CLI 2.86 con permiso de escritura, Python 3.14 y Node 26. El empaquetador local no necesita Netlify ni credenciales. Ni la identidad visual ni la navegación necesitan una migración.

**Riesgo heredado:** el README de la raíz del repositorio público contiene una referencia a una clave junto a un posible valor. No copiarla, comprobarla contra ningún servicio ni incorporarla al paquete. El propietario debe revisar el original de forma privada y rotar/revocar la credencial si es auténtica. La posterior limpieza del historial requiere coordinación y autorización separadas.

## Arquitectura: dos circuitos separados

1. **Producir un candidato.** Investigación documentada → comprobar que el objetivo no está cubierto por los cinco recursos existentes ni por otro candidato → ficha (`manifest.json`) → fuente editable (`products/`) → pruebas → empaquetado local (`build.py`) → catálogo de revisión, ZIP y muestra. Consultar `BUILD.md` para los comandos. Reintentar el mismo candidato no debe crear otro producto. Si cambia el ZIP, se invalida su revisión anterior.
2. **Autorizar una publicación.** Entregar al propietario título, versión, SHA-256, vista previa y resultados. Una prueba verde no es una aprobación. Ante rechazo, registrar motivo y volver a la fuente. Ante aprobación explícita para ese producto y hash, preparar un cambio de publicación separado y revisable; una aprobación del diseño no autoriza por sí sola despliegue, cron ni otros recursos.

### Integración propuesta, aún no aplicada

Mantener los cinco recursos heredados y el enlace del pie. En un cambio futuro, trasladar **únicamente** los archivos aprobados a `downloads/factory/<id>/<version>/` y generar una tarjeta por ID dentro de una zona delimitada en `.recursos-grid`. Escapar texto y construir enlaces relativos; regenerar esa zona en vez de anexar duplicados. Las tarjetas heredadas quedan fuera de la zona. No introducir JavaScript para descargar ni modificar estilos, cabecera o portada. Una incorporación a la portada sería otra decisión editorial. Antes de desplegar: comparar HTML fuera de la zona, probar los cinco enlaces originales, el ZIP y la vista nueva. Después de un despliegue autorizado: descargar desde el dominio y comparar el SHA-256. Para revertir, retirar solo la tarjeta nueva y tratar la retirada del ZIP como decisión explícita.

**No fusionar la rama de desarrollo en bloque.** Con publicación estática desde la raíz se podrían servir documentación y herramientas. Aplicar sólo el cambio de publicación permitido a la rama de producción. La rama GitHub no es privada: incidencias, solicitudes de clientes, datos de pacientes, evidencias de aprobación personales y secretos nunca van al repositorio ni al directorio de entrega.

## Cron: evaluado, no activado

[Hermes Cron](https://hermes-agent.nousresearch.com/docs/user-guide/features/cron) puede iniciar una tarea periódica con directorio y skills definidos. Propuesta inicial: una revisión semanal de oportunidades, máximo una ficha por ejecución; no generar productos costosos sin presupuesto ni ejecutar modelos de pago por defecto. Separar investigación, construcción y QA en tareas cortas; guardar el estado local tras cada etapa. Un fallo se registra y detiene esa ficha, sin marcarla revisada. Usar bloqueo por ID, límite por ejecución y clave `id+version` para no duplicar ejecuciones. Cron nunca recibe credenciales GitHub ni autorización de despliegue. No se ha creado ningún trabajo programado de Factory.

## Panel privado propuesto (no implementado)

Aplicación separada en `127.0.0.1`, datos SQLite fuera del árbol del sitio y de Git. Cola con rubro, objetivo, prioridad y estado; detalle con vista previa aislada, paquete, hash, licencia, pruebas y errores depurados. Acciones: solicitar, reintentar, rechazar con motivo, aprobar la versión exacta y cambiar la frecuencia **propuesta**. No habilitar cron al guardar preferencias. Estados: solicitado → en producción → en pruebas → en revisión → aprobado o rechazado. El estado publicado exige comprobación en producción. Proteger sesión, origen y operaciones de cambio contra CSRF; sin acceso remoto por defecto. Mantener historial de decisiones por versión, nunca datos clínicos. El panel no comparte rutas, estilos ni permisos de escritura con la web pública.

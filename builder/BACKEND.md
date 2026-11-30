# Backend de demostración local

Desde la raíz: `python -B -m builder.server`. Solo escucha en `127.0.0.1:18764`. El adaptador `builder.model.generate` habla con el proceso de inferencia independiente en `127.0.0.1:18765`; el servidor no lo instala ni inicia. No hay dependencias Python externas en el backend. `GET /api/health` indica que **el backend** está disponible, no que el modelo esté listo. Pruebas: `python -B -m unittest builder.test_server -v` (modelo inyectado, puertos efímeros, sin pesos). No usar como servidor de producción.

## API

| Método y ruta | Entrada / salida |
|---|---|
| `GET /api/state` | `{project,preview,files,history}`; `project` es `null` al empezar |
| `POST /api/chat` | JSON `{message}` → `{reply,project,preview,files}`; una pregunta aclaratoria no borra el proyecto |
| `POST /api/new` | JSON `{}` → estado vacío. No repone el presupuesto de la sesión |
| `GET /api/export` | ZIP editable de la sesión; `404` sin proyecto |

Usar una cookie jar independiente por visitante. El navegador envía `Origin` automáticamente en POST. Clientes de prueba deben enviar `Origin: http://127.0.0.1:18764` y `Content-Type: application/json` y conservar la cookie. No admite proxies, CORS ni Host/Origin arbitrarios. Las cookies HTTP locales no llevan `Secure`; son `HttpOnly; SameSite=Strict; Path=/api/`. Evitar servidores no confiables en el mismo nombre de host: las cookies no están aisladas por puerto. No hay registro de prompts, almacenamiento de proyectos ni escritura de ZIP al disco en el servidor. Descargas intencionales del visitante quedan en su equipo. Las rutas estáticas son una lista cerrada; README y scripts de administración no tienen ruta HTTP.

## Límites

Variables de entorno enteras positivas, salvo segundos que permiten decimales. Reduciéndolas se puede probar rechazo sin arrancar un modelo. La ventana móvil y los contadores son de este proceso, no sobreviven a un reinicio. Los intentos fallidos de inferencia consumen presupuesto.

| Variable `BUILDER_…` | Predeterminado | Alcance |
|---|---:|---|
| `HEADER_BYTES` | 16384 | línea de solicitud + cabeceras HTTP acumuladas |
| `BODY_BYTES` / `MESSAGE_CHARS` | 8192 / 2000 | tamaño máximo de cuerpo / mensaje |
| `SOCKET_SECONDS` / `MODEL_SECONDS` | 8 / 150 | recepción HTTP y transmisión; espera máxima por inferencia |
| `THREADS` / `MODEL_SLOTS` | 10 / 1 | conexiones HTTP activas / llamadas simultáneas al adaptador |
| `SESSIONS` / `TTL` | 48 / 1800 | sesiones en memoria / segundos de inactividad |
| `HISTORY_PAIRS` / `SESSION_CALLS` | 8 / 12 | intercambios retenidos / intentos por sesión |
| `WINDOW` | 600 | segundos de la ventana móvil |
| `REQUESTS` / `IP_REQUESTS` | 900 / 600 | conexiones HTTP globales / por IP en la ventana |
| `GLOBAL_CALLS` / `IP_CALLS` | 40 / 24 | intentos de inferencia globales / por IP en la ventana |

`429`: cuota o capacidad; `409`: cambio en curso; `502`: modelo no disponible o respuesta inválida; `504`: plazo de espera agotado. Agotar el plazo descarta el resultado tardío; Python no mata un hilo del adaptador, así que su plaza sigue ocupada hasta que regresa. La revisión y el reinicio no se pisan entre sí. El modelo nunca proporciona rutas, scripts ni el destino del botón. Solo un enlace aportado por el visitante del tipo `https://wa.me/` seguido de 8–15 dígitos internacionales puede convertirse en un destino externo. Sin él, la navegación permanece local y el README del ZIP explica cómo configurarlo. La vista previa no necesita cargar fuentes ni imágenes; la exportación incluye CSS, SVG, procedencia/licencia y guía para abrirla sin conexión.

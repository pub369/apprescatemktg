# APPRESCATES AI BUILDER 1.0.0 · decisión de alojamiento

**Destino de esta rama: demostración en loopback. No fusionar con `main`.** Netlify sirve HTML, CSS y JS estáticos; el sitio usa además Forms y una función para el contador con `@netlify/blobs`. Esa función no aloja un modelo persistente. El ZIP de Umbral se mantiene en su ubicación y el agente de soporte se mantiene separado. El checkout de producción no se usa como directorio de proyectos.

## Opciones y límites

| Alternativa | Decisión |
|---|---|
| Exponer Hermes Desktop, su API, proxy o sesión privada | Descartado. El asistente del propietario no debe convertirse en API pública ni prestar tokens, archivos, terminal o acceso GitHub. Las 11 skills del directorio `skills/` son guías reutilizables para desarrollo y QA; no son 11 servicios ni se instalan en el perfil privado. |
| Inferencia abierta en la máquina de demostración | Preferida para verificar un modelo real sin facturación por petición. El navegador habla con el backend; no elige endpoint, modelo, herramientas ni credenciales. La disponibilidad termina cuando se apaga el equipo. No abrir puertos del domicilio ni tunelizar este equipo. |
| Modelo en el navegador | Evita un servidor de inferencia, pero exige descargar pesos por dispositivo, suficiente memoria y compatibilidad. No es una base fiable para visitantes móviles sin probar sus dispositivos. |
| Función Netlify + API gestionada | Posible integración futura; exigir clave del servidor, límite monetario duro, cuotas y verificación de condiciones de uso. No se presupone que un plan gratuito asegure concurrencia ni servicio permanente. |
| Servidor independiente siempre encendido | Ruta para publicar: origen HTTPS dedicado al backend, proxy del mismo origen, proceso de inferencia separado sin herramientas, sin rutas montadas del host y sin credenciales privadas. Una instancia puede usar estado temporal local; más de una requiere sesiones, cuotas y semáforos compartidos con caducidad. |

## Costos y disponibilidad

La demostración local no contrata servicios ni requiere pagar por tokens. Consume disco para el modelo, RAM, CPU y electricidad. Para estimar el gasto eléctrico, multiplicar potencia media en kW × horas de uso × tarifa local; sin esas mediciones no hay cifra fiable. Un servidor 24/7 o un proveedor de inferencia tendrían un costo dependiente de tráfico, hardware, región y concurrencia. Antes de contratar, medir tiempo por generación, memoria máxima y tasa de rechazo bajo carga; presupuestar una generación inicial y las revisiones por visita por separado. No habilitar facturación automática ni escalado sin límite.

## Puerta de publicación

1. Aprobar personalmente la demostración y los límites editoriales del modelo. No prometer reservas, fotografías reales, mensajería o comercio que el ZIP no implemente.
2. Elegir servidor y presupuesto. Exigir aislamiento OS/contenedor, usuario no administrador, volúmenes de solo lectura, sin montajes personales ni acceso a la red administrativa; inferencia privada, no accesible desde Internet. No alojar el generador público en el PC de desarrollo.
3. Configurar HTTPS, cookie Secure, mismo origen, control de abuso en el borde, límites globales persistentes, medición sin prompts ni datos personales, página de privacidad/retención y procedimiento de apagado. Revisar licencias del modelo y de los recursos; probar expiración, colas llenas, reinicio, saturación y coste máximo. No usar IP reenviada sin proxy confiable.
4. Crear un despliegue de preproducción aislado, probar ZIP y sesiones desde dos dispositivos y revisar la web existente. Separar directorio estático permitido de archivos internos: el despliegue actual desde la raíz no debe exponer esta rama completa. El agente no publica proyectos de visitantes ni escribe en el catálogo.
5. **Seguridad heredada:** la raíz del repositorio público contiene un README con una etiqueta de clave y un valor adyacente. No usarlo para autenticar ni copiar su contenido. Tratar cualquier credencial auténtica allí como comprometida: revocar o rotar con el proveedor, revisar accesos y coordinar limpieza del historial. Borrar el archivo de una rama no revoca la credencial. No se cambian credenciales ni historial como parte de esta rama.

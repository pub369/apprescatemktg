---
name: live-preview
description: "Presenta el proyecto dentro de una vista aislada."
version: 1.0.0
author: APPRESCATESMKTG, Hermes Agent
platforms: [linux, macos, windows]
---

# live-preview

## Uso
Presenta el proyecto dentro de una vista aislada. Para preparar o revisar APPRESCATES AI BUILDER, no para administrar Factory ni publicar.

## Procedimiento
Renderiza el estado validado en un iframe sandbox sin scripts ni permiso de mismo origen. No ejecutes HTML introducido por visitantes. El selector de tamaño cambia solo el ancho, nunca el proyecto.

## Criterio de aceptación
Comprueba que la vista no alcanza el DOM del editor, no carga rastreadores y muestra el mismo contenido que la descarga.

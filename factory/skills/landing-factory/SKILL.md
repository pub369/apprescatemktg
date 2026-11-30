---
name: landing-factory
description: "Construye y prueba una landing local."
version: 0.1.0
author: Apprescates, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [apprescates, fabrica]
    related_skills: [market-research, quality-control]
---

# Construir una landing

## Cuándo usarla y qué pedir
Úsala para convertir una oferta aprobada en una página con una sola acción principal. Pide el identificador del producto, público, oferta, objetivo, destino exacto del botón y materiales con permiso de uso. Si falta el destino, maqueta la página sin captar datos y deja la acción marcada como pendiente en la revisión.

## Procedimiento
1. Lee `factory/manifest.json` con `read_file`. Identifica la entrada y la ruta real bajo `factory/products/`; si es nueva, sigue el esquema existente y verifica que su identificador no colisione. No edites la portada del sitio para hacer la maqueta.
2. Escribe en la fuente del producto un título que diga qué recibe el visitante, para quién sirve, cómo se entrega y un botón cuyo texto describa la acción. Contrasta cada precio, plazo, testimonio y promesa con material aprobado; elimina lo que no puedas respaldar. Incluye texto alternativo útil, etiquetas de formulario y foco visible.
3. Lee la interfaz y el alcance de `factory/build.py` antes de invocarlo mediante `terminal` desde la raíz. Úsalo solo para construir localmente en `factory/dist/`; no inventes opciones ni corrijas el resultado editando `dist/` a mano. Si el constructor o una dependencia no está disponible, entrega la fuente como borrador.
4. Abre la salida local en navegador. Recorre la página a 360 y 1280 píxeles, navega con Tab y Enter, comprueba el encabezado, la ausencia de desplazamiento lateral, imágenes y destino del botón. Abre las descargas locales; para un formulario usa datos ficticios y un receptor de prueba, nunca envíes a clientes.

## Entrega y bloqueo
Entrega a `quality-control` la ruta generada, medidas probadas, resultado del botón y excepciones. Un enlace vacío, una descarga rota o una promesa sin respaldo bloquean la entrega comercial. La persona responsable revisa el texto y la acción en la versión construida; una maqueta que se ve bien no equivale a aprobación para publicar.

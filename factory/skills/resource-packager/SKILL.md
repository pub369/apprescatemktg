---
name: resource-packager
description: "Empaqueta recursos y comprueba su uso sin conexión."
version: 0.1.0
author: Apprescates, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [apprescates, fabrica]
    related_skills: [quality-control]
---

# Preparar un recurso descargable

## Cuándo usarla y dependencias
Úsala para una plantilla, guía o paquete listo para que otra persona lo abra. Necesitas la entrada de `factory/manifest.json`, los originales en `factory/products/`, permisos de redistribución y un lector compatible. Si precisa conexión o software de pago, decláralo antes de ofrecerlo como recurso autónomo.

## Procedimiento
1. Haz una lista positiva de archivos: ruta relativa, función, origen/licencia y si se entrega. Incluye instrucciones de apertura, versión, requisitos y un ejemplo que el usuario pueda reproducir. Excluye borradores, datos del cliente, credenciales, cachés y archivos de desarrollo. No empaquetes la raíz del proyecto.
2. Lee `factory/build.py` y usa mediante `terminal` únicamente su interfaz documentada para producir el candidato local en `factory/dist/`. Compara las entradas finales con la lista positiva: tanto una ausencia como un archivo extra son fallos. Si el constructor no soporta el formato, no cambies la extensión para simularlo.
3. Para un ZIP, inspecciona el listado con `zipfile` antes de extraer. Rechaza rutas absolutas o con unidad, componentes `..`, enlaces, duplicados (incluidas colisiones de mayúsculas) y tamaños descomprimidos superiores al límite acordado. Comprueba integridad con `testzip`; extrae solo lo validado en un directorio local vacío fuera del árbol que se empaqueta.
4. Usa el recurso desde la copia de entrega, no desde las fuentes. En CSV comprueba acentos, separador, columnas y una fila de ejemplo; en HTML abre la copia sin red y recorre los enlaces locales; en documentos revisa la primera y última página, y completa un ejercicio siguiendo las instrucciones. Si el lector necesario falta, registra NO PROBADO.

## Entrega y revisión
Calcula SHA-256 y tamaño del archivo final. Entrega a `quality-control` ruta, inventario, huella y resultado de apertura. Una licencia sin aclarar, una dependencia no declarada o una prueba omitida impiden distribuir. Solicita revisión humana de la copia exacta; un ZIP íntegro no demuestra que sea útil.

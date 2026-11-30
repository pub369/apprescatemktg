---
name: quality-control
description: "Decide si un producto supera la revisión local."
version: 0.1.0
author: Apprescates, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [apprescates, fabrica]
    related_skills: [agent-factory, landing-factory, resource-packager]
---

# Control de calidad con cierre por defecto

## Cuándo usarlo y entradas
Aplícalo antes de entregar un candidato o después de cambiar fuentes, dependencias, paquete o destino. Reúne la entrada exacta de `factory/manifest.json`, las fuentes de `factory/products/`, el candidato de `factory/dist/`, su inventario y los requisitos acordados. Sin candidato identificable, emite BLOQUEADO; no reconstruyas una aprobación de memoria.

## Procedimiento
1. Comprueba identificador, tipo y rutas reales. Lee `factory/build.py` si hace falta reconstruir; solo es un constructor local. Rechaza rutas que salgan de la fábrica, colisiones con otro producto, entradas faltantes y artefactos antiguos que no puedas relacionar con la fuente.
2. Calcula SHA-256 del archivo final con `terminal` y `hashlib`. Para un directorio, registra los pares ruta relativa/SHA-256 ordenados de todos los archivos. Comprueba lista de entrega, tamaño no nulo, instrucciones, licencias y dependencias. Busca marcadores sin resolver, datos personales, claves y archivos internos; informa de su ubicación sin copiar secretos.
3. Ejecuta pruebas según el tipo: landing → navegación por teclado, vista móvil y acción principal; recurso → abrir con el lector previsto y completar el ejemplo; ZIP → inspeccionar nombres, extraer en área aislada y repetir la prueba desde la copia; agente → observar una sesión real, error y derivación, diferenciando simulación de proveedor real. Una salida de compilación exitosa no sustituye ninguna prueba de uso.
4. Registra una fila por requisito: `requisito | prueba | esperado | observado | evidencia | estado`. Usa PASA, FALLA o NO PROBADO. «No aplica» necesita razón comprobable. Si hay un fallo, prueba requerida omitida, dependencia desconocida o evidencia incompleta, emite BLOQUEADO, identifica la corrección y la prueba que debe repetirse.
5. Si todo pasa, emite «apto técnicamente; pendiente de revisión humana». Presenta inventario, huellas, riesgos y destino propuesto. Solo registra aprobación cuando una persona autorizada la dé de forma explícita para esos bytes, uso y destino; anota quién, fecha y referencia de su decisión por un canal verificable. No te apruebes a ti mismo.

## Verificación de salida
Recalcula huellas al traspasar el candidato. Un cambio invalida la decisión previa: vuelve a probar y solicita aprobación nueva. El silencio, una casilla del manifiesto sin respaldo o una aprobación de otra versión no habilitan distribución. Comunica el dictamen sin ejecutar ninguna publicación.

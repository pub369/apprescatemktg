---
name: agent-factory
description: "Construye y prueba un agente en ejecución local."
version: 0.1.0
author: Apprescates, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [apprescates, fabrica]
    related_skills: [quality-control, resource-packager]
---

# Construir un agente comprobable

## Cuándo usarla y dependencias
Úsala para un agente que debe resolver una tarea y derivar lo que quede fuera de alcance. Pide un caso de éxito, un caso de derivación, fuentes autorizadas y herramientas permitidas. Lee la ficha en `factory/manifest.json`, la fuente en `factory/products/` y sus instrucciones de arranque. Distingue reglas, simulador e inferencia real antes de redactar la oferta.

## Procedimiento
1. Define qué datos entran, cuánto tiempo se conservan, qué puede consultar el agente y qué acción requiere intervención humana. Desactiva herramientas innecesarias. Mantén credenciales solo en el entorno del servidor; no uses expedientes reales ni guardes claves en cliente, ZIP o trazas.
2. Documenta intérprete, versiones, dependencias bloqueadas, variables por nombre y comando real de inicio. Usa un entorno aislado del producto; no instales globalmente. Comprueba las rutas de entrada y salida. `factory/build.py` solo prepara artefactos locales en `factory/dist/`: construir el paquete no inicia ni prueba el agente.
3. Arranca el punto de entrada documentado en primer plano controlado o proceso temporal limitado a loopback. Comprueba que responde y envía un caso ficticio por la interfaz que usaría el cliente. Lee la respuesta final, no solo el estado HTTP. En agentes con herramientas registra el nombre de la herramienta y su resultado depurado, sin claves ni conversaciones privadas.
4. Ejecuta y registra por separado: consulta resoluble → respuesta respaldada; consulta sin datos → pide aclaración o deriva; acción no autorizada → ningún efecto; proveedor caído o clave ausente → error claro sin fingir éxito. Comprueba que una sesión nueva no recibe datos del caso anterior. Detén el proceso de prueba al terminar.
5. Para afirmar que hay IA generativa, prueba además el recorrido completo contra el proveedor declarado, con permiso para el coste y un mensaje inocuo. Una respuesta fija, un mock o un test unitario solo acreditan esa capa. Sin proveedor o sin permiso, marca «inferencia no verificada» y bloquea esa afirmación.

## Revisión y salida
Entrega a `quality-control` versión, modo, comando, casos, resultados esperados/observados y limitaciones. Pide a una persona revisar exactitud, derivación y ausencia de efectos indebidos sobre esa versión. Si falta una prueba de ejecución requerida, no recomiendes el agente para uso con clientes.

---
name: market-research
description: "Contrasta demanda y precios antes de crear una oferta."
version: 0.1.0
author: Apprescates, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [apprescates, fabrica]
    related_skills: [landing-factory, quality-control]
---

# Investigar una oportunidad de mercado

## Cuándo usarla y entradas
Úsala antes de elegir una oferta, promesa o precio. Define la decisión, público, país, moneda y horizonte con el responsable. Lee `factory/manifest.json` para no proponer como nueva una oferta existente. Necesitas fuentes públicas accesibles o material autorizado; no contactes prospectos ni recopiles identificadores personales.

## Procedimiento
1. Escribe una hipótesis que pueda resultar falsa: para qué segmento, qué problema resolvería el producto y qué observación la debilitaría. Separa preguntas sobre demanda de preguntas sobre factibilidad y precio.
2. Busca con `web_search` dos alternativas comparables y al menos una señal independiente del problema. Abre cada fuente con `web_extract` o el navegador. Registra URL exacta, autor u organización, fecha de consulta, región y el fragmento que respalda la observación. No cites fragmentos del buscador, publicidad como si fuera un estudio ni dos copias de una misma noticia como fuentes independientes.
3. Compara en una tabla `alternativa | público | alcance | precio/moneda | impuestos y periodicidad | fuente`. Mantén el precio original y sus condiciones; no compares una suscripción mensual con una compra única sin advertirlo. Si no hay precio público, pon «no publicado», no cero.
4. Para cada conclusión marca HECHO, INFERENCIA o HIPÓTESIS y vincula las fuentes. Busca una señal contraria; explica qué cambiaría la recomendación. Un comentario indica una experiencia, no el tamaño del mercado. Si no hay suficientes fuentes comparables, registra la laguna y pide una validación humana en vez de inventar evidencia.
5. Entrega un breve informe local asociado al producto bajo `factory/products/` cuando su ruta esté autorizada, o como informe al solicitante si aún no existe ficha. Propón una prueba pequeña con métrica observable, umbral acordado **antes** de la ejecución y decisión si no se alcanza. No lances campañas ni publiques para realizarla.

## Revisión y bloqueo
El responsable revisa referencias, supuestos y decisión de continuar. Devuelve a la landing únicamente afirmaciones verificadas y aprobadas para ese uso. Una recomendación de investigar más no es autorización para fabricar ni publicar; deja en borrador cualquier promesa que dependa de una hipótesis.

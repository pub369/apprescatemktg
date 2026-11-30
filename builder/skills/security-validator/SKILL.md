---
name: security-validator
description: "Revisa los límites de confianza del generador."
version: 1.0.0
author: APPRESCATESMKTG, Hermes Agent
platforms: [linux, macos, windows]
---

# security-validator

## Uso
Revisa los límites de confianza del generador. Para preparar o revisar APPRESCATES AI BUILDER, no para administrar Factory ni publicar.

## Procedimiento
Trata petición y respuesta del modelo como datos no confiables. Verifica esquema, tamaños, escapes y URLs permitidas; no otorgues terminal, filesystem, Git ni herramientas al modelo. Comprueba TTL y cuotas por sesión y globales.

## Criterio de aceptación
Ante un dato inválido se rechaza el cambio sin revelar prompts ajenos, credenciales, rutas internas o mensajes del proveedor.

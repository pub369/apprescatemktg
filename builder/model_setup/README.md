# Inferencia local del constructor

Windows x64, Python 3.11 o superior. Desde `builder/`:

```powershell
python -B model_setup/runtime.py install  # única operación que descarga archivos
python -B model_setup/runtime.py serve    # mantener la terminal abierta
```

Si ya instalaste el modelo, sólo ejecuta `serve`. En otra terminal: `curl.exe --noproxy "*" http://127.0.0.1:18765/health` debe devolver `{"status":"ok"}`. Detén el servicio con Ctrl+C. Si el puerto está ocupado, no cierres procesos ajenos. Los fallos de arranque producen un código de salida distinto de cero. Es una demostración de un solo usuario local, no un servicio accesible por Internet: no abras el firewall, configures túneles ni cambies el bind.

**Origen y licencia:** [Qwen/Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9), cuantización oficial `qwen2.5-1.5b-instruct-q4_k_m.gguf`, licencia Apache 2.0. SHA-256 del objeto LFS del editor: `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. [llama.cpp b8123](https://github.com/ggml-org/llama.cpp/releases/tag/b8123), Windows CPU x64, MIT. Digest publicado para `llama-b8123-bin-win-cpu-x64.zip`: `eb3b2dcc20d240453f97ead7c586693a99f337f29714af4d89b10934786f6216`. `install` compara los archivos con estos SHA-256 antes de utilizarlos y comprueba también ambas licencias. Se conserva íntegro el ZIP original junto a las licencias de Qwen y llama.cpp. El repositorio no incluye pesos ni binarios.

**Rutas y acceso:** `%LOCALAPPDATA%\ApprescatesBuilder\qwen.gguf`, `%LOCALAPPDATA%\ApprescatesBuilder\b8123\llama-server.exe`. Alias: `apprescates-qwen`. El navegador no llama al modelo; `model.generate(mensaje, proyecto_o_None)` llama a `/v1/chat/completions` mediante una conexión HTTP a la IP de loopback fija (sin proxy ni redirecciones). Una ranura, cuatro hilos CPU, contexto 4096, respuesta de hasta 700 tokens, sin streaming ni herramientas. El proceso usa una lista mínima de variables de entorno, no recibe claves y descarta stdout/stderr. El modelo no interpreta HTML, no ejecuta comandos ni abre enlaces. Esta separación no constituye un sandbox para un binario comprometido; no utilizar como servicio público. Cualquier software local con acceso al puerto puede invocar el servidor.

**Cómo probar desde `builder/`:**

```powershell
python -B -m unittest discover -s tests -p test_model.py
python -B model_setup/test_live.py
```

`test_live.py` envía encargos fijos ficticios; con `--record model_setup/real_outputs.json` registra esos ejemplos de prueba, sus respuestas exactas y los segundos transcurridos. En funcionamiento normal no existen registros de encargos. Ese JSON **no se usa para generar respuestas**. El sistema editorial permanente utilizado realmente por el modelo está en `model.py` (`SYSTEM` e instrucciones por operación). Los grados de libertad del modelo están limitados por esquemas JSON de creación y edición; los resultados se validan en Python. Un color hexadecimal identificado expresamente por la persona tiene precedencia sobre la sugerencia del modelo. El borrador requiere revisión humana: no se garantizan exactitud comercial ni buen estilo en cada frase. Sin servidor, tiempo agotado o salida inválida, el adaptador notifica el error; no inventa un proyecto.

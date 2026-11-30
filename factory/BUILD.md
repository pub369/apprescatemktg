# Construir y revisar un candidato sin conexión

Desde la raíz del repositorio, con Python 3.10+ y su biblioteca estándar:

```sh
python -B -m unittest discover -s factory/tests -p test_build.py -v
python -B factory/build.py
python -B -m zipfile -t factory/dist/psicologia.zip
```

No hacen falta servidor, instalación, proveedor de IA, Git ni red. El constructor localiza `manifest.json` junto a `build.py`; no acepta rutas de entrada ni de salida configurables. Una ejecución correcta devuelve código 0. Un rechazo interrumpe el proceso con un mensaje sin valores sensibles. No avanzar con un catálogo anterior tras un rechazo: corresponde a la última construcción completa, **no** a las fuentes actuales.

Abre `factory/dist/catalog.html` con doble clic. Conserva la estructura del repositorio: la hoja de estilo es `../../style.css`, el enlace de muestra apunta a la fuente en `../products/` y la descarga apunta al ZIP del mismo directorio. La muestra puede cambiar si editas la fuente; para aprobar el contenido exacto, comprueba el SHA-256 y revisa el archivo extraído del ZIP. El catálogo no modifica `descargas.html` ni la portada. No instala agentes ni publica archivos.

## Contrato del manifiesto v1

Objeto JSON UTF-8 con `schema_version: 1` (entero) y `products` (entre 1 y 100 registros). No se permiten claves repetidas ni adicionales.

| Campo del producto | Regla |
|---|---|
| `id` | Único; empieza por una letra minúscula ASCII. Letras minúsculas, dígitos y guiones entre segmentos; máximo 64 caracteres. Sin nombres de dispositivo Windows. La fuente es siempre `products/<id>/`; el ZIP se llama `<id>.zip`. |
| `type` | `standalone-html` o `hermes-agent`. |
| `title`, `description` | Texto imprimible no vacío de hasta 512 caracteres por campo. Se escapa al generar HTML. |
| `version` | Opcional; tres grupos numéricos de 1–6 dígitos separados por puntos, por ejemplo `1.0.0`. Identificar una entrega por versión **y** SHA-256. |
| `files` | Lista explícita, sin comodines ni nombres duplicados, de hasta 64 rutas relativas. Debe coincidir con todo el contenido del directorio del producto. |
| `entrypoint` | Solo para `hermes-agent`: ruta declarada en `files` con forma `skills/<slug>/SKILL.md`. En HTML se deduce `index.html`. |

**HTML:** exactamente `index.html`, `README.md`, `LICENSE`. Estilos y figuras SVG integrados; el constructor admite un subconjunto conservador de marcado estático. No admite scripts, formularios, eventos, recursos externos ni enlaces fuera del documento. Para nuevas capacidades, ampliar explícitamente el contrato y sus pruebas; no desactivar los controles para un producto particular.

**Hermes:** paquete de instrucciones y documentación para revisión, no una copia de un perfil ni un agente alojado. Ejemplo de registro (no pertenece al manifiesto activo):

```json
{
  "id": "agenda",
  "type": "hermes-agent",
  "title": "Asistente de agenda",
  "description": "Propone un orden para tareas ficticias sin crear eventos.",
  "version": "0.1.0",
  "entrypoint": "skills/agenda/SKILL.md",
  "files": ["README.md", "LICENSE", "skills/agenda/SKILL.md", "references/ejemplo.txt"]
}
```

Coloca esos cuatro textos bajo `factory/products/agenda/`. `SKILL.md` debe describir cuándo usar la habilidad, sus límites y un caso de prueba. Por ejemplo, para «ordenar llamada y reunión» propone un orden, pide la hora si falta y **no** crea eventos. El README debe explicar cómo revisar, usar y probar el paquete en un entorno Hermes autorizado. Al construir se obtiene `dist/agenda.zip` con esas cuatro rutas y una tarjeta de candidato con enlace al documento de entrada. El constructor no analiza la semántica de la habilidad ni demuestra que Hermes dé la respuesta esperada. La prueba automatizada crea y empaqueta una habilidad mínima de este tipo; la prueba funcional con Hermes corresponde a una revisión separada.

## Integridad y límites

- Todos los miembros son textos UTF-8 no vacíos; el paquete Hermes admite solo `.md`, `.txt` y `LICENSE`. No incluir perfiles reales, archivos `.env`, ejecutables, binarios ni datos de usuarios. Se rechazan rutas absolutas, segmentos de ascenso, nombres ocultos o ambiguos, enlaces simbólicos, enlaces duros a archivos, uniones de Windows, archivos no declarados y algunos patrones de credenciales (incluidas claves privadas, prefijos conocidos y asignaciones). La detección por patrones no prueba ausencia de secretos; revisa manualmente fuentes y licencias.
- Máximos: manifiesto 256 KiB, cada miembro 2 MiB, total normalizado 32 MiB. Los productos y miembros se ordenan, el texto se convierte a LF y el ZIP usa almacenamiento sin compresión, fecha fija y permisos fijos. El JSON candidato contiene nombre relativo, tamaño en bytes y SHA-256 del ZIP final. Reordenar el manifiesto o cambiar de checkout LF a CRLF no cambia el paquete.
- El proceso prepara la nueva entrega en un directorio temporal de `factory` y sustituye `dist` después de validar. Solo se reemplaza un directorio vacío o una salida candidata reconocida; si hay archivos ajenos, muévelos manualmente. El directorio no es un lugar para guardar trabajos. Ejecutar un solo constructor sobre una copia local de confianza, sin procesos que modifiquen las fuentes o salidas simultáneamente. Esto no es un entorno aislado para abrir contenido hostil ni una garantía ante fallos de disco o cortes de corriente.
- `dist/` y los directorios temporales no se versionan. No existe una fase de publicación en este comando. La decisión editorial y cualquier prueba externa se realizan por separado.

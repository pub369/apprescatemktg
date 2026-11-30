# Umbral · Espacio de psicología

Plantilla editable en español para presentar el enfoque de una consulta. Umbral es una marca ficticia: la página no ofrece atención, no agenda citas y no solicita datos personales.

## Abrir la muestra

Abre `index.html` con doble clic en un navegador moderno compatible con la API HTML `popover` (por ejemplo, Chrome o Edge actuales). Puedes copiar ese archivo a otro equipo y abrirlo sin internet: incluye los estilos y la ilustración vectorial, utiliza fuentes locales y no necesita servidor, JavaScript, instalación ni cuenta.

Pulsa **Explorar la primera sesión**, elige una de las dos frases y lee la posible respuesta. Puedes cambiar de frase y cerrar con **Cerrar la muestra** o con **Esc**. Las preguntas frecuentes también se despliegan con clic o teclado. No hay campos de texto, formularios, analítica ni enlaces de contacto.

## Personalizar

1. Duplica `index.html`. Abre la copia en un editor de texto y guárdala como UTF-8 para conservar las tildes.
2. Sustituye «Umbral» en el título de la pestaña, la descripción, la cabecera y el pie. Busca los comentarios `EDITAR` para localizar la portada y el recorrido.
3. En `:root`, cambia `--papel`, `--tinta`, `--bosque` y `--barro` para ajustar los colores. `--titulo` y `--texto` controlan las fuentes. Comprueba que el texto y el foco de teclado sigan siendo legibles.
4. El bloque `ILUSTRACIÓN` contiene el grabado original integrado. Si lo modificas, actualiza también su descripción en `<title id="arte">` y el pie de lámina.
5. Cambia las frases dentro de `<summary>` y las respuestas dentro de sus correspondientes `<details>`. Conserva la relación entre `popovertarget="muestra"` y `id="muestra"`. No elimines los avisos de demostración mientras el recorrido siga siendo ficticio.

## Comprobar los cambios

Desconecta la red, vuelve a abrir el archivo y prueba la portada en una ventana estrecha y otra ancha. Con **Tab** recorre enlaces y controles; con **Intro** abre una pregunta. Comprueba que la muestra se abra y se cierre, que ambos ejemplos se lean y que no haya desplazamiento horizontal.

## Licencia

El HTML, los estilos, los textos y la ilustración original se distribuyen bajo la licencia MIT incluida en `LICENSE`. Si redistribuyes una copia o una parte sustancial, conserva el aviso de derechos y el texto de la licencia.

# Autos Transparentes

Sitio de precios de Fiat 0 km de Manuel Bossi. Se publica solo con GitHub Pages desde la rama `main`: https://manuel-autogenerali.github.io/autos-manuel/

## Cargar una lista de precios nueva

1. En `index.html`, cambiar `LISTA` (número y fecha) y los importes de `MODELS`.
   Por versión: `price` es el precio, `freight` flete, formularios y alistamiento, `registration` el patentamiento y `listPrice` el precio de lista (el sellado es su 3%).
2. Correr `python3 herramientas/actualizar.py`. Rehace los datos para Google, la tabla sin JavaScript, la página de cada modelo (`/cronos/`, `/toro/`...) y `sitemap.xml`. Avisa si falta alguna imagen.

Las carpetas de cada modelo son generadas: no se editan a mano. Su diseño está en `herramientas/modelo.html`.

## Agregar o cambiar las fotos de un modelo

1. Agregar el modelo en `MODELS` y su línea en `ESCENA`, en `index.html`.
2. `python3 herramientas/imagenes.py nombre --escena escena.png --portada portada.png --auto recorte.png` genera todos los tamaños.
3. Correr `python3 herramientas/actualizar.py`.

## Enlaces directos

`/cronos/` es la página del Cronos. `/#cronos` abre su detalle en la portada y `/#cronos/drive-1-3-cvt-my27`, esa versión.

# Plantillas de cajas

**Página:** https://apcapson.github.io/plantillas-cajas/

Programa para diseñar cajas de papel (200/250 g) y descargar la plantilla en PDF lista para imprimir en hoja carta, dividida en partes.

Cada persona que entra arma su propia caja. Lo que cambia se queda guardado solo en su navegador, así que nadie ve ni modifica el diseño de otra persona.

## Llaveros 3D

**Página:** https://apcapson.github.io/plantillas-cajas/llaveros/

Convierte un logo o un personaje (PNG, JPG o SVG) en un llavero para imprimir en 3D a varios colores. Deja la imagen en pocos colores, le pone una base de un color (2.8 mm de entrada), borde tipo sticker, agujerito u orejita, y da un archivo 3MF con cada color ya puesto en su filamento. Abre en Bambu Studio, OrcaSlicer, ElegooSlicer, Anycubic Slicer Next y Flash Studio. También baja STL por color.

Se puede elegir qué color es la base y cuál el borde, quitar un color (por ejemplo el contorno negro) para que lo demás resalte, subir un color en relieve, hacerlo de una o de dos caras, y llenar la cama con copias. La imagen no sale del navegador.

## Cómo actualizar la página

La página se publica con GitHub Pages desde la rama `main`, en la carpeta raíz.

- **Si Claude tiene acceso al repositorio:** Claude sube los cambios y la página se actualiza sola en uno o dos minutos.
- **A mano:** en GitHub entra al repositorio, toca **Add file → Upload files**, arrastra el `index.html` nuevo y toca **Commit changes**.

## Archivos

- `index.html`: todo el programa de cajas.
- `llaveros/index.html`: todo el programa de llaveros. Trae adentro [Clipper](http://www.angusj.com) 6.4.2 (versión JavaScript) (licencia Boost) y [earcut](https://github.com/mapbox/earcut) 2.2.4 (licencia ISC); ver `llaveros/LICENCIAS.txt`.
- `llaveros/pruebas/prueba.mjs`: prueba del programa de llaveros sin navegador (`node llaveros/pruebas/prueba.mjs`).
- `jspdf.umd.min.js`: copia de [jsPDF](https://github.com/parallax/jsPDF) 2.5.1 (licencia MIT, ver `LICENSE-jspdf.txt`). Se usa si no carga desde internet.

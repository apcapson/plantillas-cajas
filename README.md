# Plantillas de cajas

**Página:** https://apcapson.github.io/plantillas-cajas/

Programa para diseñar cajas de papel (200/250 g) y descargar la plantilla en PDF lista para imprimir en hoja carta, dividida en partes.

Cada persona que entra arma su propia caja. Lo que cambia se queda guardado solo en su navegador, así que nadie ve ni modifica el diseño de otra persona.

## Llaveros 3D

**Página:** https://apcapson.github.io/plantillas-cajas/#llaveros (es la pestaña «Llaveros 3D» de la misma página; la dirección vieja `/llaveros/` lleva ahí).

Convierte un logo o un personaje (PNG, JPG o SVG) en un llavero para imprimir en 3D a varios colores. Deja la imagen en pocos colores, le pone una base de un color (2.8 mm de entrada), borde tipo sticker, agujerito u orejita, y da un archivo 3MF con cada color ya puesto en su filamento. Abre en Bambu Studio, OrcaSlicer, ElegooSlicer, Anycubic Slicer Next y Flash Studio. También baja STL por color.

Lo que no sea de los colores elegidos se pinta con el más parecido, sin dejar huecos, y si el dibujo pide más filamentos de los que tiene la impresora, los que sobran se juntan con el más parecido (el 3MF nunca pide un filamento que no existe). Se puede elegir qué color es la base y cuál el borde (de entrada el borde va del mismo color que la base), quitar el reborde para que el logo sobresalga de la base, quitar un color (por ejemplo el contorno negro) para que lo demás resalte, subir un color en relieve, hacerlo de una o de dos caras, dejar un hueco cerrado para meter un NFC (dice en qué capa poner la pausa) y llenar la cama con copias. La imagen no sale del navegador.

## Mi PC en el iPhone

Programa aparte, para Windows: ver los monitores, abrir programas y preparar impresiones desde el iPhone. Está en `control-pc/`; instrucciones en [control-pc/LEEME.md](control-pc/LEEME.md).

## Cómo actualizar la página

La página se publica con GitHub Pages desde la rama `main`, en la carpeta raíz.

- **Si Claude tiene acceso al repositorio:** Claude sube los cambios y la página se actualiza sola en uno o dos minutos.
- **A mano:** en GitHub entra al repositorio, toca **Add file → Upload files**, arrastra el `index.html` nuevo y toca **Commit changes**.

## Archivos

- `index.html`: todo el programa, con sus dos pestañas (cajas y llaveros). Lo de llaveros va entre las marcas `LLAVEROS:` y trae adentro [Clipper](http://www.angusj.com) 6.4.2 (versión JavaScript, licencia Boost), JSBN de Tom Wu y [earcut](https://github.com/mapbox/earcut) 2.2.4 (licencia ISC); ver `LICENSE-llaveros.txt`.
- `llaveros/index.html`: solo manda a la pestaña de llaveros (para que la dirección vieja siga sirviendo).
- `pruebas/llaveros.mjs`: prueba del programa de llaveros sin navegador (`node pruebas/llaveros.mjs`).
- `jspdf.umd.min.js`: copia de [jsPDF](https://github.com/parallax/jsPDF) 2.5.1 (licencia MIT, ver `LICENSE-jspdf.txt`). Se usa si no carga desde internet.
- `control-pc/`: el programa «Mi PC en el iPhone» (Python). Pruebas: `pruebas/test_control_pc.py`, `pruebas/control_pc_iphone.mjs` y, en Windows, `.github/workflows/control-pc.yml`.

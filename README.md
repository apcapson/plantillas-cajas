# Plantillas de cajas

**Página:** https://apcapson.github.io/plantillas-cajas/

Programa para diseñar cajas de papel (200/250 g) y descargar la plantilla en PDF lista para imprimir en hoja carta, dividida en partes.

Cada persona que entra arma su propia caja. Lo que cambia se queda guardado solo en su navegador, así que nadie ve ni modifica el diseño de otra persona.

## Cómo actualizar la página

La página se publica con GitHub Pages desde la rama `main`, en la carpeta raíz.

- **Si Claude tiene acceso al repositorio:** Claude sube los cambios y la página se actualiza sola en uno o dos minutos.
- **A mano:** en GitHub entra al repositorio, toca **Add file → Upload files**, arrastra el `index.html` nuevo y toca **Commit changes**.

## Archivos

- `index.html`: todo el programa.
- `jspdf.umd.min.js`: copia de [jsPDF](https://github.com/parallax/jsPDF) 2.5.1 (licencia MIT, ver `LICENSE-jspdf.txt`). Se usa si no carga desde internet.

# Mi PC en el iPhone

Desde el iPhone ves tus monitores en vivo, usas el mouse y el teclado, abres programas y mandas modelos 3D directo a tu laminador. Es para Windows 10 u 11.

## Instalar (una sola vez)

1. Descarga y descomprime la carpeta `control-pc` en un lugar fijo, por ejemplo Documentos.
2. Abre **ABRIR.bat**. La primera vez instala lo que falta (Python incluido) y tarda un par de minutos.
3. Si Windows pregunta por el firewall, marca **Redes privadas** y toca **Permitir**.
4. Se abre una página con un cuadro QR. Apúntale con la cámara del iPhone y abre el enlace en Safari.
5. En Safari toca **Compartir → Agregar a inicio**. Te queda como una app. La primera vez que la abras así puede pedirte el código que sale en la PC.

Para que se abra solo al prender la PC, abre **ABRIR SIEMPRE CON WINDOWS.bat**. Ábrelo otra vez para quitarlo.

## Usarlo fuera de tu casa

Instala [Tailscale](https://tailscale.com/download) (gratis para uso personal) en la PC y en el iPhone, con la misma cuenta. Vuelve a abrir ABRIR.bat y escanea el segundo QR, el que dice «Desde donde sea». Va cifrado. **No abras puertos en tu módem.**

## Cómo se maneja

| Modo | Qué hace |
|---|---|
| Tocar | Toque = clic, dos toques = doble clic, dejar el dedo = clic derecho, deslizar = mover la vista |
| Arrastrar | Arrastra con clic izquierdo. En el laminador gira la vista o mueve piezas |
| Derecho | Clic derecho. En el laminador mueve la vista |
| Rueda | Desliza arriba o abajo para subir, bajar o acercar |

Con dos dedos siempre acercas y mueves la imagen. Al acercar, la PC manda ese pedazo con más detalle.

**Imprimir:** pestaña Impresiones → *Mandar modelo a la PC* → elige el archivo → *Abrir en…*. Te lleva solo a la ventana del laminador. Para laminar: Teclado → *Laminar placa*. Los modelos quedan en Documentos, carpeta «Impresiones iPhone».

## Seguridad

- Quien tenga el código puede manejar tu PC. Para cambiarlo y sacar a todos, cierra el programa y, en una ventana de comandos dentro de esta carpeta, escribe `ABRIR.bat --codigo-nuevo`.
- Solo acepta conexiones de tu red y de Tailscale. A los 8 códigos malos bloquea ese aparato 5 minutos.
- En el Wi-Fi de casa la conexión no va cifrada. En redes compartidas o ajenas usa siempre la dirección de Tailscale.

## Lo que no puede hacer

- Ver ni tocar la pantalla de bloqueo o los avisos de administrador («¿Quieres permitir que esta aplicación…?»): Windows no lo permite.
- Despertar la PC si está suspendida. Mientras el programa está abierto evita que se suspenda sola.
- Pasar sonido.

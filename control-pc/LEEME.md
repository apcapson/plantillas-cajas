# Mi PC en el iPhone

Desde el iPhone ves tus monitores en vivo, usas el mouse y el teclado, abres programas y mandas modelos 3D directo a tu laminador. Es para Windows 10 u 11.

## Instalar (una sola vez)

1. En la PC, instala [Tailscale](https://tailscale.com/download/windows) (gratis para uso personal) e inicia sesión.
2. En el iPhone, instala Tailscale desde la App Store, entra con **la misma cuenta** y acepta el permiso de VPN.
3. Descarga y descomprime la carpeta `control-pc` en un lugar fijo de la PC, por ejemplo Documentos.
4. Abre **ABRIR.bat**. La primera vez instala lo que falta (Python incluido) y tarda un par de minutos.
5. Si Windows pregunta por el firewall, marca **Redes privadas** y toca **Permitir**.
6. Se abre una página con un cuadro QR. Apúntale con la cámara del iPhone y abre el enlace en Safari.
7. En Safari toca **Compartir → Agregar a inicio**. Te queda como una app. La primera vez que la abras así puede pedirte el código que sale en la PC.

Desde la primera vez que abres ABRIR.bat queda puesto para arrancar solo, en segundo plano, cada vez que entras a Windows. Si mueves la carpeta, abre ABRIR.bat una vez desde el lugar nuevo. 

## El iconito junto al reloj

El programa no tiene ventana. Solo se ve su iconito morado y rosa junto al reloj (si no aparece, toca la flechita **^**). Con clic derecho puedes ver el QR, quitar o poner **Arrancar con Windows** y **Apagar** el programa. Para volver a prenderlo, abre ABRIR.bat.

## En casa y fuera de casa

Con Tailscale usas siempre la misma dirección y el mismo ícono. En tu casa normalmente se conecta directo por tu Wi-Fi; fuera, va por internet. Siempre va cifrado. **No abras puertos en tu módem.**

Si la app dice que no encuentra la PC, casi siempre es que Tailscale se apagó en el iPhone: ábrelo y préndelo.

Sin Tailscale también funciona, pero solo en el Wi-Fi de tu casa.

## Cómo se maneja

| Modo | Qué hace |
|---|---|
| Tocar | Toque = clic, dos toques = doble clic, dejar el dedo = clic derecho, deslizar = mover la vista |
| Mouse | Desliza para mover la flechita con precisión y toca para hacer clic. Sirve para botones chiquitos |
| Arrastrar | Arrastra con clic izquierdo. En el laminador gira la vista o mueve piezas |
| Derecho | Clic derecho. En el laminador mueve la vista |
| Rueda | Desliza arriba o abajo para subir, bajar o acercar |

Con dos dedos siempre acercas y mueves la imagen. Al acercar, la PC manda ese pedazo con más detalle.

**Pantalla completa:** el botón de las esquinas esconde los controles y gira la imagen para llenar el iPhone, aunque tengas bloqueado el giro. El botón de los tres puntos los regresa.

**Atajos:** en Teclado hay botones para maximizar la ventana, pasarla a otro monitor, volumen, pausa, copiar, pegar y más.

**Imprimir:** pestaña Impresiones → *Mandar modelo a la PC* → elige el archivo → *Abrir en…*. Te lleva solo a la ventana del laminador. Para laminar: Teclado → *Laminar placa*. Los modelos quedan en Documentos, carpeta «Impresiones iPhone».

## Seguridad

- Quien tenga el código puede manejar tu PC. Para cambiarlo y sacar a todos, apaga el programa desde su iconito y, en una ventana de comandos dentro de esta carpeta, escribe `ABRIR.bat --codigo-nuevo`.
- Solo acepta conexiones de tu red y de Tailscale. A los 8 códigos malos bloquea ese aparato 5 minutos.
- La dirección de Tailscale va cifrada. La de «solo en tu Wi-Fi» no: déjala para emergencias.

## Lo que no puede hacer

- Ver ni tocar la pantalla de bloqueo o los avisos de administrador («¿Quieres permitir que esta aplicación…?»): Windows no lo permite.
- Despertar la PC si está suspendida. Mientras el programa está abierto evita que se suspenda sola.
- Pasar sonido.

"""Mi PC en el iPhone: ver las pantallas, abrir programas y preparar impresiones.

Uso:  python servidor.py              arranca
      python servidor.py --codigo-nuevo   cambia el código (desconecta a todos los celulares)
"""
import asyncio
import ctypes
import hmac
import io
import ipaddress
import json
import logging
import os
import re
import secrets
import socket
import subprocess
import sys
import time
import webbrowser
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import segno
from aiohttp import WSMsgType, web
from PIL import Image

AQUI = Path(__file__).resolve().parent
PUERTO = 8787
LETRAS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I/L
MODELOS = {".stl", ".3mf", ".step", ".stp", ".obj", ".amf"}
TOPE = 1024 ** 3
LAMINADORES = ("bambu studio", "orcaslicer", "orca slicer", "orca-flashforge", "elegooslicer",
               "elegoo slicer", "anycubic slicer", "anycubicslicer", "flash studio", "flashprint",
               "flashforge", "prusaslicer", "cura", "creality print")
MAX_FALLOS, CASTIGO = 8, 300
FPS = 15


def carpeta_datos():
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) if base else Path.home() / ".config") / "MiPCenIPhone"


def codigo_guardado(nuevo=False):
    f = carpeta_datos() / "codigo.txt"
    if not nuevo and f.exists():
        c = f.read_text("ascii").strip()
        if len(c) == 10:
            return c
    c = "".join(secrets.choice(LETRAS) for _ in range(10))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(c, "ascii")
    return c


def limpio(nombre):
    """Nombre de archivo seguro para Windows, o None si no es un modelo 3D."""
    n = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", nombre).strip(" .")
    base, ext = os.path.splitext(n)
    base = base.strip(" .")[:120]
    if ext.lower() not in MODELOS or not base:
        return None
    if re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", base, re.I):
        base = "_" + base
    return base + ext.lower()


def libre(carpeta, nombre):
    p, i = carpeta / nombre, 2
    while p.exists():
        p = carpeta / f"{Path(nombre).stem} ({i}){Path(nombre).suffix}"
        i += 1
    return p


def recorte(mon, v):
    """Zona en pixeles reales del pedazo de monitor que se ve en el celular (0 a 1)."""
    def n(k, d):
        x = float(v.get(k, d))
        return min(1.0, max(0.0, x)) if x == x else d
    x, y = n("x", 0), n("y", 0)
    izq, arr = int(x * mon["width"]), int(y * mon["height"])
    izq, arr = min(izq, mon["width"] - 16), min(arr, mon["height"] - 16)
    an = max(16, min(mon["width"] - izq, round(n("w", 1) * mon["width"])))
    al = max(16, min(mon["height"] - arr, round(n("h", 1) * mon["height"])))
    return {"left": mon["left"] + izq, "top": mon["top"] + arr, "width": an, "height": al}


def monitor_de(mons, x, y):
    for i, m in enumerate(mons):
        if m["left"] <= x < m["left"] + m["width"] and m["top"] <= y < m["top"] + m["height"]:
            return i
    return None


def jpeg(cuadro, ancho, calidad):
    an, al, crudo = cuadro
    im = Image.frombytes("RGB", (an, al), crudo, "raw", "BGRX")
    if ancho < an:
        im = im.resize((ancho, max(1, round(al * ancho / an))), Image.Resampling.BILINEAR, reducing_gap=2)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=calidad)
    return b.getvalue()


class Control:
    def __init__(self, pc, codigo, carpeta):
        self.pc, self.codigo, self.carpeta = pc, codigo, carpeta
        self.pantalla = ThreadPoolExecutor(1)  # la captura vive siempre en el mismo hilo
        self.mouse = ThreadPoolExecutor(1)     # y las teclas salen en orden
        self.fallos = {}
        self.programas = None
        self.candado = asyncio.Lock()

    async def en_pantalla(self, f, *a):
        return await asyncio.get_running_loop().run_in_executor(self.pantalla, f, *a)

    async def en_mouse(self, f, *a):
        return await asyncio.get_running_loop().run_in_executor(self.mouse, f, *a)

    # ---- seguridad ----
    def permitido(self, ip, clave):
        """True si entra, False si el código está mal, None si está castigado."""
        n, hasta = self.fallos.get(ip, (0, 0))
        if hasta > time.monotonic():
            return None
        if hmac.compare_digest(str(clave).upper().encode(), self.codigo.encode()):
            self.fallos.pop(ip, None)
            return True
        n += 1
        self.fallos[ip] = (0, time.monotonic() + CASTIGO) if n >= MAX_FALLOS else (n, 0)
        return False

    @web.middleware
    async def guardia(self, req, handler):
        try:
            ip = ipaddress.ip_address(req.remote or "")
        except ValueError:
            raise web.HTTPForbidden()
        # Solo la red de la casa y Tailscale, aunque alguien abra el puerto en el módem
        if not (ip.is_private or ip in TAILSCALE):
            raise web.HTTPForbidden()
        if req.path.startswith("/api/") and req.path != "/api/ws":
            ok = self.permitido(req.remote, req.headers.get("X-Codigo", ""))
            if ok is None:
                return error(429, "Demasiados intentos. Espera 5 minutos.")
            if not ok:
                return error(401, "Ese código no es. Revísalo en la PC.")
        try:
            r = await handler(req)
        except (OSError, ValueError, TypeError) as e:
            return error(500, str(e) or "La PC no pudo hacerlo")
        if not r.prepared:
            r.headers["Cache-Control"] = "no-store"
            r.headers["X-Content-Type-Options"] = "nosniff"
            r.headers["X-Frame-Options"] = "DENY"
            r.headers["Referrer-Policy"] = "no-referrer"
        return r

    async def get_archivo(self, req):
        return web.FileResponse(AQUI / "web" / ("icono.png" if req.path == "/icono.png" else "index.html"))

    # ---- programas ----
    async def lista_programas(self, otra_vez=False):
        async with self.candado:
            if self.programas is None or otra_vez:
                try:
                    apps, lnk = await asyncio.to_thread(self.pc.programas)
                except Exception:
                    raise OSError("Windows no me dio la lista de programas. Intenta de nuevo.")
                apps = sorted(dict((n, i) for n, i in apps).items(), key=lambda a: a[0].lower())
                lam = {}
                for n, exe in lnk:
                    b = n.lower()
                    if any(k in b for k in LAMINADORES) and not re.search(r"uninstall|desinstalar", b):
                        lam.setdefault(exe.lower(), (n, exe))
                self.programas = apps, sorted(lam.values(), key=lambda a: a[0].lower())
            return self.programas

    async def get_estado(self, req):
        mons = await self.en_pantalla(self.pc.monitores)
        ven = await asyncio.to_thread(self.pc.ventanas)
        return web.json_response({
            "pc": socket.gethostname(), "monitores": mons,
            "ventanas": [{"id": v["id"], "titulo": v["titulo"],
                          "monitor": None if v["min"] else monitor_de(mons, v["x"], v["y"])} for v in ven]})

    async def get_mini(self, req):
        mons = await self.en_pantalla(self.pc.monitores)
        m = mons[numero(req.query.get("m"), len(mons))]

        def foto():
            return jpeg(self.pc.capturar(m), 480, 60)
        return web.Response(body=await self.en_pantalla(foto), content_type="image/jpeg")

    async def get_programas(self, req):
        apps, lam = await self.lista_programas("otra" in req.query)
        return web.json_response({"programas": [n for n, _ in apps], "laminadores": [n for n, _ in lam]})

    async def post_programa(self, req):
        d = await cuerpo(req)
        apps, _ = await self.lista_programas()
        appid = dict(apps).get(d.get("nombre"))
        if not appid:
            return error(404, "No encontré ese programa. Actualiza la lista.")
        await asyncio.to_thread(self.pc.abrir_programa, appid)
        return web.json_response({})

    async def post_ventana(self, req):
        d = await cuerpo(req)
        x, y = await self.en_mouse(self.pc.enfocar, int(d.get("id", 0)))
        mons = await self.en_pantalla(self.pc.monitores)
        return web.json_response({"monitor": monitor_de(mons, x, y) or 0})

    # ---- impresiones ----
    async def get_modelos(self, req):
        fs = [(p, p.stat()) for p in self.carpeta.iterdir() if p.is_file() and p.suffix.lower() in MODELOS]
        fs.sort(key=lambda a: -a[1].st_mtime)
        return web.json_response({"carpeta": str(self.carpeta), "modelos": [
            {"nombre": p.name, "bytes": s.st_size, "fecha": s.st_mtime} for p, s in fs[:200]]})

    async def put_modelo(self, req):
        nombre = limpio(req.query.get("nombre", ""))
        if not nombre:
            return error(400, "Solo recibo modelos 3D: STL, 3MF, STEP, OBJ o AMF.")
        if (req.content_length or 0) > TOPE:
            return error(413, "El archivo pesa más de 1 GB.")
        tmp = self.carpeta / (secrets.token_hex(8) + ".subiendo")
        try:
            total = 0
            with open(tmp, "wb") as f:
                async for trozo in req.content.iter_chunked(1 << 18):
                    total += len(trozo)
                    if total > TOPE:
                        return error(413, "El archivo pesa más de 1 GB.")
                    f.write(trozo)
            if not total:
                return error(400, "El archivo llegó vacío.")
            destino = libre(self.carpeta, nombre)
            tmp.rename(destino)
        finally:
            tmp.unlink(missing_ok=True)
        return web.json_response({"nombre": destino.name})

    async def post_laminar(self, req):
        d = await cuerpo(req)
        _, lam = await self.lista_programas()
        exe = dict(lam).get(d.get("laminador"))
        nombre = str(d.get("nombre", ""))
        p = self.carpeta / nombre
        if not exe:
            return error(404, "No encontré ese laminador en la PC.")
        # Tiene que ser uno de la carpeta: así no se cuela una ruta con ".."
        if nombre not in os.listdir(self.carpeta) or p.suffix.lower() not in MODELOS:
            return error(404, "Ese archivo ya no está.")
        await asyncio.to_thread(self.pc.abrir_con, exe, p)
        return web.json_response({})

    # ---- pantalla en vivo ----
    async def ws(self, req):
        ws = web.WebSocketResponse(heartbeat=15, max_msg_size=65536, compress=False)
        await ws.prepare(req)
        try:
            d = await ws.receive_json(timeout=10)
            ok = isinstance(d, dict) and self.permitido(req.remote, d.get("codigo", ""))
        except (TypeError, ValueError, asyncio.TimeoutError):
            ok = False
        if not ok:
            await ws.close(code=4001)
            return ws
        s = {"vista": None, "listo": asyncio.Event(), "version": 0, "mons": await self.en_pantalla(self.pc.monitores)}
        s["listo"].set()
        apretados = set()
        tarea = asyncio.create_task(self.transmitir(ws, s))
        try:
            async for m in ws:
                if m.type != WSMsgType.TEXT:
                    continue
                try:
                    await self.orden(json.loads(m.data), s, apretados)
                except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
                    await ws.send_json({"error": str(e) if isinstance(e, OSError) else "No entendí esa orden"})
        except ConnectionError:
            pass
        finally:
            tarea.cancel()
            for b in apretados:  # que no se quede un botón apretado si se corta
                try:
                    await self.en_mouse(self.pc.boton, b, False)
                except OSError:
                    pass
        return ws

    async def orden(self, d, s, apretados):
        t = d["t"]
        if t == "ok":
            s["listo"].set()
        elif t == "vista":
            recorte(s["mons"][numero(d["m"], len(s["mons"]))], d)  # si viene mal, truena aquí
            d["px"] = int(d.get("px", 1200))
            s["vista"] = d
            s["version"] += 1
        elif t in ("mover", "clic", "boton", "rueda"):
            if "x" in d:
                m = s["mons"][numero(d["m"], len(s["mons"]))]
                x = m["left"] + min(m["width"] - 1, max(0, int(d["x"] * m["width"])))
                y = m["top"] + min(m["height"] - 1, max(0, int(d["y"] * m["height"])))
                await self.en_mouse(self.pc.mover, x, y)
            if t == "rueda":
                await self.en_mouse(self.pc.rueda, max(-1200, min(1200, int(d["d"]))))
            elif t in ("clic", "boton"):
                b = d["b"]
                if b not in ("left", "right", "middle"):
                    raise ValueError
                if t == "clic":
                    await self.en_mouse(self.pc.boton, b, True)
                    await self.en_mouse(self.pc.boton, b, False)
                else:
                    (apretados.add if d["abajo"] else apretados.discard)(b)
                    await self.en_mouse(self.pc.boton, b, bool(d["abajo"]))
        elif t == "texto":
            await self.en_mouse(self.pc.texto, str(d["v"])[:5000])
        elif t == "teclas":
            await self.en_mouse(self.pc.teclas, str(d["v"])[:40])

    async def transmitir(self, ws, s):
        """Manda solo el pedazo que se ve, y solo cuando algo cambió."""
        huella = version = None
        cursor = None
        while not ws.closed:
            inicio = time.monotonic()
            v = s["vista"]
            if v and s["listo"].is_set():
                try:
                    nv = s["version"]
                    mon = s["mons"][int(v["m"])]
                    z = recorte(mon, v)
                    ancho = max(160, min(2600, v["px"]))
                    cuadro = await self.en_pantalla(self.pc.capturar, z)
                    h = await asyncio.to_thread(zlib.crc32, cuadro[2])
                    c = self.pc.cursor()
                    pos = None
                    if c and monitor_de([mon], *c) == 0:
                        pos = [(c[0] - mon["left"]) / mon["width"], (c[1] - mon["top"]) / mon["height"]]
                    if h != huella or nv != version:
                        img = await asyncio.to_thread(jpeg, cuadro, ancho, 72)
                        cab = json.dumps({"m": int(v["m"]), "cursor": pos,
                                          "x": (z["left"] - mon["left"]) / mon["width"],
                                          "y": (z["top"] - mon["top"]) / mon["height"],
                                          "w": z["width"] / mon["width"], "h": z["height"] / mon["height"]}).encode()
                        s["listo"].clear()
                        await ws.send_bytes(len(cab).to_bytes(4, "big") + cab + img)
                        huella, version = h, nv
                    elif pos != cursor:
                        await ws.send_json({"cursor": pos})
                    cursor = pos
                except ConnectionError:
                    return
                except Exception:
                    # pantalla bloqueada, aviso de administrador o monitor desconectado
                    if ws.closed:
                        return
                    await ws.send_json({"error": "Windows no deja ver la pantalla ahora. Puede estar bloqueada o pidiendo permiso de administrador."})
                    await asyncio.sleep(1.5)
                    s["mons"] = await self.en_pantalla(self.pc.monitores) or s["mons"]
                    huella = None
            await asyncio.sleep(max(0.005, 1 / FPS - (time.monotonic() - inicio)))

    def app(self):
        self.carpeta.mkdir(parents=True, exist_ok=True)
        a = web.Application(middlewares=[self.guardia], client_max_size=1 << 20)
        a.router.add_get("/", self.get_archivo)
        a.router.add_get("/icono.png", self.get_archivo)
        a.router.add_get("/api/estado", self.get_estado)
        a.router.add_get("/api/mini", self.get_mini)
        a.router.add_get("/api/programas", self.get_programas)
        a.router.add_post("/api/programa", self.post_programa)
        a.router.add_post("/api/ventana", self.post_ventana)
        a.router.add_get("/api/modelos", self.get_modelos)
        a.router.add_put("/api/modelo", self.put_modelo)
        a.router.add_post("/api/laminar", self.post_laminar)
        a.router.add_get("/api/ws", self.ws)
        return a


def error(estado, texto):
    return web.json_response({"error": texto}, status=estado)


def numero(v, tope):
    n = int(v)
    if not 0 <= n < tope:
        raise ValueError("Ese monitor no está conectado")
    return n


async def cuerpo(req):
    d = await req.json()
    if not isinstance(d, dict):
        raise ValueError("Pedido inválido")
    return d


TAILSCALE = ipaddress.ip_network("100.64.0.0/10")


def ips_tailscale(todas):
    ts = [i for i in todas if ipaddress.ip_address(i) in TAILSCALE]
    exe = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tailscale" / "tailscale.exe"
    if not ts and exe.exists():
        try:
            r = subprocess.run([str(exe), "ip", "-4"], capture_output=True, text=True, timeout=8,
                               creationflags=0x08000000)
            ts = [i for i in r.stdout.split() if r.returncode == 0 and ipaddress.ip_address(i) in TAILSCALE]
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return ts[:1]


def direcciones():
    """(ip de Tailscale o None, ip de la casa o None)"""
    casa = None
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))  # no manda nada: solo pregunta por cuál red saldría
            casa = s.getsockname()[0]
        except OSError:
            pass
    try:
        todas = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        todas = []
    ts = ips_tailscale(todas)
    if casa and ipaddress.ip_address(casa) in TAILSCALE:
        casa = None
    return (ts[0] if ts else None), casa


def hoja_conectar(codigo, ts, casa):
    def qr(ip):
        return (segno.make(f"http://{ip}:{PUERTO}/#{codigo}", error="m").svg_inline(scale=7, border=2)
                + f"<p>http://{ip}:{PUERTO}</p>")
    if ts:
        cuerpo = ("<h2>Sirve en tu casa y fuera de ella</h2><p>Ten Tailscale prendido en el iPhone, "
                  "apunta la cámara al cuadro y abre el enlace en Safari.</p>" + qr(ts))
        if casa:
            cuerpo += ("<details><summary>Si un día Tailscale falla, usa este otro (solo en tu Wi-Fi)</summary>"
                       + qr(casa) + "</details>")
    else:
        cuerpo = ("<h2>Para usarlo en tu casa y fuera de ella</h2><ol>"
                  '<li>Instala <a href="https://tailscale.com/download/windows">Tailscale en esta PC</a> e inicia sesión.</li>'
                  "<li>Instala Tailscale en el iPhone desde la App Store y entra con la misma cuenta.</li>"
                  "<li>Abre ABRIR.bat otra vez. Aquí saldrá el cuadro que sirve en todos lados.</li></ol>")
        cuerpo += ("<h2>Mientras tanto, solo en tu Wi-Fi</h2><p>Apunta la cámara al cuadro y abre el enlace en Safari.</p>"
                   + qr(casa)) if casa else "<p>La PC no está conectada a ninguna red.</p>"
    f = carpeta_datos() / "conectar.html"
    f.write_text(f"""<!doctype html><html lang="es"><meta charset="utf-8"><title>Conecta tu iPhone</title>
<style>body{{font:18px/1.5 system-ui;margin:0;padding:48px;max-width:760px;background:#fff;color:#24121f}}h1{{font-size:40px;line-height:1.15;margin:0}}
h2{{font-size:22px;margin:32px 0 6px}}p{{margin:0 0 8px}}a,summary{{color:#b80d58}}summary{{cursor:pointer;margin:16px 0}}b{{font-size:32px;letter-spacing:.08em;color:#b80d58}}</style>
<h1>Conecta tu iPhone</h1>{cuerpo}
<h2>Código, por si te lo pide</h2><p><b>{codigo[:5]} {codigo[5:]}</b></p>
<p>Quien tenga este código puede manejar tu PC. No lo compartas ni lo muestres en videos.</p></html>""", "utf-8")
    return f


SIN_VENTANA = 0x08000000  # que PowerShell no parpadee en la pantalla
PS_ACCESO = "$f=[Environment]::GetFolderPath('Startup')+'\\Mi PC en el iPhone.lnk';"
PS_PONER = PS_ACCESO + (
    "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($f);"
    "$s.TargetPath=$env:MIPC_EXE;$s.Arguments=[char]34+$env:MIPC_PY+[char]34+' --callado';"
    "$s.WorkingDirectory=$env:MIPC_DIR;$s.WindowStyle=1;$s.Save()")
PS_QUITAR = PS_ACCESO + "if(Test-Path $f){Remove-Item $f}"


def sin_arranque():
    return carpeta_datos() / "sin-arranque.txt"


def arrancar_con_windows():
    """Pone, actualiza (si moviste la carpeta) o quita el acceso directo que lo abre al entrar a Windows."""
    try:
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        PS_QUITAR if sin_arranque().exists() else PS_PONER],
                       env={**os.environ, "MIPC_EXE": str(Path(sys.executable).with_name("pythonw.exe")),
                            "MIPC_PY": str(AQUI / "servidor.py"), "MIPC_DIR": str(AQUI)},
                       capture_output=True, timeout=30, creationflags=SIN_VENTANA, check=True)
    except (OSError, subprocess.SubprocessError):
        logging.exception("arranque con Windows")


def icono_del_reloj(codigo):
    """El iconito junto al reloj: es lo único que se ve del programa."""
    import pystray

    def conectar():
        webbrowser.open(hoja_conectar(codigo, *direcciones()).as_uri())

    def cambiar_arranque():
        if sin_arranque().exists():
            sin_arranque().unlink()
        else:
            sin_arranque().write_text("no")
        arrancar_con_windows()

    def salir(icono):
        icono.visible = False
        os._exit(0)

    return pystray.Icon("mipc", Image.open(AQUI / "web" / "icono.png"), "Mi PC en el iPhone: funcionando", pystray.Menu(
        pystray.MenuItem("Conectar un iPhone (ver QR)", conectar, default=True),
        pystray.MenuItem("Arrancar con Windows", cambiar_arranque, checked=lambda _: not sin_arranque().exists()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Apagar", salir)))


def avisar(texto):
    ctypes.windll.user32.MessageBoxW(None, texto, "Mi PC en el iPhone", 0x40 | 0x10000)


def main():
    if sys.platform != "win32":
        sys.exit("Este programa es para Windows.")
    callado, nuevo = "--callado" in sys.argv, "--codigo-nuevo" in sys.argv
    carpeta_datos().mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=carpeta_datos() / "registro.txt", filemode="w", encoding="utf-8",
                        level=logging.WARNING, format="%(asctime)s %(message)s")
    try:
        prender(callado, nuevo)
    except Exception:
        logging.exception("no arrancó")
        if not callado:
            avisar(f"No pude arrancar. El detalle quedó en:\n{carpeta_datos() / 'registro.txt'}")
        os._exit(1)


def prender(callado, nuevo):
    from windows_pc import PC
    arrancar_con_windows()
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex(("127.0.0.1", PUERTO)) == 0:
            if nuevo:
                avisar("Para cambiar el código, primero apaga el programa desde su iconito junto al reloj.")
            elif not callado:
                webbrowser.open(hoja_conectar(codigo_guardado(), *direcciones()).as_uri())
            return
    codigo = codigo_guardado(nuevo)
    pc = PC()
    pc.no_dormir()

    async def crear():
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            docs = Path(os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0]))
        app = Control(pc, codigo, docs / "Impresiones iPhone").app()

        async def listo(_):
            icono_del_reloj(codigo).run_detached()
            if not callado:
                webbrowser.open(hoja_conectar(codigo, *direcciones()).as_uri())
        app.on_startup.append(listo)
        return app

    web.run_app(crear(), host="0.0.0.0", port=PUERTO, print=None, access_log=None)
    os._exit(0)


if __name__ == "__main__":
    main()

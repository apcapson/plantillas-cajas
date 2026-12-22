"""Una PC de mentira con 3 monitores, para probar sin Windows.
   python pruebas/pc_de_mentira.py  ->  http://127.0.0.1:8787  código PRUEBAPRUE"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "control-pc"))
from aiohttp import web  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import servidor  # noqa: E402

CODIGO = "PRUEBAPRUE"


class PCFalsa:
    MONS = [dict(left=-1080, top=-300, width=1080, height=1920), dict(left=0, top=0, width=2560, height=1440),
            dict(left=2560, top=200, width=1920, height=1080)]

    def __init__(self):
        self.hechos, self.pos, self.falla = [], (1200, 700), False
        self.vs = [dict(id=1, titulo="Llavero dragón.3mf - Bambu Studio", x=1000, y=700, min=False),
                   dict(id=2, titulo="WhatsApp", x=-500, y=100, min=False), dict(id=3, titulo="Spotify", x=-32000, y=-32000, min=True)]
        self.fotos = []
        for i, m in enumerate(self.MONS):
            im = Image.new("RGB", (m["width"], m["height"]), ["#244", "#dfe3e6", "#446"][i])
            d = ImageDraw.Draw(im)
            for x in range(0, m["width"], 160):
                d.line((x, 0, x, m["height"]), fill="#9aa")
            for y in range(0, m["height"], 160):
                d.line((0, y, m["width"], y), fill="#9aa")
            d.rectangle((m["width"] // 3, m["height"] // 3, m["width"] // 2, m["height"] // 2), fill="#e0156f")
            d.text((200, 180), f"Monitor {i + 1}", fill="#fa0", font_size=120)
            self.fotos.append(im)

    def monitores(self):
        return self.MONS

    def capturar(self, z):
        if self.falla:
            raise OSError("bloqueada")
        i = servidor.monitor_de(self.MONS, z["left"], z["top"])
        m = self.MONS[i]
        x, y = z["left"] - m["left"], z["top"] - m["top"]
        c = self.fotos[i].crop((x, y, x + z["width"], y + z["height"]))
        return z["width"], z["height"], c.tobytes("raw", "BGRX")

    def cursor(self):
        return self.pos

    def mover(self, x, y):
        self.pos = (x, y)
        self.hechos.append(("mover", x, y))

    def boton(self, b, abajo):
        self.hechos.append(("boton", b, abajo))

    def rueda(self, d):
        self.hechos.append(("rueda", d))

    def texto(self, t):
        self.hechos.append(("texto", t))

    def teclas(self, t):
        self.hechos.append(("teclas", t))

    def programas(self):
        return ([("Bambu Studio", "b"), ("ElegooSlicer", "e"), ("Bloc de notas", "n"), ("WhatsApp", "w")],
                [("Bambu Studio", r"C:\b\bambu-studio.exe"), ("Uninstall Bambu Studio", r"C:\b\un.exe"),
                 ("ElegooSlicer", r"C:\e\elegoo-slicer.exe"), ("Word", r"C:\w.exe")])

    def abrir_programa(self, i):
        self.hechos.append(("abrir", i))
        self.vs = self.vs + [dict(id=90, titulo="Sin título: Bloc de notas", x=3000, y=600, min=False)]

    def abrir_con(self, exe, p):
        self.hechos.append(("laminar", exe, p.name))
        self.vs = self.vs + [dict(id=91, titulo=p.name + " - Bambu Studio", x=900, y=600, min=False)]

    def ventanas(self):
        return self.vs

    def enfocar(self, h):
        v = next((v for v in self.vs if v["id"] == h), None)
        if not v:
            raise ValueError("Esa ventana ya se cerró")
        return v["x"], v["y"]


if __name__ == "__main__":
    async def crear():
        return servidor.Control(PCFalsa(), CODIGO, Path(tempfile.mkdtemp())).app()
    web.run_app(crear(), host="127.0.0.1", port=8787)

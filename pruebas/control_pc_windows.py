"""Prueba en Windows de verdad contra ABRIR.bat ya corriendo: mueve el mouse, escribe y abre programas."""
import asyncio
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "control-pc"))
import aiohttp  # noqa: E402
from windows_pc import PC, user32  # noqa: E402

URL = "http://127.0.0.1:8787"


async def main():
    codigo = (Path(os.environ["LOCALAPPDATA"]) / "MiPCenIPhone" / "codigo.txt").read_text().strip()
    pc = PC()
    async with aiohttp.ClientSession(headers={"X-Codigo": codigo}) as s:
        async def pedir(m, r, **k):
            async with s.request(m, URL + "/api/" + r, **k) as x:
                assert x.status == 200, (r, x.status, await x.text())
                return await x.json()
        e = await pedir("GET", "estado")
        print("monitores", e["monitores"])
        m = e["monitores"][0]
        t = time.monotonic()
        p = await pedir("GET", "programas")
        print(len(p["programas"]), "programas en", round(time.monotonic() - t, 1), "s", p["programas"][:8], p["laminadores"])
        assert len(p["programas"]) > 5
        ws = await s.ws_connect(URL + "/api/ws")
        await ws.send_json({"codigo": codigo})
        await ws.send_json({"t": "vista", "m": 0, "px": 800})
        d = (await ws.receive(timeout=10)).data
        assert isinstance(d, bytes) and d[4 + int.from_bytes(d[:4], "big"):][:2] == b"\xff\xd8", d
        for fx, fy in ((0, 0), (.25, .6), (.5, .5), (.9999, .9999)):
            await ws.send_json({"t": "mover", "m": 0, "x": fx, "y": fy})
            await asyncio.sleep(.3)
            quiero = (m["left"] + int(fx * m["width"]), m["top"] + int(fy * m["height"]))
            assert pc.cursor() == quiero, (pc.cursor(), quiero)
        # abre un modelo con un "laminador" (Notepad hace de laminador) y escribe en él
        f = Path(os.environ["TEMP"]) / "modelo ñ.txt"
        f.write_text("")
        pc.abrir_con(r"C:\Windows\System32\notepad.exe", f)
        for _ in range(30):
            await asyncio.sleep(1)
            v = next((v for v in (await pedir("GET", "estado"))["ventanas"] if "modelo" in v["titulo"]), None)
            if v:
                break
        assert v, "no aparece la ventana"
        print("ventana", v)
        await pedir("POST", "ventana", json={"id": v["id"]})
        await asyncio.sleep(1)
        user32.GetForegroundWindow.restype = __import__("ctypes").c_void_p
        assert user32.GetForegroundWindow() == v["id"], "no quedó al frente"
        await ws.send_json({"t": "texto", "v": "Hola ñandú 🐉\nlisto"})
        await ws.send_json({"t": "teclas", "v": "ctrl+s"})
        await asyncio.sleep(2)
        assert f.read_text("utf-8-sig").splitlines() == ["Hola ñandú 🐉", "listo"], f.read_bytes()
        # programa desde la lista
        antes = {v["id"] for v in (await pedir("GET", "estado"))["ventanas"]}
        n = next((n for n in p["programas"] if n in ("Notepad", "Character Map", "WordPad", "Task Manager", "Calculator")), None)
        assert n, p["programas"]
        await pedir("POST", "programa", json={"nombre": n})
        for _ in range(20):
            await asyncio.sleep(1)
            nuevas = [v for v in (await pedir("GET", "estado"))["ventanas"] if v["id"] not in antes]
            if nuevas:
                break
        assert nuevas, n + " no abrió ventana"
        print("abrió", nuevas)
        # ir y venir entre las dos ventanas
        for otra in (nuevas[0]["id"], v["id"], nuevas[0]["id"], v["id"]):
            await pedir("POST", "ventana", json={"id": otra})
            await asyncio.sleep(.7)
            assert user32.GetForegroundWindow() == otra, "no cambió de ventana"
        await ws.send_json({"t": "texto", "v": "!fin"})
        await ws.send_json({"t": "teclas", "v": "ctrl+s"})
        await asyncio.sleep(1.5)
        assert f.read_text("utf-8-sig").splitlines()[-1] == "listo!fin", f.read_bytes()
        r = await s.put(URL + "/api/modelo", params={"nombre": "Dragón.stl"}, data=b"solid x")
        assert r.status == 200
        d = await pedir("GET", "modelos")
        assert (Path(d["carpeta"]) / "Dragón.stl").read_bytes() == b"solid x"
        print("carpeta", d["carpeta"])
    print("TODO BIEN")


try:
    asyncio.run(main())
except BaseException as ex:
    import traceback
    traza = traceback.format_exc()
    print(traza)
    print("::error::" + (traza[-1500:] + repr(ex)).replace("%", "%25").replace("\r", "").replace("\n", "%0A"))
    sys.exit(1)

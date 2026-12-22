import asyncio
import io
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pc_de_mentira import CODIGO, PCFalsa, servidor  # noqa: E402

H = {"X-Codigo": CODIGO}


@pytest.fixture
async def c(aiohttp_client, tmp_path):
    cli = await aiohttp_client(servidor.Control(PCFalsa(), CODIGO, tmp_path / "imp").app())
    cli.carpeta = tmp_path / "imp"
    return cli


@pytest.fixture
def pc(monkeypatch):
    hecho = PCFalsa()
    monkeypatch.setattr(sys.modules[__name__], "PCFalsa", lambda: hecho)
    return hecho


async def conectar(c, codigo=CODIGO):
    ws = await c.ws_connect("/api/ws")
    await ws.send_json({"codigo": codigo})
    return ws


async def cuadro(ws):
    while True:
        m = await ws.receive(timeout=5)
        if isinstance(m.data, bytes):
            n = int.from_bytes(m.data[:4], "big")
            return json.loads(m.data[4:4 + n]), Image.open(io.BytesIO(m.data[4 + n:]))


@pytest.mark.parametrize("metodo,ruta", [("get", "estado"), ("get", "mini?m=0"), ("get", "programas"), ("get", "modelos"),
                                         ("post", "programa"), ("post", "ventana"), ("post", "laminar"), ("put", "modelo?nombre=a.stl")])
async def test_sin_codigo_no_entra(c, metodo, ruta):
    assert (await getattr(c, metodo)("/api/" + ruta)).status == 401


async def test_castigo_por_adivinar(c):
    for _ in range(servidor.MAX_FALLOS):
        assert (await c.get("/api/estado", headers={"X-Codigo": "MAL"})).status == 401
    assert (await c.get("/api/estado", headers=H)).status == 429


async def test_ws_con_codigo_malo(c, pc):
    for malo in ("MAL", None, 5):
        ws = await conectar(c, malo)
        await ws.receive(timeout=5)
        assert ws.close_code == 4001
    assert pc.hechos == []


async def test_estado(c):
    d = await (await c.get("/api/estado", headers=H)).json()
    assert len(d["monitores"]) == 3
    assert [v["monitor"] for v in d["ventanas"]] == [1, 0, None]


async def test_solo_manda_lo_que_se_ve(pc, c):
    ws = await conectar(c)
    await ws.send_json({"t": "vista", "m": 1, "x": .5, "y": .5, "w": .25, "h": .25, "px": 400})
    cab, im = await cuadro(ws)
    assert im.size == (400, 225) and (cab["x"], cab["w"]) == (.5, .25)
    await ws.send_json({"t": "ok"})
    with pytest.raises(asyncio.TimeoutError):  # nada cambió: no gasta red
        await ws.receive(timeout=.5)


async def test_pantalla_bloqueada_avisa_y_se_recupera(pc, c):
    pc.falla = True
    ws = await conectar(c)
    await ws.send_json({"t": "vista", "m": 0})
    assert "bloqueada" in (await ws.receive_json(timeout=5))["error"]
    pc.falla = False
    assert (await cuadro(ws))[0]["m"] == 0


async def test_clic_en_monitor_a_la_izquierda(pc, c):
    ws = await conectar(c)
    await ws.send_json({"t": "clic", "b": "left", "m": 0, "x": .5, "y": .5})
    await ws.send_json({"t": "texto", "v": "hola ñ"})
    await asyncio.sleep(.2)
    assert pc.hechos == [("mover", -540, 660), ("boton", "left", True), ("boton", "left", False), ("texto", "hola ñ")]


async def test_suelta_el_boton_si_se_corta(pc, c):
    ws = await conectar(c)
    await ws.send_json({"t": "boton", "b": "left", "abajo": True, "m": 1, "x": .5, "y": .5})
    await ws.close()
    await asyncio.sleep(.3)
    assert pc.hechos[-1] == ("boton", "left", False)


async def test_ordenes_malas_no_tumban(pc, c):
    ws = await conectar(c)
    for d in ({"t": "clic", "b": "x"}, {"t": "vista", "m": 9}, {"t": "vista", "m": 0, "x": "a"}, [], 3, {"t": "vista", "m": 0, "px": None}):
        await ws.send_json(d)
        assert "error" in await ws.receive_json(timeout=5)
    await ws.send_json({"t": "teclas", "v": "ctrl+r"})
    await asyncio.sleep(.2)
    assert pc.hechos == [("teclas", "ctrl+r")]


async def test_subir_y_abrir_en_laminador(pc, c):
    for esperado in ("Dragón.stl", "Dragón (2).stl"):
        r = await c.put("/api/modelo", params={"nombre": "Dragón.STL"}, data=b"solid", headers=H)
        assert (await r.json())["nombre"] == esperado
    r = await c.post("/api/laminar", json={"nombre": "Dragón.stl", "laminador": "Bambu Studio"}, headers=H)
    assert r.status == 200 and pc.hechos == [("laminar", r"C:\b\bambu-studio.exe", "Dragón.stl")]
    d = await (await c.get("/api/programas", headers=H)).json()
    assert d["laminadores"] == ["Bambu Studio", "ElegooSlicer"]


async def test_no_se_sale_de_la_carpeta(pc, c):
    fuera = c.carpeta.parent / "x.stl"
    fuera.write_bytes(b"1")
    for n in ("../x.stl", str(fuera), "", ".."):
        assert (await c.post("/api/laminar", json={"nombre": n, "laminador": "Bambu Studio"}, headers=H)).status == 404
    assert (await c.put("/api/modelo", params={"nombre": "../../y.stl"}, data=b"1", headers=H)).status == 200
    assert not (c.carpeta.parent / "y.stl").exists() and pc.hechos == []


@pytest.mark.parametrize("n", ["virus.exe", "a.stl.bat", ".stl", "", "a.lnk"])
async def test_solo_modelos(c, n):
    assert (await c.put("/api/modelo", params={"nombre": n}, data=b"1", headers=H)).status == 400
    assert list(c.carpeta.iterdir()) == []


async def test_vacio_no_se_guarda(c):
    assert (await c.put("/api/modelo", params={"nombre": "a.stl"}, data=b"", headers=H)).status == 400
    assert list(c.carpeta.iterdir()) == []


async def test_programa_desconocido(pc, c):
    assert (await c.post("/api/programa", json={"nombre": "calc & del"}, headers=H)).status == 404
    assert (await c.post("/api/programa", json={"nombre": "Bloc de notas"}, headers=H)).status == 200
    assert pc.hechos == [("abrir", "n")]


def test_nombres():
    assert servidor.limpio("con.stl") == "_con.stl"
    assert servidor.limpio('a:b*?.3mf') == "a_b__.3mf"


def test_hoja_para_conectar(tmp_path, monkeypatch):
    monkeypatch.setattr(servidor, "carpeta_datos", lambda: tmp_path)
    con = servidor.hoja_conectar(CODIGO, "100.101.1.2", "192.168.1.5").read_text("utf-8")
    assert con.index("100.101.1.2") < con.index("<details>") < con.index("192.168.1.5")
    sin = servidor.hoja_conectar(CODIGO, None, "192.168.1.5").read_text("utf-8")
    assert "tailscale.com/download" in sin and "http://192.168.1.5" in sin


def test_encuentra_tailscale(tmp_path, monkeypatch):
    monkeypatch.setenv("ProgramFiles", str(tmp_path))
    assert servidor.ips_tailscale(["192.168.1.5", "100.101.1.2"]) == ["100.101.1.2"]
    assert servidor.ips_tailscale(["192.168.1.5", "100.200.1.2"]) == []


async def test_entra_por_tailscale_pero_no_de_internet(tmp_path):
    from aiohttp.test_utils import make_mocked_request
    c = servidor.Control(PCFalsa(), CODIGO, tmp_path)

    async def bien(_):
        return servidor.web.Response()
    for ip, entra in (("100.101.1.2", True), ("192.168.1.5", True), ("8.8.8.8", False)):
        req = make_mocked_request("GET", "/").clone(remote=ip)
        if entra:
            assert (await c.guardia(req, bien)).status == 200
        else:
            with pytest.raises(servidor.web.HTTPForbidden):
                await c.guardia(req, bien)

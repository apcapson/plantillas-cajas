"""En Windows, con el programa ya corriendo: no tiene ventana, el iconito obedece y arranca con Windows."""
import ctypes
import os
import subprocess
import sys
import time
import urllib.request
from ctypes import wintypes as w
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "control-pc"))
from windows_pc import ENUMPROC, PC, user32  # noqa: E402

LNK = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/Mi PC en el iPhone.lnk"
user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
user32.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]


def vivo():
    try:
        return urllib.request.urlopen("http://127.0.0.1:8787/", timeout=2).status == 200
    except OSError:
        return False


def espera(f, que, seg=25):
    fin = time.monotonic() + seg
    while time.monotonic() < fin:
        r = f()
        if r:
            return r
        time.sleep(.4)
    raise AssertionError(que)


def ventanas():
    """(ventana del iconito, ventanas visibles del programa)"""
    salida = subprocess.run(["powershell", "-NoProfile", "-Command",
                             "(Get-CimInstance Win32_Process | ? {$_.CommandLine -like '*servidor.py*' -and $_.Name -like 'python*'}).ProcessId"],
                            capture_output=True, text=True).stdout
    pids, icono, visibles = {int(x) for x in salida.split()}, [], []

    def una(h, _):
        p = w.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value in pids:
            c = ctypes.create_unicode_buffer(200)
            user32.GetClassNameW(h, c, 200)
            if "SystemTrayIcon" in c.value:
                icono.append(h)
            if user32.IsWindowVisible(h):
                visibles.append(c.value)
        return True
    user32.EnumWindows(ENUMPROC(una), 0)
    return icono, visibles


def menu(pc, alto):
    """Abre el menú del iconito y le da clic a la altura pedida (0 a 1)."""
    icono, _ = ventanas()
    assert icono, "no hay iconito"
    pc.mover(400, 400)
    for h in icono:  # son dos ventanas internas y solo una atiende al iconito
        user32.PostMessageW(h, WM_NOTIFY, 0, 0x0205)  # clic derecho
    user32.FindWindowW.restype = w.HWND
    h = espera(lambda: user32.FindWindowW("#32768", None), "no salió el menú")
    time.sleep(.6)
    r = w.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    pc.mover((r.left + r.right) // 2, r.top + round((r.bottom - r.top) * alto))
    time.sleep(.3)
    pc.boton("left", True)
    pc.boton("left", False)
    time.sleep(.5)


def main():
    global WM_NOTIFY
    from pystray._util import win32
    WM_NOTIFY = win32.WM_NOTIFY
    pc = PC()
    assert vivo()
    icono, visibles = espera(lambda: ventanas()[0] and ventanas(), "no salió el iconito")
    assert not visibles, visibles
    assert LNK.exists(), "no quedó en el arranque"
    menu(pc, .44)
    espera(lambda: not LNK.exists(), "el menú no lo quitó del arranque")
    menu(pc, .44)
    espera(LNK.exists, "el menú no lo volvió a poner")
    menu(pc, .87)
    espera(lambda: not vivo(), "Apagar no lo apagó")
    os.startfile(LNK)  # lo mismo que hace Windows al entrar
    espera(vivo, "el acceso directo no lo prendió")
    icono, visibles = espera(lambda: ventanas()[0] and ventanas(), "no salió el iconito")
    assert not visibles, visibles
    reg = (Path(os.environ["LOCALAPPDATA"]) / "MiPCenIPhone" / "registro.txt").read_text("utf-8")
    assert not reg.strip(), reg
    print("SEGUNDO PLANO BIEN")


try:
    main()
except BaseException:
    import traceback
    t = traceback.format_exc()
    print(t)
    print("::error::" + t[-1500:].replace("%", "%25").replace("\r", "").replace("\n", "%0A"))
    sys.exit(1)

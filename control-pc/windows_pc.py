"""Todo lo que toca Windows: pantallas, mouse, teclado, programas y ventanas."""
import ctypes
import json
import os
import subprocess
from ctypes import wintypes as w

import mss

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")

SIN_VENTANA = 0x08000000  # CREATE_NO_WINDOW
SUELTO = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("mouseData", w.DWORD),
                ("dwFlags", w.DWORD), ("time", w.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", w.WORD), ("wScan", w.WORD), ("dwFlags", w.DWORD),
                ("time", w.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _U(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("u", _U)]


ENUMPROC = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
user32.SendInput.argtypes = [w.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = w.UINT
user32.EnumWindows.argtypes = [ENUMPROC, w.LPARAM]
for _n in ("IsWindowVisible", "IsIconic", "IsWindow", "SetForegroundWindow", "GetWindowTextLengthW"):
    getattr(user32, _n).argtypes = [w.HWND]
user32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
user32.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
user32.GetWindowLongW.argtypes = [w.HWND, ctypes.c_int]
user32.GetCursorPos.argtypes = [ctypes.POINTER(w.POINT)]
dwmapi.DwmGetWindowAttribute.argtypes = [w.HWND, w.DWORD, ctypes.c_void_p, w.DWORD]

VK = {
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "enter": 0x0D, "esc": 0x1B,
    "tab": 0x09, "backspace": 0x08, "delete": 0x2E, "space": 0x20, "left": 0x25, "up": 0x26,
    "right": 0x27, "down": 0x28, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "silencio": 0xAD, "bajar": 0xAE, "subir": 0xAF, "pausa": 0xB3,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},
}
EXTENDIDAS = {0x2E, 0x25, 0x26, 0x27, 0x28, 0x24, 0x23, 0x21, 0x22, 0x5B, 0xAD, 0xAE, 0xAF, 0xB3}
BOTON = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010), "middle": (0x0020, 0x0040)}

PS_PROGRAMAS = r"""
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$apps=@(Get-StartApps | Select-Object Name,AppID)
$sh=New-Object -ComObject WScript.Shell
$dirs=@([Environment]::GetFolderPath('CommonPrograms'),[Environment]::GetFolderPath('Programs'))
$lnk=@(Get-ChildItem $dirs -Recurse -Filter *.lnk -ErrorAction SilentlyContinue | ForEach-Object {
  [pscustomobject]@{Name=$_.BaseName;Target=$sh.CreateShortcut($_.FullName).TargetPath} })
@{apps=$apps;lnk=$lnk} | ConvertTo-Json -Depth 4 -Compress
"""


def _enviar(*entradas):
    arr = (INPUT * len(entradas))(*entradas)
    if user32.SendInput(len(arr), arr, ctypes.sizeof(INPUT)) != len(arr):
        raise OSError("Windows no dejó mover el mouse o el teclado (¿está bloqueada la PC?)")


def _mouse(flags, dx=0, dy=0, data=0):
    return INPUT(0, _U(mi=MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, 0)))


def _tecla(vk=0, scan=0, flags=0):
    if vk in EXTENDIDAS:
        flags |= 1
    return INPUT(1, _U(ki=KEYBDINPUT(vk, scan, flags, 0, 0)))


class PC:
    def __init__(self):
        # Coordenadas reales aunque cada monitor tenga su propia escala
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        self._sct = None

    def no_dormir(self):
        """Mientras el programa esté abierto la PC no se suspende sola."""
        kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)

    # ---- pantallas (siempre desde el mismo hilo) ----
    def monitores(self):
        with mss.mss() as s:
            ms = [{k: m[k] for k in ("left", "top", "width", "height")} for m in s.monitors[1:]]
        return sorted(ms, key=lambda m: (m["left"], m["top"]))

    def capturar(self, zona):
        """Devuelve (ancho, alto, bytes BGRX)."""
        try:
            if self._sct is None:
                self._sct = mss.mss()
            f = self._sct.grab(zona)
        except Exception:
            if self._sct is not None:
                self._sct.close()
            self._sct = None  # cambió la pantalla: se abre de nuevo la próxima vez
            raise
        return f.width, f.height, bytes(f.raw)

    def cursor(self):
        p = w.POINT()
        return (p.x, p.y) if user32.GetCursorPos(ctypes.byref(p)) else None

    # ---- mouse y teclado ----
    def mover(self, x, y):
        vx, vy, vw, vh = (user32.GetSystemMetrics(i) for i in (76, 77, 78, 79))
        nx = ((x - vx) * 65536 + 32768) // max(1, vw)
        ny = ((y - vy) * 65536 + 32768) // max(1, vh)
        _enviar(_mouse(0x0001 | 0x8000 | 0x4000, nx, ny))

    def boton(self, cual, abajo):
        _enviar(_mouse(BOTON[cual][0 if abajo else 1]))

    def rueda(self, cuanto):
        _enviar(_mouse(0x0800, data=int(cuanto)))

    def texto(self, t):
        for c in t.replace("\r\n", "\n"):
            if c == "\n":
                _enviar(_tecla(0x0D), _tecla(0x0D, flags=2))
                continue
            crudo = c.encode("utf-16-le")
            for i in range(0, len(crudo), 2):
                u = int.from_bytes(crudo[i:i + 2], "little")
                _enviar(_tecla(scan=u, flags=4), _tecla(scan=u, flags=4 | 2))

    def teclas(self, combo):
        vks = []
        for k in combo.lower().split("+"):
            if k in VK:
                vks.append(VK[k])
            elif len(k) == 1 and k.isascii() and k.isalnum():
                vks.append(ord(k.upper()))
            else:
                raise ValueError("tecla desconocida")
        _enviar(*[_tecla(v) for v in vks], *[_tecla(v, flags=2) for v in reversed(vks)])

    # ---- programas ----
    def programas(self):
        """[(nombre, id de Windows)], [(nombre, ruta exe)]"""
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_PROGRAMAS],
                           capture_output=True, timeout=60, creationflags=SIN_VENTANA)
        d = json.loads(r.stdout.decode("utf-8-sig"))
        apps = [(a["Name"], a["AppID"]) for a in d["apps"] or [] if a.get("Name") and a.get("AppID")]
        lnk = [(a["Name"], a["Target"]) for a in d["lnk"] or [] if (a.get("Target") or "").lower().endswith(".exe")]
        return apps, lnk

    def abrir_programa(self, appid):
        subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + appid])

    def abrir_con(self, exe, archivo):
        subprocess.Popen([exe, str(archivo)], cwd=os.path.dirname(exe), creationflags=SUELTO,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ---- ventanas ----
    def ventanas(self):
        res = []

        def una(h, _):
            n = user32.GetWindowTextLengthW(h)
            if not n or not user32.IsWindowVisible(h) or user32.GetWindowLongW(h, -20) & 0x80:
                return True
            oculta = w.DWORD()
            dwmapi.DwmGetWindowAttribute(h, 14, ctypes.byref(oculta), 4)
            if oculta.value:
                return True
            t = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(h, t, n + 1)
            r = w.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            if t.value != "Program Manager":
                res.append({"id": int(h), "titulo": t.value, "x": (r.left + r.right) // 2,
                            "y": (r.top + r.bottom) // 2, "min": bool(user32.IsIconic(h))})
            return True

        user32.EnumWindows(ENUMPROC(una), 0)
        return res

    def enfocar(self, h):
        if not user32.IsWindow(h):
            raise ValueError("Esa ventana ya se cerró")
        if user32.IsIconic(h):
            user32.ShowWindow(h, 9)
        # Windows solo cede el frente si se acaba de apretar Alt. La tecla 0xE8 (sin uso)
        # en medio evita que Alt active el menú de la ventana y se coma lo que escribas.
        _enviar(_tecla(0x12), _tecla(0xE8), _tecla(0xE8, flags=2), _tecla(0x12, flags=2))
        user32.SetForegroundWindow(h)
        r = w.RECT()
        user32.GetWindowRect(h, ctypes.byref(r))
        return (r.left + r.right) // 2, (r.top + r.bottom) // 2

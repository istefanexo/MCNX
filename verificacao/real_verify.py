# -*- coding: utf-8 -*-
"""Verificacao real do MCNX (itens 1-5 de VERIFICACAO-REAL.md).

Roda o MCNX.exe REAL com HOME/MC_DIR em sandbox (copia temporaria), controla o
WebView2 real por CDP (remoto habilitado so para o teste) e NAO usa mouse/teclado
do desktop do usuario. Idealmente executar via run_hidden_desktop.py (desktop
virtual oculto). A unica acao fora da janela do app e o proprio jogo Bedrock
(UWP via shell), que e monitorado e encerrado pelo PID iniciado no teste.

Regra de tela: nunca posicionar janelas na tela principal. Os monitores sao
detectados via Win32 (EnumDisplayMonitors/GetMonitorInfoW); se existir um
monitor nao primario (secundario), as janelas dos jogos iniciados pelo teste
(Bedrock e javaw) que aparecerem no desktop Default sao movidas para ele com
ShowWindow + SetWindowPos. Sem secundario, nada e movido (desktop oculto fica
como esta) e REPORT["secondary_monitor"] = None.
"""
import ctypes
import ctypes.wintypes as wt
import functools
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import mcnx_ui_kit  # noqa: E402
EVID = ROOT / "verificacao" / "evidencias"
EVID.mkdir(parents=True, exist_ok=True)
T0 = time.time()
REPORT = {
    "run_id": time.strftime("%Y%m%d-%H%M%S"),
    "started": time.strftime("%Y-%m-%d %H:%M:%S"),
    "platform": sys.platform,
    "steps": [],
    "checks": [],
    "errors": [],
    "evidence": [],
}
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
BASE = Path(tempfile.mkdtemp(prefix="mcnx_real_verify_"))
HOME = BASE / "home"
MC = BASE / "mc"
JUNCTIONS = []
REAL_HOME = Path(os.environ["LOCALAPPDATA"]) / "MCNX"
REAL_MC = Path(os.environ["APPDATA"]) / ".minecraft"
MCNX_EXE = ROOT / "MCNX.exe"


def step(name, **data):
    entry = {"t": round(time.time() - T0, 2), "name": name}
    entry.update(data)
    REPORT["steps"].append(entry)
    print("[%6.2fs] %s %s" % (entry["t"], name, json.dumps(data, ensure_ascii=False, default=str)))


def check(name, ok, detail=""):
    REPORT["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print("  %s %s%s" % ("OK " if ok else "FALHOU", name, (" — " + str(detail)[:200]) if detail else ""))
    if not ok:
        REPORT["errors"].append({"check": name, "detail": str(detail)[:400]})


def ps_json(cmd):
    ps = Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    exe = str(ps) if ps.is_file() else "powershell.exe"
    r = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command", cmd],
                       capture_output=True, text=True, timeout=45, creationflags=NO_WINDOW)
    out = (r.stdout or "").strip()
    if not out:
        return []
    try:
        data = json.loads(out)
    except Exception:
        return []
    return data if isinstance(data, list) else [data]


def procs_basic(name):
    return ps_json(
        "Get-Process -Name '%s' -ErrorAction SilentlyContinue | "
        "Select-Object Id,MainWindowTitle,MainWindowHandle,Path | ConvertTo-Json -Compress" % name)


def procs_cim(name):
    return ps_json(
        "Get-CimInstance Win32_Process -Filter \"Name='%s'\" | "
        "Select-Object ProcessId,ParentProcessId,CreationDate,ExecutablePath,CommandLine | ConvertTo-Json -Compress" % name)


def pids_basic(name):
    return {int(p["Id"]) for p in procs_basic(name) if p.get("Id") is not None}


def kill_pids(pids, name):
    killed = []
    for pid in sorted(pids):
        r = subprocess.run(["taskkill", "/PID", str(pid), "/F", "/T"], capture_output=True, text=True,
                           timeout=20, creationflags=NO_WINDOW)
        killed.append({"pid": pid, "rc": r.returncode, "out": (r.stdout or "").strip()[:120]})
    return killed


def wait_no_pids(name, pids, timeout=8.0):
    end = time.time() + timeout
    while time.time() < end:
        cur = pids_basic(name)
        if not (cur & set(pids)):
            return True
        time.sleep(0.3)
    return False


def sha256(path):
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def snapshot_dir(root, max_n=100000):
    out = {}
    try:
        for p in sorted(Path(root).rglob("*")):
            if p.is_file() and len(out) < max_n:
                try:
                    st = p.stat()
                    out[str(p.relative_to(root))] = [st.st_size, int(st.st_mtime)]
                except Exception:
                    pass
    except Exception:
        pass
    return out


def make_junction(link, target):
    link.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                       capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
    if r.returncode != 0:
        raise RuntimeError("mklink /J falhou: %s %s" % (r.stdout, r.stderr))
    JUNCTIONS.append(link)


def remove_junction(link):
    try:
        subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, text=True,
                       timeout=30, creationflags=NO_WINDOW)
    except Exception:
        pass


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def setup_sandbox():
    HOME.mkdir(parents=True)
    MC.mkdir(parents=True)
    for name in ("gui-settings.json", "gui-mods-state.json", "account.json", "accounts.json",
                 "skin.json", "mods-manifest.json", "auth-result.json"):
        src = REAL_HOME / name
        if src.is_file():
            shutil.copy2(src, HOME / name)
    if (REAL_HOME / "cache").is_dir():
        shutil.copytree(REAL_HOME / "cache", HOME / "cache")
    st = json.loads((HOME / "gui-settings.json").read_text(encoding="utf-8"))
    st["lang"] = "pt"
    st["close_on_launch"] = False
    st["last_version"] = "26.3"
    st["theme_mode"] = "dark"
    st["theme_preset"] = "sakura"
    st["custom_themes"] = []
    st["vanilla_mode"] = False
    st["fullscreen"] = False
    st["resolution"] = "default"
    (HOME / "gui-settings.json").write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
    for rel in ("versions/26.3", "versions/fabric-loader-0.20.1-26.3"):
        shutil.copytree(REAL_MC / rel, MC / rel)
    for d in ("mods", "config"):
        if (REAL_MC / d).is_dir():
            shutil.copytree(REAL_MC / d, MC / d)
    for d in ("libraries", "assets", "runtime"):
        if (REAL_MC / d).is_dir():
            make_junction(MC / d, REAL_MC / d)
    (MC / "saves").mkdir(exist_ok=True)
    (MC / "logs").mkdir(exist_ok=True)


def cleanup_sandbox():
    for link in list(JUNCTIONS):
        remove_junction(link)
    for h in list(Path(tempfile.gettempdir()).glob("_MEI*")):
        pass
    try:
        shutil.rmtree(BASE, ignore_errors=True)
    except Exception:
        pass


# ------------------------- captura passiva da janela (PrintWindow) ------------------------- #
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", wt.DWORD)]


MONITORINFOF_PRIMARY = 1
SW_SHOWNOACTIVATE = 4
SW_RESTORE = 9
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010


def _list_monitors():
    """Lista monitores via Win32: [{x,y,w,h,primary}] (area rcMonitor)."""
    u32 = ctypes.windll.user32
    u32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u32.GetMonitorInfoW.restype = wt.BOOL
    mons = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(RECT), wt.LPARAM)
    def cb(hmon, hdc, lprc, lparam):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if u32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcMonitor
            mons.append({"x": int(r.left), "y": int(r.top),
                         "w": int(r.right - r.left), "h": int(r.bottom - r.top),
                         "primary": bool(mi.dwFlags & MONITORINFOF_PRIMARY)})
        return True

    try:
        u32.EnumDisplayMonitors(0, 0, cb, 0)
    except Exception:
        pass
    return mons


def _pick_secondary_monitor(monitors):
    """Primeiro monitor nao primario, ou None se so houver o primario."""
    for m in monitors or []:
        if not m.get("primary"):
            return m
    return None


def _window_rect(hwnd):
    u32 = ctypes.windll.user32
    u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
    r = RECT()
    if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    return {"x": int(r.left), "y": int(r.top), "w": int(r.right - r.left), "h": int(r.bottom - r.top)}


def _move_window_to_monitor(hwnd, mon):
    """Move a janela (de PID iniciado pelo teste) para o monitor secundario."""
    u32 = ctypes.windll.user32
    u32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
    u32.IsIconic.argtypes = [wt.HWND]
    u32.IsZoomed.argtypes = [wt.HWND]
    u32.SetWindowPos.argtypes = [wt.HWND, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, wt.UINT]
    res = {"hwnd": int(hwnd), "ok": False, "from": _window_rect(hwnd), "target": dict(mon or {})}
    if not mon:
        res["error"] = "sem monitor secundario"
        return res
    try:
        # maximizada/minimizada/fullscreen: restaura antes; senao mostra sem roubar foco
        if u32.IsIconic(hwnd) or u32.IsZoomed(hwnd):
            u32.ShowWindow(hwnd, SW_RESTORE)
        else:
            u32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        ok = u32.SetWindowPos(hwnd, 0, int(mon["x"]), int(mon["y"]), int(mon["w"]), int(mon["h"]),
                              SWP_NOZORDER | SWP_NOACTIVATE)
        res["set_window_pos_ok"] = bool(ok)
        res["to"] = _window_rect(hwnd)
        t = res["to"] or {}
        res["ok"] = bool(ok and t and mon["x"] <= t["x"] < mon["x"] + mon["w"]
                         and mon["y"] <= t["y"] < mon["y"] + mon["h"])
    except Exception as exc:
        res["error"] = repr(exc)
    return res


def _move_windows_unique(wins, mon):
    """Move cada hwnd unico de wins para mon; atualiza size/pos no proprio dict."""
    if not mon:
        return []
    moved = []
    seen = set()
    for w in wins:
        hwnd = w.get("hwnd")
        if not hwnd or hwnd in seen:
            continue
        seen.add(hwnd)
        res = _move_window_to_monitor(hwnd, mon)
        moved.append(res)
        t = res.get("to")
        if t:
            w["pos"] = [t["x"], t["y"]]
            w["size"] = [t["w"], t["h"]]
        w["moved_to_secondary"] = bool(res.get("ok"))
    return moved


def _enum_windows_pids(pids, desktop_name=None):
    """Enumera janelas visiveis (passivo) dos PIDs informados, no desktop atual ou no Default."""
    u32 = ctypes.windll.user32
    pids = {int(p) for p in pids}
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, lparam):
        pid = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and u32.IsWindowVisible(hwnd):
            n = u32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(hwnd, buf, n + 1)
            r = RECT()
            u32.GetWindowRect(hwnd, ctypes.byref(r))
            found.append({"hwnd": int(hwnd), "pid": int(pid.value), "title": buf.value,
                          "size": [int(r.right - r.left), int(r.bottom - r.top)]})
        return True

    try:
        if desktop_name:
            hdesk = u32.OpenDesktopW(desktop_name, 0, False, 0x0040)  # DESKTOP_ENUMERATE
            if hdesk:
                try:
                    u32.EnumDesktopWindows(hdesk, cb, 0)
                finally:
                    u32.CloseDesktop(hdesk)
        else:
            u32.EnumWindows(cb, 0)
    except Exception:
        pass
    return found


def _current_desktop_name():
    u32 = ctypes.windll.user32
    k32 = ctypes.windll.kernel32
    try:
        hdesk = u32.GetThreadDesktop(k32.GetCurrentThreadId())
        buf = ctypes.create_unicode_buffer(256)
        needed = wt.DWORD()
        if u32.GetUserObjectInformationW(hdesk, 2, buf, ctypes.sizeof(buf), ctypes.byref(needed)):
            return buf.value
    except Exception:
        pass
    return ""


def _enum_windows_for_exe(exe_name, exclude_pids=None):
    """Enumera janelas visiveis no desktop ATUAL de processos cujo exe tem o nome dado."""
    u32 = ctypes.windll.user32
    k32 = ctypes.windll.kernel32
    exclude = {int(p) for p in (exclude_pids or [])}
    found = []
    want = exe_name.lower()

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, lparam):
        try:
            if not u32.IsWindowVisible(hwnd):
                return True
            pid = wt.DWORD()
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in exclude:
                return True
            hp = k32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not hp:
                return True
            try:
                buf = ctypes.create_unicode_buffer(1024)
                size = wt.DWORD(1024)
                if not k32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(size)):
                    return True
                if os.path.basename(buf.value).lower() != want:
                    return True
                r = RECT()
                u32.GetWindowRect(hwnd, ctypes.byref(r))
                n = u32.GetWindowTextLengthW(hwnd)
                tbuf = ctypes.create_unicode_buffer(n + 1)
                u32.GetWindowTextW(hwnd, tbuf, n + 1)
                found.append({"hwnd": int(hwnd), "pid": int(pid.value), "title": tbuf.value,
                              "size": [int(r.right - r.left), int(r.bottom - r.top)]})
            finally:
                k32.CloseHandle(hp)
        except Exception:
            pass
        return True

    try:
        u32.EnumWindows(cb, 0)
    except Exception:
        pass
    return found


class _STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("lpReserved", wt.LPWSTR), ("lpDesktop", wt.LPWSTR), ("lpTitle", wt.LPWSTR),
        ("dwX", wt.DWORD), ("dwY", wt.DWORD), ("dwXSize", wt.DWORD), ("dwYSize", wt.DWORD),
        ("dwXCountChars", wt.DWORD), ("dwYCountChars", wt.DWORD), ("dwFillAttribute", wt.DWORD),
        ("dwFlags", wt.DWORD), ("wShowWindow", wt.WORD), ("cbReserved2", wt.WORD),
        ("lpReserved2", ctypes.c_void_p), ("hStdInput", wt.HANDLE), ("hStdOutput", wt.HANDLE),
        ("hStdError", wt.HANDLE),
    ]


class _PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wt.HANDLE), ("hThread", wt.HANDLE),
                ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD)]


def _launch_on_default_desktop(extra_args):
    """Inicia um helper deste mesmo script no desktop Default (para mover a janela do Bedrock)."""
    k32 = ctypes.windll.kernel32
    si = _STARTUPINFOW()
    si.cb = ctypes.sizeof(si)
    si.lpDesktop = "Default"
    pi = _PROCESS_INFORMATION()
    py = Path(sys.executable)
    pyw = py.with_name("pythonw.exe")
    cmd = '"%s" "%s" %s' % (str(pyw if pyw.is_file() else py), str(Path(__file__).resolve()), extra_args)
    buf = ctypes.create_unicode_buffer(cmd)
    ok = k32.CreateProcessW(None, buf, None, None, False, 0x08000000, None, str(ROOT / "verificacao"),
                            ctypes.byref(si), ctypes.byref(pi))
    if not ok:
        raise OSError("CreateProcessW(Default) falhou: %d" % k32.GetLastError())
    k32.CloseHandle(pi.hThread)
    return {"pid": int(pi.dwProcessId), "hProcess": pi.hProcess}


def _close_launcher(launcher):
    if not launcher:
        return
    try:
        k32 = ctypes.windll.kernel32
        if k32.WaitForSingleObject(launcher["hProcess"], 0) != 0:
            k32.TerminateProcess(launcher["hProcess"], 1)
            k32.WaitForSingleObject(launcher["hProcess"], 1500)
        k32.CloseHandle(launcher["hProcess"])
    except Exception:
        pass


def _watch_secondary_main(argv):
    """Modo helper: roda no desktop Default e move a janela do jogo recem-aberta para o monitor secundario."""
    opts = {}
    args = argv[argv.index("--watch-secondary") + 1:]
    i = 0
    while i < len(args):
        if str(args[i]).startswith("--"):
            if i + 1 < len(args) and not str(args[i + 1]).startswith("--"):
                opts[str(args[i])[2:]] = args[i + 1]
                i += 2
            else:
                opts[str(args[i])[2:]] = ""
                i += 1
        else:
            i += 1
    mon = dict(zip(("x", "y", "w", "h"), [int(x) for x in opts.get("monitor", "0,0,0,0").split(",")]))
    exclude = [int(x) for x in opts.get("exclude", "").split(",") if x.strip()]
    exe = opts.get("exe", "Minecraft.Windows.exe")
    out = opts.get("out", "")
    timeout = float(opts.get("timeout", "30"))
    data = {"desktop": _current_desktop_name(), "exe": exe, "monitor": mon, "moved": []}
    seen = set()
    deadline = time.time() + timeout
    last_ok = None
    try:
        while time.time() < deadline:
            for w in _enum_windows_for_exe(exe, exclude):
                if w["size"][0] <= 200 or w["size"][1] <= 150 or w["hwnd"] in seen:
                    continue
                seen.add(w["hwnd"])
                res = _move_window_to_monitor(w["hwnd"], mon)
                res["title"] = w.get("title", "")
                res["pid"] = w.get("pid")
                data["moved"].append(res)
                if res.get("ok"):
                    last_ok = time.time()
            if last_ok and (time.time() - last_ok) > 1.5:
                break
            time.sleep(0.03)
    finally:
        if out:
            try:
                Path(out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception:
                pass
    return 0 if any(m.get("ok") for m in data["moved"]) else 2


def _find_mcnx_hwnd():
    u32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, lparam):
        if not u32.IsWindowVisible(hwnd):
            return True
        n = u32.GetWindowTextLengthW(hwnd)
        if n <= 0 or n > 200:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(hwnd, buf, n + 1)
        if buf.value.strip() == "MCNX":
            r = RECT()
            u32.GetWindowRect(hwnd, ctypes.byref(r))
            if (r.right - r.left) > 300 and (r.bottom - r.top) > 200:
                found.append(hwnd)
        return True

    try:
        u32.EnumWindows(cb, 0)
    except Exception:
        pass
    return found[0] if found else None


def _grab_hwnd(hwnd):
    u32 = ctypes.windll.user32
    gdi = ctypes.windll.gdi32
    r = RECT()
    if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    w = int(r.right - r.left)
    h = int(r.bottom - r.top)
    if w <= 0 or h <= 0 or w > 4000 or h > 3000:
        return None
    hdc = u32.GetWindowDC(hwnd)
    mdc = gdi.CreateCompatibleDC(hdc)
    bmp = gdi.CreateCompatibleBitmap(hdc, w, h)
    old = gdi.SelectObject(mdc, bmp)
    ok = u32.PrintWindow(hwnd, mdc, 2)  # PW_RENDERFULLCONTENT
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0
    buf = ctypes.create_string_buffer(w * h * 4)
    lines = gdi.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    gdi.SelectObject(mdc, old)
    gdi.DeleteObject(bmp)
    gdi.DeleteDC(mdc)
    u32.ReleaseDC(hwnd, hdc)
    if not ok or lines == 0:
        return None
    img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).convert("RGB")
    return img


def analyze_image(img):
    small = img.resize((max(1, img.width // 4), max(1, img.height // 4)))
    px = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
    pink = blue = nonbg = 0
    for r, g, b in px:
        if r > 180 and 50 < g < 170 and b > 110 and (r - g) > 55:
            pink += 1
        if b > 170 and r < 110 and 60 < g < 190 and (b - r) > 70:
            blue += 1
        if abs(r - 18) + abs(g - 18) + abs(b - 21) > 40:
            nonbg += 1
    return {"size": [img.width, img.height], "pink": pink, "blue": blue, "nonbg": nonbg}


def first_frame_worker(stop_event, result):
    def run():
        seen = 0
        saved_content = False
        saved_first = False
        first_accent = None
        try:
            while not stop_event.is_set() and (time.time() - T0) < 120:
                hwnd = _find_mcnx_hwnd()
                if not hwnd:
                    time.sleep(0.03)
                    continue
                img = _grab_hwnd(hwnd)
                if img is None:
                    time.sleep(0.05)
                    continue
                seen += 1
                st = analyze_image(img)
                result["frames"] = seen
                result["last"] = st
                if not saved_first and st["nonbg"] > 50:
                    saved_first = True
                    p = EVID / "05_primeiro_frame_conteudo.png"
                    img.save(p)
                    result["first_content"] = st
                    result["first_content_file"] = str(p.relative_to(ROOT))
                    result["first_content_t"] = round(time.time() - T0, 3)
                if first_accent is None and (st["pink"] > 15 or st["blue"] > 15):
                    first_accent = {"t": round(time.time() - T0, 3), **st}
                    result["first_accent"] = first_accent
                    p = EVID / "05_primeiro_frame_acento.png"
                    img.save(p)
                    result["first_accent_file"] = str(p.relative_to(ROOT))
                if not saved_content and first_accent is not None:
                    saved_content = True
                time.sleep(0.035)
        except Exception as exc:
            result["error"] = traceback.format_exc()[-500:]

    th = threading.Thread(target=run, daemon=True)
    th.start()
    return th


def main():
    global secondary
    try:
        monitors = _list_monitors()
    except Exception:
        monitors = []
    secondary = _pick_secondary_monitor(monitors)
    REPORT["monitors"] = monitors
    REPORT["secondary_monitor"] = secondary
    REPORT["secondary_monitor_used"] = False
    step("monitors_detected", monitors=monitors, secondary_monitor=secondary)
    REPORT["real_home_before"] = {n: sha256(REAL_HOME / n) for n in
                                  ("gui-settings.json", "gui-mods-state.json", "account.json")}
    REPORT["real_mc_logs_before"] = snapshot_dir(REAL_MC / "logs")
    REPORT["real_mc_mods_before"] = snapshot_dir(REAL_MC / "mods", max_n=500)
    REPORT["processes_before"] = {
        "MCNX": len(pids_basic("MCNX")),
        "Minecraft.Windows": [p.get("Id") for p in procs_basic("Minecraft.Windows")],
        "javaw": [p.get("Id") for p in procs_basic("javaw")],
    }
    step("sandbox_setup_start")
    setup_sandbox()
    step("sandbox_ready", base=str(BASE), settings=(HOME / "gui-settings.json").read_text(encoding="utf-8")[:220])

    port = free_port()
    env = os.environ.copy()
    env["MCNX_HOME"] = str(HOME)
    env["MCNX_MC_DIR"] = str(MC)
    sc_desktop = BASE / "shortcuts_desktop"
    sc_programs = BASE / "shortcuts_programs"
    sc_desktop.mkdir(parents=True, exist_ok=True)
    sc_programs.mkdir(parents=True, exist_ok=True)
    env["MCNX_SHORTCUT_DESKTOP_DIR"] = str(sc_desktop)
    env["MCNX_SHORTCUT_PROGRAMS_DIR"] = str(sc_programs)
    env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = "--remote-debugging-port=%d --remote-allow-origins=*" % port

    frame_result = {}
    stop_frames = threading.Event()
    frame_thread = first_frame_worker(stop_frames, frame_result)
    mcnx_before_pids = pids_basic("MCNX") | pids_basic("MCNX-Mini")

    mc_proc = subprocess.Popen([str(MCNX_EXE)], cwd=str(ROOT), env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    REPORT["mcnex_pid"] = mc_proc.pid
    step("mcnex_launched", pid=mc_proc.pid, port=port)

    pw = None
    browser = None
    page = None
    new_bedrock_pids = []
    new_java_pids = []
    bedrock_watcher = None
    try:
        from playwright.sync_api import sync_playwright
        # 1) espera CDP
        ver = None
        deadline = time.time() + 75
        while time.time() < deadline:
            if mc_proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % port, timeout=0.5) as r:
                    ver = json.loads(r.read().decode("utf-8"))
                    break
            except Exception:
                time.sleep(0.15)
        check("WebView2 CDP acessivel (MCNX real)", bool(ver), (ver or {}).get("Browser", ""))
        if not ver:
            raise RuntimeError("CDP nao respondeu; MCNX exit=%r" % mc_proc.poll())

        pw = sync_playwright().start()
        browser = pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % port)
        for _ in range(100):
            pages = [pg for ctx in browser.contexts for pg in ctx.pages]
            if pages:
                page = pages[-1]
                break
            time.sleep(0.1)
        if page is None:
            raise RuntimeError("nenhuma pagina WebView2 encontrada")
        page.set_default_timeout(15000)
        page_errors = []
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.wait_for_selector("#play-v-title", timeout=20000)
        page.wait_for_function("document.getElementById('play-v-title').textContent !== 'Carregando…'", timeout=20000)
        step("page_ready", url=page.url)

        # tema no primeiro frame (CDP + captura passiva)
        theme_state = page.evaluate("""() => ({
            mode: document.documentElement.getAttribute('data-mode'),
            bg: getComputedStyle(document.documentElement).getPropertyValue('--bg').trim(),
            accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(),
            bodyBg: getComputedStyle(document.body).backgroundColor,
            boot: window.__MCNX_BOOT_SETTINGS || null,
            scripts: [...document.scripts].map(s => s.getAttribute('src')).filter(Boolean),
            bootFileOk: !!document.querySelector('script[src="theme-boot.js"]'),
            themeFileOk: !!document.querySelector('script[src="theme.js"]'),
            topbar: (document.getElementById('play-v-title') || {}).textContent,
        })""")
        REPORT["item5_state"] = theme_state
        check("Tema aplicado no WebView2 real (data-mode dark)", theme_state.get("mode") == "dark", theme_state.get("mode"))
        check("Tema sakura aplicado (--bg #151018 / --accent #ff5c93)",
              theme_state.get("bg") == "#151018" and theme_state.get("accent") == "#ff5c93",
              "%s / %s" % (theme_state.get("bg"), theme_state.get("accent")))
        check("theme-boot.js + theme.js carregados no <head>",
              theme_state.get("bootFileOk") and theme_state.get("themeFileOk"),
              str(theme_state.get("scripts")))
        # checa theme-boot.js gerado na pasta _MEI extraida
        try:
            meis = sorted(Path(tempfile.gettempdir()).glob("_MEI*"), key=lambda p: p.stat().st_mtime, reverse=True)
            boot_src = None
            for m in meis[:4]:
                f = m / "web" / "theme-boot.js"
                if f.is_file():
                    boot_src = f.read_text(encoding="utf-8")
                    break
            REPORT["item5_theme_boot_js"] = (boot_src or "")[:400]
            check("theme-boot.js gerado no pacote com preset sakura", bool(boot_src and "sakura" in boot_src), (boot_src or "")[:120])
        except Exception as exc:
            check("theme-boot.js gerado no pacote", False, repr(exc))
        page.screenshot(path=str(EVID / "05_tema_sakura.png"))
        REPORT["evidence"].append("verificacao/evidencias/05_tema_sakura.png")

        # ---------- ITEM 1: aba Bedrock ----------
        page.click('.nav-item[data-view="bedrock"]')
        page.wait_for_timeout(350)
        b = page.evaluate("""() => ({
            topbar: document.getElementById('topbar-title').textContent,
            title: document.getElementById('bedrock-title').textContent,
            meta: document.getElementById('bedrock-meta').textContent,
            dot: document.getElementById('bedrock-dot').className,
            playDisabled: document.getElementById('btn-bedrock-play').disabled,
            playLabel: document.getElementById('btn-bedrock-play-label').textContent,
            details: document.getElementById('bedrock-details').textContent,
            section: document.querySelector('#view-bedrock [data-i18n="bedrock_section"]').textContent,
            vanillaPill: document.querySelector('#view-bedrock [data-i18n="bedrock_vanilla_only"]').textContent,
            note: document.querySelector('#view-bedrock [data-i18n="bedrock_content_note"]').textContent,
            accountNote: document.querySelector('#view-bedrock [data-i18n="bedrock_account_note"]').textContent,
            refreshDisabled: document.getElementById('btn-bedrock-refresh').disabled,
        })""")
        REPORT["item1_bedrock_tab"] = b
        check("Aba Bedrock: titulo 'Bedrock 1.26.71'", "Bedrock 1.26.71" in b["title"], b["title"])
        check("Aba Bedrock: subtitulo 'Bedrock · Vanilla (sem mods)'", "Bedrock · Vanilla" in b["meta"], b["meta"])
        check("Aba Bedrock: ponto verde + botao Jogar Bedrock habilitado",
              b["dot"] == "v-dot on" and b["playDisabled"] is False and b["playLabel"] == "Jogar Bedrock",
              "%s | %s | %s" % (b["dot"], b["playDisabled"], b["playLabel"]))
        check("Aba Bedrock: detalhes versao/pacote + aviso Vanilla",
              "1.26.71" in b["details"] and "Microsoft.MinecraftUWP" in b["details"] and "Vanilla" in b["note"],
              b["details"])
        page.screenshot(path=str(EVID / "01_aba_bedrock.png"))
        REPORT["evidence"].append("verificacao/evidencias/01_aba_bedrock.png")

        # ---------- ITEM 3 + modal: seletor so Java / clique fora fecha ----------
        page.click('.nav-item[data-view="play"]')
        page.wait_for_selector("#view-play.active")
        page.wait_for_timeout(200)
        page.click("#btn-open-versions")
        page.wait_for_selector("#modal-versions.open")
        page.wait_for_timeout(150)
        sel = page.evaluate("""() => ({
            rows: [...document.querySelectorAll('#ver-list .ver-row')].map(b => b.textContent),
            selected: [...document.querySelectorAll('#ver-list .ver-row.selected')].map(b => b.textContent),
            chips: [...document.querySelectorAll('#ver-chips button')].map(b => b.dataset.cat),
        })""")
        REPORT["item3_selector"] = {"count": len(sel["rows"]), "rows_sample": sel["rows"][:5],
                                     "selected": sel["selected"], "has_bedrock": any("Bedrock" in r for r in sel["rows"])}
        check("Seletor de versoes lista so Java (sem duplicar Bedrock)",
              not any("Bedrock" in r for r in sel["rows"]) and any("26.3" in r for r in sel["rows"]),
              "linhas=%d selecionada=%s" % (len(sel["rows"]), sel["selected"]))
        page.screenshot(path=str(EVID / "02_seletor_versoes.png"))
        REPORT["evidence"].append("verificacao/evidencias/02_seletor_versoes.png")
        # clicar fora (backdrop) fecha (pedido do usuario, WebView2 real)
        page.mouse.click(6, 6)
        page.wait_for_timeout(200)
        closed_outside = page.evaluate("!document.getElementById('modal-versions').classList.contains('open')")
        REPORT["modal_close_outside_real"] = closed_outside
        check("Clique fora fecha o seletor de versoes (WebView2 real)", closed_outside)
        # Escape fecha
        page.click("#btn-open-versions")
        page.wait_for_selector("#modal-versions.open")
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        closed_esc = page.evaluate("!document.getElementById('modal-versions').classList.contains('open')")
        check("Escape fecha o seletor de versoes (WebView2 real)", closed_esc)

        # aba Jogar segue Java
        page.click('.nav-item[data-view="play"]')
        page.wait_for_timeout(200)
        play = page.evaluate("""() => ({
            title: document.getElementById('play-v-title').textContent,
            meta: document.getElementById('play-v-meta').textContent,
            label: document.getElementById('btn-play-label').textContent,
            deleteDisabled: document.getElementById('btn-delete-ver').disabled,
            segDisabled: [...document.querySelectorAll('#mode-segment button')].map(b => b.disabled),
            segActive: [...document.querySelectorAll('#mode-segment button.active')].map(b => b.dataset.mode),
        })""")
        REPORT["item3_play_tab"] = play
        check("Aba Jogar segue no Java 26.3 (nao vira Jogar Bedrock)",
              play["title"] == "26.3" and play["label"] == "Jogar" and play["segDisabled"] == [False, False] and play["deleteDisabled"] is False,
              json.dumps(play, ensure_ascii=False))
        # Conteudo Java normal
        page.click('.nav-item[data-view="content"]')
        page.wait_for_function("document.getElementById('content-summary').textContent.indexOf('26.3') === 0", timeout=15000)
        page.wait_for_timeout(300)
        cnt = page.evaluate("""() => ({
            summary: document.getElementById('content-summary').textContent,
            tabs: [...document.querySelectorAll('#content-tabs button')].map(b => b.textContent),
            listRows: document.querySelectorAll('#content-list .item-row').length,
            listText: (document.getElementById('content-list').textContent || '').slice(0, 180),
            toolbarButtons: [...document.querySelectorAll('#content-toolbar button')].map(b => b.textContent),
        })""")
        REPORT["item3_content_tab"] = cnt
        check("Aba Conteudo Java normal (resumo 26.3 + abas + lista)",
              cnt["summary"].startswith("26.3") and len(cnt["tabs"]) == 4 and cnt["listRows"] > 0,
              "%s | linhas=%d | abas=%s" % (cnt["summary"], cnt["listRows"], cnt["tabs"]))
        page.screenshot(path=str(EVID / "03_conteudo_java.png"))
        REPORT["evidence"].append("verificacao/evidencias/03_conteudo_java.png")

        # ---------- NOVIDADES (catalogo) + MODO LEVE (WebView2 real) ----------
        page.click('.nav-item[data-view="settings"]')
        page.wait_for_selector("#sw-lite", timeout=10000)
        page.wait_for_timeout(200)
        settings_state = page.evaluate("""() => {
            const sw = document.getElementById('sw-lite');
            const badge = document.getElementById('news-badge');
            return {
                liteSwitch: !!sw,
                liteOn: !!(sw && sw.classList.contains('on')),
                liteAria: sw ? sw.getAttribute('aria-checked') : null,
                htmlLite: document.documentElement.classList.contains('lite-mode'),
                loading: document.body.classList.contains('app-loading'),
                playLabel: document.getElementById('btn-play-label').textContent,
                newsInSettings: !!document.querySelector('#view-settings #news-list'),
                newsBtn: !!document.getElementById('btn-open-news'),
                badgeVisible: !!(badge && badge.style.display !== 'none'),
            };
        }""")
        REPORT["item6_settings"] = settings_state
        check("Configuracoes sem o card Novidades (so ajustes)",
              settings_state["newsInSettings"] is False, str(settings_state["newsInSettings"]))
        check("Botao Novidades com selo '!' na barra lateral (nao lido no primeiro uso)",
              settings_state["newsBtn"] and settings_state["badgeVisible"] is True,
              "btn=%s badge=%s" % (settings_state["newsBtn"], settings_state["badgeVisible"]))
        check("Modo leve presente e coerente com html.lite-mode (auto off neste PC)",
              settings_state["liteSwitch"] and settings_state["liteOn"] == settings_state["htmlLite"] and settings_state["liteAria"] == str(settings_state["htmlLite"]).lower(),
              "on=%s htmlLite=%s aria=%s" % (settings_state["liteOn"], settings_state["htmlLite"], settings_state["liteAria"]))
        check("Carregamento inicial encerrado (app-loading removido, botao Jogar liberado)",
              settings_state["loading"] is False and settings_state["playLabel"] != "Carregando…",
              "loading=%s label=%s" % (settings_state["loading"], settings_state["playLabel"]))
        page.screenshot(path=str(EVID / "07_config_settings.png"))
        REPORT["evidence"].append("verificacao/evidencias/07_config_settings.png")
        # abre o catalogo Novidades pelo botao com "!"
        page.click("#btn-open-news")
        page.wait_for_selector("#modal-news.open #news-list .news-item", timeout=10000)
        page.wait_for_timeout(250)
        news = page.evaluate("""() => {
            const badge = document.getElementById('news-badge');
            const list = document.getElementById('news-list');
            return {
                modalOpen: document.getElementById('modal-news').classList.contains('open'),
                title: document.getElementById('news-title').textContent,
                items: list.querySelectorAll('.news-item').length,
                tags: [...list.querySelectorAll('.news-tag')].map(t => t.className),
                text: list.textContent.slice(0, 500),
                badgeVisibleAfter: !!(badge && badge.style.display !== 'none'),
            };
        }""")
        REPORT["item6_news_catalog"] = news
        check("Catalogo Novidades abre pelo botao (modal com >=2 itens e tags)",
              news["modalOpen"] and news["title"] == "Novidades" and news["items"] >= 2
              and any("new" in t for t in news["tags"]) and any("fix" in t for t in news["tags"]) and "Bedrock" in news["text"],
              "itens=%d tags=%s" % (news["items"], news["tags"][:4]))
        check("Selo '!' some depois de abrir o catalogo", news["badgeVisibleAfter"] is False, str(news["badgeVisibleAfter"]))
        page.screenshot(path=str(EVID / "08_novidades_catalogo.png"))
        REPORT["evidence"].append("verificacao/evidencias/08_novidades_catalogo.png")
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        check("Escape fecha o catalogo Novidades",
              page.evaluate("!document.getElementById('modal-news').classList.contains('open')"))

        # ---------- JANELA: maximizar respeita taskbar, ajustar a tela, persistencia e zoom ----------
        page.click('.nav-item[data-view="settings"]')
        page.wait_for_selector("#set-ui-scale-seg", timeout=10000)
        page.wait_for_timeout(200)

        def near_rect(a, b, tol=3):
            return bool(a and b) and all(abs(int(a[k]) - int(b[k])) <= tol for k in ("x", "y", "w", "h"))

        hwnd_mc = _find_mcnx_hwnd()
        check("Janela real do MCNX localizada (HWND)", bool(hwnd_mc), str(hwnd_mc))
        if hwnd_mc:
            wa_mc = mcnx_ui_kit.work_area_for_window(hwnd_mc)
            rect0 = mcnx_ui_kit.get_window_rect(hwnd_mc)
            page.click("#btn-max")
            page.wait_for_timeout(400)
            rect_max = mcnx_ui_kit.get_window_rect(hwnd_mc)
            saved_max = json.loads((HOME / "gui-settings.json").read_text(encoding="utf-8")).get("window_state")
            REPORT["item7_window"] = {"work_area": wa_mc, "before": rect0, "maximized": rect_max, "saved_max": saved_max}
            check("Maximizar respeita a barra de tarefas (usa area util, nao tela cheia)",
                  near_rect(rect_max, wa_mc), "rect=%s work_area=%s" % (rect_max, wa_mc))
            check("Janela maximizada salva estado maximized=true", bool(saved_max and saved_max.get("maximized") is True), str(saved_max))
            page.click("#btn-max")
            page.wait_for_timeout(400)
            rect_rest = mcnx_ui_kit.get_window_rect(hwnd_mc)
            saved_ws = json.loads((HOME / "gui-settings.json").read_text(encoding="utf-8")).get("window_state")
            REPORT["item7_window"]["restored"] = rect_rest
            REPORT["item7_window"]["saved_ws"] = saved_ws
            check("Restaurar volta ao tamanho anterior (nao fica em tela cheia)",
                  rect0 is not None and near_rect(rect_rest, rect0), "restored=%s before=%s" % (rect_rest, rect0))
            check("Tamanho da janela e salvo nas configuracoes",
                  bool(saved_ws and rect_rest and saved_ws.get("w") == rect_rest["w"] and saved_ws.get("h") == rect_rest["h"]),
                  str(saved_ws))

        # escala da interface (WebView2 ZoomFactor)
        iw0 = page.evaluate("window.innerWidth")
        page.click('#set-ui-scale-seg button[data-scale="large"]')
        page.wait_for_timeout(550)
        large_state = page.evaluate("(() => { const b = document.querySelector('#set-ui-scale-seg button.active'); return {attr: document.documentElement.getAttribute('data-ui-scale'), innerWidth: window.innerWidth, active: b ? b.dataset.scale : ''}; })()")
        saved_scale = json.loads((HOME / "gui-settings.json").read_text(encoding="utf-8")).get("ui_scale")
        REPORT["item7_ui_scale"] = {"innerWidth_before": iw0, "large": large_state, "saved": saved_scale}
        check("Tamanho da interface Grande aplica zoom e persiste",
              large_state.get("attr") == "large" and large_state.get("active") == "large"
              and large_state.get("innerWidth", iw0) < iw0 and saved_scale == "large",
              json.dumps({"iw0": iw0, **large_state, "saved": saved_scale}, ensure_ascii=False))
        page.click('#set-ui-scale-seg button[data-scale="small"]')
        page.wait_for_timeout(550)
        small_state = page.evaluate("({attr: document.documentElement.getAttribute('data-ui-scale'), innerWidth: window.innerWidth})")
        REPORT["item7_ui_scale"]["small"] = small_state
        check("Tamanho da interface Pequeno aumenta a area visivel (zoom menor)",
              small_state.get("attr") == "small" and small_state.get("innerWidth", 0) > large_state.get("innerWidth", 1),
              json.dumps(small_state))
        page.click('#set-ui-scale-seg button[data-scale="auto"]')
        page.wait_for_timeout(350)
        REPORT["item7_ui_scale"]["auto_innerWidth"] = page.evaluate("window.innerWidth")

        # ---------- ATALHO DIRETO DA VERSAO (modal + .lnk real em sandbox) ----------
        page.click('.nav-item[data-view="play"]')
        page.wait_for_selector("#btn-create-shortcut", timeout=10000)
        page.wait_for_timeout(250)
        page.click("#btn-create-shortcut")
        page.wait_for_selector("#modal-shortcut.open", timeout=10000)
        page.wait_for_timeout(200)
        sc_modal = page.evaluate("""() => ({
            open: document.getElementById('modal-shortcut').classList.contains('open'),
            desc: document.getElementById('shortcut-desc').textContent,
            desktop: document.getElementById('sc-desktop').checked,
            startmenu: document.getElementById('sc-startmenu').checked,
            pinHint: document.querySelector('#modal-shortcut [data-i18n="shortcut_pin_hint"]').textContent,
        })""")
        page.screenshot(path=str(EVID / "09_atalho_modal.png"))
        REPORT["evidence"].append("verificacao/evidencias/09_atalho_modal.png")
        check("Modal Criar atalho: descricao da versao/modo e area de trabalho por padrao",
              sc_modal["open"] and "26.3" in sc_modal["desc"] and "Fabric + Mods" in sc_modal["desc"]
              and sc_modal["desktop"] is True and "Fixar na barra de tarefas" in sc_modal["pinHint"],
              json.dumps(sc_modal, ensure_ascii=False)[:420])
        page.check("#sc-startmenu")
        page.click("#btn-shortcut-create")
        page.wait_for_function("!document.getElementById('modal-shortcut').classList.contains('open')", timeout=25000)
        page.wait_for_timeout(500)
        lnk_desktop = sc_desktop / "Minecraft 26.3.lnk"
        lnk_start = sc_programs / "MCNX" / "Minecraft 26.3.lnk"
        icon_sc = HOME / "icons" / "mcnx-shortcut.ico"
        sc_props = {}
        if lnk_desktop.is_file():
            ps = str(Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
            script = ('$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:L); '
                      '[Console]::OutputEncoding=[Text.Encoding]::UTF8; '
                      '@{target=$s.TargetPath; args=$s.Arguments; icon=$s.IconLocation; desc=$s.Description} | ConvertTo-Json -Compress')
            env2 = os.environ.copy()
            env2["L"] = str(lnk_desktop)
            rr = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script],
                                capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW, env=env2)
            try:
                sc_props = json.loads(rr.stdout.strip())
            except Exception:
                sc_props = {"raw": rr.stdout.strip()[:200], "err": rr.stderr.strip()[:160]}
        REPORT["item8_shortcut"] = {
            "desktop_lnk": str(lnk_desktop), "startmenu_lnk": str(lnk_start),
            "desktop_exists": lnk_desktop.is_file(), "startmenu_exists": lnk_start.is_file(),
            "icon_exists": icon_sc.is_file(), "props": sc_props,
        }
        check("Atalho criado na Area de Trabalho e no Menu Iniciar (sandbox) com icone proprio",
              lnk_desktop.is_file() and lnk_start.is_file() and icon_sc.is_file(),
              "desktop=%s start=%s icon=%s" % (lnk_desktop.is_file(), lnk_start.is_file(), icon_sc.is_file()))
        check("Atalho aponta para MCNX.exe com --launch 26.3 --mode fabric e icone proprio",
              str(sc_props.get("target", "")).lower().endswith("mcnx.exe")
              and sc_props.get("args") == '--launch "26.3" --mode fabric'
              and str(sc_props.get("icon", "")).lower().startswith(str(icon_sc).lower()),
              json.dumps(sc_props, ensure_ascii=False)[:380])

        # ---------- ITEM 4: Java 26.3 (Vanilla, offline, sandbox) ----------
        page.click('.nav-item[data-view="play"]')
        page.wait_for_timeout(200)
        page.click("#sidebar-account-btn")
        page.wait_for_function("document.getElementById('sidebar-acc-name').textContent === 'Offline'", timeout=5000)
        page.click('#mode-segment button[data-mode="vanilla"]')
        page.wait_for_function("document.getElementById('btn-play-label').textContent === 'Jogar (Vanilla)'", timeout=5000)
        javaw_before = pids_basic("javaw")
        log_before = (HOME / "logs")
        page.click("#btn-play")
        t_java = time.time()
        java_found = None
        while time.time() - t_java < 120:
            new = pids_basic("javaw") - javaw_before
            if new:
                java_found = sorted(new)
                break
            if mc_proc.poll() is not None:
                break
            time.sleep(0.4)
        t_java_proc = round(time.time() - t_java, 2)
        REPORT["item4_java"] = {"pids": java_found, "time_to_process_s": t_java_proc}
        check("Java 26.3: processo javaw iniciado pelo MCNX", bool(java_found), "%s em %.1fs" % (java_found, t_java_proc))
        latest = MC / "logs" / "latest.log"
        log_txt = ""
        if java_found:
            new_java_pids = list(java_found)
            end = time.time() + 25
            while time.time() < end:
                try:
                    if latest.is_file():
                        log_txt = latest.read_text(encoding="utf-8", errors="replace")
                        if ("Setting user" in log_txt or "Started" in log_txt or "Fabric" in log_txt or
                                "Created:" in log_txt or len(log_txt) > 800):
                            break
                except Exception:
                    pass
                time.sleep(0.5)
            proc_info = {p["Id"]: p for p in procs_basic("javaw") if p.get("Id") in java_found}
            cim_info = [p for p in procs_cim("javaw") if p.get("ProcessId") in java_found]
            REPORT["item4_java"]["process_info"] = list(proc_info.values())
            REPORT["item4_java"]["cim"] = [{"pid": p.get("ProcessId"), "exe": p.get("ExecutablePath"),
                                            "cmd": (p.get("CommandLine") or "")[:260]} for p in cim_info]
            REPORT["item4_java"]["latest_log_first"] = log_txt[:900]
            REPORT["item4_java"]["latest_log_len"] = len(log_txt)
            REPORT["item4_java"]["mcnx_console_tail"] = page.evaluate("document.getElementById('console-pre').textContent")[-900:]
            check("Java 26.3: log do jogo (latest.log) mostra inicio do Minecraft",
                  any(k in log_txt for k in ("Setting user", "Started", "Fabric", "Created:", "LWJGL", "Backend library")),
                  "len=%d" % len(log_txt))
            title = ""
            try:
                pinfo = procs_basic("javaw")
                title = " | ".join((p.get("MainWindowTitle") or "") for p in pinfo if p.get("Id") in java_found)
            except Exception:
                pass
            wins = []
            if not title.strip():
                for _ in range(12):
                    wins = _enum_windows_pids(java_found) + _enum_windows_pids(java_found, "Default")
                    if wins:
                        break
                    time.sleep(0.4)
            if not wins:
                wins = _enum_windows_pids(java_found) + _enum_windows_pids(java_found, "Default")
            if wins and secondary:
                java_moved = _move_windows_unique(wins, secondary)
                if java_moved:
                    REPORT["item4_java"]["window_moved_to_secondary"] = java_moved
                    if any(m.get("ok") for m in java_moved):
                        REPORT["secondary_monitor_used"] = True
            REPORT["item4_java"]["window_title"] = title
            REPORT["item4_java"]["windows"] = wins[:3]
            check("Java 26.3: processo permaneceu vivo (janela aberta)", bool(proc_info), "%s" % list(proc_info))
        # fecha somente os javaw iniciados pelo teste
        if new_java_pids:
            REPORT["item4_java"]["killed"] = kill_pids(new_java_pids, "javaw")
            check("Java: processo do teste encerrado", wait_no_pids("javaw", new_java_pids), str(new_java_pids))
        page.wait_for_timeout(800)

        # ---------- CLI DIRETO (mesmo comando do atalho): abre Java sem janela do launcher ----------
        latest_cli = MC / "logs" / "latest.log"
        log_before_cli = (latest_cli.stat().st_mtime_ns, latest_cli.stat().st_size) if latest_cli.is_file() else None
        javaw_before_cli = pids_basic("javaw")
        cli_env = os.environ.copy()
        cli_env["MCNX_HOME"] = str(HOME)
        cli_env["MCNX_MC_DIR"] = str(MC)
        cli_env.pop("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", None)
        t_cli = time.time()
        cli_proc = subprocess.Popen([str(MCNX_EXE), "--launch", "26.3", "--mode", "vanilla"],
                                    cwd=str(ROOT), env=cli_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cli_pids = []
        while time.time() - t_cli < 90:
            new = pids_basic("javaw") - javaw_before_cli
            if new:
                cli_pids = sorted(new)
                break
            if cli_proc.poll() is not None:
                break
            time.sleep(0.4)
        cli_rc = None
        try:
            cli_rc = cli_proc.wait(timeout=60)
        except Exception:
            cli_rc = None
        cli_log = ""
        end_cli = time.time() + 20
        while time.time() < end_cli:
            if latest_cli.is_file():
                try:
                    txt = latest_cli.read_text(encoding="utf-8", errors="replace")
                    if txt:
                        cli_log = txt
                    if any(k in cli_log for k in ("Setting user", "LWJGL", "Started", "Created:")):
                        break
                except Exception:
                    pass
            time.sleep(0.5)
        log_after_cli = (latest_cli.stat().st_mtime_ns, latest_cli.stat().st_size) if latest_cli.is_file() else None
        REPORT["item9_cli_direct"] = {
            "javaw_pids": cli_pids, "exit_code": cli_rc, "log_len": len(cli_log),
            "time_s": round(time.time() - t_cli, 1), "log_changed": log_before_cli != log_after_cli,
        }
        check("Atalho/CLI direto: MCNX.exe --launch abriu o Java 26.3 sem janela do launcher",
              bool(cli_pids) and cli_rc == 0, "pids=%s rc=%s" % (cli_pids, cli_rc))
        check("Atalho/CLI direto: latest.log do Minecraft atualizado",
              any(k in cli_log for k in ("Setting user", "LWJGL", "Started", "Created:")) and log_before_cli != log_after_cli,
              "len=%d changed=%s" % (len(cli_log), log_before_cli != log_after_cli))
        if cli_pids:
            new_java_pids = list(set(new_java_pids) | set(cli_pids))
            REPORT["item9_cli_direct"]["killed"] = kill_pids(cli_pids, "javaw")
            check("Atalho/CLI direto: processo do jogo encerrado", wait_no_pids("javaw", cli_pids), str(cli_pids))
        page.wait_for_timeout(600)

        # ---------- ITEM 2: Bedrock real via shell ----------
        bedrock_before = pids_basic("Minecraft.Windows")
        # helper no desktop Default move a janela do jogo para o monitor secundario assim que ela nasce
        bedrock_watcher_out = BASE / "bedrock_watcher.json"
        if secondary:
            try:
                bedrock_watcher = _launch_on_default_desktop(
                    '--watch-secondary --monitor %d,%d,%d,%d --exclude %s --out "%s" --timeout 40'
                    % (secondary["x"], secondary["y"], secondary["w"], secondary["h"],
                       ",".join(str(p) for p in sorted(bedrock_before)), str(bedrock_watcher_out)))
                REPORT["bedrock_watcher_pid"] = bedrock_watcher["pid"]
            except Exception as exc:
                REPORT["bedrock_watcher_error"] = repr(exc)
        page.click('.nav-item[data-view="bedrock"]')
        page.wait_for_timeout(250)
        page.click("#btn-bedrock-play")
        t_bed = time.time()
        launched = False
        bed_pids = []
        # espera o worker emitir progresso/log de aberto
        prog_txt = ""
        for _ in range(40):
            try:
                prog_txt = page.evaluate("document.getElementById('bedrock-progress-text').textContent")
                cons = page.evaluate("document.getElementById('console-pre').textContent")
                if "Bedrock 1.26.71" in prog_txt and ("aberto" in prog_txt.lower() or "iniciado" in cons.lower()):
                    launched = True
                    break
            except Exception:
                pass
            time.sleep(0.25)
        while time.time() - t_bed < 75:
            cur = pids_basic("Minecraft.Windows")
            new = cur - bedrock_before
            if new:
                bed_pids = sorted(new)
                break
            time.sleep(0.5)
        t_bed_proc = round(time.time() - t_bed, 2)
        REPORT["item2_bedrock"] = {"new_pids": bed_pids, "time_to_process_s": t_bed_proc,
                                    "progress_text": prog_txt}
        check("Bedrock: log/progresso do MCNX indicou inicio", launched, prog_txt)
        check("Bedrock: processo real Minecraft.Windows iniciado pelo shell", bool(bed_pids),
              "%s em %.1fs" % (bed_pids, t_bed_proc))
        if bed_pids:
            new_bedrock_pids = list(bed_pids)
            # aguarda janela do jogo (no desktop Default ou oculto) por ate 25s; encerra assim que aparecer
            win_title = ""
            wins = []
            end = time.time() + 25
            win_found_at = None
            while time.time() < end:
                wins = _enum_windows_pids(bed_pids, "Default") + _enum_windows_pids(bed_pids)
                wins = [w for w in wins if w["size"][0] > 200 and w["size"][1] > 150]
                if wins:
                    if win_found_at is None:
                        win_found_at = time.time()
                    titled = [w["title"].strip() for w in wins if w["title"].strip()]
                    if titled:
                        win_title = " | ".join(titled)
                        break
                    if time.time() - win_found_at >= 3.0:
                        break
                time.sleep(0.12)
            # resultado do helper do desktop Default (move a janela para o monitor secundario)
            moved_watch = []
            watcher_data = None
            if bedrock_watcher is not None:
                endw = time.time() + 3.0
                while time.time() < endw:
                    if bedrock_watcher_out.is_file():
                        try:
                            watcher_data = json.loads(bedrock_watcher_out.read_text(encoding="utf-8"))
                            moved_watch = watcher_data.get("moved") or []
                            break
                        except Exception:
                            pass
                    time.sleep(0.1)
            cim = [p for p in procs_cim("Minecraft.Windows") if p.get("ProcessId") in bed_pids]
            REPORT["item2_bedrock"]["process_info"] = [p for p in procs_basic("Minecraft.Windows") if p.get("Id") in bed_pids]
            REPORT["item2_bedrock"]["cim"] = [{"pid": p.get("ProcessId"), "exe": p.get("ExecutablePath"),
                                               "cmd": (p.get("CommandLine") or "")[:240]} for p in cim]
            REPORT["item2_bedrock"]["windows"] = wins[:4]
            REPORT["item2_bedrock"]["window_title"] = win_title
            REPORT["item2_bedrock"]["window_seen_after_process_s"] = (round(win_found_at - (t_bed + t_bed_proc), 2)
                                                                      if win_found_at else None)
            REPORT["item2_bedrock"]["window_moved_to_secondary"] = moved_watch
            if watcher_data is not None:
                REPORT["item2_bedrock"]["watcher_desktop"] = watcher_data.get("desktop")
            moved_ok = any(m.get("ok") for m in moved_watch)
            ok_move = next((m for m in moved_watch if m.get("ok")), None)
            if ok_move:
                REPORT["item2_bedrock"]["window_final_rect"] = ok_move.get("to")
                REPORT["secondary_monitor_used"] = True
            check("Bedrock: janela do jogo abriu", bool(wins), "%s titulo=%r" % (wins[:1], win_title))
            check("Bedrock: janela posicionada no monitor secundario (nunca no primario)",
                  (not secondary) or moved_ok,
                  json.dumps({"moved": moved_watch[:1], "secondary": secondary}, ensure_ascii=False)[:260])
            # captura passiva da janela do jogo (PrintWindow), se possivel
            if wins:
                try:
                    gimg = _grab_hwnd(wins[0]["hwnd"])
                    if gimg is not None:
                        gp = EVID / "06_janela_bedrock.png"
                        gimg.save(gp)
                        REPORT["evidence"].append("verificacao/evidencias/06_janela_bedrock.png")
                except Exception:
                    pass
            try:
                REPORT["item2_bedrock"]["console_tail"] = page.evaluate("document.getElementById('console-pre').textContent")[-700:]
                REPORT["item2_bedrock"]["progress_after"] = page.evaluate("document.getElementById('bedrock-progress-text').textContent")
                REPORT["item2_bedrock"]["error_visible"] = page.evaluate("document.getElementById('bedrock-error-banner').classList.contains('visible')")
                page.screenshot(path=str(EVID / "04_bedrock_launch.png"))
                REPORT["evidence"].append("verificacao/evidencias/04_bedrock_launch.png")
            except Exception:
                pass
            REPORT["item2_bedrock"]["killed"] = kill_pids(new_bedrock_pids, "Minecraft.Windows")
            ok_gone = wait_no_pids("Minecraft.Windows", new_bedrock_pids, timeout=10)
            check("Bedrock: jogo encerrado apos o teste", ok_gone, str(new_bedrock_pids))
            # espera o worker do MCNX terminar/reabilitar
            time.sleep(1.0)

        REPORT["page_errors"] = page_errors
        check("Sem erros JS (pageerror) no WebView2 real", not page_errors, str(page_errors))

        # fecha captura de frames
        stop_frames.set()
        try:
            frame_thread.join(timeout=3)
        except Exception:
            pass
        REPORT["item5_frames"] = frame_result
        fa = frame_result.get("first_accent") or {}
        if fa:
            check("Primeiro frame com destaque ja e rosa (tema sakura, sem flash azul)",
                  fa.get("pink", 0) > fa.get("blue", 0) and fa.get("pink", 0) > 0,
                  json.dumps(fa))
        else:
            check("Captura passiva PrintWindow do primeiro frame", False,
                  "sem frame com cor de destaque (WebView2 pode nao renderizar no PrintWindow em desktop oculto)")
    except Exception:
        REPORT["fatal"] = traceback.format_exc()
        print(REPORT["fatal"])
    finally:
        stop_frames.set()
        # fecha processos do teste
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        if pw is not None:
            try:
                pw.stop()
            except Exception:
                pass
        try:
            if mc_proc.poll() is None:
                mc_proc.terminate()
                try:
                    mc_proc.wait(timeout=6)
                except Exception:
                    mc_proc.kill()
        except Exception:
            pass
        # PyInstaller onefile = bootloader + processo filho; encerra a arvore inteira so do teste
        try:
            left_mcnx = (pids_basic("MCNX") | pids_basic("MCNX-Mini")) - mcnx_before_pids
            if left_mcnx:
                kill_pids(left_mcnx, "MCNX")
                wait_no_pids("MCNX", left_mcnx, timeout=5)
                wait_no_pids("MCNX-Mini", left_mcnx, timeout=2)
        except Exception:
            pass
        # garante que jogos iniciados pelo teste nao ficaram abertos
        if new_bedrock_pids:
            kill_pids(new_bedrock_pids, "Minecraft.Windows")
        if new_java_pids:
            kill_pids(new_java_pids, "javaw")
        stop_frames.set()
        try:
            frame_thread.join(timeout=2)
        except Exception:
            pass
        try:
            _close_launcher(bedrock_watcher)
        except Exception:
            pass
        REPORT["item5_frames"] = frame_result
        time.sleep(0.8)
        # limpa webview2 orfao do sandbox (somente com user-data-dir do sandbox)
        try:
            for p in procs_cim("msedgewebview2.exe"):
                cmd = (p.get("CommandLine") or "")
                if str(HOME) in cmd:
                    kill_pids([int(p["ProcessId"])], "msedgewebview2.exe")
        except Exception:
            pass
        REPORT["processes_after"] = {
            "MCNX": len(pids_basic("MCNX")),
            "Minecraft.Windows": [p.get("Id") for p in procs_basic("Minecraft.Windows")],
            "javaw": [p.get("Id") for p in procs_basic("javaw")],
        }
        REPORT["real_home_after"] = {n: sha256(REAL_HOME / n) for n in
                                     ("gui-settings.json", "gui-mods-state.json", "account.json")}
        REPORT["real_home_unchanged"] = REPORT["real_home_before"] == REPORT["real_home_after"]
        REPORT["real_mc_logs_unchanged"] = REPORT["real_mc_logs_before"] == snapshot_dir(REAL_MC / "logs")
        REPORT["real_mc_mods_unchanged"] = REPORT["real_mc_mods_before"] == snapshot_dir(REAL_MC / "mods", max_n=500)
        REPORT["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        REPORT["duration_s"] = round(time.time() - T0, 1)
        cleanup_sandbox()
        out_path = EVID / "real_verify_report.json"
        summary = {
            "checks_ok": sum(1 for c in REPORT["checks"] if c["ok"]),
            "checks_fail": sum(1 for c in REPORT["checks"] if not c["ok"]),
            "failed": [c for c in REPORT["checks"] if not c["ok"]],
            "errors": REPORT["errors"],
            "fatal": REPORT.get("fatal", ""),
            "processes_after": REPORT["processes_after"],
            "real_home_unchanged": REPORT["real_home_unchanged"],
            "real_mc_logs_unchanged": REPORT["real_mc_logs_unchanged"],
            "real_mc_mods_unchanged": REPORT["real_mc_mods_unchanged"],
            "report": str(out_path),
        }
        REPORT["summary"] = summary
        try:
            out_path.write_text(json.dumps(REPORT, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
        print("\n=== SUMMARY ===")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    ok = not REPORT.get("fatal") and not any(not c["ok"] for c in REPORT["checks"])
    return 0 if ok else 1


if __name__ == "__main__":
    if "--watch-secondary" in sys.argv:
        sys.exit(_watch_secondary_main(sys.argv))
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(1)

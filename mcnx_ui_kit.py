#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_ui_kit.py - Acabamento nativo Windows 11 (DPI/DWM para HWND) e
diagnostico amigavel de falhas de inicializacao do Minecraft.

100% biblioteca padrao (ctypes, pathlib, re, time) - zero Tkinter.
"""

import re
import sys
import time
from pathlib import Path


# --------------------------------------------------------------------------- #
# Windows High-DPI + DWM (cantos arredondados nativos, sombra real, dark mode)
# --------------------------------------------------------------------------- #
def _hex_to_colorref(hex_color):
    """Converte '#RRGGBB' para COLORREF (0x00BBGGRR) do Win32."""
    h = str(hex_color or "").lstrip("#")
    if len(h) != 6:
        return 0x00393333
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def apply_windows_chrome_hwnd(hwnd_val, border_hex="#333339", corner_pref=2, dark=True):
    """Aplica acabamento nativo do Windows 11 DWM diretamente a um HWND inteiro."""
    if sys.platform != "win32" or not hwnd_val:
        return False
    ok = False
    try:
        import ctypes
        hwnd = ctypes.c_void_p(int(hwnd_val))
        dwmapi = ctypes.windll.dwmapi
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        DWMWA_WINDOW_CORNER_PREFERENCE = 33
        DWMWA_BORDER_COLOR = 34

        def _set_attr(attr, val):
            v = ctypes.c_int(int(val))
            return dwmapi.DwmSetWindowAttribute(
                hwnd, ctypes.c_uint(attr), ctypes.byref(v), ctypes.sizeof(v)
            ) == 0

        if dark:
            if _set_attr(DWMWA_USE_IMMERSIVE_DARK_MODE, 1):
                ok = True
            else:
                _set_attr(19, 1)
        if corner_pref is not None:
            if _set_attr(DWMWA_WINDOW_CORNER_PREFERENCE, corner_pref):
                ok = True
        if border_hex:
            _set_attr(DWMWA_BORDER_COLOR, _hex_to_colorref(border_hex))
    except Exception:
        pass
    return ok


# --------------------------------------------------------------------------- #
# Geometria de janela: respeita a barra de tarefas (area util do monitor)
# --------------------------------------------------------------------------- #
def _rect_dict(x, y, w, h):
    return {"x": int(x), "y": int(y), "w": int(w), "h": int(h)}


def system_dpi_scale():
    """Escala DPI do sistema (1.0 = 96 DPI)."""
    if sys.platform != "win32":
        return 1.0
    try:
        import ctypes
        try:
            dpi = ctypes.windll.user32.GetDpiForSystem()
            if dpi and dpi > 0:
                return float(dpi) / 96.0
        except Exception:
            pass
        hdc = ctypes.windll.user32.GetDC(0)
        if hdc:
            try:
                gdi = ctypes.windll.gdi32
                gdi.GetDeviceCaps.restype = ctypes.c_int
                dpi = gdi.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
                if dpi and dpi > 0:
                    return float(dpi) / 96.0
            finally:
                ctypes.windll.user32.ReleaseDC(0, hdc)
    except Exception:
        pass
    return 1.0


def _monitor_work_area(hmon):
    import ctypes
    import ctypes.wintypes as wt

    class RECT(ctypes.Structure):
        _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", wt.DWORD)]

    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if hmon and ctypes.windll.user32.GetMonitorInfoW(ctypes.c_void_p(int(hmon)), ctypes.byref(mi)):
        r = mi.rcWork
        if (r.right - r.left) > 0 and (r.bottom - r.top) > 0:
            return _rect_dict(r.left, r.top, r.right - r.left, r.bottom - r.top)
    return None


def primary_work_area():
    """Area util (sem barra de tarefas) do monitor primario."""
    try:
        import ctypes
        import ctypes.wintypes as wt

        class RECT(ctypes.Structure):
            _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]

        r = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0):
            if (r.right - r.left) > 0 and (r.bottom - r.top) > 0:
                return _rect_dict(r.left, r.top, r.right - r.left, r.bottom - r.top)
        sw = ctypes.windll.user32.GetSystemMetrics(0)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        if sw > 0 and sh > 0:
            return _rect_dict(0, 0, sw, sh)
    except Exception:
        pass
    return _rect_dict(0, 0, 1280, 720)


def work_area_for_window(hwnd):
    """Area util do monitor onde a janela (HWND) esta."""
    if sys.platform == "win32" and hwnd:
        try:
            import ctypes
            u32 = ctypes.windll.user32
            u32.MonitorFromWindow.restype = ctypes.c_void_p
            hmon = u32.MonitorFromWindow(ctypes.c_void_p(int(hwnd)), 2)  # MONITOR_DEFAULTTONEAREST
            wa = _monitor_work_area(hmon)
            if wa:
                return wa
        except Exception:
            pass
    return primary_work_area()


def work_area_for_rect(rect):
    """Area util do monitor que contem o centro do rect (fallback: primario)."""
    try:
        cx = int(rect["x"]) + int(rect["w"]) // 2
        cy = int(rect["y"]) + int(rect["h"]) // 2
        if sys.platform == "win32":
            import ctypes
            import ctypes.wintypes as wt

            class POINT(ctypes.Structure):
                _fields_ = [("x", wt.LONG), ("y", wt.LONG)]

            u32 = ctypes.windll.user32
            u32.MonitorFromPoint.argtypes = [POINT, wt.DWORD]
            u32.MonitorFromPoint.restype = ctypes.c_void_p
            hmon = u32.MonitorFromPoint(POINT(cx, cy), 2)
            wa = _monitor_work_area(hmon)
            if wa:
                return wa
    except Exception:
        pass
    return primary_work_area()


def get_window_rect(hwnd):
    """Retangulo fisico atual da janela (None se indisponivel)."""
    if sys.platform != "win32" or not hwnd:
        return None
    try:
        import ctypes
        import ctypes.wintypes as wt

        class RECT(ctypes.Structure):
            _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]

        r = RECT()
        if ctypes.windll.user32.GetWindowRect(ctypes.c_void_p(int(hwnd)), ctypes.byref(r)):
            return _rect_dict(r.left, r.top, r.right - r.left, r.bottom - r.top)
    except Exception:
        pass
    return None


def set_window_rect(hwnd, x, y, w, h):
    """Move/redimensiona a janela em pixels fisicos, sem maximizar por cima da barra de tarefas."""
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        import ctypes
        import ctypes.wintypes as wt
        u32 = ctypes.windll.user32
        hwnd_c = wt.HWND(int(hwnd))
        try:
            if u32.IsIconic(hwnd_c) or u32.IsZoomed(hwnd_c):
                u32.ShowWindow(hwnd_c, 9)  # SW_RESTORE (sai de maximizado/minimizado nativo)
        except Exception:
            pass
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010
        SWP_NOOWNERZORDER = 0x0200
        u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                     ctypes.c_int, ctypes.c_int, wt.UINT]
        u32.SetWindowPos.restype = wt.BOOL
        ok = u32.SetWindowPos(hwnd_c, None, int(x), int(y), int(w), int(h),
                              SWP_NOZORDER | SWP_NOACTIVATE | SWP_NOOWNERZORDER)
        return bool(ok)
    except Exception:
        return False


def clamp_rect_to_work_area(rect, wa, min_w=760, min_h=480):
    """Garante que o rect caiba inteiro na area util do monitor."""
    wa = wa or primary_work_area()
    try:
        w = int(rect.get("w") or 0)
        h = int(rect.get("h") or 0)
    except Exception:
        w, h = 0, 0
    if w <= 0:
        w = min(860, wa["w"])
    if h <= 0:
        h = min(560, wa["h"])
    w = min(max(int(min_w), w), wa["w"])
    h = min(max(int(min_h), h), wa["h"])
    try:
        x = int(rect.get("x"))
        y = int(rect.get("y"))
    except Exception:
        x = wa["x"] + (wa["w"] - w) // 2
        y = wa["y"] + (wa["h"] - h) // 2
    x = max(wa["x"], min(x, wa["x"] + wa["w"] - w))
    y = max(wa["y"], min(y, wa["y"] + wa["h"] - h))
    return _rect_dict(x, y, w, h)


def fit_rect_to_work_area(wa=None, min_w=760, min_h=480, ratio=0.88):
    """Tamanho confortavel (88% da area util) centralizado no monitor, respeitando a barra de tarefas."""
    wa = wa or primary_work_area()
    try:
        r = float(ratio)
    except Exception:
        r = 0.88
    w = min(wa["w"], max(int(min_w), int(round(wa["w"] * r))))
    h = min(wa["h"], max(int(min_h), int(round(wa["h"] * r))))
    x = wa["x"] + (wa["w"] - w) // 2
    y = wa["y"] + (wa["h"] - h) // 2
    return _rect_dict(x, y, w, h)


def initial_window_rect(window_state=None, dpi_scale=None):
    """Geometria inicial (fisica): ultimo tamanho salvo se valido, senao padrao 860x560 ajustado."""
    scale = float(dpi_scale or system_dpi_scale() or 1.0)
    ws = window_state if isinstance(window_state, dict) else None
    if ws and ws.get("w") and ws.get("h"):
        wa = work_area_for_rect(ws)
        rect = clamp_rect_to_work_area(ws, wa)
        if ws.get("maximized"):
            wa2 = work_area_for_rect(rect)
            return _rect_dict(wa2["x"], wa2["y"], wa2["w"], wa2["h"])
        return rect
    wa = primary_work_area()
    wl = wa["w"] / scale
    hl = wa["h"] / scale
    lw = min(860.0, max(760.0, wl - 80.0))
    lh = min(560.0, max(480.0, hl - 90.0))
    lw = min(lw, wl)
    lh = min(lh, hl)
    w = max(1, int(round(lw * scale)))
    h = max(1, int(round(lh * scale)))
    x = wa["x"] + (wa["w"] - w) // 2
    y = wa["y"] + (wa["h"] - h) // 2
    return _rect_dict(x, y, w, h)


# --------------------------------------------------------------------------- #
# Diagnostico amigavel de falhas ao abrir o Minecraft
# --------------------------------------------------------------------------- #
_CRASH_RULES = [
    (
        re.compile(r"Incompatible mods found|ModResolutionException|Could not find required mod", re.IGNORECASE),
        "Conflito ou dependência faltando nos mods Fabric — verifique o console de detalhes.",
        "Fabric mod conflict or missing dependency — check Details console.",
    ),
    (
        re.compile(r"UnsupportedClassVersionError|compiled by a more recent version of the Java Runtime", re.IGNORECASE),
        "Versão do Java incompatível com esta versão do Minecraft.",
        "Incompatible Java version for this Minecraft release.",
    ),
    (
        re.compile(r"OutOfMemoryError|Could not reserve enough space|Invalid maximum heap size", re.IGNORECASE),
        "Memória RAM insuficiente — ajuste a memória em Ajustes.",
        "Out of memory — adjust RAM allocation in Settings.",
    ),
    (
        re.compile(r"GLFW error|Pixel format not accelerated|WGL:|EXCEPTION_ACCESS_VIOLATION.*(?:ig|nvoglv|atio|amd)", re.IGNORECASE),
        "Falha no driver de vídeo / OpenGL — atualize o driver da GPU.",
        "GPU / OpenGL driver error — update your graphics driver.",
    ),
    (
        re.compile(r"MixinApplyError|MixinTransformerError|InvalidMixinException", re.IGNORECASE),
        "Um mod causou conflito de Mixin nesta versão — veja qual mod no console.",
        "A mod caused a Mixin conflict on this version — check Details console.",
    ),
]


def _read_tail(path, max_bytes=32768):
    try:
        p = Path(path)
        if not p.is_file():
            return ""
        size = p.stat().st_size
        with open(p, "rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
            return fh.read(max_bytes).decode("utf-8", "replace")
    except Exception:
        return ""


def diagnose_launch_failure(log_path, mc_dir=None, lang="pt"):
    """Analisa o log de launch (e latest.log recente) e retorna (dica_curta, linha_evidencia)."""
    chunks = []
    if log_path:
        txt = _read_tail(log_path)
        if txt:
            chunks.append(txt)
    if mc_dir:
        latest = Path(mc_dir) / "logs" / "latest.log"
        try:
            if latest.is_file() and (time.time() - latest.stat().st_mtime) <= 90:
                lt = _read_tail(latest)
                if lt:
                    chunks.append(lt)
        except Exception:
            pass
    combined = "\n".join(chunks)
    if not combined.strip():
        return None, ""
    for pattern, msg_pt, msg_en in _CRASH_RULES:
        m = pattern.search(combined)
        if m:
            start = combined.rfind("\n", 0, m.start()) + 1
            end = combined.find("\n", m.end())
            if end < 0:
                end = len(combined)
            evidence = combined[start:end].strip()[:220]
            return (msg_en if lang == "en" else msg_pt), evidence
    return None, ""

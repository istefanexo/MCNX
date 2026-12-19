#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: Nexo — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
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
def enable_dpi_awareness():
    """Ativa DPI_AWARENESS_CONTEXT_UNAWARE_GDISCALED (-5) no Windows 10 1809+/11."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        if hasattr(user32, "SetProcessDpiAwarenessContext"):
            user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
            user32.SetProcessDpiAwarenessContext.restype = ctypes.c_bool
            if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-5)):
                return True
    except Exception:
        pass
    return False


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

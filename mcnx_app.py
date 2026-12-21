#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_app.py - Ponto de entrada moderno do MCNX (Edge WebView2 + pywebview).

Mantem 100% do motor Python existente (DPAPI, Modrinth/CurseForge, SHA-512,
scanner anti-stealer, Auto-Java Adoptium, Quick Play, Backups, .mrpack, Skin)
com interface fluida em HTML5/CSS3/SVG e DWM Windows 11 nativo.
"""

import json
import os
import sys
from pathlib import Path

__author__ = "istefanexo"
__url__ = "https://github.com/istefanexo/MCNX"
__license__ = "Apache-2.0"
__copyright__ = "Copyright (c) 2026 istefanexo (https://github.com/istefanexo)"

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import mcnx
import mcnx_ui_kit
import mcnx_core
from mcnx_api import McnxApi, _resource_path

__version__ = getattr(mcnx, "LAUNCHER_VERSION", "1.0.1")


def _apply_dwm_to_webview_window(window, dark=True, border_hex=None):
    """Aplica cantos arredondados nativos Windows 11 + modo escuro/claro + hairline DWM na janela WinForms."""
    bhex = border_hex or ("#2F2F36" if dark else "#D0D0D8")
    try:
        native = getattr(window, "native", None)
        if native is not None and hasattr(native, "Handle"):
            hwnd = int(native.Handle.ToInt64())
            mcnx_ui_kit.apply_windows_chrome_hwnd(hwnd, border_hex=bhex, corner_pref=2, dark=bool(dark))
            return True
    except Exception:
        pass
    try:
        import ctypes
        hwnd = ctypes.windll.user32.FindWindowW(None, "MCNX")
        if hwnd:
            mcnx_ui_kit.apply_windows_chrome_hwnd(hwnd, border_hex=bhex, corner_pref=2, dark=bool(dark))
            return True
    except Exception:
        pass
    return False


def _write_theme_boot(index_path):
    """Grava o tema salvo num JS sincrono do <head> para aplicar antes do primeiro paint."""
    try:
        st = mcnx_core.load_settings()
        payload = {
            "theme_mode": st.get("theme_mode", "dark"),
            "theme_preset": st.get("theme_preset", "default"),
            "custom_themes": st.get("custom_themes") or [],
            "reduced_motion": bool(st.get("reduced_motion")),
            "low_end_mode": bool(st.get("low_end_mode")),
        }
        js = "window.__MCNX_BOOT_SETTINGS = %s;\n" % json.dumps(payload, ensure_ascii=True)
        out = Path(index_path).parent / "theme-boot.js"
        if out.is_symlink():
            return False
        try:
            if out.is_file() and out.read_text(encoding="utf-8") == js:
                return True
        except Exception:
            pass
        tmp = out.with_name(out.name + ".tmp")
        tmp.write_text(js, encoding="utf-8")
        os.replace(str(tmp), str(out))
        return True
    except Exception:
        return False


def _selftest():
    """Autoteste rapido do executavel MCNX (valida modulos, assets web e pywebview)."""
    info = {"ok": False, "backend": "edgechromium", "has_web": False, "error": ""}
    try:
        import webview  # noqa: F401
        idx = _resource_path("web/index.html")
        info["has_web"] = idx.is_file()
        if not info["has_web"]:
            raise RuntimeError("web/index.html ausente no pacote")
        for rel in ("web/app.js", "web/theme.js", "web/style.css"):
            if not _resource_path(rel).is_file():
                raise RuntimeError("%s ausente no pacote" % rel)
        api = McnxApi()
        boot = api.get_bootstrap()
        info["entries_count"] = len(boot.get("entries") or [])
        info["ok"] = True
    except Exception as exc:
        info["error"] = repr(exc)
    try:
        log_dir = mcnx.ensure_dir(mcnx.HOME / "logs")
        (log_dir / "dnd-selftest.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    except Exception:
        pass
    return 0 if info["ok"] else 1


def main():
    if "--version" in sys.argv:
        print("MCNX %s" % __version__)
        return 0
    if "--dnd-selftest" in sys.argv or "--selftest" in sys.argv:
        return _selftest()

    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("istefanexo.MCNX.1.0")
    except Exception:
        pass

    import webview
    from webview.dom import DOMEventHandler

    api = McnxApi()
    index_path = _resource_path("web/index.html")
    _write_theme_boot(index_path)
    icon_path = _resource_path("mcnx.ico")

    # Ajusta tamanho inicial para caber com folga em qualquer monitor (1366x768 ou 1080p+)
    win_w, win_h = 860, 560
    try:
        import ctypes
        user32 = ctypes.windll.user32
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)
        if sw > 0 and sh > 0:
            win_w = min(860, max(760, sw - 80))
            win_h = min(560, max(480, sh - 90))
    except Exception:
        pass

    st = mcnx_core.load_settings()
    init_dark = st.get("theme_mode", "dark") != "light"
    init_bg = "#121215" if init_dark else "#F5F5F7"

    window = webview.create_window(
        title="MCNX",
        url=str(index_path),
        js_api=api,
        width=win_w,
        height=win_h,
        min_size=(760, 480),
        resizable=True,
        frameless=True,
        easy_drag=False,
        shadow=True,
        background_color=init_bg,
    )
    api.attach_window(window)

    def _on_shown():
        _apply_dwm_to_webview_window(window, dark=init_dark)

    def _on_loaded():
        _apply_dwm_to_webview_window(window, dark=init_dark)
        try:
            def _on_drop(e):
                files = ((e.get("dataTransfer") or {}).get("files")) or []
                paths = [f.get("pywebviewFullPath") for f in files if isinstance(f, dict) and f.get("pywebviewFullPath")]
                if paths:
                    api._emit("files_dropped", {"paths": paths})

            window.dom.document.events.drop += DOMEventHandler(_on_drop, True, True)
            window.dom.document.events.dragover += DOMEventHandler(lambda _e: None, True, True)
        except Exception:
            pass

    window.events.shown += _on_shown
    window.events.loaded += _on_loaded

    storage_dir = str(mcnx.ensure_dir(mcnx.HOME / "webview2-cache"))
    webview.start(
        gui="edgechromium",
        private_mode=False,
        storage_path=storage_dir,
        icon=str(icon_path) if icon_path.is_file() else None,
        debug=("--debug" in sys.argv),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

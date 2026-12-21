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
import re
import subprocess
import sys
import threading
import time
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

__version__ = getattr(mcnx, "LAUNCHER_VERSION", "1.1.0")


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


_SPLASH_SEEN_WAIT = 1.5
_SPLASH_CLOSE_DELAY = 0.25
_SPLASH_W = 360
_SPLASH_H_NORMAL = 108
_SPLASH_H_NOTICE = 138
_SPLASH_H_ERROR = 212
_SPLASH_PRESETS = {
    "default": {"dark": "#121215", "light": "#f5f5f7", "bg_d": "#1d1d22", "bg_l": "#ffffff",
                "accent_d": "#0a84ff", "accent_l": "#007aff"},
    "sakura": {"dark": "#151018", "light": "#fff6f9", "bg_d": "#241a29", "bg_l": "#ffffff",
               "accent_d": "#ff5c93", "accent_l": "#e03e78"},
    "crimson": {"dark": "#141013", "light": "#f9f4f4", "bg_d": "#23191d", "bg_l": "#ffffff",
                "accent_d": "#e63946", "accent_l": "#c81e2b"},
    "emerald": {"dark": "#0f1513", "light": "#f2faf6", "bg_d": "#1b2622", "bg_l": "#ffffff",
                "accent_d": "#10b981", "accent_l": "#059669"},
}


def _safe_hex(v, fallback):
    return v if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else fallback


def _splash_theme(st):
    """Tokens minimos (fundo/superficie/acento) para a telinha de carregamento seguir o tema salvo."""
    preset = str(st.get("theme_preset") or "default")
    if preset.startswith("custom:"):
        cid = preset.split(":", 1)[1]
        for ct in st.get("custom_themes") or []:
            if isinstance(ct, dict) and str(ct.get("id") or "") == cid:
                dark = ct.get("mode", "dark") != "light"
                bg = _safe_hex(ct.get("bg"), "#121215" if dark else "#f5f5f7")
                surface = _safe_hex(ct.get("surface"), "#1d1d22" if dark else "#ffffff")
                accent = _safe_hex(ct.get("accent"), "#0a84ff" if dark else "#007aff")
                return {"dark": dark, "bg": bg, "surface": surface, "accent": accent}
    base = _SPLASH_PRESETS.get(preset, _SPLASH_PRESETS["default"])
    dark = st.get("theme_mode", "dark") != "light"
    return {
        "dark": dark,
        "bg": base["dark"] if dark else base["light"],
        "surface": base["bg_d"] if dark else base["bg_l"],
        "accent": base["accent_d"] if dark else base["accent_l"],
    }


def _acquire_launch_mutex(base):
    """Impede dois cliques simultaneos no atalho da mesma versao de mexerem em mods/ ao mesmo tempo."""
    if sys.platform != "win32":
        return 1
    try:
        import ctypes
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", str(base or "default"))[:48]
        name = "Local\\MCNX_DirectLaunch_%s" % safe
        k32 = ctypes.windll.kernel32
        k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        k32.CreateMutexW.restype = ctypes.c_void_p
        handle = k32.CreateMutexW(None, False, name)
        if not handle:
            return 1
        if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            k32.CloseHandle(ctypes.c_void_p(handle))
            try:
                hwnd = ctypes.windll.user32.FindWindowW(None, "MCNX")
                if hwnd:
                    ctypes.windll.user32.SetForegroundWindow(hwnd)
            except Exception:
                pass
            return None
        return handle
    except Exception:
        return 1


def _release_launch_mutex(handle):
    if sys.platform != "win32" or not handle or handle == 1:
        return
    try:
        import ctypes
        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(handle))
    except Exception:
        pass


def _is_mod_conflict_error(msg):
    low = str(msg or "").lower()
    keys = (
        "conflito", "conflict", "incompatible", "modresolution",
        "fabric.mod.json", "depend", "mods",
    )
    return any(k in low for k in keys)


def _append_direct_log(lines):
    if not lines:
        return
    try:
        log_dir = mcnx.ensure_dir(mcnx.HOME / "logs")
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        with (log_dir / "direct-launch.log").open("a", encoding="utf-8") as fh:
            for line in lines:
                fh.write("[%s] %s\n" % (ts, mcnx_core._redact_text(str(line))))
    except Exception:
        pass


class _SplashBridge:
    """Estado + API JS da telinha de carregamento do atalho direto (worker em segundo plano)."""

    def __init__(self, version, mode_label, lang, theme, low_end, reduced_motion):
        self._lock = threading.Lock()
        self._window = None
        self._run_attempt = None
        self._open_launcher_cb = None
        self._closed = False
        self._running = False
        self._attempt = 0
        self._started = time.time()
        self._idle = threading.Event()
        self._idle.set()
        self._seen = threading.Event()
        self._cancelled = threading.Event()
        self._current_h = _SPLASH_H_NORMAL
        self._base = {
            "version": version,
            "mode_label": mode_label,
            "lang": lang,
            "theme": dict(theme),
            "low_end": bool(low_end),
            "reduced_motion": bool(reduced_motion),
        }
        self._state = {
            "running": False, "done": False, "error": "", "repair_notice": "",
            "stage": "start", "mode": "indeterminate", "frac": 0.0,
            "text": "", "tone": "normal", "attempt": 0,
        }

    def attach_window(self, window):
        self._window = window

    def is_cancelled(self):
        return self._cancelled.is_set()

    def _snapshot_locked(self):
        data = dict(self._base)
        data.update(self._state)
        data["elapsed"] = int(max(0.0, time.time() - self._started))
        data["closed"] = self._closed
        data["cancelled"] = self._cancelled.is_set()
        return data

    def _resize_for_state(self, data):
        win = self._window
        if win is None or self._closed:
            return
        if data.get("error"):
            target_h = _SPLASH_H_ERROR
        elif data.get("repair_notice"):
            target_h = _SPLASH_H_NOTICE
        else:
            target_h = _SPLASH_H_NORMAL
        if target_h == self._current_h:
            return
        self._current_h = target_h
        try:
            dpi = float(mcnx_ui_kit.system_dpi_scale() or 1.0)
            area = mcnx_ui_kit.primary_work_area()
            w_px = int(round(_SPLASH_W * dpi))
            h_px = int(round(target_h * dpi))
            px = int(area["x"]) + max(0, (int(area["w"]) - w_px) // 2)
            py = int(area["y"]) + max(0, (int(area["h"]) - h_px) // 2)
            native = getattr(win, "native", None)
            if native is not None and hasattr(native, "Handle"):
                hwnd = int(native.Handle.ToInt64())
                mcnx_ui_kit.set_window_rect(hwnd, px, py, w_px, h_px)
                return
            if hasattr(win, "resize"):
                win.resize(_SPLASH_W, target_h)
        except Exception:
            pass

    def _push_state(self):
        win = self._window
        if win is None or self._closed:
            return
        with self._lock:
            snap = self._snapshot_locked()
        self._resize_for_state(snap)
        try:
            js = "window.__mcnxSplash && window.__mcnxSplash.applyStatus(%s);" % json.dumps(snap, ensure_ascii=True)
            win.evaluate_js(js)
            if snap.get("done"):
                self._seen.set()
        except Exception:
            pass

    def set_repair_notice(self, message):
        msg = str(message or "").strip()
        if not msg:
            return
        with self._lock:
            self._state["repair_notice"] = msg[:160]
        self._push_state()

    def on_progress(self, payload):
        if not isinstance(payload, dict) or self._cancelled.is_set():
            return
        mode = str(payload.get("mode") or "")
        text = str(payload.get("text") or "")
        if mode == "hidden" or not text:
            return
        try:
            frac = max(0.0, min(1.0, float(payload.get("frac") or 0.0)))
        except Exception:
            frac = 0.0
        with self._lock:
            if not self._running:
                return
            self._state.update(
                mode=mode if mode in ("determinate", "indeterminate") else "indeterminate",
                frac=frac, text=text, tone=str(payload.get("tone") or "normal"),
                stage=str(payload.get("stage") or ""),
            )
        self._push_state()

    def launch(self):
        with self._lock:
            if self._running or self._cancelled.is_set():
                return False
            self._running = True
            self._attempt += 1
            self._started = time.time()
            self._idle.clear()
            self._seen.clear()
            self._state.update(
                running=True, done=False, error="", stage="start", mode="indeterminate",
                frac=0.0, text="", tone="normal", attempt=self._attempt,
            )
        self._push_state()
        threading.Thread(target=self._worker, daemon=True).start()
        return True

    def _worker(self):
        ok, err = False, ""
        try:
            if self._run_attempt is not None and not self._cancelled.is_set():
                ok, err = self._run_attempt()
        except Exception as exc:
            ok, err = False, str(exc)
        if self._cancelled.is_set():
            with self._lock:
                self._running = False
            self._idle.set()
            return
        if ok:
            with self._lock:
                self._running = False
                self._state.update(running=False, done=True, error="", tone="green",
                                   stage="done", mode="determinate", frac=1.0)
            self._idle.set()
            self._push_state()
            self._seen.wait(_SPLASH_SEEN_WAIT)
            time.sleep(_SPLASH_CLOSE_DELAY)
            if not self._closed:
                self.close()
        else:
            lang = self._base["lang"]
            with self._lock:
                self._running = False
                self._state.update(
                    running=False, done=False, tone="red",
                    error=str(err or ("Falha ao iniciar" if lang == "pt" else "Failed to start")),
                )
            self._idle.set()
            self._push_state()

    # --- API exposta ao JS (window.pywebview.api.*) ---
    def get_status(self):
        with self._lock:
            data = self._snapshot_locked()
            done = bool(data.get("done"))
        if done:
            self._seen.set()
        return data

    def retry(self):
        with self._lock:
            can = not self._running and not self._cancelled.is_set() and bool(self._state.get("error"))
        if not can:
            return {"ok": False}
        self.launch()
        return {"ok": True}

    def open_launcher(self):
        self._cancelled.set()
        ok = False
        try:
            if self._open_launcher_cb is not None:
                ok = bool(self._open_launcher_cb())
            else:
                if getattr(sys, "frozen", False) and sys.executable:
                    cmd = [sys.executable]
                else:
                    cmd = [sys.executable, str(Path(__file__).resolve())]
                flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                subprocess.Popen(cmd, cwd=str(HERE), creationflags=flags)
                ok = True
        except Exception:
            ok = False
        self.close()
        return {"ok": ok}

    def cancel(self):
        self._cancelled.set()
        return self.close()

    def close(self):
        win = self._window
        if win is not None and not self._closed:
            try:
                win.destroy()
            except Exception:
                return False
        self._closed = True
        return True

    def wait_idle(self, timeout=None):
        return self._idle.wait(timeout)


def _launch_direct(argv):
    """Modo CLI usado pelos atalhos: abre a versao direto, com toast minimalista de progresso."""
    try:
        idx = argv.index("--launch")
        base = str(argv[idx + 1]).strip() if idx + 1 < len(argv) else ""
    except ValueError:
        return None
    if not mcnx_core._is_safe_version(base):
        return 2
    mutex = _acquire_launch_mutex(base)
    if mutex is None:
        return 0
    try:
        return _launch_direct_locked(argv, base)
    finally:
        _release_launch_mutex(mutex)


def _launch_direct_locked(argv, base):
    mode = ""
    if "--mode" in argv:
        mi = argv.index("--mode")
        if mi + 1 < len(argv):
            mode = str(argv[mi + 1]).strip().lower()

    st = mcnx_core.load_settings()
    if mode in ("vanilla", "fabric", "neoforge"):
        active_loader = mode
    else:
        active_loader = str(st.get("mod_loader") or ("vanilla" if st.get("vanilla_mode") else "fabric")).lower()
        if active_loader not in ("fabric", "neoforge", "vanilla"):
            active_loader = "fabric"
    vanilla_only = (active_loader == "vanilla")
    snap = {
        "offline": False,
        "memory_gb": int(st["memory_gb"]),
        "close_on_launch": False,
        "allow_pre": bool(st["allow_pre"]),
        "vanilla_mode": vanilla_only,
        "mod_loader": active_loader,
        "jvm_profile": str(st.get("jvm_profile") or "auto"),
        "fullscreen": bool(st.get("fullscreen", False)),
        "resolution": str(st.get("resolution") or "default"),
        "lang": str(st.get("lang") or "pt"),
        "quick_play": None,
    }
    pt = str(snap["lang"]).lower().startswith("pt")
    lang = "pt" if pt else "en"
    theme = _splash_theme(st)
    mode_lbl = "Vanilla" if vanilla_only else ("NeoForge + Mods" if active_loader == "neoforge" else "Fabric + Mods")
    bridge = _SplashBridge(
        base, mode_lbl, lang, theme,
        st.get("low_end_mode"),
        bool(st.get("reduced_motion")) or bool(st.get("low_end_mode")),
    )
    api = McnxApi()
    errors = []

    def _capture(name, payload=None):
        if name == "play_error" and isinstance(payload, dict):
            errors.append(str(payload.get("message") or "Falha ao iniciar"))
        elif name == "progress":
            bridge.on_progress(payload)

    api._emit = _capture

    def _run_attempt():
        if bridge.is_cancelled():
            return False, ""
        errors.clear()
        try:
            api._build_entries_local()
        except Exception:
            pass
        if bridge.is_cancelled():
            return False, ""
        try:
            api._play_worker(base, snap)
        except Exception as exc:
            errors.append(str(exc))
        if errors and not vanilla_only and not bridge.is_cancelled() and _is_mod_conflict_error(errors[0]):
            # Segunda chance em segundo plano: repara conflitos da raiz e avisa qual mod foi movido.
            repair_logs = []
            try:
                repaired = mcnx_core.repair_root_mod_conflicts(base, repair_logs.append)
            except Exception as exc:
                repaired = False
                repair_logs.append("Falha no reparo de mods: %s" % exc)
            _append_direct_log(repair_logs)
            if repaired and not bridge.is_cancelled():
                moved = [m for m in repair_logs if ".jar" in m]
                notice = moved[-1] if moved else (
                    "Conflito de mods reparado (movido para _conflitos)." if pt
                    else "Mod conflict repaired (moved to _conflitos)."
                )
                bridge.set_repair_notice(notice)
                errors.clear()
                bridge.on_progress({
                    "mode": "indeterminate", "frac": 0.0, "stage": "mods",
                    "text": "Reparando mods e tentando de novo…" if pt else "Repairing mods and retrying…",
                })
                try:
                    api._play_worker(base, snap)
                except Exception as exc:
                    errors.append(str(exc))
        if bridge.is_cancelled():
            return False, ""
        if errors:
            _append_direct_log(["Erro ao iniciar %s: %s" % (base, errors[0])])
            return False, errors[0]
        return True, ""

    bridge._run_attempt = _run_attempt

    def _show_error_box(err):
        try:
            import ctypes
            msg = "MCNX: não foi possível abrir o Minecraft %s.\n\n%s" % (base, err)
            ctypes.windll.user32.MessageBoxW(None, msg, "MCNX", 0x10)
        except Exception:
            pass

    def _run_now_fallback():
        bridge.launch()
        bridge.wait_idle()
        snap_end = bridge.get_status()
        if snap_end.get("error") and not snap_end.get("cancelled"):
            _show_error_box(snap_end["error"])
            return 1
        return 0

    # Janela nativa Win32 (abre em ~15 ms, sem carregar .NET/WebView2 no atalho direto)
    try:
        import mcnx_splash_win32
        native_win = mcnx_splash_win32.NativeSplashWindow(
            bridge, theme, width=_SPLASH_W, height=_SPLASH_H_NORMAL
        )
        bridge.attach_window(native_win)
        ok_native = native_win.show_and_run(on_ready=bridge.launch)
        if ok_native:
            snap_end = bridge.get_status()
            return 1 if snap_end.get("error") and not snap_end.get("done") and not snap_end.get("cancelled") else 0
    except Exception:
        pass

    loading_path = _resource_path("web/loading.html")
    try:
        import webview
    except Exception:
        webview = None
    if webview is None or not loading_path.is_file():
        return _run_now_fallback()

    win = None
    try:
        dpi = float(mcnx_ui_kit.system_dpi_scale() or 1.0)
        area = mcnx_ui_kit.primary_work_area()
        sw, sh = _SPLASH_W, _SPLASH_H_NORMAL
        w_px = int(round(sw * dpi))
        h_px = int(round(sh * dpi))
        px = int(area["x"]) + max(0, (int(area["w"]) - w_px) // 2)
        py = int(area["y"]) + max(0, (int(area["h"]) - h_px) // 2)
        win = webview.create_window(
            title="MCNX",
            url=str(loading_path),
            js_api=bridge,
            width=sw,
            height=sh,
            x=int(round(px / dpi)),
            y=int(round(py / dpi)),
            resizable=False,
            frameless=True,
            easy_drag=True,
            shadow=True,
            on_top=True,
            focus=False,
            background_color=theme["bg"],
            text_select=False,
            zoomable=False,
        )
    except Exception:
        win = None
    if win is None:
        return _run_now_fallback()

    bridge.attach_window(win)
    icon_path = _resource_path("mcnx.ico")

    def _on_splash_shown():
        _apply_dwm_to_webview_window(win, dark=bool(theme["dark"]),
                                     border_hex="#2F2F36" if theme["dark"] else "#D0D0D8")
        bridge._push_state()

    def _on_splash_closed():
        if not bridge.get_status().get("done"):
            bridge._cancelled.set()

    win.events.shown += _on_splash_shown
    win.events.loaded += _on_splash_shown
    win.events.closed += _on_splash_closed
    bridge.launch()
    try:
        storage_dir = str(mcnx.ensure_dir(mcnx.HOME / "webview2-cache"))
        webview.start(
            gui="edgechromium",
            private_mode=False,
            storage_path=storage_dir,
            icon=str(icon_path) if icon_path.is_file() else None,
            debug=("--debug" in sys.argv),
        )
    except Exception:
        # WebView2 indisponivel: espera o worker em segundo plano e avisa por MessageBox.
        bridge.wait_idle()
        snap_end = bridge.get_status()
        if snap_end.get("error") and not snap_end.get("done") and not snap_end.get("cancelled"):
            _show_error_box(snap_end["error"])
            return 1
        return 0
    snap_end = bridge.get_status()
    return 1 if snap_end.get("error") and not snap_end.get("done") and not snap_end.get("cancelled") else 0


def _selftest():
    """Autoteste rapido do executavel MCNX (valida modulos, assets web e pywebview)."""
    info = {"ok": False, "backend": "edgechromium", "has_web": False, "error": ""}
    try:
        import webview  # noqa: F401
        idx = _resource_path("web/index.html")
        info["has_web"] = idx.is_file()
        if not info["has_web"]:
            raise RuntimeError("web/index.html ausente no pacote")
        for rel in ("web/app.js", "web/features.js", "web/theme.js", "web/style.css", "web/loading.html"):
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
    if "--launch" in sys.argv:
        code = _launch_direct(sys.argv)
        return 0 if code is None else code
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

    # Tamanho inicial: ultimo tamanho salvo ou padrao confortavel dentro da area util (sem taskbar)
    st = mcnx_core.load_settings()
    dpi_scale = mcnx_ui_kit.system_dpi_scale()
    start_rect = mcnx_ui_kit.initial_window_rect(st.get("window_state"), dpi_scale)
    win_w = max(320, int(round(start_rect["w"] / dpi_scale)))
    win_h = max(240, int(round(start_rect["h"] / dpi_scale)))
    win_x = int(round(start_rect["x"] / dpi_scale))
    win_y = int(round(start_rect["y"] / dpi_scale))

    init_dark = st.get("theme_mode", "dark") != "light"
    init_theme = _splash_theme(st)
    init_bg = init_theme.get("bg") or ("#121215" if init_dark else "#F5F5F7")

    window = webview.create_window(
        title="MCNX",
        url=str(index_path),
        js_api=api,
        width=win_w,
        height=win_h,
        x=win_x,
        y=win_y,
        min_size=(640, 440),
        resizable=True,
        frameless=True,
        easy_drag=False,
        shadow=True,
        hidden=True,
        background_color=init_bg,
    )
    api.attach_window(window)

    def _on_closing():
        api.save_window_state()

    def _on_shown():
        api.apply_window_geometry()
        _apply_dwm_to_webview_window(window, dark=init_dark)

    def _on_loaded():
        _apply_dwm_to_webview_window(window, dark=init_dark)
        # Fallback de seguranca: se JS demorar >1.8s, mostra a janela mesmo assim
        threading.Timer(1.8, api.ui_ready).start()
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
    window.events.closing += _on_closing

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

#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_api.py - Ponte backend Python <-> WebView2 (pywebview) do MCNX.

Reutiliza 100% do motor existente (mcnx, mcnx_mods, mcnx_cf, mcnx_scan,
mcnx_skin, mcnx_v3, mcnx_ui_kit e helpers puros de mcnx_core) sem expor
tokens ou segredos ao frontend JS.
"""

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import mcnx
import mcnx_bedrock
import mcnx_core
import mcnx_mods
import mcnx_cf
import mcnx_skin
import mcnx_ui_kit
import mcnx_v3

HERE = Path(__file__).resolve().parent
MC_DIR = mcnx.MC_DIR
HOME = mcnx.HOME
MODS_ROOT = MC_DIR / "mods"
ARCHIVE_ROOT = MODS_ROOT / "Mods Ver"

ALLOWED_EXTERNAL_HOSTS = (
    "microsoft.com",
    "login.live.com",
    "login.microsoftonline.com",
    "modrinth.com",
    "curseforge.com",
    "github.com",
)


def _javaw_running():
    """Verifica se javaw.exe esta rodando sem abrir janela de CMD."""
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq javaw.exe", "/NH"],
            capture_output=True, text=True, timeout=15, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if getattr(out, "returncode", 0) not in (0, None):
            return True
        return "javaw.exe" in (out.stdout or "").lower()
    except Exception:
        return True


def _resource_path(filename):
    for base in (Path(getattr(sys, "_MEIPASS", HERE)), HERE):
        p = base / filename
        if p.is_file():
            return p
    return HERE / filename


def _read_b64_asset(filename):
    try:
        p = _resource_path(filename)
        if p.is_file():
            return base64.b64encode(p.read_bytes()).decode("ascii")
    except Exception:
        pass
    return ""


def _account_snapshot():
    """Resumo seguro da conta ativa e contas salvas (ZERO tokens enviados ao JS)."""
    try:
        acc = mcnx.load_account()
    except Exception:
        acc = None
    now = time.time()
    status = "none"
    name = ""
    uuid = ""
    if isinstance(acc, dict):
        name = str(acc.get("name") or "")
        uuid = str(acc.get("uuid") or "")
        try:
            exp = float(acc.get("expires_at") or 0)
        except Exception:
            exp = 0.0
        if acc.get("access_token") and exp > now + 300:
            status = "ok"
        elif acc.get("refresh_token") or acc.get("access_token"):
            status = "renew"

    saved = []
    try:
        for a in mcnx.list_saved_accounts():
            saved.append({
                "name": str(a.get("name") or "?"),
                "uuid": str(a.get("uuid") or ""),
                "active": bool(a.get("active")),
            })
    except Exception:
        pass
    return {"status": status, "name": name, "uuid": uuid, "saved": saved}


def _avatar_b64(raw_override=None, size=28):
    try:
        skin_obj = None
        if raw_override:
            skin_obj = mcnx_skin.skin_from_png(raw_override)
        if skin_obj is None:
            acc_raw = mcnx_skin.load_account_skin_cache()
            if acc_raw:
                skin_obj = mcnx_skin.skin_from_png(acc_raw)
        if skin_obj is None:
            loc = mcnx_skin.load_local_skin()
            if loc:
                skin_obj = mcnx_skin.skin_from_png(loc[0])
        if skin_obj is None:
            skin_obj = mcnx_skin.default_skin()
        return mcnx_skin.render_skin_head_png_b64(skin_obj, size=size)
    except Exception:
        return ""


class McnxApi:
    """API exposta para window.pywebview.api no frontend WebView2."""

    def __init__(self):
        self._window = None
        self._lock = threading.RLock()
        self._logs = []
        self._busy = False
        self._offline = False
        self._entries = []
        self._bedrock_profile = None
        self._selected_base = ""
        self._login_cancel = None
        self._login_gen = 0
        self._skin_cache = {"skin": None, "raw": None, "variant": "classic", "name": "", "source": "none"}
        self._load_initial_skin()

    def attach_window(self, window):
        self._window = window

    # ------------------------------------------------------------------ #
    # Eventos Python -> JS e Logging (redigido sem segredos)
    # ------------------------------------------------------------------ #
    def _emit(self, event_name, payload=None):
        win = self._window
        if win is None:
            return
        try:
            data = json.dumps({"type": event_name, "data": payload}, ensure_ascii=False)
            win.evaluate_js("window.__mcnxEvent && window.__mcnxEvent(%s);" % data)
        except Exception:
            pass

    def _log(self, msg):
        line = mcnx_core._redact_text(str(msg))
        with self._lock:
            self._logs.append(line)
            if len(self._logs) > 600:
                self._logs = self._logs[-450:]
        self._emit("log", {"line": line})

    def _set_busy(self, val):
        with self._lock:
            self._busy = bool(val)
        self._emit("busy", {"busy": bool(val)})

    def _progress(self, mode, frac=0.0, text="", tone="normal", stage=""):
        self._emit("progress", {"mode": mode, "frac": float(frac or 0.0), "text": text, "tone": tone, "stage": stage})

    # ------------------------------------------------------------------ #
    # Controles de janela
    # ------------------------------------------------------------------ #
    def minimize(self):
        if self._window is not None:
            try:
                self._window.minimize()
            except Exception:
                pass
        return True

    def toggle_maximize(self):
        if self._window is not None:
            try:
                if getattr(self, "_is_maximized", False):
                    self._window.restore()
                    self._is_maximized = False
                else:
                    self._window.maximize()
                    self._is_maximized = True
                return {"maximized": bool(self._is_maximized)}
            except Exception:
                pass
        return {"maximized": False}

    def close(self):
        if self._login_cancel is not None:
            try:
                self._login_cancel.set()
            except Exception:
                pass
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception:
                pass
        return True

    def open_url(self, url):
        if mcnx_core._url_allowed(url, ALLOWED_EXTERNAL_HOSTS):
            try:
                webbrowser.open(str(url))
                return True
            except Exception:
                return False
        return False

    # ------------------------------------------------------------------ #
    # Bootstrap & Versoes
    # ------------------------------------------------------------------ #
    def _detect_bedrock(self, force=False, allow_powershell=True):
        try:
            if force or not allow_powershell:
                self._bedrock_profile = mcnx_bedrock.detect(force=force, allow_powershell=allow_powershell)
            else:
                self._bedrock_profile = mcnx_bedrock.detect()
        except Exception:
            self._bedrock_profile = None
        return self._bedrock_profile

    def _bedrock_entry(self):
        bent = mcnx_bedrock.make_entry(self._bedrock_profile) if self._bedrock_profile else None
        return dict(bent) if bent else None

    def _is_bedrock(self, base):
        return mcnx_bedrock.is_bedrock_base(base)

    def _bedrock_msg(self, key="content"):
        pt = (mcnx_core.load_settings().get("lang") or "pt") == "pt"
        msgs = {
            "content": ("O Minecraft Bedrock roda só em modo Vanilla por aqui — mods/addons do Bedrock não são gerenciados.",
                        "Minecraft Bedrock runs Vanilla-only here — Bedrock mods/addons are not managed."),
            "delete": ("A versão Bedrock é gerenciada pelo Windows/Xbox e não pode ser excluída por aqui.",
                       "The Bedrock installation is managed by Windows/Xbox and cannot be deleted here."),
            "not_found": ("Minecraft Bedrock não encontrado neste PC.",
                          "Minecraft Bedrock was not found on this PC."),
        }
        pair = msgs.get(key) or msgs["content"]
        return pair[0] if pt else pair[1]

    def _build_entries_local(self):
        cached = mcnx_core._read_versions_cache()
        if cached:
            entries = mcnx_core.build_entries(manifest_ids=cached)
        else:
            entries = mcnx_core.build_entries(include_manifest=False)
        self._detect_bedrock(allow_powershell=False)  # bootstrap rapido: PowerShell so em background/refresh
        self._entries = entries
        installed_bases = {e["base"] for e in entries if e["installed"]}
        raiz = mcnx_core.detect_root_version(installed_bases)
        st = mcnx_core.load_settings()
        last_v = st.get("last_version") or ""
        if not self._selected_base or not any(e["base"] == self._selected_base for e in entries):
            if last_v and any(e["base"] == last_v for e in entries):
                self._selected_base = last_v
            elif raiz and any(e["base"] == raiz and e["installed"] for e in entries):
                self._selected_base = raiz
            elif entries:
                self._selected_base = entries[0]["base"]
        return entries

    def _enrich_entries(self, entries):
        st_mods = mcnx_core.load_state()
        cur_root = st_mods.get("current") or ""
        root_n = len(mcnx_core.root_jars())
        archive_counts = {}
        try:
            if ARCHIVE_ROOT.is_dir() and not mcnx_core._is_symlink_or_reparse(ARCHIVE_ROOT):
                for d in ARCHIVE_ROOT.iterdir():
                    if d.is_dir() and not mcnx_core._is_symlink_or_reparse(d):
                        archive_counts[d.name] = len(mcnx_core.archive_jars(d.name))
        except Exception:
            pass
        out = []
        for e in entries:
            base = e["base"]
            installed = bool(e["installed"])
            n_mods = root_n if cur_root == base else archive_counts.get(base, 0)
            v_jar = (MC_DIR / "versions" / base / (base + ".jar")).exists() if installed else False
            out.append({
                "base": base,
                "launch_id": e["launch_id"],
                "kind": e["kind"],
                "installed": installed,
                "vanilla_ready": bool(v_jar),
                "mod_count": n_mods,
            })
        return out

    def get_bootstrap(self):
        st = dict(mcnx_core.load_settings())
        entries = self._enrich_entries(self._build_entries_local())
        # Dispara atualizacao silenciosa do manifesto e avatar da conta em background
        threading.Thread(target=self._bg_manifest, daemon=True).start()
        threading.Thread(target=self._bg_sync_avatar, daemon=True).start()
        self._log("MCNX pronto. %d versões listadas." % len(entries))
        return {
            "app_version": getattr(mcnx, "LAUNCHER_VERSION", "1.0.1"),
            "portable": bool(getattr(mcnx, "IS_PORTABLE", False)),
            "settings": st,
            "max_ram_gb": int(mcnx_core._total_ram_gb()),
            "offline": bool(self._offline),
            "logo_b64": _read_b64_asset("mcnx_header.png"),
            "entries": entries,
            "bedrock": self._bedrock_entry(),
            "selected_base": self._selected_base,
            "logs": list(self._logs),
        }

    def get_bootstrap_extra(self):
        return {
            "account": _account_snapshot(),
            "avatar_b64": _avatar_b64(size=28),
            "quick_worlds": [{"folder": w["folder"], "name": w["name"], "date": w["date"], "size": w["size_text"]} for w in mcnx_v3.list_worlds(MC_DIR, limit=6)],
            "quick_servers": mcnx_v3.list_servers(MC_DIR)[:6],
        }

    def _bg_manifest(self):
        try:
            before = mcnx_core._read_versions_cache()
            ids = mcnx_core._fetch_manifest_ids()
            if ids and ids != before:
                entries = mcnx_core.build_entries(manifest_ids=ids)
                self._entries = entries
                bases = {e["base"] for e in entries}
                if self._selected_base not in bases:
                    st = mcnx_core.load_settings()
                    last_v = st.get("last_version") or ""
                    installed_bases = {e["base"] for e in entries if e["installed"]}
                    raiz = mcnx_core.detect_root_version(installed_bases)
                    if last_v in bases:
                        self._selected_base = last_v
                    elif raiz in installed_bases:
                        self._selected_base = raiz
                    elif entries:
                        self._selected_base = entries[0]["base"]
                    else:
                        self._selected_base = ""
                self._emit("manifest_updated", {
                    "entries": self._enrich_entries(entries),
                    "selected_base": self._selected_base,
                    "bedrock": self._bedrock_entry(),
                })
        except Exception:
            pass

    def detect_bedrock(self):
        """Re-detecta o Minecraft Bedrock (ignora o cache) para a aba Bedrock."""
        self._detect_bedrock(force=True)
        return {"entry": self._bedrock_entry()}

    def _bg_sync_avatar(self):
        if self._offline:
            return
        acc = _account_snapshot()
        if acc["status"] not in ("ok", "renew"):
            return
        try:
            cur = mcnx.current_account(allow_prompt=False)
            tok = cur.get("access_token") if isinstance(cur, dict) else None
            if not tok:
                return
            mcnx_core._add_secret(tok, cur.get("refresh_token"))
            raw, variant = mcnx_skin.fetch_account_skin(tok)
            if raw:
                mcnx_skin.save_account_skin_cache(raw)
                if self._skin_cache.get("source") == "none":
                    self._skin_cache.update({
                        "skin": mcnx_skin.skin_from_png(raw),
                        "variant": variant if variant in ("classic", "slim") else "classic",
                        "source": "account",
                    })
                self._emit("avatar_updated", {"avatar_b64": _avatar_b64(raw_override=raw, size=28)})
        except Exception:
            pass

    def select_version(self, base):
        if mcnx_core._is_safe_version(base):
            self._selected_base = base
            st = mcnx_core.load_settings()
            st["last_version"] = base
            mcnx_core.save_settings()
        return {"selected_base": self._selected_base}

    # ------------------------------------------------------------------ #
    # Configuracoes & Conta Microsoft
    # ------------------------------------------------------------------ #
    def update_setting(self, key, value):
        st = mcnx_core.load_settings()
        if key == "lang" and value in ("pt", "en"):
            st["lang"] = value
        elif key == "memory_gb":
            st["memory_gb"] = max(2, min(int(mcnx_core._total_ram_gb()), int(value)))
        elif key in ("close_on_launch", "allow_pre", "vanilla_mode", "fullscreen", "reduced_motion", "low_end_mode"):
            st[key] = bool(value)
        elif key == "jvm_profile" and value in ("auto", "zgc", "g1gc", "none"):
            st["jvm_profile"] = value
        elif key == "resolution" and value in ("default", "1280x720", "1920x1080", "2560x1440"):
            st["resolution"] = value
        elif key == "theme_mode" and value in ("dark", "light"):
            st["theme_mode"] = value
        elif key == "theme_preset":
            v = str(value or "default").lower()
            custom_ids = {"custom:" + t["id"] for t in (st.get("custom_themes") or [])}
            if v in mcnx_core._BUILTIN_THEMES or v in custom_ids:
                st["theme_preset"] = v
            else:
                return {"ok": False}
        else:
            return {"ok": False}
        mcnx_core.save_settings()
        self._log("Configuração %s = %s." % (key, st[key]))
        return {"ok": True, "settings": dict(st)}

    def save_custom_theme(self, payload):
        if not isinstance(payload, dict):
            return {"ok": False, "error": "Dados inválidos."}
        name = str(payload.get("name") or "").strip()[:32]
        if not name:
            return {"ok": False, "error": "Dê um nome ao tema."}
        mode = str(payload.get("mode") or "dark").lower()
        if mode not in ("dark", "light"):
            mode = "dark"
        accent = str(payload.get("accent") or "").strip().lower()
        bg = str(payload.get("bg") or "").strip().lower()
        surface = str(payload.get("surface") or "").strip().lower()
        if not all(mcnx_core._HEX_COLOR_RE.match(c) for c in (accent, bg, surface)):
            return {"ok": False, "error": "Cores inválidas."}
        raw_id = str(payload.get("id") or "").strip().lower()
        if not raw_id or not mcnx_core._THEME_ID_RE.match(raw_id):
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:18] or "tema"
            raw_id = "%s-%s" % (slug, os.urandom(2).hex())
        st = mcnx_core.load_settings()
        themes = list(st.get("custom_themes") or [])
        item = {"id": raw_id, "name": name, "mode": mode, "accent": accent, "bg": bg, "surface": surface}
        replaced = False
        for i, existing in enumerate(themes):
            if existing.get("id") == raw_id:
                themes[i] = item
                replaced = True
                break
        if not replaced:
            if len(themes) >= 12:
                return {"ok": False, "error": "Limite de 12 temas personalizados atingido."}
            themes.append(item)
        st["custom_themes"] = mcnx_core._sanitize_custom_themes(themes)
        st["theme_preset"] = "custom:" + raw_id
        st["theme_mode"] = mode
        mcnx_core.save_settings()
        self._log("Tema personalizado salvo: %s." % name)
        return {"ok": True, "settings": dict(st), "theme": item}

    def delete_custom_theme(self, theme_id):
        tid = str(theme_id or "").strip().lower()
        st = mcnx_core.load_settings()
        themes = [t for t in (st.get("custom_themes") or []) if t.get("id") != tid]
        st["custom_themes"] = themes
        if st.get("theme_preset") == "custom:" + tid:
            st["theme_preset"] = "default"
        mcnx_core.save_settings()
        self._log("Tema personalizado removido: %s." % tid)
        return {"ok": True, "settings": dict(st)}

    def apply_window_theme(self, dark=True, border_hex="#2F2F36"):
        """Sincroniza modo escuro/claro e cor de borda DWM do Windows 11 com o tema atual."""
        if not self._window:
            return False
        bhex = str(border_hex or ("#2F2F36" if dark else "#D0D0D8"))
        if not mcnx_core._HEX_COLOR_RE.match(bhex):
            bhex = "#2F2F36" if dark else "#D0D0D8"
        try:
            native = getattr(self._window, "native", None)
            if native is not None and hasattr(native, "Handle"):
                hwnd = int(native.Handle.ToInt64())
                return bool(mcnx_ui_kit.apply_windows_chrome_hwnd(hwnd, border_hex=bhex, corner_pref=2, dark=bool(dark)))
        except Exception:
            pass
        return False

    def toggle_offline(self):
        self._offline = not self._offline
        self._log("Conta: modo %s." % ("Offline" if self._offline else "Microsoft"))
        return {"offline": self._offline, "account": _account_snapshot()}

    def switch_account(self, uuid):
        switched = mcnx.switch_saved_account(uuid)
        if not switched:
            return {"ok": False}
        self._offline = False
        self._log("Conta alternada para %s." % (switched.get("name") or "?"))
        threading.Thread(target=self._bg_sync_avatar, daemon=True).start()
        return {"ok": True, "offline": False, "account": _account_snapshot(), "avatar_b64": _avatar_b64(size=28)}

    def logout_account(self):
        try:
            cur = mcnx.load_account()
            if isinstance(cur, dict) and cur.get("uuid"):
                mcnx.remove_saved_account(cur["uuid"])
            else:
                mcnx.logout_account()
            self._log("Conta Microsoft removida deste computador.")
            return {"ok": True, "account": _account_snapshot(), "avatar_b64": _avatar_b64(size=28)}
        except Exception as exc:
            return {"ok": False, "error": mcnx_core._redact_text(str(exc))[:180]}

    def start_login(self):
        self.cancel_login()
        self._login_gen += 1
        gen = self._login_gen
        cancel = threading.Event()
        self._login_cancel = cancel

        def _worker():
            try:
                pending = mcnx.auth_begin()
            except Exception as exc:
                if not cancel.is_set() and gen == self._login_gen:
                    self._emit("login_state", {"state": "error", "message": mcnx_core._redact_text(str(exc))[:200]})
                return
            if cancel.is_set() or gen != self._login_gen:
                return
            uri = str(pending.get("verification_uri") or "https://www.microsoft.com/link")
            code = str(pending.get("user_code") or "")
            self._emit("login_state", {"state": "waiting", "user_code": code, "verification_uri": uri})
            self.open_url(uri)
            try:
                acc = mcnx.auth_poll(pending, quiet=True, cancel_event=cancel)
            except Exception as exc:
                if not cancel.is_set() and gen == self._login_gen:
                    self._emit("login_state", {"state": "error", "message": mcnx_core._redact_text(str(exc))[:200]})
                return
            if cancel.is_set() or gen != self._login_gen:
                return
            if isinstance(acc, dict):
                mcnx_core._add_secret(acc.get("access_token"), acc.get("refresh_token"))
            self._offline = False
            self._log("Conectado como %s." % (acc.get("name") or "?"))
            self._emit("login_state", {
                "state": "success",
                "account": _account_snapshot(),
                "offline": False,
            })
            threading.Thread(target=self._bg_sync_avatar, daemon=True).start()

        threading.Thread(target=_worker, daemon=True).start()
        return {"ok": True}

    def cancel_login(self):
        self._login_gen += 1
        if self._login_cancel is not None:
            try:
                self._login_cancel.set()
            except Exception:
                pass
            self._login_cancel = None
        return {"ok": True}

    # ------------------------------------------------------------------ #
    # Jogar & Quick Play (pipeline completo + Auto-Java + Assets paralelos)
    # ------------------------------------------------------------------ #
    def play(self, base, quick_play=None):
        if self._busy:
            return {"ok": False, "error": "busy"}
        is_bed = self._is_bedrock(base)
        if not is_bed and not mcnx_core._is_safe_version(base):
            return {"ok": False, "error": "versao invalida"}
        st = mcnx_core.load_settings()
        if is_bed:
            self._detect_bedrock()  # cache de 60s; pega update/desinstalacao recente
            if self._bedrock_profile is None:
                return {"ok": False, "error": self._bedrock_msg("not_found")}
            base = self._bedrock_profile.get("base") or base
        else:
            # Bedrock tem aba propria: nao mexe na versao Java selecionada/last_version.
            self._selected_base = base
            st["last_version"] = base
            mcnx_core.save_settings()
        snap = {
            "offline": bool(self._offline),
            "memory_gb": int(st["memory_gb"]),
            "close_on_launch": bool(st["close_on_launch"]),
            "allow_pre": bool(st["allow_pre"]),
            "vanilla_mode": bool(st.get("vanilla_mode", False)),
            "jvm_profile": str(st.get("jvm_profile") or "auto"),
            "fullscreen": bool(st.get("fullscreen", False)),
            "resolution": str(st.get("resolution") or "default"),
            "lang": str(st.get("lang") or "pt"),
            "quick_play": None if is_bed else quick_play,
        }
        with self._lock:
            if self._busy:
                return {"ok": False, "error": "busy"}
            self._busy = True
        self._emit("busy", {"busy": True})
        self._emit("play_error", None)
        self._progress("indeterminate", 0.0, "Preparando…" if snap["lang"] == "pt" else "Preparing…", stage="version")
        try:
            if is_bed:
                threading.Thread(target=self._bedrock_play_worker, args=(self._bedrock_profile, snap), daemon=True).start()
            else:
                threading.Thread(target=self._play_worker, args=(base, snap), daemon=True).start()
        except Exception as exc:
            self._set_busy(False)
            return {"ok": False, "error": mcnx_core._redact_text(str(exc))[:160]}
        return {"ok": True}

    def _pick_account(self, snap):
        if snap["offline"]:
            acc = mcnx.offline_account()
            self._log("Modo offline: %s" % acc.get("name"))
            return acc, False
        try:
            acc = mcnx.current_account(allow_prompt=False)
        except Exception as exc:
            self._log("Falha ao obter conta Microsoft (%s)." % type(exc).__name__)
            acc = None
        if isinstance(acc, dict) and acc.get("access_token"):
            mcnx_core._add_secret(acc.get("access_token"), acc.get("refresh_token"))
            try:
                if float(acc.get("expires_at") or 0) > time.time() + 60:
                    self._log("Conta: %s" % acc.get("name"))
                    return acc, False
            except Exception:
                pass
        self._log("AVISO: conta Microsoft indisponível/expirada — usando modo offline.")
        return mcnx.offline_account(), True

    def _play_worker(self, version, snap):
        pt = (snap["lang"] == "pt")
        try:
            def _lib_prog(done, tot, _fn=""):
                self._progress("determinate", done / max(1, tot),
                               ("Baixando bibliotecas (%d de %d)…" if pt else "Downloading libraries (%d of %d)…") % (done, tot),
                               stage="version")

            def _ast_prog(done, tot, _fn=""):
                self._progress("determinate", done / max(1, tot),
                               ("Baixando recursos (%d de %d)…" if pt else "Downloading assets (%d of %d)…") % (done, tot),
                               stage="version")

            options = {
                "quiet": True,
                "memory_jvm": ["-Xmx%dG" % snap["memory_gb"]],
                "memory_gb": snap["memory_gb"],
                "jvm_profile": snap["jvm_profile"],
                "fullscreen": snap["fullscreen"],
                "progress_cb": _lib_prog,
                "assets_progress_cb": _ast_prog,
            }
            res_str = snap["resolution"]
            if "x" in res_str and not snap["fullscreen"]:
                try:
                    rw, rh = res_str.split("x", 1)
                    options["width"] = int(rw)
                    options["height"] = int(rh)
                except Exception:
                    pass
            qp = snap.get("quick_play")
            if isinstance(qp, dict) and qp.get("kind") and qp.get("target"):
                if qp["kind"] == "world":
                    options["quick_play_world"] = str(qp["target"])
                elif qp["kind"] == "server":
                    options["quick_play_server"] = str(qp["target"])

            account, warn_offline = self._pick_account(snap)
            mcnx_core.ensure_vanilla_json(version, self._log)
            vanilla_only = bool(snap["vanilla_mode"])
            vanilla_jar = MC_DIR / "versions" / version / (version + ".jar")

            if vanilla_only:
                self._log("Modo Vanilla ativo: pulando Fabric e mods.")
                fabric_id = None
                final_id = version
            else:
                if not vanilla_jar.exists():
                    self._progress("indeterminate", 0.0, "Baixando arquivos do jogo…" if pt else "Downloading game files…", stage="version")
                    self._log("Primeira vez da %s: baixando base e recursos em paralelo..." % version)
                    vchain = mcnx.version_chain(MC_DIR, version)
                    mcnx.build_classpath(MC_DIR, vchain, version, quiet=True, progress_cb=_lib_prog)
                    n_ast = mcnx.ensure_assets(MC_DIR, vchain, quiet=True, progress_cb=_ast_prog)
                    self._log("Base %s pronta (%d recursos baixados)." % (version, n_ast))
                self._progress("indeterminate", 0.0, "Preparando Fabric…" if pt else "Preparing Fabric…", stage="fabric")
                fabric_id = mcnx_core.find_fabric_profile(version)
                if not fabric_id:
                    try:
                        fabric_id = mcnx_mods.install_fabric(version)
                        self._log("Fabric instalado: %s" % fabric_id)
                    except Exception as exc:
                        self._log("Sem Fabric para %s (%s) — abrindo vanilla." % (version, exc))
                        fabric_id = None
                final_id = fabric_id or version

            # Java preflight com Auto-Download Adoptium Temurin
            comp = None
            try:
                chain = mcnx.version_chain(MC_DIR, final_id) or []
                for ce in chain:
                    jv = ce.get("javaVersion") or {}
                    if jv.get("component"):
                        comp = jv["component"]
                        break
                mcnx.find_java(comp, MC_DIR)
            except Exception:
                major = mcnx_v3.java_major_from_component(comp, version)
                self._progress("indeterminate", 0.0,
                               ("Baixando Java %d oficial…" if pt else "Downloading official Java %d…") % major,
                               stage="java")
                mcnx_v3.ensure_java_runtime(major, log=self._log)
                mcnx.find_java(comp, MC_DIR)

            # Mods (somente no modo Fabric)
            installed_bases = {e["base"] for e in self._entries if e["installed"]}
            installed_bases.add(version)
            if fabric_id:
                slugs = mcnx_core.mods_set_slugs(self._log)
                archive = ARCHIVE_ROOT / version
                self._log("Verificando %d mods para %s (Modrinth, SHA-512)..." % (len(slugs), version))
                downloaded = []
                downloaded_by_slug = {}
                done_n = 0
                ap = snap["allow_pre"]
                with ThreadPoolExecutor(max_workers=4) as pool:
                    futs = {pool.submit(mcnx_core.download_mod_for_version, s, version, archive, self._log, ap): s for s in slugs}
                    for fut in as_completed(futs):
                        slug = futs[fut]
                        done_n += 1
                        self._progress("determinate", done_n / max(1, len(slugs)),
                                       ("Verificando mods (%d de %d)…" if pt else "Checking mods (%d of %d)…") % (done_n, len(slugs)),
                                       stage="mods")
                        try:
                            res = fut.result()
                            if res:
                                downloaded.append(Path(res))
                                downloaded_by_slug[slug] = Path(res)
                        except Exception as exc:
                            self._log("  %s: pulado (%s)" % (slug, exc))

                # Inclui mods manuais da versao
                st_m = mcnx_core.load_state()
                for mn in (st_m.get("manual_mods") or {}).get(version, []) or []:
                    if not mcnx_core._is_safe_jar_name(mn):
                        continue
                    cands = [archive / mn]
                    if st_m.get("current") == version:
                        cands.append(MODS_ROOT / mn)
                    for mp in cands:
                        if mp.is_file() and mp.name not in {p.name for p in downloaded}:
                            try:
                                mcnx_core._scan_jar_or_raise(mp, mp.name, self._log, "manual " + mp.name)
                                downloaded.append(mp)
                                downloaded_by_slug.setdefault(Path(mn).stem, mp)
                            except Exception:
                                pass
                            break

                if downloaded_by_slug:
                    self._progress("indeterminate", 0.0, "Resolvendo conflitos…" if pt else "Resolving conflicts…", stage="mods")
                    downloaded_by_slug, ok_res = mcnx_core.resolve_conflicts(
                        downloaded_by_slug, slugs, version, archive, self._log, allow_pre=ap
                    )
                    if not ok_res:
                        raise RuntimeError("Conflitos de mods não resolvidos automaticamente." if pt
                                           else "Mod conflicts could not be resolved automatically.")
                    downloaded = list(downloaded_by_slug.values())

                mcnx_core.prepare_mods(version, self._log, installed_bases, only_files=downloaded or None)
                problems = mcnx_core.check_root_before_launch(version, self._log)
                if problems:
                    raise RuntimeError("Conflito de mods detectado antes de abrir — veja Detalhes." if pt
                                       else "Mod conflict detected before launch — check Details.")

            # Abrir Minecraft
            self._progress("indeterminate", 0.0, "Abrindo Minecraft…" if pt else "Opening Minecraft…", stage="launch")
            proc, log_path = mcnx_core.launch_process(final_id, dict(account), options, "gui-launch")
            self._log("Minecraft %s iniciado%s." % (version, " (Fabric)" if fabric_id else " (Vanilla)"))
            deadline = time.time() + 1.0
            rc = None
            while time.time() < deadline:
                rc = proc.poll()
                if rc is not None:
                    break
                time.sleep(0.05)
            if rc is not None and rc != 0:
                hint, ev = mcnx_ui_kit.diagnose_launch_failure(log_path, MC_DIR, lang=snap["lang"])
                if ev:
                    self._log("Diagnóstico: %s" % ev)
                msg = hint or (("O Minecraft fechou ao iniciar (código %s)." if pt else "Minecraft exited on start (code %s).") % rc)
                self._emit("play_error", {"message": msg})
                self._progress("hidden", 0.0, "")
                return

            self._emit("manifest_updated", {"entries": self._enrich_entries(self._build_entries_local())})
            if warn_offline:
                self._progress("hidden", 1.0, "Aberto em modo Offline" if pt else "Opened in Offline mode", tone="amber", stage="done")
            else:
                self._progress("hidden", 1.0, "Minecraft aberto!" if pt else "Minecraft opened!", tone="green", stage="done")
            if snap["close_on_launch"]:
                time.sleep(0.35)
                self.close()
        except Exception as exc:
            self._log("ERRO: %s" % exc)
            self._log(traceback.format_exc())
            self._emit("play_error", {"message": mcnx_core._redact_text(str(exc))[:220]})
            self._progress("hidden", 0.0, "")
        finally:
            self._set_busy(False)

    def _bedrock_play_worker(self, profile, snap):
        pt = (snap["lang"] == "pt")
        label = profile.get("label") or "Bedrock"
        try:
            self._progress("indeterminate", 0.0,
                           ("Abrindo %s (Vanilla)…" if pt else "Launching %s (Vanilla)…") % label,
                           stage="launch")
            self._log("Bedrock roda em modo Vanilla — mods/addons do Bedrock não são gerenciados." if pt
                      else "Bedrock runs Vanilla-only — Bedrock mods/addons are not managed.")
            res = mcnx_bedrock.launch(profile)
            method = (res or {}).get("method") or "?"
            self._log("%s iniciado (%s)." % (label, method))
            self._progress("hidden", 1.0, ("%s aberto!" if pt else "%s opened!") % label,
                           tone="green", stage="done")
            # Bedrock: o shell retorna antes do jogo subir; mantem o MCNX aberto para mostrar erro/diagnostico.
        except Exception as exc:
            self._log("ERRO (Bedrock): %s" % exc)
            self._log(traceback.format_exc())
            self._emit("play_error", {"message": mcnx_core._redact_text(str(exc))[:220]})
            self._progress("hidden", 0.0, "")
        finally:
            self._set_busy(False)

    def copy_error(self):
        with self._lock:
            raw = "\n".join(self._logs)
        summary = mcnx_v3.build_support_summary(raw, MC_DIR, redact_fn=mcnx_core._redact_text)
        try:
            subprocess.run(["clip"], input=summary.encode("utf-16le"), check=True, creationflags=subprocess.CREATE_NO_WINDOW)
            return {"ok": True}
        except Exception:
            return {"ok": False, "text": summary}

    # ------------------------------------------------------------------ #
    # Excluir versao
    # ------------------------------------------------------------------ #
    def delete_version(self, base):
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("delete")}
        if self._busy or not mcnx_core._is_safe_version(base):
            return {"ok": False, "error": "Versão inválida ou operação em andamento."}
        if _javaw_running():
            return {"ok": False, "error": "Feche o Minecraft antes de excluir."}
        vroot = MC_DIR / "versions"
        targets = []
        vdir = vroot / base
        if vdir.is_dir() and mcnx_core._is_within(vdir, vroot):
            targets.append(vdir)
        if vroot.is_dir():
            for d in vroot.iterdir():
                if d.is_dir() and (d.name.startswith("fabric-loader-") or d.name.startswith("iris-fabric-loader-")):
                    if d.name.rsplit("-", 1)[-1] == base and mcnx_core._is_within(d, vroot):
                        targets.append(d)
        arch = ARCHIVE_ROOT / base
        if arch.is_dir() and mcnx_core._is_within(arch, ARCHIVE_ROOT):
            targets.append(arch)
        if not targets:
            return {"ok": False, "error": "Versão não está instalada."}
        for p in targets:
            shutil.rmtree(p, ignore_errors=False)
        self._log("Versão %s excluída (%d pastas)." % (base, len(targets)))
        entries = self._enrich_entries(self._build_entries_local())
        return {"ok": True, "entries": entries, "selected_base": self._selected_base, "bedrock": self._bedrock_entry()}

    # ------------------------------------------------------------------ #
    # Conteudo: Mods, Shaders, Texturas, Mundos & Backups
    # ------------------------------------------------------------------ #
    def _collect_mods(self, base):
        if not mcnx_core._is_safe_version(base):
            return []
        st = mcnx_core.load_state()
        manual_set = set((st.get("manual_mods") or {}).get(base, []) or [])
        is_current = (st.get("current") == base)
        dirs = []
        if is_current and MODS_ROOT.is_dir():
            dirs.append(MODS_ROOT)
        arch = ARCHIVE_ROOT / base
        if arch.is_dir() and mcnx_core._is_within(arch, ARCHIVE_ROOT):
            dirs.append(arch)

        by_key = {}
        for d in dirs:
            try:
                for p in sorted(d.iterdir(), key=lambda x: x.name.lower()):
                    if not p.is_file() or mcnx_core._is_symlink_or_reparse(p):
                        continue
                    nm = p.name
                    if nm.lower().endswith(".jar"):
                        enabled, base_jar = True, nm
                    elif nm.lower().endswith(".jar.disabled"):
                        enabled, base_jar = False, nm[:-len(".disabled")]
                    else:
                        continue
                    if not mcnx_core._is_safe_jar_name(base_jar):
                        continue
                    key = base_jar.lower()
                    if key in by_key:
                        by_key[key]["paths"].append(str(p))
                        if enabled:
                            by_key[key]["enabled"] = True
                        continue
                    display, ver = Path(base_jar).stem, ""
                    try:
                        meta = mcnx_core._jar_meta(p)
                        if isinstance(meta, dict):
                            display = str(meta.get("name") or meta.get("id") or display)
                            ver = str(meta.get("version") or "")
                    except Exception:
                        pass
                    by_key[key] = {
                        "base_jar": base_jar,
                        "display": display[:48],
                        "version": ver[:24],
                        "enabled": enabled,
                        "manual": base_jar in manual_set,
                        "paths": [str(p)],
                    }
            except Exception:
                pass
        return sorted(by_key.values(), key=lambda x: x["display"].lower())

    def list_content(self, base):
        if self._is_bedrock(base):
            return {"mods": [], "shaders": [], "packs": [], "worlds": [], "servers": []}
        mods = self._collect_mods(base)
        shaders = [
            {"name": s["name"], "display": s["display"], "enabled": s["enabled"], "size": s["size_text"]}
            for s in mcnx_v3.list_packs(MC_DIR, "shader")
        ]
        packs = [
            {"name": s["name"], "display": s["display"], "enabled": s["enabled"], "size": s["size_text"]}
            for s in mcnx_v3.list_packs(MC_DIR, "resourcepack")
        ]
        worlds = [
            {"folder": w["folder"], "name": w["name"], "date": w["date"], "size": w["size_text"]}
            for w in mcnx_v3.list_worlds(MC_DIR)
        ]
        servers = mcnx_v3.list_servers(MC_DIR)
        return {"mods": mods, "shaders": shaders, "packs": packs, "worlds": worlds, "servers": servers}

    def toggle_mod(self, base, base_jar, enabled):
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("content")}
        if _javaw_running():
            return {"ok": False, "error": "Feche o Minecraft antes de alterar mods."}
        mods = self._collect_mods(base)
        target = next((m for m in mods if m["base_jar"].lower() == str(base_jar).lower()), None)
        if not target:
            return {"ok": False, "error": "Mod não encontrado."}
        changed = False
        for ps in target["paths"]:
            p = Path(ps)
            if not p.exists():
                continue
            if enabled and p.name.lower().endswith(".jar.disabled"):
                dst = p.with_name(p.name[:-len(".disabled")])
            elif (not enabled) and p.name.lower().endswith(".jar"):
                dst = p.with_name(p.name + ".disabled")
            else:
                continue
            if mcnx_core._is_within(dst, MODS_ROOT) or mcnx_core._is_within(dst, ARCHIVE_ROOT):
                os.replace(str(p), str(dst))
                changed = True
        if changed:
            self._log("Mod %s: %s." % (target["display"], "ativado" if enabled else "desativado"))
        return {"ok": True, "enabled": bool(enabled)}

    def toggle_all_mods(self, base, enabled):
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("content")}
        if _javaw_running():
            return {"ok": False, "error": "Feche o Minecraft antes de alterar mods."}
        mods = self._collect_mods(base)
        n = 0
        for m in mods:
            if bool(m["enabled"]) == bool(enabled):
                continue
            for ps in m["paths"]:
                p = Path(ps)
                if not p.exists():
                    continue
                if enabled and p.name.lower().endswith(".jar.disabled"):
                    dst = p.with_name(p.name[:-len(".disabled")])
                elif (not enabled) and p.name.lower().endswith(".jar"):
                    dst = p.with_name(p.name + ".disabled")
                else:
                    continue
                if mcnx_core._is_within(dst, MODS_ROOT) or mcnx_core._is_within(dst, ARCHIVE_ROOT):
                    os.replace(str(p), str(dst))
                    n += 1
        self._log("%d mod(s) %s em %s." % (n, "ativados" if enabled else "desativados", base))
        return {"ok": True, "count": n, "mods": self._collect_mods(base)}

    def remove_mod(self, base, base_jar):
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("content")}
        if _javaw_running():
            return {"ok": False, "error": "Feche o Minecraft antes de remover mods."}
        mods = self._collect_mods(base)
        target = next((m for m in mods if m["base_jar"].lower() == str(base_jar).lower()), None)
        if not target:
            return {"ok": False}
        for ps in target["paths"]:
            p = Path(ps)
            if p.is_file() and (mcnx_core._is_within(p, MODS_ROOT) or mcnx_core._is_within(p, ARCHIVE_ROOT)):
                p.unlink()
        st = mcnx_core.load_state()
        mm = st.get("manual_mods") or {}
        if isinstance(mm.get(base), list) and target["base_jar"] in mm[base]:
            mm[base] = [x for x in mm[base] if x != target["base_jar"]]
            st["manual_mods"] = mm
            mcnx_core.save_state(st)
        self._log("Mod removido: %s." % target["display"])
        return {"ok": True, "mods": self._collect_mods(base)}

    def check_and_apply_updates(self, base):
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("content")}
        if self._busy:
            return {"ok": False, "error": "Operação em andamento."}
        mods = [m for m in self._collect_mods(base) if m["enabled"] and m["paths"]]
        jar_paths = [Path(m["paths"][0]) for m in mods]
        if not jar_paths:
            return {"ok": True, "updated": 0}
        allow_pre = bool(mcnx_core.load_settings().get("allow_pre"))
        try:
            upds = mcnx_v3.check_mod_updates(jar_paths, base, allow_pre=allow_pre)
            if not upds:
                self._log("Atualizador (%s): todos os mods já estão atualizados." % base)
                return {"ok": True, "updated": 0}
            n = 0
            for u in upds:
                try:
                    mcnx_v3.apply_mod_update(
                        u, scan_fn=lambda raw, fn: mcnx_core._scan_jar_or_raise(raw, fn, self._log, "update " + fn)
                    )
                    n += 1
                    self._log("Atualizado: %s -> %s" % (u["filename"], u["new_version"]))
                except Exception as exc:
                    self._log("Falha ao atualizar %s: %s" % (u.get("filename"), exc))
            return {"ok": True, "updated": n, "mods": self._collect_mods(base)}
        except Exception as exc:
            return {"ok": False, "error": mcnx_core._redact_text(str(exc))[:180]}

    def export_mrpack(self, base):
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("content")}
        if self._window is None:
            return {"ok": False}
        import webview
        mods = [m for m in self._collect_mods(base) if m["enabled"] and m["paths"]]
        if not mods:
            return {"ok": False, "error": "Nenhum mod ativo para exportar."}
        res = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            save_filename="mcnx-%s.mrpack" % base,
            file_types=("Modrinth Modpack (*.mrpack)",),
        )
        if not res:
            return {"ok": False, "cancelled": True}
        out_path = res[0] if isinstance(res, (list, tuple)) else str(res)
        info = mcnx_v3.export_mrpack(base, [Path(m["paths"][0]) for m in mods], out_path)
        self._log("Modpack exportado: %s (%d Modrinth, %d locais)."
                  % (info["path"].name, info["referenced"], info["embedded"]))
        return {"ok": True, "filename": info["path"].name, "referenced": info["referenced"], "embedded": info["embedded"]}

    def toggle_pack(self, kind, name, enabled):
        packs = mcnx_v3.list_packs(MC_DIR, kind)
        target = next((p for p in packs if p["name"] == name), None)
        if not target:
            return {"ok": False}
        ok = mcnx_v3.toggle_pack(target, bool(enabled), MC_DIR, kind)
        return {"ok": ok, "name": target["name"], "enabled": target["enabled"]}

    def remove_pack(self, kind, name):
        packs = mcnx_v3.list_packs(MC_DIR, kind)
        target = next((p for p in packs if p["name"] == name), None)
        if not target:
            return {"ok": False}
        ok = mcnx_v3.remove_pack(target, MC_DIR, kind)
        return {"ok": ok}

    def backup_world(self, folder):
        try:
            dst = mcnx_v3.backup_world(MC_DIR, folder)
            self._log("Backup de '%s' salvo em %s." % (folder, dst.name))
            return {"ok": True, "filename": dst.name}
        except Exception as exc:
            return {"ok": False, "error": mcnx_core._redact_text(str(exc))[:180]}

    def open_folder(self, kind, base=None):
        if base and self._is_bedrock(base):
            return False
        if kind == "backups":
            mcnx.ensure_dir(mcnx_v3.BACKUPS_DIR)
            os.startfile(str(mcnx_v3.BACKUPS_DIR))
            return True
        if kind == "shaders":
            target = MC_DIR / "shaderpacks"
        elif kind == "packs":
            target = MC_DIR / "resourcepacks"
        elif kind == "screenshots":
            target = MC_DIR / "screenshots"
        elif kind == "version_mods" and base and mcnx_core._is_safe_version(base):
            target = ARCHIVE_ROOT / base if (ARCHIVE_ROOT / base).is_dir() else MODS_ROOT
        else:
            target = MODS_ROOT
        return bool(mcnx_core._open_folder(target))

    # ------------------------------------------------------------------ #
    # Instalar arquivos (.jar / .zip / .mrpack) via dialogo ou Drag & Drop
    # ------------------------------------------------------------------ #
    def pick_install_files(self, base):
        if self._is_bedrock(base):
            msg = self._bedrock_msg("content")
            return {"ok": False, "error": msg, "errors": [msg]}
        if self._window is None:
            return {"ok": False}
        import webview
        files = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=True,
            file_types=("Mods / Shaders / Modpacks (*.jar;*.zip;*.mrpack)", "All files (*.*)"),
        )
        if not files:
            return {"ok": False, "cancelled": True}
        return self.install_files(list(files), base)

    def install_files(self, paths, base):
        if self._is_bedrock(base):
            msg = self._bedrock_msg("content")
            return {"ok": False, "installed": [], "errors": [msg], "error": msg}
        if self._busy:
            return {"ok": False, "error": "Operação em andamento."}
        paths = [str(p) for p in (paths or []) if str(p).strip()]
        if not paths:
            return {"ok": False, "error": "Nenhum arquivo."}
        installed_msgs = []
        errors = []
        archive = ARCHIVE_ROOT / base if mcnx_core._is_safe_version(base) else None

        for p_str in paths:
            p = Path(p_str)
            low = p.name.lower()
            try:
                if low.endswith(".zip"):
                    k, dst = mcnx_v3.install_zip_pack(p, MC_DIR)
                    installed_msgs.append("%s: %s" % ("Shader" if k == "shader" else "Textura", dst.name))
                    self._log("Instalado (%s): %s" % (k, dst.name))
                elif low.endswith(".mrpack"):
                    if archive is None:
                        errors.append("Selecione uma versão primeiro.")
                        continue
                    res = mcnx_v3.install_mrpack(
                        p, archive, log=self._log,
                        scan_fn=lambda raw, fn: mcnx_core._scan_jar_or_raise(raw, fn, self._log, "mrpack " + fn),
                    )
                    st_m = mcnx_core.load_state()
                    mm = st_m.get("manual_mods") or {}
                    lst = list(mm.get(base) or [])
                    for jp in res["installed_jars"]:
                        if jp.name not in lst:
                            lst.append(jp.name)
                    mm[base] = lst
                    st_m["manual_mods"] = mm
                    mcnx_core.save_state(st_m)
                    installed_msgs.append("Modpack %s (%d mods)" % (res["name"], len(res["installed_jars"])))
                elif low.endswith(".jar"):
                    if archive is None:
                        errors.append("Selecione uma versão primeiro.")
                        continue
                    if not mcnx_core._is_safe_jar_name(p.name):
                        errors.append("Nome inválido: %s" % p.name)
                        continue
                    raw = p.read_bytes()
                    meta = mcnx_core._meta_from_bytes(raw)
                    if not meta:
                        errors.append("%s não é um mod Fabric válido." % p.name)
                        continue
                    mcnx_core._scan_jar_or_raise(raw, p.name, self._log, "drop " + p.name)
                    archive.mkdir(parents=True, exist_ok=True)
                    dst = archive / p.name
                    mcnx._atomic_write_bytes(dst, raw)
                    st_m = mcnx_core.load_state()
                    if st_m.get("current") == base and MODS_ROOT.is_dir():
                        mcnx._atomic_write_bytes(MODS_ROOT / p.name, raw)
                    mm = st_m.get("manual_mods") or {}
                    lst = list(mm.get(base) or [])
                    if p.name not in lst:
                        lst.append(p.name)
                    mm[base] = lst
                    st_m["manual_mods"] = mm
                    mcnx_core.save_state(st_m)
                    installed_msgs.append(str(meta.get("name") or p.name))
                    self._log("Mod instalado: %s" % p.name)
                else:
                    errors.append("Formato não suportado: %s" % p.name)
            except Exception as exc:
                errors.append("%s: %s" % (p.name, exc))
                self._log("Erro ao instalar %s: %s" % (p.name, exc))

        self._emit("content_changed", {"base": base})
        return {"ok": bool(installed_msgs), "installed": installed_msgs, "errors": errors}

    # ------------------------------------------------------------------ #
    # Explorar (Modrinth + CurseForge: Mods, Shaders e Texturas)
    # ------------------------------------------------------------------ #
    def search_catalog(self, query, base, source="all", project_type="mod"):
        q = str(query or "").strip()
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("content"), "hits": []}
        if not q:
            return {"ok": True, "hits": []}
        is_bed = False
        ver_base = base
        hits = []
        # 1) Modrinth (suporta mod, shader e resourcepack!)
        if source in ("all", "modrinth") or project_type != "mod":
            try:
                facets = [["project_type:" + project_type]]
                if project_type == "mod":
                    facets.append(["categories:fabric"])
                if ver_base and mcnx_core._is_safe_version(ver_base):
                    facets.append(["versions:" + ver_base])
                params = urllib.parse.urlencode({
                    "query": q, "limit": "14", "facets": json.dumps(facets),
                })
                data = mcnx_mods.api("/search?" + params)
                for h in (data.get("hits") or []):
                    hits.append({
                        "source": "modrinth",
                        "project_type": project_type,
                        "id": str(h.get("project_id") or h.get("slug") or ""),
                        "slug": str(h.get("slug") or ""),
                        "title": str(h.get("title") or h.get("slug") or "?"),
                        "author": str(h.get("author") or ""),
                        "description": str(h.get("description") or "")[:130],
                        "downloads": int(h.get("downloads") or 0),
                        "icon_url": str(h.get("icon_url") or ""),
                    })
            except Exception as exc:
                self._log("Busca Modrinth falhou: %s" % exc)

        # 2) CurseForge (para mods)
        if project_type == "mod" and source in ("all", "curseforge") and mcnx_cf is not None:
            try:
                # Bedrock: sem filtro de versao Java (game_version="" e rejeitado por mcnx_cf)
                cf_hits = mcnx_cf.search_mods(q, game_version=(None if is_bed else base), limit=10)
                seen_titles = {h["title"].lower() for h in hits}
                for h in cf_hits:
                    t_low = str(h.get("title") or "").lower()
                    if source == "all" and t_low in seen_titles:
                        continue
                    hits.append({
                        "source": "curseforge",
                        "project_type": "mod",
                        "id": str(h.get("project_id") or ""),
                        "slug": str(h.get("slug") or ""),
                        "title": str(h.get("title") or "?"),
                        "author": str(h.get("author") or ""),
                        "description": str(h.get("description") or "")[:130],
                        "downloads": int(h.get("downloads") or 0),
                        "icon_url": "",
                    })
            except Exception as exc:
                self._log("Busca CurseForge falhou: %s" % exc)

        hits.sort(key=lambda x: x["downloads"], reverse=True)
        return {"ok": True, "hits": hits[:20]}

    def install_catalog_item(self, hit, base):
        if self._is_bedrock(base):
            return {"ok": False, "error": self._bedrock_msg("content")}
        if self._busy:
            return {"ok": False, "error": "Operação em andamento."}
        if not isinstance(hit, dict):
            return {"ok": False, "error": "Item inválido."}
        ptype = hit.get("project_type") or "mod"
        src = hit.get("source") or "modrinth"
        allow_pre = bool(mcnx_core.load_settings().get("allow_pre"))
        try:
            if ptype in ("shader", "resourcepack") and src == "modrinth":
                slug = hit.get("slug") or hit.get("id")
                qpath = "/project/%s/version?game_versions=%s" % (
                    urllib.parse.quote(str(slug), safe=""),
                    urllib.parse.quote(json.dumps([base]), safe=""),
                )
                vers = mcnx_mods.api(qpath)
                if not vers:
                    vers = mcnx_mods.api("/project/%s/version" % urllib.parse.quote(str(slug), safe=""))
                if not vers:
                    return {"ok": False, "error": "Nenhuma build encontrada."}
                chosen = vers[0]
                finfo = mcnx_mods.primary_file(chosen)
                raw = mcnx.http(finfo["url"], as_json=False, timeout=180)
                exp512 = (finfo.get("hashes") or {}).get("sha512")
                if exp512 and hashlib.sha512(raw).hexdigest() != exp512:
                    return {"ok": False, "error": "SHA-512 inválido."}
                target_dir = MC_DIR / ("shaderpacks" if ptype == "shader" else "resourcepacks")
                target_dir.mkdir(parents=True, exist_ok=True)
                fname = Path(str(finfo["filename"])).name
                mcnx._atomic_write_bytes(target_dir / fname, raw)
                self._log("%s instalado: %s" % ("Shader" if ptype == "shader" else "Textura", fname))
                self._emit("content_changed", {"base": base})
                return {"ok": True, "filename": fname}

            # Mod Fabric (Modrinth ou CurseForge)
            if not mcnx_core._is_safe_version(base):
                return {"ok": False, "error": "Selecione uma versão primeiro."}
            archive = ARCHIVE_ROOT / base
            archive.mkdir(parents=True, exist_ok=True)
            if src == "modrinth":
                slug = hit.get("slug") or hit.get("id")
                dest = mcnx_core.download_mod_for_version(slug, base, archive, self._log, allow_pre=allow_pre)
                if not dest:
                    return {"ok": False, "error": "Sem build Fabric compatível para %s." % base}
                dest = Path(dest)
            else:
                mod_id = int(hit["id"])
                finfo = mcnx_cf.pick_file(mod_id, base, allow_pre=allow_pre)
                if not finfo:
                    return {"ok": False, "error": "Sem build CurseForge para %s." % base}
                pf = mcnx_cf.primary_file(finfo)
                raw = mcnx.http(pf["url"], as_json=False, timeout=180)
                mcnx_cf.verify_file(finfo, raw)
                fname = Path(str(pf["filename"])).name
                mcnx_core._scan_jar_or_raise(raw, fname, self._log, "cf " + fname)
                dest = archive / fname
                mcnx._atomic_write_bytes(dest, raw)

            st_m = mcnx_core.load_state()
            if st_m.get("current") == base and MODS_ROOT.is_dir() and dest.is_file():
                shutil.copy2(str(dest), str(MODS_ROOT / dest.name))
            mm = st_m.get("manual_mods") or {}
            lst = list(mm.get(base) or [])
            if dest.name not in lst:
                lst.append(dest.name)
            mm[base] = lst
            st_m["manual_mods"] = mm
            mcnx_core.save_state(st_m)
            self._emit("content_changed", {"base": base})
            return {"ok": True, "filename": dest.name}
        except Exception as exc:
            self._log("Falha ao instalar %s: %s" % (hit.get("title"), exc))
            return {"ok": False, "error": str(exc)[:180]}

    # ------------------------------------------------------------------ #
    # Skin (Frente + Costas, Clássico/Slim, escolher PNG, aplicar na conta)
    # ------------------------------------------------------------------ #
    def _load_initial_skin(self):
        loaded = mcnx_skin.load_local_skin()
        if loaded:
            raw, variant, name = loaded
            self._skin_cache.update({
                "skin": mcnx_skin.skin_from_png(raw), "raw": raw,
                "variant": variant, "name": name, "source": "local",
            })
            return
        acc_raw = mcnx_skin.load_account_skin_cache()
        if acc_raw:
            self._skin_cache.update({
                "skin": mcnx_skin.skin_from_png(acc_raw), "raw": None,
                "variant": "classic", "name": "", "source": "account",
            })
            return
        self._skin_cache.update({"skin": mcnx_skin.default_skin(), "raw": None, "variant": "classic", "name": "", "source": "none"})

    def get_skin_state(self):
        sc = self._skin_cache
        skin = sc.get("skin") or mcnx_skin.default_skin()
        var = sc.get("variant") or "classic"
        bg = (28, 28, 33)
        return {
            "front_b64": mcnx_skin.render_skin_front_png_b64(skin, variant=var, width=180, height=260, bg=bg),
            "back_b64": mcnx_skin.render_skin_back_png_b64(skin, variant=var, width=180, height=260, bg=bg),
            "variant": var,
            "name": sc.get("name") or "",
            "source": sc.get("source") or "none",
            "width": getattr(skin, "width", 64),
            "height": getattr(skin, "height", 64),
            "has_raw": bool(sc.get("raw")),
        }

    def set_skin_variant(self, variant):
        if variant not in ("classic", "slim"):
            return self.get_skin_state()
        self._skin_cache["variant"] = variant
        try:
            mcnx_skin.save_variant(variant, self._skin_cache.get("name") if self._skin_cache.get("raw") else None)
        except Exception:
            pass
        return self.get_skin_state()

    def pick_skin_file(self):
        if self._window is None:
            return {"ok": False}
        import webview
        files = self._window.create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=False,
            file_types=("Minecraft Skin PNG (*.png)",),
        )
        if not files:
            return {"ok": False, "cancelled": True}
        p = Path(files[0])
        try:
            raw = p.read_bytes()
            skin_obj = mcnx_skin.skin_from_png(raw)
            var = self._skin_cache.get("variant") or "classic"
            mcnx_skin.save_local_skin(raw, var, p.name)
            self._skin_cache.update({"skin": skin_obj, "raw": raw, "name": p.name, "source": "file"})
            self._emit("avatar_updated", {"avatar_b64": _avatar_b64(raw_override=raw, size=28)})
            self._log("Skin carregada: %s (%dx%d)." % (p.name, skin_obj.width, skin_obj.height))
            return {"ok": True, "state": self.get_skin_state()}
        except Exception as exc:
            return {"ok": False, "error": mcnx_core._redact_text(str(exc))[:180]}

    def apply_skin(self):
        raw = self._skin_cache.get("raw")
        if not raw:
            return {"ok": False, "error": "Escolha um arquivo PNG primeiro."}
        if self._offline:
            return {"ok": False, "error": "Saia do modo Offline para aplicar na conta Microsoft."}
        try:
            acc = mcnx.current_account(allow_prompt=False)
            tok = acc.get("access_token") if isinstance(acc, dict) else None
            if not tok:
                return {"ok": False, "error": "Conecte sua conta Microsoft primeiro."}
            mcnx_core._add_secret(tok, acc.get("refresh_token"))
            var = self._skin_cache.get("variant") or "classic"
            mcnx_skin.upload_skin(tok, raw, var)
            mcnx_skin.save_account_skin_cache(raw)
            self._emit("avatar_updated", {"avatar_b64": _avatar_b64(raw_override=raw, size=28)})
            self._log("Skin aplicada na conta Microsoft!")
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": mcnx_core._redact_text(str(exc))[:180]}

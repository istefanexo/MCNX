#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_core.py - Logica pura do MCNX (sem Tkinter):
configuracoes, seguranca/redaction, cache de manifesto/Modrinth,
gerenciamento de mods por versao (Mods Ver/<versao>/), resolucao automatica
de conflitos, download verificado e launch do Minecraft.
"""

import functools
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import mcnx  # noqa: E402

try:
    import mcnx_mods  # noqa: E402
except Exception:
    mcnx_mods = None

try:
    import mcnx_scan  # noqa: E402
except Exception:
    mcnx_scan = None

MC_DIR = mcnx.MC_DIR
HOME = mcnx.HOME
MODS_ROOT = MC_DIR / "mods"
ARCHIVE_ROOT = MODS_ROOT / "Mods Ver"
STATE_FILE = HOME / "gui-mods-state.json"
SETTINGS_FILE = HOME / "gui-settings.json"
MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
MIN_VERSION = "1.12.2"
VERSION_RE = re.compile(r"^\d+\.\d+(\.\d+)?$")

MODRINTH_DISK_CACHE_FILE = HOME / "cache" / "modrinth-meta.json"
VERSIONS_CACHE_FILE = HOME / "cache" / "versions-manifest.json"

_settings_cache = None
_settings_lock = threading.RLock()
_meta_cache = None
_meta_cache_lock = threading.Lock()
_meta_disk_loaded = False
_meta_disk_dirty = 0.0
_jar_meta_cache = {}
_jar_meta_lock = threading.Lock()
_JAR_META_CACHE_MAX = 512
_candidate_cache = {}
_candidate_cache_lock = threading.Lock()
_CANDIDATE_CACHE_MAX = 256
_state_lock = threading.RLock()


# --------------------------------------------------------------------------- #
# Configuracoes persistentes (%LOCALAPPDATA%\MCNX\gui-settings.json)
# --------------------------------------------------------------------------- #
def _total_ram_gb():
    try:
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        st = MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(st)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
            return max(2, int(round(st.ullTotalPhys / 1073741824.0)))
    except Exception:
        pass
    return 16


_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_THEME_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
_BUILTIN_THEMES = ("default", "sakura", "crimson", "emerald")


def _sanitize_custom_themes(raw):
    out = []
    seen = set()
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict) or len(out) >= 12:
            continue
        tid = str(item.get("id") or "").strip().lower()
        if not _THEME_ID_RE.match(tid) or tid in seen:
            continue
        name = str(item.get("name") or "").strip()[:32]
        if not name:
            continue
        mode = str(item.get("mode") or "dark").lower()
        if mode not in ("dark", "light"):
            mode = "dark"
        accent = str(item.get("accent") or "#0a84ff").lower()
        bg = str(item.get("bg") or ("#121215" if mode == "dark" else "#f5f5f7")).lower()
        surface = str(item.get("surface") or ("#1d1d22" if mode == "dark" else "#ffffff")).lower()
        if not (_HEX_COLOR_RE.match(accent) and _HEX_COLOR_RE.match(bg) and _HEX_COLOR_RE.match(surface)):
            continue
        seen.add(tid)
        out.append({
            "id": tid,
            "name": name,
            "mode": mode,
            "accent": accent,
            "bg": bg,
            "surface": surface,
        })
    return out


_UI_SCALES = ("auto", "small", "medium", "large")


def _sanitize_window_state(raw):
    """Valida a geometria salva da janela: {x,y,w,h,maximized} ou None."""
    if not isinstance(raw, dict):
        return None
    try:
        x = int(raw.get("x"))
        y = int(raw.get("y"))
        w = int(raw.get("w"))
        h = int(raw.get("h"))
    except Exception:
        return None
    if not (400 <= w <= 12000 and 300 <= h <= 12000):
        return None
    if abs(x) > 30000 or abs(y) > 30000:
        return None
    return {"x": x, "y": y, "w": w, "h": h, "maximized": raw.get("maximized") is True}


def load_settings():
    global _settings_cache
    with _settings_lock:
        if _settings_cache is None:
            data = {}
            try:
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            except Exception:
                data = {}
            if not isinstance(data, dict):
                data = {}
            lang = data.get("lang")
            try:
                mem = int(data.get("memory_gb") or 2)
            except Exception:
                mem = 2
            ram = int(_total_ram_gb())
            mem = max(2, min(ram, mem))
            if "low_end_mode" in data:
                low_end_mode = data.get("low_end_mode") is True
            else:
                low_end_mode = ram <= 4 or (os.cpu_count() or 4) <= 2
            jvm_prof = str(data.get("jvm_profile") or "auto").lower()
            if jvm_prof not in ("auto", "zgc", "g1gc", "none"):
                jvm_prof = "auto"
            last_ver = str(data.get("last_version") or "").strip()
            if last_ver and (len(last_ver) > 48 or not (
                    VERSION_RE.match(last_ver) or re.match(r"^bedrock-\d+(?:\.\d+){1,3}$", last_ver))):
                last_ver = ""
            res_val = str(data.get("resolution") or "default").lower()
            if res_val not in ("default", "1280x720", "1920x1080", "2560x1440"):
                res_val = "default"
            theme_mode = str(data.get("theme_mode") or "dark").lower()
            if theme_mode not in ("dark", "light"):
                theme_mode = "dark"
            custom_themes = _sanitize_custom_themes(data.get("custom_themes"))
            custom_ids = {"custom:" + t["id"] for t in custom_themes}
            theme_preset = str(data.get("theme_preset") or "default").lower()
            if theme_preset not in _BUILTIN_THEMES and theme_preset not in custom_ids:
                theme_preset = "default"
            ui_scale = str(data.get("ui_scale") or "auto").lower()
            if ui_scale not in _UI_SCALES:
                ui_scale = "auto"
            window_state = _sanitize_window_state(data.get("window_state"))
            vanilla_flag = data.get("vanilla_mode", False) is True
            mod_loader = str(data.get("mod_loader") or ("vanilla" if vanilla_flag else "fabric")).lower()
            if mod_loader not in ("fabric", "neoforge", "vanilla"):
                mod_loader = "vanilla" if vanilla_flag else "fabric"
            vanilla_flag = (mod_loader == "vanilla")
            _settings_cache = {
                "lang": lang if lang in ("pt", "en") else "pt",
                "memory_gb": mem,
                "close_on_launch": data.get("close_on_launch", True) is not False,
                "allow_pre": data.get("allow_pre", False) is True,
                "vanilla_mode": vanilla_flag,
                "mod_loader": mod_loader,
                "jvm_profile": jvm_prof,
                "last_version": last_ver,
                "fullscreen": data.get("fullscreen", False) is True,
                "resolution": res_val,
                "theme_mode": theme_mode,
                "theme_preset": theme_preset,
                "custom_themes": custom_themes,
                "reduced_motion": data.get("reduced_motion", False) is True,
                "low_end_mode": low_end_mode,
                "auto_update": data.get("auto_update", True) is not False,
                "ui_scale": ui_scale,
                "window_state": window_state,
            }
        return _settings_cache


def save_settings():
    try:
        with _settings_lock:
            payload = json.dumps(load_settings(), indent=2)
        _atomic_write_text(SETTINGS_FILE, payload)
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# Seguranca: caminhos/nomes/URLs, redaction, scanner e escrita atomica
# --------------------------------------------------------------------------- #
_SAFE_VERSION_MAX = 40
_SAFE_NAME_MAX = 180
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_MOD_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,63}$")
_MANIFEST_HOSTS = ("piston-meta.mojang.com", "piston-data.mojang.com", "launchermeta.mojang.com")
_MAX_REMOTE_JAR = 200 * 1024 * 1024
_META_JSON_LIMIT = 2 * 1024 * 1024
_NESTED_JAR_LIMIT = 64 * 1024 * 1024
_BAD_NAME_CHARS = set('<>:"|?*')
_known_secrets = set()
_secrets_lock = threading.Lock()
_SECRET_PATTERNS = [
    (re.compile(r"(--accessToken\s*=?\s*)\S+", re.IGNORECASE), r"\1***"),
    (re.compile(r"(--session\s*=?\s*)\S+", re.IGNORECASE), r"\1***"),
    (re.compile(r"(Bearer\s+)\S+", re.IGNORECASE), r"\1***"),
    (re.compile(r"((?:access|refresh)[_-]?token\s*[\"']?\s*[:=]\s*[\"']?)[^\s\"',;}\]]+", re.IGNORECASE), r"\1***"),
    (re.compile(r"eyJ[A-Za-z0-9._-]{20,}"), "***"),
]


def _atomic_write_bytes(path, raw):
    """Delega para a escrita atomica (tmp + fsync + os.replace) de mcnx.py."""
    mcnx._atomic_write_bytes(path, raw)


def _atomic_write_text(path, text):
    _atomic_write_bytes(path, str(text).encode("utf-8"))


def _add_secret(*values):
    """Registra segredos conhecidos (tokens) para mascaramento central no log."""
    with _secrets_lock:
        for v in values:
            if isinstance(v, str) and len(v) >= 6:
                _known_secrets.add(v)


def _redact_text(text):
    """Mascara tokens/segredos: --accessToken/--session, Bearer, JWT, access_token/refresh_token e segredos conhecidos."""
    out = str(text)
    with _secrets_lock:
        secrets = list(_known_secrets)
    for sec in sorted(secrets, key=len, reverse=True):
        if sec:
            out = out.replace(sec, "***")
    for pat, repl in _SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


def _is_safe_version(v):
    """Nome de versao seguro: str curta, formato numerico (1.12.2), >= MIN_VERSION, sem caminho."""
    if not isinstance(v, str) or not v or len(v) > _SAFE_VERSION_MAX:
        return False
    if any(c in v for c in ("/", "\\", ":", "\x00")) or ".." in v:
        return False
    if not VERSION_RE.match(v):
        return False
    try:
        return mcnx.version_cmp(v, MIN_VERSION) >= 0
    except Exception:
        return False


def _is_safe_jar_name(name):
    if not isinstance(name, str) or not name or len(name) > _SAFE_NAME_MAX or len(name) <= 4:
        return False
    if not name.lower().endswith(".jar"):
        return False
    if Path(name).name != name or name in (".", "..") or ".." in name:
        return False
    if any(ord(c) < 32 or c in _BAD_NAME_CHARS for c in name):
        return False
    return True


def _safe_remote_filename(name):
    return _is_safe_jar_name(name)


def _is_symlink_or_reparse(path):
    """True se for symlink/junction/reparse point (ou se nao der para verificar: fail-closed)."""
    try:
        p = Path(path)
        if p.is_symlink():
            return True
        st = os.lstat(str(p))
        attrs = getattr(st, "st_file_attributes", 0)
        if attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
            return True
        return False
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _is_within(path, root):
    """Resolve os dois caminhos e confere se `path` esta dentro de `root`."""
    try:
        return Path(path).resolve().is_relative_to(Path(root).resolve())
    except Exception:
        return False


def _url_allowed(url, hosts):
    try:
        u = urllib.parse.urlparse(str(url))
        if u.scheme != "https":
            return False
        host = (u.hostname or "").lower()
        if not host:
            return False
        return any(host == h or host.endswith("." + h) for h in hosts)
    except Exception:
        return False


def _manifest_url_ok(url):
    return _url_allowed(url, _MANIFEST_HOSTS)


def _modrinth_url_ok(url):
    hosts = tuple(getattr(mcnx_mods, "CDN_HOSTS", ()) or ()) or ("cdn.modrinth.com", "cdn-raw.modrinth.com")
    return _url_allowed(url, hosts)


def _mod_file_info_ok(file_info):
    """Valida filename/URL/tamanho publicados antes de qualquer download. Retorna (ok, motivo)."""
    if not isinstance(file_info, dict):
        return False, "arquivo sem metadados"
    name = file_info.get("filename")
    if not _safe_remote_filename(name):
        return False, "nome de arquivo remoto invalido: %r" % (name,)
    if not _modrinth_url_ok(file_info.get("url")):
        return False, "origem do arquivo nao permitida: %r" % (file_info.get("url"),)
    size = file_info.get("size")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0 or size > _MAX_REMOTE_JAR:
        return False, "tamanho publicado invalido: %r" % (size,)
    return True, ""


def _slug_ok(slug):
    return isinstance(slug, str) and bool(_SLUG_RE.match(slug))


def _mod_id_ok(mid):
    return isinstance(mid, str) and bool(_MOD_ID_RE.match(mid)) and ".." not in mid


def _zip_read_limited(zf, name, limit):
    """Le um membro do zip somente se o tamanho descompactado declarado couber no limite."""
    try:
        info = zf.getinfo(name)
        if info.file_size is not None and int(info.file_size) > limit:
            return None
        with zf.open(info) as fh:
            data = fh.read(limit + 1)
    except Exception:
        return None
    if data is None or len(data) > limit:
        return None
    return data


def _open_folder(path):
    """Abre a pasta no Explorer somente se o alvo resolvido estiver dentro de MC_DIR."""
    try:
        path = Path(path)
        base = Path(MC_DIR).resolve()
        target = path.resolve()
        try:
            ok = target.is_relative_to(base)
        except AttributeError:
            ok = target.parts[:len(base.parts)] == base.parts
        if not ok:
            return False
        if path.exists() and _is_symlink_or_reparse(path):
            return False
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(str(path))
        return True
    except Exception:
        return False


class SecurityBlockedError(RuntimeError):
    """Jar de mod bloqueado pela verificacao local de seguranca (achado HIGH)."""

    def __init__(self, label, summary="", findings=None):
        self.label = str(label or "mod.jar")
        self.summary = str(summary or "")
        self.findings = list(findings or [])
        super().__init__("bloqueado pela verificacao de seguranca: %s (%s)" % (self.label, self.summary))


_scan_missing_logged = [False]


def _scan_jar_or_raise(raw_or_path, filename, log, context_label):
    """Escaneia um jar local/baixado ANTES de gravar ou ativar."""
    label = str(context_label or filename or "mod.jar")
    if mcnx_scan is None:
        if not _scan_missing_logged[0]:
            _scan_missing_logged[0] = True
            log("Verificacao de seguranca local indisponivel (mcnx_scan nao carregou).")
        return {"ok": True, "risk": "low", "blocked": False, "findings": [], "summary": "scanner ausente"}
    try:
        if isinstance(raw_or_path, (bytes, bytearray)):
            res = mcnx_scan.scan_jar_bytes(bytes(raw_or_path), filename or "mod.jar")
        else:
            res = mcnx_scan.scan_jar_path(raw_or_path)
    except Exception as exc:
        log("Verificacao de seguranca: falha ao escanear %s (%s) — seguindo com a verificacao do Modrinth."
            % (label, type(exc).__name__))
        return {"ok": True, "risk": "low", "blocked": False, "findings": [], "summary": "erro no scanner"}
    risk = res.get("risk") or "low"
    summary = res.get("summary") or ""
    if res.get("blocked"):
        details = []
        for f in (res.get("findings") or [])[:6]:
            if f.get("severity") == "high":
                details.append("%s (%s)" % (f.get("code") or "?", str(f.get("detail") or "")[:160]))
        log("BLOQUEADO pela verificacao de seguranca: %s — %s" % (label, "; ".join(details) or summary))
        raise SecurityBlockedError(label, summary, res.get("findings"))
    if risk == "medium":
        log("AVISO DE SEGURANCA (%s): %s" % (label, summary))
    return res


# --------------------------------------------------------------------------- #
# Versoes do Minecraft
# --------------------------------------------------------------------------- #
def is_ready(item):
    """Perfil pronto para rodar (Fabric sem jar proprio herda o da versao pai)."""
    if item.get("ready"):
        return True
    parent = item.get("parent")
    if parent:
        return (MC_DIR / "versions" / parent / (parent + ".jar")).exists()
    return False


def _read_versions_cache():
    """IDs de releases do cache local do manifesto (sem rede). Lista vazia se ausente."""
    try:
        raw = json.loads(VERSIONS_CACHE_FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return []
        ids = raw.get("ids") or []
        return [x for x in ids if isinstance(x, str) and VERSION_RE.match(x) and len(x) <= _SAFE_VERSION_MAX]
    except Exception:
        return []


def _fetch_manifest_ids():
    """Busca as releases no manifesto oficial via mcnx.http (keep-alive + gzip + HTTPS estrito)."""
    if not _manifest_url_ok(MANIFEST_URL):
        return None
    try:
        data = mcnx.http(MANIFEST_URL, timeout=15, as_json=True, retries=2)
        if not isinstance(data, dict):
            return None
        ids = [v.get("id", "") for v in data.get("versions", [])
               if isinstance(v, dict) and v.get("type") == "release"
               and isinstance(v.get("id"), str) and VERSION_RE.match(v.get("id", ""))
               and len(v.get("id", "")) <= _SAFE_VERSION_MAX]
        if ids:
            try:
                _atomic_write_text(VERSIONS_CACHE_FILE, json.dumps({"ids": ids}))
            except Exception:
                pass
            return ids
    except Exception:
        pass
    return None


def build_entries(include_manifest=True, manifest_ids=None):
    """Retorna lista de dicts {base, launch_id, kind, installed}, mais nova primeiro."""
    found = {}

    def consider(base, launch_id, kind, installed, pref):
        if not VERSION_RE.match(base):
            return
        if mcnx.version_cmp(base, MIN_VERSION) < 0:
            return
        cur = found.get(base)
        if cur is None or pref > cur[0]:
            found[base] = (pref, {"base": base, "launch_id": launch_id,
                                  "kind": kind, "installed": installed})

    for item in mcnx.installed_versions():
        if not is_ready(item):
            continue
        iid = item["id"]
        if iid.startswith("fabric-loader-"):
            consider(iid.rsplit("-", 1)[-1], iid, "Fabric", True, 2)
        elif iid.startswith("iris-fabric-loader-"):
            consider(iid.rsplit("-", 1)[-1], iid, "Fabric+Iris", True, 1)
        elif iid.startswith("neoforge-"):
            nf_base = ""
            try:
                vjson = mcnx.load_version_json(MC_DIR, iid)
                nf_base = str(vjson.get("inheritsFrom") or "")
            except Exception:
                nf_base = ""
            if nf_base:
                consider(nf_base, iid, "NeoForge", True, 2)
        else:
            consider(iid, iid, "vanilla", True, 0)

    if manifest_ids is None and include_manifest:
        manifest_ids = _fetch_manifest_ids()
        if not manifest_ids:
            manifest_ids = _read_versions_cache()
    for vid in (manifest_ids or []):
        if vid and vid not in found:
            consider(vid, vid, "vanilla", False, -1)

    entries = [e for _, e in found.values()]
    entries.sort(key=functools.cmp_to_key(lambda a, b: mcnx.version_cmp(a["base"], b["base"])), reverse=True)
    return entries


# --------------------------------------------------------------------------- #
# Mods por versao (Mods Ver/<versao>/)
# --------------------------------------------------------------------------- #
def _sanitize_state(data):
    """Descarta entradas inseguras do estado, preservando as demais chaves."""
    if not isinstance(data, dict):
        return {}
    out = dict(data)
    cur = data.get("current")
    out["current"] = cur if (isinstance(cur, str) and _is_safe_version(cur)) else ""
    act = data.get("activated")
    if isinstance(act, (list, tuple)):
        out["activated"] = sorted({n for n in act if isinstance(n, str) and _is_safe_jar_name(n)})
    else:
        out["activated"] = []
    sig = data.get("activated_sig")
    clean_sig = {}
    if isinstance(sig, dict):
        for k, v in sig.items():
            if isinstance(k, str) and _is_safe_jar_name(k) and isinstance(v, (list, tuple)) and len(v) == 2:
                try:
                    clean_sig[k] = [int(v[0]), int(v[1])]
                except Exception:
                    pass
    out["activated_sig"] = clean_sig
    man = data.get("manual_mods")
    clean_man = {}
    if isinstance(man, dict):
        for base, names in man.items():
            if not (isinstance(base, str) and _is_safe_version(base)):
                continue
            if isinstance(names, (list, tuple)):
                clean_man[base] = sorted({n for n in names if isinstance(n, str) and _is_safe_jar_name(n)})
    out["manual_mods"] = clean_man
    return out


def load_state():
    try:
        with _state_lock:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return _sanitize_state(data)
    except Exception:
        return {}


def save_state(state):
    with _state_lock:
        HOME.mkdir(parents=True, exist_ok=True)
        clean = _sanitize_state(state) if isinstance(state, dict) else {}
        _atomic_write_text(STATE_FILE, json.dumps(clean, indent=2))


def archive_jars(version):
    if not _is_safe_version(version):
        return {}
    folder = ARCHIVE_ROOT / version
    if not _is_within(folder, ARCHIVE_ROOT):
        return {}
    if (ARCHIVE_ROOT.exists() and _is_symlink_or_reparse(ARCHIVE_ROOT)) or (folder.exists() and _is_symlink_or_reparse(folder)):
        return {}
    if not folder.is_dir():
        return {}
    out = {}
    try:
        for p in folder.glob("*.jar"):
            if _is_safe_jar_name(p.name) and p.is_file() and not p.is_symlink():
                out[p.name] = p
    except OSError:
        pass
    return out


def root_jars():
    if not MODS_ROOT.is_dir():
        return {}
    out = {}
    try:
        for p in MODS_ROOT.glob("*.jar"):
            if _is_safe_jar_name(p.name) and p.is_file() and not p.is_symlink():
                out[p.name] = p
    except OSError:
        pass
    return out


def detect_root_version(installed_bases):
    """Chuta a versao dos mods da raiz votando pelos numeros nos nomes dos jars."""
    patterns = [
        re.compile(r"mc(\d+\.\d+(?:\.\d+)?)"),
        re.compile(r"\+v?(\d+\.\d+(?:\.\d+)?)"),
        re.compile(r"-(\d+\.\d+(?:\.\d+)?)(?:-|\.jar$)"),
    ]
    votes = Counter()
    for name in root_jars():
        picked = None
        for pat in patterns:
            for m in pat.finditer(name):
                if m.group(1) in installed_bases:
                    picked = m.group(1)
                    break
            if picked:
                break
        if picked:
            votes[picked] += 1
    if not votes:
        return None
    return votes.most_common(1)[0][0]


def _copy(src, dst):
    shutil.copy2(str(src), str(dst))


def prepare_mods(version, log, installed_bases, only_files=None):
    """Move — nao copia — os mods entre a raiz e Mods Ver/<versao>/."""
    if not _is_safe_version(version):
        raise ValueError("versao invalida para preparar mods: %r" % (version,))
    mods_base = MODS_ROOT.resolve()
    arch_base = ARCHIVE_ROOT.resolve()
    archive = ARCHIVE_ROOT / version
    if not _is_within(archive, ARCHIVE_ROOT) or (ARCHIVE_ROOT.exists() and _is_symlink_or_reparse(ARCHIVE_ROOT)):
        raise ValueError("pasta de arquivo fora de Mods Ver")
    if MODS_ROOT.exists() and _is_symlink_or_reparse(MODS_ROOT):
        raise ValueError("pasta mods e um link/reparse point")
    MODS_ROOT.mkdir(parents=True, exist_ok=True)
    archive.mkdir(parents=True, exist_ok=True)
    arch = archive_jars(version)
    roots = root_jars()
    state = load_state()
    current = state.get("current") or ""
    if current and not _is_safe_version(current):
        current = ""
    if state.get("current_loader") == "neoforge" and roots:
        nf_stash = (ARCHIVE_ROOT / current / "_neoforge") if current else None
        if nf_stash and _is_within(nf_stash, ARCHIVE_ROOT):
            nf_stash.mkdir(parents=True, exist_ok=True)
            for _jn, _jp in roots.items():
                try:
                    if not (nf_stash / _jn).exists():
                        _copy(_jp, nf_stash / _jn)
                except OSError:
                    pass
        for _jp in roots.values():
            try:
                _jp.unlink()
            except OSError:
                pass
        roots = {}
        state["current_loader"] = "fabric"

    activation = {}
    if only_files:
        for p in only_files:
            p = Path(p)
            if not _is_safe_jar_name(p.name) or _is_symlink_or_reparse(p):
                continue
            if not (_is_within(p, mods_base) or _is_within(p, arch_base)):
                continue
            if p.is_file():
                activation[p.name] = p

    if not arch and not activation:
        raiz_version = detect_root_version(installed_bases)
        if version == raiz_version and roots:
            sig = {n: [p.stat().st_size, p.stat().st_mtime_ns] for n, p in roots.items()}
            state.update({"current": version, "activated": sorted(roots), "activated_sig": sig})
            save_state(state)
            log("Mods atuais registrados como conjunto da %s (seguem na raiz, sem copia)." % version)
            return
        activation = {}
    elif not activation:
        activation = dict(arch)

    desired_sig = {}
    for _name, _path in activation.items():
        try:
            _st = _path.stat()
            desired_sig[_name] = [_st.st_size, _st.st_mtime_ns]
        except OSError:
            pass

    already_active = (
        current == version
        and state.get("current_loader", "fabric") != "neoforge"
        and state.get("activated") == sorted(activation)
        and state.get("activated_sig") == desired_sig
        and len(desired_sig) == len(activation)
        and len(desired_sig) > 0
        and all(
            (MODS_ROOT / _n).is_file()
            and (MODS_ROOT / _n).stat().st_size == _sig[0]
            and (MODS_ROOT / _n).stat().st_mtime_ns == _sig[1]
            for _n, _sig in desired_sig.items())
    )
    if already_active:
        log("Mods %s ja ativados - nada para mover." % version)
        return

    for _an in list(activation.keys()):
        _ap = activation.get(_an)
        try:
            _scan_jar_or_raise(_ap, _an, log, "ativacao %s" % _an)
        except SecurityBlockedError:
            activation.pop(_an, None)
            log("  %s: NAO ativado (bloqueado pela verificacao de seguranca)." % _an)

    # 1) recolher: move os jars da versao anterior da raiz para o arquivo dela
    if current and current != version:
        dest_arch = ARCHIVE_ROOT / current
        dest_arch.mkdir(parents=True, exist_ok=True)
        recolher = set(state.get("activated", []))
        recolher.update(n for n in roots if (dest_arch / n).is_file())
        act_ids = {_mod_id_from_path(p) for p in activation.values()} - {None}
        for n, p in roots.items():
            if n not in activation and _mod_id_from_path(p) in act_ids:
                recolher.add(n)
        recolher -= set(activation)
        moved_back = 0
        for name in sorted(recolher):
            if not _is_safe_jar_name(name):
                continue
            src = MODS_ROOT / name
            dst = dest_arch / name
            if not _is_within(src, mods_base) or not _is_within(dst, arch_base):
                continue
            if not src.is_file() or src.is_symlink():
                continue
            if dst.exists():
                if _is_symlink_or_reparse(dst) or not _is_within(dst, arch_base):
                    continue
                try:
                    src.unlink()
                    moved_back += 1
                except OSError:
                    pass
                continue
            try:
                shutil.move(str(src), str(dst))
                moved_back += 1
            except Exception:
                try:
                    _copy(src, dst)
                    src.unlink()
                    moved_back += 1
                except Exception:
                    pass
        if moved_back:
            log("Mods da %s recolhidos para Mods Ver/%s/ (%d movidos da raiz)." % (current, current, moved_back))
        roots = root_jars()
    elif current == version:
        act_ids = {_mod_id_from_path(p) for p in activation.values()} - {None}
        for name, path in list(roots.items()):
            if not _is_safe_jar_name(name) or _is_symlink_or_reparse(path):
                continue
            if name not in activation and _mod_id_from_path(path) in act_ids:
                try:
                    path.unlink()
                    log("Duplicado antigo removido da raiz: %s" % name)
                except OSError:
                    pass
        roots = root_jars()

    if not activation:
        log("Aviso: Mods Ver/%s/ esta vazia — abrindo sem o conjunto dela." % version)
        state.update({"current": version, "activated": [], "activated_sig": {}})
        save_state(state)
        return

    # 2) ativar: move as fontes para a raiz (sem duplicar)
    moved = 0
    already = 0
    for name, src in activation.items():
        if not _is_safe_jar_name(name):
            continue
        src = Path(src)
        dst = MODS_ROOT / name
        if not _is_within(dst, mods_base):
            continue
        try:
            if src.resolve() == dst.resolve():
                already += 1
                continue
        except Exception:
            pass
        if dst.exists():
            if _is_symlink_or_reparse(dst):
                continue
            try:
                dst.unlink()
            except OSError:
                pass
        try:
            shutil.move(str(src), str(dst))
        except Exception:
            _copy(src, dst)
            try:
                if src.resolve() != dst.resolve():
                    src.unlink()
            except Exception:
                pass
        moved += 1

    extras = sorted(set(arch) - set(activation))
    if extras:
        log("Arquivados mas NAO ativados (fora do conjunto verificado): %s" % ", ".join(extras))
    log("Mods %s ativados: %d movidos para mods/ (%d ja estavam na raiz)." % (version, moved, already))
    state.update({"current": version, "current_loader": "fabric", "activated": sorted(activation), "activated_sig": desired_sig})
    save_state(state)


# --------------------------------------------------------------------------- #
# Instalacao sob demanda, cache Modrinth, resolucao de conflitos e launch
# --------------------------------------------------------------------------- #
def find_fabric_profile(version):
    for item in mcnx.installed_versions():
        iid = item["id"]
        if iid.startswith("fabric-loader-") and iid.rsplit("-", 1)[-1] == version and is_ready(item):
            return iid
    return None


def ensure_vanilla_json(version, log):
    if not _is_safe_version(version):
        raise RuntimeError("Versao invalida: %r" % (version,))
    folder = MC_DIR / "versions" / version
    path = folder / (version + ".json")
    if not _is_within(path, MC_DIR / "versions"):
        raise RuntimeError("Caminho de versao invalido")
    if path.exists():
        return True
    if not _manifest_url_ok(MANIFEST_URL):
        raise RuntimeError("URL do manifesto oficial nao permitida")
    folder.mkdir(parents=True, exist_ok=True)
    data = mcnx.http(MANIFEST_URL, timeout=30)
    url = None
    if isinstance(data, dict):
        for v in data.get("versions", []):
            if isinstance(v, dict) and v.get("id") == version:
                url = v.get("url")
                break
    if not url:
        raise RuntimeError("Versao %s nao encontrada no manifesto oficial" % version)
    if not _manifest_url_ok(url):
        raise RuntimeError("URL da versao %s nao permitida (fora da allowlist oficial)" % version)
    vdata = mcnx.http(url, timeout=60)
    _atomic_write_text(path, json.dumps(vdata, indent=2))
    log("JSON da versao %s baixado do manifesto oficial." % version)
    return True


def mods_set_slugs(log):
    slugs = []
    manifest_path = HOME / "mods-manifest.json"
    legacy_rm = getattr(mcnx_mods, "LEGACY_REMOVED_CURATED", frozenset()) if mcnx_mods else frozenset()
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            # Migracao unica v1.1.0: remove os mods extras da lista padrao antiga
            if legacy_rm and not data.get("_mcnx_lean_v110"):
                removed = [k for k in list(data.keys()) if k in legacy_rm]
                for rk in removed:
                    data.pop(rk, None)
                data["_mcnx_lean_v110"] = True
                try:
                    _atomic_write_text(manifest_path, json.dumps(data, indent=2, ensure_ascii=False))
                    if removed:
                        log("Conjunto de otimizacao enxugado (removidos do padrao: %s)." % ", ".join(sorted(removed)))
                except Exception:
                    pass
            for k in data.keys():
                if not isinstance(k, str) or k.startswith("shader:") or k.startswith("_"):
                    continue
                if _slug_ok(k):
                    if k not in slugs:
                        slugs.append(k)
                else:
                    log("Manifesto de mods: slug ignorado (invalido): %r" % (k,))
    except Exception:
        slugs = []
    if not slugs:
        curated = mcnx_mods.CURATED if mcnx_mods else []
        slugs = [slug for slug, _ in curated if _slug_ok(slug)] or ["fabric-api"]
        log("Manifesto de mods nao encontrado; usando conjunto padrao (%d mods)." % len(slugs))
    if "fabric-api" not in slugs:
        slugs.insert(0, "fabric-api")
    return slugs


MODS_VERIFY_STAMP_FILE = HOME / "mods-verify-stamp.json"
MODS_VERIFY_TTL = 6 * 3600


def _jar_sig_map(jars):
    out = {}
    for name, p in sorted(jars.items()):
        try:
            st = Path(p).stat()
            out[name] = [int(st.st_size), int(st.st_mtime_ns)]
        except OSError:
            pass
    return out


def _mods_stamp_context(version, slugs, allow_pre, fabric_id):
    state = load_state()
    return {
        "version": version,
        "fabric_id": fabric_id or "",
        "slugs": list(slugs or []),
        "allow_pre": bool(allow_pre),
        "current": state.get("current") or "",
        "activated": sorted(state.get("activated") or []),
        "manual": sorted((state.get("manual_mods") or {}).get(version, []) or []),
        "root": _jar_sig_map(root_jars()),
        "archive": _jar_sig_map(archive_jars(version)),
    }


def mods_verify_stamp_valid(version, slugs, allow_pre, fabric_id):
    """True se os mods ativos desta versao foram conferidos ha pouco e nada mudou localmente.

    shortcut: confia em tamanho+mtime_ns dos jars inalterados por ate 6h (sem re-SHA-512/scan);
    upgrade se o modelo de seguranca exigir re-hash a cada abertura.
    """
    try:
        if not MODS_VERIFY_STAMP_FILE.is_file():
            return False
        data = json.loads(MODS_VERIFY_STAMP_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return False
        ts = float(data.get("ts") or 0)
        now = time.time()
        if ts <= 0 or (now - ts) > MODS_VERIFY_TTL or ts > now + 300:
            return False
        ctx = _mods_stamp_context(version, slugs, allow_pre, fabric_id)
        if not ctx["root"]:
            return False
        return data.get("ctx") == ctx
    except Exception:
        return False


def save_mods_verify_stamp(version, slugs, allow_pre, fabric_id):
    try:
        ctx = _mods_stamp_context(version, slugs, allow_pre, fabric_id)
        if not ctx["root"]:
            return False
        _atomic_write_text(MODS_VERIFY_STAMP_FILE, json.dumps({"ts": time.time(), "ctx": ctx}))
        return True
    except Exception:
        return False


def _sha512_cached(path):
    """SHA-512 sempre recalculado do arquivo (nao confia em digest persistido)."""
    h = hashlib.sha512()
    with open(Path(path), "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ensure_meta_disk_loaded():
    global _meta_cache, _meta_disk_loaded
    if _meta_disk_loaded:
        return
    _meta_disk_loaded = True
    try:
        if MODRINTH_DISK_CACHE_FILE.is_file():
            raw = json.loads(MODRINTH_DISK_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                now = time.time()
                kept = {}
                for k, v in raw.items():
                    if isinstance(k, str) and isinstance(v, dict) and (now - float(v.get("ts") or 0)) < 21600:
                        kept[k] = v
                if not isinstance(_meta_cache, dict):
                    _meta_cache = {}
                for k, v in kept.items():
                    _meta_cache.setdefault(k, v)
    except Exception:
        pass


def _save_meta_disk_cache():
    try:
        with _meta_cache_lock:
            now = time.time()
            out = {}
            for k, v in list((_meta_cache or {}).items()):
                if not isinstance(k, str) or not k.startswith("/project/"):
                    continue
                if isinstance(v, dict) and (now - float(v.get("ts") or 0)) < 21600:
                    out[k] = v
                if len(out) >= 256:
                    break
        _atomic_write_text(MODRINTH_DISK_CACHE_FILE, json.dumps(out))
    except Exception:
        pass


def _modrinth_cached(path, ttl=21600):
    """Cache em memoria + disco (TTL 6h) para metadados do Modrinth (SHA-512 sempre verificado no jar)."""
    global _meta_cache, _meta_disk_dirty
    now = time.time()
    eff_ttl = max(int(ttl or 600), 21600) if str(path).startswith("/project/") else int(ttl or 600)
    with _meta_cache_lock:
        _ensure_meta_disk_loaded()
        if not isinstance(_meta_cache, dict):
            _meta_cache = {}
        entry = _meta_cache.get(path)
        if isinstance(entry, dict):
            try:
                fresh = now - float(entry.get("ts") or 0) < eff_ttl
            except Exception:
                fresh = False
            if fresh:
                return entry.get("data")
    data = mcnx_mods.api(path)
    should_flush = False
    with _meta_cache_lock:
        if len(_meta_cache) >= 512:
            _meta_cache.clear()
        _meta_cache[path] = {"ts": now, "data": data}
        if str(path).startswith("/project/") and (now - _meta_disk_dirty) >= 1.5:
            _meta_disk_dirty = now
            should_flush = True
    if should_flush:
        threading.Thread(target=_save_meta_disk_cache, daemon=True).start()
    return data


def _allow_pre_value(allow_pre=None):
    if allow_pre is not None:
        return bool(allow_pre)
    try:
        return bool(load_settings().get("allow_pre"))
    except Exception:
        return False


def _version_query_path(slug, game_version):
    return "".join(["/project/%s/version?" % urllib.parse.quote(slug, safe=""),
                    "game_versions=%s&" % urllib.parse.quote(json.dumps([game_version]), safe=""),
                    "loaders=%s" % urllib.parse.quote(json.dumps(["fabric"]), safe="")])


def _get_verified_project(slug):
    if not _slug_ok(slug):
        raise ValueError("slug invalido: %r" % (slug,))
    project = _modrinth_cached("/project/" + urllib.parse.quote(slug, safe=""), ttl=600)
    mcnx_mods.verify_project(project, slug)
    return project


def pick_most_downloaded(slug, game_version, allow_pre=None):
    """Versao compativel (game version + Fabric) com MAIOR numero de downloads."""
    if not _slug_ok(slug):
        raise ValueError("slug invalido: %r" % (slug,))
    versions = _modrinth_cached(_version_query_path(slug, game_version), ttl=600)
    if not versions:
        return None, None
    project = _get_verified_project(slug)
    for kind in (("release", "beta", "alpha") if _allow_pre_value(allow_pre) else ("release",)):
        bucket = [v for v in versions if isinstance(v, dict) and v.get("version_type") == kind]
        if bucket:
            chosen = max(bucket, key=lambda v: (v.get("downloads") or 0, v.get("date_published") or ""))
            return chosen, project
    return None, project


def _meta_from_bytes(raw):
    """Le fabric.mod.json de um zip em memoria (limite 2 MB); {} se invalido/grande."""
    try:
        if raw is None or len(raw) > _NESTED_JAR_LIMIT:
            return {}
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            data = _zip_read_limited(zf, "fabric.mod.json", _META_JSON_LIMIT)
            if data is None:
                return {}
            meta = json.loads(data.decode("utf-8", "replace"))
            return meta if isinstance(meta, dict) else {}
    except Exception:
        return {}


def _mod_id_from_bytes(raw):
    mid = _meta_from_bytes(raw).get("id")
    return mid if _mod_id_ok(mid) else None


def _mod_id_from_path(path):
    mid = _jar_meta(path).get("id")
    return mid if _mod_id_ok(mid) else None


def _jar_meta(path):
    """Meta do fabric.mod.json (leitura limitada a 2 MB; cache com lock e teto)."""
    p = Path(path)
    try:
        st = p.stat()
        key = (str(p), st.st_size, st.st_mtime_ns)
    except OSError:
        return {}
    with _jar_meta_lock:
        hit = _jar_meta_cache.get(key)
    if hit is not None:
        return hit
    meta = {}
    try:
        if zipfile.is_zipfile(str(p)):
            with zipfile.ZipFile(str(p)) as zf:
                data = _zip_read_limited(zf, "fabric.mod.json", _META_JSON_LIMIT)
                if data is not None:
                    parsed = json.loads(data.decode("utf-8", "replace"))
                    if isinstance(parsed, dict):
                        meta = parsed
    except Exception:
        meta = {}
    with _jar_meta_lock:
        if len(_jar_meta_cache) >= _JAR_META_CACHE_MAX:
            _jar_meta_cache.clear()
        _jar_meta_cache[key] = meta
    return meta


def _java_major_for_version(version):
    try:
        data = json.loads((MC_DIR / "versions" / version / (version + ".json")).read_text(encoding="utf-8"))
        major = (data.get("javaVersion") or {}).get("majorVersion")
        return int(major) if major else None
    except Exception:
        return None


def check_root_before_launch(version, log):
    """Conflitos + Java incompativel nos jars que a raiz vai carregar."""
    problems = []
    if mcnx_mods is None:
        return problems
    target = _java_major_for_version(version)
    try:
        conflicts = _find_conflicts(list(root_jars().values()), target)
    except Exception as exc:
        log("Aviso: nao deu para checar conflitos (%s)" % exc)
        return problems
    for c in conflicts:
        item = _describe_conflict(c, target)
        problems.append(item)
        log(("JAVA INCOMPATIVEL: " if c["kind"] == "java" else "CONFLITO: ") + item)
    return problems


def _java_satisfies(target_major, spec):
    """Compara o inteiro do Java (21, 22...) com specs tipo '>=21' ou '>=22 <25'."""
    spec = (spec or "*").strip()
    if spec in ("*", ""):
        return True
    for part in re.split(r"[,\s]+", spec):
        m = re.match(r"^(>=|<=|>|<|=)?\s*v?(\d+)", part.strip())
        if not m:
            continue
        op = m.group(1) or "="
        num = int(m.group(2))
        if op == ">=" and not target_major >= num:
            return False
        if op == "<=" and not target_major <= num:
            return False
        if op == ">" and not target_major > num:
            return False
        if op == "<" and not target_major < num:
            return False
        if op == "=" and not target_major == num:
            return False
    return True


def _list_modrinth_versions(slug, game_version, allow_pre=None):
    if not _slug_ok(slug):
        raise ValueError("slug invalido: %r" % (slug,))
    versions = _modrinth_cached(_version_query_path(slug, game_version), ttl=600) or []
    ordered = []
    for kind in (("release", "beta", "alpha") if _allow_pre_value(allow_pre) else ("release",)):
        bucket = [v for v in versions if isinstance(v, dict) and v.get("version_type") == kind]
        bucket.sort(key=lambda v: (v.get("downloads") or 0, v.get("date_published") or ""), reverse=True)
        ordered.extend(bucket)
    return ordered


def _fetch_trial(slug, version_obj, log, project=None, local_dirs=None):
    if not _slug_ok(slug):
        raise ValueError("slug invalido: %r" % (slug,))
    if project is None:
        project = _get_verified_project(slug)
    file_info = mcnx_mods.primary_file(version_obj)
    if not file_info:
        raise RuntimeError("sem arquivo baixavel")
    ok, why = _mod_file_info_ok(file_info)
    if not ok:
        raise RuntimeError("arquivo remoto recusado (%s)" % why)
    filename = file_info["filename"]
    raw = None
    expected = (file_info.get("hashes") or {}).get("sha512")
    if expected and _is_safe_jar_name(filename):
        for d in local_dirs or ():
            try:
                cand = Path(d) / filename
                if (cand.is_file() and not cand.is_symlink() and not _is_symlink_or_reparse(cand)
                        and _sha512_cached(cand) == expected):
                    raw = cand.read_bytes()
                    log("  %s: %s reaproveitado do cache local (%s)" % (slug, filename, Path(d).name))
                    break
            except Exception:
                continue
    if raw is None:
        raw = mcnx.http(file_info["url"], headers=mcnx_mods.UA, as_json=False, timeout=300)
    digest = mcnx_mods.verify_file(file_info, raw)
    try:
        _scan_jar_or_raise(raw, filename, log, "trial %s %s" % (slug, version_obj.get("version_number") or "?"))
    except SecurityBlockedError as exc:
        raise RuntimeError("bloqueado pela verificacao de seguranca (%s)" % exc.summary)
    meta = _meta_from_bytes(raw)
    if not _mod_id_ok(meta.get("id")):
        raise RuntimeError("jar sem fabric.mod.json valido")
    vid = re.sub(r"[^A-Za-z0-9_.-]", "_", str(version_obj.get("id") or "v"))[:64] or "v"
    trial_dir = HOME / "trial-downloads" / ("%s-%s" % (slug, vid))
    trial_dir.mkdir(parents=True, exist_ok=True)
    tmp = trial_dir / filename
    _atomic_write_bytes(tmp, raw)
    return tmp, meta, digest


def _install_trial(tmp_path, dest_dir, slug, log):
    dest_dir = Path(dest_dir)
    if not _is_within(dest_dir, ARCHIVE_ROOT):
        raise ValueError("destino de trial fora de Mods Ver")
    name = Path(tmp_path).name
    if not _is_safe_jar_name(name):
        raise ValueError("nome de jar invalido: %r" % (name,))
    dest_dir.mkdir(parents=True, exist_ok=True)
    new_id = _mod_id_from_path(tmp_path)
    dest = dest_dir / name
    if not _is_within(dest, dest_dir):
        raise ValueError("destino invalido")
    if new_id:
        for old in dest_dir.glob("*.jar"):
            if old.name != dest.name and not old.is_symlink() and _mod_id_from_path(old) == new_id:
                try:
                    old.unlink()
                except OSError:
                    continue
                log("  %s: jar antigo do mesmo mod substituido (%s)" % (slug, old.name))
    shutil.move(str(tmp_path), str(dest))
    return dest


def _candidate_entries(paths):
    """Ids/dependencias dos jars (inclui jars aninhados). Memoizado por (path, size, mtime)."""
    key_parts = []
    for _p in paths:
        try:
            _st = Path(_p).stat()
            key_parts.append((str(Path(_p)), _st.st_size, _st.st_mtime_ns))
        except OSError:
            key_parts.append((str(Path(_p)), None, None))
    key = tuple(key_parts)
    with _candidate_cache_lock:
        cached = _candidate_cache.get(key)
    if cached is not None:
        return cached
    result = _candidate_entries_uncached(paths)
    with _candidate_cache_lock:
        if len(_candidate_cache) >= _CANDIDATE_CACHE_MAX:
            _candidate_cache.clear()
        _candidate_cache[key] = result
    return result


def _candidate_entries_uncached(paths):
    entries = {}

    def _add(meta, p):
        if not isinstance(meta, dict):
            return
        mid = meta.get("id")
        if not _mod_id_ok(mid):
            return
        entry = {"id": str(mid).lower(),
                 "name": meta.get("name") or mid,
                 "version": meta.get("version") or "", "file": p,
                 "breaks": mcnx_mods._normalize_deps(meta.get("breaks")) if mcnx_mods else [],
                 "depends": mcnx_mods._normalize_deps(meta.get("depends")) if mcnx_mods else []}
        provides = meta.get("provides") or []
        if not isinstance(provides, list):
            provides = []
        for mid2 in list(provides) + [mid]:
            if isinstance(mid2, str) and mid2:
                entries.setdefault(mid2.lower(), entry)

    for p in paths:
        p = Path(p)
        meta = _jar_meta(p)
        _add(meta, p)
        jars_ref = meta.get("jars") if isinstance(meta, dict) else None
        if not isinstance(jars_ref, list) or not jars_ref:
            continue
        try:
            with zipfile.ZipFile(str(p)) as zf:
                for jar_ref in jars_ref:
                    nested_path = (jar_ref.get("file") or jar_ref.get("path")) if isinstance(jar_ref, dict) else None
                    if not isinstance(nested_path, str) or not nested_path:
                        continue
                    try:
                        raw = _zip_read_limited(zf, nested_path, _NESTED_JAR_LIMIT)
                        if raw is None:
                            continue
                        _add(_meta_from_bytes(raw), p)
                    except Exception:
                        continue
        except Exception:
            pass
    return entries


def _find_conflicts(paths, target_java):
    entries = _candidate_entries(paths)
    ignored = getattr(mcnx_mods, "IGNORED_DEPENDS",
                      {"fabricloader", "minecraft", "java", "fabric", "mixinextras"}) if mcnx_mods else set()
    out = []
    seen = set()

    def add(kind, a, b, spec):
        key = (kind, str(a["file"]), b["id"] if b else "", spec)
        if key in seen:
            return
        seen.add(key)
        out.append({"kind": kind, "a_id": a["id"], "a_name": a["name"], "a_version": a["version"],
                    "a_file": a["file"], "b_id": b["id"] if b else "",
                    "b_name": b["name"] if b else "", "b_version": b["version"] if b else "",
                    "b_file": b["file"] if b else None, "spec": spec})

    for a_id, a in list(entries.items()):
        for dep in a["breaks"]:
            b_id = (dep.get("id") or "").lower()
            spec = dep.get("versions") or ""
            if not spec or b_id not in entries:
                continue
            b = entries[b_id]
            if mcnx_mods._version_satisfies(b["version"], spec):
                add("breaks", a, b, spec)
        for dep in a["depends"]:
            b_id = (dep.get("id") or "").lower()
            spec = dep.get("versions") or "*"
            if b_id == "java":
                if target_java and spec != "*" and not _java_satisfies(target_java, spec):
                    key = ("java", str(a["file"]), spec)
                    if key not in seen:
                        seen.add(key)
                        out.append({"kind": "java", "a_id": a["id"], "a_name": a["name"],
                                    "a_version": a["version"], "a_file": a["file"], "b_id": "java",
                                    "b_name": "Java", "b_version": str(target_java), "b_file": None,
                                    "spec": spec})
                continue
            if b_id in ignored or b_id.startswith("fabric-"):
                continue
            if b_id not in entries:
                key = ("missing", str(a["file"]), b_id, spec)
                if key not in seen:
                    seen.add(key)
                    out.append({"kind": "missing", "a_id": a["id"], "a_name": a["name"],
                                "a_version": a["version"], "a_file": a["file"], "b_id": b_id,
                                "b_name": b_id.upper(), "b_version": "(ausente)", "b_file": None,
                                "spec": spec})
            elif not mcnx_mods._version_satisfies(entries[b_id]["version"], spec):
                add("depends", a, entries[b_id], spec)
    return out


def _describe_conflict(c, target_java):
    if c["kind"] == "depends":
        return "%s %s exige %s %s (atual %s)" % (c["a_name"], c["a_version"], c["b_name"], c["spec"], c["b_version"])
    if c["kind"] == "breaks":
        return "%s %s conflita com %s %s (faixa quebrada: %s)" % (c["a_name"], c["a_version"], c["b_name"], c["b_version"], c["spec"])
    if c["kind"] == "missing":
        return "%s %s exige %s %s (ausente)" % (c["a_name"], c["a_version"], c["b_name"], c["spec"])
    return "%s %s exige Java %s (jogo usa Java %s)" % (c["a_name"], c["a_version"], c["spec"], target_java)


def _conflicts_involving(conflicts, mod_ids):
    ids = {str(x).lower() for x in mod_ids if x}
    return [c for c in conflicts if c["a_id"] in ids or c["b_id"] in ids]


def repair_root_mod_conflicts(version, log):
    """Move para Mods Ver/<version>/_conflitos/ os jars da raiz que ainda conflitam (nunca apaga).

    Usado quando a resolucao automatica pelo Modrinth nao consegue deixar o conjunto
    compativel: o launcher (inclusive o modo segundo plano do atalho) conserta a versao
    antes de abrir o jogo, preservando os jars movidos em backup.
    """
    if not _is_safe_version(version):
        return False
    target = _java_major_for_version(version)
    backup_dir = ARCHIVE_ROOT / version / "_conflitos"
    moved_any = False
    try:
        if ARCHIVE_ROOT.exists() and _is_symlink_or_reparse(ARCHIVE_ROOT):
            return False
    except Exception:
        return False
    for _ in range(12):
        roots = root_jars()
        try:
            conflicts = _find_conflicts(list(roots.values()), target)
        except Exception as exc:
            log("Aviso: nao foi possivel checar conflitos para reparo (%s)" % exc)
            break
        if not conflicts:
            break
        c = conflicts[0]
        # Remove o jar que quebra menos mods (menos dependentes na raiz): preserva o resto.
        cost = {}
        try:
            entries = _candidate_entries(list(roots.values()))
            ids_by_file = {}
            for mid, ent in entries.items():
                ids_by_file.setdefault(Path(ent["file"]).name, set()).add(mid)
            dependents = {}
            seen_pairs = set()
            for mid, ent in entries.items():
                fname = Path(ent["file"]).name
                if (fname, mid) in seen_pairs:
                    continue
                seen_pairs.add((fname, mid))
                for dep in ent["depends"]:
                    did = (dep.get("id") or "").lower()
                    if did:
                        dependents.setdefault(did, set()).add(fname)
            for name in roots:
                users = set()
                for mid in ids_by_file.get(name, ()):
                    users |= dependents.get(mid, set())
                users.discard(name)
                cost[name] = len(users)
        except Exception:
            cost = {}
        candidates = []
        for f in (c.get("a_file"), c.get("b_file")):
            if not f:
                continue
            p = Path(f)
            try:
                if p.parent.resolve() == MODS_ROOT.resolve() and p.name in roots:
                    candidates.append(p)
            except Exception:
                continue
        chosen = min(candidates, key=lambda p: cost.get(p.name, 0)) if candidates else None
        if chosen is None:
            break
        try:
            if not _is_within(backup_dir, ARCHIVE_ROOT):
                break
            backup_dir.mkdir(parents=True, exist_ok=True)
            if _is_symlink_or_reparse(backup_dir):
                break
            dst = backup_dir / chosen.name
            if dst.exists():
                dst = backup_dir / ("%s.%d" % (chosen.name, int(time.time())))
            if not _is_within(dst, backup_dir):
                break
            shutil.move(str(chosen), str(dst))
            moved_any = True
            log("Mod em conflito movido para backup (%s): %s" % (_describe_conflict(c, target), chosen.name))
        except Exception as exc:
            log("Falha ao mover mod em conflito %s: %s" % (chosen.name, exc))
            break
    if moved_any:
        try:
            st = load_state()
            if st.get("current") == version:
                remaining = set(root_jars().keys())
                st["activated"] = [n for n in (st.get("activated") or []) if n in remaining]
                st["activated_sig"] = {n: v for n, v in (st.get("activated_sig") or {}).items() if n in remaining}
                save_state(st)
        except Exception:
            pass
    return moved_any


def resolve_conflicts(paths_by_slug, desired_slugs, game_version, archive_dir, log, allow_pre=None):
    """Tenta deixar o conjunto compativel trocando/baixando builds verificadas no Modrinth."""
    if mcnx_mods is None:
        return paths_by_slug, False
    target_java = _java_major_for_version(game_version)
    archive_dir = Path(archive_dir)
    if not _is_within(archive_dir, ARCHIVE_ROOT):
        raise ValueError("pasta de conflitos fora de Mods Ver")
    tried = set()

    def slug_for(mid):
        mid = (mid or "").lower()
        for slug, p in paths_by_slug.items():
            if mid in _candidate_entries([p]):
                return slug
        return None

    def try_candidates(slug, old_path, predicate=None, require_ids=None, max_trials=6):
        if not slug:
            return None
        try:
            project = _get_verified_project(slug)
        except Exception as exc:
            log("  %s: projeto nao verificado (%s) - pulando" % (slug, exc))
            return None
        try:
            versions = _list_modrinth_versions(slug, game_version, allow_pre=allow_pre)
        except Exception as exc:
            log("  %s: erro ao listar versoes (%s)" % (slug, exc))
            return None
        trials = 0
        for vobj in versions:
            if trials >= max_trials:
                break
            vid = vobj.get("id")
            if (slug, vid) in tried:
                continue
            if predicate is not None and not predicate(vobj):
                continue
            tried.add((slug, vid))
            trials += 1
            try:
                tmp, meta, _digest = _fetch_trial(slug, vobj, log, project=project,
                                                  local_dirs=(archive_dir, MODS_ROOT))
            except Exception as exc:
                log("  tentativa %s %s: falhou (%s)" % (slug, vobj.get("version_number"), exc))
                continue
            cand_ids = set(_candidate_entries([tmp]).keys())
            trial_paths = [Path(p) for p in paths_by_slug.values()
                           if old_path is None or Path(p) != Path(old_path)] + [Path(tmp)]
            ok = not _conflicts_involving(_find_conflicts(trial_paths, target_java), cand_ids)
            if require_ids:
                ok = ok and set(require_ids).issubset(cand_ids)
            if ok:
                dest = _install_trial(tmp, archive_dir, slug, log)
                canal = "" if vobj.get("version_type") == "release" else " [%s]" % vobj.get("version_type")
                log("  RESOLVIDO com %s %s%s (%s downloads, SHA-512 confere)" % (slug, vobj.get("version_number"), canal, vobj.get("downloads")))
                return dest
            log("  tentativa %s %s: ainda conflita - descartada" % (slug, vobj.get("version_number")))
            try:
                Path(tmp).unlink()
            except Exception:
                pass
        return None

    for _round in range(1, 13):
        conflicts = _find_conflicts(list(paths_by_slug.values()), target_java)
        if not conflicts:
            if _round > 1:
                log("Conflitos resolvidos automaticamente.")
            return paths_by_slug, True
        c = conflicts[0]
        log("Conflito: %s - tentando resolver automaticamente..." % _describe_conflict(c, target_java))
        acted_slug = None
        acted_path = None
        if c["kind"] == "depends":
            b_slug = slug_for(c["b_id"])
            if b_slug:
                acted_path = try_candidates(b_slug, c["b_file"],
                                            predicate=lambda v, spec=c["spec"]: mcnx_mods._version_satisfies(v.get("version_number") or "", spec))
                acted_slug = b_slug
            if not acted_path:
                a_slug = slug_for(c["a_id"])
                acted_path = try_candidates(a_slug, c["a_file"])
                acted_slug = a_slug
        elif c["kind"] == "breaks":
            b_slug = slug_for(c["b_id"])
            if b_slug:
                acted_path = try_candidates(b_slug, c["b_file"],
                                            predicate=lambda v, spec=c["spec"]: not mcnx_mods._version_satisfies(v.get("version_number") or "", spec))
                acted_slug = b_slug
            if not acted_path:
                a_slug = slug_for(c["a_id"])
                acted_path = try_candidates(a_slug, c["a_file"])
                acted_slug = a_slug
        elif c["kind"] == "missing":
            cand_slugs = []
            known = slug_for(c["b_id"])
            if known:
                cand_slugs.append(known)
            for s in desired_slugs:
                if (s == c["b_id"] or s.replace("-", "") == c["b_id"].replace("-", "").replace("_", "")) and s not in cand_slugs:
                    cand_slugs.append(s)
            for guess in (c["b_id"], c["b_id"].replace("_", "-")):
                if guess not in cand_slugs:
                    cand_slugs.append(guess)
            for s in cand_slugs:
                acted_path = try_candidates(s, None, require_ids={c["b_id"]})
                acted_slug = s
                if acted_path:
                    break
            if not acted_path:
                a_slug = slug_for(c["a_id"])
                acted_path = try_candidates(a_slug, c["a_file"])
                acted_slug = a_slug
        elif c["kind"] == "java":
            a_slug = slug_for(c["a_id"])
            acted_path = try_candidates(a_slug, c["a_file"])
            acted_slug = a_slug

        if acted_path:
            paths_by_slug[acted_slug] = acted_path
            continue
        log("Nao consegui resolver automaticamente: %s" % _describe_conflict(c, target_java))
        return paths_by_slug, False

    log("Limite de tentativas de resolucao atingido.")
    return paths_by_slug, False


def download_mod_for_version(slug, game_version, dest_dir, log, allow_pre=None):
    if not _slug_ok(slug):
        log("  %s: slug invalido — ignorado." % (slug,))
        return False
    try:
        version, project = pick_most_downloaded(slug, game_version, allow_pre=allow_pre)
    except Exception as exc:
        log("  %s: falha ao consultar o Modrinth (%s)." % (slug, exc))
        return False
    if not version:
        log("  %s: nenhuma versao compativel com %s no Modrinth." % (slug, game_version))
        return False
    try:
        file_info = mcnx_mods.primary_file(version)
    except Exception:
        file_info = None
    if not file_info:
        log("  %s: versao sem arquivo baixavel." % slug)
        return False
    ok, why = _mod_file_info_ok(file_info)
    if not ok:
        log("  %s: download recusado (%s)." % (slug, why))
        return False
    if version.get("version_type") != "release":
        log("  AVISO: %s %s e %s (sem release para %s) - use com cuidado."
            % (slug, version.get("version_number"), version.get("version_type"), game_version))
    filename = file_info["filename"]
    dest_dir = Path(dest_dir)
    if not (_is_within(dest_dir, ARCHIVE_ROOT) or _is_within(dest_dir, MODS_ROOT)):
        log("  %s: pasta de destino invalida — download recusado." % slug)
        return False
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / filename
    if not _is_within(dest, dest_dir) or not _is_safe_jar_name(filename):
        log("  %s: destino invalido — download recusado." % slug)
        return False
    expected = (file_info.get("hashes") or {}).get("sha512")
    if dest.exists() and expected and not dest.is_symlink() and _sha512_cached(dest) == expected:
        try:
            _scan_jar_or_raise(dest, dest.name, log, "%s %s" % (slug, version.get("version_number") or "?"))
        except SecurityBlockedError as exc:
            log("  %s: jar existente bloqueado pela verificacao de seguranca (%s)." % (slug, exc.summary))
            return False
        log("  %s: %s ja baixado e verificado." % (slug, version["version_number"]))
        return dest
    root_dest = MODS_ROOT / filename
    if (root_dest.exists() and expected and not root_dest.is_symlink()
            and _is_within(root_dest, MODS_ROOT) and _sha512_cached(root_dest) == expected):
        try:
            _scan_jar_or_raise(root_dest, root_dest.name, log, "%s %s" % (slug, version.get("version_number") or "?"))
        except SecurityBlockedError as exc:
            log("  %s: jar existente na raiz bloqueado pela verificacao de seguranca (%s)." % (slug, exc.summary))
            return False
        log("  %s: %s ja baixado e verificado (na raiz)." % (slug, version["version_number"]))
        return root_dest
    raw = mcnx.http(file_info["url"], headers=mcnx_mods.UA, as_json=False, timeout=300)
    digest = mcnx_mods.verify_file(file_info, raw)
    try:
        _scan_jar_or_raise(raw, filename, log, "%s %s" % (slug, version.get("version_number") or "?"))
    except SecurityBlockedError as exc:
        log("  %s: instalacao bloqueada pela verificacao de seguranca (%s)." % (slug, exc.summary))
        return False
    new_id = _mod_id_from_bytes(raw)
    if new_id:
        for old in dest_dir.glob("*.jar"):
            if old.name != filename and not old.is_symlink() and _mod_id_from_path(old) == new_id:
                try:
                    old.unlink()
                except OSError:
                    continue
                log("  %s: jar antigo do mesmo mod substituido (%s)" % (slug, old.name))
    _atomic_write_bytes(dest, raw)
    log("  %s: %s (%s downloads na versao; projeto %s downloads) - SHA-512 confere (%s...)."
        % (slug, version.get("version_number"), version.get("downloads"),
           (project or {}).get("downloads"), digest[:12]))
    return dest


def launch_process(launch_id, account, options, log_tag, wait=False):
    # build_plan muta o dict da conta; trabalhar sempre em copia. O comando Java
    # (com --accessToken) NUNCA e logado.
    account_copy = dict(account) if isinstance(account, dict) else account
    plan = mcnx.build_plan(mcnx.MC_DIR, launch_id, account_copy, options)
    command = mcnx.plan_command(plan)
    log_path = mcnx.ensure_dir(HOME / "logs") / ("%s-%s.log" % (log_tag, re.sub(r"[^A-Za-z0-9_.-]", "_", launch_id)))
    with open(log_path, "ab") as logf:
        logf.write(("=== %s\n" % launch_id).encode())
        proc = subprocess.Popen(command, cwd=plan.cwd, stdin=subprocess.DEVNULL,
                                stdout=logf, stderr=logf, close_fds=True,
                                creationflags=0 if wait else 0x00000008)
    return proc, log_path

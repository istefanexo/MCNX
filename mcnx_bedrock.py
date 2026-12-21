#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""mcnx_bedrock.py - Suporte ao Minecraft: Bedrock Edition (Windows / Microsoft Store / Xbox app).

Detecta a instalacao do Minecraft for Windows (pacote Microsoft.MinecraftUWP), expoe uma
entrada propria para o seletor de versoes e inicia o jogo pelo shell do Windows
(shell:AppsFolder\\<PackageFamilyName>!<AppId>). Mods/addons do Bedrock nao sao gerenciados:
a edicao roda somente em modo Vanilla, como no Minecraft original.
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

IS_WIN = (sys.platform == "win32")
XBOX_MANIFEST = Path(r"C:\XboxGames\Minecraft for Windows\Content\appxmanifest.xml")
PACKAGE_NAME = "Microsoft.MinecraftUWP"
FALLBACK_FAMILY = "Microsoft.MinecraftUWP_8wekyb3d8bbwe"
BEDROCK_RE = re.compile(r"^bedrock-\d+(?:\.\d+){1,3}$")
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_DETECT_CACHE = {"ts": 0.0, "val": None}
_DETECT_TTL = 60.0


class BedrockError(RuntimeError):
    """Erro curado do Bedrock (not_installed / launch_failed)."""

    def __init__(self, code, detail=""):
        super().__init__(detail or code)
        self.code = str(code or "unknown")
        self.detail = str(detail or "")


def is_bedrock_base(base):
    return isinstance(base, str) and len(base) <= 48 and bool(BEDROCK_RE.match(base))


def display_version(raw):
    """Converte a versao do pacote (ex.: 1.26.7101.0) na versao exibida (ex.: 1.26.71)."""
    parts = [p for p in str(raw or "").strip().split(".") if p != ""]
    if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
        third = parts[2]
        if len(third) >= 4:
            return "%s.%s.%s" % (parts[0], parts[1], third[:2])
        return "%s.%s.%s" % (parts[0], parts[1], third)
    return str(raw or "").strip()


def _tag_attr(tag_text, attr):
    m = re.search(r'\b%s\s*=\s*"([^"]*)"' % re.escape(attr), tag_text or "")
    return m.group(1) if m else ""


def _parse_manifest(path):
    """Le Identity/Application de um appxmanifest.xml do Minecraft; None se nao servir."""
    try:
        p = Path(path)
        if p.stat().st_size > 2 * 1024 * 1024:
            return None
        raw = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None
    m = re.search(r"<Identity\b[^>]*>", raw)
    if not m:
        return None
    ident = m.group(0)
    name = _tag_attr(ident, "Name").strip()
    version = _tag_attr(ident, "Version").strip()
    if not name or not version:
        return None
    if name != PACKAGE_NAME:
        return None
    app_id = "Game"
    ma = re.search(r"<Application\b[^>]*>", raw)
    if ma:
        app_id = (_tag_attr(ma.group(0), "Id") or "Game").strip()
    base_dir = Path(path).parent
    exe = None
    for cand in (base_dir / "Minecraft.Windows.exe", base_dir / "Content" / "Minecraft.Windows.exe",
                 base_dir.parent / "Minecraft.Windows.exe"):
        try:
            if cand.is_file():
                exe = str(cand)
                break
        except Exception:
            pass
    return {"name": name, "version_raw": version, "app_id": app_id, "exe": exe,
            "install_location": str(base_dir)}


def _detect_powershell():
    """Fallback para instalacoes da Microsoft Store sem a pasta C:\\XboxGames."""
    if not IS_WIN:
        return None
    try:
        cmd = ("Get-AppxPackage -Name '%s' | Select-Object -First 1 Name,PackageFamilyName,Version,InstallLocation "
               "| ConvertTo-Json -Compress" % PACKAGE_NAME)
        ps = Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        proc = subprocess.run([str(ps) if ps.is_file() else "powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                              capture_output=True, text=True, timeout=8, creationflags=subprocess.CREATE_NO_WINDOW)
        out = (proc.stdout or "").strip()
        if not out:
            return None
        data = json.loads(out)
        if isinstance(data, list):
            data = data[0] if data else {}
        if not isinstance(data, dict) or not data.get("Version"):
            return None
        if str(data.get("Name") or "") != PACKAGE_NAME:
            return None
        loc = str(data.get("InstallLocation") or "").strip()
        exe = None
        if loc and Path(loc).is_absolute():
            for cand in (Path(loc) / "Minecraft.Windows.exe", Path(loc) / "Content" / "Minecraft.Windows.exe"):
                try:
                    if cand.is_file():
                        exe = str(cand)
                        break
                except Exception:
                    pass
        else:
            loc = ""
        return {"name": PACKAGE_NAME, "version_raw": str(data.get("Version")),
                "app_id": "Game", "exe": exe, "install_location": loc,
                "family": str(data.get("PackageFamilyName") or "")}
    except Exception:
        return None


def detect(manifest_paths=None, force=False, allow_powershell=True):
    """Retorna o perfil do Bedrock instalado (dict) ou None (cache curto de 60s).

    allow_powershell=False faz apenas a checagem local rapida (sem Get-AppxPackage)
    e nao grava cache negativo, para nao bloquear o bootstrap do app.
    """
    env_manifest = os.environ.get("MCNX_BEDROCK_MANIFEST")
    use_cache = (manifest_paths is None and not env_manifest)
    if use_cache and not force and (time.time() - _DETECT_CACHE["ts"]) < _DETECT_TTL:
        cached = _DETECT_CACHE["val"]
        return dict(cached) if isinstance(cached, dict) else None
    paths = []
    if env_manifest:
        paths.append(Path(env_manifest))
    if manifest_paths:
        paths.extend(Path(p) for p in manifest_paths)
    if IS_WIN:
        paths.append(XBOX_MANIFEST)
    seen = set()
    result = None
    for p in paths:
        key = str(p).lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            is_file = p.is_file()
        except Exception:
            is_file = False
        if not is_file:
            continue
        info = _parse_manifest(p)
        if info:
            result = _profile(info, FALLBACK_FAMILY)
            break
    if result is None and allow_powershell and not env_manifest and not manifest_paths:
        info = _detect_powershell()
        if info:
            family = info.get("family") or FALLBACK_FAMILY
            if family:
                result = _profile(info, family)
    # force ignora a leitura do cache, mas atualiza o cache (senao o refresh seria revertido).
    if use_cache and (result is not None or allow_powershell):
        _DETECT_CACHE["ts"] = time.time()
        _DETECT_CACHE["val"] = dict(result) if isinstance(result, dict) else None
    return result


def _profile(info, family):
    raw = info["version_raw"]
    disp = display_version(raw)
    base = "bedrock-" + (disp or raw)
    if not is_bedrock_base(base):
        return None
    return {
        "base": base,
        "version": disp or raw,
        "version_raw": raw,
        "label": "Bedrock %s" % (disp or raw),
        "family": family,
        "app_id": info.get("app_id") or "Game",
        "exe": info.get("exe"),
        "install_location": info.get("install_location") or "",
        "edition": "bedrock",
    }


def make_entry(profile):
    if not isinstance(profile, dict) or not is_bedrock_base(profile.get("base")):
        return None
    return {
        "base": profile["base"],
        "launch_id": profile["base"],
        "kind": "Bedrock",
        "installed": True,
        "vanilla_ready": True,
        "mod_count": 0,
        "edition": "bedrock",
        "label": profile.get("label") or ("Bedrock " + str(profile.get("version") or "")),
        "version": profile.get("version") or "",
        "version_raw": profile.get("version_raw") or "",
    }


def launch(profile=None, log=None):
    """Inicia o Minecraft Bedrock pelo shell (AppsFolder) e usa o .exe como fallback."""
    if not isinstance(profile, dict):
        profile = detect()
    if not profile:
        raise BedrockError("not_installed", "Minecraft Bedrock nao encontrado")
    family = str(profile.get("family") or "").strip()
    app_id = str(profile.get("app_id") or "Game").strip()
    if not _SAFE_ID_RE.match(family):
        family = ""
    if not _SAFE_ID_RE.match(app_id):
        app_id = "Game"
    target = "shell:AppsFolder\\%s!%s" % (family, app_id) if family else ""
    last_exc = None
    if target:
        try:
            ex = Path(os.environ.get("SystemRoot") or r"C:\Windows") / "explorer.exe"
            subprocess.Popen([str(ex) if ex.is_file() else "explorer.exe", target],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=subprocess.CREATE_NO_WINDOW)
            return {"ok": True, "method": "shell:AppsFolder", "target": target}
        except Exception as exc:
            last_exc = exc
    exe = profile.get("exe")
    if exe and Path(exe).is_file():
        try:
            subprocess.Popen([str(exe)], cwd=str(Path(exe).parent), stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return {"ok": True, "method": "exe", "target": str(exe)}
        except Exception as exc:
            last_exc = exc
    raise BedrockError("launch_failed", "%s: %s" % (type(last_exc).__name__ if last_exc else "sem alvo", last_exc or ""))

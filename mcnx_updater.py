#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_updater.py - Auto-update seguro in-app via GitHub Releases com verificacao SHA-256.

Fluxo:
1. Consulta a ultima release oficial de istefanexo/MCNX.
2. Baixa SHA256SUMS.txt + MCNX-Portable-<ver>.zip (ou MCNX-Setup-<ver>.exe se pasta protegida).
3. Valida SHA-256 obrigatoriamente (fail-closed: apaga arquivo se o hash divergir).
4. Ao clicar em "Reiniciar para atualizar", troca o executavel apos encerrar o PID atual e reabre o MCNX.
"""

import hashlib
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import mcnx

GITHUB_REPO = "istefanexo/MCNX"
RELEASE_LATEST_API = "https://api.github.com/repos/%s/releases/latest" % GITHUB_REPO
RELEASES_WEB_URL = "https://github.com/%s/releases/latest" % GITHUB_REPO
ALLOWED_DOWNLOAD_HOSTS = {
    "github.com",
    "api.github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "github-releases.githubusercontent.com",
}


def version_tuple(v):
    nums = [int(x) for x in re.findall(r"\d+", str(v or ""))[:4]]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def _validate_github_url(url):
    u = str(url or "").strip()
    parsed = urllib.parse.urlparse(u)
    if parsed.scheme.lower() != "https":
        raise ValueError("URL de atualização deve usar HTTPS.")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_DOWNLOAD_HOSTS:
        raise ValueError("Host não autorizado para atualização: %s" % host)
    return u


def parse_sha256sums(text):
    """Analisa SHA256SUMS.txt (formato '<hex64>  <filename>' ou PowerShell) -> {filename_lower: hex}."""
    out = {}
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
        if m:
            hx = m.group(1).lower()
            name = Path(m.group(2).strip()).name.lower()
            if name:
                out[name] = hx
    return out


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def verify_sha256(path, expected_hex):
    exp = str(expected_hex or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", exp):
        raise RuntimeError("SHA-256 esperado ausente ou inválido.")
    actual = sha256_file(path)
    if actual != exp:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass
        raise RuntimeError("Falha na verificação SHA-256 do arquivo de atualização.")
    return actual


def is_dir_writable(directory):
    try:
        d = Path(directory)
        if not d.is_dir():
            return False
        probe = d / (".mcnx-write-test-%d" % os.getpid())
        probe.write_bytes(b"ok")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def check_latest_release(current_version=None, fetcher=None):
    """Consulta a última release oficial no GitHub e identifica os assets compatíveis."""
    cur = str(current_version or getattr(mcnx, "LAUNCHER_VERSION", "1.0.2")).strip().lstrip("v")
    try:
        if fetcher is not None:
            data = fetcher(RELEASE_LATEST_API)
        else:
            data = mcnx.http(
                RELEASE_LATEST_API,
                headers={"User-Agent": "MCNX/%s" % cur},
                timeout=6,
                as_json=True,
                retries=1,
            )
        if not isinstance(data, dict):
            return {"ok": False, "has_update": False, "current": cur}
        latest = str(data.get("tag_name") or "").strip().lstrip("v")
        html_url = str(data.get("html_url") or RELEASES_WEB_URL).strip()
        if not html_url.startswith("https://github.com/%s" % GITHUB_REPO):
            html_url = RELEASES_WEB_URL
        assets = data.get("assets") or []
        portable_asset = None
        setup_asset = None
        sums_asset = None
        for a in assets:
            if not isinstance(a, dict):
                continue
            nm = str(a.get("name") or "")
            dl = str(a.get("browser_download_url") or "")
            sz = int(a.get("size") or 0)
            low = nm.lower()
            entry = {"name": nm, "url": dl, "size": sz}
            if low == "sha256sums.txt":
                sums_asset = entry
            elif low.startswith("mcnx-portable-") and low.endswith(".zip"):
                portable_asset = entry
            elif low.startswith("mcnx-setup-") and low.endswith(".exe"):
                setup_asset = entry
        has_update = bool(latest) and version_tuple(latest) > version_tuple(cur)
        can_self_update = bool(has_update and sums_asset and (portable_asset or setup_asset))
        return {
            "ok": True,
            "has_update": has_update,
            "can_self_update": can_self_update,
            "current": cur,
            "latest": latest,
            "url": html_url,
            "portable_asset": portable_asset,
            "setup_asset": setup_asset,
            "sums_asset": sums_asset,
        }
    except Exception:
        return {"ok": False, "has_update": False, "can_self_update": False, "current": cur}


def _download_file(url, dest_path, expected_size=0, progress_cb=None, cancel_ev=None, user_agent="MCNX"):
    safe_url = _validate_github_url(url)
    req = urllib.request.Request(safe_url, headers={"User-Agent": user_agent})
    dest = Path(dest_path)
    tmp = dest.with_name(dest.name + ".part")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            final_url = resp.geturl()
            _validate_github_url(final_url)
            total = int(resp.headers.get("Content-Length") or expected_size or 0)
            done = 0
            with tmp.open("wb") as out:
                while True:
                    if cancel_ev is not None and cancel_ev.is_set():
                        raise InterruptedError("Atualização cancelada.")
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if progress_cb is not None:
                        frac = (done / total) if total > 0 else 0.0
                        progress_cb(min(1.0, frac), done, total)
        os.replace(str(tmp), str(dest))
        return dest
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def extract_exe_from_portable_zip(zip_path, out_exe_path):
    """Extrai somente MCNX.exe de um zip portátil validado (protegido contra Zip Slip)."""
    out_exe = Path(out_exe_path)
    tmp = out_exe.with_name(out_exe.name + ".part")
    with zipfile.ZipFile(zip_path, "r") as zf:
        target_info = None
        for info in zf.infolist():
            if info.is_dir():
                continue
            raw_name = info.filename.replace("\\", "/")
            if ".." in raw_name.split("/") or raw_name.startswith("/"):
                raise RuntimeError("Caminho inválido dentro do pacote ZIP.")
            if Path(raw_name).name.lower() == "mcnx.exe":
                target_info = info
                break
        if target_info is None:
            raise RuntimeError("MCNX.exe não encontrado dentro do pacote portátil.")
        if target_info.file_size <= 0 or target_info.file_size > 150 * 1024 * 1024:
            raise RuntimeError("Tamanho inesperado para MCNX.exe.")
        with zf.open(target_info, "r") as src, tmp.open("wb") as dst:
            while True:
                buf = src.read(65536)
                if not buf:
                    break
                dst.write(buf)
    os.replace(str(tmp), str(out_exe))
    return out_exe


def download_and_stage_update(release_info, target_exe=None, updates_dir=None, progress_cb=None,
                              cancel_ev=None, downloader=None):
    """Baixa, valida SHA-256 e prepara o executável (swap direto) ou instalador silencioso."""
    latest = str(release_info.get("latest") or "").strip().lstrip("v")
    sums_asset = release_info.get("sums_asset")
    portable_asset = release_info.get("portable_asset")
    setup_asset = release_info.get("setup_asset")
    if not latest or not sums_asset:
        raise RuntimeError("Release sem arquivo SHA256SUMS.txt oficial.")

    frozen = bool(getattr(sys, "frozen", False))
    exe_path = Path(target_exe) if target_exe else (Path(sys.executable).resolve() if frozen else None)
    use_swap = bool(exe_path and exe_path.suffix.lower() == ".exe" and is_dir_writable(exe_path.parent) and portable_asset)
    if not use_swap and not setup_asset:
        raise RuntimeError("Nenhum pacote de atualização compatível encontrado nesta release.")

    udir = Path(updates_dir) if updates_dir else mcnx.ensure_dir(mcnx.HOME / "updates")
    udir.mkdir(parents=True, exist_ok=True)
    dl = downloader or _download_file

    def _emit(stage, frac, done=0, total=0):
        if progress_cb is not None:
            progress_cb({"stage": stage, "frac": float(frac), "done": int(done), "total": int(total)})

    _emit("sums", 0.02)
    sums_path = udir / ("SHA256SUMS-%s.txt" % latest)
    dl(sums_asset["url"], sums_path, sums_asset.get("size", 0), None, cancel_ev)
    sums_map = parse_sha256sums(sums_path.read_text(encoding="utf-8", errors="replace"))

    asset = portable_asset if use_swap else setup_asset
    expected_hash = sums_map.get(asset["name"].lower())
    if not expected_hash:
        raise RuntimeError("Hash SHA-256 ausente em SHA256SUMS.txt para %s." % asset["name"])

    pkg_path = udir / asset["name"]
    dl(
        asset["url"],
        pkg_path,
        asset.get("size", 0),
        lambda f, d, t: _emit("downloading", 0.05 + 0.80 * f, d, t),
        cancel_ev,
    )

    _emit("verifying", 0.90)
    verify_sha256(pkg_path, expected_hash)

    if use_swap:
        _emit("extracting", 0.95)
        staged_exe = udir / ("MCNX-%s.exe" % latest)
        extract_exe_from_portable_zip(pkg_path, staged_exe)
        try:
            pkg_path.unlink(missing_ok=True)
        except OSError:
            pass
        _emit("ready", 1.0)
        return {
            "ok": True,
            "mode": "swap",
            "latest": latest,
            "staged_path": str(staged_exe),
            "target_exe": str(exe_path),
        }

    _emit("ready", 1.0)
    return {
        "ok": True,
        "mode": "setup",
        "latest": latest,
        "staged_path": str(pkg_path),
        "target_exe": str(exe_path or ""),
    }


def apply_staged_update(staged_info, pid=None):
    """Dispara a troca do executável (ou instalador silencioso) fora do processo atual."""
    mode = staged_info.get("mode")
    staged_path = Path(staged_info.get("staged_path") or "")
    if not staged_path.is_file():
        raise RuntimeError("Arquivo de atualização preparado não encontrado.")

    flags = (
        getattr(subprocess, "DETACHED_PROCESS", 0)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    )

    if mode == "setup":
        subprocess.Popen(
            [str(staged_path), "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"],
            cwd=str(staged_path.parent),
            creationflags=flags,
        )
        return True

    target_exe = Path(staged_info.get("target_exe") or "")
    if not target_exe or not target_exe.parent.is_dir():
        raise RuntimeError("Executável alvo inválido para substituição.")

    cur_pid = int(pid or os.getpid())
    script_path = staged_path.parent / "apply_update.cmd"
    # Caminhos passados por variaveis de ambiente (zero injecao de comando no .cmd)
    cmd_body = (
        "@echo off\r\n"
        "setlocal\r\n"
        "set /a tries=0\r\n"
        ":wait_pid\r\n"
        "tasklist /FI \"PID eq %MCNX_UPD_PID%\" 2>nul | find \"%MCNX_UPD_PID%\" >nul\r\n"
        "if not errorlevel 1 (\r\n"
        "  set /a tries+=1\r\n"
        "  if %tries% GEQ 30 goto do_swap\r\n"
        "  timeout /t 1 /nobreak >nul\r\n"
        "  goto wait_pid\r\n"
        ")\r\n"
        ":do_swap\r\n"
        "move /Y \"%MCNX_UPD_TARGET%\" \"%MCNX_UPD_BACKUP%\" >nul 2>&1\r\n"
        "move /Y \"%MCNX_UPD_STAGED%\" \"%MCNX_UPD_TARGET%\" >nul 2>&1\r\n"
        "if errorlevel 1 (\r\n"
        "  if exist \"%MCNX_UPD_BACKUP%\" move /Y \"%MCNX_UPD_BACKUP%\" \"%MCNX_UPD_TARGET%\" >nul 2>&1\r\n"
        "  exit /b 1\r\n"
        ")\r\n"
        "del /F /Q \"%MCNX_UPD_BACKUP%\" >nul 2>&1\r\n"
        "start \"\" \"%MCNX_UPD_TARGET%\"\r\n"
        "del /F /Q \"%~f0\" >nul 2>&1\r\n"
    )
    script_path.write_text(cmd_body, encoding="utf-8")
    env = os.environ.copy()
    env.update({
        "MCNX_UPD_PID": str(cur_pid),
        "MCNX_UPD_TARGET": str(target_exe),
        "MCNX_UPD_BACKUP": str(target_exe) + ".bak",
        "MCNX_UPD_STAGED": str(staged_path),
    })
    comspec = os.environ.get("COMSPEC") or r"C:\Windows\System32\cmd.exe"
    subprocess.Popen([comspec, "/c", str(script_path)], cwd=str(target_exe.parent), env=env, creationflags=flags)
    return True

#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_v3.py - Motor modular das funcionalidades v3 do MCNX:
  - Auto-download do Java oficial (Adoptium / Eclipse Temurin JRE, verificado por SHA-256)
  - Classificacao e gerenciamento de Shaders e Resource Packs (.zip / pastas / .disabled)
  - Leitura de Mundos (saves/) e Servidores (servers.dat NBT) para Quick Play + Backups .zip
  - Atualizador de mods em lote via Modrinth (/v2/version_files/update, 1 requisicao)
  - Importacao e exportacao de Modpacks (.mrpack padrao oficial Modrinth)
  - Resumo sanitizado de crash-report e perfis

100% biblioteca padrao Python (zero dependencias extras).
"""

import datetime
import gzip
import hashlib
import io
import json
import os
import re
import struct
import time
import urllib.parse
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import mcnx

try:
    import mcnx_mods
except Exception:
    mcnx_mods = None

try:
    import mcnx_scan
except Exception:
    mcnx_scan = None


RUNTIMES_DIR = mcnx.HOME / "runtimes"
BACKUPS_DIR = mcnx.HOME / "backups"
PROFILES_FILE = mcnx.HOME / "profiles.json"

ADOPTIUM_API = "https://api.adoptium.net/v3/assets/latest/%d/hotspot?architecture=x64&image_type=jre&os=windows&vendor=eclipse"
ALLOWED_JAVA_HOSTS = (
    "api.adoptium.net",
    "github.com",
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
)
ALLOWED_MRPACK_HOSTS = (
    "cdn.modrinth.com",
    "cdn-raw.modrinth.com",
    "edge.forgecdn.net",
    "mediafilez.forgecdn.net",
    "github.com",
    "raw.githubusercontent.com",
    "objects.githubusercontent.com",
)
MODRINTH_API_V2 = "https://api.modrinth.com/v2"
MAX_MRPACK_FILE = 128 * 1024 * 1024


def _host_allowed(url, hosts):
    try:
        u = urllib.parse.urlparse(str(url))
        if u.scheme != "https":
            return False
        host = (u.hostname or "").lower()
        return bool(host) and any(host == h or host.endswith("." + h) for h in hosts)
    except Exception:
        return False


def _is_within(path, root):
    try:
        return Path(path).resolve().is_relative_to(Path(root).resolve())
    except Exception:
        return False


def _is_symlink_or_reparse(path):
    try:
        p = Path(path)
        if p.is_symlink():
            return True
        st = os.lstat(str(p))
        if getattr(st, "st_file_attributes", 0) & 0x400:
            return True
        return False
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha512_of(path):
    h = hashlib.sha512()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha1_of(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def format_size(nbytes):
    n = float(max(0, int(nbytes or 0)))
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024.0 or unit == "GB":
            return ("%d %s" % (int(n), unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0
    return "0 B"


# --------------------------------------------------------------------------- #
# 1. Auto-Download do Java Oficial (Eclipse Temurin / Adoptium)
# --------------------------------------------------------------------------- #
def java_major_from_component(component, mc_version=""):
    """Converte o javaVersion.component do manifesto Mojang para versao major (8, 17, 21)."""
    comp = str(component or "").lower()
    if "delta" in comp or "21" in comp:
        return 21
    if "gamma" in comp or "beta" in comp or "17" in comp:
        return 17
    if "legacy" in comp or "8" in comp:
        return 8
    # Fallback pela versao do Minecraft
    if mc_version:
        try:
            if mcnx.version_cmp(mc_version, "1.20.5") >= 0:
                return 21
            if mcnx.version_cmp(mc_version, "1.17") >= 0:
                return 17
            return 8
        except Exception:
            pass
    return 21


def find_downloaded_java(major):
    """Procura um JRE Temurin ja baixado em %LOCALAPPDATA%\\MCNX\\runtimes\\temurin-<major>."""
    if not major:
        return None
    base = RUNTIMES_DIR / ("temurin-%d" % int(major))
    if not base.is_dir():
        return None
    for exe in ("javaw.exe", "java.exe"):
        direct = base / "bin" / exe
        if direct.is_file():
            return direct
    try:
        for sub in sorted(base.iterdir()):
            if sub.is_dir():
                for exe in ("javaw.exe", "java.exe"):
                    cand = sub / "bin" / exe
                    if cand.is_file():
                        return cand
    except Exception:
        pass
    return None


def ensure_java_runtime(major, log=None, progress_cb=None):
    """Baixa e instala o JRE oficial Adoptium/Temurin para `major` (8, 17 ou 21).

    Verifica SHA-256 oficial da Adoptium antes de extrair. Retorna Path para javaw.exe.
    """
    major = int(major or 21)
    if major not in (8, 17, 21):
        major = 21 if major > 21 else (17 if major > 8 else 8)
    existing = find_downloaded_java(major)
    if existing:
        return existing

    if log:
        log("Java %d não encontrado no PC — consultando Eclipse Temurin (Adoptium)..." % major)
    if progress_cb:
        progress_cb(0.05, "Java %d" % major)
    url = ADOPTIUM_API % major
    assets = mcnx.http(url, timeout=30, as_json=True, retries=2)
    if not isinstance(assets, list) or not assets:
        raise RuntimeError("Nenhum pacote Java %d encontrado na Adoptium." % major)

    pkg = None
    for item in assets:
        if not isinstance(item, dict):
            continue
        binary = item.get("binary") or {}
        p = binary.get("package") or {}
        link = p.get("link") or ""
        if link.lower().endswith(".zip") and _host_allowed(link, ALLOWED_JAVA_HOSTS):
            pkg = p
            break
    if not pkg:
        raise RuntimeError("Pacote ZIP oficial do Java %d indisponivel." % major)

    dl_url = pkg["link"]
    expected_sha256 = str(pkg.get("checksum") or "").lower().strip()
    expected_size = pkg.get("size")
    if not expected_sha256 or len(expected_sha256) != 64:
        raise RuntimeError("Checksum SHA-256 ausente para Java %d." % major)

    mcnx.ensure_dir(RUNTIMES_DIR)
    zip_dest = RUNTIMES_DIR / ("temurin-%d.zip" % major)
    if log:
        log("Baixando Eclipse Temurin JRE %d (%s)..." % (major, format_size(expected_size or 0)))
    if progress_cb:
        progress_cb(0.25, "Java %d" % major)

    mcnx.download(dl_url, zip_dest, expected_sha1=None, expected_size=expected_size, quiet=True,
                  max_bytes=260 * 1024 * 1024)
    got_sha = _sha256_of(zip_dest)
    if got_sha != expected_sha256:
        try:
            zip_dest.unlink()
        except OSError:
            pass
        raise RuntimeError("SHA-256 invalido para o pacote Java %d." % major)

    if progress_cb:
        progress_cb(0.75, "Java %d" % major)
    if log:
        log("SHA-256 do Java %d conferido. Extraindo runtime..." % major)

    target_dir = RUNTIMES_DIR / ("temurin-%d" % major)
    tmp_dir = RUNTIMES_DIR / ("temurin-%d.tmp-%d" % (major, os.getpid()))
    import shutil
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        total_out = 0
        with zipfile.ZipFile(zip_dest, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                rel = Path(info.filename)
                if rel.is_absolute() or ".." in rel.parts:
                    raise RuntimeError("Caminho invalido no zip do Java: %s" % info.filename)
                total_out += info.file_size
                if total_out > 450 * 1024 * 1024:
                    raise RuntimeError("Zip do Java excede o limite de extracao.")
                out_p = tmp_dir / rel
                if not _is_within(out_p, tmp_dir):
                    raise RuntimeError("Path traversal detectado no zip do Java.")
                out_p.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(out_p, "wb") as dst:
                    shutil.copyfileobj(src, dst, 65536)
        if target_dir.exists():
            shutil.rmtree(target_dir, ignore_errors=True)
        os.replace(str(tmp_dir), str(target_dir))
    finally:
        try:
            zip_dest.unlink()
        except OSError:
            pass
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)

    found = find_downloaded_java(major)
    if not found:
        raise RuntimeError("javaw.exe nao encontrado apos extrair Temurin %d." % major)
    if progress_cb:
        progress_cb(1.0, "Java %d" % major)
    if log:
        log("Java %d pronto: %s" % (major, found))
    return found


# --------------------------------------------------------------------------- #
# 2. Shaders & Resource Packs + Classificacao de .zip / .mrpack
# --------------------------------------------------------------------------- #
def classify_zip_pack(path):
    """Inspeciona um arquivo .zip/.mrpack e retorna 'mrpack' | 'shader' | 'resourcepack' | 'unknown'."""
    p = Path(path)
    low = p.name.lower()
    try:
        with zipfile.ZipFile(p, "r") as zf:
            names = [n.replace("\\", "/") for n in zf.namelist()[:400]]
    except Exception:
        return "unknown"
    if low.endswith(".mrpack") or "modrinth.index.json" in names:
        return "mrpack"
    for n in names:
        ln = n.lower()
        if "/shaders/" in ("/" + ln) and (
            ln.endswith(".fsh") or ln.endswith(".vsh") or ln.endswith(".glsl") or ln.endswith("shaders.properties")
        ):
            return "shader"
    for n in names:
        ln = n.lower().strip("/")
        if ln == "pack.mcmeta" or ln.endswith("/pack.mcmeta") and ln.count("/") <= 1:
            return "resourcepack"
    return "unknown"


def _packs_dir(mc_dir, kind):
    return Path(mc_dir) / ("shaderpacks" if kind == "shader" else "resourcepacks")


def list_packs(mc_dir, kind="shader"):
    """Lista shaders ou resource packs (ativos e .disabled)."""
    root = _packs_dir(mc_dir, kind)
    out = []
    if not root.is_dir() or _is_symlink_or_reparse(root):
        return out
    try:
        for p in sorted(root.iterdir(), key=lambda x: x.name.lower()):
            if _is_symlink_or_reparse(p):
                continue
            nm = p.name
            lnm = nm.lower()
            if p.is_file():
                if lnm.endswith(".zip"):
                    enabled = True
                    display = nm[:-4]
                elif lnm.endswith(".zip.disabled"):
                    enabled = False
                    display = nm[:-len(".zip.disabled")]
                else:
                    continue
                size = p.stat().st_size
            elif p.is_dir():
                if lnm.endswith(".disabled"):
                    enabled = False
                    display = nm[:-len(".disabled")]
                else:
                    enabled = True
                    display = nm
                size = 0
            else:
                continue
            out.append({
                "name": nm,
                "display": display[:42],
                "enabled": enabled,
                "path": p,
                "is_dir": p.is_dir(),
                "size_text": format_size(size) if size else ("Pasta" if p.is_dir() else ""),
            })
    except Exception:
        pass
    out.sort(key=lambda x: x["display"].lower())
    return out


def toggle_pack(item, new_enabled, mc_dir, kind="shader"):
    """Ativa ou desativa um shader/resourcepack renomeando .disabled."""
    p = Path(item["path"])
    root = _packs_dir(mc_dir, kind)
    if not p.exists() or _is_symlink_or_reparse(p) or not _is_within(p, root):
        return False
    nm = p.name
    if new_enabled and nm.lower().endswith(".disabled"):
        dst = p.with_name(nm[:-len(".disabled")])
    elif (not new_enabled) and not nm.lower().endswith(".disabled"):
        dst = p.with_name(nm + ".disabled")
    else:
        return False
    if not _is_within(dst, root) or dst.exists():
        return False
    os.replace(str(p), str(dst))
    item["path"] = dst
    item["name"] = dst.name
    item["enabled"] = bool(new_enabled)
    return True


def remove_pack(item, mc_dir, kind="shader"):
    import shutil
    p = Path(item["path"])
    root = _packs_dir(mc_dir, kind)
    if not p.exists() or _is_symlink_or_reparse(p) or not _is_within(p, root):
        return False
    if p.is_dir():
        shutil.rmtree(p)
    else:
        p.unlink()
    return True


def install_zip_pack(src_path, mc_dir, forced_kind=None):
    """Copia um .zip de shader ou resource pack para a pasta correta em .minecraft.

    Retorna (kind, dest_path) ou levanta ValueError se nao for pacote valido.
    """
    import shutil
    src = Path(src_path)
    if not src.is_file() or not src.name.lower().endswith(".zip"):
        raise ValueError("Arquivo precisa ser um .zip valido.")
    kind = forced_kind or classify_zip_pack(src)
    if kind not in ("shader", "resourcepack"):
        raise ValueError("ZIP não reconhecido como Shader nem Resource Pack.")
    root = _packs_dir(mc_dir, kind)
    root.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", src.name)
    dst = root / safe_name
    if not _is_within(dst, root):
        raise ValueError("Nome de arquivo invalido.")
    shutil.copy2(str(src), str(dst))
    return kind, dst


# --------------------------------------------------------------------------- #
# 3. Mundos (saves/), Servidores (servers.dat NBT) & Backups .zip
# --------------------------------------------------------------------------- #
_world_size_cache = {}


def _dir_size_fast(root_path):
    """Calcula tamanho total da pasta usando os.scandir (sem syscalls extras no Windows)."""
    total = 0
    stack = [str(root_path)]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def list_worlds(mc_dir, limit=None):
    """Lista mundos singleplayer em .minecraft/saves/ ordenados pelo mais recente.

    limit=N calcula o tamanho apenas dos N primeiros (usado pelo bootstrap/Quick Play).
    """
    saves = Path(mc_dir) / "saves"
    worlds = []
    if not saves.is_dir() or _is_symlink_or_reparse(saves):
        return worlds
    try:
        for d in saves.iterdir():
            if not d.is_dir() or _is_symlink_or_reparse(d):
                continue
            lvl = d / "level.dat"
            if not lvl.is_file():
                continue
            mtime = lvl.stat().st_mtime
            dt = datetime.datetime.fromtimestamp(mtime).strftime("%d/%m/%Y %H:%M")
            worlds.append({
                "folder": d.name,
                "name": d.name[:40],
                "path": d,
                "mtime": mtime,
                "date": dt,
                "size_text": "",
                "_dir": d,
            })
    except Exception:
        pass
    worlds.sort(key=lambda x: x["mtime"], reverse=True)
    if limit is not None:
        try:
            worlds = worlds[:max(0, int(limit))]
        except Exception:
            pass
    for w in worlds:
        dkey = str(w["_dir"])
        cached = _world_size_cache.get(dkey)
        if cached and cached[0] == w["mtime"]:
            total_sz = cached[1]
        else:
            total_sz = _dir_size_fast(w["_dir"])
            _world_size_cache[dkey] = (w["mtime"], total_sz)
        w["size_text"] = format_size(total_sz)
        w.pop("_dir", None)
    return worlds


def _read_nbt_servers(raw):
    """Parser NBT minimalista (stdlib pura) para extrair nome e IP de servers.dat."""
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    buf = io.BytesIO(raw)

    def read_u8():
        b = buf.read(1)
        if not b:
            raise EOFError()
        return b[0]

    def read_u16():
        return struct.unpack(">H", buf.read(2))[0]

    def read_i32():
        return struct.unpack(">i", buf.read(4))[0]

    def read_str():
        n = read_u16()
        return buf.read(n).decode("utf-8", "replace")

    def read_payload(tag_id):
        if tag_id == 1:
            return struct.unpack(">b", buf.read(1))[0]
        if tag_id == 2:
            return struct.unpack(">h", buf.read(2))[0]
        if tag_id == 3:
            return read_i32()
        if tag_id == 4:
            return struct.unpack(">q", buf.read(8))[0]
        if tag_id == 5:
            return struct.unpack(">f", buf.read(4))[0]
        if tag_id == 6:
            return struct.unpack(">d", buf.read(8))[0]
        if tag_id == 7:
            n = read_i32()
            buf.read(max(0, n))
            return None
        if tag_id == 8:
            return read_str()
        if tag_id == 9:
            sub_id = read_u8()
            n = read_i32()
            return [read_payload(sub_id) for _ in range(max(0, n))]
        if tag_id == 10:
            obj = {}
            while True:
                t = read_u8()
                if t == 0:
                    break
                k = read_str()
                obj[k] = read_payload(t)
            return obj
        if tag_id == 11:
            n = read_i32()
            buf.read(max(0, n) * 4)
            return None
        if tag_id == 12:
            n = read_i32()
            buf.read(max(0, n) * 8)
            return None
        raise ValueError("NBT tag desconhecida: %d" % tag_id)

    root_tag = read_u8()
    if root_tag != 10:
        return []
    read_str()
    root = read_payload(10)
    servers = []
    for item in (root.get("servers") or []):
        if isinstance(item, dict) and item.get("ip"):
            servers.append({
                "name": str(item.get("name") or item.get("ip"))[:40],
                "ip": str(item.get("ip")).strip(),
            })
    return servers


def list_servers(mc_dir):
    """Lista servidores salvos em .minecraft/servers.dat."""
    p = Path(mc_dir) / "servers.dat"
    if not p.is_file():
        return []
    try:
        return _read_nbt_servers(p.read_bytes())
    except Exception:
        return []


def backup_world(mc_dir, folder_name):
    """Compacta um mundo de .minecraft/saves/<folder_name> em backups/<nome>_<data>.zip."""
    saves = Path(mc_dir) / "saves"
    src = saves / folder_name
    if not src.is_dir() or _is_symlink_or_reparse(src) or not _is_within(src, saves):
        raise ValueError("Mundo invalido para backup.")
    mcnx.ensure_dir(BACKUPS_DIR)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", folder_name)[:48] or "world"
    dst = BACKUPS_DIR / ("%s_%s.zip" % (safe, stamp))
    tmp = dst.with_name(dst.name + ".tmp")
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=4) as zf:
            for f in src.rglob("*"):
                if f.is_file() and not _is_symlink_or_reparse(f) and _is_within(f, src):
                    if f.name.lower() == "session.lock":
                        continue
                    arc = f.relative_to(src).as_posix()
                    zf.write(str(f), arcname=arc)
        os.replace(str(tmp), str(dst))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    return dst


# --------------------------------------------------------------------------- #
# 4. Atualizador de Mods em Lote (Modrinth /v2/version_files/update)
# --------------------------------------------------------------------------- #
def check_mod_updates(mod_paths, game_version, allow_pre=False):
    """Verifica em 1 unica requisicao quais .jar instalados tem build mais nova no Modrinth.

    Retorna lista de dicts:
      {old_path, filename, project_id, new_version, file_info, current_hash}
    """
    hash_map = {}
    for p in mod_paths:
        p = Path(p)
        if not p.is_file() or not p.name.lower().endswith(".jar") or _is_symlink_or_reparse(p):
            continue
        try:
            h = _sha512_of(p)
            hash_map[h] = p
        except OSError:
            continue
    if not hash_map:
        return []

    payload = {
        "hashes": list(hash_map.keys()),
        "algorithm": "sha512",
        "loaders": ["fabric"],
        "game_versions": [str(game_version)],
    }
    resp = mcnx.http(MODRINTH_API_V2 + "/version_files/update", data=payload, method="POST", timeout=30)
    if not isinstance(resp, dict):
        return []

    updates = []
    for old_hash, ver_obj in resp.items():
        old_path = hash_map.get(old_hash)
        if not old_path or not isinstance(ver_obj, dict):
            continue
        vtype = str(ver_obj.get("version_type") or "release").lower()
        if not allow_pre and vtype != "release":
            continue
        files = ver_obj.get("files") or []
        prim = next((f for f in files if isinstance(f, dict) and f.get("primary")), files[0] if files else None)
        if not isinstance(prim, dict):
            continue
        new_hash = str((prim.get("hashes") or {}).get("sha512") or "").lower()
        if not new_hash or new_hash == old_hash:
            continue
        url = prim.get("url") or ""
        if not _host_allowed(url, ("cdn.modrinth.com", "cdn-raw.modrinth.com")):
            continue
        updates.append({
            "old_path": old_path,
            "old_hash": old_hash,
            "new_hash": new_hash,
            "filename": prim.get("filename") or old_path.name,
            "new_version": str(ver_obj.get("version_number") or "?"),
            "project_id": str(ver_obj.get("project_id") or ""),
            "file_info": prim,
        })
    return updates


def apply_mod_update(upd, scan_fn=None):
    """Baixa, valida SHA-512 + scanner local e substitui o jar antigo atomicamente."""
    old_path = Path(upd["old_path"])
    file_info = upd["file_info"]
    new_name = Path(str(upd["filename"])).name
    if not new_name.lower().endswith(".jar"):
        raise RuntimeError("Nome de jar invalido: %r" % (new_name,))
    raw = mcnx.http(file_info["url"], as_json=False, timeout=180)
    got_hash = hashlib.sha512(raw).hexdigest()
    if got_hash != upd["new_hash"]:
        raise RuntimeError("SHA-512 divergente ao atualizar %s" % new_name)
    if scan_fn is not None:
        scan_fn(raw, new_name)
    elif mcnx_scan is not None:
        res = mcnx_scan.scan_jar_bytes(raw, new_name)
        if res.get("blocked"):
            raise RuntimeError("Mod bloqueado na verificacao de seguranca: %s" % new_name)
    dst = old_path.parent / new_name
    mcnx._atomic_write_bytes(dst, raw)
    if dst.resolve() != old_path.resolve() and old_path.exists():
        try:
            old_path.unlink()
        except OSError:
            pass
    return dst


# --------------------------------------------------------------------------- #
# 5. Exportar & Importar Modpacks (.mrpack oficial Modrinth)
# --------------------------------------------------------------------------- #
def export_mrpack(mc_version, mod_paths, out_path, pack_name=None, fabric_loader_version=None):
    """Exporta os mods ativos da versao num arquivo .mrpack padrao Modrinth.

    Mods conhecidos no Modrinth vao como referencias leves com SHA-512 + URL oficial;
    mods locais/manuais vao em overrides/mods/ para nao faltar nada ao amigo.
    """
    out_path = Path(out_path)
    if not out_path.name.lower().endswith(".mrpack"):
        out_path = out_path.with_suffix(".mrpack")

    jars = [Path(p) for p in mod_paths if Path(p).is_file() and Path(p).name.lower().endswith(".jar")]
    sha512_map = {}
    for p in jars:
        try:
            sha512_map[_sha512_of(p)] = p
        except OSError:
            pass

    known = {}
    if sha512_map:
        try:
            resp = mcnx.http(
                MODRINTH_API_V2 + "/version_files",
                data={"hashes": list(sha512_map.keys()), "algorithm": "sha512"},
                method="POST",
                timeout=30,
            )
            if isinstance(resp, dict):
                known = resp
        except Exception:
            known = {}

    index_files = []
    overrides = []
    for h512, p in sha512_map.items():
        ver_obj = known.get(h512)
        added = False
        if isinstance(ver_obj, dict):
            files = ver_obj.get("files") or []
            matched = next((f for f in files if isinstance(f, dict) and (f.get("hashes") or {}).get("sha512") == h512), None)
            if matched and matched.get("url") and _host_allowed(matched["url"], ALLOWED_MRPACK_HOSTS):
                h1 = (matched.get("hashes") or {}).get("sha1") or _sha1_of(p)
                index_files.append({
                    "path": "mods/" + (matched.get("filename") or p.name),
                    "hashes": {"sha1": h1, "sha512": h512},
                    "env": {"client": "required", "server": "optional"},
                    "downloads": [matched["url"]],
                    "fileSize": int(matched.get("size") or p.stat().st_size),
                })
                added = True
        if not added:
            overrides.append(p)

    deps = {"minecraft": str(mc_version)}
    if fabric_loader_version:
        deps["fabric-loader"] = str(fabric_loader_version)

    index_doc = {
        "formatVersion": 1,
        "game": "minecraft",
        "versionId": datetime.datetime.now().strftime("%Y.%m.%d-%H%M"),
        "name": pack_name or ("MCNX Pack %s" % mc_version),
        "summary": "Modpack exportado pelo MCNX para Minecraft %s." % mc_version,
        "files": index_files,
        "dependencies": deps,
    }

    tmp = out_path.with_name(out_path.name + ".tmp")
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("modrinth.index.json", json.dumps(index_doc, indent=2))
            for ov in overrides:
                zf.write(str(ov), arcname="overrides/mods/" + ov.name)
        os.replace(str(tmp), str(out_path))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    return {"path": out_path, "referenced": len(index_files), "embedded": len(overrides)}


def install_mrpack(mrpack_path, dest_mods_dir, log=None, progress_cb=None, scan_fn=None):
    """Instala um arquivo .mrpack do Modrinth validando SHA-512 e scanner local.

    Retorna dict {name, mc_version, installed_jars, skipped}.
    """
    p = Path(mrpack_path)
    dest_mods = Path(dest_mods_dir)
    dest_mods.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(p, "r") as zf:
        if "modrinth.index.json" not in zf.namelist():
            raise ValueError("Arquivo .mrpack inválido (sem modrinth.index.json).")
        index = json.loads(zf.read("modrinth.index.json").decode("utf-8"))
        pack_name = str(index.get("name") or p.stem)
        deps = index.get("dependencies") or {}
        mc_ver = str(deps.get("minecraft") or "")
        files = [f for f in (index.get("files") or []) if isinstance(f, dict)]

        # Filtra apenas arquivos de mods cliente
        mod_entries = []
        for f in files:
            rel = str(f.get("path") or "").replace("\\", "/")
            env = f.get("env") or {}
            if str(env.get("client") or "").lower() == "unsupported":
                continue
            if rel.startswith("mods/") and rel.lower().endswith(".jar") and "/" not in rel[5:]:
                mod_entries.append(f)

        installed = []
        skipped = 0
        total = len(mod_entries)
        done = 0

        def _dl_one(entry):
            fname = Path(entry["path"]).name
            hashes = entry.get("hashes") or {}
            exp512 = str(hashes.get("sha512") or "").lower()
            exp1 = str(hashes.get("sha1") or "").lower()
            dst = dest_mods / fname
            if not _is_within(dst, dest_mods):
                raise RuntimeError("Nome inseguro no mrpack: %s" % fname)
            if dst.is_file() and exp512 and _sha512_of(dst) == exp512:
                return dst
            urls = [u for u in (entry.get("downloads") or []) if _host_allowed(u, ALLOWED_MRPACK_HOSTS)]
            if not urls:
                raise RuntimeError("Sem URL HTTPS permitida para %s" % fname)
            raw = mcnx.http(urls[0], as_json=False, timeout=180, max_bytes=MAX_MRPACK_FILE)
            if exp512 and hashlib.sha512(raw).hexdigest() != exp512:
                raise RuntimeError("SHA-512 invalido para %s" % fname)
            if exp1 and hashlib.sha1(raw).hexdigest() != exp1:
                raise RuntimeError("SHA-1 invalido para %s" % fname)
            if scan_fn is not None:
                scan_fn(raw, fname)
            elif mcnx_scan is not None:
                res = mcnx_scan.scan_jar_bytes(raw, fname)
                if res.get("blocked"):
                    raise RuntimeError("Bloqueado pela verificacao de seguranca: %s" % fname)
            mcnx._atomic_write_bytes(dst, raw)
            return dst

        if mod_entries:
            with ThreadPoolExecutor(max_workers=4) as pool:
                futs = {pool.submit(_dl_one, e): e for e in mod_entries}
                for fut in as_completed(futs):
                    done += 1
                    if progress_cb:
                        try:
                            progress_cb(done, total, Path(futs[fut]["path"]).name)
                        except Exception:
                            pass
                    try:
                        installed.append(fut.result())
                    except Exception as exc:
                        skipped += 1
                        if log:
                            log("  mrpack pulou %s: %s" % (Path(futs[fut]["path"]).name, exc))

        # Extrai tambem jars em overrides/mods/ (se existirem) passando pelo scanner
        for info in zf.infolist():
            if info.is_dir():
                continue
            nm = info.filename.replace("\\", "/")
            if nm.startswith("overrides/mods/") and nm.lower().endswith(".jar") and "/" not in nm[len("overrides/mods/"):]:
                fname = Path(nm).name
                if info.file_size > MAX_MRPACK_FILE:
                    skipped += 1
                    continue
                raw = zf.read(info)
                try:
                    if scan_fn is not None:
                        scan_fn(raw, fname)
                    elif mcnx_scan is not None:
                        res = mcnx_scan.scan_jar_bytes(raw, fname)
                        if res.get("blocked"):
                            skipped += 1
                            continue
                    dst = dest_mods / fname
                    if _is_within(dst, dest_mods):
                        mcnx._atomic_write_bytes(dst, raw)
                        installed.append(dst)
                except Exception:
                    skipped += 1

    return {"name": pack_name, "mc_version": mc_ver, "installed_jars": installed, "skipped": skipped}


# --------------------------------------------------------------------------- #
# 6. Crash Reports & Perfis
# --------------------------------------------------------------------------- #
def latest_crash_report(mc_dir, max_age_sec=600):
    cdir = Path(mc_dir) / "crash-reports"
    if not cdir.is_dir():
        return None
    best = None
    now = time.time()
    try:
        for p in cdir.glob("crash-*.txt"):
            mt = p.stat().st_mtime
            if max_age_sec and (now - mt) > max_age_sec:
                continue
            if best is None or mt > best[0]:
                best = (mt, p)
    except Exception:
        return None
    return best[1] if best else None


def build_support_summary(log_text, mc_dir=None, redact_fn=None):
    """Monta um resumo limpo e seguro (sem tokens) para colar em suporte/Discord."""
    lines = [l for l in str(log_text or "").splitlines() if l.strip()]
    tail = "\n".join(lines[-45:])
    parts = ["=== MCNX — Resumo de Diagnóstico ===", tail]
    if mc_dir:
        cr = latest_crash_report(mc_dir, max_age_sec=900)
        if cr:
            try:
                cr_txt = cr.read_text(encoding="utf-8", errors="replace")[:2500]
                parts.append("\n=== Último crash-report (%s) ===\n%s" % (cr.name, cr_txt))
            except Exception:
                pass
    out = "\n".join(parts)
    if redact_fn:
        out = redact_fn(out)
    return out

# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""Suporte oficial ao loader NeoForge no MCNX (1.20.2+):
descoberta de versoes na Maven oficial (maven.neoforged.net), download do instalador
com verificacao SHA-256/SHA-1, instalacao headless (--installClient) e gerenciamento
isolado de mods NeoForge (Modrinth com SHA-512 + scanner de seguranca)."""

import hashlib
import json
import re
import shutil
import subprocess
import time
import urllib.parse
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import mcnx
import mcnx_core
import mcnx_mods

MAVEN_HOST = "maven.neoforged.net"
VERSIONS_API = "https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge"
INSTALLER_BASE = "https://maven.neoforged.net/releases/net/neoforged/neoforge"
MAX_INSTALLER_BYTES = 80 * 1024 * 1024  # 80 MB

_versions_cache = {"ts": 0.0, "versions": []}
_CACHE_TTL_SEC = 900.0  # 15 min
_SAFE_NF_VER_RE = re.compile(r"^[0-9]+(?:\.[0-9]+){2,3}(?:-[A-Za-z0-9._-]+)?$")


def _is_allowed_maven_url(url):
    try:
        u = urllib.parse.urlsplit(str(url or ""))
        return u.scheme == "https" and (u.hostname or "").lower() == MAVEN_HOST
    except Exception:
        return False


def mc_to_neoforge_prefix(mc_version):
    """Mapeia versao do Minecraft para o prefixo NeoForge correspondente.
    Exemplos: 1.20.4 -> '20.4.', 1.21 -> '21.0.', 1.21.4 -> '21.4.'.
    Retorna None para versoes anteriores a 1.20.2 (sem suporte NeoForge)."""
    v = str(mc_version or "").strip()
    m = re.match(r"^1\.(\d+)(?:\.(\d+))?$", v)
    if m:
        minor = int(m.group(1))
        patch = int(m.group(2) or 0)
        if minor < 20 or (minor == 20 and patch < 2):
            return None
        return "%d.%d." % (minor, patch)
    m2 = re.match(r"^(\d{2,})\.(\d+)(?:\.(\d+))?$", v)
    if m2:
        maj = int(m2.group(1))
        mn = int(m2.group(2))
        return "%d.%d." % (maj, mn)
    return None


def _ver_sort_key(nf_ver):
    is_stable = 1 if "-" not in nf_ver else 0
    core = nf_ver.split("-", 1)[0]
    nums = []
    for part in core.split("."):
        try:
            nums.append(int(part))
        except ValueError:
            nums.append(0)
    while len(nums) < 4:
        nums.append(0)
    return (nums[0], nums[1], nums[2], is_stable, nums[3], nf_ver)


def fetch_all_neoforge_versions(force=False, timeout=20):
    now = time.time()
    if not force and _versions_cache["versions"] and (now - _versions_cache["ts"]) < _CACHE_TTL_SEC:
        return list(_versions_cache["versions"])
    if not _is_allowed_maven_url(VERSIONS_API):
        raise RuntimeError("URL da Maven NeoForge nao permitida")
    data = mcnx.http(VERSIONS_API, timeout=timeout)
    vers = data.get("versions") if isinstance(data, dict) else []
    clean = [str(v).strip() for v in (vers or []) if isinstance(v, str) and _SAFE_NF_VER_RE.match(v.strip())]
    _versions_cache["ts"] = now
    _versions_cache["versions"] = clean
    return list(clean)


def list_neoforge_versions(mc_version, allow_beta=True, force=False):
    """Lista builds NeoForge compativeis com mc_version, mais recente e estavel primeiro."""
    prefix = mc_to_neoforge_prefix(mc_version)
    if not prefix:
        return []
    all_vers = fetch_all_neoforge_versions(force=force)
    matches = [v for v in all_vers if v.startswith(prefix)]
    if not allow_beta:
        stable = [v for v in matches if "-" not in v]
        if stable:
            matches = stable
    matches.sort(key=_ver_sort_key, reverse=True)
    return matches


def find_neoforge_profile(mc_version):
    """Retorna o ID do perfil neoforge-* ja instalado e pronto para mc_version, ou None."""
    prefix = mc_to_neoforge_prefix(mc_version)
    cands = []
    for item in mcnx.installed_versions():
        iid = str(item.get("id") or "")
        if not iid.startswith("neoforge-") or not mcnx_core.is_ready(item):
            continue
        nf_ver = iid[len("neoforge-"):]
        matched = False
        try:
            vjson = mcnx.load_version_json(mcnx.MC_DIR, iid)
            if str(vjson.get("inheritsFrom") or "") == str(mc_version):
                matched = True
        except Exception:
            pass
        if not matched and prefix and nf_ver.startswith(prefix):
            matched = True
        if matched:
            cands.append((nf_ver, iid))
    if not cands:
        return None
    cands.sort(key=lambda pair: _ver_sort_key(pair[0]), reverse=True)
    return cands[0][1]


def _ensure_launcher_profiles():
    """O instalador oficial do NeoForge exige launcher_profiles.json dentro de .minecraft."""
    lp = mcnx.MC_DIR / "launcher_profiles.json"
    if not lp.exists():
        mcnx.ensure_dir(mcnx.MC_DIR)
        mcnx_core._atomic_write_text(lp, json.dumps({"profiles": {}, "settings": {}}, indent=2))


def _verify_installer_checksum(installer_url, raw, log=None):
    """Valida SHA-256 (ou fallback SHA-1) oficial publicado na Maven NeoForged (fail-closed)."""
    for algo, ext, expected_len in (("sha256", ".sha256", 64), ("sha1", ".sha1", 40)):
        sum_url = installer_url + ext
        if not _is_allowed_maven_url(sum_url):
            continue
        try:
            text = mcnx.http(sum_url, as_json=False, timeout=20, max_bytes=1024).decode("ascii", errors="ignore").strip()
            expected = text.split()[0].lower() if text else ""
            if len(expected) == expected_len and all(c in "0123456789abcdef" for c in expected):
                actual = hashlib.new(algo, raw).hexdigest().lower()
                if actual != expected:
                    raise RuntimeError("Checksum %s do instalador NeoForge nao confere." % algo.upper())
                if log:
                    log("Instalador NeoForge verificado (%s: %s...)." % (algo.upper(), actual[:12]))
                return algo, actual
        except RuntimeError:
            raise
        except Exception:
            continue
    raise RuntimeError("Nao foi possivel validar o checksum oficial do instalador NeoForge.")


def install_neoforge(mc_version, java_path=None, log=None):
    """Baixa, verifica e instala o NeoForge oficial para mc_version (headless --installClient)."""
    if not mcnx_core._is_safe_version(mc_version):
        raise RuntimeError("Versao invalida: %r" % (mc_version,))
    prefix = mc_to_neoforge_prefix(mc_version)
    if not prefix:
        raise RuntimeError("NeoForge suporta Minecraft 1.20.2 ou superior (versao selecionada: %s)." % mc_version)
    vers = list_neoforge_versions(mc_version)
    if not vers:
        raise RuntimeError("Nenhuma versao oficial do NeoForge encontrada para Minecraft %s." % mc_version)
    nf_ver = vers[0]
    if not _SAFE_NF_VER_RE.match(nf_ver):
        raise RuntimeError("Versao NeoForge invalida: %r" % (nf_ver,))

    installer_url = "%s/%s/neoforge-%s-installer.jar" % (INSTALLER_BASE, nf_ver, nf_ver)
    if not _is_allowed_maven_url(installer_url):
        raise RuntimeError("URL do instalador NeoForge fora da allowlist oficial.")

    if log:
        log("Baixando instalador oficial NeoForge %s (MC %s)..." % (nf_ver, mc_version))
    raw = mcnx.http(installer_url, as_json=False, timeout=180, max_bytes=MAX_INSTALLER_BYTES)
    _verify_installer_checksum(installer_url, raw, log=log)

    # Valida que e um arquivo JAR/ZIP integro antes de executar
    try:
        with zipfile.ZipFile(mcnx_core.io.BytesIO(raw)) as zf:
            if "install_profile.json" not in zf.namelist():
                raise RuntimeError("Instalador NeoForge sem install_profile.json.")
    except RuntimeError:
        raise
    except Exception:
        raise RuntimeError("Instalador NeoForge corrompido.")

    cache_dir = mcnx.ensure_dir(mcnx.HOME / "cache" / "neoforge-installers")
    inst_path = cache_dir / ("neoforge-%s-installer.jar" % nf_ver)
    mcnx._atomic_write_bytes(inst_path, raw)
    _ensure_launcher_profiles()

    java_exe = str(java_path or mcnx.find_java(None, mcnx.MC_DIR))
    if log:
        log("Executando instalador NeoForge %s em segundo plano..." % nf_ver)
    cmd = [java_exe, "-jar", str(inst_path), "--installClient", str(mcnx.MC_DIR)]
    creation = 0x08000000  # CREATE_NO_WINDOW
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cache_dir),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=300,
            creationflags=creation,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("Instalacao do NeoForge excedeu o tempo limite (5 min).")
    finally:
        try:
            inst_path.unlink()
        except OSError:
            pass

    if proc.returncode != 0:
        out_tail = (proc.stdout or b"").decode("utf-8", errors="replace")[-400:].strip()
        raise RuntimeError("Instalador NeoForge falhou (codigo %s): %s" % (proc.returncode, out_tail))

    installed_id = find_neoforge_profile(mc_version)
    if not installed_id:
        expected_id = "neoforge-" + nf_ver
        vjson = mcnx.MC_DIR / "versions" / expected_id / (expected_id + ".json")
        if vjson.is_file():
            installed_id = expected_id
    if not installed_id:
        raise RuntimeError("NeoForge %s nao gerou perfil valido em versions/." % nf_ver)
    if log:
        log("NeoForge instalado: %s" % installed_id)
    return installed_id


# --------------------------------------------------------------------------- #
# Pasta isolada de mods NeoForge por versao (Mods Ver/<ver>/_neoforge/)
# --------------------------------------------------------------------------- #
def mods_dir(mc_version):
    if not mcnx_core._is_safe_version(mc_version):
        raise ValueError("Versao invalida: %r" % (mc_version,))
    d = mcnx_core.ARCHIVE_ROOT / mc_version / "_neoforge"
    if not mcnx_core._is_within(d, mcnx_core.ARCHIVE_ROOT):
        raise ValueError("Caminho NeoForge invalido")
    return d


def list_neoforge_jars(mc_version):
    d = mods_dir(mc_version)
    if not d.is_dir() or mcnx_core._is_symlink_or_reparse(d):
        return []
    return sorted(
        f for f in d.iterdir()
        if f.is_file() and f.suffix.lower() == ".jar" and not mcnx_core._is_symlink_or_reparse(f)
    )


def _dedupe_neoforge_dir(nf_dir, log=None):
    """Remove versoes duplicadas do mesmo modId na pasta NeoForge, mantendo o jar mais recente."""
    by_id = {}
    for jf in sorted(nf_dir.glob("*.jar"), key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True):
        if jf.is_symlink():
            continue
        try:
            mid = _neoforge_mod_id_from_bytes(jf.read_bytes())
        except Exception:
            mid = None
        if not mid:
            continue
        if mid in by_id:
            try:
                jf.unlink()
                if log:
                    log("  Duplicata NeoForge removida: %s (mantido %s)." % (jf.name, by_id[mid].name))
            except OSError:
                pass
        else:
            by_id[mid] = jf


def sync_neoforge_mods_to_root(mc_version, log=None):
    """Guarda mods que estejam em .minecraft/mods no arquivo da versao atual e ativa
    somente os mods NeoForge de mc_version na raiz, sem misturar com mods Fabric."""
    nf_dir = mods_dir(mc_version)
    nf_dir.mkdir(parents=True, exist_ok=True)
    mcnx_core.MODS_ROOT.mkdir(parents=True, exist_ok=True)

    st = mcnx_core.load_state()
    cur = st.get("current") or ""
    cur_is_nf = bool(st.get("current_loader") == "neoforge")

    # Se havia algo na raiz de outro loader ou outra versao, guarda com seguranca
    root_files = list(mcnx_core.root_jars().values())
    if root_files and (cur != mc_version or not cur_is_nf):
        if cur and mcnx_core._is_safe_version(cur):
            stash_dir = mods_dir(cur) if cur_is_nf else (mcnx_core.ARCHIVE_ROOT / cur)
            stash_dir.mkdir(parents=True, exist_ok=True)
            for jf in root_files:
                dst = stash_dir / jf.name
                try:
                    if not dst.exists():
                        shutil.copy2(str(jf), str(dst))
                except OSError:
                    pass
        for jf in root_files:
            try:
                jf.unlink()
            except OSError:
                pass
    elif cur == mc_version and cur_is_nf:
        # Sincroniza apenas mods manuais novos da raiz (nao traz de volta versoes antigas do mesmo modId)
        existing_ids = set()
        for ef in list_neoforge_jars(mc_version):
            try:
                mid = _neoforge_mod_id_from_bytes(ef.read_bytes())
                if mid:
                    existing_ids.add(mid)
            except Exception:
                pass
        for jf in root_files:
            dst = nf_dir / jf.name
            if dst.exists():
                continue
            try:
                rmid = _neoforge_mod_id_from_bytes(jf.read_bytes())
                if rmid and rmid in existing_ids:
                    continue
                shutil.copy2(str(jf), str(dst))
                if rmid:
                    existing_ids.add(rmid)
            except OSError:
                pass

    _dedupe_neoforge_dir(nf_dir, log=log)

    # Limpa raiz e aplica os jars NeoForge da versao
    for jf in list(mcnx_core.root_jars().values()):
        try:
            jf.unlink()
        except OSError:
            pass

    applied = 0
    for jf in list_neoforge_jars(mc_version):
        try:
            mcnx_core._scan_jar_or_raise(jf, jf.name, log or (lambda _m: None), "neoforge " + jf.name)
            shutil.copy2(str(jf), str(mcnx_core.MODS_ROOT / jf.name))
            applied += 1
        except Exception as exc:
            if log:
                log("  Mod NeoForge ignorado (%s): %s" % (jf.name, exc))

    st["current"] = mc_version
    st["current_loader"] = "neoforge"
    mcnx_core.save_state(st)
    if log:
        log("Mods NeoForge prontos para %s (%d ativos)." % (mc_version, applied))
    return applied


NEOFORGE_CURATED = [
    "sodium",
    "lithium",
    "ferrite-core",
    "entityculling",
]
_NF_OPT_STAMP = ".mcnx-nf-opt-stamp.json"
_NF_OPT_TTL_SEC = 6 * 3600  # 6 horas


def ensure_neoforge_optimizations(mc_version, log=None, allow_pre=False, progress_cb=None):
    """Baixa os 4 mods essenciais de otimizacao NeoForge (Sodium, Lithium, FerriteCore,
    Entity Culling) na primeira abertura ou apos 6h, sem travar o launch se algum faltar."""
    log_fn = log or (lambda _m: None)
    nf_dir = mods_dir(mc_version)
    nf_dir.mkdir(parents=True, exist_ok=True)
    stamp_path = nf_dir / _NF_OPT_STAMP
    try:
        if stamp_path.is_file():
            st = json.loads(stamp_path.read_text(encoding="utf-8"))
            if (
                isinstance(st, dict)
                and st.get("version") == mc_version
                and int(st.get("schema") or 0) >= 2
                and (time.time() - float(st.get("ts") or 0)) < _NF_OPT_TTL_SEC
            ):
                log_fn("Otimizacoes NeoForge da %s ja conferidas recentemente." % mc_version)
                return []
    except Exception:
        pass

    slugs = list(NEOFORGE_CURATED)
    log_fn("Verificando %d mods essenciais de otimizacao NeoForge para %s..." % (len(slugs), mc_version))
    installed = []
    done = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {
            pool.submit(download_neoforge_mod, s, mc_version, nf_dir, log_fn, allow_pre): s
            for s in slugs
        }
        for fut in as_completed(futs):
            slug = futs[fut]
            done += 1
            if progress_cb:
                try:
                    progress_cb(done, len(slugs), slug)
                except Exception:
                    pass
            try:
                res = fut.result()
                if res:
                    installed.append(Path(res))
            except Exception as exc:
                log_fn("  %s (NeoForge): pulado (%s)" % (slug, exc))

    try:
        mcnx_core._atomic_write_text(
            stamp_path,
            json.dumps({"schema": 2, "version": mc_version, "ts": time.time(), "slugs": slugs}, indent=2),
        )
    except Exception:
        pass
    return installed


def _neoforge_mod_id_from_bytes(raw):
    try:
        with zipfile.ZipFile(mcnx_core.io.BytesIO(raw)) as zf:
            names = set(zf.namelist())
            for tp in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
                if tp in names:
                    txt = zf.read(tp).decode("utf-8", errors="replace")
                    m = re.search(r'modId\s*=\s*["\']([A-Za-z0-9_-]{2,64})["\']', txt)
                    if m:
                        return m.group(1).strip().lower()
    except Exception:
        pass
    return None


def download_neoforge_mod(slug, game_version, dest_dir=None, log=None, allow_pre=False):
    """Baixa a build NeoForge mais recente do Modrinth com verificacao SHA-512 e scan de seguranca."""
    log_fn = log or (lambda _m: None)
    if not mcnx_core._slug_ok(slug):
        log_fn("  %s: slug invalido — ignorado." % (slug,))
        return False
    if not mcnx_core._is_safe_version(game_version):
        return False
    qpath = "/project/%s/version?loaders=%s&game_versions=%s" % (
        urllib.parse.quote(slug, safe=""),
        urllib.parse.quote(json.dumps(["neoforge"]), safe=""),
        urllib.parse.quote(json.dumps([game_version]), safe=""),
    )
    vers = mcnx_mods.api(qpath)
    if not isinstance(vers, list) or not vers:
        log_fn("  %s: nenhuma build NeoForge para %s no Modrinth." % (slug, game_version))
        return False
    chosen = None
    channels = ("release", "beta", "alpha") if allow_pre else ("release",)
    for ch in channels:
        bucket = [v for v in vers if isinstance(v, dict) and v.get("version_type") == ch]
        if bucket:
            # Sempre pega a build mais recente (date_published ISO) para compatibilidade com NeoForge novo
            bucket.sort(key=lambda v: str(v.get("date_published") or ""), reverse=True)
            chosen = bucket[0]
            break
    if not chosen:
        return False
    finfo = mcnx_mods.primary_file(chosen)
    if not finfo:
        return False
    ok, why = mcnx_core._mod_file_info_ok(finfo)
    if not ok:
        log_fn("  %s: download recusado (%s)." % (slug, why))
        return False
    target_dir = Path(dest_dir) if dest_dir else mods_dir(game_version)
    if not (mcnx_core._is_within(target_dir, mcnx_core.ARCHIVE_ROOT) or mcnx_core._is_within(target_dir, mcnx_core.MODS_ROOT)):
        raise RuntimeError("Pasta de destino NeoForge invalida")
    target_dir.mkdir(parents=True, exist_ok=True)
    fname = Path(str(finfo["filename"])).name
    if not mcnx_core._is_safe_jar_name(fname):
        return False
    dest = target_dir / fname
    exp512 = str((finfo.get("hashes") or {}).get("sha512") or "").lower()
    if dest.is_file() and exp512 and not dest.is_symlink() and mcnx_core._sha512_cached(dest) == exp512:
        log_fn("  Mod NeoForge ja em dia: %s." % fname)
        return dest
    raw = mcnx.http(finfo["url"], headers=mcnx_mods.UA, as_json=False, timeout=300)
    if not exp512 or hashlib.sha512(raw).hexdigest().lower() != exp512:
        raise RuntimeError("SHA-512 invalido para %s" % fname)
    mcnx_core._scan_jar_or_raise(raw, fname, log_fn, "neoforge " + fname)
    new_mid = _neoforge_mod_id_from_bytes(raw)
    if new_mid:
        for old in target_dir.glob("*.jar"):
            if old.name != fname and not old.is_symlink():
                try:
                    if _neoforge_mod_id_from_bytes(old.read_bytes()) == new_mid:
                        old.unlink()
                        log_fn("  %s: versao antiga substituida (%s)" % (slug, old.name))
                except Exception:
                    pass
    mcnx._atomic_write_bytes(dest, raw)
    log_fn("  Mod NeoForge instalado: %s (SHA-512 OK)." % fname)
    return dest

#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_profiles.py - Perfis isolados por versao, rastreador leve de tempo jogado
e detector de mod culpado em crashes (cura em 1 clique).
"""

import json
import os
import re
import shutil
import threading
import time
import zipfile
from pathlib import Path

import mcnx
import mcnx_core

DEFAULT_PROFILE_ID = "default"
_LOCK = threading.RLock()


def _profiles_file():
    return mcnx.HOME / "profiles.json"


def _playtime_file():
    return mcnx.HOME / "playtime.json"


def _atomic_write_json(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(str(tmp), str(p))


def _load_json_dict(path):
    p = Path(path)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def sanitize_profile_id(name):
    slug = re.sub(r"[^a-z0-9_-]+", "-", str(name or "").strip().lower()).strip("-_")
    if not slug or slug in (DEFAULT_PROFILE_ID, "_conflitos", "_desativados", "_profiles"):
        slug = "perfil"
    return slug[:36]


def profile_mods_dir(version, profile_id=DEFAULT_PROFILE_ID):
    """Pasta de armazenamento dos mods de um perfil da versao."""
    if not mcnx_core._is_safe_version(version):
        raise ValueError("Versão inválida.")
    pid = str(profile_id or DEFAULT_PROFILE_ID).strip().lower()
    base_dir = mcnx_core.ARCHIVE_ROOT / version
    if pid == DEFAULT_PROFILE_ID:
        return base_dir
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,35}", pid):
        raise ValueError("ID de perfil inválido.")
    return base_dir / "_profiles" / pid


def _read_profiles_data():
    data = _load_json_dict(_profiles_file())
    if not isinstance(data.get("versions"), dict):
        data["versions"] = {}
    return data


def _ver_entry(data, version):
    vmap = data["versions"].setdefault(version, {})
    if not isinstance(vmap.get("items"), list):
        vmap["items"] = []
    if not vmap.get("active"):
        vmap["active"] = DEFAULT_PROFILE_ID
    return vmap


def list_profiles(version, lang="pt"):
    """Lista os perfis da versao (sempre incluindo o perfil Padrao primeiro)."""
    with _LOCK:
        data = _read_profiles_data()
        vmap = data["versions"].get(version) or {}
        active = str(vmap.get("active") or DEFAULT_PROFILE_ID)
        items = list(vmap.get("items") or [])
    default_name = "Padrão" if str(lang).lower().startswith("pt") else "Default"
    out = []

    def _count_jars(pdir):
        try:
            if not pdir.is_dir():
                return 0
            return sum(1 for f in pdir.iterdir() if f.is_file() and f.suffix.lower() == ".jar")
        except OSError:
            return 0

    def_dir = profile_mods_dir(version, DEFAULT_PROFILE_ID) if mcnx_core._is_safe_version(version) else None
    out.append({
        "id": DEFAULT_PROFILE_ID,
        "name": default_name,
        "builtin": True,
        "active": active == DEFAULT_PROFILE_ID,
        "mod_count": _count_jars(def_dir) if def_dir else 0,
        "playtime_sec": get_playtime(version, DEFAULT_PROFILE_ID).get("seconds", 0),
    })
    seen = {DEFAULT_PROFILE_ID}
    for it in items:
        if not isinstance(it, dict):
            continue
        pid = str(it.get("id") or "").strip().lower()
        if not pid or pid in seen:
            continue
        seen.add(pid)
        pdir = profile_mods_dir(version, pid) if mcnx_core._is_safe_version(version) else None
        out.append({
            "id": pid,
            "name": str(it.get("name") or pid)[:40],
            "builtin": False,
            "active": active == pid,
            "mod_count": _count_jars(pdir) if pdir else 0,
            "playtime_sec": get_playtime(version, pid).get("seconds", 0),
        })
    if not any(x["active"] for x in out):
        out[0]["active"] = True
    return out


def get_active_profile(version):
    with _LOCK:
        data = _read_profiles_data()
        vmap = data["versions"].get(version) or {}
        pid = str(vmap.get("active") or DEFAULT_PROFILE_ID).strip().lower()
        if pid == DEFAULT_PROFILE_ID:
            return DEFAULT_PROFILE_ID
        valid = {str(x.get("id") or "").lower() for x in (vmap.get("items") or []) if isinstance(x, dict)}
        return pid if pid in valid else DEFAULT_PROFILE_ID


def create_profile(version, name, copy_from_active=False):
    """Cria um perfil isolado para a versao (opcionalmente copiando os mods atuais)."""
    if not mcnx_core._is_safe_version(version):
        raise ValueError("Versão inválida.")
    clean_name = str(name or "").strip()[:40]
    if not clean_name:
        raise ValueError("Informe um nome para o perfil.")
    base_id = sanitize_profile_id(clean_name)
    with _LOCK:
        data = _read_profiles_data()
        vmap = _ver_entry(data, version)
        existing_ids = {DEFAULT_PROFILE_ID} | {
            str(x.get("id") or "").lower() for x in vmap["items"] if isinstance(x, dict)
        }
        pid = base_id
        n = 2
        while pid in existing_ids:
            pid = "%s-%d" % (base_id[:30], n)
            n += 1
        dest = profile_mods_dir(version, pid)
        dest.mkdir(parents=True, exist_ok=True)
        if copy_from_active:
            cur_pid = get_active_profile(version)
            src = profile_mods_dir(version, cur_pid)
            if src.is_dir():
                for f in src.iterdir():
                    if f.is_file() and f.suffix.lower() == ".jar":
                        shutil.copy2(str(f), str(dest / f.name))
        vmap["items"].append({"id": pid, "name": clean_name, "created_at": int(time.time())})
        _atomic_write_json(_profiles_file(), data)
    return {"id": pid, "name": clean_name, "dir": str(dest)}


def delete_profile(version, profile_id):
    pid = str(profile_id or "").strip().lower()
    if pid == DEFAULT_PROFILE_ID:
        raise ValueError("O perfil Padrão não pode ser excluído.")
    with _LOCK:
        data = _read_profiles_data()
        vmap = _ver_entry(data, version)
        was_active = (vmap.get("active") == pid)
        vmap["items"] = [x for x in vmap["items"] if isinstance(x, dict) and str(x.get("id") or "").lower() != pid]
        if was_active:
            vmap["active"] = DEFAULT_PROFILE_ID
        _atomic_write_json(_profiles_file(), data)
    pdir = profile_mods_dir(version, pid)
    if pdir.is_dir():
        shutil.rmtree(str(pdir), ignore_errors=True)
    if was_active:
        activate_profile_mods(version, DEFAULT_PROFILE_ID)
    return True


def _stash_root_mods_to(dest_dir):
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    moved = 0
    if mcnx_core.MODS_ROOT.is_dir():
        for f in list(mcnx_core.MODS_ROOT.iterdir()):
            if f.is_file() and f.suffix.lower() == ".jar":
                shutil.move(str(f), str(dest / f.name))
                moved += 1
    return moved


def activate_profile_mods(version, profile_id, log=None):
    """Troca os mods da raiz (.minecraft/mods) de forma segura para o perfil selecionado."""
    if not mcnx_core._is_safe_version(version):
        raise ValueError("Versão inválida.")
    pid = str(profile_id or DEFAULT_PROFILE_ID).strip().lower()
    with _LOCK:
        data = _read_profiles_data()
        vmap = _ver_entry(data, version)
        prev_pid = str(vmap.get("active") or DEFAULT_PROFILE_ID).strip().lower()
        valid = {DEFAULT_PROFILE_ID} | {
            str(x.get("id") or "").lower() for x in vmap["items"] if isinstance(x, dict)
        }
        if pid not in valid:
            raise ValueError("Perfil não encontrado.")

        state = mcnx_core.load_state()
        cur_ver = str(state.get("current") or "")
        # Salva mods atualmente na raiz no perfil/versao que estava ativo
        if cur_ver and mcnx_core._is_safe_version(cur_ver):
            prev_save_pid = prev_pid if cur_ver == version else get_active_profile(cur_ver)
            _stash_root_mods_to(profile_mods_dir(cur_ver, prev_save_pid))
        elif mcnx_core.MODS_ROOT.is_dir():
            _stash_root_mods_to(profile_mods_dir(version, prev_pid))

        # Restaura os mods do perfil alvo para a raiz
        src_dir = profile_mods_dir(version, pid)
        src_dir.mkdir(parents=True, exist_ok=True)
        mcnx_core.MODS_ROOT.mkdir(parents=True, exist_ok=True)
        restored = []
        for f in sorted(src_dir.iterdir()):
            if f.is_file() and f.suffix.lower() == ".jar":
                shutil.copy2(str(f), str(mcnx_core.MODS_ROOT / f.name))
                restored.append(f.name)

        vmap["active"] = pid
        _atomic_write_json(_profiles_file(), data)
        state["current"] = version
        state["activated"] = restored
        mcnx_core.save_state(state)
        if log:
            log("Perfil '%s' ativado para %s (%d mods)." % (pid, version, len(restored)))
    return {"profile": pid, "mod_count": len(restored)}


# --------------------------------------------------------------------------- #
# Tempo jogado (leve, gravado apenas quando o processo do jogo encerra)
# --------------------------------------------------------------------------- #
def _pt_key(version, profile_id=DEFAULT_PROFILE_ID):
    return "%s::%s" % (str(version or ""), str(profile_id or DEFAULT_PROFILE_ID))


def record_playtime(version, seconds, profile_id=DEFAULT_PROFILE_ID):
    sec = int(max(0, round(float(seconds or 0))))
    if sec < 5 or not version:
        return None
    with _LOCK:
        data = _load_json_dict(_playtime_file())
        key = _pt_key(version, profile_id)
        rec = data.get(key) if isinstance(data.get(key), dict) else {}
        rec["seconds"] = int(rec.get("seconds") or 0) + sec
        rec["sessions"] = int(rec.get("sessions") or 0) + 1
        rec["last_played"] = int(time.time())
        data[key] = rec
        _atomic_write_json(_playtime_file(), data)
        return dict(rec)


def get_playtime(version, profile_id=DEFAULT_PROFILE_ID):
    with _LOCK:
        data = _load_json_dict(_playtime_file())
        rec = data.get(_pt_key(version, profile_id))
        if isinstance(rec, dict):
            return {
                "seconds": int(rec.get("seconds") or 0),
                "sessions": int(rec.get("sessions") or 0),
                "last_played": int(rec.get("last_played") or 0),
            }
        return {"seconds": 0, "sessions": 0, "last_played": 0}


def format_playtime(seconds, lang="pt"):
    sec = int(max(0, seconds or 0))
    if sec <= 0:
        return ""
    mins = sec // 60
    if mins < 1:
        return "< 1 min"
    if mins < 60:
        return "%d min" % mins
    hrs = mins // 60
    rem = mins % 60
    if rem == 0:
        return "%dh" % hrs
    return "%dh %dm" % (hrs, rem)


# --------------------------------------------------------------------------- #
# Crash-fix em 1 clique: identifica mod .jar culpado no log e desativa com seguranca
# --------------------------------------------------------------------------- #
_SYSTEM_MOD_IDS = {
    "minecraft", "java", "fabricloader", "fabric-loader", "fabric", "fabric-api",
    "mixinextras", "cloth-config", "modmenu", "neoforge", "forge", "fml",
}


def _scan_mod_id_map(mods_dir):
    """Mapeia mod_id (lowercase) -> filename.jar lendo fabric.mod.json e neoforge.mods.toml."""
    id_map = {}
    mdir = Path(mods_dir)
    if not mdir.is_dir():
        return id_map
    for f in sorted(mdir.iterdir()):
        if not f.is_file() or f.suffix.lower() != ".jar":
            continue
        id_map[f.stem.lower()] = f.name
        try:
            with zipfile.ZipFile(f, "r") as zf:
                names = set(zf.namelist())
                if "fabric.mod.json" in names:
                    meta = json.loads(zf.read("fabric.mod.json").decode("utf-8", errors="replace"))
                    mid = str(meta.get("id") or "").strip().lower()
                    if mid:
                        id_map[mid] = f.name
                    nm = str(meta.get("name") or "").strip().lower()
                    if nm and len(nm) >= 3:
                        id_map[nm] = f.name
                for toml_path in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
                    if toml_path in names:
                        txt = zf.read(toml_path).decode("utf-8", errors="replace")
                        for tm in re.finditer(r'modId\s*=\s*["\']([A-Za-z0-9_-]{2,64})["\']', txt):
                            mid = tm.group(1).strip().lower()
                            if mid:
                                id_map[mid] = f.name
                        break
        except Exception:
            pass
    return id_map


def detect_culprit_mod(log_text_or_path, mods_dir=None):
    """Analisa log de crash/Fabric e retorna {jar, mod_id, reason} do mod mais provavel, ou None."""
    mdir = Path(mods_dir) if mods_dir else mcnx_core.MODS_ROOT
    if not mdir.is_dir():
        return None
    text = ""
    if isinstance(log_text_or_path, Path) or (
        isinstance(log_text_or_path, str) and len(log_text_or_path) < 400 and Path(log_text_or_path).is_file()
    ):
        try:
            raw = Path(log_text_or_path).read_bytes()
            text = raw[-65536:].decode("utf-8", errors="replace")
        except Exception:
            return None
    else:
        text = str(log_text_or_path or "")
    if not text:
        return None

    id_map = _scan_mod_id_map(mdir)
    if not id_map:
        return None

    # 1. Mencao direta a um arquivo .jar no log
    jar_names = {f.name.lower(): f.name for f in mdir.iterdir() if f.is_file() and f.suffix.lower() == ".jar"}
    for m in re.finditer(r"([A-Za-z0-9._+-]+\.jar)", text):
        cand = m.group(1).lower()
        if cand in jar_names:
            return {"jar": jar_names[cand], "mod_id": Path(jar_names[cand]).stem, "reason": "jar_mentioned"}

    # 2. Padroes classicos do Fabric Loader, NeoForge/FML e Mixin
    patterns = [
        r"(?:from|in|of)\s+mod\s+['\"`]?([a-z0-9_-]{2,48})['\"`]?",
        r"Mod\s+['\"]([a-z0-9_-]{2,48})['\"]",
        r"mod\s+'([a-z0-9_-]{2,48})'\s+(?:requires|breaks|conflicts|is incompatible)",
        r"Mod\s+([a-z0-9_-]{2,48})\s+(?:failed|requires|has failed)",
        r"Failure\s+message:[^\n]*?\(([a-z0-9_-]{2,48})\)",
        r"MixinApplyError[^\n]*?(?:from|in)\s+([a-z0-9_-]{2,48})\.mixins\.json",
        r"([a-z0-9_-]{2,48})\.mixins\.json",
    ]
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            mid = m.group(1).lower()
            if mid in _SYSTEM_MOD_IDS:
                continue
            if mid in id_map:
                return {"jar": id_map[mid], "mod_id": mid, "reason": "fabric_trace"}
    return None


def disable_culprit_mod(version, jar_name, profile_id=None, log=None):
    """Desativa o mod culpado movendo-o para _desativados na raiz e no perfil ativo."""
    fname = Path(str(jar_name or "")).name
    if not fname or not fname.lower().endswith(".jar") or fname != str(jar_name):
        raise ValueError("Nome de mod inválido.")
    pid = profile_id or get_active_profile(version)
    disabled_dir = mcnx_core.ARCHIVE_ROOT / version / "_desativados"
    disabled_dir.mkdir(parents=True, exist_ok=True)
    moved_any = False

    root_jar = mcnx_core.MODS_ROOT / fname
    if root_jar.is_file():
        shutil.move(str(root_jar), str(disabled_dir / fname))
        moved_any = True

    pdir = profile_mods_dir(version, pid)
    prof_jar = pdir / fname
    if prof_jar.is_file():
        if moved_any:
            prof_jar.unlink(missing_ok=True)
        else:
            shutil.move(str(prof_jar), str(disabled_dir / fname))
            moved_any = True

    nf_jar = mcnx_core.ARCHIVE_ROOT / version / "_neoforge" / fname
    if nf_jar.is_file():
        if moved_any:
            nf_jar.unlink(missing_ok=True)
        else:
            shutil.move(str(nf_jar), str(disabled_dir / fname))
            moved_any = True

    if not moved_any:
        raise FileNotFoundError("Mod %s não encontrado na pasta ativa." % fname)

    # Invalida stamp de verificacao de mods para revalidar limpo
    try:
        mcnx_core.MODS_VERIFY_STAMP_FILE.unlink(missing_ok=True)
    except OSError:
        pass
    if log:
        log("Mod %s desativado e movido para %s." % (fname, disabled_dir))
    return {"ok": True, "jar": fname, "backup": str(disabled_dir / fname)}

#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
mcnx_modpacks.py - Busca e instalacao em 1 clique de Modpacks (.mrpack) do Modrinth
em perfis isolados, com validacao SHA-512 e scanner anti-stealer local.
"""

import hashlib
import json
import urllib.parse
from pathlib import Path

import mcnx
import mcnx_core
import mcnx_profiles
import mcnx_scan
import mcnx_v3

MODRINTH_API = "https://api.github.com"  # unused placeholder guard
MODRINTH_SEARCH = "https://api.modrinth.com/v2/search"
MODRINTH_PROJECT_VERSIONS = "https://api.modrinth.com/v2/project/%s/version"
ALLOWED_MRPACK_HOSTS = {"cdn.modrinth.com", "cdn-raw.modrinth.com"}


def search_modpacks(query="", mc_version=None, limit=18, fetcher=None, sort_by="downloads", loader="fabric"):
    """Busca modpacks no Modrinth compativeis com a versao e loader (aceita query vazia)."""
    q = str(query or "").strip()
    cat = "neoforge" if str(loader or "").lower() == "neoforge" else "fabric"
    facets = [["project_type:modpack"], ["categories:" + cat]]
    if mc_version and mcnx_core._is_safe_version(mc_version):
        facets.append(["versions:%s" % mc_version])
    idx = str(sort_by or "downloads").lower()
    if idx not in ("downloads", "relevance", "newest", "updated"):
        idx = "downloads"
    if not q and idx == "relevance":
        idx = "downloads"
    params = {
        "limit": str(max(1, min(30, int(limit or 18)))),
        "index": idx,
        "facets": json.dumps(facets),
    }
    if q:
        params["query"] = q
    url = MODRINTH_SEARCH + "?" + urllib.parse.urlencode(params)
    data = fetcher(url) if fetcher else mcnx.http(
        url, headers={"User-Agent": "MCNX/%s" % getattr(mcnx, "LAUNCHER_VERSION", "1.1.0")},
        timeout=15, as_json=True,
    )
    hits = []
    for h in (data or {}).get("hits") or []:
        if not isinstance(h, dict):
            continue
        pid = str(h.get("project_id") or h.get("slug") or "")
        if not pid:
            continue
        hits.append({
            "id": pid,
            "slug": str(h.get("slug") or pid),
            "title": str(h.get("title") or pid),
            "description": str(h.get("description") or "")[:180],
            "author": str(h.get("author") or ""),
            "downloads": int(h.get("downloads") or 0),
            "icon_url": str(h.get("icon_url") or ""),
            "source": "modrinth",
            "ptype": "modpack",
            "versions": list(h.get("versions") or [])[-6:],
        })
    return hits


def _pick_mrpack_file(versions_list):
    for v in versions_list or []:
        if not isinstance(v, dict):
            continue
        for f in v.get("files") or []:
            if not isinstance(f, dict):
                continue
            fname = str(f.get("filename") or "")
            url = str(f.get("url") or "")
            if fname.lower().endswith(".mrpack") and url.startswith("https://"):
                host = (urllib.parse.urlparse(url).hostname or "").lower()
                if host in ALLOWED_MRPACK_HOSTS:
                    hashes = f.get("hashes") or {}
                    return {
                        "version_name": str(v.get("version_number") or v.get("name") or ""),
                        "game_versions": list(v.get("game_versions") or []),
                        "filename": fname,
                        "url": url,
                        "sha512": str(hashes.get("sha512") or "").lower(),
                        "sha1": str(hashes.get("sha1") or "").lower(),
                    }
    return None


def install_modpack_from_modrinth(project_id, mc_version, title=None, log=None, progress_cb=None,
                                  fetcher=None, raw_fetcher=None):
    """Baixa o .mrpack oficial do Modrinth (SHA-512), cria um perfil isolado e instala os mods."""
    pid = str(project_id or "").strip()
    if not pid or "/" in pid or ".." in pid:
        raise ValueError("ID de modpack inválido.")
    params = {"loaders": json.dumps(["fabric"])}
    if mc_version and mcnx_core._is_safe_version(mc_version):
        params["game_versions"] = json.dumps([mc_version])
    url = (MODRINTH_PROJECT_VERSIONS % urllib.parse.quote(pid, safe="")) + "?" + urllib.parse.urlencode(params)
    versions = fetcher(url) if fetcher else mcnx.http(
        url, headers={"User-Agent": "MCNX/%s" % getattr(mcnx, "LAUNCHER_VERSION", "1.1.0")},
        timeout=20, as_json=True,
    )
    picked = _pick_mrpack_file(versions)
    if not picked:
        raise RuntimeError("Nenhum pacote .mrpack Fabric disponível para Minecraft %s." % (mc_version or ""))

    if progress_cb:
        progress_cb(0.05, "Baixando %s…" % picked["filename"])

    raw = raw_fetcher(picked["url"]) if raw_fetcher else mcnx.http(
        picked["url"], as_json=False, timeout=120, max_bytes=120 * 1024 * 1024
    )
    if picked["sha512"] and hashlib.sha512(raw).hexdigest().lower() != picked["sha512"]:
        raise RuntimeError("SHA-512 inválido para %s." % picked["filename"])
    if picked["sha1"] and hashlib.sha1(raw).hexdigest().lower() != picked["sha1"]:
        raise RuntimeError("SHA-1 inválido para %s." % picked["filename"])

    tmp_dir = mcnx.ensure_dir(mcnx.HOME / "tmp")
    mrpack_path = tmp_dir / Path(picked["filename"]).name
    mrpack_path.write_bytes(raw)

    target_ver = mc_version if (mc_version and mcnx_core._is_safe_version(mc_version)) else (
        picked["game_versions"][0] if picked["game_versions"] else ""
    )
    if not target_ver or not mcnx_core._is_safe_version(target_ver):
        raise RuntimeError("Versão de Minecraft não identificada no modpack.")

    prof_name = str(title or pid).strip()[:36]
    prof = mcnx_profiles.create_profile(target_ver, prof_name, copy_from_active=False)
    dest_mods = Path(prof["dir"])

    def _scan_raw(jar_bytes, fname):
        res = mcnx_scan.scan_jar_bytes(jar_bytes, fname)
        if not res.get("safe", True):
            raise RuntimeError("Scanner bloqueou %s (%s)." % (fname, ", ".join(res.get("reasons") or [])))

    try:
        info = mcnx_v3.install_mrpack(
            mrpack_path,
            dest_mods,
            log=log,
            progress_cb=(lambda done, tot, nm: progress_cb(0.10 + 0.85 * (done / max(1, tot)), nm)) if progress_cb else None,
            scan_fn=_scan_raw,
        )
        mcnx_profiles.activate_profile_mods(target_ver, prof["id"], log=log)
        return {
            "ok": True,
            "profile": prof,
            "version": target_ver,
            "name": info.get("name") or prof_name,
            "installed_count": len(info.get("installed_jars") or []),
            "skipped": int(info.get("skipped") or 0),
        }
    finally:
        try:
            mrpack_path.unlink(missing_ok=True)
        except OSError:
            pass

# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""WP8: CurseForge como segunda fonte de busca/instalacao de mods.

Usa a API oficial (https://api.curseforge.com/v1, exige chave em MCNX_CF_API_KEY)
ou o espelho publico da mesma API (https://api.curse.tools/v1, sem chave).
Mesmos paths/JSON; nada e persistido em disco aqui.
"""
import hashlib
import io
import json
import os
import re
import urllib.parse
import zipfile

import mcnx

UA = {"User-Agent": "MCNX-Mods/1.0 (Minecraft sem launcher)", "Accept": "application/json"}
OFFICIAL_BASE = "https://api.curseforge.com/v1"
PROXY_BASE = "https://api.curse.tools/v1"
GAME_ID = 432
CLASS_MODS = 6
LOADER_FABRIC = 4
LOADER_NEOFORGE = 6
CDN_HOSTS = ("edge.forgecdn.net", "mediafilez.forgecdn.net", "media.forgecdn.net")
SOURCE = "curseforge"
MAX_JAR_BYTES = 200 * 1024 * 1024

# relationType do CurseForge -> dependency_type interno (formato Modrinth/GUI)
# 6 (Include) = dependencia embutida no proprio jar, nao obrigatoria (fica pulada pelo BFS)
CF_REL = {1: "embedded", 2: "optional", 3: "required", 4: "skip", 5: "incompatible", 6: "embedded"}

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_VERSION_RE = re.compile(r"^\d+\.\d+(\.\d+)?$")
_SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
_MD5_RE = re.compile(r"^[0-9a-f]{32}$")
_BAD_NAME_CHARS = set('<>:"|?*')
_SAFE_NAME_MAX = 180
_logged_base = [None]


class VerificationError(RuntimeError):
    pass


def _api_key():
    key = os.environ.get("MCNX_CF_API_KEY")
    if isinstance(key, str) and key.strip():
        return key.strip()
    return ""


def api(path):
    """GET na API do CurseForge (oficial com chave; senao espelho publico api.curse.tools)."""
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError("path invalido")
    key = _api_key()
    base = OFFICIAL_BASE if key else PROXY_BASE
    if _logged_base[0] != base:
        _logged_base[0] = base
        try:
            mcnx.log("CurseForge: usando API %s." % (
                "oficial (api.curseforge.com)" if key else "espelho publico (api.curse.tools)"))
        except Exception:
            pass
    headers = dict(UA)
    if key:
        headers["x-api-key"] = key
    return mcnx.http(base + path, headers=headers)


def _int_nonneg(v):
    if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
        return v
    return 0


def verify_project(mod, slug=None):
    """Valida o Mod cru da API: mod aprovado, distribuivel e com slug seguro."""
    if not isinstance(mod, dict):
        raise VerificationError("projeto invalido")
    if mod.get("gameId") != GAME_ID:
        raise VerificationError("gameId diferente de %d" % GAME_ID)
    if mod.get("classId") != CLASS_MODS:
        raise VerificationError("classId diferente de %d (nao e mod)" % CLASS_MODS)
    if mod.get("status") != 4:
        raise VerificationError("projeto com status %r" % (mod.get("status"),))
    if mod.get("allowModDistribution") is not True:
        raise VerificationError("distribuicao do mod nao permitida")
    if mod.get("isAvailable") is False:
        raise VerificationError("projeto indisponivel")
    mid = mod.get("id")
    if not isinstance(mid, int) or isinstance(mid, bool) or mid <= 0:
        raise VerificationError("id invalido")
    mslug = mod.get("slug")
    if not isinstance(mslug, str) or not _SLUG_RE.match(mslug):
        raise VerificationError("slug invalido")
    if slug is not None and mslug != slug:
        raise VerificationError("slug divergente do projeto")
    return True


def _safe_jar_name(name):
    """Mesma regra do GUI (_is_safe_jar_name): .jar simples, sem caminho/chars proibidos."""
    if not isinstance(name, str) or not name or len(name) > _SAFE_NAME_MAX or len(name) <= 4:
        return False
    if not name.lower().endswith(".jar"):
        return False
    if "/" in name or "\\" in name or ":" in name or name in (".", "..") or ".." in name:
        return False
    if any(ord(c) < 32 or c in _BAD_NAME_CHARS for c in name):
        return False
    return True


def _url_ok(url):
    if not isinstance(url, str) or not url:
        return False
    try:
        u = urllib.parse.urlparse(url)
    except Exception:
        return False
    if u.scheme != "https":
        return False
    host = (u.hostname or "").lower()
    if not host:
        return False
    return host in CDN_HOSTS


def file_info_ok(fi):
    """Valida o 'primary file' normalizado {filename,url,size,hashes:{sha1,md5}}."""
    if not isinstance(fi, dict):
        return False, "arquivo sem metadados"
    if not _safe_jar_name(fi.get("filename")):
        return False, "nome de arquivo remoto invalido"
    if not _url_ok(fi.get("url")):
        return False, "origem do arquivo nao permitida"
    size = fi.get("size")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0 or size > MAX_JAR_BYTES:
        return False, "tamanho publicado invalido"
    hashes = fi.get("hashes")
    if not isinstance(hashes, dict):
        return False, "hashes ausentes"
    sha1 = hashes.get("sha1")
    if not isinstance(sha1, str) or not _SHA1_RE.match(sha1):
        return False, "sha1 ausente ou invalido"
    md5 = hashes.get("md5") or ""
    if md5 and (not isinstance(md5, str) or not _MD5_RE.match(md5)):
        return False, "md5 invalido"
    return True, ""


def _file_hashes(file):
    out = {"sha1": "", "md5": ""}
    hs = file.get("hashes") if isinstance(file, dict) else None
    if not isinstance(hs, list):
        return out
    for h in hs:
        if not isinstance(h, dict):
            continue
        val = h.get("value")
        if not isinstance(val, str):
            continue
        algo = h.get("algo")
        if algo == 1:
            out["sha1"] = val.lower()
        elif algo == 2:
            out["md5"] = val.lower()
    return out


def file_ok(file):
    """Valida um File cru da API (/mods/{id}/files) antes de escolher/baixar."""
    if not isinstance(file, dict):
        return False, "arquivo invalido"
    if file.get("isAvailable") is False:
        return False, "arquivo indisponivel"
    if file.get("fileStatus") not in (4, 10, 11):
        return False, "fileStatus %r" % (file.get("fileStatus"),)
    if file.get("releaseType") not in (1, 2, 3):
        return False, "releaseType %r" % (file.get("releaseType"),)
    if not _safe_jar_name(file.get("fileName")):
        return False, "fileName invalido"
    ln = file.get("fileLength")
    if not isinstance(ln, int) or isinstance(ln, bool) or ln <= 0 or ln > MAX_JAR_BYTES:
        return False, "fileLength invalido"
    hs = _file_hashes(file)
    if not _SHA1_RE.match(hs["sha1"]):
        return False, "sha1 ausente ou invalido"
    if hs["md5"] and not _MD5_RE.match(hs["md5"]):
        return False, "md5 invalido"
    if not _url_ok(file.get("downloadUrl")):
        return False, "downloadUrl invalido"
    gv = file.get("gameVersions")
    if not isinstance(gv, list) or not all(isinstance(x, str) for x in gv):
        return False, "gameVersions invalido"
    return True, ""


def release_type(file):
    """1=release, 2=beta, 3=alpha; outro -> 'unknown'."""
    rt = file.get("releaseType") if isinstance(file, dict) else None
    return {1: "release", 2: "beta", 3: "alpha"}.get(rt, "unknown")


def version_obj(file, mod=None):
    """Normaliza um File do CurseForge no formato interno do GUI (compativel com Modrinth)."""
    hs = _file_hashes(file)
    deps = []
    raw_deps = file.get("dependencies")
    if isinstance(raw_deps, list):
        for dep in raw_deps:
            if not isinstance(dep, dict):
                continue
            mid = dep.get("modId")
            if not isinstance(mid, int) or isinstance(mid, bool) or mid <= 0:
                continue
            rel = CF_REL.get(dep.get("relationType"))
            if not rel:
                continue
            deps.append({"project_id": str(mid), "version_id": None, "dependency_type": rel})
    gv = file.get("gameVersions")
    return {
        "source": SOURCE,
        "id": str(file.get("id")),
        "version_number": str(file.get("displayName") or file.get("fileName") or file.get("id")),
        "version_type": release_type(file),
        "downloads": _int_nonneg(file.get("downloadCount")),
        "game_versions": list(gv) if isinstance(gv, list) else [],
        "loaders": ["fabric"],
        "dependencies": deps,
        "files": [{
            "filename": file.get("fileName"),
            "url": file.get("downloadUrl"),
            "size": file.get("fileLength"),
            "hashes": {"sha1": hs["sha1"], "md5": hs["md5"]},
            "primary": True,
        }],
        "date_published": file.get("fileDate"),
    }


def files_path(mod_id, game_version, loader="fabric"):
    """Path da listagem de arquivos do mod (Fabric ou NeoForge, 50 por pagina, pagina 0)."""
    mid = int(mod_id)
    ltype = LOADER_NEOFORGE if str(loader or "").lower() == "neoforge" else LOADER_FABRIC
    qs = urllib.parse.urlencode({
        "gameVersion": game_version,
        "modLoaderType": ltype,
        "pageSize": 50,
        "index": 0,
    })
    return "/mods/%d/files?%s" % (mid, qs)


def pick_file_from_list(files, game_version, allow_pre=None, loader="fabric"):
    """Escolhe o arquivo Fabric/NeoForge da versao exata: release primeiro (beta/alpha so com allow_pre),
    o mais recente (fileDate ISO) dentro do canal escolhido. None se nao houver."""
    if not isinstance(files, list):
        return None
    loader_tag = "NeoForge" if str(loader or "").lower() == "neoforge" else "Fabric"
    ok = []
    for f in files:
        okf, _why = file_ok(f)
        if not okf:
            continue
        gv = f.get("gameVersions") or []
        if game_version not in gv or loader_tag not in gv:
            continue
        ok.append(f)
    if not ok:
        return None
    kinds = ("release", "beta", "alpha") if allow_pre else ("release",)
    for kind in kinds:
        bucket = [f for f in ok if release_type(f) == kind]
        if bucket:
            return sorted(bucket, key=lambda f: str(f.get("fileDate") or ""), reverse=True)[0]
    return None


def pick_file(mod_id, game_version, allow_pre=None, loader="fabric"):
    """GET /mods/{id}/files e escolhe o arquivo (ver pick_file_from_list)."""
    data = api(files_path(mod_id, game_version, loader=loader))
    files = data.get("data") if isinstance(data, dict) else data
    return pick_file_from_list(files, game_version, allow_pre, loader=loader)


def primary_file(vobj):
    files = vobj.get("files") if isinstance(vobj, dict) else None
    if not isinstance(files, list) or not files:
        return None
    f = files[0]
    return f if isinstance(f, dict) else None


def verify_file(file_info, raw_bytes, loader="fabric"):
    """Confere file_info_ok, SHA-1 (obrigatorio), MD5 (se presente), tamanho e metadados do loader."""
    ok, why = file_info_ok(file_info)
    if not ok:
        raise VerificationError(why or "arquivo invalido")
    if not isinstance(raw_bytes, (bytes, bytearray)):
        raise VerificationError("conteudo invalido")
    raw = bytes(raw_bytes)
    hashes = file_info.get("hashes") or {}
    expected = str(hashes.get("sha1") or "").lower()
    actual = hashlib.sha1(raw).hexdigest().lower()
    if actual != expected:
        raise VerificationError("SHA-1 nao confere (%s != %s)" % (actual[:12], expected[:12]))
    expected_md5 = str(hashes.get("md5") or "").lower()
    if expected_md5:
        actual_md5 = hashlib.md5(raw).hexdigest().lower()
        if actual_md5 != expected_md5:
            raise VerificationError("MD5 nao confere (%s != %s)" % (actual_md5[:12], expected_md5[:12]))
    size = file_info.get("size")
    if size and len(raw) != int(size):
        raise VerificationError("tamanho diverge do publicado")
    limit = 2 * 1024 * 1024
    is_nf = str(loader or "").lower() == "neoforge"
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            names = set(zf.namelist())
            if is_nf:
                toml_name = "META-INF/neoforge.mods.toml" if "META-INF/neoforge.mods.toml" in names else (
                    "META-INF/mods.toml" if "META-INF/mods.toml" in names else None
                )
                if not toml_name:
                    raise VerificationError("jar sem META-INF/neoforge.mods.toml (nao e mod NeoForge)")
                info = zf.getinfo(toml_name)
                if (info.file_size or 0) > limit:
                    raise VerificationError("mods.toml grande demais")
                with zf.open(info) as fh:
                    tdata = fh.read(limit + 1)
                if not tdata or len(tdata) > limit or b"modId" not in tdata:
                    raise VerificationError("mods.toml invalido")
            else:
                if "fabric.mod.json" not in names:
                    raise VerificationError("jar sem fabric.mod.json (nao e mod Fabric)")
                try:
                    info = zf.getinfo("fabric.mod.json")
                    declared = int(info.file_size) if info.file_size is not None else 0
                except Exception:
                    raise VerificationError("fabric.mod.json invalido")
                if declared > limit:
                    raise VerificationError("fabric.mod.json grande demais")
                try:
                    with zf.open(info) as fh:
                        data = fh.read(limit + 1)
                except Exception:
                    raise VerificationError("fabric.mod.json invalido")
                if data is None or len(data) > limit:
                    raise VerificationError("fabric.mod.json grande demais")
                try:
                    meta = json.loads(data.decode("utf-8"))
                except (ValueError, UnicodeDecodeError, KeyError, TypeError, OSError):
                    raise VerificationError("fabric.mod.json invalido")
                if not isinstance(meta, dict) or meta.get("schemaVersion") is None:
                    raise VerificationError("fabric.mod.json invalido")
    except VerificationError:
        raise
    except Exception:
        raise VerificationError("arquivo nao e um zip/jar valido")
    return actual


def search_mods(query="", game_version=None, limit=12, allow_pre=None, sort_by="downloads", loader="fabric"):
    """Busca mods no CurseForge (aceita query vazia para listar populares/recentes)."""
    q = query.strip() if isinstance(query, str) else ""
    try:
        limit = int(limit)
    except Exception:
        limit = 12
    limit = max(1, min(50, limit))
    base = None
    if game_version is not None:
        gv = str(game_version)
        if not _VERSION_RE.match(gv):
            raise ValueError("game_version invalida")
        base = gv
    sby = str(sort_by or "downloads").lower()
    # CurseForge sortField: 2=Popularity, 3=LastUpdated, 6=TotalDownloads
    sort_field = 3 if sby == "newest" else (2 if sby == "relevance" else 6)
    ltype = LOADER_NEOFORGE if str(loader or "").lower() == "neoforge" else LOADER_FABRIC
    params = {
        "gameId": GAME_ID,
        "classId": CLASS_MODS,
        "modLoaderType": ltype,
        "sortField": sort_field,
        "sortOrder": "desc",
        "pageSize": limit,
        "index": 0,
    }
    if q:
        params["searchFilter"] = q
    if base is not None:
        params["gameVersion"] = base
    data = api("/mods/search?" + urllib.parse.urlencode(params))
    mods = data.get("data") if isinstance(data, dict) else None
    if not isinstance(mods, list):
        return {"hits": [], "fallback": False}
    kinds = (1, 2, 3) if allow_pre else (1,)
    hits = []
    seen = set()
    for mod in mods:
        try:
            verify_project(mod)
        except VerificationError:
            continue
        slug = mod.get("slug")
        skey = slug.lower()
        if skey in seen:
            continue
        seen.add(skey)
        available = False
        if base is not None:
            idxs = mod.get("latestFilesIndexes")
            if isinstance(idxs, list):
                for ix in idxs:
                    if (isinstance(ix, dict) and ix.get("gameVersion") == base
                            and ix.get("modLoader") == LOADER_FABRIC
                            and ix.get("releaseType") in kinds):
                        available = True
                        break
        author = ""
        authors = mod.get("authors")
        if isinstance(authors, list) and authors and isinstance(authors[0], dict):
            author = str(authors[0].get("name") or "")
        links = mod.get("links") if isinstance(mod.get("links"), dict) else {}
        hits.append({
            "slug": slug,
            "title": str(mod.get("name") or slug)[:120],
            "description": str(mod.get("summary") or "")[:400],
            "author": author[:80],
            "downloads": _int_nonneg(mod.get("downloadCount")),
            "project_id": str(mod.get("id")),
            "source": SOURCE,
            "available": available,
            "source_url": str(links.get("sourceUrl") or ""),
        })
        if len(hits) >= limit:
            break
    if base is None:
        return {"hits": hits, "fallback": False}
    if not hits:
        return {"hits": [], "fallback": False}
    return {"hits": hits, "fallback": not any(h["available"] for h in hits)}

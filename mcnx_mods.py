#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: Nexo — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
MCNX Mods - Fabric + mods de otimizacao, sem launcher.

    python mcnx_mods.py setup            instala Fabric, otimizacoes e Iris (Minecraft 26.3)
    python mcnx_mods.py list             mostra o que esta instalado
    python mcnx_mods.py install <slug>   instala um mod extra
    python mcnx_mods.py doctor           confere integridade

Regra de escolha: entre as versoes compativeis com o Minecraft alvo, pega a de
MAIOR numero de downloads. Toda versao passa por verificacao de legitimidade
antes de ser gravada (projeto aprovado, autoria, origem do arquivo e SHA-512).
"""

import argparse
import hashlib
import json
import re
import sys
import urllib.parse
import zipfile
from pathlib import Path

import mcnx

UA = {"User-Agent": "MCNX-Mods/1.0 (Minecraft sem launcher)"}
MODRINTH = "https://api.modrinth.com/v2"
CDN_HOSTS = ("cdn.modrinth.com", "cdn-raw.modrinth.com", "raw.githubusercontent.com",
             "github.com", "objects.githubusercontent.com")
MANIFEST = mcnx.HOME / "mods-manifest.json"

CURATED = [
    ("fabric-api", True),
    ("sodium", True),
    ("lithium", True),
    ("iris", True),
    ("sodium-extra", False),
    ("reeses-sodium-options", False),
    ("ferrite-core", False),
    ("krypton", False),
    ("immediatelyfast", False),
    ("entityculling", False),
    ("dynamic-fps", False),
    ("badoptimizations", False),
    ("clumps", False),
]


class VerificationError(RuntimeError):
    pass


def api(path):
    return mcnx.http(MODRINTH + path, headers=UA)


def sha512_of(path):
    h = hashlib.sha512()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_project(project, slug):
    """Recusa mods que nao parecem legitimos."""
    if project.get("status") != "approved":
        raise VerificationError("projeto '%s' com status '%s'" % (slug, project.get("status")))
    if project.get("project_type") != "mod":
        raise VerificationError("'%s' nao e um mod (tipo %s)" % (slug, project.get("project_type")))
    if not project.get("source_url"):
        raise VerificationError("'%s' sem repositorio de codigo publico" % slug)
    if project.get("slug") != slug:
        raise VerificationError("slug '%s' nao confere com o projeto '%s'" % (slug, project.get("slug")))
    return True


def pick_version(slug, game_version, loader="fabric", filter_game_version=True):
    """A versao MAIS RECENTE, preferindo release sobre beta sobre alpha.

    Correcoes e compatibilidade vem das versoes novas, entao a escolha e por
    data de publicacao - nunca por downloads acumulados (que premiam versoes
    antigas).
    """
    parts = ["/project/%s/version?" % slug]
    if filter_game_version:
        parts.append("game_versions=%s&" % urllib.parse.quote(json.dumps([game_version])))
    parts.append("loaders=%s" % urllib.parse.quote(json.dumps([loader])))
    versions = api("".join(parts))
    if not versions:
        return None
    for kind in ("release", "beta", "alpha"):
        bucket = [v for v in versions if v.get("version_type") == kind]
        if bucket:
            return sorted(bucket, key=lambda v: v.get("date_published") or "", reverse=True)[0]
    return sorted(versions, key=lambda v: v.get("date_published") or "", reverse=True)[0]


def jar_metadata(path):
    """Le fabric.mod.json de um jar instalado (versao e declaracoes de conflito)."""
    try:
        with zipfile.ZipFile(path) as zf:
            if "fabric.mod.json" not in zf.namelist():
                return None
            return json.loads(zf.read("fabric.mod.json").decode("utf-8"))
    except Exception:
        return None


def _dep_matches(dep, installed):
    """Um item de 'breaks'/'depends' casa com o mod instalado?"""
    mod_id = (dep.get("id") or "").lower()
    if mod_id not in installed:
        return None
    meta = installed[mod_id]
    current = meta.get("version") or ""
    spec = dep.get("versions") or ""
    if not spec:
        return None
    if _version_satisfies(current, spec):
        return (mod_id, meta.get("name") or mod_id, current, spec)
    return None


def _extract_number(version):
    v = (version or "").strip()
    # prefixos do Sodium/Extras: "mc26.3-0.9.2-fabric" -> "0.9.2"
    v = re.sub(r"^mc[\d.]*[-_]", "", v, flags=re.I)
    v = re.sub(r"^v", "", v, flags=re.I)
    m = re.match(r"(\d+)\.(\d+)(?:\.(\d+))?", v)
    if not m:
        m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", v)
    if not m:
        return None
    return tuple(int(g) for g in m.groups() if g is not None)


def _version_satisfies(version, spec):
    """Suporte a '>=1.12.0', '<1.0', '<=2.2.0', '0.9.3+mc26.3', '*', faixas com espaco."""
    spec = (spec or "*").strip()
    if spec in ("*", ""):
        return True
    spec = spec.replace("+mc26.3", "").replace("+26.3", "")
    version = (version or "").replace("+mc26.3", "").replace("+26.3", "")
    cur = _extract_number(version)
    if not cur:
        return False
    # '=' com sufixo tipo "=0.9.3+mc26.3" -> comparar so a parte numerica exata
    spec = re.sub(r"^=\s*", "=", spec)
    matched_any = False
    for part in re.split(r"[,\s]+", spec):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^(>=|<=|>|<|=)?\s*v?([\d.]+)", part)
        if not m:
            continue
        op = m.group(1) or "="
        target = _extract_number(m.group(2))
        if not target:
            continue
        matched_any = True
        width = max(len(cur), len(target))
        a = cur + (0,) * (width - len(cur))
        b = target + (0,) * (width - len(target))
        if op == ">=" and not a >= b:
            return False
        if op == "<=" and not a <= b:
            return False
        if op == ">" and not a > b:
            return False
        if op == "<" and not a < b:
            return False
        if op == "=" and not a == b:
            return False
    return matched_any


def _normalize_deps(field):
    """'breaks'/'depends' pode vir como dict {id: spec} ou lista [{id, versions}]."""
    out = []
    if isinstance(field, dict):
        for key, value in field.items():
            out.append({"id": key, "versions": value if isinstance(value, str) else "*"})
    elif isinstance(field, list):
        for item in field:
            if isinstance(item, dict):
                out.append({"id": item.get("id"), "versions": item.get("versions") or "*"})
            elif isinstance(item, str):
                out.append({"id": item, "versions": "*"})
    return [d for d in out if d.get("id")]


def installed_metadata(game_dir):
    """id do mod -> {name, version, breaks, depends} de tudo que esta em mods/."""
    found = {}
    mods_dir = Path(game_dir) / "mods"
    if not mods_dir.exists():
        return found
    for jar in mods_dir.glob("*.jar"):
        meta = jar_metadata(jar)
        if not meta:
            continue
        entry = {
            "name": meta.get("name") or meta.get("id"),
            "version": meta.get("version") or "",
            "breaks": _normalize_deps(meta.get("breaks")),
            "depends": _normalize_deps(meta.get("depends")),
            "file": jar.name,
        }
        for mod_id in (meta.get("provides") or []) + [meta.get("id")]:
            if mod_id:
                found[str(mod_id).lower()] = entry
    return found


# Dependencias embutidas no Fabric Loader / no jogo: nunca estao em mods/
IGNORED_DEPENDS = {"fabricloader", "minecraft", "java", "fabric", "mixinextras"}


def check_conflicts(game_dir):
    """Conflitos declarados (breaks) + dependencias nao satisfeitas."""
    installed = installed_metadata(game_dir)
    seen = set()
    conflicts = []

    for mod_id, meta in installed.items():
        for dep in meta["breaks"]:
            other_id = (dep.get("id") or "").lower()
            if other_id not in installed:
                continue
            spec = dep.get("versions") or ""
            # 'breaks: {x: N}' (None) significa "nao se aplica", nao "quebra tudo"
            if not spec or spec is None:
                continue
            other = installed[other_id]
            if not _version_satisfies(other["version"], spec):
                continue
            key = ("breaks", meta["name"], other["name"])
            if key in seen:
                continue
            seen.add(key)
            conflicts.append((meta["name"], meta["version"], other["name"],
                              other["version"], "exige %s" % spec))

    # dependencia declarada que nenhum mod instalado satisfaz
    for mod_id, meta in installed.items():
        for dep in meta["depends"]:
            dep_id = (dep.get("id") or "").lower()
            if dep_id in IGNORED_DEPENDS or dep_id.startswith("fabric-"):
                continue
            spec = dep.get("versions") or "*"
            if dep_id not in installed:
                key = ("missing", meta["name"], dep_id)
                if key in seen:
                    continue
                seen.add(key)
                conflicts.append((meta["name"], meta["version"], dep_id.upper(),
                                  "(ausente)", "exige %s" % spec))
                continue
            actual = installed[dep_id]["version"]
            if not _version_satisfies(actual, spec):
                key = ("depends", meta["name"], dep_id)
                if key in seen:
                    continue
                seen.add(key)
                conflicts.append((meta["name"], meta["version"],
                                  installed[dep_id]["name"], actual, "exige %s" % spec))

    # 'breaks' com especificacao vazia/"N" nao sao conflito real
    return [c for c in conflicts if c[4] and "exige None" not in c[4]]


def newest_version(slug, game_version, loader="fabric", filter_game_version=True):
    """A mais recente de qualquer canal (usado so para avisar no log)."""
    parts = ["/project/%s/version?" % slug]
    if filter_game_version:
        parts.append("game_versions=%s&" % urllib.parse.quote(json.dumps([game_version])))
    parts.append("loaders=%s" % urllib.parse.quote(json.dumps([loader])))
    versions = api("".join(parts))
    if not versions:
        return None
    return sorted(versions, key=lambda v: v.get("date_published") or "", reverse=True)[0]


# Mods que se integram profundamente na API do Sodium: atualizar o Sodium alem da
# versao que o Iris suporta quebra o jogo. A referencia e sempre o Iris.
SODIUM_FAMILY = ["sodium", "sodium-extra", "reeses-sodium-options"]


def max_sodium_major(game_version):
    """Maior versao do Sodium (release) para a qual existe Iris compativel."""
    # O Iris declara o suporte no texto do changelog; a fonte confiavel e o
    # campo 'dependencies' das versoes do Sodium, que listam a faixa de Iris.
    versions = api("/project/sodium/version?game_versions=%s&loaders=%s" % (
        urllib.parse.quote(json.dumps([game_version])),
        urllib.parse.quote(json.dumps(["fabric"])),
    ))
    for v in sorted(versions, key=lambda x: x.get("date_published") or "", reverse=True):
        note = (v.get("changelog") or "").lower()
        m = re.search(r"requires iris\s*>=?\s*([\d.]+)", note)
        if m:
            return v["version_number"], m.group(1)
    return None, None


def primary_file(version):
    files = version.get("files") or []
    if not files:
        return None
    for f in files:
        if f.get("primary"):
            return f
    for f in files:
        name = f.get("filename") or ""
        if name.endswith(".jar") and "sources" not in name and "dev" not in name:
            return f
    return files[0]


def verify_file(file_info, raw_bytes):
    """Confere hash publicado, origem e se o jar e um jar valido."""
    url = file_info.get("url") or ""
    host = urllib.parse.urlparse(url).hostname or ""
    if not any(host == h or host.endswith("." + h) for h in CDN_HOSTS):
        raise VerificationError("origem suspeita: %s" % host)
    expected = (file_info.get("hashes") or {}).get("sha512")
    if not expected:
        raise VerificationError("Modrinth nao publicou SHA-512 deste arquivo")
    actual = hashlib.sha512(raw_bytes).hexdigest()
    if actual != expected:
        raise VerificationError("SHA-512 nao confere (%s != %s)" % (actual[:12], expected[:12]))
    size = file_info.get("size")
    if size and len(raw_bytes) != int(size):
        raise VerificationError("tamanho diverge do publicado")
    import io
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            names = zf.namelist()
            if "fabric.mod.json" not in names:
                raise VerificationError("jar sem fabric.mod.json (nao e mod Fabric)")
            try:
                meta = json.loads(zf.read("fabric.mod.json").decode("utf-8"))
            except (ValueError, UnicodeDecodeError, KeyError, TypeError, OSError):
                raise VerificationError("fabric.mod.json invalido")
            if not isinstance(meta, dict) or meta.get("schemaVersion") is None:
                raise VerificationError("fabric.mod.json invalido")
    except zipfile.BadZipFile:
        raise VerificationError("arquivo nao e um zip/jar valido")
    return actual


def fabric_loader_versions(mc_version):
    data = mcnx.http("https://meta.fabricmc.net/v2/versions/loader/%s" % mc_version, headers=UA)
    return [entry["loader"]["version"] for entry in data]


def verify_fabric_profile(profile, mc_version):
    if profile.get("id") is None:
        raise VerificationError("perfil Fabric sem id")
    if profile.get("inheritsFrom") != mc_version:
        raise VerificationError("perfil Fabric nao herda de %s" % mc_version)
    main = profile.get("mainClass") or ""
    if not main.startswith("net.fabricmc.loader"):
        raise VerificationError("mainClass inesperada: %s" % main)
    return True


def install_fabric(mc_version, loader_version=None):
    mc_dir = Path(mcnx.MC_DIR)
    if not (mc_dir / "versions" / mc_version / (mc_version + ".json")).exists():
        raise RuntimeError("A versao base %s nao esta instalada." % mc_version)

    if not loader_version:
        candidates = fabric_loader_versions(mc_version)
        if not candidates:
            raise RuntimeError("Nenhum Fabric Loader disponivel para %s." % mc_version)
        loader_version = candidates[0]

    profile_id = "fabric-loader-%s-%s" % (loader_version, mc_version)
    target_dir = mc_dir / "versions" / profile_id
    target_json = target_dir / (profile_id + ".json")

    if target_json.exists():
        mcnx.log("  Fabric %s ja instalado (%s)" % (loader_version, profile_id))
        return profile_id

    url = "https://meta.fabricmc.net/v2/versions/loader/%s/%s/profile/json" % (mc_version, loader_version)
    profile = mcnx.http(url, headers=UA)
    verify_fabric_profile(profile, mc_version)
    profile["id"] = profile_id
    mcnx.ensure_dir(target_dir)
    target_json.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    mcnx.log("  Fabric Loader %s para %s -> %s" % (loader_version, mc_version, profile_id))
    return profile_id


def load_manifest():
    if MANIFEST.exists():
        try:
            return json.loads(MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_manifest(data):
    mcnx.ensure_dir(MANIFEST.parent)
    MANIFEST.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")


def install_mod(slug, game_dir, game_version, manifest):
    project = api("/project/" + slug)
    verify_project(project, slug)

    version = pick_version(slug, game_version)
    if not version:
        mcnx.log("  %-24s sem versao para %s" % (slug, game_version))
        return None

    file_info = primary_file(version)
    if not file_info:
        mcnx.log("  %-24s sem arquivo baixavel" % slug)
        return None

    latest = newest_version(slug, game_version)
    note = ""
    if latest and latest.get("id") != version.get("id"):
        note = "  [mais nova no Modrinth: %s/%s]" % (
            latest["version_number"], latest.get("version_type"))
    if version.get("version_type") != "release":
        note += "  [pre-release: nao existe release para esta versao do jogo]"

    dest = mcnx.ensure_dir(Path(game_dir) / "mods") / file_info["filename"]
    mcnx.log("  %-24s %-32s %s%s" % (slug, version["version_number"],
                                    _short_count(version.get("downloads")), note))

    if dest.exists():
        try:
            existing = dest.read_bytes()
            if hashlib.sha512(existing).hexdigest() == (file_info.get("hashes") or {}).get("sha512"):
                _record(manifest, slug, version, file_info, project, hashlib.sha512(existing).hexdigest())
                return dest
        except OSError:
            pass
        dest.unlink(missing_ok=True)

    raw = mcnx.http(file_info["url"], headers=UA, as_json=False, timeout=300)
    digest = verify_file(file_info, raw)
    dest.write_bytes(raw)
    _record(manifest, slug, version, file_info, project, digest)
    return dest


def _short_count(n):
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "-"
    if n >= 1_000_000:
        return "%.1fM" % (n / 1_000_000)
    if n >= 1_000:
        return "%.0fk" % (n / 1_000)
    return str(n)


def _record(manifest, slug, version, file_info, project, digest=None):
    manifest[slug] = {
        "file": file_info["filename"],
        "version": version["version_number"],
        "type": version.get("version_type"),
        "downloads": version.get("downloads"),
        # hash do que esta REALMENTE em disco, nao so o publicado
        "sha512": digest or (file_info.get("hashes") or {}).get("sha512"),
        "project_id": project.get("id"),
        "source": project.get("source_url"),
        "verified": True,
        "installed_at": mcnx.time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    save_manifest(manifest)


def verify_shader(file_info, raw_bytes):
    """Shaderpack: mesmo rigor, mas checa estrutura shaders/ em vez de fabric.mod.json."""
    url = file_info.get("url") or ""
    host = urllib.parse.urlparse(url).hostname or ""
    if not any(host == h or host.endswith("." + h) for h in CDN_HOSTS):
        raise VerificationError("origem suspeita: %s" % host)
    expected = (file_info.get("hashes") or {}).get("sha512")
    if not expected:
        raise VerificationError("Modrinth nao publicou SHA-512 do shaderpack")
    actual = hashlib.sha512(raw_bytes).hexdigest()
    if actual != expected:
        raise VerificationError("SHA-512 nao confere")
    import io
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            names = zf.namelist()
            if not any(n.startswith("shaders/") for n in names):
                raise VerificationError("zip sem pasta shaders/ (nao e shaderpack)")
    except zipfile.BadZipFile:
        raise VerificationError("arquivo nao e um zip valido")
    return actual


def install_shader(slug, game_dir, game_version, manifest):
    project = api("/project/" + slug)
    if project.get("status") != "approved":
        raise VerificationError("projeto '%s' nao aprovado" % slug)
    if project.get("project_type") != "shader":
        raise VerificationError("'%s' nao e um shaderpack" % slug)
    if not project.get("source_url"):
        raise VerificationError("'%s' sem repositorio publico" % slug)

    version = pick_version(slug, game_version, loader="iris", filter_game_version=False)
    if not version:
        mcnx.log("  %-24s sem versao publicada" % slug)
        return None
    file_info = primary_file(version)
    if not file_info:
        return None

    dest = mcnx.ensure_dir(Path(game_dir) / "shaderpacks") / file_info["filename"]
    mcnx.log("  %-24s %-30s %s" % (slug, version["version_number"],
                                  _short_count(version.get("downloads"))))

    if dest.exists():
        try:
            if hashlib.sha512(dest.read_bytes()).hexdigest() == (file_info.get("hashes") or {}).get("sha512"):
                _record_shader(manifest, slug, version, file_info, project)
                return dest
        except OSError:
            pass
        dest.unlink(missing_ok=True)

    raw = mcnx.http(file_info["url"], headers=UA, as_json=False, timeout=300)
    digest = verify_shader(file_info, raw)
    dest.write_bytes(raw)
    _record_shader(manifest, slug, version, file_info, project, digest)
    return dest


def _record_shader(manifest, slug, version, file_info, project, digest=None):
    manifest["shader:" + slug] = {
        "file": file_info["filename"],
        "version": version["version_number"],
        "downloads": version.get("downloads"),
        "sha512": digest or (file_info.get("hashes") or {}).get("sha512"),
        "project_id": project.get("id"),
        "source": project.get("source_url"),
        "kind": "shaderpack",
        "verified": True,
        "installed_at": mcnx.time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    save_manifest(manifest)


def cmd_shaders(args):
    game_dir = Path(args.game_dir) if args.game_dir else Path(mcnx.MC_DIR)
    manifest = load_manifest()
    targets = args.slugs or ["complementary-reimagined"]
    mcnx.log("Shaderpacks -> %s" % mcnx.ensure_dir(Path(game_dir) / "shaderpacks"))
    for slug in targets:
        install_shader(slug, game_dir, args.mc_version, manifest)
    mcnx.log("")
    mcnx.log("No jogo: Opcoes > Video > Shaders e escolha o pacote.")
    return 0

def cmd_setup(args):
    game_version = args.mc_version
    game_dir = Path(args.game_dir) if args.game_dir else Path(mcnx.MC_DIR)
    mcnx.log("Minecraft %s | %s" % (game_version, game_dir))
    mcnx.log("")

    mcnx.log("[1/3] Fabric Loader")
    profile_id = install_fabric(game_version, args.loader)
    mcnx.log("")

    mcnx.log("[2/3] Mods (mais baixado, verificado)")
    manifest = load_manifest()
    ok, failed = [], []
    for slug, required in CURATED:
        try:
            if install_mod(slug, game_dir, game_version, manifest):
                ok.append(slug)
        except VerificationError as exc:
            failed.append((slug, str(exc)))
            mcnx.log("  %-24s RECUSADO: %s" % (slug, exc))
            if required:
                raise
        except Exception as exc:
            failed.append((slug, str(exc)))
            mcnx.log("  %-24s falhou: %s" % (slug, exc))
            if required:
                raise
    mcnx.log("")

    mcnx.log("[3/3] Resumo")
    mcnx.log("  perfil:  %s" % profile_id)
    mcnx.log("  mods:    %d instalados, %d com problema" % (len(ok), len(failed)))
    shaders = mcnx.ensure_dir(Path(game_dir) / "shaderpacks")
    mcnx.log("  shaders: %s" % shaders)
    mcnx.log("")
    mcnx.log("Abrir: python \"%s\" launch %s" % (Path(__file__).with_name("mcnx.py"), profile_id))
    return 0


def cmd_list(args):
    manifest = load_manifest()
    if not manifest:
        mcnx.log("Nada instalado por esta ferramenta.")
        return 0
    mcnx.log("%-22s %-30s %-9s %s" % ("MOD", "VERSAO", "DOWNLOADS", "TIPO"))
    for slug in sorted(manifest):
        info = manifest[slug]
        mcnx.log("%-22s %-30s %-9s %s" % (slug, info.get("version"),
                                         _short_count(info.get("downloads")), info.get("type")))
    return 0


def cmd_install(args):
    game_dir = Path(args.game_dir) if args.game_dir else Path(mcnx.MC_DIR)
    manifest = load_manifest()
    for slug in args.slugs:
        install_mod(slug, game_dir, args.mc_version, manifest)
    return 0


def cmd_update(args):
    """Atualiza tudo para o release mais novo e remove jar orfao."""
    game_dir = Path(args.game_dir) if args.game_dir else Path(mcnx.MC_DIR)
    game_version = args.mc_version
    manifest = load_manifest()
    if not manifest:
        mcnx.log("Nada instalado por esta ferramenta. Rode 'setup' primeiro.")
        return 1

    mcnx.log("Atualizando para Minecraft %s" % game_version)
    mcnx.log("")
    changed, same, failed, blocked = [], [], [], []
    installed_meta = installed_metadata(game_dir)

    for slug in sorted(manifest):
        info = manifest[slug]
        kind = info.get("kind")
        try:
            if kind == "shaderpack":
                clean = slug.replace("shader:", "")
                version = pick_version(clean, game_version, loader="iris", filter_game_version=False)
            else:
                version = pick_version(slug, game_version)
            if not version:
                same.append((slug, info.get("version"), "sem versao para esta versao do jogo"))
                continue

            if version["version_number"] == info.get("version") and version["version_type"] == info.get("type"):
                same.append((slug, info.get("version"), ""))
                continue
            # shaderpack: se o arquivo e o mesmo, nada a fazer
            if kind == "shaderpack" and info.get("file") == (primary_file(version) or {}).get("filename"):
                same.append((slug, info.get("version"), ""))
                continue

            if args.check:
                # simula: essa versao quebraria o conjunto atual?
                candidate_meta = _meta_from_version(version) or {}
                breaks = any(
                    _normalize_deps(candidate_meta.get("breaks")) and
                    (dep.get("id") or "").lower() in installed_meta and
                    _version_satisfies(installed_meta[(dep.get("id") or "").lower()]["version"],
                                       dep.get("versions"))
                    for dep in _normalize_deps(candidate_meta.get("breaks"))
                )
                # dependencia do candidato que o conjunto atual nao satisfaz
                unmet = [
                    d.get("id") for d in _normalize_deps(candidate_meta.get("depends"))
                    if (d.get("id") or "").lower() not in IGNORED_DEPENDS
                    and not (d.get("id") or "").lower().startswith("fabric-")
                    and (d.get("id") or "").lower() in installed_meta
                    and not _version_satisfies(installed_meta[(d.get("id") or "").lower()]["version"],
                                               d.get("versions"))
                ]
                if breaks or unmet:
                    blocked.append((slug, info.get("version"), version["version_number"],
                                    "incompativel com o conjunto atual"))
                else:
                    changed.append((slug, info.get("version"), version["version_number"]))
                continue

            old_sub = "shaderpacks" if kind == "shaderpack" else "mods"
            old_path = Path(game_dir) / old_sub / info.get("file", "")
            if kind == "shaderpack" and old_path.exists() and old_path.name == manifest[slug].get("file"):
                same.append((slug, info.get("version"), ""))
                continue
            old_backup = old_path.read_bytes() if old_path.exists() else None

            if kind == "shaderpack":
                install_shader(slug.replace("shader:", ""), game_dir, game_version, manifest)
            else:
                install_mod(slug, game_dir, game_version, manifest)

            # valida IMEDIATAMENTE: se o conjunto ficou invalido, desfaz so este mod
            problems = check_conflicts(game_dir)
            if problems and not args.allow_breaking:
                new_path = Path(game_dir) / old_sub / manifest[slug]["file"]
                if new_path.exists() and new_path != old_path:
                    new_path.unlink(missing_ok=True)
                if old_backup and old_path:
                    old_path.write_bytes(old_backup)
                    manifest[slug]["file"] = info.get("file")
                    manifest[slug]["version"] = info.get("version")
                    manifest[slug]["type"] = info.get("type")
                    save_manifest(manifest)
                blocked.append((slug, info.get("version"), version["version_number"],
                                problems[0] if problems else ""))
                continue

            changed.append((slug, info.get("version"), version["version_number"]))
        except Exception as exc:
            failed.append((slug, str(exc)))

    mcnx.log("")
    if args.check:
        if changed:
            mcnx.log("Atualizacoes aplicaveis (%d):" % len(changed))
            for slug, old, new in changed:
                mcnx.log("  %-24s %s -> %s" % (slug, old, new))
            mcnx.log("")
            mcnx.log("Aplique com: python mcnx_mods.py update")
        if blocked:
            mcnx.log("")
            mcnx.log("Travadas por incompatibilidade (%d):" % len(blocked))
            for slug, old, new, _why in blocked:
                mcnx.log("  %-24s %s -> %s" % (slug, old, new))
        if not changed and not blocked:
            mcnx.log("Tudo ja esta na versao mais recente e compativel.")
        return 0

    if blocked:
        mcnx.log("Travadas por incompatibilidade com o Iris atual (%d):" % len(blocked))
        for slug, old, new, problem in blocked:
            mcnx.log("  %-22s %s -> %s  " % (slug, old, new))
            mcnx.log("    %s %s quebra %s %s" % problem[:4])
        mcnx.log("")
        mcnx.log("Nao ha release de Iris que aceite essas versoes ainda.")
        mcnx.log("Assim que o Iris lancar, 'update' aplica automaticamente.")
        mcnx.log("")

    mcnx.log("Atualizados: %d | ja atualizados: %d | travados: %d | falhas: %d"
             % (len(changed), len(same), len(blocked), len(failed)))
    for slug, old, new in changed:
        mcnx.log("  ^ %-22s %s -> %s" % (slug, old, new))
    for slug, err in failed:
        mcnx.log("  ! %-22s %s" % (slug, err))

    # jar orfao: sobrou de uma troca interrompida
    manifest = load_manifest()
    known = {i.get("file") for i in manifest.values()}
    orphans = [p for p in (Path(game_dir) / "mods").glob("*.jar") if p.name not in known]
    if orphans:
        mcnx.log("")
        mcnx.log("Arquivos nao gerenciados em mods/ (%d):" % len(orphans))
        for p in orphans[:10]:
            mcnx.log("  %s" % p.name)
    return 0


def _rollback(manifest, game_dir, game_version):
    """Resolve conflitos escolhendo a maior combinacao compativel de cada familia."""
    installed = installed_metadata(game_dir)
    iris_versions = api("/project/iris/version?game_versions=%s&loaders=%s" % (
        urllib.parse.quote(json.dumps([game_version])),
        urllib.parse.quote(json.dumps(["fabric"])),
    ))
    iris_ver = sorted([v for v in iris_versions if v.get("version_type") == "release"],
                      key=lambda v: v.get("date_published") or "", reverse=True)
    iris_num = iris_ver[0]["version_number"] if iris_ver else "?"

    all_sod = sorted([v for v in api("/project/sodium/version?game_versions=%s&loaders=%s" % (
        urllib.parse.quote(json.dumps([game_version])),
        urllib.parse.quote(json.dumps(["fabric"])),
    )) if v.get("version_type") == "release"],
        key=lambda x: x.get("date_published") or "", reverse=True)

    chosen_sod = None
    picked = {}
    for v in all_sod:
        num = v["version_number"]
        breaks_iris = any(
            (dep.get("id") or "").lower() == "iris" and _version_satisfies(iris_num, dep.get("versions"))
            for dep in _normalize_deps((_meta_from_version(v) or {}).get("breaks"))
        )
        if breaks_iris:
            continue
        # para cada mod dependente, escolhe o release mais novo que aceite este Sodium
        ok = True
        local = {}
        for slug in ("sodium-extra", "reeses-sodium-options"):
            if slug not in manifest:
                continue
            found = None
            for cand in api("/project/%s/version?game_versions=%s&loaders=%s" % (
                    slug, urllib.parse.quote(json.dumps([game_version])),
                    urllib.parse.quote(json.dumps(["fabric"])))):
                if cand.get("version_type") != "release":
                    continue
                spec = None
                for dep in _normalize_deps((_meta_from_version(cand) or {}).get("depends")):
                    if (dep.get("id") or "").lower() == "sodium":
                        spec = dep.get("versions")
                if spec is None or _version_satisfies(num, spec):
                    found = cand
                    break
            if not found:
                ok = False
                break
            local[slug] = found
        if ok:
            chosen_sod = v
            picked = local
            break

    if not chosen_sod:
        mcnx.log("  nenhuma combinacao Sodium + extras compativel com Iris %s" % iris_num)
        return False

    mcnx.log("  Sodium -> %s (ultimo release aceito por Iris %s)"
             % (chosen_sod["version_number"], iris_num))
    _force_install("sodium", chosen_sod, game_dir, manifest)
    for slug, version in picked.items():
        _force_install(slug, version, game_dir, manifest)
    return True


def _meta_from_version(version):
    f = primary_file(version)
    if not f:
        return None
    try:
        raw = mcnx.http(f["url"], headers=UA, as_json=False, timeout=180)
        return _meta_from_bytes(raw)
    except Exception:
        return None


def jar_metadata_path(version):
    """Le o fabric.mod.json de uma versao sem gravar no disco (dependencias)."""
    f = primary_file(version)
    if not f:
        return None
    try:
        raw = mcnx.http(f["url"], headers=UA, as_json=False, timeout=180)
        meta = _meta_from_bytes(raw) or {}
        dep = None
        for d in _normalize_deps(meta.get("depends")):
            if (d.get("id") or "").lower() == "sodium":
                dep = d.get("versions")
        meta["sodium_dep"] = dep
        return meta
    except Exception:
        return None


def _meta_from_bytes(raw):
    import io
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            return json.loads(zf.read("fabric.mod.json").decode("utf-8"))
    except Exception:
        return None


def _force_install(slug, version, game_dir, manifest):
    file_info = primary_file(version)
    if not file_info:
        return False
    project = api("/project/" + slug)
    dest = mcnx.ensure_dir(Path(game_dir) / "mods") / file_info["filename"]
    mcnx.log("  %-24s %s" % (slug, version["version_number"]))
    digest = None
    if dest.exists():
        digest = sha512_of(dest)
    else:
        raw = mcnx.http(file_info["url"], headers=UA, as_json=False, timeout=300)
        digest = verify_file(file_info, raw)
        dest.write_bytes(raw)
    old = manifest.get(slug, {}).get("file")
    if old and old != file_info["filename"]:
        (Path(game_dir) / "mods" / old).unlink(missing_ok=True)
    _record(manifest, slug, version, file_info, project, digest)
    return True


def cmd_doctor(args):
    game_dir = Path(args.game_dir) if args.game_dir else Path(mcnx.MC_DIR)
    manifest = load_manifest()
    problems = 0
    mcnx.log("Pasta: %s" % mcnx.ensure_dir(Path(game_dir) / "mods"))
    for slug, info in sorted(manifest.items()):
        kind = info.get("kind")
        sub = "shaderpacks" if kind == "shaderpack" else "mods"
        path = Path(game_dir) / sub / info["file"]
        label = slug.replace("shader:", "")
        if not path.exists():
            mcnx.log("  AUSENTE    %s" % label)
            problems += 1
            continue
        if sha512_of(path) != info.get("sha512"):
            mcnx.log("  CORROMPIDO %s" % label)
            problems += 1
            continue
        try:
            with zipfile.ZipFile(path) as zf:
                names = zf.namelist()
                if kind == "shaderpack":
                    if not any(n.startswith("shaders/") for n in names):
                        raise VerificationError("sem pasta shaders/")
                elif "fabric.mod.json" not in names:
                    raise VerificationError("sem fabric.mod.json")
        except Exception as exc:
            mcnx.log("  INVALIDO   %s (%s)" % (label, exc))
            problems += 1
            continue
        mcnx.log("  ok         %s %s" % (label, info.get("version")))
    mcnx.log("")
    conflicts = check_conflicts(game_dir)
    if conflicts:
        mcnx.log("CONFLITOS declarados pelos mods (%d):" % len(conflicts))
        for row in conflicts:
            mcnx.log("  %s %s  quebra  %s %s (exige: %s)" % row)
        problems += len(conflicts)
    mcnx.log("")
    mcnx.log("%d mod(s), %d problema(s)" % (len(manifest), problems))
    return 0 if problems == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mcnx_mods", description="Fabric + mods sem launcher.")
    sub = parser.add_subparsers(dest="command")

    p_setup = sub.add_parser("setup")
    p_setup.add_argument("--mc-version", default="26.3")
    p_setup.add_argument("--loader", default=None)
    p_setup.add_argument("--game-dir", default=None)
    p_setup.set_defaults(func=cmd_setup)

    p_list = sub.add_parser("list")
    p_list.set_defaults(func=cmd_list)

    p_install = sub.add_parser("install")
    p_install.add_argument("slugs", nargs="+")
    p_install.add_argument("--mc-version", default="26.3")
    p_install.add_argument("--game-dir", default=None)
    p_install.set_defaults(func=cmd_install)

    p_doctor = sub.add_parser("doctor")
    p_doctor.add_argument("--game-dir", default=None)
    p_doctor.set_defaults(func=cmd_doctor)

    p_shaders = sub.add_parser("shaders", help="instala shaderpacks para o Iris")
    p_shaders.add_argument("slugs", nargs="*")
    p_shaders.add_argument("--mc-version", default="26.3")
    p_shaders.add_argument("--game-dir", default=None)
    p_shaders.set_defaults(func=cmd_shaders)

    p_update = sub.add_parser("update", help="atualiza para o release mais novo")
    p_update.add_argument("--mc-version", default="26.3")
    p_update.add_argument("--game-dir", default=None)
    p_update.add_argument("--check", action="store_true", help="so lista o que mudaria")
    p_update.add_argument("--allow-breaking", action="store_true",
                          help="aplica mesmo com conflito declarado pelos mods")
    p_update.set_defaults(func=cmd_update)

    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        args.mc_version = "26.3"
        args.loader = None
        args.game_dir = None
        args.func = cmd_setup
    try:
        return args.func(args) or 0
    except KeyboardInterrupt:
        return 130
    except VerificationError as exc:
        mcnx.log("VERIFICACAO FALHOU: %s" % exc)
        return 2
    except Exception as exc:
        mcnx.log("ERRO: %s" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())

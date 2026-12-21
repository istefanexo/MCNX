#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""Automacao de versionamento SemVer disciplinado do MCNX.

Uso:
    python installer/bump_version.py --check
    python installer/bump_version.py patch [--dry-run]
    python installer/bump_version.py minor [--dry-run]
    python installer/bump_version.py major [--dry-run]
    python installer/bump_version.py 1.1.1 [--dry-run] [--force]
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def parse_semver(ver):
    m = SEMVER_RE.match(str(ver or "").strip())
    if not m:
        raise ValueError("Versao invalida (use X.Y.Z): %r" % (ver,))
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def read_current_version(root=ROOT):
    src = (Path(root) / "mcnx.py").read_text(encoding="utf-8")
    m = re.search(r'^LAUNCHER_VERSION\s*=\s*"(\d+\.\d+\.\d+)"', src, flags=re.MULTILINE)
    if not m:
        raise RuntimeError("LAUNCHER_VERSION nao encontrado em mcnx.py")
    return m.group(1)


def compute_next_version(current, target, allow_jump=False):
    maj, mn, pat = parse_semver(current)
    t = str(target or "").strip().lower()
    if t == "patch":
        return "%d.%d.%d" % (maj, mn, pat + 1)
    if t == "minor":
        return "%d.%d.0" % (maj, mn + 1)
    if t == "major":
        return "%d.0.0" % (maj + 1)
    nmaj, nmn, npat = parse_semver(t)
    if (nmaj, nmn, npat) <= (maj, mn, pat):
        raise ValueError("Nova versao (%s) deve ser maior que a atual (%s)." % (t, current))
    if not allow_jump:
        if nmaj > maj + 1 or (nmaj == maj and nmn > mn + 1) or (nmaj == maj + 1 and (nmn != 0 or npat != 0)):
            raise ValueError(
                "Salto grande bloqueado (%s -> %s). Suba de 1 em 1 (patch/minor) ou use --force." % (current, t)
            )
    return "%d.%d.%d" % (nmaj, nmn, npat)


def _file_specs(old_ver, new_ver):
    omaj, omn, opat = parse_semver(old_ver)
    nmaj, nmn, npat = parse_semver(new_ver)
    old_tuple = "(%d, %d, %d, 0)" % (omaj, omn, opat)
    new_tuple = "(%d, %d, %d, 0)" % (nmaj, nmn, npat)
    return [
        ("mcnx.py", [
            (r'(LAUNCHER_VERSION\s*=\s*")\d+\.\d+\.\d+(")', r"\g<1>%s\g<2>" % new_ver),
        ]),
        ("installer/MCNX.iss", [
            (r'(#define MyAppVersion ")\d+\.\d+\.\d+(")', r"\g<1>%s\g<2>" % new_ver),
            (r'(VersionInfoVersion=)\d+\.\d+\.\d+\.0', r"\g<1>%s.0" % new_ver),
            (r'(MCNX v)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
        ]),
        ("installer/version_info.txt", [
            (r'(filevers=)\(\d+,\s*\d+,\s*\d+,\s*0\)', r"\g<1>%s" % new_tuple),
            (r'(prodvers=)\(\d+,\s*\d+,\s*\d+,\s*0\)', r"\g<1>%s" % new_tuple),
            (r"(StringStruct\('FileVersion',\s*')\d+\.\d+\.\d+\.0('\))", r"\g<1>%s.0\g<2>" % new_ver),
            (r"(StringStruct\('ProductVersion',\s*')\d+\.\d+\.\d+('\))", r"\g<1>%s\g<2>" % new_ver),
        ]),
        ("installer/build_release.ps1", [
            (r'(\[string\]\$Version\s*=\s*")\d+\.\d+\.\d+(")', r"\g<1>%s\g<2>" % new_ver),
            (r'(MCNX-(?:Setup|Portable)-)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
        ]),
        ("installer/make_setup_art.py", [
            (r'(return\s+")\d+\.\d+\.\d+(")', r"\g<1>%s\g<2>" % new_ver),
        ]),
        ("web/index.html", [
            (r'(id="brand-ver">v)\d+\.\d+\.\d+(</span>)', r"\g<1>%s\g<2>" % new_ver),
        ]),
        ("README.md", [
            (r'(Version-)\d+\.\d+\.\d+(-)', r"\g<1>%s\g<2>" % new_ver),
            (r'(MCNX-(?:Setup|Portable)-)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
        ]),
        ("README.pt-BR.md", [
            (r'(Version-)\d+\.\d+\.\d+(-)', r"\g<1>%s\g<2>" % new_ver),
            (r'(MCNX-(?:Setup|Portable)-)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
        ]),
        ("packaging/scoop/mcnx.json", [
            (r'("version":\s*")\d+\.\d+\.\d+(")', r"\g<1>%s\g<2>" % new_ver),
            (r'(releases/download/v)\d+\.\d+\.\d+(/MCNX-Portable-)\d+\.\d+\.\d+(\.zip)', r"\g<1>%s\g<2>%s\g<3>" % (new_ver, new_ver)),
        ]),
        ("packaging/winget/istefanexo.MCNX.yaml", [
            (r'(PackageVersion:\s*)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
        ]),
        ("packaging/winget/istefanexo.MCNX.installer.yaml", [
            (r'(PackageVersion:\s*)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
            (r'(releases/download/v)\d+\.\d+\.\d+(/MCNX-Setup-)\d+\.\d+\.\d+(\.exe)', r"\g<1>%s\g<2>%s\g<3>" % (new_ver, new_ver)),
        ]),
        ("packaging/winget/istefanexo.MCNX.locale.en-US.yaml", [
            (r'(PackageVersion:\s*)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
            (r'(releases/tag/v)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
        ]),
        ("packaging/winget/istefanexo.MCNX.locale.pt-BR.yaml", [
            (r'(PackageVersion:\s*)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
            (r'(releases/tag/v)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
        ]),
        ("packaging/README.md", [
            (r'(MCNX-(?:Setup|Portable)-)\d+\.\d+\.\d+', r"\g<1>%s" % new_ver),
            (r'(manifests/i/istefanexo/MCNX/)\d+\.\d+\.\d+/', r"\g<1>%s/" % new_ver),
        ]),
    ]


def check_version_sync(root=ROOT):
    """Verifica se todos os arquivos rastreados batem com LAUNCHER_VERSION em mcnx.py."""
    root = Path(root)
    expected = read_current_version(root)
    maj, mn, pat = parse_semver(expected)
    mismatches = []

    checks = [
        ("installer/MCNX.iss", r'#define MyAppVersion "(\d+\.\d+\.\d+)"'),
        ("installer/MCNX.iss", r'VersionInfoVersion=(\d+\.\d+\.\d+)\.0'),
        ("installer/version_info.txt", r"StringStruct\('ProductVersion',\s*'(\d+\.\d+\.\d+)'\)"),
        ("installer/version_info.txt", r"StringStruct\('FileVersion',\s*'(\d+\.\d+\.\d+)\.0'\)"),
        ("installer/build_release.ps1", r'\[string\]\$Version\s*=\s*"(\d+\.\d+\.\d+)"'),
        ("installer/make_setup_art.py", r'return\s+"(\d+\.\d+\.\d+)"'),
        ("web/index.html", r'id="brand-ver">v(\d+\.\d+\.\d+)</span>'),
        ("README.md", r'Version-(\d+\.\d+\.\d+)-'),
        ("README.pt-BR.md", r'Version-(\d+\.\d+\.\d+)-'),
        ("packaging/winget/istefanexo.MCNX.yaml", r'PackageVersion:\s*(\d+\.\d+\.\d+)'),
        ("packaging/winget/istefanexo.MCNX.installer.yaml", r'PackageVersion:\s*(\d+\.\d+\.\d+)'),
        ("packaging/winget/istefanexo.MCNX.locale.en-US.yaml", r'PackageVersion:\s*(\d+\.\d+\.\d+)'),
        ("packaging/winget/istefanexo.MCNX.locale.pt-BR.yaml", r'PackageVersion:\s*(\d+\.\d+\.\d+)'),
    ]

    for rel, pattern in checks:
        p = root / rel
        if not p.is_file():
            mismatches.append((rel, "arquivo ausente"))
            continue
        txt = p.read_text(encoding="utf-8")
        m = re.search(pattern, txt)
        found = m.group(1) if m else None
        if found != expected:
            mismatches.append((rel, "esperado %s, encontrado %r" % (expected, found)))

    # Confere filevers tuple e Scoop JSON
    vi = (root / "installer/version_info.txt").read_text(encoding="utf-8")
    exp_tuple = "(%d, %d, %d, 0)" % (maj, mn, pat)
    if ("filevers=" + exp_tuple) not in vi or ("prodvers=" + exp_tuple) not in vi:
        mismatches.append(("installer/version_info.txt", "filevers/prodvers != %s" % exp_tuple))

    scoop = json.loads((root / "packaging/scoop/mcnx.json").read_text(encoding="utf-8"))
    if scoop.get("version") != expected:
        mismatches.append(("packaging/scoop/mcnx.json", "version=%r != %s" % (scoop.get("version"), expected)))

    return expected, mismatches


def bump_all_files(root=ROOT, new_ver=None, dry_run=False):
    root = Path(root)
    old_ver = read_current_version(root)
    changed = []
    for rel, rules in _file_specs(old_ver, new_ver):
        p = root / rel
        if not p.is_file():
            continue
        orig = p.read_text(encoding="utf-8")
        updated = orig
        for pat, repl in rules:
            updated = re.sub(pat, repl, updated)
        if updated != orig:
            changed.append(rel)
            if not dry_run:
                p.write_text(updated, encoding="utf-8")
    return old_ver, new_ver, changed


def main(argv=None):
    ap = argparse.ArgumentParser(description="MCNX SemVer version checker & bumper")
    ap.add_argument("target", nargs="?", help="patch | minor | major | X.Y.Z")
    ap.add_argument("--check", action="store_true", help="Verifica sincronizacao de versao entre arquivos")
    ap.add_argument("--dry-run", action="store_true", help="Mostra quais arquivos seriam atualizados sem gravar")
    ap.add_argument("--force", action="store_true", help="Permite salto de versao maior que +1")
    args = ap.parse_args(argv)

    if args.check or not args.target:
        ver, issues = check_version_sync(ROOT)
        if issues:
            print("VERSAO DESSINCRONIZADA (mcnx.py=%s):" % ver)
            for rel, msg in issues:
                print("  - %s: %s" % (rel, msg))
            return 1
        print("OK: todos os arquivos sincronizados na versao %s." % ver)
        return 0

    cur = read_current_version(ROOT)
    nxt = compute_next_version(cur, args.target, allow_jump=args.force)
    old_v, new_v, changed = bump_all_files(ROOT, nxt, dry_run=args.dry_run)
    prefix = "[DRY-RUN] " if args.dry_run else ""
    print("%sVersao %s -> %s (%d arquivo(s)):" % (prefix, old_v, new_v, len(changed)))
    for rel in changed:
        print("  - %s" % rel)
    if not args.dry_run:
        ver, issues = check_version_sync(ROOT)
        if issues:
            print("AVISO: arquivos ainda dessincronizados:")
            for rel, msg in issues:
                print("  - %s: %s" % (rel, msg))
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
"""Extrai a secao da versao atual de CHANGELOG.md para gerar notas limpas no GitHub Releases."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def extract_section(version, changelog_path=None):
    ver = str(version or "").strip().lstrip("v")
    p = Path(changelog_path) if changelog_path else (ROOT / "CHANGELOG.md")
    if not p.is_file():
        return ""
    text = p.read_text(encoding="utf-8")
    pat = re.compile(
        r"^##\s+\[" + re.escape(ver) + r"\][^\n]*\n(.*?)(?=^##\s+\[|\Z)",
        flags=re.MULTILINE | re.DOTALL,
    )
    m = pat.search(text)
    if not m:
        return ""
    body = m.group(1).strip()
    body = re.sub(r"\n---\s*$", "", body).strip()
    return body


def build_release_notes(tag, changelog_path=None):
    ver = str(tag or "").strip().lstrip("v")
    section = extract_section(ver, changelog_path=changelog_path)
    parts = [f"## MCNX v{ver}"]
    if section:
        parts.append(section)
    else:
        parts.append("Bug fixes, improvements, and stability updates.")
    parts.append(
        "---\n\n"
        "### Downloads\n"
        f"- **`MCNX-Setup-{ver}.exe`** — Windows Setup Wizard (EN / PT-BR, includes uninstaller)\n"
        f"- **`MCNX-Portable-{ver}.zip`** — Portable edition (extract anywhere; stores data in `./MCNX-Data/`)\n"
        "- **`SHA256SUMS.txt`** — Official SHA-256 checksums"
    )
    return "\n\n".join(parts) + "\n"


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print("Uso: python installer/extract_release_notes.py <versao> [out_file]", file=sys.stderr)
        return 2
    notes = build_release_notes(args[0])
    if len(args) >= 2:
        Path(args[1]).write_text(notes, encoding="utf-8")
    else:
        sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())

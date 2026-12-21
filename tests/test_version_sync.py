# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
"""Testes de sincronizacao e regras SemVer do MCNX (installer/bump_version.py)."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_bump():
    spec = importlib.util.spec_from_file_location("mcnx_bump_version", ROOT / "installer" / "bump_version.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestVersionSync(unittest.TestCase):
    def test_all_release_files_match_launcher_version(self):
        bv = _load_bump()
        ver, mismatches = bv.check_version_sync(ROOT)
        self.assertRegex(ver, r"^\d+\.\d+\.\d+$")
        self.assertEqual(mismatches, [], f"Arquivos fora de sincronia com {ver}: {mismatches}")

    def test_compute_next_version_rules_and_jump_guard(self):
        bv = _load_bump()
        self.assertEqual(bv.compute_next_version("1.1.0", "patch"), "1.1.1")
        self.assertEqual(bv.compute_next_version("1.1.9", "patch"), "1.1.10")
        self.assertEqual(bv.compute_next_version("1.1.4", "minor"), "1.2.0")
        self.assertEqual(bv.compute_next_version("1.2.0", "major"), "2.0.0")
        self.assertEqual(bv.compute_next_version("1.1.0", "1.1.1"), "1.1.1")
        # Bloqueia saltos exagerados (ex.: 1.1.0 -> 1.3.0) sem --force
        with self.assertRaises(ValueError):
            bv.compute_next_version("1.1.0", "1.3.0")
        with self.assertRaises(ValueError):
            bv.compute_next_version("1.1.0", "1.1.0")
        self.assertEqual(bv.compute_next_version("1.1.0", "1.3.0", allow_jump=True), "1.3.0")


if __name__ == "__main__":
    unittest.main()

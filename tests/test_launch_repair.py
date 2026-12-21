#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Reparo em segundo plano de conflitos de mods na raiz (usado pelo atalho direto)."""

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mcnx_core


def _jar(path, meta):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("fabric.mod.json", json.dumps(meta))


class TestRepairRootModConflicts(unittest.TestCase):
    def test_moves_least_dependent_jar_to_backup(self):
        with tempfile.TemporaryDirectory() as td:
            mods = Path(td) / "mods"
            archive = mods / "Mods Ver"
            mods.mkdir(parents=True)
            _jar(mods / "alpha-2.0.jar", {"schemaVersion": 1, "id": "alpha", "version": "2.0",
                                          "breaks": {"beta": "<2.0"}})
            _jar(mods / "beta-1.0.jar", {"schemaVersion": 1, "id": "beta", "version": "1.0"})
            _jar(mods / "gamma-1.0.jar", {"schemaVersion": 1, "id": "gamma", "version": "1.0",
                                          "depends": {"alpha": "*"}})
            _jar(mods / "delta-1.0.jar", {"schemaVersion": 1, "id": "delta", "version": "1.0",
                                          "depends": {"alpha": "*"}})
            logs = []
            with mock.patch.object(mcnx_core, "MODS_ROOT", mods), \
                 mock.patch.object(mcnx_core, "ARCHIVE_ROOT", archive), \
                 mock.patch.object(mcnx_core, "load_state", return_value={}), \
                 mock.patch.object(mcnx_core, "save_state"):
                conflicts = mcnx_core._find_conflicts(
                    list(mcnx_core.root_jars().values()), mcnx_core._java_major_for_version("1.21.3"))
                self.assertTrue(conflicts)
                self.assertTrue(mcnx_core.repair_root_mod_conflicts("1.21.3", logs.append))
                remaining = sorted(mcnx_core.root_jars().keys())
                self.assertEqual(remaining, ["alpha-2.0.jar", "delta-1.0.jar", "gamma-1.0.jar"])
                backup = archive / "1.21.3" / "_conflitos"
                self.assertEqual([p.name for p in backup.glob("*.jar")], ["beta-1.0.jar"])
                self.assertFalse(mcnx_core.repair_root_mod_conflicts("1.21.3", logs.append))
                self.assertTrue(any("beta-1.0.jar" in m for m in logs))


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""Selo de verificacao de mods: pula a checagem completa so quando nada mudou e dentro do TTL."""

import json
import sys
import tempfile
import time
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


class TestModsVerifyStamp(unittest.TestCase):
    def _setup(self, td):
        mods = Path(td) / "mods"
        archive = mods / "Mods Ver"
        mods.mkdir(parents=True)
        stamp = Path(td) / "stamp.json"
        _jar(mods / "alpha-1.0.jar", {"schemaVersion": 1, "id": "alpha", "version": "1.0"})
        state = {"current": "1.21.3", "activated": ["alpha-1.0.jar"], "manual_mods": {}}
        patches = [
            mock.patch.object(mcnx_core, "MODS_ROOT", mods),
            mock.patch.object(mcnx_core, "ARCHIVE_ROOT", archive),
            mock.patch.object(mcnx_core, "MODS_VERIFY_STAMP_FILE", stamp),
            mock.patch.object(mcnx_core, "load_state", side_effect=lambda: json.loads(json.dumps(state))),
            mock.patch.object(mcnx_core, "save_state"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        return mods, archive, stamp, state

    def test_valid_until_local_change_ttl_or_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            mods, archive, stamp, state = self._setup(td)
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            self.assertTrue(mcnx_core.save_mods_verify_stamp("1.21.3", ["alpha"], False, "fabric-1"))
            self.assertTrue(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            # muda allow_pre, slugs, fabric ou versao -> invalido
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], True, "fabric-1"))
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha", "beta"], False, "fabric-1"))
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-2"))
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("26.3", ["alpha"], False, "fabric-1"))
            # jar novo/alterado na raiz -> invalido
            _jar(mods / "beta-1.0.jar", {"schemaVersion": 1, "id": "beta", "version": "1.0"})
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            (mods / "beta-1.0.jar").unlink()
            self.assertTrue(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            # jar no arquivo da versao -> invalido
            (archive / "1.21.3").mkdir(parents=True, exist_ok=True)
            _jar(archive / "1.21.3" / "extra-1.jar", {"schemaVersion": 1, "id": "extra", "version": "1"})
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            (archive / "1.21.3" / "extra-1.jar").unlink()
            # estado (activated/manual/current) muda -> invalido
            state["current"] = "26.3"
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            state["current"] = "1.21.3"
            state["manual_mods"] = {"1.21.3": ["manual.jar"]}
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            state["manual_mods"] = {}
            self.assertTrue(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))
            # expira pelo TTL
            data = json.loads(stamp.read_text(encoding="utf-8"))
            data["ts"] = time.time() - mcnx_core.MODS_VERIFY_TTL - 5
            stamp.write_text(json.dumps(data), encoding="utf-8")
            self.assertFalse(mcnx_core.mods_verify_stamp_valid("1.21.3", ["alpha"], False, "fabric-1"))

    def test_no_stamp_without_root_jars(self):
        with tempfile.TemporaryDirectory() as td:
            mods, _archive, _stamp, _state = self._setup(td)
            (mods / "alpha-1.0.jar").unlink()
            self.assertFalse(mcnx_core.save_mods_verify_stamp("1.21.3", ["alpha"], False, "fabric-1"))


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""Testes de Perfis Isolados, Tempo Jogado, Crash-Fix em 1 clique e Modpacks Modrinth."""

import hashlib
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

import mcnx
import mcnx_core
import mcnx_modpacks
import mcnx_profiles


def _make_jar(path, mod_id, name=None):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("fabric.mod.json", json.dumps({
            "schemaVersion": 1, "id": mod_id, "version": "1.0.0", "name": name or mod_id,
        }))


class TestProfilesPlaytimeAndCrashFix(unittest.TestCase):
    def test_profile_isolation_and_switch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = root / "home"
            mods = root / "mc" / "mods"
            arch = mods / "Mods Ver"
            mods.mkdir(parents=True)
            _make_jar(mods / "sodium.jar", "sodium")
            state_box = {"current": "1.21.4", "activated": ["sodium.jar"]}

            with mock.patch.object(mcnx, "HOME", home), \
                 mock.patch.object(mcnx_core, "MODS_ROOT", mods), \
                 mock.patch.object(mcnx_core, "ARCHIVE_ROOT", arch), \
                 mock.patch.object(mcnx_core, "load_state", side_effect=lambda: dict(state_box)), \
                 mock.patch.object(mcnx_core, "save_state", side_effect=lambda s=None: state_box.update(s or {})):
                p = mcnx_profiles.create_profile("1.21.4", "PvP Leve", copy_from_active=False)
                self.assertEqual(p["id"], "pvp-leve")
                _make_jar(Path(p["dir"]) / "zoomify.jar", "zoomify")

                res = mcnx_profiles.activate_profile_mods("1.21.4", "pvp-leve")
                self.assertEqual(res["mod_count"], 1)
                self.assertEqual(sorted(f.name for f in mods.glob("*.jar")), ["zoomify.jar"])
                # sodium.jar foi preservado no perfil Padrao
                self.assertTrue((arch / "1.21.4" / "sodium.jar").is_file())

                # Volta para Padrao e confere restauracao
                mcnx_profiles.activate_profile_mods("1.21.4", "default")
                self.assertEqual(sorted(f.name for f in mods.glob("*.jar")), ["sodium.jar"])

                # Exclui perfil custom
                self.assertTrue(mcnx_profiles.delete_profile("1.21.4", "pvp-leve"))
                profs = mcnx_profiles.list_profiles("1.21.4")
                self.assertEqual(len(profs), 1)

    def test_playtime_record_and_format(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            with mock.patch.object(mcnx, "HOME", home):
                self.assertIsNone(mcnx_profiles.record_playtime("1.21.4", 2))
                rec = mcnx_profiles.record_playtime("1.21.4", 3900)
                self.assertEqual(rec["seconds"], 3900)
                self.assertEqual(mcnx_profiles.format_playtime(3900), "1h 5m")
                self.assertEqual(mcnx_profiles.format_playtime(900), "15 min")

    def test_detect_and_disable_culprit_mod(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = root / "home"
            mods = root / "mc" / "mods"
            arch = mods / "Mods Ver"
            mods.mkdir(parents=True)
            _make_jar(mods / "broken-shader-1.2.jar", "brokenshader", "Broken Shader")
            _make_jar(mods / "sodium-0.6.jar", "sodium", "Sodium")

            log_txt = (
                "[main/ERROR]: Mixin apply for mod brokenshader failed\n"
                "org.spongepowered.asm.mixin.transformer.throwables.MixinApplyError: "
                "Mixin from brokenshader.mixins.json failed\n"
            )
            culprit = mcnx_profiles.detect_culprit_mod(log_txt, mods_dir=mods)
            self.assertIsNotNone(culprit)
            self.assertEqual(culprit["jar"], "broken-shader-1.2.jar")

            with mock.patch.object(mcnx, "HOME", home), \
                 mock.patch.object(mcnx_core, "MODS_ROOT", mods), \
                 mock.patch.object(mcnx_core, "ARCHIVE_ROOT", arch), \
                 mock.patch.object(mcnx_core, "MODS_VERIFY_STAMP_FILE", home / "stamp.json"):
                res = mcnx_profiles.disable_culprit_mod("1.21.4", culprit["jar"])
                self.assertTrue(res["ok"])
                self.assertFalse((mods / "broken-shader-1.2.jar").exists())
                self.assertTrue((arch / "1.21.4" / "_desativados" / "broken-shader-1.2.jar").is_file())


class TestModpacksModrinth(unittest.TestCase):
    def test_search_and_install_modpack_into_isolated_profile(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = root / "home"
            mods = root / "mc" / "mods"
            arch = mods / "Mods Ver"
            mods.mkdir(parents=True)
            state_box = {}

            # Cria um .mrpack valido sem downloads externos (override vazio)
            mrpack_path = root / "fabulously.mrpack"
            with zipfile.ZipFile(mrpack_path, "w") as zf:
                zf.writestr("modrinth.index.json", json.dumps({
                    "formatVersion": 1,
                    "game": "minecraft",
                    "name": "Fabulously Optimized",
                    "dependencies": {"minecraft": "1.21.4", "fabric-loader": "0.16.9"},
                    "files": [],
                }))
            raw_pack = mrpack_path.read_bytes()
            sha512 = hashlib.sha512(raw_pack).hexdigest()

            fake_search = {
                "hits": [{
                    "project_id": "1KVo5zza", "slug": "fabulously-optimized",
                    "title": "Fabulously Optimized", "description": "FPS pack",
                    "author": "robotkoer", "downloads": 9999999, "versions": ["1.21.4"],
                }]
            }
            fake_versions = [{
                "version_number": "6.0.0",
                "game_versions": ["1.21.4"],
                "files": [{
                    "filename": "Fabulously-Optimized-6.0.0.mrpack",
                    "url": "https://cdn.modrinth.com/data/1KVo5zza/versions/6.0.0/Fabulously-Optimized-6.0.0.mrpack",
                    "hashes": {"sha512": sha512},
                }],
            }]

            hits = mcnx_modpacks.search_modpacks("fabulously", "1.21.4", fetcher=lambda _u: fake_search)
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["title"], "Fabulously Optimized")

            with mock.patch.object(mcnx, "HOME", home), \
                 mock.patch.object(mcnx_core, "MODS_ROOT", mods), \
                 mock.patch.object(mcnx_core, "ARCHIVE_ROOT", arch), \
                 mock.patch.object(mcnx_core, "load_state", side_effect=lambda: dict(state_box)), \
                 mock.patch.object(mcnx_core, "save_state", side_effect=lambda s=None: state_box.update(s or {})):
                res = mcnx_modpacks.install_modpack_from_modrinth(
                    "1KVo5zza", "1.21.4", title="Fabulously Optimized",
                    fetcher=lambda _u: fake_versions,
                    raw_fetcher=lambda _u: raw_pack,
                )
                self.assertTrue(res["ok"])
                self.assertEqual(res["profile"]["id"], "fabulously-optimized")
                self.assertEqual(mcnx_profiles.get_active_profile("1.21.4"), "fabulously-optimized")


if __name__ == "__main__":
    unittest.main()

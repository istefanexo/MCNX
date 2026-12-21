# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
"""Testes unitarios de Fase 2 v1.1.0: NeoForge, Capas Microsoft, Skin 3D e Manifestos."""

import base64
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import mcnx
import mcnx_capes
import mcnx_cf
import mcnx_core
import mcnx_neoforge
import mcnx_profiles
import mcnx_skin


def _make_jar_bytes(files_dict):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in files_dict.items():
            zf.writestr(name, data)
    return buf.getvalue()


class TestNeoForgeSupport(unittest.TestCase):
    def test_mc_to_neoforge_prefix(self):
        self.assertEqual(mcnx_neoforge.mc_to_neoforge_prefix("1.20.2"), "20.2.")
        self.assertEqual(mcnx_neoforge.mc_to_neoforge_prefix("1.20.4"), "20.4.")
        self.assertEqual(mcnx_neoforge.mc_to_neoforge_prefix("1.21"), "21.0.")
        self.assertEqual(mcnx_neoforge.mc_to_neoforge_prefix("1.21.1"), "21.1.")
        self.assertEqual(mcnx_neoforge.mc_to_neoforge_prefix("1.21.4"), "21.4.")
        self.assertEqual(mcnx_neoforge.mc_to_neoforge_prefix("1.21.11"), "21.11.")
        self.assertIsNone(mcnx_neoforge.mc_to_neoforge_prefix("1.20.1"))
        self.assertIsNone(mcnx_neoforge.mc_to_neoforge_prefix("1.19.4"))
        self.assertIsNone(mcnx_neoforge.mc_to_neoforge_prefix("1.12.2"))

    def test_list_neoforge_versions_prefers_newest_stable(self):
        sample = {
            "versions": [
                "21.1.10-beta",
                "21.1.50",
                "21.1.73",
                "21.1.73-beta",
                "21.4.12-beta",
                "20.4.237",
            ]
        }
        with mock.patch.object(mcnx, "http", return_value=sample):
            vers = mcnx_neoforge.list_neoforge_versions("1.21.1", force=True)
            self.assertEqual(vers[0], "21.1.73")
            self.assertEqual(vers[1], "21.1.73-beta")
            self.assertNotIn("20.4.237", vers)
            vers_1214 = mcnx_neoforge.list_neoforge_versions("1.21.4", force=False)
            self.assertEqual(vers_1214, ["21.4.12-beta"])

    def test_maven_allowlist_blocks_untrusted_host(self):
        self.assertTrue(mcnx_neoforge._is_allowed_maven_url("https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.73/neoforge-21.1.73-installer.jar"))
        self.assertFalse(mcnx_neoforge._is_allowed_maven_url("http://maven.neoforged.net/releases/x.jar"))
        self.assertFalse(mcnx_neoforge._is_allowed_maven_url("https://evil.example/neoforge.jar"))

    def test_cf_neoforge_verify_file_accepts_neoforge_mods_toml(self):
        jar = _make_jar_bytes({
            "META-INF/neoforge.mods.toml": 'modLoader="javafml"\n[[mods]]\nmodId="sodium"\nversion="1.0"\n'
        })
        finfo = {
            "filename": "sodium-neoforge.jar",
            "url": "https://edge.forgecdn.net/files/1/2/sodium-neoforge.jar",
            "size": len(jar),
            "hashes": {"sha1": hashlib.sha1(jar).hexdigest()},
        }
        digest = mcnx_cf.verify_file(finfo, jar, loader="neoforge")
        self.assertEqual(digest, hashlib.sha1(jar).hexdigest())
        # Should fail as Fabric jar because fabric.mod.json is absent
        with self.assertRaises(mcnx_cf.VerificationError):
            mcnx_cf.verify_file(finfo, jar, loader="fabric")

    def test_detect_culprit_mod_parses_neoforge_toml(self):
        with tempfile.TemporaryDirectory() as td:
            mdir = Path(td)
            jar_bytes = _make_jar_bytes({
                "META-INF/neoforge.mods.toml": '[[mods]]\nmodId="broken_tech"\n'
            })
            (mdir / "BrokenTech-1.21.1.jar").write_bytes(jar_bytes)
            log_txt = "net.neoforged.fml.ModLoadingException: Mod broken_tech failed to load correctly\n"
            cul = mcnx_profiles.detect_culprit_mod(log_txt, mods_dir=mdir)
            self.assertIsNotNone(cul)
            self.assertEqual(cul["jar"], "BrokenTech-1.21.1.jar")
            self.assertEqual(cul["mod_id"], "broken_tech")

    def test_sync_neoforge_mods_isolates_from_fabric(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mods_root = root / "mods"
            archive_root = mods_root / "Mods Ver"
            state_file = root / "gui-mods-state.json"
            mods_root.mkdir(parents=True)
            nf_dir = archive_root / "1.21.4" / "_neoforge"
            nf_dir.mkdir(parents=True)

            fabric_jar = _make_jar_bytes({"fabric.mod.json": '{"schemaVersion":1,"id":"fab_only"}'})
            nf_jar = _make_jar_bytes({"META-INF/neoforge.mods.toml": '[[mods]]\nmodId="nf_only"\n'})
            (mods_root / "fab_only.jar").write_bytes(fabric_jar)
            (nf_dir / "nf_only.jar").write_bytes(nf_jar)

            with mock.patch.object(mcnx_core, "MODS_ROOT", mods_root), \
                 mock.patch.object(mcnx_core, "ARCHIVE_ROOT", archive_root), \
                 mock.patch.object(mcnx_core, "STATE_FILE", state_file), \
                 mock.patch.object(mcnx_core, "HOME", root):
                mcnx_core.save_state({"current": "1.21.4", "current_loader": "fabric", "activated": ["fab_only.jar"]})
                applied = mcnx_neoforge.sync_neoforge_mods_to_root("1.21.4")
                self.assertEqual(applied, 1)
                self.assertTrue((mods_root / "nf_only.jar").is_file())
                self.assertFalse((mods_root / "fab_only.jar").is_file())
                # Fabric jar must have been safely stashed into Mods Ver/1.21.4/
                self.assertTrue((archive_root / "1.21.4" / "fab_only.jar").is_file())
                self.assertEqual(mcnx_core.load_state().get("current_loader"), "neoforge")


class TestCapesAndSkin3D(unittest.TestCase):
    def test_cape_texture_url_allowlist(self):
        self.assertEqual(
            mcnx_capes._allowed_texture_url("http://textures.minecraft.net/texture/abc"),
            "https://textures.minecraft.net/texture/abc",
        )
        self.assertEqual(
            mcnx_capes._allowed_texture_url("https://textures.minecraft.net/texture/abc"),
            "https://textures.minecraft.net/texture/abc",
        )
        self.assertEqual(mcnx_capes._allowed_texture_url("https://evil.example/cape.png"), "")

    def test_render_cape_preview_b64_outputs_valid_png(self):
        rgba = bytearray(64 * 32 * 4)
        for i in range(0, len(rgba), 4):
            rgba[i:i + 4] = bytes((180, 30, 50, 255))
        cape_png = mcnx_skin.png_bytes(64, 32, rgba)
        b64 = mcnx_capes.render_cape_preview_b64(cape_png, scale=4)
        raw_out = base64.b64decode(b64)
        self.assertTrue(raw_out.startswith(mcnx_skin.PNG_SIG))

    def test_fetch_and_set_capes_calls_official_endpoints(self):
        rgba = bytearray(64 * 32 * 4)
        for i in range(0, len(rgba), 4):
            rgba[i:i + 4] = bytes((40, 120, 220, 255))
        cape_png = mcnx_skin.png_bytes(64, 32, rgba)

        def fake_http(url, **kwargs):
            if url == mcnx_capes.PROFILE_URL:
                return {
                    "capes": [
                        {
                            "id": "12345678-1234-1234-1234-1234567890ab",
                            "state": "ACTIVE",
                            "url": "https://textures.minecraft.net/texture/sample",
                            "alias": "Migrator",
                        }
                    ]
                }
            if url.startswith("https://textures.minecraft.net/"):
                return cape_png
            return {}

        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(mcnx_capes, "CAPE_CACHE_DIR", Path(td)), \
             mock.patch.object(mcnx, "http", side_effect=fake_http) as m_http:
            capes = mcnx_capes.fetch_account_capes("tok_secret_123")
            self.assertEqual(len(capes), 1)
            self.assertEqual(capes[0]["alias"], "Migrator")
            self.assertTrue(capes[0]["active"])
            self.assertTrue(len(capes[0]["preview_b64"]) > 20)
            self.assertTrue(len(capes[0]["texture_b64"]) > 20)

            mcnx_capes.set_active_cape("tok_secret_123", "12345678-1234-1234-1234-1234567890ab")
            self.assertEqual(m_http.call_args.kwargs.get("method"), "PUT")
            mcnx_capes.set_active_cape("tok_secret_123", None)
            self.assertEqual(m_http.call_args.kwargs.get("method"), "DELETE")

    def test_packaging_manifests_are_valid(self):
        root = Path(__file__).resolve().parent.parent
        expected = mcnx.LAUNCHER_VERSION
        scoop_path = root / "packaging" / "scoop" / "mcnx.json"
        self.assertTrue(scoop_path.is_file())
        scoop = json.loads(scoop_path.read_text(encoding="utf-8"))
        self.assertEqual(scoop["version"], expected)
        self.assertEqual(scoop["bin"], "MCNX.exe")
        for fn in (
            "istefanexo.MCNX.yaml",
            "istefanexo.MCNX.installer.yaml",
            "istefanexo.MCNX.locale.en-US.yaml",
            "istefanexo.MCNX.locale.pt-BR.yaml",
        ):
            p = root / "packaging" / "winget" / fn
            self.assertTrue(p.is_file(), fn)
            self.assertIn(f"PackageVersion: {expected}", p.read_text(encoding="utf-8"))

    def test_lean_curated_optimization_sets_and_explore_empty_query(self):
        import mcnx_mods
        import mcnx_modpacks
        slugs = [s for s, _ in mcnx_mods.CURATED]
        self.assertEqual(len(slugs), 6)
        self.assertIn("sodium", slugs)
        self.assertNotIn("immediatelyfast", slugs)
        self.assertEqual(len(mcnx_neoforge.NEOFORGE_CURATED), 4)
        self.assertIn("sodium", mcnx_neoforge.NEOFORGE_CURATED)

        seen_urls = []
        def fake_fetch(url):
            seen_urls.append(url)
            return {"hits": [{"project_id": "fo", "slug": "fabulously-optimized", "title": "Fabulously Optimized", "downloads": 99999}]}

        hits = mcnx_modpacks.search_modpacks("", mc_version="1.21.4", sort_by="newest", loader="neoforge", fetcher=fake_fetch)
        self.assertEqual(len(hits), 1)
        self.assertIn("index=newest", seen_urls[0])
        self.assertIn("neoforge", seen_urls[0])

    def test_mods_manifest_migrates_legacy_curated_once(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            manifest = home / "mods-manifest.json"
            old = {
                "fabric-api": {}, "sodium": {}, "lithium": {}, "iris": {},
                "ferrite-core": {}, "entityculling": {},
                "immediatelyfast": {}, "badoptimizations": {}, "clumps": {}, "krypton": {},
            }
            manifest.write_text(json.dumps(old), encoding="utf-8")
            with mock.patch.object(mcnx_core, "HOME", home):
                slugs = mcnx_core.mods_set_slugs(lambda _m: None)
                self.assertEqual(set(slugs), {"fabric-api", "sodium", "lithium", "iris", "ferrite-core", "entityculling"})
                saved = json.loads(manifest.read_text(encoding="utf-8"))
                self.assertTrue(saved.get("_mcnx_lean_v110"))
                self.assertNotIn("immediatelyfast", saved)

    def test_detect_skin_variant_slim_vs_classic(self):
        classic_sk = mcnx_skin.default_skin()
        self.assertEqual(mcnx_skin.detect_skin_variant(classic_sk), "classic")
        pix = bytearray(classic_sk.pix)
        for y in range(20, 32):
            for x in (54, 55):
                pix[(y * 64 + x) * 4 + 3] = 0
        slim_sk = mcnx_skin.Skin(bytes(pix), 64, 64, False)
        self.assertEqual(mcnx_skin.detect_skin_variant(slim_sk), "slim")

    def test_sync_neoforge_dedupes_same_mod_id(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mods_root = root / "mods"
            archive_root = mods_root / "Mods Ver"
            state_file = root / "gui-mods-state.json"
            mods_root.mkdir(parents=True)
            nf_dir = archive_root / "26.3" / "_neoforge"
            nf_dir.mkdir(parents=True)

            old_jar = _make_jar_bytes({"META-INF/neoforge.mods.toml": '[[mods]]\nmodId="sodium"\nversion="0.9.2"\n'})
            new_jar = _make_jar_bytes({"META-INF/neoforge.mods.toml": '[[mods]]\nmodId="sodium"\nversion="0.9.4"\n'})
            (mods_root / "sodium-0.9.2.jar").write_bytes(old_jar)
            (nf_dir / "sodium-0.9.4.jar").write_bytes(new_jar)

            with mock.patch.object(mcnx_core, "MODS_ROOT", mods_root), \
                 mock.patch.object(mcnx_core, "ARCHIVE_ROOT", archive_root), \
                 mock.patch.object(mcnx_core, "STATE_FILE", state_file), \
                 mock.patch.object(mcnx_core, "HOME", root):
                mcnx_core.save_state({"current": "26.3", "current_loader": "neoforge"})
                applied = mcnx_neoforge.sync_neoforge_mods_to_root("26.3")
                self.assertEqual(applied, 1)
                self.assertTrue((mods_root / "sodium-0.9.4.jar").is_file())
                self.assertFalse((mods_root / "sodium-0.9.2.jar").is_file())

    def test_file_dialog_filters_are_valid_for_pywebview(self):
        filters = (
            "Minecraft Files (*.jar;*.zip;*.mrpack)",
            "All files (*.*)",
            "Modrinth Modpack (*.mrpack)",
            "Minecraft Skin PNG (*.png)",
        )
        # Regra que o parse_file_type da pywebview exige; roda tambem no CI sem a lib instalada.
        for ft in filters:
            desc = ft.split("(", 1)[0]
            self.assertTrue(desc.strip())
            self.assertNotIn("/", desc)
            self.assertTrue(ft.endswith(")"))
        try:
            import webview.util as wu
        except Exception:
            self.skipTest("pywebview nao instalado neste ambiente")
        for ft in filters:
            desc, exts = wu.parse_file_type(ft)
            self.assertTrue(desc)
            self.assertTrue(exts)

    def test_shortcut_status_and_remove(self):
        import os
        import mcnx_api
        with tempfile.TemporaryDirectory() as td:
            desk = Path(td)
            with mock.patch.dict(os.environ, {"MCNX_SHORTCUT_DESKTOP_DIR": str(desk), "MCNX_SHORTCUT_PROGRAMS_DIR": str(desk / "prog")}):
                api = mcnx_api.McnxApi()
                st0 = api.get_shortcut_status("26.3", "fabric")
                self.assertTrue(st0["ok"])
                self.assertFalse(st0["exists"])
                lnk = desk / "Minecraft 26.3.lnk"
                lnk.write_bytes(b"lnk")
                st1 = api.get_shortcut_status("26.3", "fabric")
                self.assertTrue(st1["exists"])
                self.assertTrue(st1["desktop"])
                rem = api.remove_shortcut("26.3", "fabric")
                self.assertTrue(rem["ok"])
                self.assertFalse(lnk.exists())
                st2 = api.get_shortcut_status("26.3", "fabric")
                self.assertFalse(st2["exists"])


if __name__ == "__main__":
    unittest.main()

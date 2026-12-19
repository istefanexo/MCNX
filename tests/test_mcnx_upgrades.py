#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Suite automatizada de regressao para as melhorias do MCNX Mini."""

import gzip
import hashlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mcnx
import mcnx_core
import mcnx_skin
import mcnx_ui_kit
import mcnx_v3


class TestI18nConsistency(unittest.TestCase):
    def test_web_pt_and_en_have_identical_keys(self):
        import re
        js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        m_pt = re.search(r"\bpt:\s*\{(.*?)\n\s*\},\s*\n\s*en:\s*\{(.*?)\n\s*\},", js, re.S)
        self.assertIsNotNone(m_pt, "Bloco I18N pt/en nao encontrado em web/app.js")
        pt_keys = set(re.findall(r"(?:^|[,{])\s*([a-z0-9_]+)\s*:", m_pt.group(1), re.M))
        en_keys = set(re.findall(r"(?:^|[,{])\s*([a-z0-9_]+)\s*:", m_pt.group(2), re.M))
        self.assertGreater(len(pt_keys), 30)
        self.assertEqual(pt_keys, en_keys, "Chaves divergentes entre PT e EN em web/app.js")


class TestUiKit(unittest.TestCase):
    def test_hex_to_colorref_bgr(self):
        # #112233 -> BGR 0x00332211
        self.assertEqual(mcnx_ui_kit._hex_to_colorref("#112233"), 0x00332211)

    def test_diagnose_launch_failure_rules(self):
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "launch.log"
            lp.write_text("net.fabricmc.loader.impl.FormattedException: Incompatible mods found!\n", encoding="utf-8")
            msg_pt, ev = mcnx_ui_kit.diagnose_launch_failure(lp, lang="pt")
            self.assertIn("Fabric", msg_pt)
            self.assertIn("Incompatible mods found", ev)

            lp.write_text("java.lang.OutOfMemoryError: Java heap space\n", encoding="utf-8")
            msg_en, _ = mcnx_ui_kit.diagnose_launch_failure(lp, lang="en")
            self.assertIn("memory", msg_en.lower())

            lp.write_text("UnsupportedClassVersionError: class file version 65.0\n", encoding="utf-8")
            msg_java, _ = mcnx_ui_kit.diagnose_launch_failure(lp, lang="pt")
            self.assertIn("Java", msg_java)


class TestSkinFrontAndBack(unittest.TestCase):
    def test_render_front_and_back_classic_and_slim(self):
        skin = mcnx_skin.default_skin()
        for variant in ("classic", "slim"):
            f_png = mcnx_skin.render_skin_front_png(skin, variant=variant, width=120, height=160)
            b_png = mcnx_skin.render_skin_back_png(skin, variant=variant, width=120, height=160)
            self.assertTrue(f_png.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(b_png.startswith(b"\x89PNG\r\n\x1a\n"))
            # Frente e costas devem ser visualmente distintas (rosto vs cabelo)
            self.assertNotEqual(f_png, b_png)

    def test_render_skin_head_avatar(self):
        import base64
        skin = mcnx_skin.default_skin()
        b64 = mcnx_skin.render_skin_head_png_b64(skin, size=18)
        raw = base64.b64decode(b64)
        self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))


class TestJvmTuningAndAssets(unittest.TestCase):
    def test_jvm_tuning_profiles(self):
        self.assertEqual(mcnx.build_jvm_tuning_args("none", 21, 6), [])
        self.assertEqual(mcnx.build_jvm_tuning_args("auto", 25, 6), ["-XX:+UseZGC"])
        self.assertEqual(mcnx.build_jvm_tuning_args("auto", 21, 6), ["-XX:+UseZGC", "-XX:+ZGenerational"])
        g1 = mcnx.build_jvm_tuning_args("auto", 17, 6)
        self.assertIn("-XX:+UseG1GC", g1)
        self.assertIn("-XX:MaxGCPauseMillis=50", g1)

    def test_ensure_assets_parallel_downloads_only_missing(self):
        with tempfile.TemporaryDirectory() as td:
            mc_dir = Path(td)
            idx_dir = mc_dir / "assets" / "indexes"
            idx_dir.mkdir(parents=True)
            h_have = "a" * 40
            h_miss = "b" * 40
            (idx_dir / "26.json").write_text(
                '{"objects": {"a.ogg": {"hash": "%s", "size": 4}, "b.ogg": {"hash": "%s", "size": 5}}}'
                % (h_have, h_miss),
                encoding="utf-8",
            )
            have_p = mc_dir / "assets" / "objects" / h_have[:2] / h_have
            have_p.parent.mkdir(parents=True)
            have_p.write_bytes(b"1234")

            chain = [{"assetIndex": {"id": "26", "url": "https://piston-meta.mojang.com/26.json"}}]
            downloaded = []

            def fake_dl(url, dest, sha1=None, size=None, quiet=False):
                dest = Path(dest)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(b"12345")
                downloaded.append((url, dest.name))
                return True

            with mock.patch.object(mcnx, "_ensure_artifact", return_value=True), \
                 mock.patch.object(mcnx, "download", side_effect=fake_dl):
                count = mcnx.ensure_assets(mc_dir, chain, quiet=True)

            self.assertEqual(count, 1)
            self.assertEqual(len(downloaded), 1)
            self.assertEqual(downloaded[0][1], h_miss)

    def test_mcnx_icons_exist(self):
        for fname in ("mcnx.ico", "mcnx.png", "mcnx_header.png"):
            p = ROOT / fname
            self.assertTrue(p.is_file() and p.stat().st_size > 500, f"Icone ausente: {fname}")


class TestV3Features(unittest.TestCase):
    def test_classify_and_manage_packs(self):
        import zipfile
        with tempfile.TemporaryDirectory() as td:
            mc_dir = Path(td)
            sh_zip = mc_dir / "cool_shader.zip"
            with zipfile.ZipFile(sh_zip, "w") as zf:
                zf.writestr("shaders/gbuffers_basic.fsh", "// glsl")
            rp_zip = mc_dir / "cool_pack.zip"
            with zipfile.ZipFile(rp_zip, "w") as zf:
                zf.writestr("pack.mcmeta", '{"pack": {"pack_format": 34}}')
            mp_zip = mc_dir / "pack.mrpack"
            with zipfile.ZipFile(mp_zip, "w") as zf:
                zf.writestr("modrinth.index.json", '{"formatVersion": 1, "files": []}')

            self.assertEqual(mcnx_v3.classify_zip_pack(sh_zip), "shader")
            self.assertEqual(mcnx_v3.classify_zip_pack(rp_zip), "resourcepack")
            self.assertEqual(mcnx_v3.classify_zip_pack(mp_zip), "mrpack")

            k, dst = mcnx_v3.install_zip_pack(sh_zip, mc_dir)
            self.assertEqual(k, "shader")
            self.assertTrue(dst.is_file())
            packs = mcnx_v3.list_packs(mc_dir, "shader")
            self.assertEqual(len(packs), 1)
            self.assertTrue(packs[0]["enabled"])
            self.assertTrue(mcnx_v3.toggle_pack(packs[0], False, mc_dir, "shader"))
            self.assertFalse(packs[0]["enabled"])
            self.assertTrue(mcnx_v3.remove_pack(packs[0], mc_dir, "shader"))
            self.assertEqual(mcnx_v3.list_packs(mc_dir, "shader"), [])

    def test_nbt_servers_parser(self):
        import struct
        # Monta um servers.dat NBT valido com 1 servidor
        def nbt_str(s):
            b = s.encode("utf-8")
            return struct.pack(">H", len(b)) + b

        buf = bytearray()
        buf.append(10)  # TAG_Compound root
        buf.extend(nbt_str(""))
        buf.append(9)   # TAG_List "servers"
        buf.extend(nbt_str("servers"))
        buf.append(10)  # element type TAG_Compound
        buf.extend(struct.pack(">i", 1))
        buf.append(8); buf.extend(nbt_str("name")); buf.extend(nbt_str("Hypixel"))
        buf.append(8); buf.extend(nbt_str("ip")); buf.extend(nbt_str("mc.hypixel.net"))
        buf.append(0)   # end server compound
        buf.append(0)   # end root compound

        servers = mcnx_v3._read_nbt_servers(bytes(buf))
        self.assertEqual(servers, [{"name": "Hypixel", "ip": "mc.hypixel.net"}])

    def test_worlds_list_and_backup(self):
        with tempfile.TemporaryDirectory() as td:
            mc_dir = Path(td) / "mc"
            wdir = mc_dir / "saves" / "MeuMundo"
            wdir.mkdir(parents=True)
            (wdir / "level.dat").write_bytes(b"leveldata")
            (wdir / "session.lock").write_bytes(b"lock")
            bk_dir = Path(td) / "backups"
            with mock.patch.object(mcnx_v3, "BACKUPS_DIR", bk_dir):
                worlds = mcnx_v3.list_worlds(mc_dir)
                self.assertEqual(len(worlds), 1)
                self.assertEqual(worlds[0]["folder"], "MeuMundo")
                zpath = mcnx_v3.backup_world(mc_dir, "MeuMundo")
                self.assertTrue(zpath.is_file())
                import zipfile
                with zipfile.ZipFile(zpath) as zf:
                    names = zf.namelist()
                    self.assertIn("level.dat", names)
                    self.assertNotIn("session.lock", names)

    def test_mrpack_export_and_install_overrides(self):
        with tempfile.TemporaryDirectory() as td:
            src_mods = Path(td) / "src"
            src_mods.mkdir()
            jar1 = src_mods / "sample-mod.jar"
            import zipfile
            with zipfile.ZipFile(jar1, "w") as zf:
                zf.writestr("fabric.mod.json", '{"id": "sample", "version": "1.0.0"}')
            out_pack = Path(td) / "test.mrpack"
            with mock.patch.object(mcnx, "http", return_value={}):
                exp = mcnx_v3.export_mrpack("1.21.4", [jar1], out_pack)
            self.assertEqual(exp["embedded"], 1)
            self.assertTrue(out_pack.is_file())

            dest_mods = Path(td) / "dest"
            inst = mcnx_v3.install_mrpack(out_pack, dest_mods)
            self.assertEqual(len(inst["installed_jars"]), 1)
            self.assertTrue((dest_mods / "sample-mod.jar").is_file())

    def test_java_major_from_component(self):
        self.assertEqual(mcnx_v3.java_major_from_component("java-runtime-delta"), 21)
        self.assertEqual(mcnx_v3.java_major_from_component("java-runtime-gamma"), 17)
        self.assertEqual(mcnx_v3.java_major_from_component("jre-legacy"), 8)
        self.assertEqual(mcnx_v3.java_major_from_component("", "1.12.2"), 8)
        self.assertEqual(mcnx_v3.java_major_from_component("", "1.21.4"), 21)

    def test_support_summary_redacts_tokens(self):
        txt = "erro --accessToken secret1234567890 ok"
        s = mcnx_v3.build_support_summary(txt, redact_fn=mcnx_core._redact_text)
        self.assertNotIn("secret1234567890", s)
        self.assertIn("***", s)

    def test_custom_themes_sanitization_and_api(self):
        good = {"id": "neon-1", "name": "Neon", "mode": "dark", "accent": "#a855f7", "bg": "#111118", "surface": "#1c1c28"}
        bad_hex = {"id": "bad1", "name": "Bad", "mode": "dark", "accent": "javascript:alert(1)", "bg": "#111118", "surface": "#1c1c28"}
        bad_id = {"id": "../evil", "name": "Evil", "mode": "dark", "accent": "#ffffff", "bg": "#000000", "surface": "#111111"}
        clean = mcnx_core._sanitize_custom_themes([good, bad_hex, bad_id])
        self.assertEqual(len(clean), 1)
        self.assertEqual(clean[0]["id"], "neon-1")

        import mcnx_api
        with tempfile.TemporaryDirectory() as td:
            sf = Path(td) / "gui-settings.json"
            with mock.patch.object(mcnx_core, "SETTINGS_FILE", sf), \
                 mock.patch.object(mcnx_core, "_settings_cache", None):
                api = mcnx_api.McnxApi()
                r1 = api.update_setting("theme_mode", "light")
                self.assertTrue(r1["ok"])
                self.assertEqual(r1["settings"]["theme_mode"], "light")
                r2 = api.update_setting("theme_preset", "sakura")
                self.assertTrue(r2["ok"])
                self.assertEqual(r2["settings"]["theme_preset"], "sakura")
                r3 = api.update_setting("reduced_motion", True)
                self.assertTrue(r3["ok"])
                self.assertTrue(r3["settings"]["reduced_motion"])
                r4 = api.save_custom_theme({"name": "Cyber", "mode": "dark", "accent": "#00f5d4", "bg": "#0e0e14", "surface": "#181822"})
                self.assertTrue(r4["ok"])
                cid = r4["theme"]["id"]
                self.assertEqual(r4["settings"]["theme_preset"], "custom:" + cid)
                r5 = api.delete_custom_theme(cid)
                self.assertTrue(r5["ok"])
                self.assertEqual(r5["settings"]["theme_preset"], "default")


class TestMcnxNetworkAndParallelClasspath(unittest.TestCase):
    def test_read_limited_stream_gzip_and_bomb_protection(self):
        payload = b'{"ok": true, "items": [1, 2, 3]}' * 10
        gz = gzip.compress(payload)
        out = mcnx._read_limited_stream(io.BytesIO(gz), max_bytes=len(payload) + 10, label="test", gunzip=True)
        self.assertEqual(out, payload)

        with self.assertRaises(RuntimeError):
            mcnx._read_limited_stream(io.BytesIO(gz), max_bytes=32, label="bomb", gunzip=True)

    def test_require_https_blocks_http(self):
        with self.assertRaises(RuntimeError):
            mcnx._require_https("http://example.com/file.jar")

    def test_save_secret_json_fail_closed_on_windows_dpapi_error(self):
        if os.name != "nt":
            return
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "account.json"
            with mock.patch.object(mcnx, "_dpapi", side_effect=OSError("dpapi fail")):
                with self.assertRaises(OSError):
                    mcnx._save_secret_json(target, {"access_token": "secret"})
            self.assertFalse(target.exists())

    def test_portable_mode_detection(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td).resolve()
            fake_exe = d / "MCNX.exe"
            fake_exe.write_bytes(b"")
            with mock.patch.dict(os.environ, {}, clear=False), \
                 mock.patch.object(mcnx.sys, "frozen", True, create=True), \
                 mock.patch.object(mcnx.sys, "executable", str(fake_exe)):
                os.environ.pop("MCNX_HOME", None)
                self.assertIsNone(mcnx._detect_portable_root())
                (d / "mcnx-portable.flag").write_text("portable=1", encoding="utf-8")
                self.assertEqual(mcnx._detect_portable_root(), d / "MCNX-Data")

    def test_build_classpath_parallel_preserves_order_and_dedup(self):
        with tempfile.TemporaryDirectory() as td:
            mc_dir = Path(td)
            # Cria client jar fake
            vdir = mc_dir / "versions" / "1.21.4"
            vdir.mkdir(parents=True)
            (vdir / "1.21.4.jar").write_bytes(b"client-jar")

            chain = [
                # filho (Fabric) vem primeiro em chain, processado por ultimo em reversed(chain)
                {
                    "id": "fabric-loader-0.16-1.21.4",
                    "libraries": [
                        {"name": "org.ow2.asm:asm:9.9", "downloads": {"artifact": {"path": "org/ow2/asm/asm/9.9/asm-9.9.jar", "url": "https://maven.fabricmc.net/org/ow2/asm/asm/9.9/asm-9.9.jar"}}},
                    ],
                },
                # pai (Vanilla)
                {
                    "id": "1.21.4",
                    "downloads": {"client": {"url": "https://piston-data.mojang.com/client.jar"}},
                    "libraries": [
                        {"name": "org.ow2.asm:asm:9.6", "downloads": {"artifact": {"path": "org/ow2/asm/asm/9.6/asm-9.6.jar", "url": "https://libraries.minecraft.net/org/ow2/asm/asm/9.6/asm-9.6.jar"}}},
                        {"name": "com.google.guava:guava:32.1", "downloads": {"artifact": {"path": "com/google/guava/guava/32.1/guava-32.1.jar", "url": "https://libraries.minecraft.net/com/google/guava/guava/32.1/guava-32.1.jar"}}},
                    ],
                },
            ]

            progress_calls = []

            def fake_ensure(target, url, expected_sha1=None, expected_size=None, quiet=False):
                target = Path(target)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"jar:" + target.name.encode("utf-8"))
                return True

            with mock.patch.object(mcnx, "_ensure_artifact", side_effect=fake_ensure):
                entries, natives = mcnx.build_classpath(
                    mc_dir, chain, "fabric-loader-0.16-1.21.4", quiet=True,
                    progress_cb=lambda d, t, n: progress_calls.append((d, t, n))
                )

            names = [p.name for p in entries]
            # asm-9.9 (Fabric) deve substituir asm-9.6 (Vanilla) sem duplicatas
            self.assertIn("asm-9.9.jar", names)
            self.assertNotIn("asm-9.6.jar", names)
            self.assertIn("guava-32.1.jar", names)
            self.assertEqual(names[-1], "1.21.4.jar")
            self.assertEqual(natives, [])
            self.assertGreaterEqual(len(progress_calls), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)

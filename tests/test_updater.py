# -*- coding: utf-8 -*-
"""Testes do auto-update seguro in-app (SHA-256, Zip Slip e staging)."""

import hashlib
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mcnx_updater


class TestMcnxUpdater(unittest.TestCase):
    def test_parse_sha256sums_and_verify(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "MCNX-Portable-1.0.3.zip"
            p.write_bytes(b"hello mcnx update")
            good = hashlib.sha256(b"hello mcnx update").hexdigest()
            parsed = mcnx_updater.parse_sha256sums(
                f"# comment\n{good.upper()}  release/MCNX-Portable-1.0.3.zip\n"
            )
            self.assertEqual(parsed["mcnx-portable-1.0.3.zip"], good)
            self.assertEqual(mcnx_updater.verify_sha256(p, good), good)
            with self.assertRaises(RuntimeError):
                mcnx_updater.verify_sha256(p, "0" * 64)
            # Fail-closed: arquivo corrompido eh apagado
            self.assertFalse(p.exists())

    def test_check_latest_release_detects_update(self):
        fake = {
            "tag_name": "v1.0.3",
            "html_url": "https://github.com/istefanexo/MCNX/releases/tag/v1.0.3",
            "assets": [
                {"name": "MCNX-Portable-1.0.3.zip", "browser_download_url": "https://github.com/istefanexo/MCNX/releases/download/v1.0.3/MCNX-Portable-1.0.3.zip", "size": 100},
                {"name": "SHA256SUMS.txt", "browser_download_url": "https://github.com/istefanexo/MCNX/releases/download/v1.0.3/SHA256SUMS.txt", "size": 50},
            ],
        }
        r = mcnx_updater.check_latest_release("1.0.2", fetcher=lambda _u: fake)
        self.assertTrue(r["ok"])
        self.assertTrue(r["has_update"])
        self.assertTrue(r["can_self_update"])
        self.assertEqual(r["latest"], "1.0.3")

        r_same = mcnx_updater.check_latest_release("1.0.3", fetcher=lambda _u: fake)
        self.assertFalse(r_same["has_update"])

    def test_stage_portable_swap_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            src_zip = td_p / "src.zip"
            with zipfile.ZipFile(src_zip, "w") as zf:
                zf.writestr("MCNX/MCNX.exe", b"MZ_FAKE_NEW_EXE")
            zhash = hashlib.sha256(src_zip.read_bytes()).hexdigest()
            sums_file = td_p / "src_sums.txt"
            sums_file.write_text(f"{zhash}  MCNX-Portable-1.0.3.zip\n", encoding="utf-8")

            target_exe = td_p / "app" / "MCNX.exe"
            target_exe.parent.mkdir()
            target_exe.write_bytes(b"MZ_OLD")

            rel = {
                "latest": "1.0.3",
                "sums_asset": {"name": "SHA256SUMS.txt", "url": "https://github.com/x/sums", "size": 64},
                "portable_asset": {"name": "MCNX-Portable-1.0.3.zip", "url": "https://github.com/x/zip", "size": 256},
                "setup_asset": None,
            }

            def fake_dl(url, dest, _sz, cb, _ev):
                src = sums_file if url.endswith("/sums") else src_zip
                shutil.copyfile(src, dest)
                if cb:
                    cb(1.0, src.stat().st_size, src.stat().st_size)

            stages = []
            res = mcnx_updater.download_and_stage_update(
                rel, target_exe=target_exe, updates_dir=td_p / "upd",
                progress_cb=lambda ev: stages.append(ev["stage"]),
                downloader=fake_dl,
            )
            self.assertTrue(res["ok"])
            self.assertEqual(res["mode"], "swap")
            self.assertEqual(Path(res["staged_path"]).read_bytes(), b"MZ_FAKE_NEW_EXE")
            self.assertIn("verifying", stages)
            self.assertEqual(stages[-1], "ready")

    def test_zip_slip_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            bad_zip = Path(td) / "bad.zip"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("../MCNX.exe", b"evil")
            with self.assertRaises(RuntimeError):
                mcnx_updater.extract_exe_from_portable_zip(bad_zip, Path(td) / "out.exe")


if __name__ == "__main__":
    unittest.main()

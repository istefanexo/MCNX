# -*- coding: utf-8 -*-
"""Ponte da telinha de carregamento do atalho direto (estado, progresso, erro/retry e sucesso)."""

import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mcnx_app


def _bridge(lang="pt"):
    return mcnx_app._SplashBridge(
        "1.21.3", "Fabric + Mods", lang,
        {"dark": True, "bg": "#121215", "surface": "#1d1d22", "accent": "#0a84ff"},
        False, False,
    )


def _fast_timers():
    return mock.patch.multiple(mcnx_app, _SPLASH_SEEN_WAIT=0.05, _SPLASH_CLOSE_DELAY=0.01)


class TestSplashTheme(unittest.TestCase):
    def test_presets_dark_light_and_custom(self):
        t = mcnx_app._splash_theme({"theme_mode": "dark", "theme_preset": "sakura"})
        self.assertTrue(t["dark"])
        self.assertEqual(t["accent"], "#ff5c93")
        t = mcnx_app._splash_theme({"theme_mode": "light", "theme_preset": "emerald"})
        self.assertFalse(t["dark"])
        self.assertEqual(t["accent"], "#059669")
        t = mcnx_app._splash_theme({"theme_mode": "dark", "theme_preset": "default",
                                    "custom_themes": []})
        self.assertEqual(t["bg"], "#121215")
        t = mcnx_app._splash_theme({
            "theme_preset": "custom:abc",
            "custom_themes": [{"id": "abc", "mode": "light", "accent": "#123456",
                               "bg": "#fafafa", "surface": "#ffffff"}],
        })
        self.assertEqual((t["dark"], t["accent"], t["bg"]), (False, "#123456", "#fafafa"))
        t = mcnx_app._splash_theme({
            "theme_preset": "custom:abc",
            "custom_themes": [{"id": "abc", "mode": "dark", "accent": "red;x", "bg": "url(x)"}],
        })
        self.assertEqual(t["accent"], "#0a84ff")
        self.assertEqual(t["bg"], "#121215")


class TestSplashBridge(unittest.TestCase):
    def _wait_closed(self, bridge, timeout=2.0):
        end = time.time() + timeout
        while time.time() < end:
            st = bridge.get_status()
            if st["closed"]:
                return st
            time.sleep(0.01)
        return bridge.get_status()

    def test_progress_events_update_snapshot(self):
        bridge = _bridge()
        gate = threading.Event()
        bridge._run_attempt = lambda: (gate.wait(2), (True, ""))[1]
        with _fast_timers():
            bridge.launch()
            bridge.on_progress({"mode": "determinate", "frac": 0.4, "text": "Verificando mods (6 de 15)…",
                                "stage": "mods", "tone": "normal"})
            bridge.on_progress({"mode": "hidden", "text": ""})
            st = bridge.get_status()
            self.assertTrue(st["running"])
            self.assertEqual(st["text"], "Verificando mods (6 de 15)…")
            self.assertEqual(st["mode"], "determinate")
            self.assertAlmostEqual(st["frac"], 0.4)
            self.assertEqual(st["lang"], "pt")
            self.assertEqual(st["version"], "1.21.3")
            self.assertEqual(st["mode_label"], "Fabric + Mods")
            gate.set()
            self.assertTrue(bridge.wait_idle(2))
            st = self._wait_closed(bridge)
            self.assertTrue(st["done"])
            self.assertTrue(st["closed"])

    def test_error_then_retry_and_success_closes_splash(self):
        bridge = _bridge("en")
        calls = []

        def attempt():
            calls.append(len(calls) + 1)
            if len(calls) == 1:
                return False, "No account"
            return True, ""

        bridge._run_attempt = attempt
        with _fast_timers():
            bridge.launch()
            self.assertTrue(bridge.wait_idle(2))
            st = bridge.get_status()
            self.assertFalse(st["done"])
            self.assertEqual(st["error"], "No account")
            res = bridge.retry()
            self.assertEqual(res, {"ok": True})
            self.assertTrue(bridge.wait_idle(2))
            st = self._wait_closed(bridge)
            self.assertTrue(st["done"])
            self.assertEqual(st["error"], "")
            self.assertTrue(st["closed"])
            self.assertFalse(bridge.retry().get("ok"))

    def test_retry_refused_while_running_or_without_error(self):
        bridge = _bridge()
        gate = threading.Event()
        bridge._run_attempt = lambda: (gate.wait(2), (True, ""))[1]
        with _fast_timers():
            bridge.launch()
            self.assertFalse(bridge.retry().get("ok"))
            gate.set()
            self.assertTrue(bridge.wait_idle(2))
            self._wait_closed(bridge)
            self.assertFalse(bridge.retry().get("ok"))

    def test_invalid_version_returns_2(self):
        self.assertEqual(mcnx_app._launch_direct(["MCNX.exe", "--launch", "../bad"]), 2)

    def test_cancel_stops_retry_and_marks_cancelled(self):
        bridge = _bridge()
        gate = threading.Event()
        bridge._run_attempt = lambda: (gate.wait(2), (False, "Some error"))[1]
        with _fast_timers():
            bridge.launch()
            self.assertTrue(bridge.cancel())
            self.assertTrue(bridge.is_cancelled())
            gate.set()
            self.assertTrue(bridge.wait_idle(2))
            st = bridge.get_status()
            self.assertTrue(st["cancelled"])
            self.assertTrue(st["closed"])
            self.assertEqual(st["error"], "")
            self.assertFalse(bridge.retry().get("ok"))

    def test_push_state_and_repair_notice(self):
        bridge = _bridge()
        pushed = []
        resized = []

        class FakeWin:
            def evaluate_js(self, code):
                pushed.append(code)

            def resize(self, w, h):
                resized.append((w, h))

            def destroy(self):
                pass

        bridge.attach_window(FakeWin())
        bridge.set_repair_notice("beta-1.0.jar movido para _conflitos")
        st = bridge.get_status()
        self.assertEqual(st["repair_notice"], "beta-1.0.jar movido para _conflitos")
        self.assertTrue(any("applyStatus" in c for c in pushed))
        self.assertIn((mcnx_app._SPLASH_W, mcnx_app._SPLASH_H_NOTICE), resized)

    def test_open_launcher_callback_closes_splash(self):
        bridge = _bridge()
        opened = []
        bridge._open_launcher_cb = lambda: (opened.append(True), True)[1]
        res = bridge.open_launcher()
        self.assertEqual(res, {"ok": True})
        self.assertEqual(opened, [True])
        self.assertTrue(bridge.is_cancelled())
        self.assertTrue(bridge.get_status()["closed"])

    def test_mod_conflict_classifier(self):
        self.assertTrue(mcnx_app._is_mod_conflict_error("Conflito de mods detectado antes de abrir"))
        self.assertTrue(mcnx_app._is_mod_conflict_error("ModResolutionException in fabric.mod.json"))
        self.assertFalse(mcnx_app._is_mod_conflict_error("Sessão Microsoft expirada"))
        self.assertFalse(mcnx_app._is_mod_conflict_error("Sem conexão com a internet"))

    def test_launch_mutex_blocks_duplicate_instance(self):
        h1 = mcnx_app._acquire_launch_mutex("unit_test_ver_1")
        self.assertIsNotNone(h1)
        try:
            if sys.platform == "win32":
                h2 = mcnx_app._acquire_launch_mutex("unit_test_ver_1")
                self.assertIsNone(h2)
        finally:
            mcnx_app._release_launch_mutex(h1)
        h3 = mcnx_app._acquire_launch_mutex("unit_test_ver_1")
        self.assertIsNotNone(h3)
        mcnx_app._release_launch_mutex(h3)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""СМОУК-СТРАЖ тела (В6/К6, штамп 2026-12-05): минимальная живость скелета дома.
Запуск локально и в CI: python3 tests/test_smoke.py"""
import glob, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from critic import should_regenerate

class Smouk(unittest.TestCase):
    def test_лицензия_есть(self):
        self.assertTrue(glob.glob(os.path.join(ROOT, "LICENSE*")), "LICENSE* отсутствует (DoD дома)")

    def test_безопасность_есть(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "SECURITY.md")), "SECURITY.md отсутствует (DoD дома)")

    def test_тело_не_пустое(self):
        entries = [e for e in os.listdir(ROOT) if not e.startswith(".")]
        self.assertGreaterEqual(len(entries), 3, f"тело почти пустое: {entries}")

    def test_ослеп_запускает_регенерацию(self):
        self.assertTrue(should_regenerate("ОСЛЕП"))
        self.assertFalse(should_regenerate("СОГЛАСОВАНА"))
        self.assertFalse(should_regenerate("ЗАМОЛК"))

if __name__ == "__main__":
    unittest.main(verbosity=1)

#!/usr/bin/env python3
"""Регрессии: неполный API-счёт не публикуется, конкурентные push не дают ложную тревогу."""
import importlib.util
import os
import unittest
import urllib.error
from email.message import Message
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location("karta_critic", os.path.join(ROOT, "scripts", "critic.py"))
critic = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(critic)

GEN_SPEC = importlib.util.spec_from_file_location("karta_generator", os.path.join(ROOT, "scripts", "gen_karta.py"))
generator = importlib.util.module_from_spec(GEN_SPEC)
GEN_SPEC.loader.exec_module(generator)


class SnapshotConsistency(unittest.TestCase):
    def test_rate_limit_fails_closed_instead_of_reusing_old_count(self):
        headers = Message()
        headers["X-RateLimit-Remaining"] = "0"
        headers["X-RateLimit-Reset"] = "1893456000"
        error = urllib.error.HTTPError(
            "https://api.github.com/repos/rtynbirf/example/commits?per_page=1",
            403, "rate limited", headers, None,
        )
        repos = [{"name": "example", "commits": 77}]
        with patch.object(generator.urllib.request, "urlopen", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, "неполный снимок"):
                generator._count_commits({"User-Agent": "test"}, repos)
        self.assertEqual(repos[0]["commits"], 77)

    def test_commit_delta_after_push_is_deferred(self):
        old = {
            "totals": {"repos": 2, "live": 2, "okamenelosti": 0, "forks": 0, "commits_total": 10},
            "repos": [
                {"name": "alpha", "pushed_at": "2026-12-01T00:00:00Z"},
                {"name": "beta", "pushed_at": "2026-12-01T00:00:00Z"},
            ],
        }
        live = [
            {"name": "alpha", "pushed_at": "2026-12-08T00:00:00Z", "archived": False, "fork": False, "commits": 6},
            {"name": "beta", "pushed_at": "2026-12-01T00:00:00Z", "archived": False, "fork": False, "commits": 5},
        ]
        new, diffs, deferred = critic.compare_snapshot(old, live)
        self.assertEqual(new["commits_total"], 11)
        self.assertEqual(diffs, [])
        self.assertIn("alpha", deferred[0])

    def test_commit_delta_without_push_remains_alarm(self):
        old = {
            "totals": {"repos": 1, "live": 1, "okamenelosti": 0, "forks": 0, "commits_total": 10},
            "repos": [{"name": "alpha", "pushed_at": "2026-12-01T00:00:00Z"}],
        }
        live = [{"name": "alpha", "pushed_at": "2026-12-01T00:00:00Z",
                 "archived": False, "fork": False, "commits": 11}]
        _, diffs, deferred = critic.compare_snapshot(old, live)
        self.assertEqual(deferred, [])
        self.assertEqual(diffs, ["commits_total: 10 → 11"])

    def test_repository_count_mismatch_is_never_deferred(self):
        old = {
            "totals": {"repos": 2, "live": 2, "okamenelosti": 0, "forks": 0, "commits_total": 10},
            "repos": [
                {"name": "alpha", "pushed_at": "2026-12-01T00:00:00Z"},
                {"name": "beta", "pushed_at": "2026-12-01T00:00:00Z"},
            ],
        }
        live = [{"name": "alpha", "pushed_at": "2026-12-08T00:00:00Z",
                 "archived": False, "fork": False, "commits": 11}]
        _, diffs, deferred = critic.compare_snapshot(old, live)
        self.assertEqual(deferred, ["commits_total: 10 → 11; после снимка были push в: alpha"])
        self.assertIn("repos: 2 → 1", diffs)
        self.assertIn("live: 2 → 1", diffs)


if __name__ == "__main__":
    unittest.main(verbosity=2)

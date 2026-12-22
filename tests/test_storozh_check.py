import datetime as dt
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from scripts.storozh_check import age_diagnosis


class AgeDiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)

    def test_fresh_stamp_is_healthy(self):
        stamp = self.now - dt.timedelta(minutes=45)
        self.assertIsNone(age_diagnosis(stamp, self.now, 3.0))

    def test_stale_stamp_is_alarm(self):
        stamp = self.now - dt.timedelta(hours=4)
        self.assertIn("молчит 4.0 ч", age_diagnosis(stamp, self.now, 3.0))

    def test_future_stamp_is_alarm(self):
        stamp = self.now + dt.timedelta(minutes=10)
        self.assertIn("штамп из будущего", age_diagnosis(stamp, self.now, 3.0))

    def test_small_clock_skew_is_tolerated(self):
        stamp = self.now + dt.timedelta(minutes=4)
        self.assertIsNone(age_diagnosis(stamp, self.now, 3.0))


if __name__ == "__main__":
    unittest.main()

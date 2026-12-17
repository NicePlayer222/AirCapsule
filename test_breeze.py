"""No network calls. Simulate the miIO device and use a private temporary receipt."""

import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import breeze as m


class Fake:
    def __init__(self):
        self.s = dict(power="on", mode="auto", favorite_level=3, motor1_speed=350)
        self.writes = []

    def status(self):
        return self.s.copy()

    def set_favorite_level(self, n):
        self.s["favorite_level"] = n
        self.writes.append(n)

    def set_mode(self, mode):
        self.s["mode"] = mode

    def set_power(self, p):
        self.s["power"] = "on" if p else "off"


class Tests(unittest.TestCase):
    def setUp(self):
        self.device = Fake()
        self.stop = threading.Event()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        for p in [
            patch.object(m, "receipt", Path(self.temp.name) / "session.json"),
            patch.object(m.b, "connect", return_value=self.device),
            patch.object(
                m.b,
                "confirm",
                side_effect=lambda d, check: d.status() if check(d.status()) else self.fail(),
            ),
            patch.multiple(m, TOTAL=0.25, UP=0.07, DOWN=0.1),
        ]:
            p.start()
            self.addCleanup(p.stop)

    def test_duration_changes_hold_only(self):
        for total in (60, 300, 7200):
            elapsed = [0.0]
            events = []

            def advance(seconds):
                elapsed[0] += seconds

            def record(stage, end, state):
                events.append((stage, elapsed[0]))

            with (
                patch.multiple(m, UP=12, DOWN=15),
                patch.object(m, "clock", side_effect=lambda: elapsed[0]),
                patch.object(self.stop, "wait", side_effect=advance),
                patch.object(m.time, "sleep", side_effect=advance),
            ):
                m.cycle(self.stop, record, total)
            self.assertEqual(next(t for stage, t in events if stage == "hold"), 12)
            self.assertEqual(next(t for stage, t in events if stage == "down"), total - 15)
            self.assertEqual(elapsed[0], total)

    def test_normal(self):
        s = m.cycle(self.stop, lambda *args: None)
        self.assertEqual(self.device.writes, [1, 2, 4, 6, 8, 9, 10, 9, 8, 6, 4, 2, 1, 3])
        self.assertEqual(s["mode"], "auto")
        self.assertFalse(m.receipt.exists())

    def test_early(self):
        def stop(stage, end, s):
            if s["favorite_level"] == 4:
                self.stop.set()

        m.cycle(self.stop, stop)
        self.assertEqual(self.device.writes, [1, 2, 4, 2, 1, 3])

    def test_mijia_off(self):
        def off(stage, end, s):
            if stage == "hold":
                self.device.set_power(False)

        self.assertEqual(m.cycle(self.stop, off)["power"], "off")

    def test_interrupted_command(self):
        m.remember(3, 8, 6)
        self.device.s.update(mode="favorite", favorite_level=6)
        self.assertEqual(m.recover(self.device)["mode"], "auto")
        self.assertEqual(self.device.writes, [3])

    def test_user_override(self):
        m.remember(3, 8, 6)
        self.device.s.update(mode="favorite", favorite_level=11)
        self.assertEqual(m.recover(self.device)["mode"], "favorite")
        self.assertFalse(self.device.writes)

    def test_high_setting(self):
        self.device.s.update(favorite_level=16)
        m.cycle(self.stop, lambda *args: None)
        self.assertLessEqual(max(self.device.writes), 14)


if __name__ == "__main__":
    unittest.main()

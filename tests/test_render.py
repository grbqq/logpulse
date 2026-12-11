"""render.py testleri."""

import unittest

from logpulse.monitor import Monitor
from logpulse.render import bar, dashboard


class BarTests(unittest.TestCase):
    def test_empty_bar(self):
        self.assertEqual(bar(0, 10, width=5), ".....")

    def test_full_bar(self):
        self.assertEqual(bar(10, 10, width=5), "#####")

    def test_half_bar(self):
        self.assertEqual(bar(5, 10, width=6), "###...")

    def test_zero_maximum(self):
        self.assertEqual(bar(3, 0, width=4), "....")


class DashboardTests(unittest.TestCase):
    def test_contains_path_and_counts(self):
        monitor = Monitor()
        monitor.add("ERROR", 1.0)
        monitor.add("INFO", 2.0)
        text = dashboard(monitor, "app.log", elapsed=12.0, alerts=[], color=False)
        self.assertIn("app.log", text)
        self.assertIn("ERROR", text)
        self.assertIn("INFO", text)
        self.assertIn("alarm yok", text)


if __name__ == "__main__":
    unittest.main()

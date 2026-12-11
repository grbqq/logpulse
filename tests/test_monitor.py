"""monitor.py testleri — zaman kontrollü sentetik olaylarla."""

import unittest

from logpulse.monitor import Monitor


def feed(monitor, level, count, start, step=0.0):
    """start anından itibaren `count` olay ekle."""
    result = None
    for index in range(count):
        result = monitor.add(level, start + index * step) or result
    return result


class SpikeTests(unittest.TestCase):
    def make_monitor(self):
        # 10 sn pencere, 6 pencere geçmiş, 3x eşik, en az 3 olay
        return Monitor(window=10, baseline_windows=6, threshold=3, min_count=3, cooldown=15)

    def test_detects_sudden_error_spike(self):
        monitor = self.make_monitor()

        # 0-60 sn arası sakin: her 5 sn'de 1 hata -> pencere başına ~2
        for tick in range(12):
            monitor.add("ERROR", tick * 5.0)

        # 61 sn'de ani patlama: 10 hata
        anomaly = None
        for index in range(10):
            anomaly = monitor.add("ERROR", 61.0 + index * 0.1) or anomaly

        self.assertIsNotNone(anomaly)
        self.assertEqual(anomaly.level, "ERROR")
        self.assertGreaterEqual(anomaly.count, 5)
        self.assertGreater(anomaly.ratio, 2.0)

    def test_no_alert_for_steady_traffic(self):
        monitor = self.make_monitor()
        alerts = []
        for tick in range(60):
            if tick % 5 == 0:
                alerts.append(monitor.add("INFO", float(tick)))
        self.assertFalse(any(alerts))

    def test_no_alert_below_min_count(self):
        monitor = self.make_monitor()
        # 2 hata: min_count (3) altında kaldığı için alarm olmamalı
        self.assertIsNone(monitor.add("ERROR", 100.0))
        self.assertIsNone(monitor.add("ERROR", 100.5))

    def test_cooldown_suppresses_repeat(self):
        monitor = self.make_monitor()
        for tick in range(12):
            monitor.add("ERROR", tick * 5.0)

        first = None
        for index in range(10):
            first = monitor.add("ERROR", 61.0 + index * 0.1) or first
        self.assertIsNotNone(first)

        # cooldown süresi içinde tekrar patlama -> yeni alarm yok
        second = None
        for index in range(10):
            second = monitor.add("ERROR", 63.0 + index * 0.1) or second
        self.assertIsNone(second)

        # geçmiş pencereler temizlendikten sonra yeniden alarm
        third = None
        for index in range(10):
            third = monitor.add("ERROR", 200.0 + index * 0.1) or third
        self.assertIsNotNone(third)


class CountTests(unittest.TestCase):
    def test_counts_only_current_window(self):
        monitor = Monitor(window=10)
        monitor.add("ERROR", 0.0)
        monitor.add("ERROR", 5.0)
        monitor.add("ERROR", 100.0)
        self.assertEqual(monitor.counts(now=101.0)["ERROR"], 1)

    def test_total_counter(self):
        monitor = Monitor()
        for index in range(5):
            monitor.add("INFO", float(index))
        self.assertEqual(monitor.total, 5)

    def test_invalid_window_rejected(self):
        with self.assertRaises(ValueError):
            Monitor(window=0)


if __name__ == "__main__":
    unittest.main()

"""parser.py testleri."""

import unittest
from datetime import datetime

from logpulse.parser import normalize_level, parse_line, parse_timestamp


class LevelTests(unittest.TestCase):
    def test_detects_common_levels(self):
        self.assertEqual(parse_line("2026-01-01 INFO started").level, "INFO")
        self.assertEqual(parse_line("ERROR database down").level, "ERROR")
        self.assertEqual(parse_line("debug: cache hit").level, "DEBUG")

    def test_normalizes_aliases(self):
        self.assertEqual(normalize_level("warning"), "WARN")
        self.assertEqual(normalize_level("FATAL"), "CRITICAL")
        self.assertEqual(normalize_level("crit"), "CRITICAL")

    def test_unknown_level_is_other(self):
        self.assertEqual(parse_line("just a plain line").level, "OTHER")

    def test_missing_known_level_falls_back(self):
        # 'information' kelimesi INFO sanılmamalı (kelime sınırı)
        self.assertEqual(parse_line("information about the build").level, "OTHER")


class TimestampTests(unittest.TestCase):
    def test_parses_iso_timestamp(self):
        record = parse_line("2026-12-11 20:00:01 ERROR boom")
        self.assertEqual(record.timestamp, datetime(2026, 12, 11, 20, 0, 1))

    def test_parses_common_log_format(self):
        record = parse_line('[11/Dec/2026:20:00:01 +0300] "GET / HTTP/1.1" 500')
        self.assertEqual(record.timestamp, datetime(2026, 12, 11, 20, 0, 1))

    def test_no_timestamp(self):
        self.assertIsNone(parse_timestamp("ERROR no date here"))

    def test_invalid_date_returns_none(self):
        self.assertIsNone(parse_timestamp("2026-13-45 99:99:99 ERROR"))


if __name__ == "__main__":
    unittest.main()

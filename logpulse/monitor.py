"""Zaman pencereli anomali tespiti.

Fikir basit: bir seviyenin son `window` saniyedeki sayısını, önceki
`baseline_windows` pencerenin ortalamasıyla karşılaştır. Sayı, ortalamanın
`threshold` katını aşıyorsa (ve en az `min_count` ise) anomali say.

Aynı seviye için `cooldown` saniye boyunca tekrar alarm üretilmez.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Anomaly:
    """Tespit edilen ani artış."""

    level: str
    count: int
    baseline: float
    ratio: float
    at: float

    def describe(self) -> str:
        return (
            f"{self.level}: son pencerede {self.count} olay "
            f"(normal ~{self.baseline:.1f}, {self.ratio:.1f}x)"
        )


class Monitor:
    """Olayları besleyerek anlık anomali tespiti yapar."""

    def __init__(
        self,
        window: float = 10.0,
        baseline_windows: int = 6,
        threshold: float = 3.0,
        min_count: int = 3,
        cooldown: float = 15.0,
    ):
        if window <= 0:
            raise ValueError("window pozitif olmalı")
        if baseline_windows < 1:
            raise ValueError("baseline_windows en az 1 olmalı")

        self.window = window
        self.baseline_windows = baseline_windows
        self.threshold = threshold
        self.min_count = min_count
        self.cooldown = cooldown

        self._events: dict[str, deque] = defaultdict(deque)
        self._last_alert: dict[str, float] = {}
        self.total = 0

    # -- besleme ---------------------------------------------------------
    def add(self, level: str, now: float | None = None) -> Anomaly | None:
        """Bir olayı kaydet; ani artış oluştuysa Anomaly döndür."""
        now = time.time() if now is None else now
        self.total += 1
        self._events[level].append(now)
        self._prune(now)
        return self._check(level, now)

    # -- sorgu -----------------------------------------------------------
    def counts(self, now: float | None = None) -> dict[str, int]:
        """Son penceredeki seviye başına olay sayısı."""
        now = time.time() if now is None else now
        start = now - self.window
        return {
            level: sum(1 for ts in events if ts >= start)
            for level, events in self._events.items()
        }

    def last_alert(self, level: str) -> float | None:
        return self._last_alert.get(level)

    # -- iç işleyiş ------------------------------------------------------
    def _prune(self, now: float) -> None:
        horizon = now - self.window * (self.baseline_windows + 1)
        for events in self._events.values():
            while events and events[0] < horizon:
                events.popleft()

    def _check(self, level: str, now: float) -> Anomaly | None:
        events = self._events[level]
        window_start = now - self.window
        current = sum(1 for ts in events if ts >= window_start)

        if current < self.min_count:
            return None

        base_start = window_start - self.window * self.baseline_windows
        baseline_total = sum(1 for ts in events if base_start <= ts < window_start)
        baseline = baseline_total / self.baseline_windows

        # Eşik: ya ortalamanın threshold katı, ya da en az +3 olay.
        # +3 marjı, düzenli trafiğin pencere sınırındaki dalgalanmasını eler.
        if current <= max(baseline * self.threshold, baseline + 3):
            return None

        if now - self._last_alert.get(level, float("-inf")) < self.cooldown:
            return None

        self._last_alert[level] = now
        ratio = current / baseline if baseline else float("inf")
        return Anomaly(level=level, count=current, baseline=baseline, ratio=ratio, at=now)

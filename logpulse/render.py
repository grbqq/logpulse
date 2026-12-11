"""Terminal çıktısı: renkler, çubuklar, canlı panel."""

from __future__ import annotations

from datetime import datetime

from .monitor import Anomaly, Monitor

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CLEAR = "\033[H\033[2J"

LEVEL_COLORS = {
    "TRACE": "\033[90m",
    "DEBUG": "\033[36m",
    "INFO": "\033[32m",
    "NOTICE": "\033[34m",
    "WARN": "\033[33m",
    "ERROR": "\033[31m",
    "CRITICAL": "\033[1;31m",
    "OTHER": "\033[37m",
}

LEVEL_ORDER = ("CRITICAL", "ERROR", "WARN", "NOTICE", "INFO", "DEBUG", "TRACE", "OTHER")


def colorize(text: str, color_code: str, enabled: bool = True) -> str:
    if not enabled:
        return text
    return f"{color_code}{text}{RESET}"


def bar(value: int, maximum: int, width: int = 24) -> str:
    """Basit metin çubuğu."""
    if maximum <= 0:
        return "." * width
    filled = min(width, round(value / maximum * width))
    return "#" * filled + "." * (width - filled)


def _fmt_seconds(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def _fmt_clock(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp).strftime("%H:%M:%S")


def dashboard(
    monitor: Monitor,
    path: str,
    elapsed: float,
    alerts: list[Anomaly],
    color: bool = True,
) -> str:
    """Canlı panelin tam metni."""
    counts = monitor.counts()
    lines = [
        colorize(f"logpulse · {path}", BOLD, color),
        colorize(
            f"süre {_fmt_seconds(elapsed)} · toplam {monitor.total} satır · "
            f"pencere {monitor.window:g}s · eşik {monitor.threshold:g}x",
            DIM,
            color,
        ),
        "",
    ]

    maximum = max(counts.values(), default=0)
    for level in LEVEL_ORDER:
        if level not in counts:
            continue
        count = counts[level]
        name = colorize(f"{level:<8}", LEVEL_COLORS.get(level, ""), color)
        lines.append(f"  {name} {bar(count, maximum)} {count:>4}")

    lines.append("")
    if alerts:
        lines.append(colorize("son alarmlar", BOLD, color))
        for anomaly in alerts[-5:]:
            stamp = _fmt_clock(anomaly.at)
            ratio = "∞" if anomaly.ratio == float("inf") else f"{anomaly.ratio:.1f}x"
            text = (
                f"{anomaly.level}: son pencerede {anomaly.count} olay "
                f"(normal ~{anomaly.baseline:.1f}, {ratio})"
            )
            lines.append(f"  {colorize('!', LEVEL_COLORS['ERROR'], color)} {stamp} {text}")
    else:
        lines.append(colorize("alarm yok — normal seyir", DIM, color))

    return "\n".join(lines)

"""Log satırlarını seviye ve zaman damgasına göre ayrıştır."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

# Tanınan seviyeler (kanonik yazım)
LEVELS = ("TRACE", "DEBUG", "INFO", "NOTICE", "WARN", "ERROR", "CRITICAL")

# Farklı yazımları kanonik hale getir
ALIASES = {
    "WARNING": "WARN",
    "FATAL": "CRITICAL",
    "ERR": "ERROR",
    "CRIT": "CRITICAL",
}

LEVEL_RE = re.compile(
    r"\b(" + "|".join(LEVELS + tuple(ALIASES)) + r")\b",
    re.IGNORECASE,
)

# 2026-12-11 20:00:01 veya 2026-12-11T20:00:01.123
TS_ISO = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})")
# [11/Dec/2026:20:00:01 +0300] (common log format)
TS_CLF = re.compile(r"\[(\d{2}/\w{3}/\d{4}:\d{2}:\d{2}:\d{2})")


@dataclass(frozen=True)
class Record:
    """Tek bir log satırının ayrıştırılmış hali."""

    level: str
    line: str
    timestamp: datetime | None = None


def normalize_level(raw: str) -> str:
    """'warning' -> 'WARN', 'fatal' -> 'CRITICAL'; bilinmeyen -> 'OTHER'."""
    upper = raw.strip().upper()
    if upper in LEVELS:
        return upper
    return ALIASES.get(upper, "OTHER")


def parse_timestamp(line: str) -> datetime | None:
    """Satırdaki ilk zaman damgasını bul (yoksa None)."""
    match = TS_ISO.search(line)
    if match:
        try:
            return datetime.strptime(f"{match.group(1)} {match.group(2)}", "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None

    match = TS_CLF.search(line)
    if match:
        try:
            return datetime.strptime(match.group(1), "%d/%b/%Y:%H:%M:%S")
        except ValueError:
            return None

    return None


def parse_line(line: str) -> Record:
    """Bir log satırını Record'a çevir. Seviye yoksa 'OTHER' olur."""
    match = LEVEL_RE.search(line)
    level = normalize_level(match.group(1)) if match else "OTHER"
    return Record(level=level, line=line.rstrip("\n"), timestamp=parse_timestamp(line))

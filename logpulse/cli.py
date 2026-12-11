"""logpulse komut satırı."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter

from . import __version__
from .monitor import Monitor
from .parser import LEVELS, parse_line
from .render import CLEAR, DIM, LEVEL_COLORS, LEVEL_ORDER, colorize, dashboard


def _read_lines(path: str):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            yield line


def cmd_scan(args: argparse.Namespace) -> int:
    if not os.path.exists(args.path):
        print(f"dosya bulunamadı: {args.path}", file=sys.stderr)
        return 1

    counts: Counter = Counter()
    first_ts = last_ts = None
    total = 0
    for line in _read_lines(args.path):
        record = parse_line(line)
        counts[record.level] += 1
        total += 1
        if record.timestamp:
            first_ts = first_ts or record.timestamp
            last_ts = record.timestamp

    if args.json:
        print(json.dumps({"total": total, "levels": dict(counts)}, ensure_ascii=False, indent=2))
        return 0

    color = not args.no_color and sys.stdout.isatty()
    print(colorize(f"logpulse raporu · {args.path}", "\033[1m", color))
    span = ""
    if first_ts and last_ts:
        span = f" · aralık {first_ts:%Y-%m-%d %H:%M:%S} → {last_ts:%H:%M:%S}"
    print(colorize(f"toplam {total} satır{span}", DIM, color))
    print()

    maximum = max(counts.values(), default=0)
    for level in LEVEL_ORDER:
        if not counts.get(level):
            continue
        name = colorize(f"{level:<8}", LEVEL_COLORS.get(level, ""), color)
        filled = min(24, round(counts[level] / maximum * 24)) if maximum else 0
        print(f"  {name} {'#' * filled}{'.' * (24 - filled)} {counts[level]:>5}")

    errors = counts.get("ERROR", 0) + counts.get("CRITICAL", 0)
    print()
    print(colorize(f"hata/critical: {errors}", "\033[31m" if errors else DIM, color))
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    if not os.path.exists(args.path):
        print(f"dosya bulunamadı: {args.path}", file=sys.stderr)
        return 1

    monitor = Monitor(
        window=args.window,
        baseline_windows=args.baseline_windows,
        threshold=args.threshold,
        min_count=args.min_count,
        cooldown=args.cooldown,
    )
    color = not args.no_color and sys.stdout.isatty()
    tty = sys.stdout.isatty()
    alerts: list = []
    started = time.time()
    last_draw = 0.0

    def draw() -> None:
        panel = dashboard(monitor, args.path, time.time() - started, alerts, color=color)
        if tty:
            sys.stdout.write(CLEAR + panel + "\n")
        else:
            print(panel)
        sys.stdout.flush()

    print(f"izleniyor: {args.path} (Ctrl-C ile çık)", file=sys.stderr)
    with open(args.path, "r", encoding="utf-8", errors="replace") as handle:
        if not args.from_start:
            handle.seek(0, os.SEEK_END)
        try:
            while True:
                line = handle.readline()
                if line:
                    record = parse_line(line)
                    anomaly = monitor.add(record.level, time.time())
                    if anomaly:
                        alerts.append(anomaly)
                        alerts[:] = alerts[-20:]
                    continue

                now = time.time()
                if now - last_draw >= args.interval:
                    draw()
                    last_draw = now

                if args.duration and now - started >= args.duration:
                    break
                time.sleep(min(0.2, args.interval))
        except KeyboardInterrupt:
            pass

    draw()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="logpulse",
        description="Log dosyalarını izle, ani hata artışlarını yakala.",
    )
    parser.add_argument("--version", action="version", version=f"logpulse {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("path", help="log dosyası yolu")
    common.add_argument("--json", action="store_true", help="JSON çıktı (yalnızca scan)")
    common.add_argument("--no-color", action="store_true", help="renkleri kapat")

    p_scan = sub.add_parser("scan", parents=[common], help="dosyayı tara ve özet çıkar")
    p_scan.set_defaults(func=cmd_scan)

    p_watch = sub.add_parser("watch", parents=[common], help="canlı izle ve anomali yakala")
    p_watch.add_argument("--window", type=float, default=10.0, help="pencere süresi (sn)")
    p_watch.add_argument("--baseline-windows", type=int, default=6, help="kaç pencere geçmiş")
    p_watch.add_argument("--threshold", type=float, default=3.0, help="kaç kat artış alarm sayılır")
    p_watch.add_argument("--min-count", type=int, default=3, help="alarm için en az olay sayısı")
    p_watch.add_argument("--cooldown", type=float, default=15.0, help="aynı seviye için bekleme (sn)")
    p_watch.add_argument("--interval", type=float, default=1.0, help="ekran yenileme aralığı (sn)")
    p_watch.add_argument("--from-start", action="store_true", help="dosyanın başından oku")
    p_watch.add_argument("--duration", type=float, default=0.0, help="bu kadar sn sonra çık (0 = sonsuz)")
    p_watch.set_defaults(func=cmd_watch)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

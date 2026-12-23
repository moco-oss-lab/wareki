#!/usr/bin/env python3
"""wareki - convert between Gregorian dates and Japanese era (wareki) dates.

Examples:
    wareki 2026-12-23          -> 令和8年12月23日 (R8.12.23)
    wareki 令和8年12月23日      -> 2026-12-23
    wareki R8.12.23            -> 2026-12-23
    wareki                     -> today, in both forms
    wareki --eras              -> list the supported eras

Era boundaries follow the Japanese calendar as used by ICU:
Meiji from 1868-09-08, Taisho from 1912-07-30, Showa from 1926-12-25,
Heisei from 1989-01-08, Reiwa from 2019-05-01.
Standard library only.
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Era:
    name: str        # kanji, e.g. 令和
    reading: str     # romaji, e.g. Reiwa
    letter: str      # single-letter code, e.g. R
    start: date      # first day of the era
    end: date | None  # last day of the era (None = current)


ERAS = [
    Era("明治", "Meiji", "M", date(1868, 9, 8), date(1912, 7, 29)),
    Era("大正", "Taisho", "T", date(1912, 7, 30), date(1926, 12, 24)),
    Era("昭和", "Showa", "S", date(1926, 12, 25), date(1989, 1, 7)),
    Era("平成", "Heisei", "H", date(1989, 1, 8), date(2019, 4, 30)),
    Era("令和", "Reiwa", "R", date(2019, 5, 1), None),
]

_BY_NAME = {e.name: e for e in ERAS}
_BY_LETTER = {e.letter: e for e in ERAS}
_BY_READING = {e.reading.lower(): e for e in ERAS}


def to_wareki(d: date) -> tuple[Era, int]:
    """Return (era, era_year) for a Gregorian date."""
    for era in reversed(ERAS):
        if d >= era.start:
            return era, d.year - era.start.year + 1
    raise ValueError(
        f"{d.isoformat()} is before {ERAS[0].name} "
        f"({ERAS[0].start.isoformat()}); earlier eras are not supported"
    )


def from_wareki(era: Era, era_year: int, month: int, day: int) -> date:
    """Convert an era date to Gregorian, validating it lies inside the era."""
    if era_year < 1:
        raise ValueError(f"era year must be >= 1, got {era_year}")
    year = era.start.year + era_year - 1
    try:
        d = date(year, month, day)
    except ValueError as exc:
        raise ValueError(f"invalid date: {exc}") from exc
    if d < era.start or (era.end is not None and d > era.end):
        span_end = era.end.isoformat() if era.end else "present"
        raise ValueError(
            f"{era.name}{era_year}年{month}月{day}日 ({d.isoformat()}) is outside "
            f"{era.name} ({era.start.isoformat()} .. {span_end})"
        )
    return d


def format_wareki(d: date) -> str:
    era, year = to_wareki(d)
    year_label = "元年" if year == 1 else f"{year}年"
    return f"{era.name}{year_label}{d.month}月{d.day}日"


def format_short(d: date) -> str:
    era, year = to_wareki(d)
    return f"{era.letter}{year}.{d.month}.{d.day}"


# 令和8年12月23日 / 令和元年5月1日 / 平成31/4/30 / reiwa 8-12-23
_KANJI_RE = re.compile(
    r"^(明治|大正|昭和|平成|令和)\s*(元|\d+)\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日?$"
)
# R8.12.23 / H31/4/30 / S64-1-7 / Reiwa8.12.23
_CODE_RE = re.compile(
    r"^([MTSHR]|meiji|taisho|showa|heisei|reiwa)\s*(\d+)[.\-/](\d{1,2})[.\-/](\d{1,2})$",
    re.IGNORECASE,
)
_GREGORIAN_RE = re.compile(r"^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})$")


def parse(text: str) -> date:
    """Parse a Gregorian or wareki date string into a datetime.date."""
    text = text.strip()
    m = _KANJI_RE.match(text)
    if m:
        era = _BY_NAME[m.group(1)]
        year = 1 if m.group(2) == "元" else int(m.group(2))
        return from_wareki(era, year, int(m.group(3)), int(m.group(4)))
    m = _CODE_RE.match(text)
    if m:
        key = m.group(1)
        era = _BY_LETTER[key.upper()] if len(key) == 1 else _BY_READING[key.lower()]
        return from_wareki(era, int(m.group(2)), int(m.group(3)), int(m.group(4)))
    m = _GREGORIAN_RE.match(text)
    if m:
        try:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError as exc:
            raise ValueError(f"invalid date: {exc}") from exc
        to_wareki(d)  # raises if before Meiji
        return d
    raise ValueError(
        f"cannot parse {text!r}; try 2026-12-23, 令和8年12月23日, or R8.12.23"
    )


def describe(d: date) -> dict:
    era, year = to_wareki(d)
    return {
        "gregorian": d.isoformat(),
        "wareki": format_wareki(d),
        "short": format_short(d),
        "era": era.name,
        "era_reading": era.reading,
        "era_year": year,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="wareki",
        description="Convert between Gregorian and Japanese era (wareki) dates.",
    )
    parser.add_argument(
        "dates", nargs="*",
        help="dates like 2026-12-23, 令和8年12月23日, R8.12.23 "
             "(default: today; '-' reads lines from stdin)",
    )
    parser.add_argument("--eras", action="store_true", help="list supported eras")
    parser.add_argument("--json", action="store_true", help="output JSON")
    args = parser.parse_args(argv)

    if args.eras:
        rows = [
            {
                "era": e.name, "reading": e.reading, "letter": e.letter,
                "start": e.start.isoformat(),
                "end": e.end.isoformat() if e.end else None,
            }
            for e in ERAS
        ]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for r in rows:
                print(f"{r['era']} ({r['reading']}, {r['letter']}): "
                      f"{r['start']} .. {r['end'] or 'present'}")
        return 0

    inputs = args.dates
    if inputs == ["-"]:
        inputs = [line.strip() for line in sys.stdin if line.strip()]
    if not inputs:
        inputs = [date.today().isoformat()]

    results, errors = [], []
    for text in inputs:
        try:
            results.append(describe(parse(text)))
        except ValueError as exc:
            errors.append(f"{text}: {exc}")

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(f"{r['gregorian']}  {r['wareki']}  ({r['short']})")
    for err in errors:
        print(f"error: {err}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

from wareki import ERAS, format_short, format_wareki, from_wareki, parse, to_wareki

HERE = Path(__file__).parent


def run(*args, stdin=None):
    return subprocess.run(
        [sys.executable, str(HERE / 'wareki.py'), *args],
        capture_output=True, text=True, input=stdin,
    )


class TestWareki(unittest.TestCase):

    # --- Gregorian -> wareki -------------------------------------------------

    def test_reiwa(self):
        self.assertTrue(format_wareki(date(2026, 12, 23)) == "令和8年12月23日")
        self.assertTrue(format_short(date(2026, 12, 23)) == "R8.12.23")


    def test_reiwa_first_day_is_gannen(self):
        self.assertTrue(format_wareki(date(2019, 5, 1)) == "令和元年5月1日")


    def test_heisei_last_day(self):
        self.assertTrue(format_wareki(date(2019, 4, 30)) == "平成31年4月30日")


    def test_showa_heisei_boundary(self):
        self.assertTrue(format_wareki(date(1989, 1, 7)) == "昭和64年1月7日")
        self.assertTrue(format_wareki(date(1989, 1, 8)) == "平成元年1月8日")


    def test_taisho_showa_boundary(self):
        self.assertTrue(format_wareki(date(1926, 12, 24)) == "大正15年12月24日")
        self.assertTrue(format_wareki(date(1926, 12, 25)) == "昭和元年12月25日")


    def test_meiji_taisho_boundary(self):
        self.assertTrue(format_wareki(date(1912, 7, 29)) == "明治45年7月29日")
        self.assertTrue(format_wareki(date(1912, 7, 30)) == "大正元年7月30日")


    def test_meiji_first_supported_day(self):
        self.assertTrue(format_wareki(date(1868, 9, 8)) == "明治元年9月8日")


    def test_before_meiji_rejected(self):
        with self.assertRaises(ValueError):
            to_wareki(date(1868, 9, 7))


    def test_era_year_counts_calendar_years(self):
        # Reiwa 1 covers only May-Dec 2019; 2020-01-01 is already Reiwa 2.
        self.assertTrue(format_wareki(date(2020, 1, 1)) == "令和2年1月1日")



    # --- wareki -> Gregorian -------------------------------------------------

    def test_parse_kanji(self):
        self.assertTrue(parse("令和8年12月23日") == date(2026, 12, 23))


    def test_parse_kanji_gannen(self):
        self.assertTrue(parse("平成元年1月8日") == date(1989, 1, 8))


    def test_parse_letter_code(self):
        self.assertTrue(parse("R8.12.23") == date(2026, 12, 23))
        self.assertTrue(parse("H31/4/30") == date(2019, 4, 30))
        self.assertTrue(parse("S64-1-7") == date(1989, 1, 7))


    def test_parse_romaji(self):
        self.assertTrue(parse("reiwa8.12.23") == date(2026, 12, 23))


    def test_parse_gregorian_separators(self):
        self.assertTrue(parse("2026/12/23") == date(2026, 12, 23))
        self.assertTrue(parse("2026.12.23") == date(2026, 12, 23))


    def test_parse_outside_era_rejected(self):
        # Heisei ended 2019-04-30, so Heisei 31 May does not exist.
        with self.assertRaises(ValueError):
            parse("平成31年5月1日")
        # Reiwa did not start until 2019-05-01.
        with self.assertRaises(ValueError):
            parse("令和元年4月30日")
        # Showa 64 lasted only 7 days.
        with self.assertRaises(ValueError):
            parse("S64.1.8")


    def test_parse_invalid_calendar_date(self):
        with self.assertRaises(ValueError):
            parse("令和5年2月29日")  # 2023 was not a leap year
        self.assertTrue(parse("令和6年2月29日") == date(2024, 2, 29))


    def test_parse_garbage(self):
        with self.assertRaises(ValueError):
            parse("next friday")


    def test_round_trip_all_eras(self):
        for era in ERAS:
            for d in (era.start, era.end or date(2026, 12, 23)):
                self.assertTrue(parse(format_wareki(d)) == d)
                self.assertTrue(parse(format_short(d)) == d)


    def test_from_wareki_year_zero_rejected(self):
        with self.assertRaises(ValueError):
            from_wareki(ERAS[-1], 0, 5, 1)



    # --- CLI -----------------------------------------------------------------

    def test_cli_convert(self):
        r = run("2026-12-23", "平成31年4月30日")
        self.assertTrue(r.returncode == 0)
        self.assertTrue("令和8年12月23日" in r.stdout)
        self.assertTrue("2019-04-30" in r.stdout)


    def test_cli_json(self):
        r = run("--json", "R8.12.23")
        self.assertTrue(r.returncode == 0)
        (row,) = json.loads(r.stdout)
        self.assertEqual(row, {
            "gregorian": "2026-12-23", "wareki": "令和8年12月23日",
            "short": "R8.12.23", "era": "令和", "era_reading": "Reiwa",
            "era_year": 8,
        })


    def test_cli_eras(self):
        r = run("--eras")
        self.assertTrue(r.returncode == 0)
        for name in ("明治", "大正", "昭和", "平成", "令和"):
            self.assertTrue(name in r.stdout)


    def test_cli_stdin_and_error_exit(self):
        r = run("-", stdin="2026-12-23\n平成31年5月1日\n")
        self.assertTrue(r.returncode == 1)
        self.assertTrue("令和8年12月23日" in r.stdout)
        self.assertTrue("error" in r.stderr)


if __name__ == '__main__':
    unittest.main()

# wareki

Convert between Gregorian dates and Japanese era dates (和暦, *wareki*) —
明治 (Meiji), 大正 (Taisho), 昭和 (Showa), 平成 (Heisei), 令和 (Reiwa) —
from the command line. Python standard library only.

Era boundaries follow the Japanese calendar as used by ICU
(Meiji from 1868-09-08, Taisho from 1912-07-30, Showa from 1926-12-25,
Heisei from 1989-01-08, Reiwa from 2019-05-01). Dates before Meiji are
rejected, and so are era dates that never existed — `平成31年5月1日`
is an error, because Heisei ended on 2019-04-30.

## Usage

```sh
python3 wareki.py 2026-12-23
# 2026-12-23  令和8年12月23日  (R8.12.23)

python3 wareki.py 令和8年12月23日 平成31年4月30日 R8.12.23 S64-1-7
# 2026-12-23  令和8年12月23日  (R8.12.23)
# 2019-04-30  平成31年4月30日  (H31.4.30)
# 2026-12-23  令和8年12月23日  (R8.12.23)
# 1989-01-07  昭和64年1月7日  (S64.1.7)

python3 wareki.py            # today, in both forms
python3 wareki.py --eras     # list the supported eras and their spans
python3 wareki.py --json 2026-12-23
printf '2026-12-23\nR8.12.23\n' | python3 wareki.py -
```

Accepted input forms:

| Form | Examples |
|---|---|
| Gregorian | `2026-12-23`, `2026/12/23`, `2026.12.23` |
| Kanji era | `令和8年12月23日`, `令和元年5月1日` |
| Letter code | `R8.12.23`, `H31/4/30`, `S64-1-7` |
| Romaji | `reiwa8.12.23` |

Era year 1 is written 元年 (*gannen*) in kanji output. Note that era years
follow the calendar year, not the anniversary of the era change:
2020-01-01 is already 令和2年, even though Reiwa began in May 2019.

Exit status is 1 if any input fails to parse or falls outside its era;
valid inputs are still printed.

## Tests

```sh
python3 -m unittest
```

## License

MIT — see [LICENSE](LICENSE).

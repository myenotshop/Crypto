"""Проверка сводных таблиц HQ-007 без доступа к личному архиву."""
from pathlib import Path
import csv

root = Path(__file__).resolve().parent

def read(name):
    with (root / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))

def totals(rows, columns):
    return tuple(sum(int(float(row[key])) for row in rows) for key in columns.split())

def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label} — получено {actual}, ожидалось {expected}")

def main():
    cards = read("results/outcomes_by_type.csv")
    fields = "cards rated positive negative zero_unclear missing"
    all_types = [x for x in cards if x["timeframe"] == "all"]
    check(len(all_types), 8, "Типы")
    for x in all_types:
        slices = [y for y in cards if y["kind"] == x["kind"] and y["timeframe"] != "all"]
        check(totals(slices, fields), totals([x], fields), x["kind"])
    check(totals(all_types, fields), (1475,1426,659,603,164,49), "Криптоархив")
    trends = read("results/trend_checks.csv")
    check(totals(trends,"n positive negative zero_unclear"), (276,229,36,11), "Наклонные")
    walls = read("results/wall_checks.csv")
    for test in ("natr","relative_gap","strength"):
        rows=[r for r in walls if r["test"] == test]
        check(totals(rows,"n rated positive negative zero_unclear"), (95,94,25,37,32), test)
    intervals = read("intervals.csv")
    for tf, expected in (("M1",(2512,2506,1279,3,3)),("H4",(284,271,122,13,0))):
        rows=[r for r in intervals if r["tf"] == tf]
        for r in rows:
            check(int(r["rated"]),int(r["yes"])+int(r["no"]),r["kind"])
            check(int(r["total"]),int(r["rated"])+int(r["pending"])+int(r["unexplained"]),tf)
        check(totals(rows,"total rated yes pending unexplained"),expected,tf)
    print("OK · 1475 crypto · 276 trends · 95 walls · M1 2512 · H4 284")

if __name__ == "__main__":
    main()

"""BT-LEVEL-02, 474663d7. Диагностика исходов, без отбора и торговых заявок.

python3 costs.py bundle.zip costs.csv    (Python 3.10+, стандартная библиотека)

Строки разных срезов перекрываются. В каждом варианте all и symbol включают
известные отказы. У отказов нет часа входа, их нельзя распределять по нему.
hour и symbol_hour включают все 24 часа UTC, включая пустые. В observed*
группируем уже известные разности меток выхода и входа, не время исполнения.
0 означает совпавшие метки. Эти поля нельзя использовать при решении о входе.

fixed_probe — вопрос о выходе строго через 15, 60, 360 минут без стопа и цели.
Это выбранные для диагностики интервалы, не заявленные параметры стратегии.
По PROTOCOL.md на 474663d7 лимит — закрытие 72-й M5, то есть 360 минут,
ставка — 5 + 2 б.п. на сторону. В ZIP нет полной серии цен по горизонтам. Цену срабатывания стопа
или цели нельзя приравнять к цене на горизонте. Даже строки «срок» относятся
только к дожившим до срока входам. Для 360 минут считаем их известными,
остальные неизвестными. Не оцениваем среднее по выжившим.

Средние в % от цены входа при равных номиналах. net_per_signal_pct учитывает
нулевые отказы только в полных группах. Пустые ячейки означают неприменимость
или отсутствие данных. breakeven_bp_side — одинаковая ставка на обе стороны
для нулевого среднего. Отрицательная ставка означает убыток уже до расходов.
Диапазон 0–14 б.п. на сторону — сценарий удвоения и обнуления ставки, не
границы реальных издержек. В архиве нет фактических исполнений, спреда,
финансирования, доступности котировок и капитала. Ранжирование запрещено.
"""
import argparse
import csv
import hashlib
import io
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import product
from pathlib import Path
from zipfile import ZipFile

BPS = 7
VARIANTS = tuple(product(("A", "B"), ("3pct", "2R")))
BANDS = ("0", "1-15", "16-60", "61-180", "181-360")
HASHES = {
    "outcomes.csv": "e97e7ce5012a0814b0458c7ea0fa545ae9f3d00087795df1755cf2ce660c2635",
    "signals.csv": "c3fa139f67e657a3a7cde05cd9bd1502b496e8146a2c283aea0ffce1f3f9e591",
}
FIELDS = (
    "entry exit scope symbol entry_hour_utc observed_minutes fixed_minutes timeout_limit_min "
    "signals entries no_retest cancelled known_outcomes unknown_outcomes "
    "stops targets timeouts same_stamp m1 bp_side gross_pct cost_pct net_pct "
    "net_per_signal_pct breakeven_bp_side stress_net_14bp_pct stress_net_0bp_pct "
    "status rankable"
).split()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo == timezone.utc and not (dt.second or dt.microsecond),
            f"Нужна минутная метка UTC: {value}")
    return dt


@dataclass(frozen=True)
class Outcome:
    symbol: str
    status: str
    hour: int | None = None
    minutes: int | None = None
    reason: str = ""
    m1: bool = False
    gross: float | None = None
    mult: float | None = None


def decode(r, start):
    """Проверяем исход отдельно от принадлежности к срезам."""
    key = r["id"]
    side = r["side"]
    require(side in {"long", "short"}, key)
    if r["traded"] == "0":
        require(r["status"] in {"отмена: закрытие за зоной", "нет ретеста"}
                and float(r["pct"]) == 0 and not any(r[x] for x in
                ("entry_t", "exit_t", "entry_price", "exit_price", "reason", "cost")),
                f"Неоднозначный отказ {key}")
        return Outcome(r["symbol"], r["status"])
    require(r["traded"] == "1" and r["status"] == "вход", key)
    t, end = stamp(r["entry_t"]), stamp(r["exit_t"])
    require(start <= t <= end <= t + timedelta(hours=6), f"Хронология {key}")
    require(r["reason"] in {"стоп", "цель", "срок"} and r["flag"] in {"", "m1"}, key)
    if r["reason"] == "срок":
        require(end - t == timedelta(hours=6), f"Срок {key}")
    a, b = float(r["entry_price"]), float(r["exit_price"])
    require(0 < a < math.inf and 0 < b < math.inf, f"Цена {key}")
    q = b / a
    gross = (100 if side == "long" else -100) * (q - 1)
    mult = 1 + q
    cost = (a + b) * BPS / 10000
    require(math.isclose(cost, float(r["cost"]), rel_tol=1e-9, abs_tol=1e-12),
            f"Расходы {key}")
    require(math.isclose(gross - BPS * mult / 100, float(r["pct"]),
                         abs_tol=1e-8, rel_tol=0), f"Итог {key}")
    return Outcome(r["symbol"], r["status"], t.hour, (end-t) // timedelta(minutes=1),
                   r["reason"], r["flag"] == "m1", gross, mult)


def read_table(z, name):
    require(z.namelist().count(name) == 1, f"Нужен один {name}")
    raw = z.read(name)
    require(hashlib.sha256(raw).hexdigest() == HASHES[name], f"Изменён {name}")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8")), delimiter=";"))


def load(path):
    with ZipFile(path) as z:
        signals = read_table(z, "signals.csv")
        outcomes = read_table(z, "outcomes.csv")
    independent = {r["id"]: r for r in signals if r["independent"] == "1"}
    require(len(signals) == len({s["id"] for s in signals}) == 1819
            and len(independent) == 1318 and len(outcomes) == 10544, "Размер выборки")
    result = defaultdict(list)
    seen = set()
    for r in outcomes:
        s = independent[r["id"]]
        role = r["role"]
        variant = (r["entry"], r["exit"])
        key = (r["id"], role, variant)
        require(role in {"signal", "control"} and variant in VARIANTS
                and r["symbol"] == s["symbol"] and r["side"] == s["side"]
                and key not in seen, f"Неверный ключ {key}")
        seen.add(key)
        start = stamp(s["signal_t" if role == "signal" else "control_t"])
        outcome = decode(r, start)
        if role == "signal":
            result[variant].append(outcome)
    require(len(seen) == 8 * len(independent), "Не хватает исходов")
    return result


def band(minutes):
    for bound, label in zip((0, 15, 60, 180, 360), BANDS):
        if minutes <= bound:
            return label
    raise ValueError("Вне сетки удержания")


def summarize(rows, full=False, fixed=None):
    trades = [r for r in rows if r.hour is not None]
    n = len(trades)
    known = n if fixed is None else sum(fixed == 360 and r.reason == "срок" for r in trades)
    out = dict(entries=n, known_outcomes=known, timeout_limit_min=360,
               unknown_outcomes=n - known, rankable="no")
    if fixed:
        return dict(out, status="no_horizon_series")
    if full:
        out.update(signals=len(rows), no_retest=sum(r.status == "нет ретеста" for r in rows),
                   cancelled=sum(r.status.startswith("отмена") for r in rows))
    counts = Counter(r.reason for r in trades)
    out.update(stops=counts["стоп"], targets=counts["цель"], timeouts=counts["срок"],
               same_stamp=sum(r.minutes == 0 for r in trades), m1=sum(r.m1 for r in trades))
    if not n:
        if full and rows:
            out["net_per_signal_pct"] = "0.00000000"
        return dict(out, status="no_entries")
    gross = math.fsum(t.gross for t in trades) / n
    mult = math.fsum(t.mult for t in trades) / n
    cost = BPS * mult / 100
    net = gross - cost
    values = dict(gross_pct=gross, cost_pct=cost, net_pct=net,
                  breakeven_bp_side=100 * gross / mult,
                  stress_net_14bp_pct=gross - 2 * cost, stress_net_0bp_pct=gross)
    if full:
        values["net_per_signal_pct"] = net * n / len(rows)
    return dict(out, bp_side=BPS, status="model_only",
                **{k: f"{v:.8f}" for k, v in values.items()})


def report(data):
    for entry, goal in VARIANTS:
        rows = data[entry, goal]
        symbols = sorted({r.symbol for r in rows})
        groups = defaultdict(list)
        for r in rows:
            groups["all", "", "", ""].append(r)
            groups["symbol", r.symbol, "", ""].append(r)
            if r.hour is None:
                continue
            duration = band(r.minutes)
            groups["hour", "", r.hour, ""].append(r)
            groups["symbol_hour", r.symbol, r.hour, ""].append(r)
            groups["observed", "", "", duration].append(r)
            groups["observed_joint", r.symbol, r.hour, duration].append(r)
        keys = [("all", "", "", "")]
        keys += [("symbol", s, "", "") for s in symbols]
        keys += [("hour", "", h, "") for h in range(24)]
        keys += [("symbol_hour", s, h, "") for s, h in product(symbols, range(24))]
        keys += [("observed", "", "", d) for d in BANDS]
        # В совместном срезе материализуем только наблюдаемые сочетания.
        keys += sorted((k for k in groups if k[0] == "observed_joint"),
                       key=lambda k: (k[1], k[2], BANDS.index(k[3])))
        for scope, s, h, d in keys:
            values = summarize(groups[scope, s, h, d], full=scope in {"all", "symbol"})
            yield dict(entry=entry, exit=goal, scope=scope, symbol=s,
                       entry_hour_utc=h, observed_minutes=d, **values)
        for minutes in (15, 60, 360):
            yield dict(entry=entry, exit=goal, scope="fixed_probe",
                       fixed_minutes=minutes, **summarize(rows, fixed=minutes))


def render(data):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(report(data))
    return out.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.archive.resolve() == args.output.resolve() or args.output.suffix != ".csv":
        parser.error("Укажите отдельный файл .csv")
    args.output.write_bytes(render(load(args.archive)))

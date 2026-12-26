"""Два прогона на вымышленных данных. python3 -B demo_replay.py НОВЫЙ_КАТАЛОГ"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from functools import partial
from multiprocessing import get_context
from pathlib import Path

import trial
import fixture as fx
from journal import Journal, LIMITS

D = fx.T + 500
VERSIONS = {"local": "below-102-v1", "A": "above-102-v1", "B": "timeout-v1"}
CASES = {"confirmed": "Свежие подтверждения", "missing": "Нет подтверждения TEST-A"}


def choose(packet, *, below):
    data = json.loads(packet)
    answers = {}
    for item in data["candidates"]:
        price, quote = item["inputs"]["price"], item["confirmation"]
        if price is None or quote is None:
            continue
        symbol, p = item["symbol"], price["value"]
        reason = "Цена среза ниже 102" if p < 102 else "Цена среза от 102"
        if (p < 102) != below:
            answers[symbol] = dict(action="pass", reason=reason)
        else:
            answers[symbol] = dict(
                action="idea", side="long", reason=reason,
                trigger=dict(level=p + 0.5, text="выше уровня"),
                cancel=dict(level=p - 1, text="ниже уровня"),
                target=dict(level=p + 2, text="до уровня"),
                expires_ms=data["decision_ms"] + 60_000)
    return answers


def timeout(_):
    raise TimeoutError("Синтетический таймаут")


def collect(folder, pin):
    trial.run(folder, pin, "local", partial(choose, below=True))
    early = trial.progress(folder, pin)
    calls = []
    try:
        trial.release(folder, pin, lambda: calls.append("early"))
    except ValueError:
        if calls or trial.progress(folder, pin)["revealed"]:
            raise RuntimeError("Раннее обращение к исходам")
    else:
        raise RuntimeError("Открытие после одной роли не заблокировано")
    trial.run(folder, pin, "A", partial(choose, below=False))
    trial.run(folder, pin, "B", timeout)
    ready = trial.progress(folder, pin)
    if ready["done"] != ready["total"] or ready["revealed"]:
        raise RuntimeError("Нарушен порядок сбора решений")
    return early, ready


def record(root):
    roster, snap = fx.market("demo", fx.T)
    by_symbol = {c["symbol"]: c["inputs"]["price"] for c in snap["candidates"]}
    by_symbol["TEST-B"].update(fx.obs(104.0, fx.T - 650))
    export = root / "brain.jsonl"
    journal = Journal(":memory:", clock=lambda: fx.T)
    try:
        journal.add(roster)
        journal.add(snap)
        head = journal.export(export)
    finally:
        journal.close()
    quotes = [dict(fx.obs(obs["value"] + 0.1, D - 300, verified=260), symbol=s)
              for s, obs in by_symbol.items()]
    progress, pins = {}, {}
    for name in CASES:
        selected = [q for q in quotes if name == "confirmed" or q["symbol"] != "TEST-A"]
        folder = root / name
        pins[name] = trial.start(folder, export, head, snap["id"], D, VERSIONS, selected)
        progress[name] = collect(folder, pins[name])
    (root / "pins.json").write_text(json.dumps(pins), encoding="utf-8")

    # Исходы формируются только после сбора обоих наборов карточек.
    path = root / "future.json"
    path.write_text(json.dumps(dict(snapshot=snap["id"], through_ms=D + 60_000,
                                    prices={"TEST-A": 101.0, "TEST-B": 103.5, "TEST-C": None})),
                    encoding="utf-8")
    first = {name: trial.release(root / name, pins[name],
                                 lambda: json.loads(path.read_text(encoding="utf-8")))
             for name in CASES}
    return first, progress, by_symbol


def number(x):
    return "нет цены" if x is None else f"{x:.2f}".replace(".", ",")


def utc(ms):
    dt = datetime.fromtimestamp(ms / 1000, timezone.utc)
    return f"{dt:%d.%m.%Y %H:%M:%S}.{ms % 1000:03d} UTC"


def report(results, progress, inputs):
    print("# Что меняется без подтверждения цены TEST-A\n")
    print("Синтетический срез `demo:snap` из BRAIN · `brain.jsonl`. "
          "Для TEST-B добавлена цена 104. Время среза и решения задано сценарием. "
          "Внешние модели и биржи не подключались.\n")
    print(f"Срез **{utc(fx.T)}**, решение **{utc(D)}**. "
          f"Допустимый возраст цены по правилу `scalp` — {LIMITS['scalp']['price']} мс.\n")
    print("| Монета | Цена в срезе | Возраст к решению, мс |")
    print("|---|---:|---:|")
    for s, obs in inputs.items():
        print(f"| {s} | {number(obs['value'])} | {D - obs['event_ms']} |")
    print("\nЛокальный участник выбирает цену ниже 102, A — от 102. "
          "Для B имитируем таймаут. Это вымышленные правила проверки.\n")
    print("Сравниваем [confirmed](#confirmed) и [missing](#missing). "
          "После завершения процесса записи оба прогона прочитаны повторно. "
          "Карточки и исходы совпали с первой выдачей.\n")
    print("`idea` — идея, `pass` — осознанный пропуск, `timeout` — нет ответа вовремя, "
          "`insufficient` — недостаточно данных. Свежая котировка не исправляет старый срез TEST-C.")
    for name, title in CASES.items():
        early, ready = progress[name]
        print(f"\n## {name}\n\n**{title}.** После ответа local раскрытие заблокировано "
              f"({early['done']}/{early['total']}). Перед раскрытием записано "
              f"{ready['done']}/{ready['total']}.\n")
        cards = {(r["symbol"], r["actor"]): r for r in results[name]["cards"]}
        print("| Монета | Подтверждение | local | A | B |")
        print("|---|---:|---|---|---|")
        for s in inputs:
            q = cards[s, "local"].get("confirmation")
            statuses = " | ".join(f"`{cards[s, role]['status']}`" for role in VERSIONS)
            print(f"| {s} | {number(q['value']) if q else 'нет'} | {statuses} |")
        print()
        for s in inputs:
            row = cards[s, "local"]
            if row["status"] == "insufficient":
                print(f"- **{s}** — {row['reason'].lower()}.")
        for (symbol, actor), card in cards.items():
            if card["status"] in ("idea", "pass"):
                print(f"- **{actor} · {symbol}** — {card['reason']}. ", end="")
                if card["status"] == "pass":
                    print("Пропуск.")
                else:
                    print(f"Лонг. Условие {number(card['trigger']['level'])}, "
                          f"отмена {number(card['cancel']['level'])}, "
                          f"цель {number(card['target']['level'])}.")
    future = results["confirmed"]["future"]
    print(f"\n## После раскрытия\n\nОбщие исходы из `future.json` на **{utc(future['through_ms'])}**.\n")
    print("| Монета | Цена через минуту |")
    print("|---|---:|")
    for symbol, p in future["prices"].items():
        print(f"| {symbol} | {number(p)} |")
    print("\nПо одной цене через минуту нельзя установить исполнение, порядок касания уровней и прибыль.")


def main(root):
    root.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as worker:
        first, progress, inputs = worker.submit(record, root).result()
    pins = json.loads((root / "pins.json").read_text(encoding="utf-8"))
    restored = {name: trial.release(root / name, pins[name], None) for name in CASES}
    if restored != first or restored["confirmed"]["future"] != restored["missing"]["future"]:
        raise RuntimeError("Результаты не совпали после восстановления")
    report(restored, progress, inputs)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]).resolve())

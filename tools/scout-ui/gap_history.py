"""Read a stationary synthetic case1 input refusal. Never run a participant."""
import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B gap_history.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import refusal_history as history

app, case, require = history.app, history.case, history.require
KINDS = {app.INPUT_REFUSAL: app.InputRefused, app.QUOTE_GAP: app.QuoteUnconfirmed}
HEADER = "ИМИТАЦИЯ · M1 · проверка исходных данных"


def _calls(trial, pin, candidates, cards):
    # trial.run calls a callback once for the entire packet if ANY row is usable.
    # case_screen may prepare answers even for rows that cannot have a decision.
    eligible = {x["symbol"] for x in candidates if not x["gap"]}
    lines = []
    for role in case.ROLES:
        body = json.loads((trial / (role + ".json")).read_bytes())["body"]
        start = trial / (role + ".started")
        require(body["failure"] is None and body["interrupted"] is False
                and type(body["began_ns"]) is int, "Unsupported role state")
        if eligible:
            require(start.read_bytes() == app.as_bytes(dict(
                pin=pin, role=role, began_ns=body["began_ns"])), "Unconfirmed start")
        else:
            require(not start.exists() and body["response_json"] == app.as_bytes({}).decode(), "Unexpected call")
    if not eligible:
        return ["Оба инструмента без пригодных данных. Вызовов ролей не было."]
    lines.append("По пакету подтверждены вызовы трёх тестовых ролей.")
    for card in cards:
        row = card["row"]
        if row["symbol"] not in eligible:
            require(card["status"] == "insufficient", "Unexpected decision")
            continue
        require(card["status"] in {"pass", "idea", "wait"}, "Incomplete decision")
        if card["status"] == "pass":
            lines.append(f'{row["symbol"]} · роль {history.LABELS[row["actor"]]} · явный отказ (pass)')
    return lines


def _read(root, name, prior):
    require(root.is_absolute() and not str(root).startswith(("//", chr(92) * 2)), "Local path")
    store = app.Episodes(root)
    layout = history._layout(store, name, kinds=KINDS)
    stage, anchors, kind, missing = layout
    require(kind and not missing, "No complete receipt")
    raw = (anchors / kind).read_bytes()
    fingerprint = app.digest(raw)
    require(prior is None or prior == fingerprint, "Receipt changed")
    stamp = app.inventory(stage)
    try:
        store.read(name)
    except KINDS[kind] as exc:
        native = exc.differences
    else:
        raise ValueError("Expected a refused episode")

    journal = stage / "journal"
    trial = journal / "trial"
    pin = app.digest((trial / "plan.json").read_bytes())
    plan = case.trial._plan(trial, pin)
    require(plan["versions"] == dict.fromkeys(case.ROLES, "case1"), "Unknown roles")
    cards = case.trial._read(trial, pin, plan)
    candidates = plan["input"]["candidates"]
    require([x["symbol"] for x in candidates] == [case.A, case.B]
            and len(cards) == 2 * len(case.ROLES), "Incomplete attempt")
    # The native receipt prioritizes missing inputs. Independently replay
    # confirmation evidence also for the OTHER symbol on this same inventory.
    inputs = app._input_problems(journal, plan, cards)
    quotes = app._quote_gaps(journal, plan, cards)
    primary = inputs if inputs else quotes
    require(primary and kind == (app.INPUT_REFUSAL if inputs else app.QUOTE_GAP)
            and native == primary and raw == app.as_bytes([kind, name, stamp, primary]),
            "Disagreement with native receipt")
    lines = [HEADER, f"Эпизод {name} · общий план не создан"]
    if inputs:
        lines.extend(["Обязательные данные на срезе", *app.InputRefused(name, inputs).lines])
    if quotes:
        lines.extend(["Подтверждение цены к решению", *app.QuoteUnconfirmed(name, quotes).lines])
    lines.append("По указанным выше инструментам решения нет. Это не отказ участника.")
    lines.extend(_calls(trial, pin, candidates, cards))
    require(history._layout(store, name, kinds=KINDS) == layout
            and app.inventory(stage) == stamp and (anchors / kind).read_bytes() == raw,
            "Attempt changed")
    lines.append("SHA256 квитанции " + fingerprint)
    return "\n".join(lines)


def inspect(root, name, prior=None):
    try:
        return 0, _read(Path(root), name, prior)
    except Exception:
        return 2, HEADER + "\nПричина и вызовы не подтверждены."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("--prior")
    args = parser.parse_args()
    code, text = inspect(args.root, args.episode, args.prior)
    print(text)
    raise SystemExit(code)

"""Inspect synthetic, stationary copies only. No repair or disclosure.
python -I -B refusal_history.py ID ROOT [--prior RECEIPT_SHA256]

Keep the printed receipt digest independently BEFORE loss. It is a comparison
anchor, not authentication. No evidence of past publication from files alone.
"""
import argparse
import json
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B refusal_history.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import plan_history as ph

app, require = ph.app, ph.require
case = app.case
KINDS = {app.DECISION_GAP: app.DecisionMissing, app.ROLE_FAILURE: app.RoleFailure,
         app.REFUSAL: app.QuoteMismatch, app.EXPIRED: app.ExpiredIdea}
LABELS = {"local": "Енот", "A": "A", "B": "B"}
HEADER = "ИМИТАЦИЯ · M1 · до регистрации общего плана"


def _names(directory):
    app._directory(directory)
    return {p.name for p in directory.iterdir()}


def _regular(path):
    require(not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
            "Expected one regular file")


def _layout(store, name, *, kinds=KINDS):
    folder, anchors = store.paths(name)
    stage = folder / "plan"
    journal = stage / "journal"
    trial = journal / "trial"
    for path in (store.home, store.sessions, store.receipts):
        app._directory(path)
    require(_names(folder) == {"plan"} and store._claim(name) is None, "Other stage")
    seals = _names(anchors)
    require(len(seals) <= 1 and seals <= kinds.keys(), "Wrong receipt type")
    for seal in seals:
        _regular(anchors / seal)
    require(_names(stage) == {"journal"}, "Not a pre-plan attempt")
    files = _names(journal)
    capture, = (x for x in files if re.fullmatch(r"[a-f0-9]{64}\.capture", x))
    require(files == {"trial", "source", "minute", "listings", capture}, "Wrong journal")
    for key in files - {"trial"}:
        _regular(journal / key)
    entries = _names(trial)
    required = {"plan.json"} | {r + s for r in case.ROLES for s in (".json", ".receipt")}
    allowed = required | {r + ".started" for r in case.ROLES}
    require(entries <= allowed, "Unexpected record")
    for entry in entries:
        _regular(trial / entry)
    return stage, anchors, next(iter(seals), None), required - entries


def _cards(stage, *, check_origin=False):
    trial = stage / "journal" / "trial"
    pin = app.digest((trial / "plan.json").read_bytes())
    plan = case.trial._plan(trial, pin)
    require(plan["versions"] == dict.fromkeys(case.ROLES, "case1"), "Unknown roles")
    ph._scope(trial.parent, plan, first_reply=check_origin)
    cards = case.trial._read(trial, pin, plan)
    require(len(cards) == 2 * len(case.ROLES), "Incomplete roles")
    require(not app._quote_gaps(stage / "journal", plan, cards), "Unconfirmed input")
    # The native gap reader checks decision bytes but not successful call markers.
    for role in case.ROLES:
        body = json.loads((trial / (role + ".json")).read_bytes())["body"]
        if body["failure"] is None:
            marker = trial / (role + ".started")
            require(body["interrupted"] is False and type(body["began_ns"]) is int
                    and marker.read_bytes() == app.as_bytes(dict(
                        pin=pin, role=role, began_ns=body["began_ns"])), "Changed start")
    return cards


def _lines(exc, cards, *, facts_only=False):
    # Native role names describe a strategy even when a role did not answer.
    lines = []
    if isinstance(exc, app.QuoteMismatch):
        # Native verification requires both local triggers to match the snapshot.
        require(all(c["status"] in ("idea", "pass") for c in cards), "Mixed evidence")
        for symbol, price, quote in exc.differences:
            lines.append(f"Енот · {symbol} · цены расходятся · срез {price} · уровень {price} · котировка {quote}")
    elif isinstance(exc, app.ExpiredIdea):
        # An invalid card alone would not establish expiry. Native read() has
        # checked these offsets in the original responses against the receipt.
        for symbol, role, offset in exc.differences:
            lines.append(f"{LABELS[role]} · {symbol} · срок истёк к решению · запас {offset} мс")
    else:
        lines.extend(_role_lines(exc))
    if facts_only:
        return lines
    for card in cards:
        if card["status"] != "pass":
            continue
        row = card["row"]
        reason = row["reason"]
        require(reason.isprintable(), "Unsafe reason")
        lines.append(f'{LABELS[row["actor"]]} · {row["symbol"]} · записанный отказ · '
                     + json.dumps(reason, ensure_ascii=False))
    return lines


def _role_lines(exc):
    for line in exc.lines:
        for role, label in LABELS.items():
            line = line.replace("«" + case.NAMES[role] + "»", "«" + label + "»")
        yield line


def _read(root, name, prior, *, facts_only=False):
    require(root.is_absolute() and not str(root).startswith(("//", "\\\\")), "Local path")
    store = app.Episodes(root)
    stage, anchors, kind, missing = _layout(store, name)
    if facts_only:
        require(kind in (app.REFUSAL, app.EXPIRED) and prior is not None, "Wrong refusal")
    if missing:
        return 2, "Неполная запись участника. Ответ или его квитанция не подтверждены."
    if kind is None and prior is None:
        return 2, "Нет квитанции попытки. Обрыв записи и утрата неразличимы. Мотив неизвестен."
    stamp = app.inventory(stage)
    if kind is None:
        # Match only a digest previously taken from a verified original receipt.
        actual, details = app._admission_problem(stage)
        require(actual in KINDS and details, "No matching refusal")
        _cards(stage, check_origin=actual in (app.REFUSAL, app.EXPIRED))
        raw = app.as_bytes([actual, name, stamp, details])
        require(app.digest(raw) == prior, "Unknown archive")
        require(_layout(store, name) == (stage, anchors, None, set())
                and app.inventory(stage) == stamp, "Changed attempt")
        return 2, ("Квитанция отсутствует. Совпадение с прежним отпечатком проверено. "
                   "Текущий отказ не подтверждён. Мотив не показан.")
    raw = (anchors / kind).read_bytes()
    digest = app.digest(raw)
    require(prior is None or prior == digest, "Different receipt")
    cards = _cards(stage, check_origin=kind in (app.REFUSAL, app.EXPIRED))
    try:
        store.read(name)
    except KINDS[kind] as exc:
        lines = _lines(exc, cards, facts_only=True) if facts_only else _lines(exc, cards)
    else:
        raise ValueError("Expected a verified refusal")
    require(_layout(store, name) == (stage, anchors, kind, set())
            and app.inventory(stage) == stamp and (anchors / kind).read_bytes() == raw,
            "Changed refusal")
    return 0, "\n".join([f"Эпизод {name} · {kind} · общий план не создан",
                         "Отсутствие решения не означает отказ участника.", *lines,
                         f"SHA256 квитанции {digest}"])


def inspect(root, name, prior=None):
    try:
        status, body = _read(Path(root), name, prior)
    except Exception:
        status, body = 2, "Попытка не проверена. Причина не подтверждена."
    return status, HEADER + "\n" + body


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("--prior")
    args = parser.parse_args()
    status, message = inspect(args.root, args.episode, args.prior)
    print(message)
    raise SystemExit(status)

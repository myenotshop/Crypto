"""UI01, synthetic test copies only. python -I -B plan_history.py ID ROOT [COPY]

Audit only the original pre-disclosure stage. No claim about a whole profile,
outcome, personal choice, authenticity or eligibility to disclose. Single writer,
stationary local copies, trusted checkout. The kit and its checks stay unchanged.
"""
import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

if __name__ == "__main__" and not sys.flags.isolated:
    raise SystemExit("Нужен запуск python -I -B plan_history.py")
sys.dont_write_bytecode = True
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import training_start

app = training_start.engine()
require = app.require


@dataclass(frozen=True)
class Plan:
    episode: str
    pin: str
    version: int
    pages: tuple
    reasons: tuple
    stamp: str


def _layout(stage):
    """Reject unexpected files (including released data) before hashing any pages."""
    journal = stage / "journal"
    trial = journal / "trial"
    screen = stage / "screen"
    for directory in (journal, trial, screen):
        app._directory(directory)
    names = {p.name for p in journal.iterdir()}
    captures = {n for n in names if re.fullmatch(r"[0-9a-f]{64}\.capture", n)}
    require(len(captures) == 1, "Unexpected capture")
    roles = {f"{role}.{suffix}" for role in app.case.ROLES for suffix in ("receipt", "started", "json")}
    for folder, expected, dirs in (
        (stage, {"screen", "journal"}, {"screen", "journal"}),
        (journal, {"trial", "source", "minute", "listings", "frozen"} | captures, {"trial"}),
        (trial, roles | {"cohort.json", "efficiency.json", "plan.json"}, set()),
        (screen, {"receipts.json", "before.html", "before.svg"}, set()),
    ):
        require({p.name for p in folder.iterdir()} == expected, "Unknown plan layout")
        for name in expected - dirs:
            path = folder / name
            require(not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
                    "Unexpected plan file")


def _capture(journal, plan):
    case = app.case
    # case1 registers an empty listing prefix at the snapshot. Do not infer
    # that prefix from later permissions or merely trust a matching filename.
    registration = case.lr.pin(case.PLAN)
    names, prefix = case.lr.before(case.PLAN, registration, case.SID, [])
    roster = plan["source"][0]
    require(roster["kind"] == "roster" and roster["at_ms"] == case.M.at_ms
            and roster["source"] == case.SOURCE and roster["symbols"] == list(names),
            "Wrong roster")
    seal = case.lr._seal(registration, case.SID, prefix, journal / "source", plan["head"])
    capture = app.digest(app.as_bytes([registration, case.SID])) + ".capture"
    require((journal / capture).read_bytes() == app.as_bytes(dict(prefix=prefix, seal=seal)),
            "Wrong snapshot capture")


SCOPE = ("Штатная имитация case1 готовит ответы до вызова. "
         "Для проверки роли A нужен журнал отбора, в пакете роли нет оборота M1.")


def _scope(journal, plan, *, first_reply=False):
    return _scope_details(journal, plan, first_reply=first_reply)[:2]


def _scope_details(journal, plan, *, first_reply):
    """Confirm the separate pre-decision source. Never rerun the policy."""
    case = app.case
    _capture(journal, plan)
    packet = case.trial._role_input(plan["input"])
    require(plan["versions"] == dict.fromkeys(case.ROLES, "case1")
            and set(packet) == {"at_ms", "decision_ms", "limits", "needs", "candidates"}
            and [c["symbol"] for c in packet["candidates"]] == [case.A, case.B]
            and all(set(c) == {"at", "symbol", "inputs", "confirmation", "confirmation_state", "gap"}
                    and set(c["inputs"]) == {"price", "oi"} for c in packet["candidates"]),
            "Different role packet")
    raw = (journal / "minute").read_bytes()
    snap = plan["source"][1]
    messages = json.loads(raw)["messages"]
    selection = app._select_minute(messages)
    require(app.digest(raw) == snap["filter_head"] and selection["proof"] == raw
            and not app._selection_failure(selection) and selection["rejected"] == snap["rejected"],
            "Unverified M1 selection")
    provenance = ()
    if first_reply:
        # Only case1 copies the last trade. A rejected episode may lack
        # price data, so never impose this check on a gap explanation.
        minutes = case.chart.series(case.M.rule, case.M.at_ms, selection["measured"], messages)
        row = dict(at_ms=case.M.at_ms, m1_end_ms=case.M.rule.end_ms, decision_ms=case.D)
        before = dict(snapshot=snap, minutes=minutes, row=row)
        origins = app._origins(journal, before)
        require(all(not x.problem() for x in origins), "Unverified first price")
        require([x.symbol for x in origins] == [case.A, case.B], "Missing price origin")
        # series has already rejected conflicting re-deliveries and checked
        # the exact prefix. Count messages only within that same evidence.
        counts = {x.symbol: sum(m["kind"] == "trade" and m["symbol"] == x.symbol
                                and m["seq"] == x.seq for m in messages) for x in origins}
        provenance = (before, origins, counts)
        # case_screen.prepare uses fx.obs for both decision quotes. The role
        # sees a masked source, so check original evidence outside its packet.
        # _quote_gaps separately replays projection, timing and multiplicity.
        for symbol in (case.A, case.B):
            proof = plan["quote_evidence"][symbol]
            require(proof is not None, "Missing case1 quote")
            option, = proof["alternatives"]
            require(option["quote"] and option["quote"]["source"] == "synthetic",
                    "Different case1 quote source")
    scores = {s: selection["measured"][s]["value"] for s in selection["candidates"]}
    return scores, max(scores, key=scores.get), provenance


def read_plan(root, episode):
    """Read from plan/journal even when the outcome has its own 'before' pages."""
    root = Path(root)
    require(root.is_absolute() and not str(root).startswith(("//", "\\\\")), "Local copy required")
    store = app.Episodes(root)
    folder, anchors = store.paths(episode)
    stage = folder / "plan"
    for path in (root, store.sessions, folder, stage, store.receipts, anchors):
        app._directory(path)
    _layout(stage)
    anchor = anchors / "plan"
    require(not anchor.is_symlink() and anchor.is_file(), "Plan receipt missing")
    raw = anchor.read_bytes()
    fields = json.loads(raw)
    require(type(fields) is list and len(fields) == 4 and fields[3] == episode
            and fields[1] is None and raw == app.as_bytes(fields), "Unbound plan")
    pin, _, stamp, _ = fields
    require(app.inventory(stage) == stamp, "Plan changed")
    journal, screen = stage / "journal", stage / "screen"
    app._check_registration(journal, pin)
    app._desktop_export(journal, pin, None, check=screen)
    metadata = json.loads((screen / "receipts.json").read_bytes())
    require(type(metadata["version"]) is int and metadata["decision"] == pin
            and metadata["outcome"] is None, "Wrong plan screen")
    pages = tuple(metadata["files"]["before." + ext] for ext in ("html", "svg"))
    before, _ = app.case.view(journal, pin)
    row = before["row"]
    labels = app._role_names(None, before)
    plan = app.case.trial._plan(journal / "trial", row["plan_pin"])
    scores, leader = _scope(journal, plan)
    require(leader == app.case.case_pairs.validate_choices(row), "Different leader")
    reasons = [SCOPE, "Оборот до решения · " + ", ".join(f"{s} = {v}" for s, v in scores.items()),
               "Лидер по журналу · " + leader]
    for symbol in row["symbols"]:
        if symbol in row["rejected"]:
            reasons.append(f'{symbol} · отсев до решения · {row["rejected"][symbol]}')
            continue
        for role in app.case.ROLES:
            answers = [a for a in row["answers"] if a["symbol"] == symbol and a["actor"] == role]
            require(len(answers) == 1, "Missing or duplicate decision")
            answer, = answers
            action = {"idea": "план входа", "pass": "отказ"}[answer["status"]]
            reasons.append(f'{symbol} · {labels[role]} · {action} · «{answer["reason"]}»')
    for detail in app._plan_context(before):
        reasons.append("Проверка формулировки · " + detail)
    require(app.inventory(stage) == stamp and anchor.read_bytes() == raw, "Changed during check")
    return Plan(episode, pin, metadata["version"], pages, tuple(reasons), stamp)


def describe(plan, other=None):
    lines = ["ИМИТАЦИЯ · M1 · только сохранённый план до раскрытия",
             f"Эпизод {plan.episode} · экран v{plan.version} · план {plan.pin[:12]}",
             "Причины из журнала. Формулировки подписей текущие. Исполнение не проверялось."]
    if other is not None:
        require(plan.episode == other.episode, "Different episodes")
        if plan.pin != other.pin or plan.reasons != other.reasons:
            return 2, "Планы расходятся. Общее объяснение не подтверждено."
        lines.append(f"Вторая копия · экран v{other.version}. Записанные решения совпадают.")
        for ext, a, b in zip(("HTML", "SVG"), plan.pages, other.pages, strict=True):
            lines.append(f"{ext} плана " + ("совпадает." if a == b else "различается."))
        if plan.pages != other.pages:
            lines.append("Сохранённые страницы различаются. Сверяйте обе версии до раскрытия.")
    return 0, "\n".join(lines + list(plan.reasons))


def inspect(episode, root, copy=None, expected=None):
    try:
        plan = read_plan(root, episode)
        other = None
        if copy is not None:
            require(not Path(root).samefile(copy), "Same copy")
            other = read_plan(copy, episode)
            require(read_plan(root, episode) == plan, "First copy changed")
        if expected is not None and plan != expected:
            return 2, "Показанный план или его экран изменился. Откройте запись заново."
        return describe(plan, other)
    except app.RegistrationMismatch:
        return 2, "Изменилась версия программы или учебного набора. Откройте исходную версию."
    except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError, OverflowError):
        return 2, "Сверка плана не пройдена. Причина решения не подтверждена."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root", type=Path)
    parser.add_argument("copy", type=Path, nargs="?")
    code, message = inspect(**vars(parser.parse_args()))
    print(message)
    return code


if __name__ == "__main__":
    raise SystemExit(main())

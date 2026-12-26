"""Offline synthetic one-minute execution probe. Not a signal or a fill model.

One unit, integer minor units, fixed fee on each side. Entry at D is simulated
only for an explicit long idea with quote == trigger == observed price.
Separate accounts for separate actors. No inferred stop/target path.
"""
from pathlib import Path
import json
import capital
import trial
from costs import require
from memory import as_bytes

HORIZON = 60000
FEE = 1
INITIAL = 101


def _inputs(refs):
    seen = set()
    versions = None
    for folder, pin in refs:
        plan = trial._plan(folder, pin)
        snap = plan["source"][1]
        require(snap["mode"] == "fixture" and plan["input"]["needs"] == ["oi"],
                "Only fixtures with mandatory OI")
        require(snap["id"] not in seen, "Duplicate snapshot")
        seen.add(snap["id"])
        if versions is None:
            versions = plan["versions"]
        require(versions == plan["versions"], "Different participants")
        yield folder, pin, plan


def freeze(refs):
    """Before any release, bind all answers, including missing ones, externally."""
    rows = []
    for folder, pin, plan in _inputs(refs):
        state = trial.progress(folder, pin)
        require(not state["revealed"] and not (folder/"outcome.json").exists()
                and state["done"] == state["total"], "Need complete unrevealed decisions")
        rows.append(_receipt(folder, pin, plan))
    require(rows, "Empty trial")
    return trial.digest(as_bytes(rows))


def _receipt(folder, pin, plan):
    return dict(pin=pin, answers={k:trial.digest((folder/(k+".json")).read_bytes())
                                 for k in plan["versions"]},
                code=[trial.digest(Path(m.__file__).read_bytes()) for m in (capital,trial)]
                     + [trial.digest(Path(__file__).read_bytes())])


def evaluate(refs, frozen, heads):
    """Use verified, already released trials only. No outcome callback or network."""
    inputs = list(_inputs(refs))
    require(inputs and len(inputs) == len(heads), "Missing references")
    require(trial.digest(as_bytes([_receipt(*row) for row in inputs])) == frozen,
            "Decision set changed")
    sessions = []
    for (folder,pin,plan), head in zip(inputs,heads):
        require(head and (folder/"outcome.json").exists(), "Missing sealed outcome")
        result = trial.release(folder,pin,None,expected_head=head)
        require(result["future"]["through_ms"] == plan["input"]["decision_ms"] + HORIZON,
                "Wrong horizon")
        log = trial.j.load(folder/"brain.jsonl",head)
        sessions.append((plan,result,log))
    return {role:_account(role,sessions) for role in inputs[0][2]["versions"]}


def _account(role,sessions):
    decisions, batches, sales = [], [], []
    complete = True
    for plan, result, log in sessions:
        snap = plan["source"][1]
        d = plan["input"]["decision_ms"]
        rows = {r["id"]:r for r in log if r["kind"] == "card"}
        proposals = []
        for card in result["cards"]:
            if card["actor"] != role:
                continue
            s = card["symbol"]
            status = card["status"]
            expected = status if status in ("pass", "idea") else "unknown"
            require(card["action"] == rows[card["id"]]["action"] == expected,
                    "Journal and decision disagree")
            key = (snap["id"],s)
            record = dict(key=key,card=card["id"],status=status,reason=card["reason"])
            decisions.append(record)
            if status != "idea":
                if status != "pass":
                    complete = False
                continue
            view = trial.card_view(rows[card["id"]],log)
            quote = view["confirmation"]
            candidate = next(c for c in snap["candidates"] if c["symbol"]==s)
            price = candidate["inputs"]["price"]["value"]
            if not (view["usable_then"] and view["usable_now"] and quote["state"]=="ok"
                    and card["side"]=="long" and type(price) is int
                    and price == quote["value"] == card["trigger"]["level"]):
                record["excluded"] = "outside_fixture_execution_rule"
                complete = False
                continue
            proposals.append(candidate)
            future = result["future"]
            value = future["prices"][s]
            if value is not None:
                sales.append(capital.Exit(key,future["through_ms"],value,FEE))
        if proposals:
            limits = plan["input"]["limits"]
            batches.append(capital.Batch(dict(snap,candidates=proposals),d,
                                         limits["price"],limits["oi"],FEE))
    ledger = capital.compare(INITIAL,batches,sales) if batches else None
    status = ledger["status"] if ledger else "no_entry"
    if not complete:
        status = "incomplete"
    return dict(decisions=decisions,diagnostic=ledger,status=status)

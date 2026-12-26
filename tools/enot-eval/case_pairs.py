"""Partial evidence for exactly one verified synthetic M1 decision.

No joining separate histories by final cash, no execution inferred from intent.
The public entry point is case_screen.view, which checks the receipt chain.
"""
from itertools import combinations
import linked
import equity_grid
from costs import require

ROLES = ("local","A","B")


def validate_choices(row):
    names = row["candidates"]
    proof = row["selection"]
    require(names and proof["rule"]["version"]=="fixture-m1-count-v1" and
            all(proof["classes"].get(s)=="confirmed" for s in names),
            "Incomplete M1 evidence")
    scores = {s:proof["selected"][s]["value"] for s in names}
    leaders = [s for s in names if scores[s]==max(scores.values())]
    require(len(leaders)==1,"No unique M1 leader")
    answers = {(a["actor"],a["symbol"]):a for a in row["answers"]}
    require(len(answers)==len(row["answers"])==len(names)*3,"Missing decisions")
    for role in ROLES:
        for s in names:
            a = answers[role,s]
            action = a["status"],a["entry"]
            require(action in {("idea","now"),("pass",None)},"Unknown intent")
            if role!="local":
                require((action==("idea","now")) == (role=="A" and s==leaders[0]),
                        "Wrong leader or refusal")
    return leaders[0]


def _single(account):
    denied = [d["key"] for d in account["decisions"] if d.get("denied")]
    partial = account["partial"]
    if partial:
        require(partial["reason"]=="missing_exit","Uncertain decision")
        rows,net = partial["sure"],None
    elif account["diagnostic"]:
        run, = account["diagnostic"]["runs"]
        rows,net = run["ledger"],run["net"]
    else:
        require(account["status"]=="no_entry","Missing account")
        rows,net = [],0
    buys = [r for r in rows if r["action"]=="enter"]
    sales = [r for r in rows if r["action"]=="exit"]
    skipped = [r["key"] for r in rows if r["action"]=="skip" and r["reason"]=="capital"]
    require(len(buys)<=1 and len(buys)+len(skipped)+len(denied)==account["counts"]["now"]
            and all(d["status"] in ("idea","pass") for d in account["decisions"]),
            "Expected at most one executed position per role")
    state = ("missing_exit" if partial else "withheld" if net is None else
             "closed" if buys else "capital" if skipped else "denied" if denied else "pass")
    key = buys[0]["key"] if buys else None
    require((net is None)==bool(buys and not sales),"Inconsistent sale state")
    fees = sum(r["fee"] for r in rows)
    paid = buys[0]["before"]-buys[0]["after"] if buys else None
    if net is not None:
        require(net==(rows[-1]["after"] if rows else linked.INITIAL)-linked.INITIAL,
                "Unbalanced partial screen")
    return dict(state=state, net=net, paid=paid, key=key, fees=fees,
                denied=denied, skipped=skipped, ledger=rows)


def _differences(values):
    result = []
    for x,y in combinations(ROLES,2):
        a,b = values[x],values[y]
        if a["net"] is not None and b["net"] is not None:
            result.append(dict(left=x,right=y,delta=a["net"]-b["net"],conditional=False))
        elif (a["state"]==b["state"]=="missing_exit" and a["key"] is not None
              and a["key"]==b["key"] and a["paid"]==b["paid"]):
            # Same verified session, same unit, fees, source and exit permission.
            result.append(dict(left=x,right=y,delta=0,conditional=True))
    return result


def _value_role(grid, value, read, due):
    """One verified decision, at most one unit and no dependent later orders."""
    rows = value["ledger"]
    cash = rows[-1]["after"] if rows else linked.INITIAL
    curve = equity_grid._curve(grid,dict(ledger=rows,cash=cash),read,due)
    for node in curve["nodes"]:
        for gap in node["missing"]:
            if gap["reason"]=="exit_withheld":
                require(gap["key"]==value["key"] and value["state"] in ("withheld","missing_exit"),
                        "Missing price without a pending unit")
                # The general grid only knows that there was no posting.
                if value["state"]=="missing_exit":
                    gap["reason"] = "missing_exit"
    return curve


def summarize(report, sessions, grid):
    (plan,_,_), = sessions
    sid = plan["source"][1]["id"]
    row, = report["coverage"]
    require(row["snapshot"]==sid,"Wrong session")
    leader = validate_choices(row)
    if report["status"] not in ("complete","incomplete","open_position"):
        return None
    def denied(rows):
        require(rows is not None and all(r["status"] in ("denied","allowed") and
                r["snapshot"]==sid for r in rows),"Unverified permission")
        return frozenset((sid,r["uid"]) for r in rows if r["status"]=="denied")
    refused = denied(report["attempts"])
    held = denied(report["planned_exits"])
    values = {role:_single(linked._account(role,sessions,denied=refused,blocked_exits=held))
              for role in ROLES}
    read,due = equity_grid._reader(sessions)
    for value in values.values():
        value["valuation"] = _value_role(grid,value,read,due)
    if report["shared"] is not None:
        witness, = report["shared"]
        require(report["shared"]==report["separate"],"Ambiguous posting order")
        for role,account in zip(report["roles"],witness["accounts"],strict=True):
            value = values[role]
            require(value["ledger"]==account["ledger"] and value["net"]==account["net"]
                    and value["fees"]==account["fees"],"Divergent ledger")
            require(value["valuation"]==account["valuation"],"Divergent valuation")
    return dict(leader=leader,values=values,pairs=_differences(values))

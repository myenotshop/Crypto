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


def conditional_facts(report, sessions):
    """One decision only. Keep all branches keyed by the *instrument* refusal set."""
    if report["status"]!="unproven_exit":
        return None
    if any(a["status"]=="unproven" for a in report["attempts"]):
        return None
    from entry_eligibility import scenarios
    (plan,_,_), = sessions
    sid = plan["source"][1]["id"]
    attempts,sales = report["attempts"],report["planned_exits"]
    row, = report["coverage"]
    require(row["snapshot"]==sid and tuple(report["roles"])==ROLES,"Wrong decision")
    validate_choices(row)
    require(all(r["snapshot"]==sid and r["status"] in ("allowed","denied","unproven")
                for r in attempts+sales),"Unknown permission")
    refused, = scenarios(attempts)
    eligible = {(sid,r["uid"]) for r in attempts if r["status"]=="allowed"}
    require({(sid,r["uid"]) for r in sales}==eligible and len(sales)==len(eligible),
            "Missing exit permission")
    expected = set(scenarios(sales))
    branches = {}
    entries = {}
    for scenario in report["conditional_envelope"]:
        blocked = frozenset(scenario["blocked_exits"])
        require(blocked in expected and blocked not in branches and
                frozenset(scenario["denied"])==refused,"Unexpected scenario")
        results = branches[blocked] = {}
        joint = scenario["shared"]
        require(joint==scenario["separate"] and (joint is None or len(joint)==1),
                "Ambiguous conditional path")
        for i,role in enumerate(ROLES):
            account = linked._account(role,sessions,denied=refused,blocked_exits=blocked)
            value = _single(account)
            rows = value["ledger"]
            prefix = [r for r in rows if r["action"]!="exit"]
            require(rows[:len(prefix)]==prefix and
                    all(r["at_ms"]==plan["input"]["decision_ms"] for r in prefix),
                    "Not a single entry round")
            proof = dict(rows=prefix,denied=value["denied"],key=value["key"])
            require(entries.setdefault(role,proof)==proof,"Entry depends on exit permission")
            if joint is not None:
                witness = joint[0]["accounts"][i]
                require(witness["ledger"]==rows and witness["fees"]==value["fees"]
                        and witness["net"]==value["net"],"Conditional ledger mismatch")
            state = value["state"]
            if value["key"]:
                require((state=="withheld")==(value["key"] in blocked),
                        "Wrong instrument permission")
            cash = rows[-1]["after"] if rows else linked.INITIAL
            # A missing price proves neither sale nor continuing ownership.
            # The entry balance remains a floor only for this one-unit fee.
            uncertain = state=="missing_exit"
            require(not uncertain or linked.FEE==1,"Unsupported sale floor")
            results[role] = dict(state=state,minimum=cash,cash=None if uncertain else cash,
                                 fees=None if uncertain else value["fees"],key=value["key"])
    require(set(branches)==expected,"Incomplete exit envelope")
    return dict(entries=entries,branches=branches)

"""Offline. python -I -B missing_sequence.py tools/enot-eval [--baseline]."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def fixture(kind):
    encode,prepare = c.as_bytes,c.prepare
    def inject(rows):
        if isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and rows[0].get("through_ms")==c.D and rows[0].get("source")==c.SOURCE:
            rows=list(rows)
            if kind=="scope":
                rows.append(dict(kind="unclear",source=c.SOURCE,seq=1,effective_ms=c.D+30000,got_ms=c.D+30100,uid=c.B))
            if kind!="no_mark":
                rows.append(dict(kind="mark",source=c.SOURCE,through_ms=c.Q,last=int(kind!="open"),got_ms=c.Q+100))
        return encode(rows)
    def create(root):
        with patch.object(c,"as_bytes",inject):
            return prepare(root,"unconfirmed")
    return patch.object(c,"prepare",create)


def run(home, kind):
    s = d.Episodes(home)
    with fixture(kind), patch.object(c, "_world", side_effect=AssertionError):
        n = s.new()
        pin = s.read(n)[0]
    folder = s.paths(n)[0]
    stage = folder/"plan"
    before = d.inventory(stage)
    result = s.reveal(n)
    assert before == d.inventory(stage)
    stamp = d.inventory(home)
    with patch.object(c, "_world", side_effect=AssertionError):
        fresh = d.Episodes(home)
        saved, outcome, _, report = fresh.read(n)
        assert (saved, outcome) == (pin, result)
        status, message = d._episode_status(fresh,n)
        print(kind, status, message)
        try:
            fresh.reveal(n)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected second reveal")
    assert d.inventory(home) == stamp
    rows = json.loads((stage/"journal"/"listings").read_bytes())
    assert len(rows) == {"scope":3,"gap":2,"open":2,"no_mark":1}[kind]
    reasons = {r["uid"]:r["reason"] for r in report["planned_exits"]}
    assert reasons == ({c.A:"open",c.B:"unknown_scope"} if kind=="scope" else {c.A:kind,c.B:kind})
    for r in report["credit_checks"]:
        assert r["price_ms"] == c.D+60500
        known = reasons[r["uid"]] == "open"
        assert r["earliest_credit_ms"] == (c.D+60500 if known else None)
    if kind == "open":
        assert status == "closed"
        a,b,p = (report["single_case"]["values"][role] for role in c.ROLES)
        assert [(x["ledger"][-1]["after"],x["net"],x["fees"]) for x in (a,b)] == [(107,6,2),(94,-7,2)]
        assert p["ledger"] == []
    else:
        assert status == "unknown"
        facts = report["exit_facts"]
        roles = report["snapshot_exit_evidence"]["roles"]
        for role,low,high in [("local",40,107),("A",30,94)]:
            confirmed = kind=="scope" and role=="local"
            assert {x[role]["cash"] for x in facts["branches"].values()} == ({high} if confirmed else {low,high})
            assert (roles[role]["fees_min"],roles[role]["fees_max"]) == (2 if confirmed else 1,2)
            assert roles[role]["net"] == (6 if confirmed else None)
        assert roles["B"]["cash"] == 101 and roles["B"]["fees_max"] == 0
        assert [x["action"] for x in facts["entries"]["local"]["rows"]] == ["enter","skip"]
        assert [x["action"] for x in facts["entries"]["A"]["rows"]] == ["enter"]
    for ext in ("html","svg"):
        page = (folder/"outcome"/"screen"/("after."+ext)).read_text(encoding="utf8")
        blind = (stage/"screen"/("before."+ext)).read_text(encoding="utf8")
        assert "Допуск выхода не подтверждён" not in blind
        if kind == "no_mark":
            assert "нет отметки" in page
        if kind == "gap":
            assert ("Нет сообщения №1" in page) == (not baseline)
            assert "нет отметки" not in page and "Запрет выхода" not in page
        if kind == "scope":
            assert ("неясен охват" in page) == (not baseline)
        if not baseline and kind != "open":
            assert report["exit_reason"]["summary"] in message
            for note in report["exit_reason"]["lines"]:
                assert note in page and note not in blind


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for k in ("no_mark","gap","open","scope"):
            run(Path(tmp)/k,k)

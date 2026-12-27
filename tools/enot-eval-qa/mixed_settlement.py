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
            if kind in (c.A,c.B):
                rows.append(dict(kind="unclear",source=c.SOURCE,seq=1,effective_ms=c.D+30000,got_ms=c.D+30100,uid=kind))
            if kind!="no_mark":
                rows.append(dict(kind="mark",source=c.SOURCE,through_ms=c.Q,last=int(kind!="open"),got_ms=c.Q+100))
        return encode(rows)
    def create(root):
        with patch.object(c,"as_bytes",inject):
            return prepare(root,"unconfirmed")
    return patch.object(c,"prepare",create)


def run(home, unknown):
    s = d.Episodes(home)
    with fixture(unknown), patch.object(c, "_world", side_effect=AssertionError):
        name = s.new()
        pin = s.read(name)[0]
    folder = s.paths(name)[0]
    stamp = d.inventory(folder/"plan")
    result = s.reveal(name)
    assert stamp == d.inventory(folder/"plan")
    stamp = d.inventory(home)
    with patch.object(c, "_world", side_effect=AssertionError):
        p, r, _, report = d.Episodes(home).read(name)
        assert (p,r) == (pin,result)
        try:
            s.reveal(name)
        except ValueError:
            pass
        else:
            raise AssertionError("Repeated disclosure")
    assert stamp == d.inventory(home)
    if unknown == "open":
        v = report["single_case"]["values"]
        assert [v[k]["net"] for k in c.ROLES] == [6,-7,0]
        print(unknown, v["local"]["net"]-v["A"]["net"])
        return
    assert report["status"] == "unproven_exit"
    known, role, price, start, cash, net = ((c.A,"local",68,40,107,6) if unknown == c.B
                                            else (c.B,"A",65,30,94,-7))
    ev = report["snapshot_exit_evidence"]
    assert ev["roles"][role]["net"] == net
    assert ev["roles"]["A" if role=="local" else "local"]["net"] is None
    assert ev["pair_deltas"][0]["net"] is None
    check, = [x for x in report["credit_checks"] if x["uid"] == known]
    assert check["price_ms"] == check["earliest_credit_ms"] == c.D+60500
    assert check["permission_ms"] == c.D+60100
    observed = set()
    for variant in report["conditional_envelope"]:
        common, = variant["shared"]
        a,b,_ = common["accounts"]
        settled = common["accounts"][c.ROLES.index(role)]
        sale, = [r for r in settled["ledger"] if r["action"] == "exit"]
        assert (sale["before"],sale["after"],sale["at_ms"]) == (start,cash,c.D+60500)
        assert sale["after"]-sale["before"] == price-1
        assert (settled["fees"], settled["net"]) == (2,net)
        observed.add((a["cash"]-b["cash"],a["fees"]-b["fees"]))
    assert observed == ({(77,1),(13,0)} if unknown==c.B else {(-54,-1),(13,0)})
    print(known, net, observed)
    false = known+" · Исход зависит от допуска и цены"
    credit = f"{known} · выход {price} · зачислено {price-1} в +60500 мс"
    assert (false in d._protection(report)[role]) == baseline
    for ext in ("html","svg"):
        screen = folder/"outcome"/"screen"
        page = (screen/("after."+ext)).read_text(encoding="utf8")
        assert credit not in (screen/("before."+ext)).read_text(encoding="utf8")
        assert (false in page) == baseline and (credit in page) != baseline
        if not baseline:
            assert known+" · Позиция закрыта" in page
            assert f"свободно {cash} · комиссии 2 · чистыми {net:+d}" in page
            assert unknown+" · чистый итог неизвестен" in page
            assert "Разница чистых итогов неизвестна" in page
            assert f"Если выход {unknown} разрешён · разница чистых итогов +13" in page


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for k in (c.B,c.A,"open"):
            run(Path(tmp)/k,k)

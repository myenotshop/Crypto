"""Offline. python -I -B mixed_copies.py tools/enot-eval [--baseline]."""
import shutil
from itertools import permutations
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


def run(home):
    source = d.Episodes(home/"source")
    with fixture(c.B), patch.object(c, "_world", side_effect=AssertionError):
        name = source.new()
        pin = source.read(name)[0]
    stores, seals = {}, {}
    original = c._world("demo")["messages"]
    for key, a, b in (("P",68,65), ("PA",61,65), ("PB",68,1)):
        s = stores[key] = d.Episodes(shutil.copytree(source.home, home/key))
        stage = s.paths(name)[0]
        saved = d.inventory(stage/"plan")
        world = c._world("demo")
        world["messages"][c.A][-2]["price"] = a
        world["messages"][c.B][-2]["price"] = b
        with patch.object(c, "_world", return_value=world):
            seals[key] = s.reveal(name)
        assert d.inventory(stage/"plan") == saved
        p,r,_,report = s.read(name)
        assert (p,r) == (pin,seals[key])
        _,_,tape = d._released_tape(stage/"outcome"/"journal",r)
        assert tape == world["messages"]
        assert [uid for uid in original if original[uid]!=tape[uid]] == (
            [] if key=="P" else [c.A if key=="PA" else c.B])
        for variant in report["conditional_envelope"]:
            run, = variant["shared"]
            local, leader, abstain = run["accounts"]
            assert local["ledger"][-1]["after"]-local["ledger"][-1]["before"] == a-1
            assert (local["cash"],local["fees"],local["net"]) == (39+a,2,a-62)
            assert abstain["cash"] == 101
            held = (c.SID,c.B) in variant["blocked_exits"]
            assert (leader["cash"],leader["fees"]) == ((30,1) if held else (29+b,2))
        roles = report["snapshot_exit_evidence"]["roles"]
        assert roles["A"]["net"] is None and roles["A"]["cash"] == (30 if b==1 else None)
    assert len(set(seals.values())) == 3
    stores["K"] = d.Episodes(shutil.copytree(stores["P"].home,home/"K"))
    def stamp():
        return d.inventory(home), {p:p.stat().st_mtime_ns for p in home.rglob("*") if p.is_file()}
    saved = stamp()
    with patch.object(c,"_world",side_effect=AssertionError):
        for left,right in permutations(("P","PA","PB"),2):
            status,msg = d._compare_episode(stores[left], stores[right], name)
            print(left,right,status)
            assert status=="conflict" and "Сохраните обе копии" in msg
            assert f"Текущий исход · {seals[left]}" in msg and f"Во второй папке · {seals[right]}" in msg
            assert ("Недостаточно данных" in msg) == baseline
            if baseline:
                continue
            assert ("Енот · TEST-A#1" in msg) == ("PA" in (left,right))
            assert ("Лидер оборота · TEST-B#1" in msg) == ("PB" in (left,right))
            for side,k in (("Текущая",left),("Вторая",right)):
                if "PA" in (left,right):
                    amount = "60 · свободно 100 · комиссии 2 · чистыми -1" if k=="PA" else "67 · свободно 107 · комиссии 2 · чистыми +6"
                    assert f"{side} · зачислено {amount}" in msg
                    assert "TEST-A#1 · продажа подтверждена" in msg
                if "PB" in (left,right):
                    cash = "точно 30" if k=="PB" else "30 или 94"
                    assert f"{side} · свободно {cash}" in msg
                    assert "TEST-B#1 · продажа не доказана" in msg
        for left,right in (("P","K"),("K","P")):
            assert d._compare_episode(stores[left],stores[right],name)[0]=="match"
        for store in stores.values():
            try:
                store.reveal(name)
            except ValueError:
                pass
            else:
                raise AssertionError("Repeated reveal")
    assert saved==stamp()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run(Path(tmp))

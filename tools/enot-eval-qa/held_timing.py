"""UI01 synthetic refusal timing. Compare reopened siblings on a reviewed copy."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d
c = d.case
CASES = {"normal":None, "held":(30000,30100,60100), "held-b":(30000,30100,60100),
         "early":(10000,10100,60100), "after":(30000,60050,60100),
         "verdict":(30000,30100,60900)}


def prepare(s, kind):
    original, encode = c.prepare, c.as_bytes
    mode = kind if kind in ("normal", "held-b") else "held"

    def changed(data):
        if (mode != "normal" and isinstance(data,list) and len(data)==3
                and isinstance(data[1],dict) and data[1].get("kind")=="stop_exit"):
            at, received, proof = CASES[kind]
            data = [data[0],dict(data[1], effective_ms=c.D+at,got_ms=c.D+received),
                    dict(data[2],got_ms=c.D+proof)]
        return encode(data)

    with patch.object(c,"prepare",lambda p:original(p,mode)), patch.object(c,"as_bytes",changed):
        name = s.new()
    s.reveal(name)
    return name


def inspect(home, name, kind):
    s = d.Episodes(home)
    old = d.inventory(s.home)
    with patch.object(c,"_world",side_effect=AssertionError):
        _, seal, b, r = s.read(name)
        view = d.content(b,r)
    assert seal and d.inventory(s.home)==old
    j = s.paths(name)[0]/"outcome"/"journal"
    feed = json.loads((j/"listings").read_bytes())
    accounts = r["single_case"]["values"]
    if kind != "normal":
        role, symbol, cost = ("A",c.B,70) if kind=="held-b" else ("local",c.A,60)
        notice, = [x for x in feed if x["kind"]=="stop_exit" and x["uid"]==symbol]
        mark, = [x for x in feed if x["kind"]=="mark" and x["through_ms"]>=c.Q]
        assert mark["last"]==notice["seq"]==1
        times = (notice["effective_ms"]-c.D,notice["got_ms"]-c.D,
                 max(mark["got_ms"],notice["got_ms"])-c.D)
        assert times==CASES[kind]
        denied, = [x for x in r["planned_exits"] if x["uid"]==symbol]
        assert denied["status"]=="denied" and denied["permission_ms"] is None
        v = accounts[role]
        assert v["state"]=="withheld" and v["net"] is None and v["fees"]==1
        assert [x["action"] for x in v["ledger"] if x["action"]!="skip"]==["enter"]
        assert v["ledger"][-1]["locked"]==cost
        for delay in (60000,70000):
            node, = [x for x in v["valuation"]["nodes"] if x["at_ms"]==c.D+delay]
            assert node["cash"]==101-cost-1 and node["equity"] is None
            assert node["missing"][0]["reason"]=="exit_withheld"
    return [view, [d.digest(c.as_bytes(accounts[k])) for k in c.ROLES]]


if __name__=="__main__":
    assert __debug__
    if len(sys.argv)>2:
        print(json.dumps(inspect(*sys.argv[2:])))
    else:
        with TemporaryDirectory() as tmp:
            s = d.Episodes(Path(tmp)/"profile")
            results = {}
            for kind in CASES:
                name = prepare(s,kind)
                cmd = [sys.executable,"-I","-B",__file__,sys.argv[1],str(s.home),name,kind]
                result = subprocess.check_output(cmd)
                assert subprocess.check_output(cmd)==result
                view, digests = results[kind] = json.loads(result)
                if kind in ("held","held-b"):
                    for index in (1 if kind=="held" else 0, 2):
                        assert digests[index]==results["normal"][1][index]
                        assert view[2][index]==results["normal"][0][2][index]
                if kind in ("early","after","verdict"):
                    print(kind, "same local card", view[2][0]==results["held"][0][2][0],
                          "same content", view==results["held"][0],flush=True)
            if "Итог запрета" in str(results["held"][0]):
                for mode, times in CASES.items():
                    cards = results[mode][0][2]
                    for i, card in enumerate(cards):
                        if times is None or i != int(mode=="held-b"):
                            assert "Итог запрета" not in str(card)
                            continue
                        at, got, proof = times
                        assert f"Запрет выхода с +{at} мс" in str(card)
                        assert f"Сообщение получено +{got} мс" in str(card)
                        assert f"Итог запрета подтверждён +{proof} мс" in card[2]
                        assert "Зачислено" not in str(card)
            print("six profiles read twice")
            # End of capture is inclusive. A delivery outside the capture is
            # rejected at registration, before an outcome could be generated.
            make, encode = c.prepare, c.as_bytes
            for delay in (1000,1001):
                def shift(data):
                    if (isinstance(data,list) and len(data)==3 and isinstance(data[1],dict)
                            and data[1].get("kind")=="stop_exit"):
                        data = [data[0],data[2],dict(data[1],got_ms=c.Q+delay)]
                    return encode(data)
                try:
                    with patch.object(c,"prepare",lambda p:make(p,"held")), patch.object(c,"as_bytes",shift):
                        name = s.new()
                except ValueError as error:
                    assert delay==1001 and str(error)=="Outside registered capture"
                    print(delay, str(error))
                    continue
                assert delay==1000
                s.reveal(name)
                _, _, b, r = s.read(name)
                assert r["status"]=="open_position"
                details = d.content(b,r)[2][0][2]
                if "Итог запрета" in str(results["held"][0]):
                    assert "Итог запрета подтверждён +61000 мс" in details
                print(delay, r["status"])

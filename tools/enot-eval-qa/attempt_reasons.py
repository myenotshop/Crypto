"""Intent versus actual paper entry. Reopen only isolated synthetic profiles."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d
c = d.case


def prepare(s, mode):
    original = c._policy
    def altered(role, candidates, values):
        answers = original(role, candidates, values)
        for symbol, a in answers.items():
            if mode=="why-pass" and a["action"]=="pass":
                a["reason"] = "Не хватает средств"
            if mode=="why-idea" and role=="local":
                a["reason"] = "Другая причина входа"
            if mode=="pass-b" and role=="local" and symbol==c.B:
                answers[symbol] = dict(action="pass",reason="Сознательный отказ B")
        return answers
    with patch.object(c, "_policy", altered):
        return s.new()


def inspect(home, name):
    s = d.Episodes(home)
    old = d.inventory(s.home)
    with patch.object(c,"_world",side_effect=AssertionError):
        _, result, b, r = s.read(name)
        content = d.content(b,r)
    assert old==d.inventory(s.home)
    rows = b["row"]["answers"]
    assert len(rows)==6 and all(a["symbol"]!=c.C for a in rows)
    pairs = {(a["actor"],a["symbol"]):a for a in rows}
    summary = []
    for role in c.ROLES:
        for symbol in (c.A,c.B):
            answer = pairs[role,symbol]
            action = answer["status"]
            actual = None
            if result:
                ledger = r["single_case"]["values"][role]["ledger"]
                entries = [x for x in ledger if x["key"][1]==symbol and x["action"]!="exit"]
                assert len(entries)==int(action=="idea")
                if entries:
                    entry, = entries
                    actual = [entry["action"],entry["before"],entry["after"],entry["reason"]]
            summary.append([role,symbol,action,answer["reason"],actual])
    return [summary, content]


if __name__=="__main__":
    assert __debug__
    if len(sys.argv)>2:
        print(json.dumps(inspect(*sys.argv[2:])))
    else:
        with TemporaryDirectory() as tmp:
            s = d.Episodes(Path(tmp)/"profile")
            for mode in ("demo","why-pass","why-idea","pass-b"):
                name = prepare(s,mode)
                folder = s.paths(name)[0]/"plan"
                stamp = d.inventory(folder)
                cmd = [sys.executable,"-I","-B",__file__,sys.argv[1],str(s.home),name]
                before, pre = json.loads(subprocess.check_output(cmd))
                s.reveal(name)
                after, post = json.loads(subprocess.check_output(cmd))
                assert d.inventory(folder)==stamp and pre[:2]==post[:2] and not pre[2]
                assert [r[:4] for r in before]==[r[:4] for r in after]
                assert [r[4] for r in after]==[["enter",101,40,None],
                        None if mode=="pass-b" else ["skip",40,40,"capital"],None,
                        ["enter",101,30,None],None,None]
                if mode=="demo":
                    base = [pre,post]
                    print(after)
                print(mode,"same before/after",pre==base[0],post==base[1],
                      "None in levels","Вход None" in str(pre[0]),flush=True)
                if "причина «" in str(base[0][0]):
                    if mode!="demo":
                        assert pre!=base[0] and post!=base[1]
                    assert "None" not in str(pre[0])
                    for role,symbol,action,reason,_ in before:
                        lines = next(card[3] for card in pre[0] if card[0]==symbol)
                        label = {"local":"Енот","A":"Лидер оборота","B":"Полный отказ"}[role]
                        intent = "отказ до движения" if action=="pass" else "план входа"
                        assert f"{label} · {intent} · причина «{reason}»" in lines
                    assert str(post[2]).count("не хватило средств")==int(mode!="pass-b")

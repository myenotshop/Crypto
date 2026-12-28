"""Offline check with two trusted source trees. Run from a separate directory."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


def setup(t, root, unclear, held):
    t.home = root / "v32"
    t.store = d.Episodes(t.home)
    rows = []
    for kind, uid, at in (("unclear", unclear, 30000), ("stop_exit", held, 40000)):
        if uid:
            rows.append(dict(kind=kind, uid=uid, seq=len(rows)+1, source=c.SOURCE,
                             effective_ms=c.D+at, got_ms=c.D+at+100))
    rows.append(dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=len(rows), got_ms=c.Q+100))
    with t.listing_prefix(rows), patch.object(c, "_world", side_effect=AssertionError):
        name = t.store.new()
    shutil.copytree(t.home, root/"v33")
    assert d.inventory(t.home) == d.inventory(root/"v33")
    t.store.reveal(name)
    shutil.copytree(t.home, root/"same32")


def check(t, root, unclear, held, baseline):
    a, b = (d.Episodes(root/k) for k in ("v32", "v33"))
    name, = b.names()
    compare = lambda x, y: d._compare_episode(x, y, name)
    assert compare(a, b)[0] == "pending"
    if held == c.B and unclear:
        for mode in ("gap", "zero"):
            alt = d.Episodes(shutil.copytree(b.home, root/mode))
            world = c._world("demo" if mode == "zero" else "gap")
            if mode == "zero":
                world["messages"][c.A][-2]["price"] = 1
            with patch.object(c, "_world", return_value=world):
                alt.reveal(name)
            for x,y in ((alt,a), (a,alt)):
                kind, msg = compare(x,y)
                assert kind == "conflict" and ("точно 40" if mode == "zero" else "верх неизвестен") in msg
    b.reveal(name)
    same = d.Episodes(shutil.copytree(b.home, root/"same33"))
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError):
        left, right = a.read(name), b.read(name)
        assert left[:2] == right[:2]
        assert left[3]["single_case"] == right[3]["single_case"]
        assert left[3].get("exit_facts") == right[3].get("exit_facts")
        folders = [s.paths(name)[0]/"outcome" for s in (a,b)]
        assert d.inventory(folders[0]/"journal") == d.inventory(folders[1]/"journal")
        mixed = bool(unclear and held)
        for ext in ("html", "svg"):
            x, y = [(p/"screen"/("after."+ext)).read_bytes() for p in folders]
            assert (x != y) == mixed
            if mixed:
                for note in ("Запрет выхода с +40000 мс", "Сообщение получено +40100 мс",
                             "Итог запрета подтверждён +60100 мс", "Продажи и зачисления нет"):
                    assert note.encode() not in x and note.encode() in y
        if mixed:
            index, amount = (1,30) if held == c.B else (0,40)
            for variant in left[3]["conditional_envelope"]:
                run, = variant["shared"]
                account = run["accounts"][index]
                assert (account["cash"], account["fees"], account["net"]) == (amount,1,None)
                assert [r["action"] for r in account["ledger"] if r["action"] != "skip"] == ["enter"]
            for s in (a,b):
                t.home, t.store = s.home, s
                assert "Итог запрета подтверждён +60100 мс" in "\n".join(t.rendered(name))
        modern = json.loads((folders[1]/"screen"/"receipts.json").read_bytes())["version"]
        assert modern in (33, 34, 35, 36, 37, 38, 39)
        for x, y, i, j in ((a,b,32,modern), (b,a,modern,32),
                           (a,d.Episodes(root/"same32"),32,32), (b,same,modern,modern)):
            kind, msg = compare(x,y)
            assert kind == "match"
            if baseline:
                assert "HTML" not in msg and "Коды плана и исхода совпадают" in msg
            else:
                assert f"Текущая · выпуск {i}" in msg and f"Вторая · выпуск {j}" in msg
                assert ("HTML и SVG исхода различаются" in msg) == (mixed and i != j)
                assert ("HTML и SVG исхода совпадают" in msg) == (not mixed or i == j)
                if mixed and i != j:
                    assert ("В текущей папке" if i == 32 else "Во второй папке") in msg
                    assert "нет времени запрета" in msg
                else:
                    assert "нет времени запрета" not in msg
            if i != j and mixed:
                t.store = x
                w = t.controller()
                w.picker.set(name)
                with patch("tkinter.filedialog.askdirectory", return_value=str(y.home.resolve())):
                    w.open()
                    key = w.draw.call_args.args[:2]
                    w.compare_copy(name, *key)
                    assert w.label.call_args_list[-2].args[1] == msg
                    assert w.active is None
                    w.open()
                    assert w.draw.call_args.args[:2] == key
            if i == 32 and j == modern:
                print(unclear, held, msg.replace("\n"," / "))
        assert d.inventory(root) == stamp
        if held == c.B and unclear:
            for i, part in enumerate(("screen/after.html","screen/after.svg","journal/listings","screen/receipts.json")):
                broken = d.Episodes(shutil.copytree(b.home, root/f"bad{i}"))
                file = broken.paths(name)[0]/"outcome"/part
                file.write_bytes(file.read_bytes()+b" ")
                assert compare(a, broken)[0] == compare(broken, a)[0] == "unchecked"


if __name__ == "__main__":
    if sys.argv[1] == "--phase":
        _, _, path, action, folder, mode = sys.argv
        sys.path.insert(0, str(Path(path).resolve()))
        import case_desktop as d
        from test_case_desktop import Desktop
        c = d.case
        for n, (u,h) in enumerate(((c.A,c.B), (c.B,c.A), (c.A,None), (None,c.B))):
            root = Path(folder)/str(n)
            if action == "setup":
                setup(Desktop(),root,u,h)
            elif action == "check":
                check(Desktop(),root,u,h,mode=="--baseline")
            else:
                a,b = (d.Episodes(root/k) for k in ("v32","v33"))
                name, = a.names()
                for x,y in ((a,b),(b,a)):
                    assert d._compare_episode(x,y,name)[0]=="unchecked"
    else:
        with TemporaryDirectory() as tmp:
            for path, action in ((sys.argv[1],"setup"), (sys.argv[2],"check"), (sys.argv[1],"legacy")):
                subprocess.run([sys.executable, "-I", "-B", __file__, "--phase", path, action,
                                tmp, sys.argv[3] if len(sys.argv)>3 else "fixed"], check=True)

"""Offline synthetic restart check. Pass tools/enot-eval and optionally --baseline."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d
from test_case_desktop import Desktop

c = d.case


def additions(unclear, held):
    rows = []
    for kind, uid, offset in (("unclear", unclear, 30000), ("stop_exit", held, 40000)):
        if uid:
            rows.append(dict(kind=kind, source=c.SOURCE, seq=len(rows)+1, uid=uid,
                             effective_ms=c.D+offset, got_ms=c.D+offset+100))
    rows.append(dict(kind="mark", source=c.SOURCE, through_ms=c.Q,
                     last=len(rows), got_ms=c.Q+100))
    return rows


def run(home, unclear, held):
    t = Desktop()
    t.home = home
    store = d.Episodes(home)
    with t.listing_prefix(additions(unclear, held)), patch.object(c, "_world", side_effect=AssertionError):
        name = store.new()
        pin = store.read(name)[0]
    result = store.reveal(name)
    t.store = d.Episodes(home)
    stamp = d.inventory(home)
    with patch.object(c, "_world", side_effect=AssertionError):
        p, r, _, report = t.store.read(name)
        assert (pin, result) == (p, r)
        status, title = d._episode_status(t.store, name)
        w = t.controller()
        w.tk = Mock()
        w.overview()
        w.body.after.call_args.args[1]()
        summary = w.label.return_value.configure.call_args.kwargs["text"]
        button = w.tk.Button.call_args.kwargs
        assert summary.startswith('В очереди 0')
        assert title in button["text"]
        button["command"]()
        assert w.active == name
        screen = t.store.paths(name)[0]/"outcome"/"screen"
        views = ["\n".join(t.rendered(name))]
        views.extend((screen/("after."+ext)).read_text("utf8") for ext in ("html", "svg"))
        print(unclear, held, status, title, summary.splitlines()[0])
        baseline = "--baseline" in sys.argv
        opened = bool(held and (not unclear or not baseline))
        assert status == ("open" if opened else "unknown")
        assert f"открыто {int(opened)} · неизвестно {int(not opened)}" in summary
        assert (button["fg"] == "#a63521") == opened
        if unclear:
            assert "неясен охват · " + unclear in title
            if held:
                assert (held in title) == opened
        if unclear and held:
            role, amount = ("A", 30) if held == c.B else ("local", 40)
            diffs = set()
            for variant in report["conditional_envelope"]:
                joint, = variant["shared"]
                local, leader, _ = joint["accounts"]
                account = joint["accounts"][c.ROLES.index(role)]
                assert [v["action"] for v in account["ledger"] if v["action"] != "skip"] == ["enter"]
                assert (account["cash"], account["fees"], account["net"]) == (amount, 1, None)
                diffs.add((local["cash"]-leader["cash"], local["fees"]-leader["fees"]))
            assert diffs == ({(10, 0), (77, 1)} if held == c.B else {(10, 0), (-54, -1)})
            for view in views:
                assert held + " · Позиция открыта, выход запрещён" in view
                for line in ("Запрет выхода с +40000 мс", "Сообщение получено +40100 мс",
                             "Итог запрета подтверждён +60100 мс", "Продажи и зачисления нет",
                             "Разница чистых итогов неизвестна"):
                    assert (line in view) != baseline, line
                if not baseline:
                    assert f"Открыта 1 ед. {held}. Свободно {amount}." in view
                    for cash, fees in diffs:
                        assert f"разница свободных средств {cash:+d} · комиссий {fees}" in view
        try:
            t.store.reveal(name)
        except ValueError:
            pass
        else:
            raise AssertionError("Repeated reveal")
        assert stamp == d.inventory(home)
        return title


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        titles = [run(Path(tmp)/str(i), u, h) for i, (u, h) in enumerate(
            [(c.A, c.B), (c.B, c.A), (c.A, None), (None, c.B)])]
        assert (titles[0] == titles[2]) == ("--baseline" in sys.argv)

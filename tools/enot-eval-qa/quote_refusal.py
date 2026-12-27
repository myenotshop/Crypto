"""Offline quote mismatch check. Never open the future after a refusal."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case


def screen(store, name=None):
    w = d.Window.__new__(d.Window)
    w.store, w.active = store, None
    w.body, w.picker, w.canvas = Mock(), Mock(), Mock()
    w.show_button, w.draw, w.label = Mock(), Mock(), Mock()
    w.body.winfo_children.return_value = []
    w.picker.get.return_value = name or ""
    w.picker.set.side_effect = lambda key: setattr(w.picker.get, "return_value", key)
    w.load("open" if name else "new")
    assert not w.active
    w.draw.assert_not_called()
    w.show_button.configure.assert_called_with(state="disabled")
    return " ".join(call.args[1] for call in w.label.call_args_list)


def check(root, baseline):
    store = d.Episodes(root)
    control = store.new()
    store.reveal(control)
    outcome = store.read(control)
    ledger = outcome[3]["single_case"]["values"]["local"]["ledger"]
    first, = [r for r in ledger if r["action"] == "enter"]
    print(first)
    assert first["before"] == 101 and first["after"] == 40 and first["locked"] == 60 and first["fee"] == 1
    obs = c.fx.obs
    for symbol, price in ((c.A, 60), (c.B, 70)):
        for delta in (1, -1):
            def moved(value, at, *args, **kwargs):
                if at == c.T+1100 and value == price:
                    value += delta
                return obs(value, at, *args, **kwargs)
            names = set(store.names())
            with patch.object(c, "_world", side_effect=AssertionError) as future:
                with patch.object(c.fx, "obs", moved):
                    creation = screen(store)
                name, = set(store.names()) - names
                folder, anchors = store.paths(name)
                journal = folder/"plan"/"journal"
                trial = journal/"trial"
                pin = d.digest((trial/"plan.json").read_bytes())
                plan = c.trial._plan(trial, pin)
                card, = [x for x in plan["input"]["candidates"] if x["symbol"] == symbol]
                assert card["inputs"]["price"]["value"] == price
                assert card["confirmation_state"] == "ok" and card["confirmation"]["value"] == price+delta
                assert len(c.trial._read(trial, pin, plan)) == 6
                assert c.linked.capacity([(trial, pin)])["local"]["gaps"] > 0
                assert not any(p.exists() for p in (journal/"frozen", anchors/"plan",
                               folder/"outcome", store.disclosures/name))
                stamp = d.inventory(root)
                fresh = d.Episodes(root)
                opened = screen(fresh, name)
                for op in (fresh.read, fresh.reveal):
                    try:
                        op(name)
                    except ValueError as exc:
                        if baseline:
                            assert type(exc) is d.IncompleteSave
                        else:
                            assert type(exc) is d.QuoteMismatch
                    else:
                        raise AssertionError("refusal accepted")
                if baseline:
                    assert "Создание не подтверждено" in creation and "Неполная запись" in opened
                else:
                    for message in (creation, opened):
                        assert symbol in message and f"план {price}, котировка {price+delta}" in message
                        assert "Списания нет" in message
                assert fresh.read(control)[:2] == outcome[:2]
                assert d.inventory(root) == stamp
                future.assert_not_called()
                print(symbol, price, price+delta, creation, opened)
    store.reveal(store.new())


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    with TemporaryDirectory() as tmp:
        check(Path(tmp)/"profile", "--baseline" in sys.argv)


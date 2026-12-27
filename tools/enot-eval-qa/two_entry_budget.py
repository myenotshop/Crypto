"""Synthetic budget boundary. python -I -B two_entry_budget.py tools/enot-eval [--baseline]."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import capital
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def check(home, price):
    store = d.Episodes(home)
    trade = c.trade

    def adjusted(seq, event, value, *args, **kw):
        if seq == 4 and kw["symbol"] == c.A:
            value = price
        return trade(seq, event, value, *args, **kw)

    total = price + 72
    with patch.object(c, "trade", adjusted), patch.object(c, "_world", side_effect=AssertionError) as future:
        try:
            name = store.new()
        except ValueError as exc:
            assert total <= 101
            if baseline:
                assert str(exc) == "Fixture priority changed", exc
            else:
                assert isinstance(exc, d.BudgetRefused) and exc.costs == (price+1, 71)
            name, = store.names()
        else:
            assert total > 101
        future.assert_not_called()
    folder, anchors = store.paths(name)
    journal = folder/"plan"/"journal"
    stamp = d.inventory(home)
    pin = d.digest((journal/"frozen").read_bytes())
    before, report = c.view(journal, pin)
    snap, row = before["snapshot"], before["row"]
    assert report is None and c.case_pairs.validate_choices(row) == c.B
    assert row["selection"]["selected"][c.A]["value"] == 170 + price
    assert row["selection"]["selected"][c.B]["value"] == 287
    assert [item["symbol"] for item in snap["candidates"]] == [c.A, c.B]
    payload = c.trial._plan(journal/"trial", row["plan_pin"])["input"]
    assert [(r["inputs"]["price"]["value"], r["confirmation"]["value"],
             r["inputs"]["oi"]["value"]) for r in payload["candidates"]] == [
                 (price, price, 900), (70, 70, 700)]
    fresh = d.Episodes(home)
    if total <= 101:
        assert not (folder/"plan"/"screen").exists() and bool(list(anchors.iterdir())) != baseline
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            for op in (fresh.read, fresh.reveal):
                try:
                    op(name)
                except ValueError as exc:
                    assert isinstance(exc, d.IncompleteSave if baseline else d.BudgetRefused)
                else:
                    raise AssertionError("invalid example accepted")
            kind, reason = d._episode_status(fresh, name)
            assert kind == ("failed" if baseline else "none")
            if not baseline:
                assert str(total) in reason and "без входа" in reason
            future.assert_not_called()
        assert not (store.disclosures/name).exists() and d.inventory(home) == stamp
        print(price, total, reason)
        # Separate arithmetic control, not a disclosure.
        batch = capital.Batch(snap, c.D, 2000, 15000, 1)
        exits = [capital.Exit((c.SID, s), c.Q, p, 1) for s, p in ((c.A, 68), (c.B, 65))]
        sim = capital.replay(101, [batch], exits, release_first=False)
        assert [r["after"] for r in sim["ledger"][:2]] == [100-price, 101-total]
        assert (sim["fees"], sim["cash"], sim["net"]) == (4, 160-price, 59-price)
        account = dict(decisions=[], partial=None, diagnostic=dict(runs=[sim]), counts={"now": 2})
        try:
            c.case_pairs._single(account)
        except ValueError as exc:
            assert "at most one" in str(exc)
        else:
            raise AssertionError("two entries passed the single-position check")
        return
    blind = fresh.read(name)
    assert blind[:2] == (pin, None) and d.inventory(home) == stamp
    note = d.content(blind[2], None)[1][1]
    assert f"останется {100-price}" in note and "71" in note
    fresh.reveal(name, expected_pin=pin)
    stamp = d.inventory(home)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        _, _, saved, report = d.Episodes(home).read(name)
        assert saved["snapshot"] == snap
        values = report["single_case"]["values"]
        local = values["local"]
        enter, skip, sale = local["ledger"]
        assert enter["key"] == sale["key"] == (c.SID, c.A)
        assert skip["key"] == (c.SID, c.B) and skip["reason"] == "capital"
        assert (enter["after"], skip["after"], sale["after"]) == (100-price, 100-price, 167-price)
        assert (local["net"], local["fees"], values["A"]["net"], values["B"]["net"]) == (
            66-price, 2, -7, 0)
        node = local["valuation"]["nodes"][0]
        assert node["equity"] == 160-price and node["marks"][0]["value"] == 60
        label = f"Разрыв {60-price:+d}"
        assert (label in str(d.content(saved, report)[2][0])) == (not baseline and price != 60)
        for ext in ("html", "svg"):
            screen = folder/"outcome"/"screen"
            assert "Разрыв " not in (screen/("before."+ext)).read_text("utf8")
            assert (label in (screen/("after."+ext)).read_text("utf8")) == (not baseline and price != 60)
        future.assert_not_called()
    assert d.inventory(home) == stamp
    print(price, total, note, local["net"], node["equity"])


with TemporaryDirectory() as tmp:
    for value in (60, 31, 30, 29, 28, 61):
        check(Path(tmp)/str(value), value)


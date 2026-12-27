"""UI01 synthetic price/permission cross-check. Run with -I -B, path to enot-eval."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
from xml.etree import ElementTree

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
PERMISSIONS = ("normal", "held", "held-b", "late-entry", "unconfirmed")
# Independently written terminal trade prices. A missing internal tick
# affects path coverage, not the known terminal price in these fixtures.
END = {"demo": (68, 65), "reverse": (53, 82), "even": (68, 72),
       "gap": (None, 65), "gap-b": (68, None), "gap-both": (None, None),
       "mid-gap": (68, 65), "mid-gap-b": (68, 65)}


def expected(permission, world, role):
    if role == "B":
        return "pass", 0, 0
    if permission == "unconfirmed":
        return "unconfirmed", None, None
    index = int(role == "A" or permission == "late-entry")
    if permission == ("held", "held-b")[index]:
        return "withheld", None, 1
    sale = END[world][index]
    if sale is None:
        return "missing_exit", None, 1
    return "closed", sale - (60, 70)[index] - 2, 2


def exercise(path, permission, world, legacy):
    store = d.Episodes(path)
    prepare = c.prepare
    with patch.object(c, "prepare", lambda root: prepare(root, permission)):
        name = store.new()
    with patch.object(c, "_world", return_value=c._world(world)) as provider:
        result = store.reveal(name)
        provider.assert_called_once()
    stamp = d.inventory(path)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        pin, saved, before, report = d.Episodes(path).read(name)
        future.assert_not_called()
    assert saved == result and d.inventory(path) == stamp
    screen = store.paths(name)[0] / "outcome" / "screen"
    html, svg = [(screen / ("after." + ext)).read_text(encoding="utf-8") for ext in ("html", "svg")]
    ElementTree.fromstring(svg)
    summary = report["single_case"]
    if permission == "unconfirmed":
        assert summary is None
        for page in (html, svg):
            assert "Допуск выхода не подтверждён" in page and "Полный отказ · свободно 101" in page
            assert "чистыми" not in page
        return Counter(unconfirmed=2)
    cards = d.content(before, report)[2]
    pairs = {(p["left"], p["right"]): p for p in summary["pairs"]}
    counts = Counter()
    for role, card in zip(("local", "A", "B"), cards, strict=True):
        state, net, fees = expected(permission, world, role)
        account = summary["values"][role]
        assert (account["state"], account["net"], account["fees"]) == (state, net, fees)
        assert sum(r["fee"] for r in account["ledger"]) == fees
        title = "Итог неизвестен" if net is None else (f"{net:+d} чистыми" if net else "0 чистыми")
        assert card[1] == title and card[-1] == net
        if role != "B":
            counts[state] += 1
            comparison = pairs.get((role, "B"))
            if net is None:
                assert comparison is None
            else:
                assert comparison["delta"] == net and not comparison["conditional"]
        if state == "missing_exit":
            assert card[2][0].startswith("По журналу")
            if not legacy:
                assert "Комиссия за выход неизвестна" in card[2]
        for page in (html, svg):
            section = page.split(card[0], 1)[1]
            if role != "B":
                section = section.split("Лидер оборота" if role == "local" else "Полный отказ", 1)[0]
            assert title in section, (role, title)
            if state == "missing_exit" and not legacy:
                assert "Комиссия за вход 1, за выход — ?" in section and "По журналу свободно" in section
                assert "· комиссии 1" not in section
            else:
                assert f"· комиссии {fees}" in section
            if state == "withheld":
                assert "Выход запрещён" in section
    return counts


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    requested = [p for p in sys.argv[2:] if p != "--baseline"] or PERMISSIONS
    for permission in requested:
        assert permission in PERMISSIONS
        stats = Counter()
        for world in END:
            with TemporaryDirectory() as tmp:
                try:
                    stats.update(exercise(Path(tmp), permission, world, "--baseline" in sys.argv))
                except Exception:
                    print(permission, world)
                    raise
        print(permission, dict(stats), flush=True)

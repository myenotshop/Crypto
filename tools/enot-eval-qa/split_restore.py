"""Synthetic whole-directory recovery matrix. Never use an existing user profile."""
from itertools import product
from pathlib import Path
from shutil import copytree
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d


def stamp(root):
    return d.inventory(root), {p: p.stat().st_mtime_ns for p in root.rglob("*")}


def run(tmp, baseline):
    plan = d.Episodes(tmp/"plan")
    name = plan.new()
    pin = plan.read(name)[0]
    copies, ids = {}, {}
    for world in ("gap", "demo"):
        store = copies[world] = d.Episodes(copytree(plan.home, tmp/world))
        assert store.read(name)[0] == pin
        with patch.object(d.case, "_world", return_value=d.case._world(world)):
            ids[world] = store.reveal(name, expected_pin=pin)
    assert ids["demo"] != ids["gap"]
    print(name, pin[:12], {k: v[:12] for k, v in ids.items()})
    alternate = d.Episodes(tmp/"alternate")
    prepare = d.case.prepare
    with patch.object(d, "datetime") as clock, patch.object(d, "uuid") as ids_for_name, \
            patch.object(d.case, "prepare", lambda path: prepare(path, "held")):
        clock.now.return_value.strftime.return_value = name[:-10]
        ids_for_name.uuid4.return_value.hex = name[-10:] + "0"*22
        alternate_name = alternate.new()
    assert alternate_name == name and alternate.read(name)[0] != pin
    alternate.reveal(name)
    originals = {s.home: stamp(s.home) for s in (*copies.values(), plan, alternate)}
    with patch.object(d.case, "_world", side_effect=AssertionError) as future:
        if not baseline:
            status, message = d._compare_episode(copies["demo"], alternate, name)
            assert status == "conflict" and "Планы различаются" in message
            assert d._compare_episode(copies["gap"], plan, name)[0] == "pending"
        for sources in product(copies, repeat=3):
            root = tmp/"-".join(sources)
            for part, source in zip(("sessions", "receipts", "disclosures"), sources, strict=True):
                copytree(copies[source].home/part, root/part)
            current = d.Episodes(root)
            before = stamp(root)
            a, b, c = sources
            error = "Changed episode" if a != b else "Disclosure mismatch" if b != c else None
            try:
                saved, result, _, report = current.read(name)
            except ValueError as exc:
                assert error == str(exc), exc
            else:
                assert not error and saved == pin and result == ids[a]
                accounts = report["single_case"]["values"]
                assert accounts["local"]["net"] == (6 if a == "demo" else None)
                assert accounts["local"]["state"] == ("closed" if a == "demo" else "missing_exit")
                assert (accounts["A"]["net"], accounts["B"]["net"]) == (-7, 0)
            try:
                current.reveal(name, expected_pin=pin)
            except ValueError as exc:
                assert str(exc) == (error or "Already revealed"), exc
            else:
                raise AssertionError("second disclosure")
            if not baseline:
                status, message = d._compare_episode(current, copies["gap"], name)
                assert status == ("unchecked" if error else "match" if a == "gap" else "conflict")
                if status == "conflict":
                    assert all(value[:12] in message for value in ids.values())
            print(sources, error or ids[a][:12], len(before[1]))
            assert stamp(root) == before
        future.assert_not_called()
    for root, expected in originals.items():
        assert stamp(root) == expected


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    with TemporaryDirectory() as tmp:
        run(Path(tmp), "--baseline" in sys.argv)


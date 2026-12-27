"""Offline UI01 check. Use -I -B and a trusted tools directory with LF sources."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def session(tools, profile, mode):
    from unittest.mock import patch
    sys.path.insert(0, str(tools / "enot-eval"))
    import case_desktop as d
    store = d.Episodes(profile)
    if mode == "create":
        plan = store.new()
        done = store.new()
        store.reveal(done)
        return
    stamp = d.inventory(profile)
    names = store.names()
    assert len(names) == 2
    states = []
    with patch.object(d.case, "_world", side_effect=AssertionError) as spy:
        for name in names:
            try:
                result = store.read(name)[1]
            except d.RegistrationMismatch:
                states.append("registration")
            except ValueError as exc:
                if str(exc) != "Decision set changed":
                    raise
                states.append("decision")
            else:
                states.append("done" if result else "plan")
            if mode == "foreign":
                try:
                    store.reveal(name)
                except d.RegistrationMismatch:
                    pass
                else:
                    raise AssertionError("foreign reveal accepted")
        spy.assert_not_called()
    assert stamp == d.inventory(profile)
    print(profile.name, tools.name, sorted(states), flush=True)
    assert sorted(states) == {"same": ["done", "plan"], "foreign": ["registration"]*2,
                              "late": ["decision", "plan"]}[mode]


def run(tools, profile, mode):
    subprocess.run([sys.executable, "-I", "-B", __file__, "--child",
                    tools, profile, mode], check=True)


def exercise(source, root):
    lf = root / "LF"
    for module in ("brain02", "enot-eval"):
        (lf / module).mkdir(parents=True)
        for src in (source / module).glob("*.py"):
            data = src.read_bytes()
            assert b"\r" not in data, src
            (lf / module / src.name).write_bytes(data)
    crlf = root / "CRLF"
    shutil.copytree(lf, crlf)
    for src in crlf.glob("*/*.py"):
        src.write_bytes(src.read_bytes().replace(b"\n", b"\r\n"))
    for code, other in ((lf, crlf), (crlf, lf)):
        profile = root / ("profile-" + code.name)
        run(code, profile, "create")
        run(code, profile, "same")
        run(other, profile, "foreign")
    for variant, name, change, mode in (
            ("one", "listing_radar", b"\r\n", "foreign"),
            ("comment", "listing_radar", b"\n# control\n", "foreign"),
            ("late", "linked", b"\r\n", "late")):
        copy = root / variant
        shutil.copytree(lf, copy)
        src = copy / "enot-eval" / (name + ".py")
        raw = src.read_bytes()
        if variant == "comment":
            src.write_bytes(raw + change)
        else:
            src.write_bytes(raw.replace(b"\n", change, 1))
        run(copy, root / "profile-LF", mode)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    if sys.argv[1:2] == ["--child"]:
        session(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            exercise(Path(sys.argv[1]).resolve(), Path(tmp))

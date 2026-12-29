"""Compare an interrupted fixture to an independently kept early copy.
Read the first role only. Peer files are never opened, parsed or copied.
"""
import argparse
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B pending_reply.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import first_reply as first

app, require = first.app, first.require


def _prefix(root, name, files):
    require(root.is_absolute() and not str(root).startswith(("//", "\\\\")), "Local path")
    store = app.Episodes(root)
    folder, anchors = store.paths(name)
    stage = folder / "plan"
    journal = stage / "journal"
    trial = journal / "trial"
    for directory in (root, store.sessions, store.receipts):
        app._directory(directory)
    require(first._names(folder) == {"plan"} and first._names(stage) == {"journal"}
            and store._claim(name) is None and not first._names(anchors), "Wrong stage")
    require(first._names(journal) == {p.split("/")[0] for p in files}, "Not a role prefix")
    expected = {p.split("/")[1] for p in files if p.startswith("trial/")}
    actual = first._names(trial)
    require(expected <= actual, "Incomplete first participant")
    peers = actual - expected
    order = [role + suffix for role in ("A", "B") for suffix in (".started", ".json", ".receipt")]
    require(peers and peers == set(order[:len(peers)]), "Unexpected partial layout")
    for entry in peers:
        first._regular(trial / entry)
    for path, stamp in files.items():
        first._regular(journal / path)
        require(app.digest((journal / path).read_bytes()) == stamp, "Different first reply")
    return peers


def inspect(root, archive, name, trusted):
    try:
        root, archive = Path(root), Path(archive)
        require(not root.samefile(archive), "Need separate copies")
        code, text = first.inspect(archive, name, trusted)
        require(code == 0, "Unverified archive")
        files = first._snapshot(archive, name, True)
        require(first._digest(name, files) == trusted, "Archive changed")
        observed = _prefix(root, name, files)
        require(first.inspect(archive, name, trusted) == (code, text)
                and _prefix(root, name, files) == observed, "Changed during comparison")
        return 0, text + "\nСверены только файлы первого ответа. Остальные роли не проверялись."
    except Exception:
        return 2, "ИМИТАЦИЯ · Первый ответ в этой копии не подтверждён."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("archive")
    parser.add_argument("digest")
    args = parser.parse_args()
    code, message = inspect(args.root, args.archive, args.episode, args.digest)
    print(message)
    raise SystemExit(code)

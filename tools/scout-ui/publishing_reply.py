"""Read only the first synthetic reply across publication of an unsealed plan.

Two stationary, local copies and a separately kept first-reply digest. Names
constrain the allowed layout. They never certify progress or a complete plan.
No peer, permission, screen or staged receipt supplies any displayed bytes.
"""
import argparse
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B publishing_reply.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import first_reply as first

app, require = first.app, first.require
PEERS = {r + s for r in ("A", "B") for s in (".started", ".json", ".receipt")}
BINDINGS = ("listings", "trial/efficiency.json", "trial/cohort.json", "frozen")
PAGES = ("before.html", "before.svg", "receipts.json")
OUTER = r"enot-[a-f0-9]{12}-before-[a-z0-9_]{8}"
PART = r"\.partial-[a-z0-9_]{8}"
TEMP = r"tmp[a-z0-9_]{8}"


def _optional(names, pattern):
    found = [n for n in names if re.fullmatch(pattern, n)]
    require(len(found) <= 1, "Multiple staging areas")
    return found[0] if found else None


def _sequence(root, names, order, temp):
    """A prefix of trial.persist writes. Only the last link may still be paired."""
    size = len(names)
    require(names == set(order[:size]), "Unexpected write order")
    linked = None
    state = None
    if temp:
        contents = first._names(temp)
        require(contents <= {"complete"}, "Unknown staging entry")
        if contents:
            source = temp / "complete"
            require(not source.is_symlink() and source.is_file(), "Bad staging file")
            if source.stat().st_nlink == 2:
                require(size and source.samefile(root / order[size-1]), "Foreign link")
                linked = order[size-1]
            else:
                first._regular(source)
        index = size - int(linked is not None)
        # An empty directory can remain between unlink and rmdir.
        choices = order[index:index+1] if contents else order[max(0, size-1):size+1]
        require(any((root / p).parent == temp.parent for p in choices), "Misplaced staging")
        state = (temp.relative_to(root).as_posix(), bool(contents), linked)
    for name in names:
        path = root / name
        if name == linked:
            require(not path.is_symlink() and path.is_file(), "Bad link")
        else:
            first._regular(path)
    return size, state


def _pages(view, partial=False):
    entries = first._names(view)
    tmp = _optional(entries, TEMP) if partial else None
    if tmp:
        entries.remove(tmp)
    require(partial or entries == set(PAGES), "Incomplete moved view")
    return _sequence(view, entries, PAGES, view / tmp if tmp else None)


def _export(stage, entries):
    outer = _optional(entries, OUTER)
    require(entries <= {"screen", outer}, "Unexpected export")
    if "screen" in entries:
        require(not outer or not first._names(stage / outer), "Duplicate screen")
        return outer, "screen", _pages(stage / "screen")
    container = stage / outer
    names = first._names(container)
    partial = _optional(names, PART)
    require(names <= {"view", partial}, "Unexpected container")
    inside = first._names(container / partial) if partial else set()
    require(inside <= {"view"} and not (inside and "view" in names), "Unexpected draft")
    if "view" in names:
        return outer, partial, "view", _pages(container / "view")
    draft = _pages(container / partial / "view", True) if inside else None
    return outer, partial, draft


def _observe(root, name, files, linked=False):
    store = app.Episodes(root)
    folder, anchors = store.paths(name)
    stage = folder / "plan"
    journal = stage / "journal"
    trial = journal / "trial"
    for path in (root, store.sessions, store.receipts):
        app._directory(path)
    require(first._names(folder) == {"plan"} and store._claim(name) is None,
            "Other stage")
    require(first._names(anchors) == ({"plan"} if linked else set()), "Wrong receipt set")
    identity = None
    if linked:
        # No search for a second name. A matching link count proves no origin.
        seal = anchors / "plan"
        require(not seal.is_symlink() and seal.is_file(), "Unexpected receipt")
        info = seal.stat()
        require(info.st_nlink == 2, "Not a paired receipt")
        identity = info.st_dev, info.st_ino
    extra = first._names(stage) - {"journal"}
    top = first._names(journal)
    sub = first._names(trial)
    require("trial" in top and PEERS <= sub, "Missing role entries")
    for peer in PEERS:
        first._regular(trial / peer)
    pending = (top - {"trial"}) | {"trial/" + p for p in sub - PEERS}
    require(files.keys() <= pending, "Missing evidence")
    pending -= files.keys()
    temps = [p for p in pending if re.fullmatch(r"(?:trial/)?" + TEMP, p)]
    require(len(temps) <= 1, "Multiple writes")
    temp = journal / temps[0] if temps else None
    progress = _sequence(journal, pending - set(temps), BINDINGS, temp)
    require(pending and (not extra or progress == (len(BINDINGS), None)), "Wrong stage")
    require(not linked or extra == {"screen"}, "No final view")
    screen = _export(stage, extra) if extra else None
    for path, stamp in files.items():
        first._regular(journal / path)
        require(app.digest((journal / path).read_bytes()) == stamp, "Changed reply")
    return progress, screen, identity


def local(path):
    path = Path(path)
    require(path.is_absolute() and not str(path).startswith(("//", chr(92)*2))
            and path.resolve(strict=True) == path, "Canonical local path required")
    return path


def inspect(root, archive, name, trusted, *, linked=False):
    try:
        root, archive = local(root), local(archive)
        require(not root.samefile(archive) and root not in archive.parents
                and archive not in root.parents, "Independent copies required")
        code, text = first.inspect(archive, name, trusted)
        require(code == 0, "No trusted early answer")
        files = first._snapshot(archive, name, True)
        require(first._digest(name, files) == trusted, "Archive changed")
        observed = _observe(root, name, files, linked)
        require(first.inspect(archive, name, trusted) == (code, text)
                and _observe(root, name, files, linked) == observed, "Unstable evidence")
        if linked:
            return 0, text + ("\nУ файла квитанции две ссылки. Источник второй неизвестен. "
                              "Сверен только первый ответ. Квитанция и экран не проверены.")
        return 0, text + ("\nПроверен только первый ответ. Внешней квитанции плана нет. "
                          "Обрыв и утрата квитанции неразличимы. Экран и другие роли не проверены.")
    except Exception:
        return 2, "ИМИТАЦИЯ · Первый ответ при сохранении плана не подтверждён."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("archive")
    parser.add_argument("digest")
    parser.add_argument("--linked", action="store_true",
                        help="только первый ответ при двух ссылках на квитанцию")
    args = parser.parse_args()
    code, message = inspect(args.root, args.archive, args.episode, args.digest, linked=args.linked)
    print(message)
    raise SystemExit(code)

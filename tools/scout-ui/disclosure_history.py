"""History only, on stationary synthetic copies. Never resume an attempt.

Keep BOTH digests outside the copies before disclosure, first from run_first
and then from a successful plan_checkpoint. Exit 0 concerns only the bound
original plan. The contents of markers and outcome are deliberately opaque.
"""
import argparse
import re
import stat
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B disclosure_history.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from plan_checkpoint import _registration, app, first, local, refusal, reply_context, require


def _metadata(path, directory=False):
    if directory:
        app._directory(path)
    s = path.lstat()
    require(directory or stat.S_ISREG(s.st_mode), "Not a plain file")
    return s.st_dev, s.st_ino, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _boundary(root, name):
    """Names and metadata only outside the plan. No descent into opaque trees."""
    store = app.Episodes(root)
    folder, anchors = store.paths(name)
    parents = (root, store.sessions, store.receipts, folder, anchors)
    identity = tuple(_metadata(path, True) for path in parents)
    stages, seals = first._names(folder), first._names(anchors)
    require("plan" in stages and stages <= {"plan", "outcome"}, "Mixed stages")
    require(seals <= {"plan", app.START, "outcome", app.CONFLICT}, "Other receipt family")
    final = seals & {"outcome", app.CONFLICT}
    require(len(final) <= 1, "Conflicting publication")
    claim = store._claim(name)
    started = app.START in seals
    outcome = "outcome" in stages
    require(started or claim is not None, "No attempt trace")
    require(not outcome or (started and claim is not None), "Detached outcome")
    require(not final or outcome, "Detached receipt")
    opaque = tuple((key, _metadata(anchors / key)) for key in sorted(seals - {"plan"}))
    claim_id = _metadata(claim, True) if claim is not None else None
    outcome_id = _metadata(folder / "outcome", True) if outcome else None
    if final:
        label = "Есть имя итоговой квитанции. Содержимое и завершение не проверялись."
    elif outcome:
        label = "Есть папка исхода без итоговой квитанции. Полнота неизвестна."
    elif started and claim is not None:
        label = "Видны started и папка раскрытия. Папки исхода нет."
    elif started:
        label = "Виден только started. Папки раскрытия нет."
    else:
        label = "Есть папка раскрытия без started. Порядок записи не подтверждён."
    stage = folder / "plan"
    app._directory(stage)
    refusal.ph._layout(stage)
    raw = None
    if "plan" in seals:
        first._regular(anchors / "plan")
        raw = (anchors / "plan").read_bytes()
    return identity, opaque, claim_id, outcome_id, label, stage, raw, app.inventory(stage)


def _verify(root, archive, name, trusted, prior):
    require(all(re.fullmatch("[0-9a-f]{64}", v) for v in (trusted, prior)), "Missing digest")
    require(not root.samefile(archive) and root not in archive.parents
            and archive not in root.parents, "Separate copies required")
    snapshot = _boundary(root, name)
    label, stage, raw, stamp = snapshot[-4:]
    files, text = reply_context.describe(archive, name, trusted)
    plan, _ = _registration(root, name, files, stage, raw, stamp, prior)
    require(reply_context.describe(archive, name, trusted) == (files, text)
            and _boundary(root, name) == snapshot, "Unstable copies")
    if raw is None:
        return 2, ("ИМИТАЦИЯ · Файлы плана совпадают с прежним отпечатком, но квитанции нет. "
                   "Причины скрыты. Исполнение неизвестно. Не повторять попытку.")
    return 0, "\n".join([
        f"ИМИТАЦИЯ · Только история плана v{plan.version}. Не повторять попытку.",
        label, "Метки не проверялись по содержимому. Исполнение неизвестно.",
        "Исходная регистрация совпала с сохранённым отпечатком. Первый ответ ниже.",
        text,
    ])


def inspect(root, archive, name, trusted, prior):
    try:
        return _verify(local(root), local(archive), name, trusted, prior)
    except Exception:
        return 2, ("ИМИТАЦИЯ · История плана не подтверждена. Причины скрыты. "
                   "Исполнение неизвестно. Не повторять попытку.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("archive")
    parser.add_argument("digest")
    parser.add_argument("--prior", required=True)
    args = parser.parse_args()
    code, message = inspect(args.root, args.archive, args.episode, args.digest, args.prior)
    print(message)
    raise SystemExit(code)

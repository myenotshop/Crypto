"""Bind an independently retained first-reply digest to a verified later stage.
Read the original plan or a pre-plan refusal. Never read the outcome.
"""
import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B reply_transition.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import first_reply as first
import refusal_history as refusal
import reply_context
from publishing_reply import local

app, case, require = first.app, first.case, first.require


def _later(root, name):
    store = app.Episodes(root)
    folder, anchors = store.paths(name)
    for path in (root, store.receipts, store.sessions, folder, anchors):
        app._directory(path)
    seals = refusal._names(anchors)
    if "plan" in seals:
        require(seals <= {"plan", app.START, app.LEGACY_GUARD, "outcome", app.CONFLICT}
                and len(seals & {app.START, app.LEGACY_GUARD}) <= 1, "Conflicting stages")
        refusal._regular(anchors / "plan")
        plan = refusal.ph.read_plan(root, name)
        _, text = refusal.ph.describe(plan)
        return plan.stamp, text
    require(len(seals) == 1 and seals <= refusal.KINDS.keys(), "Unknown stage")
    kind, = seals
    refusal._regular(anchors / kind)
    raw = (anchors / kind).read_bytes()
    code, text = refusal.inspect(root, name, app.digest(raw))
    require(code == 0, "Unverified refusal")
    return json.loads(raw)[2], text


def _first_files(stage):
    """Hash the seven original paths only after validating the stage layout."""
    journal = stage / "journal"
    capture = app.digest(app.as_bytes([case.lr.pin(case.PLAN), case.SID])) + ".capture"
    paths = ("source", "minute", capture, "trial/plan.json", "trial/local.started",
             "trial/local.json", "trial/local.receipt")
    files = {path: app.digest((journal / path).read_bytes()) for path in paths}
    return files


def inspect(root, name, trusted):
    try:
        root = Path(root)
        require(root.is_absolute() and not str(root).startswith(("//", "\\\\")), "Local path")
        stamp, text = _later(root, name)
        stage = root / "sessions" / name / "plan"
        files = _first_files(stage)
        require(first._digest(name, files) == trusted and app.inventory(stage) == stamp
                and _later(root, name) == (stamp, text), "Unconfirmed transition")
        return 0, "Семь файлов совпали с переданным отпечатком первого ответа. Ранний архив и прежняя регистрация здесь не проверяются.\n" + text
    except Exception:
        return 2, "ИМИТАЦИЯ · Связь с первым ответом не подтверждена. Причины скрыты."


def pair(root, name, trusted, archive, prior):
    """Check the early copy and the actual refusal separately. No peer prose."""
    try:
        root, archive = local(root), local(archive)
        require(not root.samefile(archive) and root not in archive.parents
                and archive not in root.parents, "Separate archives required")
        files, early = reply_context.describe(archive, name, trusted)
        status, facts = refusal._read(root, name, prior, facts_only=True)
        require(status == 0, "Missing refusal")
        stage = root / "sessions" / name / "plan"
        require(_first_files(stage) == files, "Unrelated attempts")
        require(reply_context.describe(archive, name, trusted) == (files, early)
                and refusal._read(root, name, prior, facts_only=True) == (status, facts),
                "Changed evidence")
        return 0, "\n".join([early, "После ответов трёх ролей · сверена квитанция отказа.",
                              facts, "Исполнение не проверялось."])
    except Exception:
        return 2, "ИМИТАЦИЯ · Связь ранней копии с отказом не подтверждена. Причины скрыты."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("digest")
    parser.add_argument("--archive", help="early copy for quote or expiry refusal")
    parser.add_argument("--prior", help="independently retained refusal receipt SHA256")
    args = parser.parse_args()
    if args.archive is not None or args.prior is not None:
        code, message = pair(args.root, args.episode, args.digest, args.archive, args.prior)
    else:
        code, message = inspect(args.root, args.episode, args.digest)
    print(message)
    raise SystemExit(code)

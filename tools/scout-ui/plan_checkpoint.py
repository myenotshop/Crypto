"""Check an original, registered synthetic plan before any disclosure.

Keep the plan receipt digest separately at the first verified read. On a
later check supply it as --prior, even if the receipt has gone missing.
A missing receipt never becomes success. Never repair or publish anything.
"""
import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B plan_checkpoint.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from publishing_reply import app, first, local, require
import refusal_history as refusal
import reply_context


def _state(root, name):
    store = app.Episodes(root)
    folder, anchors = store.paths(name)
    for p in (root, store.sessions, store.receipts):
        app._directory(p)
    require(first._names(folder) == {"plan"} and store._claim(name) is None,
            "Not a pre-disclosure copy")
    seals = first._names(anchors)
    require(seals <= {"plan"}, "Other receipts")
    stage = folder / "plan"
    app._directory(stage)
    refusal.ph._layout(stage)
    raw = None
    if seals:
        first._regular(anchors / "plan")
        raw = (anchors / "plan").read_bytes()
    return stage, raw, app.inventory(stage)


def _registration(root, name, files, stage, raw, stamp, prior):
    """Verify only the original stage, never a copy in outcome."""
    journal = stage / "journal"
    for path, digest in files.items():
        require(app.digest((journal / path).read_bytes()) == digest, "Different early evidence")
    return _plan(root, name, stage, raw, stamp, prior)


def _plan(root, name, stage, raw, stamp, prior):
    """Check the plan itself. This makes no claim about the early archive."""
    plan = None
    journal = stage / "journal"
    pin = app.digest((journal / "frozen").read_bytes())
    expected = app.as_bytes([pin, None, stamp, name])
    receipt = app.digest(expected)
    require(prior is None or prior == receipt, "Wrong prior")
    if raw is None:
        require(prior == receipt, "No proof of prior registration")
    else:
        require(raw == expected, "Wrong plan receipt")
        plan = refusal.ph.read_plan(root, name)
        require((plan.pin, plan.stamp) == (pin, stamp), "Plan changed")
        cards = refusal._cards(stage)
        require(all(c["status"] in ("idea", "pass") for c in cards), "Invalid decision")
        for role in app.case.ROLES:
            body = json.loads((journal / "trial" / (role + ".json")).read_bytes())["body"]
            require(body["failure"] is None, "Failed participant")
    return plan, receipt


def _verify(root, archive, name, trusted, prior):
    require(not root.samefile(archive) and root not in archive.parents
            and archive not in root.parents, "Separate copies required")
    files, text = reply_context.describe(archive, name, trusted)
    stage, raw, stamp = _state(root, name)
    plan, receipt = _registration(root, name, files, stage, raw, stamp, prior)
    require(reply_context.describe(archive, name, trusted) == (files, text)
            and _state(root, name) == (stage, raw, stamp), "Unstable copy")
    if raw is None:
        return 2, ("ИМИТАЦИЯ · Квитанции нет. Файлы совпадают с ранее сверенным планом. "
                   "Текущая регистрация не подтверждена. Причины скрыты.")
    # Display only the two independently verified first-role decisions.
    return 0, "\n".join([text,
                         f"Сверены план, экран v{plan.version} и следы вызовов трёх ролей.",
                         "Показан только первый ответ. Исполнение неизвестно.",
                         "SHA256 квитанции " + receipt])


def inspect(root, archive, name, trusted, prior=None):
    try:
        return _verify(local(root), local(archive), name, trusted, prior)
    except Exception:
        return 2, "ИМИТАЦИЯ · Связь плана с первым ответом не подтверждена. Причины скрыты."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("archive")
    parser.add_argument("digest")
    parser.add_argument("--prior")
    args = parser.parse_args()
    code, message = inspect(args.root, args.archive, args.episode, args.digest, args.prior)
    print(message)
    raise SystemExit(code)

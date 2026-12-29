"""Read only a registered synthetic screen version with a retained PLAN.

Original plan directory and receipt required, even after disclosure. Never
infer FIRST, recreate a missing receipt, or consult another copy.
"""
import argparse
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B plan_screen.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import disclosure_compare as traces
import plan_checkpoint as checkpoint
import reply_transition as transition

history, app, require = traces.history, traces.app, traces.require
WARNING = ("Первый ответ отдельно не подтверждён. Мотивы скрыты. "
           "Исполнение неизвестно. Не повторять попытку.")


def _review(root, name, prior, early_files=None):
    require(type(prior) is str and re.fullmatch("[a-f0-9]{64}", prior), "PLAN required")
    flags = traces._trace(root, name)
    read = history._boundary if any(flags) else checkpoint._state
    state = read(root, name)
    stage, raw, stamp = state[-3:]
    require(raw is not None and app.digest(raw) == prior, "Original receipt required")
    plan, _ = checkpoint._plan(root, name, stage, raw, stamp, prior)
    # Compare verified bytes only when an independently checked archive exists.
    linked = early_files is not None and transition._first_files(stage) == early_files
    require(read(root, name) == state and traces._trace(root, name) == flags,
            "Unstable copy")
    return plan.version, linked


def inspect(root, name, prior):
    try:
        version, _ = _review(history.local(root), name, prior)
    except Exception:
        return 2, "ИМИТАЦИЯ · Версия экрана не подтверждена. " + WARNING
    return 0, f"ИМИТАЦИЯ · Только версия экрана v{version} по PLAN. " + WARNING


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("--prior", required=True)
    args = parser.parse_args()
    code, text = inspect(args.root, args.episode, args.prior)
    print(text)
    raise SystemExit(code)

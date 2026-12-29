"""Verify a synthetic registration without an early archive. No replay.

Requires the independently retained run_first and plan_checkpoint digests.
The digest match cannot establish the history of the first call. Never
substitute a later directory for the missing early copy.
"""
import argparse
from dataclasses import dataclass
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B plan_identity.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import disclosure_compare as traces
import disclosure_history as history
import plan_checkpoint as checkpoint
import reply_transition as transition

app, require = history.app, history.require
WARNING = ("Ранний архив не проверялся. Порядок получения ответа неизвестен. "
           "Мотивы скрыты. Исполнение неизвестно. Не повторять попытку.")


@dataclass(frozen=True)
class Identity:
    version: int
    pin: str
    journal: str
    pages: tuple
    stamp: str
    traces: tuple


def _verify(root, name, trusted, prior):
    require(all(type(v) is str and re.fullmatch("[a-f0-9]{64}", v)
                for v in (trusted, prior)), "Two separate anchors required")
    flags = traces._trace(root, name)
    read = history._boundary if any(flags) else checkpoint._state
    state = read(root, name)
    stage, raw, stamp = state[-3:]
    require(raw is not None and app.digest(raw) == prior, "Missing or different receipt")
    files = transition._first_files(stage)
    require(history.first._digest(name, files) == trusted, "Different first packet")
    plan, _ = checkpoint._registration(root, name, files, stage, raw, stamp, prior)
    journal = app.inventory(stage / "journal")
    require(read(root, name) == state and traces._trace(root, name) == flags, "Changed copy")
    return Identity(plan.version, plan.pin, journal, plan.pages, stamp, flags)


def inspect(root, name, trusted, prior):
    try:
        proof = _verify(history.local(root), name, trusted, prior)
    except Exception:
        return 2, "ИМИТАЦИЯ · Регистрация не подтверждена. " + WARNING
    return 0, "\n".join([
        f"ИМИТАЦИЯ · {name} · экран v{proof.version}",
        "Семь файлов и регистрация плана совпали с двумя сохранёнными отпечатками.",
        "Признаки раскрытия по именам · " + traces._label(proof.traces),
        WARNING,
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("digest")
    parser.add_argument("--prior", required=True)
    args = parser.parse_args()
    code, text = inspect(args.root, args.episode, args.digest, args.prior)
    print(text)
    raise SystemExit(code)

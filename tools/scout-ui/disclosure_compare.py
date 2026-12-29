"""Compare the visible attempt traces on TWO independent synthetic copies.

A plan digest identifies the original registration, not the last state. A
match here is only a match of names. It never authorizes a second attempt.
Requires the separate early capture and both independently retained digests.
"""
import argparse
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B disclosure_compare.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import disclosure_history as history
import plan_checkpoint as checkpoint

app, require = history.app, history.require


def _trace(root, name):
    store = app.Episodes(root)
    folder, anchors = store.paths(name)
    for path in (root, store.sessions, store.receipts):
        app._directory(path)
    stages = history.first._names(folder)
    seals = history.first._names(anchors)
    claim = store._claim(name)
    return (app.START in seals, claim is not None, "outcome" in stages,
            "outcome" in seals, app.CONFLICT in seals)


def _check(root, archive, name, trusted, prior):
    traces = _trace(root, name)
    verify = history._verify if any(traces) else checkpoint._verify
    code, _ = verify(root, archive, name, trusted, prior)
    require(code == 0 and _trace(root, name) == traces, "Unbound or unstable")
    return traces


def _label(traces):
    labels = ("started", "папка раскрытия", "папка исхода",
              "имя квитанции исхода", "имя квитанции конфликта")
    return ", ".join(label for flag, label in zip(traces, labels, strict=True) if flag) or "следов нет"


def compare(left, right, archive, name, trusted, prior):
    warning = "Исполнение неизвестно. Не повторять попытку."
    try:
        left, right, archive = map(history.local, (left, right, archive))
        require(not left.samefile(right) and left not in right.parents
                and right not in left.parents, "Separate copies required")
        require(isinstance(prior, str) and prior, "Need the pre-disclosure receipt")
        args = archive, name, trusted, prior
        a = _check(left, *args)
        b = _check(right, *args)
        require(any(a) or any(b), "No disclosure to compare")
        require(_check(left, *args) == a and _check(right, *args) == b, "Copies changed")
    except Exception:
        return 2, "ИМИТАЦИЯ · Сравнение следов раскрытия не подтверждено. " + warning
    verdict = ("Совпали только проверяемые признаки. Содержимое раскрытия не проверялось."
               if a == b else "Следы различаются. Какая копия новее, неизвестно.")
    return (0 if a == b else 3), "\n".join([
        f"ИМИТАЦИЯ · Эпизод {name}. Обе копии совпали с исходной регистрацией.",
        "Копия 1 · " + _label(a), "Копия 2 · " + _label(b), verdict, warning])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("archive")
    parser.add_argument("digest")
    parser.add_argument("--prior", required=True)
    args = parser.parse_args()
    code, message = compare(args.left, args.right, args.archive, args.episode, args.digest, args.prior)
    print(message)
    raise SystemExit(code)

"""Compare two stationary case1 registrations without an early archive.

One external FIRST and a previously verified plan receipt digest for EACH
copy. An old screen can be valid without matching the other registration.
Never combine evidence across copies. No inference about the order of saves.
"""
import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B plan_versions.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import plan_identity as identity

require = identity.require


def _peer_fields(root, name, role):
    """Compare selected fields, never interpret or print the participant text."""
    stage = identity.app.Episodes(root).paths(name)[0] / "plan"
    path = stage / "journal" / "trial" / (role + ".json")
    body = json.loads(path.read_bytes())["body"]
    times = body["began_ns"], body["ended_ns"]
    wording = []
    for card in body["cards"]:
        row = card["row"]
        wording.append((row["symbol"], row.pop("reason")))
    return tuple(map(identity.app.as_bytes, (times, wording, body["cards"])))


def _differences(left, right, name):
    labels = ("время вызова", "текст причины", "другие поля карточек")
    rows = []
    for role in ("A", "B"):
        a, b = (_peer_fields(root, name, role) for root in (left, right))
        fields = [label for label, x, y in zip(labels, a, b, strict=True) if x != y]
        if fields:
            rows.append(f"Роль {role} · различаются поля · " + ", ".join(fields))
    return rows or ["Время вызовов и карточки A и B совпали. Причина расхождения не установлена."]


def compare(left, right, name, trusted, left_prior, right_prior):
    try:
        left, right = map(identity.history.local, (left, right))
        require(not left.samefile(right) and left not in right.parents
                and right not in left.parents, "Separate copies required")

        def pair():
            return (identity._verify(left, name, trusted, left_prior),
                    identity._verify(right, name, trusted, right_prior))

        a, b = pair()
        same = (a.pin, a.journal) == (b.pin, b.journal)
        details = [] if same else _differences(left, right, name)
        require(pair() == (a, b), "Unstable copies")
    except Exception:
        return 2, "ИМИТАЦИЯ · Сопоставление регистраций не подтверждено. " + identity.WARNING

    if not same:
        verdict = "Регистрации расходятся по журналу. Общий план не подтверждён."
    elif a.stamp != b.stamp:
        verdict = "Журнал плана совпал. Квитанции не взаимозаменяемы."
        for fmt, x, y in zip(("HTML", "SVG"), a.pages, b.pages, strict=True):
            details.append(fmt + (" плана совпадает." if x == y else " плана различается."))
        if a.pages == b.pages:
            details.append("В папке экрана различается только receipts.json.")
    else:
        verdict = "Журнал плана, экран и квитанция плана совпали."
    attempts = ("Видимые признаки раскрытия совпали." if a.traces == b.traces
                else "Видимые признаки раскрытия различаются.")
    return (0 if a == b else 3), "\n".join([
        f"ИМИТАЦИЯ · {name} · общий отпечаток семи файлов подтверждён.",
        f"Копия 1 · экран v{a.version} · " + identity.traces._label(a.traces),
        f"Копия 2 · экран v{b.version} · " + identity.traces._label(b.traces),
        verdict, *details, attempts, "Старшинство копий и содержимое раскрытия не проверялись.",
        identity.WARNING,
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("episode", "left", "right", "digest", "left_prior", "right_prior"):
        parser.add_argument(field)
    args = parser.parse_args()
    code, text = compare(args.left, args.right, args.episode, args.digest,
                         args.left_prior, args.right_prior)
    print(text)
    raise SystemExit(code)

"""Two stationary case1 copies. Assess each separately, never pool their files.

Omit --first or --prior only when the corresponding digest is unavailable.
Only a matching pair returns 0. No enrollment, backfill, recovery or replay.
"""
import argparse
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B reply_evidence.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import plan_screen as screen

app, first, require = screen.app, screen.history.first, screen.require
WARNING = ("Порядок получения ответов неизвестен. Мотивы скрыты. "
           "Исполнение неизвестно. Не повторять попытку.")


def _receipt(root, name):
    """Report the directory entry only. Never treat it as a valid receipt."""
    folder, _ = app.Episodes(root).paths(name)
    stage = folder / "plan"
    trial = stage / "journal" / "trial"
    for path in (root, folder.parent, folder, stage, trial.parent, trial):
        app._directory(path)
    if "local.receipt" not in first._names(trial):
        return False
    first._regular(trial / "local.receipt")
    return True


def _side(root, name, digest, label, verify):
    try:
        present = _receipt(root, name)
        entry = "есть файл local.receipt" if present else "нет local.receipt"
        if digest is None:
            return f"{entry} · нет {label}", None
        if type(digest) is not str or not re.fullmatch("[a-f0-9]{64}", digest):
            return f"{entry} · неверный формат {label}", None
        if not present:
            return entry, None
        try:
            result = verify()
        except Exception:
            return f"{entry} · проверка по {label} не пройдена", None
        return f"сверена по {label}", result
    except Exception:
        return "путь или тип файла не подтверждён", None


def _pair(root, early, name, trusted, prior):
    def verify_early():
        files, _ = first._check(early, name, True)
        require(first._digest(name, files) == trusted, "Wrong FIRST")
        return files

    left, files = _side(early, name, trusted, "FIRST", verify_early)
    right, proof = _side(root, name, prior, "PLAN",
                         lambda: screen._review(root, name, prior, files))
    return left, files, right, proof


def inspect(root, archive, name, trusted=None, prior=None):
    try:
        root, early = map(screen.history.local, (root, archive))
        require(not root.samefile(early) and root not in early.parents
                and early not in root.parents, "Separate copies required")
        app.Episodes(root).paths(name)
        args = root, early, name, trusted, prior
        snapshot = _pair(*args)
        require(snapshot == _pair(*args), "Unstable copies")
        left, files, right, proof = snapshot
    except Exception:
        return 2, "ИМИТАЦИЯ · Копии не проверены. " + WARNING
    relation = "Связь не подтверждена."
    code = 2
    if proof is not None:
        version, linked = proof
        right += f" · экран v{version}"
        if linked:
            code, relation = 0, "Семь файлов совпали."
        elif files is not None:
            relation = "Расхождение между копиями."
    return code, "\n".join(["ИМИТАЦИЯ · M1", "Ранняя копия · " + left,
                            "Копия плана · " + right, relation, WARNING])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root")
    parser.add_argument("archive")
    parser.add_argument("--first")
    parser.add_argument("--prior")
    args = parser.parse_args()
    code, text = inspect(args.root, args.archive, args.episode, args.first, args.prior)
    print(text)
    raise SystemExit(code)

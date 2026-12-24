"""Read-only handoff check. Run at repository root against a fetched main.
python3 tools/hq/handoff.py origin/main --live --previous <последний коммит main, который ты разобрал>
0 = no flags in scope, 1 = review needed, 2 = incomplete check.
--previous  личная точка чата для решений, правил и писем. Без неё берётся точка лаборатории,
         но её двигают оба участника, поэтому непрочитанное письмо может остаться позади.
--live   сверить локальную origin/<ветка> с GitHub (единственное обращение к сети, только чтение).
"""
import argparse
from collections import Counter
import json
import re
import subprocess
import sys

LAB = "внешние-материалы/енот-исследования/"
QUEUE = "задачи.md"
RULES = "правила/свод-правил.md"
LINK = r"\[(SCR-\d+)\]\((https://claude\.ai/code/[^)\s]+)\)"
ALERT = re.compile(r"срочно\s+для\s+штаба", re.I)
JOURNAL = "решения.md"
# Документы, без которых следующий чат работает по старым правилам или не видит просьбу.
WATCH = ("AGENTS.md", "ПРОЧТИ-МЕНЯ-ИИ.md", "карта-проекта.md", "правила/", "обсуждения/", "входящие/")
DONE = re.compile(r"(готово|закрыт|заверш|проверен|отмен|этап \d+ проверен)", re.I)
OURS = re.compile(r"github\.com/myenotshop/crypto/(?:tree|blob|commit)/([0-9a-f]{7,40})\b", re.I)


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE).stdout


def read(rev, path):
    return git("show", rev + ":" + path).decode("utf-8-sig")


def cells(text):
    """Строки таблиц Markdown без заголовков и разделителей."""
    rows = [[c.strip() for c in s.strip().strip("|").split("|")] for s in text.splitlines() if s.startswith("|")]
    return [r for r in rows if len(r) > 1 and r[0] not in ("Задача", "Дата") and not set(r[0]) <= set("-: ")]


def title(cell):
    return re.sub(r"\s+", " ", re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cell).replace("*", "")).strip().lower()


def tasks(queue):
    return [r for r in cells(queue) if len(r) > 2 and not re.match(r"\d{4}-\d\d-\d\d", r[0])]


def owner_questions(queue):
    return [s.split("|")[1].strip() for s in queue.splitlines()
            if s.lstrip().startswith("|") and re.search(r"\*\*на решени[ие][^*]*\*\*", s, re.I)]


def is_open(row):
    """Статус - первые жирные слова ячейки, дальше идёт пояснение."""
    bold = re.match(r"\*\*(.+?)\*\*", row[2])
    return not DONE.match(bold[1] if bold else row[2])


def journal(text):
    return [s.strip() for s in text.splitlines() if re.match(r"\|\s*\d{4}-\d\d-\d\d\s*\|", s)]


def before(rev, path):
    """Документ на старой точке. Если его тогда не было, всё в нём новое."""
    return read(rev, path) if git("ls-tree", "--name-only", rev, "--", path) else ""


def compare(old, new):
    """Что появилось и что исчезло. Правка строки видна с обеих сторон."""
    left, right = Counter(old), Counter(new)
    return list((right - left).elements()), list((left - right).elements())


def inspect_docs(queue, decisions, rules):
    flags = []
    header = re.findall(r"^Рабочий чат Светочки — " + LINK, queue, re.M)
    history = re.findall(r"Единственный рабочий чат Светочки — " + LINK, decisions)
    active = None
    dated = [s for s in journal(decisions) if "Единственный рабочий чат Светочки — " in s]
    if dated and max(s[:14] for s in dated) > dated[0][:14]:
        flags.append("Верхнее решение о чате не самое позднее по дате")
        header = []
    if len(header) != 1 or not history or header[0] != history[0]:
        flags.append("Проверить номер и ссылку в шапке и последнем решении")
    else:
        active = header[0][0]
        for line_no, line in enumerate(queue.splitlines(), 1):
            routes = re.findall(r"(?:Рабочий чат |работаем со Светочкой в )" + LINK, line)
            direct = re.findall(r"Координация остаётся в (?:SCR|СКР)[-‑–]\s?(\d+)", line)
            if any(r != header[0] for r in routes) or any(int(r) != int(header[0][0][4:]) for r in direct):
                flags.append(f"Спорная инструкция в списке задач, строка {line_no}")
                active = None
                break
    actual = re.findall(r"^Версия (\d+(?:\.\d+)+)\b", rules, re.M)
    listed = re.findall(r"Свод правил по курсу \(v(\d+(?:\.\d+)+)\)", queue)
    if len(actual) != 1 or listed != actual:
        flags.append(f"Сверить версии свода в очереди {listed} и в документе {actual}")
    pending = owner_questions(queue)
    rows, seen = [r for r in tasks(queue) if is_open(r)], {}
    for r in rows:
        seen.setdefault(title(r[0]), []).append(r[1])
    flags += [f"Повтор названия задачи: {k} ({'; '.join(v)})" for k, v in seen.items() if len(v) > 1]
    active_tasks = [f"{r[0]} · {r[1]}" for r in rows if re.search(r"\*\*в работе", r[2], re.I)]
    return dict(route=active, flags=flags, pending=pending, in_progress=active_tasks)


def fresh(ref):
    """Локальная ветка совпадает с GitHub? Отказ сети означает неполную сверку."""
    remote, _, branch = ref.partition("/")
    if not branch:
        raise ValueError("--live требует ветку вида origin/main")
    try:
        there = git("ls-remote", remote, "refs/heads/" + branch).decode().split()
    except subprocess.CalledProcessError:
        raise ValueError("GitHub недоступен, свежесть не проверена") from None
    if not there:
        raise ValueError(f"В GitHub нет ветки {branch}")
    if there[0] != git("rev-parse", ref).decode().strip():
        raise ValueError(f"Локальная {ref} отстала от GitHub, сначала git fetch {remote} {branch}")


def leftovers():
    """Следы обрыва в этой копии: незаписанные файлы и неотправленные коммиты."""
    files = git("status", "--porcelain", "-z").decode().split("\0")
    found = ["не записано: " + f[3:] for f in files if f[2:3] == " "]
    if git("branch", "-r"):
        found += ["не отправлено: " + s for s in
                  git("log", "HEAD", "--branches", "--not", "--remotes", "--format=%h %s").decode().splitlines()]
    return found


def missing(text):
    """Ссылки на наши коммиты, которых нет в этой копии: результат не подтвердить."""
    ids = sorted(set(OURS.findall(text)))
    if not ids:
        return []
    out = subprocess.run(["git", "cat-file", "--batch-check"], input="\n".join(ids).encode(),
                         check=True, stdout=subprocess.PIPE).stdout.decode().splitlines()
    return [i for i, line in zip(ids, out) if " commit " not in line]


def since_point(base, head, previous_given):
    """Решения, правила и письма между разобранной точкой и head."""
    git("merge-base", "--is-ancestor", base, head)
    added, removed = compare(journal(before(base, JOURNAL)), journal(read(head, JOURNAL)))
    names = git("diff", "--no-renames", "--name-status", "-z", base, head, "--",
                *WATCH, QUEUE, JOURNAL, "отчёты/").decode().split("\0")[:-1]
    # Keep a visible list of queue, journal and report edits. Only substantive
    # changes detected separately in the queue or journal raise a warning.
    documents, review = [], []
    for status, path in zip(names[::2], names[1::2]):
        info = path in (QUEUE, JOURNAL) or path.startswith("отчёты/")
        (review if info else documents).append(dict(status=status, path=path))
    was = before(base, JOURNAL)
    if previous_given and not journal(was):
        raise ValueError("В предыдущем журнале нет датированных решений")
    questions = {title(q) for q in owner_questions(read(head, QUEUE))}
    closed = [q for q in owner_questions(before(base, QUEUE)) if title(q) not in questions]
    kept = {title(r[0]) for r in tasks(read(head, QUEUE))}
    gone = [r[0] for r in tasks(before(base, QUEUE)) if title(r[0]) not in kept and is_open(r)]
    flags = [f"Проверить, чем закрыт вопрос владельцу: {q}" for q in closed]
    if removed:
        flags.insert(0, f"Исчезли или изменились строки решений ({len(removed)})")
    return flags, dict(compared_to=base, decisions_added=added, decisions_removed=removed,
                documents=documents, review=review, tasks_gone=gone)


def is_shallow():
    try:
        return git("rev-parse", "--is-shallow-repository").strip() == b"true"
    except (OSError, subprocess.CalledProcessError):
        return False


def snapshot(ref, previous=None):
    head = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    queue = read(head, QUEUE)
    result = inspect_docs(queue, read(head, JOURNAL), read(head, RULES))
    points = re.findall(r"^\*\*Контрольная точка лаборатории\*\* · \x60([a-f0-9]{40})\x60", queue, re.M)
    if len(points) != 1:
        raise ValueError("Нужна одна контрольная точка лаборатории")
    base = points[0]
    git("merge-base", "--is-ancestor", base, head)
    point = git("rev-parse", "--verify", "--end-of-options", previous + "^{commit}").decode().strip() if previous is not None else base
    flags, news = since_point(point, head, previous is not None)
    result["flags"] += flags
    result.update(news, missing_commits=missing(queue), leftovers=leftovers())
    # A rename must also surface the old path, including moves out of the lab.
    delta = git("diff", "--no-renames", "--name-status", "-z", base, head, "--", LAB)
    parts = delta.split(b"\0")[:-1]
    changes = []
    for i in range(0, len(parts), 2):
        kind, raw = parts[i:i+2]
        path = raw.decode()
        markers = []
        if path.lower().endswith(".md"):
            for when, rev, skip in (("до", base, b"A"), ("после", head, b"D")):
                if kind != skip and ALERT.search(read(rev, path)):
                    markers.append(when)
        changes.append(dict(path=path, status=kind.decode(), marker=markers))
    changes.sort(key=lambda item: (not item["marker"], item["path"]))
    result.update(head=head, checkpoint=base, changes=changes)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", nargs="?", default="origin/main")
    parser.add_argument("--previous", help="последний разобранный этим чатом коммит main")
    parser.add_argument("--live", action="store_true", help="сверить ветку с GitHub")
    args = parser.parse_args()
    try:
        if args.live:
            fresh(args.ref)
        data = snapshot(args.ref, args.previous)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        hint = " Клон неполный, выполните git fetch --unshallow." if is_shallow() else ""
        print(f"Сверка неполная. Проверьте доступность истории и документов. {exc}{hint}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return int(any(data[k] for k in ("flags", "changes", "pending", "decisions_added", "decisions_removed",
                                     "documents", "tasks_gone", "missing_commits", "leftovers")))


if __name__ == "__main__":
    sys.exit(main())

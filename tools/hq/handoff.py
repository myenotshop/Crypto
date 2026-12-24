"""Read-only handoff check. Run at repository root against a fetched main.
python3 tools/hq/handoff.py origin/main [--previous PREVIOUS_GOOD_COMMIT]
0 = no flags in scope, 1 = review needed, 2 = incomplete check.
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


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE).stdout


def read(rev, path):
    return git("show", rev + ":" + path).decode("utf-8-sig")


def verify_history(previous, head, decisions, pending):
    """Compare with a known-good handoff, independently of the lab checkpoint."""
    git("merge-base", "--is-ancestor", previous, head)
    def rows(doc):
        return Counter(line.strip() for line in doc.splitlines()
                       if re.match(r"^\s*\|\s*\d{4}-\d{2}-\d{2}\s*\|", line))
    before = rows(read(previous, "решения.md"))
    if not before:
        raise ValueError("В предыдущем журнале нет датированных решений")
    flags = []
    lost = before - rows(decisions)
    if lost:
        flags.append(f"Исчезли или изменились строки решений ({sum(lost.values())}). Сверить diff")
    for item in sorted(set(owner_questions(read(previous, QUEUE))) - set(pending)):
        flags.append(f"Проверить, чем закрыт вопрос владельцу: {item}")
    return flags


def owner_questions(queue):
    return [s.split("|")[1].strip() for s in queue.splitlines()
            if s.lstrip().startswith("|") and "**на решение**" in s]


def inspect_docs(queue, decisions, rules):
    flags = []
    header = re.findall(r"^Рабочий чат Светочки — " + LINK, queue, re.M)
    history = re.findall(r"Единственный рабочий чат Светочки — " + LINK, decisions)
    active = None
    if len(header) != 1 or not history or header[0] != history[0]:
        flags.append("Проверить номер и ссылку в шапке и последнем решении")
    else:
        active = header[0][0]
        for line_no, line in enumerate(queue.splitlines(), 1):
            routes = re.findall(r"(?:Рабочий чат |работаем со Светочкой в )" + LINK, line)
            direct = re.findall(r"Координация остаётся в (SCR-\d+)", line)
            if any(r != header[0] for r in routes) or any(r != active for r in direct):
                flags.append(f"Спорная инструкция в списке задач, строка {line_no}")
                active = None
                break
    actual = re.findall(r"^Версия (\d+(?:\.\d+)+)\b", rules, re.M)
    listed = re.findall(r"Свод правил по курсу \(v(\d+(?:\.\d+)+)\)", queue)
    if len(actual) != 1 or listed != actual:
        flags.append(f"Сверить версии свода в очереди {listed} и в документе {actual}")
    labels = {}
    for number, line in enumerate(queue.splitlines(), 1):
        cells = line.strip().strip("|").split("|")
        if not line.lstrip().startswith("|") or len(cells) < 3:
            continue
        label = " ".join(cells[0].split()).casefold()
        if not label or label == "задача" or re.fullmatch(r":?-+:?", label):
            continue
        if label in labels:
            flags.append(f"Повтор названия задачи в строках {labels[label]} и {number}")
        else:
            labels[label] = number
    return dict(route=active, flags=flags, pending=owner_questions(queue))


def resolve(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def snapshot(ref, previous=None):
    head = resolve(ref)
    queue = read(head, QUEUE)
    decisions = read(head, "решения.md")
    result = inspect_docs(queue, decisions, read(head, RULES))
    result["compared_to"] = resolve(previous) if previous is not None else None
    if result["compared_to"]:
        result["flags"].extend(verify_history(result["compared_to"], head,
                                              decisions, result["pending"]))
    points = re.findall(r"^\*\*Контрольная точка лаборатории\*\* · \x60([a-f0-9]{40})\x60", queue, re.M)
    if len(points) != 1:
        raise ValueError("Нужна одна контрольная точка лаборатории")
    base = points[0]
    git("merge-base", "--is-ancestor", base, head)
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
    parser.add_argument("--previous", help="Последний проверенный срез очереди и решений")
    args = parser.parse_args()
    try:
        data = snapshot(args.ref, args.previous)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Сверка неполная. Проверьте доступность истории и документов. {exc}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return int(bool(data["flags"] or data["changes"] or data["pending"]))


if __name__ == "__main__":
    sys.exit(main())

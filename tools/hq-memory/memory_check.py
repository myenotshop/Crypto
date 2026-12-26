"""HQ-MEM-01. Read-only check of a local Crypto snapshot. Python 3.9+."""
import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

LAB = "внешние-материалы/енот-исследования/"
FILES = {
    "tasks": "задачи.md", "dec": "решения.md",
    "plan": "проект/генеральный-план-людочки.md",
    "rules": "правила/свод-правил.md", "rev": LAB+"Ревизия.md",
    "reg": LAB+"Реестр.md", "meta": "учебная-база/оригиналы.json",
    "bas": LAB+"находки/SM3-BASE-01.md",
}
CHAT = r"\[(SCR-\d+)\]\((https://claude\.ai/code/[^)]+)\)"

def require(ok, why):
    if not ok:
        raise ValueError(why)

def inspect(d):
    # Nothing from tests, lesson text, attachments or chat exports goes to stdout.
    issues, review = [], []
    for key in FILES:
        require(d.get(key, "").strip(), "Нет документа "+key)
    stages = re.findall(r"^#{2,3}[ \t]+R(\d+)\b", d["rev"], re.M)
    registry = re.search(r"^\*\*R(\d+)\b", d["reg"], re.M)
    require(stages and registry, "Не найден этап ревизии или реестра")
    stage = int(stages[-1])
    if stage != max(map(int, stages)) or stage != int(registry[1]):
        issues.append("Сверить порядок этапов и реестр")
    first = re.search(r"^Рабочий чат Светочки .*?"+CHAT, d["tasks"], re.M)
    approved = re.search(r"Единственный рабочий чат Светочки .*?"+CHAT, d["dec"])
    require(first and approved, "Нужна ручная сверка рабочего чата")
    if first.groups() != approved.groups():
        issues.append("Чат в очереди расходится с решением")
    marker = re.search(r"^Лаборатория при сверке — R(\d+)\b", d["tasks"], re.M)
    if not marker or int(marker[1]) != stage:
        issues.append("Перечитать последний раздел ревизии и обновить ориентир в задачах")
    require("## 7." in d["plan"], "Не найден §7 плана")
    queue = d["plan"].split("## 7.",1)[1].split("\n### ",1)[0]
    if re.search(r"Далее лекции 8, 9, 10\.1, 10\.2",queue) and stage >= 20:
        issues.append("Проверить устаревшее продолжение R17 в §7 плана")
    if "хотя бы часть тела" in d["rules"] and "тела трёх свечей** закрылись" in d["rules"]:
        review.append("BOS/CONF — разделить частичный выход тела и закрытие. Сверить §1.4, R16 и R23")
    for k, digest in (("rules","74cfbc3ab9693923"), ("meta","4df401d0ce2b941d")):
        if not hashlib.sha256(d[k].encode("utf8")).hexdigest().startswith(digest):
            issues.append("Изменён источник "+FILES[k]+" с d9a26ed8. Сверить изменения до обновления эталона")
    lessons = json.loads(d["meta"])
    require(isinstance(lessons, list) and lessons, "Нет перечня уроков")
    groups, seen, links = defaultdict(list), set(), {}
    messages = 0
    for lesson in lessons:
        num = lesson["number"]
        require(num not in seen and lesson["messages"], "Проверь номер или сообщения урока")
        seen.add(num)
        idx = 0
        for msg in lesson["messages"]:
            messages += 1
            for part in msg["parts"]:
                if "text" in part and not any(k in part for k in ("path","sha256","git_blob","id")):
                    continue
                sha = part["sha256"]
                require(re.fullmatch("[0-9a-f]{64}",sha) and part["path"].startswith("img/"), "Метаданные вложения")
                idx += 1
                label = f"{num}#{idx}"
                links[label] = sha
                groups[sha].append(label)
    require(groups, "Метаданных изображений нет")
    repeat = sorted(sorted(v) for v in groups.values() if len(v)>1)
    documented = sorted(sorted(re.findall(r"\[([0-9.]+#\d+)\]",row)) for row in
                        d["bas"].splitlines() if re.match(r"^\| D\d+ \|",row))
    if repeat != documented:
        issues.append("Состав повторов изменился относительно SM3-BASE-01")
    pairs = [line for line in d["reg"].splitlines() if line.startswith("| ") and "[SRT](" in line and "[TXT](" in line]
    require(pairs, "Нет пар расшифровок")
    if len({re.search(r"\[TXT\]\(([^)]+)\)",line)[1] for line in pairs}) != len(pairs):
        issues.append("Повтор TXT в реестре")
    if len({re.search(r"\[SRT\]\(([^)]+)\)",line)[1] for line in pairs}) != len(pairs):
        issues.append("Повтор SRT в реестре")
    # Known baseline, not a ceiling. New materials need a deliberate review.
    if (len(seen),messages,len(links),len(groups),len(pairs)) != (68,219,139,127,13):
        issues.append("Изменился состав курса относительно d9a26ed8. Сверить добавления и потери")
    if all(x in links for x in ("02.4#2","02.5#2")):
        review.append("02.4#2 и 02.5#2 — связанный эпизод по SM3-BASE-01. Не разделять на обучение и экзамен")
    else:
        issues.append("Не найдена известная пара по структуре")
    return dict(stage=stage, chat=first[1], lessons=len(seen), messages=messages,
                attachments=len(links), unique_digests=len(groups), repeats=repeat,
                srt_txt_pairs=len(pairs), check=issues, review=review)

def read(root):
    return {k:(root/p).read_text(encoding="utf-8-sig") for k,p in FILES.items()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path("."))
    args = parser.parse_args()
    try:
        result = inspect(read(args.root))
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        print("Неполная проверка:", type(exc).__name__, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["check"] else 0

if __name__ == "__main__":
    sys.exit(main())

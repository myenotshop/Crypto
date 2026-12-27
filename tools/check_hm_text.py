"""Сверка письменной копии Хомяка. Из корня репозитория: python3 tools/check_hm_text.py"""
import hashlib
import html
import json
from pathlib import Path

ROOT = Path("учебная-база")
DIGEST = "4df401d0ce2b941dfcca9b2fc2ed6f925874eb2e8d842e5370497580a49889c5"


def compare(lesson, md):
    n = lesson["number"]
    header = f"# {lesson['title']}\n\n[До змісту](../README.md)\n\n"
    if not md.startswith(header):
        return [f"{n}: заголовок"]
    blocks = md[len(header):].removesuffix("\n").split("\n\n")
    parts = [p for m in lesson["messages"] for p in m["parts"]]
    errors = []
    slot = image = 0
    for i, p in enumerate(parts):
        if n == "04.2" and i == 3 and p.get("text") == "":
            continue
        item = blocks[slot] if slot < len(blocks) else ""
        slot += 1
        if "path" in p:
            image += 1
            if item != f"![{n} · {image}](../{p['path']})":
                errors.append(f"{n}, блок {slot}: ссылка или порядок рисунков")
            continue
        raw = p["text"].replace("\r\n", "\n").replace("\r", "\n")
        # Только известные редакторские пометки в зафиксированной версии JSON.
        if (n, i) == ("02.1", 0):
            raw = raw[:raw.index("Это отдельный")] + raw[raw.index("Термінологія:\n"):]
        suffix = {("02.3", 4): "\nфиксируй без дописів", ("02.4", 0): "\nбез дописів",
                  ("03.2", 4): "\nбез дописів", ("03.5", 0): "\nпросто фиксируешь",
                  ("03.5", 6): " внимание тут сложная картинка"}.get((n, i), "")
        expected = raw.removesuffix(suffix)
        actual = html.unescape(item[3:-4].replace("<br>", "\n"))
        if not (item.startswith("<p>") and item.endswith("</p>")) or actual != expected:
            j = next((k for k, (a,b) in enumerate(zip(expected, actual)) if a != b),
                     min(len(expected),len(actual)))
            errors.append(f"{n}, блок {slot}, знак {j+1}: {expected[j:j+16]!r} / {actual[j:j+16]!r}")
    if len(blocks) != slot:
        errors.append(f"{n}: ожидалось {slot} блоков, найдено {len(blocks)}")
    return errors


def main():
    raw = (ROOT / "оригиналы.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise SystemExit("Другая версия оригиналов. Проверить изменения и исключения.")
    lessons = {o["number"]: o for o in json.loads(raw)}
    folder = ROOT / "уроки"
    if set(lessons) != {p.stem for p in folder.glob("*.md")}:
        raise SystemExit("Состав уроков отличается от оригиналов.")
    copies = {n: (folder / (n + ".md")).read_text(encoding="utf-8") for n in lessons}
    errors = [e for n, o in lessons.items() for e in compare(o, copies[n])]
    if errors:
        raise SystemExit("\n".join(errors))
    tests = [("03.5", "Внутрішня ліквідність", "Ліквідність"),
             ("02.3", "50-70%", "50-71%"), ("02.3", "50-70%", "50-70"),
             ("02.3", "50-70%", "5,0-70%"), ("03.5", "../img/", "../bad/")]
    for n, old, new in tests:
        if not compare(lessons[n], copies[n].replace(old, new, 1)):
            raise SystemExit(f"Контроль не сработал: {n} {old!r} → {new!r}")
    print(f"{len(lessons)} уроков, текст и порядок ссылок совпали с учётом оговорённых исключений.")
    print(f"Выявлено {len(tests)} из {len(tests)} контрольных искажений. Содержимое PNG и навыки не проверялись.")


if __name__ == "__main__":
    main()

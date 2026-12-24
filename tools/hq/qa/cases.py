"""Контрпримеры для tools/hq/handoff.py. Всё искусственное: временные репозитории, сети нет.
python3 tools/hq/qa/cases.py [путь к handoff.py] [--json]     код 0, если все ожидания выполнены

Ожидание: слова обязаны быть в ответе или в отказе (в скобках - подходит любое), и код выхода.
Группа «тишина»: ложной тревоги быть не должно, код 0.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT = next((a for a in sys.argv[1:] if not a.startswith("--")), Path(__file__).resolve().parents[1] / "handoff.py")
SCRIPT = str(Path(SCRIPT).resolve())
LAB, TALK = "внешние-материалы/енот-исследования/", "обсуждения/"
LINK = "[SCR-005](https://claude.ai/code/current)"
OLD = "[SCR-004](https://claude.ai/code/old)"
ROUTE = "| 2026-12-24 | **Единственный рабочий чат Светочки — %s.** | Стас |"
STOP = "| 2026-12-23 | **Стоп обязателен.** | Стас |"
JOURNAL = ["# Журнал решений", "", "| Дата | Решение | Кто |", "| --- | --- | --- |", ROUTE % LINK, STOP]
TASKS = ["| Свод правил по курсу (v0.15) | Светочка | готово |", "| Сбор данных | Людочка | **в работе** |", "| Радар | Светочка | **ждёт** |"]


# Версии с ключом --previous запускаются с ним: без ключа сравнение решений они и не обещают.
PREVIOUS = "--previous" in subprocess.run([sys.executable, SCRIPT, "--help"], capture_output=True).stdout.decode()


class Repo:
    previous = PREVIOUS

    def __init__(self, root):
        self.root = Path(root)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "QA"); self.git("config", "user.email", "qa@example.invalid")
        self.journal, self.tasks, self.extra = list(JOURNAL), list(TASKS), []
        self.point = "0" * 40
        self.put("AGENTS.md", "правила 1"); self.put("правила/свод-правил.md", "Версия 0.15, 2026")
        self.put(LAB + "а.md", "карточка"); self.put(TALK + "README.md", "порядок")
        self.point = self.first = self.save()   # срез, который разобран
        self.save()

    def git(self, *a):
        return subprocess.run(["git", "-c", "commit.gpgsign=false", *a], cwd=self.root, check=True, capture_output=True).stdout.decode().strip()

    def put(self, path, text):
        p = self.root / path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")

    def save(self):
        self.put("решения.md", "\n".join(self.journal) + "\n")
        self.put("задачи.md", "\n".join(["# Задачи", "", "Рабочий чат Светочки — " + LINK, "", "| Задача | Кто | Статус |", "| --- | --- | --- |", *self.tasks, "",
                                           "## Продолжение работы", "", "**Контрольная точка лаборатории** · `%s` · 24.12" % self.point, "", *self.extra]) + "\n")
        self.git("add", "-A"); self.git("commit", "-qm", "x", "--allow-empty")
        return self.git("rev-parse", "HEAD")

    def run(self, *args, ref="HEAD"):
        if "--previous" not in args and self.previous:
            args = (*args, "--previous", self.first)
        r = subprocess.run([sys.executable, SCRIPT, *args, ref], cwd=self.root, capture_output=True)
        return r.returncode, (r.stdout + r.stderr).decode()


def letter(r):
    r.put(TALK + "2026-12-24-людочка-светочке-новое.md", "Проверь блокировку"); r.save(); return r.run()

def letter_hidden(r):                       # точку лаборатории передвинул другой участник, письмо я ещё не читала
    mine = r.git("rev-parse", "HEAD")
    r.put(TALK + "2026-12-24-людочка-светочке-новое.md", "Проверь блокировку"); r.point = r.save(); r.save()
    code, out = r.run("--previous", mine)
    return code, out if "unrecognized" not in out else ""

def edit(attr, change):
    def f(r):
        change(getattr(r, attr)); r.save(); return r.run()
    return f

def rules(r): r.put("AGENTS.md", "правила 2"); r.save(); return r.run()
def rulebook(r): r.put("правила/свод-правил.md", "Версия 0.15, 2026\nстоп можно не ставить"); r.save(); return r.run()
def rules_ver(r): r.put("правила/свод-правил.md", "Версия 0.16, 2026"); r.save(); return r.run()

def remote(r, live):
    r.git("clone", "-q", "--bare", ".", "../origin.git"); r.git("remote", "add", "origin", "../origin.git"); r.git("fetch", "-q", "origin")
    r.git("clone", "-q", "../origin.git", "../other"); o = r.root.parent / "other"
    if live:
        (o / "AGENTS.md").write_text("правила 2", encoding="utf-8")
        for a in (["add", "-A"], ["-c", "user.name=Q", "-c", "user.email=q@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "y"], ["push", "-q"]):
            subprocess.run(["git", *a], cwd=o, check=True, capture_output=True)

def stale(r):                               # в GitHub уже новая версия, локальная origin/main старая
    remote(r, True); code, out = r.run("--live", ref="origin/main")
    return code, out if "unrecognized" not in out else ""

def gone_remote(r):
    remote(r, False); r.git("remote", "set-url", "origin", "../нет.git"); code, out = r.run("--live", ref="origin/main")
    return code, out if "unrecognized" not in out else ""

def dirty(r): r.put("черновик.py", "незаконченное"); return r.run()

def unpushed(r):
    remote(r, False); r.git("checkout", "-q", "-b", "claude/work"); r.put("код.py", "готово, но не отправлено"); r.git("add", "-A"); r.git("commit", "-qm", "несохранённый результат")
    return r.run(ref="origin/main")

def lost_result(r): r.extra.append("Итог: [код](https://github.com/myenotshop/Crypto/tree/%s/tools)" % ("a" * 40)); r.save(); return r.run()
def foreign_link(r): r.extra.append("Чужой код: [x](https://github.com/other/project/tree/%s)" % ("a" * 40)); r.save(); return r.run()
def good_result(r): r.extra.append("Итог: [код](https://github.com/myenotshop/Crypto/tree/%s/tools)" % r.point); r.save(); return r.run()

def shallow(r):
    r.previous = False; r.point = r.git("rev-parse", "HEAD~1"); r.save(); r.save()
    subprocess.run(["git", "clone", "-q", "--depth", "1", "file://" + str(r.root), str(r.root.parent / "sh")], check=True, capture_output=True)
    r.root = r.root.parent / "sh"; return r.run()

def no_table(r):
    r.save(); p = r.root / "задачи.md"
    p.write_text("\n".join(x for x in p.read_text(encoding="utf-8").splitlines() if not x.startswith("|") or "Свод" in x), encoding="utf-8")
    r.git("commit", "-qam", "обрезано"); return r.run()

def no_journal_then(r):
    p = r.root / "решения.md"; text = p.read_text(encoding="utf-8"); p.unlink(); r.git("add", "-A"); r.git("commit", "-qm", "без журнала")
    r.previous = False; r.point = r.git("rev-parse", "HEAD"); p.write_text(text, encoding="utf-8"); r.save(); return r.run()

def question_closed(r):
    r.tasks.append("| Возврат | Стас | **на решение** |"); r.point = r.first = r.save(); r.tasks[-1] = "| Возврат | Стас | готово |"; r.save(); return r.run()

def closed_done(r): r.tasks[0:0] = ["| Старая задача | Светочка | готово |"]; r.point = r.first = r.save(); r.tasks.pop(0); r.save(); return r.run()
def alert(r): r.put(LAB + "б.md", "## Срочно для штаба\nриск"); r.save(); return r.run()
def alert_noise(r): r.put("отчёты/х.md", "Срочно для штаба"); r.save(); return r.run()

CASES = [
    # группа, номер, что случилось, действие, что обязано быть видно, код
    ("пропущенное решение", "Р1", "после точки принято новое решение", edit("journal", lambda j: j.insert(4, "| 2026-12-24 | **Биржу меняем.** | Стас |")), ["Биржу меняем"], 1),
    ("пропущенное решение", "Р2", "старое решение переписали", edit("journal", lambda j: j.__setitem__(5, "| 2026-12-23 | **Стоп по желанию.** | Стас |")), [("Стоп обязателен", "строки решений (1)")], 1),
    ("пропущенное решение", "Р3", "вопрос записан как «на решение Стаса»", edit("tasks", lambda t: t.append("| Возврат | Стас | **на решение Стаса** |")), ["Возврат"], 1),
    ("пропущенное решение", "Р4", "вопрос с большой буквы", edit("tasks", lambda t: t.append("| Возврат | Стас | **На решение** |")), ["Возврат"], 1),
    ("пропущенное решение", "Р5", "новое решение о чате дописали вниз", edit("journal", lambda j: j.append((ROUTE % "[SCR-006](https://claude.ai/code/next)").replace("12-24", "12-25"))), ['"route": null'], 1),
    ("пропущенное решение", "Р6", "вопрос владельцу молча стал «готово»", question_closed, ["Возврат"], 1),
    ("устаревшие правила", "У1", "изменили AGENTS.md", rules, ["AGENTS.md"], 1),
    ("устаревшие правила", "У2", "изменили свод, номер версии прежний", rulebook, ["свод-правил.md"], 1),
    ("устаревшие правила", "У3", "номер свода разошёлся с очередью", rules_ver, ["0.16"], 1),
    ("устаревшие правила", "У4", "локальная копия main отстала от GitHub", stale, ["отстала"], 2),
    ("устаревшие правила", "У5", "GitHub недоступен, свежесть проверить нельзя", gone_remote, ["GitHub"], 2),
    ("повтор задачи", "П1", "одна задача двумя строками", edit("tasks", lambda t: t.append("| Радар | Людочка | **в работе** |")), [("Радар", "Повтор названия")], 1),
    ("повтор задачи", "П2", "то же через ссылку и регистр", edit("tasks", lambda t: t.append("| [радар](отчёты/р.md) | Людочка | **в работе** |")), [("радар", "Повтор названия")], 1),
    ("повтор задачи", "П3", "задача уже в работе, видно исполнителя", lambda r: r.run(), ["Сбор данных", "Людочка"], 0),
    ("неполный журнал", "Ж1", "решение исчезло", edit("journal", lambda j: j.pop()), [("Стоп обязателен", "строки решений (1)")], 1),
    ("неполный журнал", "Ж2", "таблица задач обрезана", no_table, ["Радар"], 1),
    ("неполный журнал", "Ж3", "ссылка на результат ведёт в никуда", lost_result, ["aaaaaaaaaa"], 1),
    ("неполный журнал", "Ж4", "неполный клон без контрольной точки", shallow, ["неполн"], 2),
    ("неполный журнал", "Ж5", "новое письмо адресату", letter, ["людочка-светочке-новое"], 1),
    ("неполный журнал", "Ж6", "точку сдвинул другой, письмо не прочитано", letter_hidden, ["людочка-светочке-новое"], 1),
    ("обрыв", "О1", "остались незаписанные файлы", dirty, ["черновик.py"], 1),
    ("обрыв", "О2", "готовый коммит не отправлен", unpushed, ["несохранённый результат"], 1),
    ("обрыв", "О3", "«в работе», а в пояснении есть слово «готово»", edit("tasks", lambda t: t.append("| Стенд | Людочка | **в работе** · код готов, проверен |")), ["Стенд"], 0),
    ("неполный журнал", "Ж7", "на старой точке журнала ещё не было", no_journal_then, ["Стоп обязателен"], 1),
    ("чужой чат", "Ч1", "«Координация остаётся в СКР‑4» кириллицей", edit("extra", lambda e: e.append("Координация остаётся в СКР‑4.")), ['"route": null'], 1),
    ("лаборатория", "Л1", "новая срочная карточка", alert, ["б.md", "после"], 1),
    # ложные тревоги
    ("тишина", "Т1", "ничего не изменилось", lambda r: r.run(), [], 0),
    ("тишина", "Т2", "ссылка на существующий результат", good_result, [], 0),
    ("тишина", "Т3", "ссылка на чужой проект", foreign_link, [], 0),
    ("тишина", "Т4", "готовую задачу убрали из очереди", closed_done, [], 0),
    ("тишина", "Т5", "«срочно» в отчёте, не в лаборатории", alert_noise, [], 0),
    ("тишина", "Т6", "архивная ссылка на старый чат", edit("extra", lambda e: e.append("Архив: " + OLD)), [], 0),
]


def main():
    rows = []
    for group, key, what, act, see, code in CASES:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "repo").mkdir(); r = Repo(Path(d) / "repo"); got, out = act(r)
        missed = [w for w in see if not any(v.lower() in out.lower() for v in ((w,) if isinstance(w, str) else w))]
        rows.append(dict(id=key, group=group, what=what, ok=not missed and got == code, code=got, want=code, missed=missed))
    if "--json" in sys.argv:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"{'верно ' if r['ok'] else 'ПРОПУСК'} {r['id']} {r['group']}: {r['what']} | код {r['code']}" + ("" if r["ok"] else f", надо {r['want']}; не видно: {r['missed']}"))
        print(f"\nверно {sum(r['ok'] for r in rows)} из {len(rows)}")
    return int(not all(r["ok"] for r in rows))


if __name__ == "__main__":
    sys.exit(main())

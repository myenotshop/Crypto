"""Настоящая история main, без искусственных сбоев: что увидел бы следующий чат,
разобравший предыдущий коммит. Из корня полного клона:
python3 tools/hq/qa/replay.py [путь к handoff.py] [последний коммит]
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

script = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[1] / "handoff.py")
last = sys.argv[2] if len(sys.argv) > 2 else "origin/main"
FILES = ("AGENTS.md", "ПРОЧТИ-МЕНЯ-ИИ.md", "карта-проекта.md", "решения.md")
DIRS = ("правила/", "обсуждения/", "входящие/")


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


PREVIOUS = "--previous" in run(sys.executable, script, "--help").stdout


def one(pair):
    a, b = pair
    names = [n for n in run("git", "diff", "--no-renames", "--name-only", "-z", a, b).stdout.split("\0")
             if n in FILES or n.startswith(DIRS)]
    r = run(sys.executable, script, *(["--previous", a] if PREVIOUS else []), b)
    data = json.loads(r.stdout) if r.stdout else {}
    journal = data.get("decisions_added") or data.get("decisions_removed") or any("строки решений" in f for f in data.get("flags", []))
    return dict(commit=b, code=r.returncode, important=names, missed=[n for n in names if n not in r.stdout and not (n == "решения.md" and journal)])


commits = run("git", "rev-list", "--first-parent", "--reverse", last).stdout.split()
commits = [c for c in commits if "**Контрольная точка лаборатории**" in run("git", "show", c + ":задачи.md").stdout]
with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(one, zip(commits, commits[1:])))
hit = [r for r in rows if r["important"]]
print(json.dumps(dict(last=commits[-1], commits=len(rows), with_important=len(hit), files=sum(len(r["important"]) for r in rows),
                      missed=sum(len(r["missed"]) for r in rows), rows=hit), ensure_ascii=False, indent=1))

"""EnotFlow · send 18 numeric or null health fields to myenotshop/Crypto.
Windows installation: py -3 -I EnotHealth3.py --install
The existing health.json is read locally. Never read SSH keys or database files.
Requires Git for Windows with existing private repository access.
"""
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time

VERSION = 1
MAX_AGE = 35 * 60          # watch.py работает раз в 15 минут: два запуска и запас
CLOCK_SKEW = 120           # допустимая разница часов
LIMIT = 64 * 1024
MIB = 1024 ** 2
NO_DATA = 10 ** 9          # check.py для пустой серии считает возраст от 1970 года
# Те же границы, что в tools/enot-flow/check.py
TRADE, OI, FREE_MIB, BACKUP = 180, 100, 7 * 1024, 93600

SUMMARY = ("version", "checked_at", "exported_at", "ok", "stale", "unknown", "trade_series", "trade_late", "trade_age_max_s",
           "oi_series", "oi_late", "oi_age_max_s", "oi_errors", "gaps", "gap_ids", "free_mib", "db_mib", "backup_age_s")
REQUIRED = ("version", "checked_at", "exported_at", "ok", "stale", "unknown")


class Refused(Exception):
    """Текст всегда постоянный: содержимое файла и пути в сообщения не попадают."""


def number(x, top=2 ** 53):
    return x if type(x) is int and 0 <= x <= top else None


def load(path):
    try:
        with open(path, "rb") as f:
            a = os.fstat(f.fileno())
            raw = f.read(LIMIT + 1)
            b = os.fstat(f.fileno())
    except OSError:
        raise Refused("файл недоступен") from None
    if len(raw) > LIMIT:
        raise Refused("файл слишком большой")
    if (a.st_mtime_ns, a.st_size) != (b.st_mtime_ns, b.st_size) or len(raw) != b.st_size:
        raise Refused("файл меняется во время чтения")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise Refused("файл не разобран") from None
    if type(data) is not dict:
        raise Refused("файл не разобран")
    return data, int(a.st_mtime)


def series(values, size, limit):
    """Число серий с данными, число опоздавших и пустых, наибольший возраст. Неверный список неизвестен целиком."""
    if type(values) is not list or len(values) != size or any(number(v) is None for v in values):
        return None, None, None
    live = [v for v in values if v < NO_DATA]
    return len(live), sum(v >= limit for v in values), max(live, default=None)


def judge(s, now):
    """Пересчитать выводы из чисел. Готовому ok в файле не верим."""
    s["stale"] = int(not -CLOCK_SKEW <= now - s["checked_at"] <= MAX_AGE)
    s["unknown"] = sum(s[k] is None for k in SUMMARY if k not in REQUIRED)
    s["ok"] = int(not s["stale"] and not s["unknown"] and s["trade_series"] == 12 and not s["trade_late"] and s["oi_series"] == 6
                  and not s["oi_late"] and not s["oi_errors"] and not s["gaps"] and not s["gap_ids"] and s["free_mib"] > FREE_MIB and s["backup_age_s"] < BACKUP)
    return s


def build(data, checked_at, now):
    if checked_at - now > CLOCK_SKEW:
        raise Refused("время файла в будущем")
    s = dict.fromkeys(SUMMARY)
    s.update(version=VERSION, checked_at=checked_at, exported_at=now)
    s["trade_series"], s["trade_late"], s["trade_age_max_s"] = series(data.get("trade_age_s"), 12, TRADE)
    s["oi_series"], s["oi_late"], s["oi_age_max_s"] = series(data.get("oi_age_s"), 6, OI)
    s["oi_errors"] = number(data.get("oi_errors"), 6)
    gaps = data.get("gaps")
    if type(gaps) is list and len(gaps) == 2 and None not in map(number, gaps):
        s["gaps"], s["gap_ids"] = gaps
    for name, source in (("free_mib", "free_bytes"), ("db_mib", "db_bytes")):
        value = number(data.get(source))
        s[name] = None if value is None else value // MIB
    s["backup_age_s"] = number(data.get("backup_age_s"))
    return judge(s, now)


def accept(data, now):
    """Чужая или испорченная сводка не принимается: набор полей точный, значения только целые."""
    if set(data) != set(SUMMARY) or data["version"] != VERSION:
        raise Refused("состав полей не совпадает")
    if any(number(v) is None and not (v is None and k not in REQUIRED) for k, v in data.items()):
        raise Refused("недопустимое значение")
    if data["checked_at"] - now > CLOCK_SKEW or data["exported_at"] - now > CLOCK_SKEW:
        raise Refused("время в будущем")
    return judge(dict(data), now)



"""Send only aggregate numbers from the existing local EnotFlow check.
No access to SSH, remote commands, exchange credentials or raw trading data.
"""
import subprocess
import shutil
import sys
import tempfile
import json
import time
import os
from pathlib import Path


REMOTE = "https://github.com/myenotshop/Crypto.git"
REF = "refs/heads/enot-health-feed"
FILE = "summary.json"
TASK = "Enot-Health-Publish"
HOME = Path.home() / "EnotFlow"
TARGET = HOME / "EnotHealth3.py"


def publish(source, remote=REMOTE):
    data, checked = load(source)
    now = int(time.time())
    summary = accept(build(data, checked, now), now)
    payload = (json.dumps(summary, sort_keys=True) + "\n").encode("ascii")
    if summary["trade_series"] is None and summary["oi_series"] is None:
        raise Refused("No recognized data")
    with tempfile.TemporaryDirectory() as tmp:
        env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
        def git(*args, raw=None, optional=False):
            r = subprocess.run(["git", "-c", "core.hooksPath=" + str(Path(tmp)/"no-hooks"),
                                "-c", "user.name=Enot Monitor", "-c", "user.email=monitor@example.invalid",
                                "-c", "commit.gpgsign=false", *args], input=raw if raw is not None else b"",
                               cwd=tmp, env=env, capture_output=True, timeout=75, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            if r.returncode and not (optional and r.returncode==2):
                raise Refused("Git failed. Check Git for Windows and existing GitHub sign-in.")
            return r.stdout.strip()
        git("init", "--bare", "-q")
        exists = git("ls-remote", "--exit-code", "--heads", remote, REF, optional=True)
        parents = []
        if exists:
            git("fetch", "--no-tags", "--depth=1", remote, REF)
            parent = git("rev-parse", "FETCH_HEAD").decode("ascii")
            if git("ls-tree","--name-only",parent) != FILE.encode():
                raise Refused("Unexpected feed branch")
            old = accept(json.loads(git("show", parent+":"+FILE)), now)
            if old["checked_at"] >= checked:
                return "No newer check. No change."
            parents = ["-p", parent]
        blob = git("hash-object", "-w", "--stdin", raw=payload)
        tree = git("mktree", raw=b"100644 blob "+blob+b"\tsummary.json\n")
        commit = git("commit-tree",tree.decode(),*parents,"-m","EnotFlow health "+str(checked))
        git("push", remote, commit.decode()+":"+REF)
        if git("ls-remote","--exit-code","--heads",remote,REF).split()[0]!=commit:
            raise Refused("Check publication in GitHub")
        return "Published. Monitor status: " + ("OK" if summary["ok"] else "REVIEW")


def install():
    if os.name != "nt" or not (HOME/"watch.py").is_file():
        raise Refused("Run on the Windows laptop with EnotFlow installed")
    if not shutil.which("git"):
        raise Refused("Git for Windows not found")
    if not (HOME/"health.json").exists():
        raise Refused("Wait for Enot-Flow-Watch to create health.json")
    code=Path(__file__).read_bytes()
    if TARGET.exists() and TARGET.read_bytes()!=code:
        raise Refused("Different installed version. No overwrite.")
    print(publish(HOME/"health.json"))
    if not TARGET.exists():
        with TARGET.open("xb") as f:
            f.write(code)
    python = Path(sys.executable).with_name("pythonw.exe")
    if not python.exists():
        python=Path(sys.executable)
    action=subprocess.list2cmdline([str(python),"-I",str(TARGET),"--once"])
    scheduler=str(Path(os.environ["SystemRoot"])/"System32"/"schtasks.exe")
    if subprocess.run([scheduler,"/Query","/TN",TASK],capture_output=True).returncode==0:
        raise Refused("Task already exists. Not replaced.")
    subprocess.run([scheduler,"/Create","/TN",TASK,"/SC","MINUTE","/MO","15","/TR",action,
                    "/IT","/RL","LIMITED"],stdin=subprocess.DEVNULL,check=True)
    print("Installed Enot-Health-Publish. Every 15 minutes while signed in.")


def dispatch():
    try:
        if sys.argv[1:]==["--once"]:
            print(publish(HOME/"health.json"))
        elif sys.argv[1:] in ([], ["--install"]):
            install()
        else:
            return 2
    except (OSError, ValueError, Refused, subprocess.SubprocessError, RecursionError) as exc:
        print(str(exc) if isinstance(exc,Refused) else "Check Windows Task Scheduler and Git.",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    status = dispatch()
    if not sys.argv[1:] and sys.stdin and sys.stdin.isatty():
        input("Press Enter to close...")
    raise SystemExit(status)

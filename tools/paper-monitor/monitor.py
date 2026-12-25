"""Локальный приём обезличенной сводки enot-paper. Только чтение сервера, только стандартная библиотека.

  python -I monitor.py --poll ПАПКА    один опрос через SSH владельца (на живом сервере не испытан)
  python -I monitor.py --view ПАПКА    оценить сохранённое на сейчас, без связи с сервером

Для испытаний и будущей установки: poll(папка, transport). transport(payload, timeout) возвращает bytes либо
бросает ConnectionError (связи нет), TimeoutError, RemoteError (удалённая команда упала). Остальное: LOCAL_ERROR.

Код 0: подтверждено. 1: тревога. 2: принять или записать нельзя. 3: подтверждения пока нет. 4: другой опрос ещё идёт.
В ПАПКЕ только state.json (сводка, база и числа опроса одной атомарной записью) и пустой poll.lock.
Ответ сервера живёт в памяти. Тикеры, цены и решение среза отсекаются ещё на сервере.
Рядом нужны ../paper-health/health.py, ../paper-vps/remote.py и window.py, либо PAPER_TOOLS с путём к tools.
"""
import ast
import contextlib
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import time
import types

VERSION = 1
DEADLINE = 60       # весь обмен; на сервере своя граница 40 с
SKEW = 30           # разрыв часов и таймера за один опрос больше этого: ноутбук спал или часы перевели
REPEAT = 2          # с какого подряд сбоя связи поднимать тревогу, как в watch.py
CAUSES = ("", "NO_LINK", "TIMEOUT", "INTERRUPTED", "REMOTE_ERROR", "BAD_ANSWER", "LOCAL_ERROR")
SOFT = 3            # причины 1..3 бывают из-за сна и сети ноутбука
BITS = ("carried", "returned", "clock_back")
POLL = ("cause", "failures", "answered_at", "blind_from", "blind_to") + BITS

# SHA-256 исполняемых частей из 24ee2d6 с исправлением отсутствующих часов. Новая версия не пойдёт на сервер, пока её здесь не подтвердят.
PINS = {
    "paper-health/health.py": (None, "c988258a6c1f57b752caf200e8fda7b991ee0cbd8ace2f59e5dc660b803165f0"),
    "paper-vps/remote.py": (("TIMER", "JOB", "FLOW", "run", "active", "info"), "ce8be0fd47739e025be7a7f6db6a7103a17daaf6e793c2502b38ac32e7d5e22d"),
    "paper-vps/window.py": (("locate",), "d49e851f83a9d62d0b0fa7edee5c3c82276ae00bb86987c6351e58cc353785e0"),
}

# Уходит на сервер после run(), active() и info(). go(), install() и BUNDLE не отправляются.
TAIL = """
def late(*_):
    raise TimeoutError()
def brief():
    i=info()
    x=i['latest']
    if x is not None:
        t,seen,what=x['last']
        what=what if what in ('partial','stale') else 'skip' if what in ('plan','hold','skip') else None
        x=dict(last=[t,seen,what],checked=x['checked'],total=x['total'],
               counts={k:x['counts'][k] for k in ('planned','entered','closed','gap') if k in x['counts']})
        x['counts'].pop('planned',None)
        x['counts'].pop('entered',None)
    return dict(timer=i['timer'],enabled=i['enabled'],flow=i['flow'],result=i['result'],now=i['now'],latest=x)
signal.signal(signal.SIGALRM,late)
signal.alarm(40)
try:
    reply=dict(info=brief())
except Exception:
    reply=dict(error=1)
signal.alarm(0)
print(json.dumps(dict(reply,nonce=NONCE)))
"""


class Refused(Exception):
    """Текст всегда постоянный: ответ сервера, адрес и пути в сообщения не попадают."""


class RemoteError(Exception):
    pass


class Busy(Exception):
    pass


def source(name):
    """Закреплённый текст файла или только названных в PINS определений."""
    names, pin = PINS[name]
    root = Path(os.environ.get("PAPER_TOOLS") or Path(__file__).resolve().parent.parent)
    try:
        text = (root / name).read_text("utf-8")
        if names:
            found = {}
            for node in ast.parse(text).body:
                key = getattr(node, "name", None) or (node.targets[0].id if isinstance(node, ast.Assign)
                                                      and isinstance(node.targets[0], ast.Name) else None)
                found[key] = ast.get_source_segment(text, node)
            text = "\n".join(found[n] for n in names) + "\n"
    except (OSError, ValueError, SyntaxError, KeyError):
        raise Refused("нет нужного файла проекта") from None
    if hashlib.sha256(text.encode()).hexdigest() != pin:
        raise Refused("версия файла проекта не подтверждена")
    return text


def load_health():
    module = types.ModuleType("health")
    exec(compile(source("paper-health/health.py"), "health.py", "exec"), module.__dict__)
    return module


health = None       # загружается в main() или вызывающей стороной через use()


def use():
    global health
    health = health or load_health()
    return health


def payload(nonce):
    return ("import json, signal, subprocess, time\nNONCE=" + repr(nonce) + "\n"
            + source("paper-vps/remote.py") + TAIL).encode()


def ssh(data, timeout, run=subprocess.run):
    """Тот же закреплённый вход, что у окна Enot24. stderr не сохраняется: в нём адрес сервера."""
    space = dict(os=os, Path=Path, ipaddress=__import__("ipaddress"))
    exec(compile(source("paper-vps/window.py"), "window.py", "exec"), space)
    root, cmd = space["locate"]()
    try:
        done = run(cmd, cwd=root, input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise TimeoutError from None
    if done.returncode == 255:
        raise ConnectionError
    if done.returncode:
        raise RemoteError
    return done.stdout


def ask(transport, clock, timer):
    """Один обмен: номер причины и ответ. Опоздавший, чужой и повторно выданный ответ не принимаются."""
    nonce = secrets.token_hex(16)
    wall, mono = clock(), timer()
    try:
        raw, cause = transport(payload(nonce), DEADLINE), 0
    except Refused:
        raise
    except TimeoutError:
        raw, cause = None, 2
    except ConnectionError:
        raw, cause = None, 1
    except RemoteError:
        raw, cause = None, 4
    except Exception:
        raw, cause = None, 6
    took = timer() - mono
    if cause in (0, 1, 2) and (abs(clock() - wall - took) > SKEW or took > DEADLINE + SKEW):
        return 3, None
    if cause:
        return cause, None
    try:
        if type(raw) is not bytes or len(raw) > health.LIMIT:
            return 5, None
        reply = json.loads(raw)
        if type(reply) is not dict or reply.get("nonce") != nonce:
            return 5, None
    except (ValueError, RecursionError):
        return 5, None
    if "error" in reply:
        return 4, None
    info = reply.get("info")
    # Без часов сервера health.build() падает на повторе той же минуты, а свежесть всё равно не доказать
    return (0, info) if type(info) is dict and "error" not in info and health.number(info.get("now")) else (5, None)


def accept(state):
    """Состояние с диска: точный состав, только числа и null. Готовые выводы пересчитываются."""
    if type(state) is not dict or set(state) != {"version", "poll", "base", "summary"} or state["version"] != VERSION:
        raise Refused("состав состояния не совпадает")
    p = state["poll"]
    if type(p) is not dict or set(p) != set(POLL) or any(
            v is not None and health.number(v, 1 if k in BITS else 2 ** 53) is None for k, v in p.items()):
        raise Refused("недопустимое значение")
    try:
        s = health.accept(state["summary"])
        base = None if state["base"] is None else health.accept(state["base"])
    except (health.Refused, TypeError):
        raise Refused("сводка не принята") from None
    if (None in [p[k] for k in ("cause", "failures") + BITS] or p["cause"] >= len(CAUSES)
            or bool(p["cause"]) != bool(p["failures"]) or bool(p["cause"]) == bool(s["answer"])
            or not p["cause"] and p["answered_at"] != s["received_at"]
            or (p["blind_from"] is None) != (p["blind_to"] is None)
            or base is not None and any(base[k] is None for k in health.COUNTS)):
        raise Refused("поля противоречат друг другу")
    return dict(version=VERSION, poll=dict(p), base=base, summary=s)


def verdict(state):
    """Коды тревоги и отдельно то, что ещё не подтверждено."""
    p = state["poll"]
    extra = ["LOCAL_CLOCK_BACK"] if p["clock_back"] else []
    if not p["cause"]:
        bad, wait = health.reasons(state["summary"])
        return bad, wait + (["RETURNED"] if p["returned"] else []) + extra
    code = [CAUSES[p["cause"]]]
    before = ["ALARM_BEFORE"] if p["carried"] else []
    if p["cause"] > SOFT or p["failures"] >= REPEAT:
        return code + before, extra
    return before, code + extra


def step(old, cause, info, now):
    """Новое состояние из прежнего и одного обмена. Без диска, сети и часов."""
    base = old and old["base"]
    # Нет ответа: None. Удалённая сторона ответила непригодно: error. Базу оба случая не сдвигают.
    s = health.build(info if not cause else {"error": 1} if cause in (4, 5) else None, base, now)
    p = dict.fromkeys(POLL, 0)
    p.update(cause=cause, answered_at=None, blind_from=None, blind_to=None)
    pause = 0
    if old:
        was = old["poll"]
        p.update({k: was[k] for k in ("answered_at", "blind_from", "blind_to")})
        pause = now - old["summary"]["received_at"]
        p["clock_back"] = int(pause < 0)
    if cause:
        # Сбой до сна и сбой после возвращения не считаются подряд
        p["failures"] = old["poll"]["failures"] + 1 if old and 0 <= pause <= health.SILENT else 1
        p["carried"] = int(bool(old and verdict(old)[0]))
    else:
        if p["answered_at"] is not None and now - p["answered_at"] > health.SILENT:
            p.update(returned=1, blind_from=p["answered_at"], blind_to=now)
        p["answered_at"] = now
    return accept(dict(version=VERSION, poll=p, base=health.keep(base, s), summary=s))


def read(folder):
    try:
        state = health.load(Path(folder) / "state.json")
    except health.Refused:
        raise Refused("состояние не читается") from None
    return None if state is None else accept(state)


def save(folder, state, sleep):
    for retry in range(4):
        try:
            return health.write(Path(folder) / "state.json", state)
        except OSError:                 # в Windows замене мешает читатель с открытым файлом
            if retry == 3:
                raise Refused("состояние не удалось записать") from None
            sleep(0.2)


@contextlib.contextmanager
def single(folder):
    """Один опрос на папку. Замок SQLite одинаков в Windows и Linux и снимается вместе с процессом."""
    lock = None
    try:
        try:
            lock = sqlite3.connect(Path(folder) / "poll.lock", timeout=0, isolation_level=None)
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.Error as e:
            if "locked" in str(e):
                raise Busy from None
            raise Refused("папка недоступна") from None
        yield
    finally:
        if lock:
            lock.close()


def report(state, now):
    s, p = state["summary"], state["poll"]
    age = now - s["received_at"]
    if age < -health.CLOCK:
        raise Refused("время в будущем")
    bad, wait = verdict(state)
    if age > health.SILENT:
        bad = ["SILENT"] + bad
    return dict(ok=int(not bad and not wait), alarm=int(bool(bad)), codes=bad + wait, age_s=age,
                failures=p["failures"], answered_at=p["answered_at"], blind_from=p["blind_from"], blind_to=p["blind_to"])


def poll(folder, transport, clock=time.time, timer=time.monotonic, sleep=time.sleep):
    use()
    with single(folder):
        for left in Path(folder).glob(".enot-*"):       # остаток оборванной записи, писатель сейчас только один
            with contextlib.suppress(OSError):
                left.unlink()
        old = read(folder)              # испорченное состояние останавливает опрос до обращения к серверу
        cause, info = ask(transport, clock, timer)
        now = int(clock())
        state = step(old, cause, info, now)
        save(folder, state, sleep)
        return report(state, now)


def view(folder, now):
    """Для читателя. Молчание означает «неизвестно», а не «симулятор остановлен»."""
    use()
    state = read(folder)
    if state is None:
        return dict(ok=0, alarm=1, codes=["SILENT"], age_s=None, failures=0, answered_at=None, blind_from=None, blind_to=None)
    return report(state, now)


def main(args, transport=ssh, clock=time.time):
    try:
        if len(args) != 2 or args[0] not in ("--poll", "--view"):
            raise Refused("неверные аргументы, см. начало файла")
        out = poll(args[1], transport, clock) if args[0] == "--poll" else view(args[1], int(clock()))
    except Busy:
        print(json.dumps(dict(codes=["BUSY"])))
        return 4
    except Refused as e:
        print("Сводки нет:", e, file=sys.stderr)
        return 2
    except Exception:
        print("Сводки нет: внутренняя ошибка", file=sys.stderr)       # без traceback: в нём могут быть данные
        return 2
    print(json.dumps(out))
    return 1 if out["alarm"] else 0 if out["ok"] else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

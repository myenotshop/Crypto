"""Локальный экран карточки на синтетике.

python app.py [ЖУРНАЛ.sqlite] [--port 8042] [--demo]
Слушает только 127.0.0.1. Наружу не ходит, заявок не отправляет.
"""
import argparse
import re
import json
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import fixture as fx
import focus_session as focus
from journal import LIMITS, Journal, need, with_confirmation
from review import progress, visible_candidates, card_view, explain, review, show

FUTURE = {"TEST-A": [100.2, 100.6, 101.0, 99.4, 102.0, 104.1], "TEST-B": [], "TEST-C": [50.4, 49.0]}


def level(pair):
    text, raw = pair
    raw = str(raw).strip().replace(",", ".")
    try:
        return dict(text=str(text).strip(), level=float(raw) if raw else None)
    except ValueError:
        raise ValueError(f"Не число: {raw}")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, data, kind="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        """Чужая страница в браузере не должна писать в журнал."""
        ok = {f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in ok and (origin is None or origin.replace("http://", "", 1) in ok)

    def do_GET(self):
        if not self.local():
            return self.send(403, dict(error="Только локально"))
        if self.path == "/":
            return self.send(200, (Path(__file__).parent / "page.html").read_bytes(), "text/html")
        if self.path == "/focus":
            return self.send(200, (Path(__file__).parent / "focus_page.html").read_bytes(), "text/html")
        self.send(404, dict(error="Нет такой страницы"))

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(min(size, 100001))
        if not self.local() or self.headers.get("Content-Type") != "application/json" or size > 100000:
            return self.send(403, dict(error="Только локально"))
        act = {"/api/begin": self.begin, "/api/new": self.new, "/api/card": self.card, "/api/reveal": self.reveal,
               "/api/focus/select": self.focus_select, "/api/focus/advance": self.focus_advance,
               "/api/focus/state": self.focus_state, "/api/focus/sessions": self.focus_sessions}.get(self.path)
        if not act:
            return self.send(404, dict(error="Нет такого действия"))
        self.pressed = self.server.journal.clock()  # до очереди на блокировку
        try:
            with self.server.lock:
                result = act(json.loads(raw))
            self.send(200, result)
        except (ValueError, KeyError, TypeError) as e:
            self.send(400, dict(error=str(e) or "Проверь поля"))

    def focus_select(self,q):
        return focus.select(self.server.journal,q["symbol"],self.pressed)

    def focus_advance(self,q):
        return focus.advance(self.server.journal,q["snapshot"],self.pressed)

    def focus_state(self,q):
        return focus.state(self.server.journal,q["snapshot"])

    def focus_sessions(self,_):
        return focus.sessions(self.server.journal)

    def new(self, _):
        j, s = self.server.journal, "ui-" + uuid.uuid4().hex[:8]
        rows = fx.market(s, j.clock())
        for r in rows:
            j.add(r)
        return dict(progress=progress(j.rows()), id=rows[1]["id"], at_ms=rows[1]["at_ms"], limits=LIMITS, candidates=visible_candidates(rows[1]), rejected=rows[1]["rejected"])

    def begin(self, q):
        j = self.server.journal
        at = j.begin(q["snapshot"], q["symbol"], self.pressed)
        return dict(at_ms=at, progress=progress(j.rows()))

    def card(self, q):
        j = self.server.journal
        need(q["snapshot"].endswith(":snap"), "Нет среза")
        now, s = getattr(self, "pressed", None) or j.clock(), q["snapshot"][:-5]
        token = q.get("key", uuid.uuid4().hex)
        need(isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", token), "Некорректный ключ решения")
        minutes = str(q["minutes"]).strip().replace(",", ".")
        idea = q["action"] == "idea"
        plan = dict(side=q["side"] or None, expires_ms=now + int(float(minutes) * 60000) if minutes else None,
                    **{k: level(q[k]) for k in ("trigger", "cancel", "target")}) if idea else fx.EMPTY
        key = "card-" + token
        old = j._get(f"{s}:{key}")
        if old:  # повтор того же нажатия: вернуть записанное, цену не выбирать заново
            same = dict(symbol=q["symbol"], action=q["action"], style=q["style"], reason=q["reason"], needs=q["needs"], **{k: v for k, v in plan.items() if k != "expires_ms"})
            if plan["expires_ms"] is not None:
                same["expires_ms"] = old["at_ms"] + (plan["expires_ms"] - now)
            else:
                same["expires_ms"] = None
            need(all(old[k] == v for k, v in same.items()), "Ключ уже занят другим решением")
            return Handler.shown(self, old["id"])
        j.begin(q["snapshot"], q["symbol"], now)
        card=fx.card(s,q["symbol"],now,key=key,action=q["action"],style=q["style"],reason=q["reason"],needs=q["needs"],**plan)
        # Local fixture only. Never trust values supplied by the form.
        snap=next((r for r in j.rows() if r["id"]==q["snapshot"] and r["kind"]=="snapshot"),None)
        need(snap is not None,"Нет среза")
        try:
            # Capture errors from both the provider and its iterator. A partial batch is not reliable.
            selected = focus.quotes(j,snap,q["symbol"],now)
            observations = tuple(self.server.observations(snap, q["symbol"], now) if selected is None else selected)
        except Exception:
            observations = ()
        row = with_confirmation(card, observations)
        j.add(row)
        return Handler.shown(self, row["id"])

    def shown(self, cid):
        rows = self.server.journal.rows()
        view = card_view(next(r for r in rows if r["id"] == cid), rows)
        # Показываем то, что прочитано из журнала, а не то, что пришло из формы.
        text = show(dict(cards=[view], flags=[])).split("\n\nПРОВЕРКА ЗАПИСИ")[0].strip()
        return dict(progress=progress(rows), card=view, why=[explain(x) for x in view["blocked"]], text=text)

    def reveal(self, q):
        j = self.server.journal
        rows = j.rows()
        snap = next((r for r in rows if r["id"] == q["snapshot"] and r["kind"] == "snapshot"), None)
        need(snap, "Нет среза")
        need(not snap["source"].startswith(focus.SOURCE+"/v2/fixture/"), "Для тестового М1 исходы не подключены")
        left = {c["symbol"] for c in snap["candidates"]} - {r["symbol"] for r in rows if r["kind"] == "card" and r["snapshot"] == snap["id"]}
        need(not left, "Сначала решение по каждой монете: " + ", ".join(sorted(left)))
        j.add(fx.base(snap["session"], "reveal", "reveal", j.clock(), snapshot=snap["id"]))
        return dict(future=FUTURE)


def fixture_quotes(snap,symbol,at):
    # The demo has no streaming feed. Carry over only the last known price,
    # preserving the original timestamp instead of manufacturing a new tick.
    for candidate in snap["candidates"]:
        if candidate["symbol"]==symbol and "price" in candidate["inputs"]:
            yield dict(candidate["inputs"]["price"],symbol=symbol)


def make(path, port, observations=fixture_quotes):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.observations=observations
    srv.journal, srv.lock = Journal(path), threading.Lock()
    return srv


def demo(path):
    """Пример без браузера. Часы искусственные, это видно в записи."""
    now = [0]
    j = Journal(path, lambda: now[0])
    for r in fx.story():
        now[0] = r["at_ms"] + 5
        j.add(r)
    out = str(path) + ".jsonl"
    head = j.export(out)
    print(show(review(j.rows())))
    j.close()
    print(f"\nЭкспорт: {out}\nПоследний хеш: {head}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default="brain02.sqlite")
    ap.add_argument("--port", type=int, default=8042)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--export", action="store_true", help="сохранить журнал в .jsonl и выйти")
    a = ap.parse_args()
    if a.demo:
        need(not Path(a.path).exists(), "Для примера укажи новый файл")
        demo(a.path)
    elif a.export:
        need(Path(a.path).exists(), "Нет такого журнала")
        j = Journal(a.path)
        print(f"Экспорт: {a.path}.jsonl\nПоследний хеш: {j.export(a.path + '.jsonl')}")
        j.close()
    else:
        srv = make(a.path, a.port)
        print(f"Открой http://127.0.0.1:{srv.server_port} · журнал {a.path} · выход Ctrl+C", flush=True)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        srv.server_close()
        srv.journal.close()

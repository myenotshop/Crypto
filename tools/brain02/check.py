"""python check.py — все проверки на синтетике во временной папке."""
import copy
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import app
import fixture as fx
from journal import Journal, load
from review import review, visible_candidates

HERE = Path(__file__).resolve().parent


def run(rows, late=()):
    """Проводит записи через настоящий журнал. Часы искусственные: +5 мс к решению."""
    now = [0]
    j = Journal(":memory:", lambda: now[0])
    try:
        for r in rows:
            now[0] = r["at_ms"] + (60000 if r["id"] in late else 5)
            j.add(r)
        return review(j.rows())
    finally:
        j.close()


def flags(res):
    return {(f["flag"], f["where"]) for f in res["flags"]}


class Cases(unittest.TestCase):
    def setUp(self):
        self.rows = fx.story()
        self.by = {r["id"][5:]: r for r in self.rows}

    def new(self):
        """Чего добавилось относительно исправного примера."""
        return flags(run(self.rows)) - flags(run(fx.story()))

    def one(self, **kw):
        return run(fx.market("demo", fx.T) + [fx.card("demo", kw.pop("symbol", "TEST-A"), fx.T + kw.pop("wait", 800), **kw)])["cards"][0]

    # исправный путь
    def test_valid_path(self):
        res = run(self.rows)
        self.assertEqual(flags(res), {("price_missing", "demo:card-TEST-B"), ("price_stale", "demo:card-TEST-C")})
        a = res["cards"][0]
        self.assertTrue(a["usable_then"] and a["usable_now"])
        self.assertEqual((a["original"]["target"]["level"], a["changes"][0]["value"]), (104.0, 103.0))
        self.assertEqual([x["n"] for x in a["attempts"]], [1, 2])
        self.assertTrue(a["attempts"][0]["facts"][-1]["manual"])

    def test_short(self):
        lv = {k: dict(text="x", level=v) for k, v in (("trigger", 99.5), ("cancel", 101.0), ("target", 96.0))}
        self.assertTrue(self.one(side="short", **lv)["usable_now"])
        self.assertIn("levels_order", self.one(side="long", **lv)["blocked"])

    # цена и OI
    def test_missing_price_fresh_oi(self):
        c = self.one(symbol="TEST-B")
        self.assertEqual((c["original"]["inputs"]["oi"]["state"], c["blocked"]), ("ok", ["price_missing"]))

    def test_stale_price_fresh_oi(self):
        c = self.one(symbol="TEST-C")
        self.assertEqual((c["original"]["inputs"]["oi"]["state"], c["blocked"][0]), ("ok", "price_stale"))

    def test_price_key_absent(self):
        del self.by["snap"]["candidates"][0]["inputs"]["price"]
        self.assertIn(("price_missing", "demo:card-TEST-A"), self.new())

    def test_price_ages_while_thinking(self):
        self.assertTrue(self.one(wait=1300)["usable_now"])   # ровно 2000 мс
        self.assertEqual(self.one(wait=1301)["blocked"], ["price_stale"])
        self.assertTrue(self.one(wait=1301, style="intraday")["usable_now"])

    def test_future_price(self):
        self.by["snap"]["candidates"][0]["inputs"]["price"] = fx.obs(100.0, fx.T + 750)
        self.assertIn(("price_from_future", "demo:card-TEST-A"), self.new())

    def test_snapshot_boundary(self):
        for offset in (-1, 0, 1, 70, 800, 801):
            with self.subTest(offset=offset):
                rows = fx.market("boundary", fx.T)
                x = fx.obs(100.0, fx.T - 50, delay=50 + offset, verified=1000)
                rows[1]["candidates"][0]["inputs"]["price"] = x
                view = visible_candidates(rows[1])[0]["inputs"]["price"]
                self.assertEqual(view["value"], 100.0 if offset <= 0 else None)
                self.assertIsNone(view["verified_ms"])
                c = run(rows + [fx.card("boundary", "TEST-A", fx.T + 800)])["cards"][0]
                self.assertEqual(c["usable_now"], offset <= 0)
                self.assertEqual(c["original"]["inputs"]["price"]["value"], 100.0)
                if offset > 0:
                    self.assertEqual(c["blocked"], ["price_from_future" if offset > 800 else "price_after_snapshot"])

    def test_late_price_confirmed_before_decision(self):
        rows = fx.market("confirmed", fx.T)
        rows[1]["candidates"][0]["inputs"]["price"] = fx.obs(100., fx.T - 50)
        c = run(rows + [fx.card("confirmed", "TEST-A", fx.T + 800)])["cards"][0]
        self.assertFalse(c["usable_then"] or c["usable_now"])
        self.assertEqual(c["blocked"], ["price_after_snapshot"])

    def test_late_optional_input(self):
        rows = fx.market("oi", fx.T)
        rows[1]["candidates"][0]["inputs"]["oi"] = fx.obs(5000., fx.T - 50)
        for needs in ([], ["oi"]):
            c = run(rows + [fx.card("oi", "TEST-A", fx.T + 800, needs=needs)])["cards"][0]
            self.assertEqual(c["usable_now"], not needs)
            self.assertIn("oi_after_snapshot", c["blocked" if needs else "warnings"])

    def test_oi_required_only_when_named(self):
        self.by["snap"]["candidates"][0]["inputs"]["oi"] = fx.obs(None, 0)
        self.assertEqual(self.new(), set())
        self.by["card-TEST-A"]["needs"] = ["oi"]
        self.assertIn(("oi_missing", "demo:card-TEST-A"), self.new())

    # потери
    def test_candidate_and_decision_lost(self):
        self.rows.remove(self.by["card-TEST-C"])
        self.by["snap"]["candidates"].pop(2)
        self.assertEqual(self.new(), {("candidate_lost", "demo:snap/TEST-C")})

    def test_decision_lost(self):
        self.rows.remove(self.by["card-TEST-C"])
        self.assertEqual(self.new(), {("no_decision", "demo:snap/TEST-C")})

    def test_loss_before_roster_is_invisible(self):
        """Известная граница: если монеты нет уже в составе рынка, журнал этого не видит."""
        self.rows.remove(self.by["card-TEST-C"])
        self.by["snap"]["candidates"].pop(2)
        self.by["roster"]["symbols"].remove("TEST-C")
        self.assertEqual(self.new(), set())

    def test_first_attempt_lost(self):
        self.rows = [r for r in self.rows if r["id"] != "demo:try1" and r.get("attempt") != "demo:try1"]
        self.assertEqual(self.new(), {("attempt_gap", "demo:card-TEST-A")})

    # защита
    def again(self, **kw):
        r = dict(copy.deepcopy(self.by["sl1"]), id="demo:sl1b", at_ms=fx.T + 5200, **kw)
        self.rows.insert(self.rows.index(self.by["sl1"]) + 1, r)

    def test_new_protection_price(self):
        self.again(stop=90.0)
        self.assertEqual(self.new(), {("protection_price_mismatch", "demo:try1"), ("protection_unconfirmed", "demo:try1")})

    def test_same_protection_again(self):
        self.again()
        self.assertEqual(self.new(), set())

    def test_recorded_stop_move(self):
        self.again(stop=99.5)
        move = fx.base("demo", "change", "mv", fx.T + 5150, card="demo:card-TEST-A", attempt="demo:try1", field="stop",
                       value=99.5, reason="подтянул")
        self.rows.insert(self.rows.index(self.by["sl1"]) + 1, move)
        self.assertEqual(self.new(), set())
        move["value"] = 98.0
        self.assertEqual(self.new(), {(f, "demo:try1") for f in
                                      ("risk_widened", "protection_price_mismatch", "protection_unconfirmed")})

    def test_protection_lost_or_partial(self):
        self.by["sl1"]["qty"] = 1
        self.assertIn(("protection_qty_mismatch", "demo:try1"), self.new())
        self.rows.remove(self.by["sl1"])
        self.assertEqual(self.new(), {("protection_unconfirmed", "demo:try1")})  # даже если потом вышли
        self.rows.remove(self.by["out1"])
        self.assertEqual(self.new(), {("protection_unconfirmed", "demo:try1")})

    # факт и модель
    def test_no_facts_stays_unknown(self):
        self.rows = [r for r in self.rows if r["kind"] not in ("fact", "protection")]
        a = run(self.rows)["cards"][0]
        self.assertEqual({(x["execution"], x["remaining"]) for x in a["attempts"]}, {("unknown", None)})
        self.assertEqual(len(a["model"]), 1)

    def test_unconfirmed_execution(self):
        self.by["in1"].update(event="unconfirmed", qty=None, price=None, fee=None)
        self.assertIn(("position_unknown", "demo:try1"), self.new())

    # время записи
    def test_after_reveal_and_late(self):
        late = fx.card("demo", "TEST-A", fx.T + 900900, key="hindsight", style="intraday")
        res = run(fx.market("demo", fx.T) + [self.by["reveal"], late])
        self.assertIn(("after_reveal", "demo:hindsight"), flags(res))
        c = run(fx.market("demo", fx.T) + [fx.card("demo", "TEST-A", fx.T + 800)], late=("demo:card-TEST-A",))["cards"][0]
        self.assertEqual(c["blocked"], ["recorded_late"])

    def test_gap_found_later(self):
        """R23: данные могут потерять доверие позже. Исходная оценка при этом не переписывается."""
        self.rows.append(fx.base("demo", "recheck", "re", fx.T + 950000, card="demo:card-TEST-A", input="price",
                                 verdict="gap", evidence_ref="synthetic:gap"))
        a = run(self.rows)["cards"][0]
        self.assertEqual((a["usable_then"], a["usable_now"], a["blocked"]), (True, False, ["data_revoked"]))

    def test_note_without_numbers(self):
        c = self.one(cancel=dict(text="если станет слабой", level=None), expires_ms=None)
        self.assertEqual(c["blocked"], ["no_numbers", "no_expiry"])

    def test_target_already_passed(self):
        self.assertEqual(self.one(trigger=dict(text="", level=99.5), target=dict(text="", level=99.9))["blocked"], ["target_passed"])

    # хранение
    def test_append_only_and_rejects(self):
        j = Journal(":memory:", lambda: fx.T)
        try:
            for r in self.rows:
                self.assertTrue(j.add(r))
            self.assertFalse(j.add(self.rows[2]))
            bad = dict(self.rows[2], reason="переписал мысль")
            for r in (bad, dict(self.rows[2], id="x", expires_ms="завтра"), dict(self.rows[2], id="y", symbol="НЕТ")):
                self.assertRaises(ValueError, j.add, r)
            self.assertEqual(j.db.execute("SELECT count(*) FROM rejected").fetchone()[0], 3)
            for sql in ("UPDATE log SET body='{}'", "DELETE FROM log"):
                self.assertRaises(sqlite3.DatabaseError, j.db.execute, sql)
            self.assertEqual(len(j.rows()), len(self.rows))
        finally:
            j.close()

    def test_clean_session_restore(self):
        """Новый процесс видит только экспорт и две программы чтения."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            j = Journal(d / "a.sqlite", lambda: fx.T)
            for r in self.rows:
                j.add(r)
            head, here = j.export(d / "e.jsonl"), review(j.rows())
            j.close()
            clean = d / "clean"
            clean.mkdir()
            for f in (HERE / "journal.py", HERE / "review.py", d / "e.jsonl"):
                shutil.copy(f, clean)

            def restore(*extra):
                return subprocess.run([sys.executable, "review.py", "e.jsonl", *extra], cwd=clean, capture_output=True, encoding="utf-8")
            there = restore("--head", head, "--json")
            self.assertEqual(there.returncode, 0, there.stderr)
            self.assertEqual(json.loads(there.stdout), here)
            self.assertIn("испугался отката", restore().stdout)
            full = (clean / "e.jsonl").read_text(encoding="utf-8")
            (clean / "e.jsonl").write_text(full.replace("104.0", "105.0"), encoding="utf-8")
            self.assertNotEqual(restore().returncode, 0)
            (clean / "e.jsonl").write_text("\n".join(full.splitlines()[:-3]) + "\n", encoding="utf-8")
            self.assertEqual(restore().returncode, 0)  # без отдельно сохранённого хеша обрезку не видно
            self.assertNotEqual(restore("--head", head).returncode, 0)

    def test_begin_is_idempotent_and_private(self):
        j = Journal(":memory:", lambda: fx.T + 600)
        self.addCleanup(j.close)
        for row in fx.market("one", fx.T):
            j.add(row)
        self.assertEqual(review(j.rows())["progress"]["total"], 0)
        a = j.begin("one:snap", "TEST-A")
        j.clock = lambda: fx.T + 700
        self.assertEqual(j.begin("one:snap", "TEST-A"), a)
        self.assertEqual(len(j.rows()), 3)
        self.assertNotIn("reason", j.rows()[-1])
        self.assertEqual(review(j.rows())["progress"]["pending"],
                         [dict(snapshot="one:snap", symbol="TEST-A", at_ms=a)])
        with self.assertRaises(ValueError):
            j.begin("one:snap", "NOT-IN-LIST")
        self.assertEqual(len(j.rows()), 3)

    def test_begin_export_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            path, out = Path(d) / "journal.db", Path(d) / "export.jsonl"
            j = Journal(path, lambda: fx.T + 300)
            for s in ("a", "b"):
                for row in fx.market(s, fx.T):
                    j.add(row)
                j.begin(s+":snap", "TEST-A")
            head = j.export(out)
            j.close()
            p = review(load(out, head))["progress"]
            self.assertEqual(len(p["pending"]), 2)
            j = Journal(path, lambda: fx.T + 900)
            self.addCleanup(j.close)
            self.assertEqual(review(j.rows())["progress"], p)
            j.add(fx.card("a", "TEST-A", fx.T+800, action="pass", **fx.EMPTY))
            p = review(j.rows())["progress"]
            self.assertEqual((p["total"], p["decided"], p["pending"][0]["snapshot"]), (2, 1, "b:snap"))

    def test_previous_format_no_inferred_begin(self):
        self.assertEqual(run(fx.story())["progress"],
                         dict(total=3, decided=3, pending=[], without_begin=3))

    def test_duplicate_decisions_one_snapshot(self):
        rows = fx.market("one", fx.T) + [fx.card("one", "TEST-A", fx.T+800, key=k) for k in ("a", "b")]
        self.assertEqual(run(rows)["progress"]["decided"], 1)
        self.assertEqual(len(run(rows)["cards"]), 2)

    # экран
    def test_http(self):
        with tempfile.TemporaryDirectory() as d:
            srv = app.make(Path(d) / "ui.sqlite", 0)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            root = f"http://127.0.0.1:{srv.server_port}"

            def call(path, body=None, **head):
                req = urllib.request.Request(root + path, None if body is None else json.dumps(body).encode(),
                                             {"Content-Type": "application/json", **head})
                try:
                    with urllib.request.urlopen(req) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read())
            try:
                snap = call("/api/new", {})[1]
                self.assertEqual(snap["progress"]["total"], 0)
                self.assertNotIn("future", json.dumps(snap))
                start = dict(snapshot=snap["id"], symbol="TEST-A")
                self.assertEqual(call("/api/begin", dict(start, symbol="UNKNOWN"))[0], 400)
                first = call("/api/begin", start)[1]
                self.assertEqual(call("/api/begin", start)[1], first)
                self.assertEqual(len(first["progress"]["pending"]), 1)
                idea = dict(snapshot=snap["id"], symbol="TEST-A", action="idea", style="intraday", side="long", trigger=["выше", "100,5"],
                            cancel=["минимум", "99"], target=["зона", "104"], minutes="15", reason="возврат", needs=[])
                self.assertEqual(call("/api/reveal", dict(snapshot=snap["id"]))[0], 400)
                code, res = call("/api/card", idea)
                self.assertEqual((code, res["card"]["usable_now"]), (200, True))
                self.assertEqual(res["progress"], dict(total=1, decided=1, pending=[], without_begin=0))
                self.assertFalse(call("/api/card", dict(idea, symbol="TEST-B"))[1]["card"]["usable_now"])
                self.assertEqual(call("/api/card", dict(idea, reason=""))[0], 400)
                self.assertEqual(call("/api/card", idea, Origin="http://evil.example")[0], 403)
                self.assertEqual(call("/api/card", idea, Host="evil.example")[0], 403)
                call("/api/card", dict(idea, symbol="TEST-C", action="pass"))
                self.assertEqual(call("/api/reveal", dict(snapshot=snap["id"]))[0], 200)
                self.assertIn("after_reveal", call("/api/card", idea)[1]["card"]["blocked"])
            finally:
                srv.shutdown()
                srv.server_close()
                srv.journal.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)

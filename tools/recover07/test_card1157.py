"""python3 -B test_card1157.py -v   Temporary files and open synthetic labels only."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from card1157 import History, Refused, Revision, issue_card, read_history
from claim1153 import historical_claim
from durable1150 import GENESIS, DurableJournal, canon, chain
from recover07 import TICKS

TIMES = tuple((3 * i, 3 * i + 1) for i in range(1, TICKS + 1))
SIGNAL = dict(why="weakened", at=0, claim="a" * 64)
OPENED_AT = 123                                 # 40 successes are visible at the 41st decision


def play(journal, gate, labels, start=0, stop=TICKS):
    """Outcome i arrives at its due time, strictly before decision i+1. Stops at a final state."""
    for i in range(start, stop):
        if i and i <= len(labels):
            journal.observe(gate, *TIMES[i - 1], labels[i - 1])
        card = journal.advance(gate, i)["receipt"]["card"]
        if card["state"] != "waiting":
            break
    return card


class Card(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.path = self.dir / "j.sqlite"
        self.j = DurableJournal.create(self.path)
        self.g = self.j.register(SIGNAL, 800, 1, TIMES)

    def read(self, card, revision, as_of, path=None, gate=None, **k):
        return read_history(path or self.path, card, gate=gate or self.g, revision=revision, as_of=as_of, **k)

    def refuse(self, code, *a, **k):
        with self.assertRaises(Refused) as caught:
            self.read(*a, **k)
        self.assertEqual(caught.exception.code, code)

    def opened(self):
        self.assertEqual(play(self.j, self.g, [1] * 100)["at"], OPENED_AT)
        return issue_card(self.path, self.g, OPENED_AT)

    def edit(self, card, change):
        body = json.loads(card)
        change(body)
        return canon(body).encode()

    # --- valid reading -------------------------------------------------------------------------------
    def test_real_restart_in_other_processes(self):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.dir)}
        write = f"""
import json, os
from pathlib import Path
from card1157 import issue_card
from durable1150 import DurableJournal
from test_card1157 import play
d = Path({str(self.dir)!r}); j = DurableJournal.open_existing(d/'j.sqlite')
play(j, {self.g!r}, [1]*100)
card, rev = issue_card(d/'j.sqlite', {self.g!r}, {OPENED_AT})
(d/'card').write_bytes(card); (d/'pin').write_text(json.dumps([rev.events, rev.tip])); os._exit(23)
"""
        read = f"""
import json
from pathlib import Path
from card1157 import Revision, read_history
d = Path({str(self.dir)!r})
h = read_history(d/'j.sqlite', (d/'card').read_bytes(), gate={self.g!r},
                 revision=Revision(*json.loads((d/'pin').read_text())), as_of={OPENED_AT})
print(json.dumps([h.claim, h.newer_events]))
"""
        run = lambda code: subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parent,
                                          env=env, capture_output=True)
        first = run(write)
        self.assertEqual(first.returncode, 23, first.stderr)
        second = run(read)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(json.loads(second.stdout), [historical_claim(self.j, self.g, OPENED_AT), 0])

    def test_opened_history_gives_nothing_current(self):
        card, rev = self.opened()
        h = self.read(card, rev, OPENED_AT)
        self.assertIs(type(h), History)
        self.assertEqual(h.claim["gate_state_at_last_receipt"], "opened")
        self.assertEqual(h.claim["historical_evidence"]["observed_correct_at_opening"], 40)
        self.assertEqual([h.claim[k] for k in ("current_skill", "current_probability", "answer")],
                         ["unknown", None, None])
        self.assertIs(h.claim["admission"], False)
        self.assertNotIn("p0", canon(h.claim))
        with self.assertRaises(TypeError):
            bool(h)                             # `if read_history(...)` cannot become a permission

    def test_reading_changes_nothing(self):
        card, rev = self.opened()
        before = sha256(self.path.read_bytes()).hexdigest()
        self.read(card, rev, OPENED_AT).claim["answer"] = 1
        self.assertIsNone(self.read(card, rev, OPENED_AT).claim["answer"])
        self.refuse("card_format", b"", rev, OPENED_AT)
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(), before)
        self.assertEqual(os.listdir(self.dir), ["j.sqlite"])

    # --- older history: honest request and substitution ----------------------------------------------
    def test_explicit_older_history(self):
        play(self.j, self.g, [1] * 100, stop=20)
        old, old_rev = issue_card(self.path, self.g, 60)
        play(self.j, self.g, [1] * 100, start=20)
        self.refuse("journal_moved_on", old, old_rev, 60)
        h = self.read(old, old_rev, 60, superseded_ok=True)
        self.assertGreater(h.newer_events, 0)
        self.assertEqual((h.claim["as_of"], h.claim["gate_state_at_last_receipt"]), (60, "waiting"))
        self.assertIsNone(h.claim["historical_evidence"])           # the later opening does not leak back

    def test_older_card_cannot_stand_for_newer(self):
        play(self.j, self.g, [1] * 100, stop=20)
        old, old_rev = issue_card(self.path, self.g, 60)
        edge, _ = issue_card(self.path, self.g, 63)                 # tick of the very next receipt
        wide, _ = issue_card(self.path, self.g, OPENED_AT)          # "still waiting", same as_of as below
        play(self.j, self.g, [1] * 100, start=20)
        new, new_rev = issue_card(self.path, self.g, OPENED_AT)
        for ok in (False, True):
            self.refuse("card_as_of", old, new_rev, OPENED_AT, superseded_ok=ok)
            self.refuse("card_revision", wide, new_rev, OPENED_AT, superseded_ok=ok)
        relabelled = self.edit(old, lambda b: (b["claim"].update(as_of=OPENED_AT),
                                               b.update(source=json.loads(new)["source"])))
        self.refuse("card_content", relabelled, new_rev, OPENED_AT)
        # Even an explicit old revision cannot answer for a slice that later receipts have filled.
        self.refuse("slice_superseded", wide, old_rev, OPENED_AT, superseded_ok=True)
        self.refuse("slice_superseded", edge, old_rev, 63, superseded_ok=True)

    def test_every_card_answers_only_its_own_request(self):
        cards = []
        for stop in (1, 2, 20, 41):
            play(self.j, self.g, [1] * 100, start=len(self.j.snapshot(self.g)["cards"]), stop=stop)
            for as_of in (0, 3, 60, OPENED_AT, 500):
                cards.append((*issue_card(self.path, self.g, as_of), as_of))
        accepted = refused = 0
        for i, (_, rev, as_of) in enumerate(cards):
            for k, (card, _, _) in enumerate(cards):
                try:
                    h = self.read(card, rev, as_of, superseded_ok=True)
                except Refused:
                    refused += 1
                else:
                    accepted += 1
                    self.assertEqual(i, k)
                    self.assertEqual(h.claim, historical_claim(self.j, self.g, as_of))
        self.assertEqual((accepted, refused), (12, 388))

    # --- reader has no reliable revision, or the journal was replaced --------------------------------
    def test_no_trusted_revision(self):
        card, rev = self.opened()
        self.refuse("no_trusted_revision", card, None, OPENED_AT)
        for bad in ((rev.events, rev.tip), Revision(True, rev.tip), Revision(0, rev.tip),
                    Revision(float(rev.events), rev.tip), Revision(rev.events, rev.tip.upper()),
                    Revision(rev.events, None)):
            self.refuse("bad_request", card, bad, OPENED_AT)

    def test_rolled_back_journal(self):
        play(self.j, self.g, [1] * 100, stop=20)
        old, old_rev = issue_card(self.path, self.g, 60)
        shutil.copy(self.path, self.dir / "backup")
        _, rev = self.opened_from(20)
        shutil.copy(self.dir / "backup", self.path)
        for ok in (False, True):
            self.refuse("journal_revision", old, rev, 60, superseded_ok=ok)
        # Known limit: a revision taken from the restored file itself cannot reveal the rollback.
        self.assertEqual(self.read(old, old_rev, 60).newer_events, 0)

    def opened_from(self, start):
        play(self.j, self.g, [1] * 100, start=start)
        return issue_card(self.path, self.g, OPENED_AT)

    def test_consistent_journal_with_other_labels(self):
        play(self.j, self.g, [0] * 100)
        _, rev = issue_card(self.path, self.g, 400)
        fake = self.dir / "fake.sqlite"
        other = DurableJournal.create(fake)
        self.assertEqual(other.register(SIGNAL, 800, 1, TIMES), self.g)     # same passport, same gate SHA
        play(other, self.g, [1] * 100)
        card, fake_rev = issue_card(fake, self.g, 400)
        self.assertEqual(json.loads(card)["claim"]["gate_state_at_last_receipt"], "opened")
        self.refuse("journal_revision", card, rev, 400, path=fake)
        self.refuse("journal_revision", card, fake_rev, 400)
        self.refuse("card_revision", card, rev, 400)

    # --- request, card format, journal ---------------------------------------------------------------
    def test_gate_and_time(self):
        card, rev = self.opened()
        self.refuse("unknown_gate", card, rev, OPENED_AT, gate="b" * 64)
        for gate in (self.g.upper(), self.g[:-1], self.g + "\n", 7):
            self.refuse("bad_request", card, rev, OPENED_AT, gate=gate)
        for as_of in (True, 123.0, "123", None):
            self.refuse("bad_request", card, rev, as_of)
        self.refuse("bad_request", card, rev, OPENED_AT, superseded_ok=1)
        self.refuse("before_signal", card, rev, -1)
        for as_of in (OPENED_AT - 1, OPENED_AT + 1):
            self.refuse("card_as_of", card, rev, as_of)

    def test_card_of_another_gate(self):
        first, first_rev = self.opened()
        times = [(at + 1000, due + 1000) for at, due in TIMES]
        second = self.j.register(dict(SIGNAL, at=1000, claim="b" * 64), 800, 1, times)
        card, rev = issue_card(self.path, second, 1000)
        self.assertEqual(self.read(card, rev, 1000, gate=second).claim["gate"], second)
        self.refuse("card_gate", card, rev, 1000)
        self.refuse("card_gate", first, rev, 1000, gate=second)
        self.refuse("unknown_gate", card, first_rev, 1000, gate=second, superseded_ok=True)
        self.assertEqual(self.read(first, first_rev, OPENED_AT, superseded_ok=True).newer_events, 1)

    def test_forged_fields(self):
        card, rev = self.opened()
        claim = lambda **k: lambda b: b["claim"].update(k)
        proof = lambda **k: lambda b: b["claim"]["historical_evidence"].update(k)
        for code, change in (
                ("card_content", claim(answer=1)), ("card_content", claim(admission=True)),
                ("card_content", claim(admission=0)), ("card_content", claim(current_probability=0.8)),
                ("card_content", claim(current_skill="restored")), ("card_content", claim(p0=800)),
                ("card_content", claim(historical_evidence=None)),
                ("card_content", claim(last_receipt_at=123.0)),
                ("card_content", proof(observed_correct_at_opening=50)),
                ("card_content", proof(age_from_opening_ticks=False)),
                ("card_content", lambda b: b.update(answer=1)),
                ("card_content", lambda b: b["claim"].pop("answer")),
                ("card_as_of", claim(as_of=123.0)), ("card_gate", claim(gate="b" * 64)),
                ("card_schema", claim(schema="recover07-historical-claim/2")),
                ("card_schema", lambda b: b.update(schema="recover07-history-card/2")),
                ("card_schema", lambda b: b["source"].update(journal="recover07-journal/2")),
                ("card_revision", lambda b: b["source"].update(events=float(rev.events))),
                ("card_revision", lambda b: b["source"].update(events=rev.events + 1)),
                ("card_revision", lambda b: b["source"].update(tip="0" * 64)),
                ("card_format", lambda b: b.pop("claim")), ("card_format", lambda b: b.update(claim=[]))):
            self.refuse(code, self.edit(card, change), rev, OPENED_AT)

    def test_malformed_bytes(self):
        card, rev = self.opened()
        self.refuse("card_format", card.decode(), rev, OPENED_AT)
        for bad in (b"", b"null", b"[]", b"\xff", card[:-1], card + b"\n", card + card, b"\xef\xbb\xbf" + card,
                    json.dumps(json.loads(card)).encode(), b"[" * 200000,
                    card.replace(b'"answer":null', b'"answer":1,"answer":null'),
                    card.replace(b'"answer":null', b'"answer":NaN')):
            with self.assertRaises(Refused):
                self.read(bad, rev, OPENED_AT)
        for n in range(0, len(card), 37):
            with self.assertRaises(Refused):
                self.read(card[:n] + bytes([card[n] ^ 1]) + card[n + 1:], rev, OPENED_AT)

    def test_damaged_journal(self):
        card, rev = self.opened()
        clean = self.path.read_bytes()
        for code, sql in (("journal_corrupt", "UPDATE events SET result='0' WHERE seq=5"),
                          ("journal_corrupt", "UPDATE events SET data='{}' WHERE seq=1"),
                          ("journal_corrupt", "UPDATE events SET result=CAST(result AS BLOB) WHERE seq=5"),
                          ("journal_corrupt", "DELETE FROM events WHERE seq=(SELECT max(seq) FROM events)"),
                          ("journal_corrupt", "DELETE FROM events"),
                          ("journal_corrupt", "UPDATE metadata SET seq=seq-1"),
                          ("journal_corrupt", "DROP TABLE events"),
                          ("journal_version", "UPDATE metadata SET version='recover07-journal/2'"),
                          ("journal_version", "DELETE FROM metadata")):
            self.path.write_bytes(clean)
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute(sql)
            self.refuse(code, card, rev, OPENED_AT)
        for data in (b"", b"not a database, just some text" * 200, clean[:len(clean) // 2]):
            self.path.write_bytes(data)
            self.refuse("journal_corrupt", card, rev, OPENED_AT)

    def test_rehashed_journal(self):
        """The label flip is re-chained correctly, so only replay or the reader's revision can object."""
        card, rev = self.opened()
        with closing(sqlite3.connect(self.path)) as db, db:
            rows = db.execute("SELECT seq,op,data,result FROM events ORDER BY seq").fetchall()
            prev = GENESIS
            for seq, op, data, result in rows:
                if seq == 3:
                    data = data.replace(",1,false]", ",0,false]")
                prev = chain(prev, op, data, result)
                db.execute("UPDATE events SET data=?,digest=? WHERE seq=?", (data, prev, seq))
            db.execute("UPDATE metadata SET tip=?", (prev,))
        self.refuse("journal_corrupt", card, rev, OPENED_AT)

    def test_unavailable_journal(self):
        card, rev = self.opened()
        for path in (self.dir / "missing.sqlite", self.dir, self.dir / "no" / "j.sqlite"):
            self.refuse("journal_unavailable", card, rev, OPENED_AT, path=path)
        self.assertFalse((self.dir / "missing.sqlite").exists())
        connect = sqlite3.connect
        with closing(connect(self.path)) as other, \
                mock.patch("sqlite3.connect", lambda *a, **k: connect(*a, **dict(k, timeout=0.05))):
            other.execute("BEGIN IMMEDIATE")
            self.refuse("journal_unavailable", card, rev, OPENED_AT)
            other.rollback()
        self.assertEqual(self.read(card, rev, OPENED_AT).newer_events, 0)


if __name__ == "__main__":
    unittest.main()

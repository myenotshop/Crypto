"""Restart contract for a serialized RECOVER07 history card. Synthetic sandbox, not an admission rule.

The card is untrusted input and is only compared. Everything returned is rebuilt from the replayed journal.
The reader supplies gate, revision and as_of from its own storage, never from the card or from this journal file.
"""
from dataclasses import asdict, dataclass
import json
import re
import sqlite3
from claim1153 import project
from durable1150 import VERSION, DurableJournal, canon

SCHEMA = "recover07-history-card/1"
HEX = re.compile(r"[0-9a-f]{64}")
BROKEN = (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError)
UNAVAILABLE = {sqlite3.SQLITE_CANTOPEN, sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED, sqlite3.SQLITE_PERM,
               sqlite3.SQLITE_READONLY, sqlite3.SQLITE_IOERR, sqlite3.SQLITE_FULL}


class Refused(Exception):
    """No history is shown. code is a stable reason; there is no partial result."""
    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Revision:
    """Length and tip digest of the journal, kept by the reader apart from the card and the journal."""
    events: int
    tip: str


@dataclass(frozen=True)
class History:
    """Confirmed past of one slice. newer_events > 0 means the journal has moved on since that revision."""
    claim: dict
    revision: Revision
    newer_events: int

    def __bool__(self):
        raise TypeError("history is not a permission")


def _request(gate, as_of):
    if type(gate) is not str or not HEX.fullmatch(gate) or type(as_of) is not int:
        raise Refused("bad_request")


def _load(path, gate):
    """One transaction: the claim and the revision always describe the same journal state."""
    try:
        journal = DurableJournal(path)
        with journal._tx(check=False) as db:
            if db.execute("SELECT version FROM metadata").fetchall() != [(VERSION,)]:
                raise Refused("journal_version")
            _, gates, _, _, _ = journal._replay(db)
            rows = db.execute("SELECT op, data, result, digest FROM events ORDER BY seq").fetchall()
    except sqlite3.Error as error:
        code = getattr(error, "sqlite_errorcode", None)
        away = code is not None and code & 0xFF in UNAVAILABLE
        raise Refused("journal_unavailable" if away else "journal_corrupt") from error
    except OSError as error:
        raise Refused("journal_unavailable") from error
    except BROKEN as error:
        raise Refused("journal_corrupt") from error
    if gate not in gates:
        raise Refused("unknown_gate")
    return gates[gate], rows


def _build(gate_object, rows, revision, as_of):
    """Card for (gate, revision, as_of). Refuses if later receipts already belong to the same slice."""
    gate, past = gate_object.sha, rows[:revision.events]
    if not any(op == "register" and json.loads(result) == gate for op, _, result, _ in past):
        raise Refused("unknown_gate")
    if as_of < json.loads(gate_object.passport)[0]["at"]:
        raise Refused("before_signal")
    kept = sum(op == "advance" and json.loads(data)[0] == gate for op, data, _, _ in past)
    if any(card.at <= as_of for card in gate_object.cards[kept:]):
        raise Refused("slice_superseded")
    snap = {"passport": gate_object.passport, "cards": [asdict(card) for card in gate_object.cards]}
    claim = project(snap, gate, as_of)
    source = {"journal": VERSION, "events": revision.events, "tip": revision.tip}
    return claim, canon({"schema": SCHEMA, "source": source, "claim": claim}).encode("ascii")


def issue_card(path, gate, as_of):
    """Return (card bytes, Revision) at the current end. Store the Revision apart from the card."""
    _request(gate, as_of)
    gate_object, rows = _load(path, gate)
    revision = Revision(len(rows), rows[-1][3])
    return _build(gate_object, rows, revision, as_of)[1], revision


def _why(card, expected):
    """Reason code only. The decision to refuse has already been made by the byte comparison."""
    try:
        got, want = json.loads(card), json.loads(expected)
        for code, path in (("card_schema", ("schema",)), ("card_schema", ("claim", "schema")),
                           ("card_schema", ("source", "journal")), ("card_gate", ("claim", "gate")),
                           ("card_as_of", ("claim", "as_of")), ("card_revision", ("source",))):
            a, b = got, want
            for key in path:
                a, b = a[key], b[key]
            if canon(a) != canon(b):
                return code
        return "card_content" if canon(got) != canon(want) else "card_format"
    except BROKEN:
        return "card_format"


def read_history(path, card, *, gate, revision, as_of, superseded_ok=False):
    """Return History for exactly the slice the reader asked for, or raise Refused.

    By default the journal must end at `revision`. superseded_ok=True is the explicit request for older
    history: `revision` must still be a prefix of the journal, and newer_events tells how far it moved on.
    """
    _request(gate, as_of)
    if type(superseded_ok) is not bool:
        raise Refused("bad_request")
    if revision is None:
        raise Refused("no_trusted_revision")
    if type(revision) is not Revision or type(revision.events) is not int or revision.events < 1 \
            or type(revision.tip) is not str or not HEX.fullmatch(revision.tip):
        raise Refused("bad_request")
    if type(card) is not bytes:
        raise Refused("card_format")
    gate_object, rows = _load(path, gate)
    if revision.events > len(rows) or rows[revision.events - 1][3] != revision.tip:
        raise Refused("journal_revision")       # rolled back, replaced or rewritten
    newer = len(rows) - revision.events
    if newer and not superseded_ok:
        raise Refused("journal_moved_on")
    claim, expected = _build(gate_object, rows, revision, as_of)
    if card != expected:
        raise Refused(_why(card, expected))
    return History(claim, revision, newer)

"""T: isolated local REST admission authority experiment, no network implementation.

POSIX local filesystem only. Synthetic callbacks, not a service or integration.
A cooperating process holds one OS file lock across durable intent, synthetic
transport and durable outcome. SQLite is the only authoritative record.
There is deliberately no automatic enrollment, migration, retry or reset.
"""
from __future__ import annotations
import contextlib
import dataclasses
import datetime
import email.utils
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import time
import uuid
try:
    import fcntl
except ImportError:
    fcntl = None

MAX_MS = 8_640_000_000_000_000
VERSION = 1
ZERO = "0" * 64
KINDS = {"ready", "pending", "hold", "unknown"}
SCHEMA = """CREATE TABLE events(seq INTEGER PRIMARY KEY, epoch TEXT NOT NULL,
 kind TEXT NOT NULL, duration_ms INTEGER NOT NULL, reason TEXT NOT NULL,
 prev TEXT NOT NULL, digest TEXT NOT NULL) STRICT"""

class Denied(RuntimeError):
    def __init__(self, reason, remaining_ms=0):
        super().__init__(reason)
        self.reason = reason
        self.remaining_ms = remaining_ms

@dataclasses.dataclass(frozen=True)
class Observation:
    status: int
    retry_after: str | None = None
    server_date: str | None = None
    headers_complete: bool = False  # confirmed raw/basic headers, not CORS null

@dataclasses.dataclass(frozen=True)
class State:
    seq: int
    epoch: str
    kind: str
    duration_ms: int
    reason: str
    prev: str
    digest: str

def _canonical_date(s):
    if not isinstance(s, str) or len(s) != 29:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s)
        if d.tzinfo is None or d.utcoffset() != datetime.timedelta(0):
            return None
        return d if email.utils.format_datetime(d, usegmt=True) == s else None
    except (TypeError, ValueError, OverflowError):
        return None

def _ra(o):
    if o.retry_after is None:
        return None, True
    if not isinstance(o.retry_after, str):
        return None, False
    s = o.retry_after.strip(" \t")
    if re.fullmatch(r"[0-9]+", s) and len(s) <= 16:
        ms = int(s) * 1000
        return (ms if ms <= MAX_MS else None), False
    a, b = _canonical_date(s), _canonical_date(o.server_date)
    if a is None or b is None:
        return None, False
    return max(0, int((a-b).total_seconds()) * 1000), False

def classify(o):
    if not isinstance(o, Observation) or type(o.status) is not int or not 100 <= o.status <= 599:
        return "unknown", 0, "unknown-status"
    s = o.status
    if s in (401, 403, 451) or 100 <= s < 200 or 300 <= s < 400:
        return "unknown", 0, f"http-{s}"
    if s in (418, 429) or s >= 500:
        ms, absent = _ra(o)
        limited = s in (418, 429)
        if ms is None and not (absent and not limited and o.headers_complete is True):
            return "unknown", 0, f"retry-after-unconfirmed-{s}"
        return "hold", max(120000 if limited else 20000, ms or 0), f"http-{s}"
    return "ready", 0, f"http-{s}"

def _digest(seq, epoch, kind, duration, reason, prev):
    body = json.dumps([VERSION, seq, epoch, kind, duration, reason, prev],
                      ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(body).hexdigest()

def _make(seq, epoch, kind, duration, reason, prev):
    return State(seq, epoch, kind, duration, reason, prev,
                 _digest(seq, epoch, kind, duration, reason, prev))

def _validate(s, previous):
    if (type(s.seq) is not int or s.seq < 0 or
        not isinstance(s.epoch, str) or not re.fullmatch(r"[0-9a-f]{32}", s.epoch) or
        s.kind not in KINDS or type(s.duration_ms) is not int or
        not 0 <= s.duration_ms <= MAX_MS or (s.kind == "hold") != (s.duration_ms > 0) or
        not isinstance(s.reason, str) or not 1 <= len(s.reason) <= 100 or
        s.digest != _digest(s.seq, s.epoch, s.kind, s.duration_ms, s.reason, s.prev)):
        raise Denied("journal-invalid")
    if previous is None:
        if (s.seq, s.kind, s.reason, s.prev) != (0, "ready", "synthetic-provisioned", ZERO):
            raise Denied("journal-genesis-invalid")
    elif (s.seq != previous.seq + 1 or s.epoch != previous.epoch or s.prev != previous.digest
          or s.kind not in {"ready": {"pending"}, "pending": {"ready","hold","unknown"},
                            "hold": {"ready"}, "unknown": set()}[previous.kind]):
        raise Denied("journal-chain-invalid")

def _identity(path):
    try:
        s = os.stat(path, follow_symlinks=False)
    except OSError as e:
        raise Denied("authority-file-unavailable") from e
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise Denied("authority-file-not-regular")
    return (s.st_dev, s.st_ino)

def _sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def _configure(db):
    # No WAL sidecar is required by this experiment. SQLite may recover a hot
    # rollback journal on open; it is not manually deleted or repaired.
    db.execute("PRAGMA synchronous=EXTRA")
    if db.execute("PRAGMA synchronous").fetchone()[0] != 3:
        raise Denied("sqlite-sync-unavailable")
    if db.execute("PRAGMA journal_mode").fetchone()[0].lower() != "delete":
        raise Denied("sqlite-journal-mode")

def _insert(db, state):
    db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?)", dataclasses.astuple(state))

def provision_synthetic(directory):
    """Test-only: create a NEW directory, never reuse or repair an existing one."""
    if fcntl is None:
        raise Denied("posix-lock-unavailable")
    d = Path(directory).absolute()
    try:
        d.mkdir(mode=0o700, exist_ok=False)
    except OSError as e:
        raise Denied("synthetic-provision-refused") from e
    fd = os.open(d / "owner.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    db = sqlite3.connect(d / "gate.sqlite", isolation_level=None)
    try:
        db.execute("PRAGMA journal_mode=DELETE")
        _configure(db)
        db.execute("BEGIN IMMEDIATE")
        db.execute(SCHEMA)
        db.execute(f"PRAGMA user_version={VERSION}")
        _insert(db, _make(0, uuid.uuid4().hex, "ready", 0, "synthetic-provisioned", ZERO))
        db.execute("COMMIT")
    finally:
        db.close()
    _sync_dir(d)
    _sync_dir(d.parent)
    return d

class Authority:
    def __init__(self, directory, *, mono=time.monotonic, lock_timeout=1.0):
        self.directory = Path(directory).absolute()
        self.db_path = self.directory / "gate.sqlite"
        self.lock_path = self.directory / "owner.lock"
        if not isinstance(lock_timeout, (float,int)) or not math.isfinite(lock_timeout) or lock_timeout < 0:
            raise ValueError("lock_timeout")
        self.lock_timeout = lock_timeout
        self.mono = mono
        self.last_mono = -math.inf
        self.observed = None
        self.seen = None
        self.fault = None

    def _clock(self):
        n = self.mono()
        if not isinstance(n, (int,float)) or not math.isfinite(n) or n < self.last_mono or n < 0:
            self.fault = "monotonic-invalid"
            raise Denied(self.fault)
        self.last_mono = n
        return n

    @contextlib.contextmanager
    def _exclusive(self, cancelled):
        if fcntl is None:
            raise Denied("posix-lock-unavailable")
        fd = None
        acquired = False
        try:
            ident = _identity(self.lock_path)
            fd = os.open(self.lock_path, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
            st = os.fstat(fd)
            if (st.st_dev, st.st_ino) != ident:
                raise Denied("owner-lock-replaced")
            end = time.monotonic() + self.lock_timeout
            while True:
                if cancelled():
                    raise Denied("intent-cancelled")
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    acquired = True
                    break
                except BlockingIOError:
                    if time.monotonic() >= end:
                        raise Denied("queue-timeout")
                    time.sleep(0.005)
            if _identity(self.lock_path) != ident:
                raise Denied("owner-lock-replaced")
            yield ident
        except OSError as e:
            raise Denied("owner-lock-unavailable") from e
        finally:
            if fd is not None:
                if acquired:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)

    @contextlib.contextmanager
    def _db(self, lock_id):
        ident = _identity(self.db_path)
        if _identity(self.lock_path) != lock_id:
            raise Denied("owner-lock-replaced")
        db = None
        try:
            # mode=rw is critical: missing/corrupt DB never becomes a fresh ready.
            db = sqlite3.connect(self.db_path.as_uri() + "?mode=rw", uri=True,
                                 isolation_level=None, timeout=0)
            _configure(db)
            if db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
                raise Denied("authority-schema")
            if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise Denied("authority-corrupt")
            self._same_files(ident, lock_id)
            yield db, ident
        except sqlite3.Error as e:
            self.fault = "authority-db-error"
            raise Denied(self.fault) from e
        finally:
            if db is not None:
                db.close()

    def _same_files(self, db_id, lock_id):
        if _identity(self.db_path) != db_id or _identity(self.lock_path) != lock_id:
            self.fault = "authority-file-replaced"
            raise Denied(self.fault)

    def _read(self, db):
        previous = None
        for v in db.execute("SELECT seq,epoch,kind,duration_ms,reason,prev,digest FROM events ORDER BY seq"):
            s = State(*v)
            _validate(s, previous)
            if self.seen and s.seq == self.seen.seq and s.digest != self.seen.digest:
                self.fault = "authority-rollback-or-replacement"
                raise Denied(self.fault)
            previous = s
        if previous is None:
            raise Denied("authority-empty")
        if self.seen and (previous.epoch != self.seen.epoch or previous.seq < self.seen.seq):
            self.fault = "authority-rollback-or-replacement"
            raise Denied(self.fault)
        self.seen = previous
        return previous

    def _append(self, db, before, kind, duration, reason, db_id, lock_id):
        self._same_files(db_id, lock_id)
        s = _make(before.seq+1, before.epoch, kind, duration, reason, before.digest)
        _validate(s, before)
        db.execute("BEGIN IMMEDIATE")
        try:
            _insert(db, s)
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        self._same_files(db_id, lock_id)
        if self._read(db) != s:
            self.fault = "authority-readback"
            raise Denied(self.fault)
        return s

    def _remaining(self, s):
        now = self._clock()
        if self.observed is None or self.observed[0] != s.digest:
            self.observed = (s.digest, now)
        return max(0, math.ceil(s.duration_ms - (now-self.observed[1])*1000))

    def inspect(self):
        """Read-only diagnosis; not permission and does not start hold timer."""
        if self.fault:
            raise Denied(self.fault)
        with self._exclusive(lambda: False) as lid, self._db(lid) as (db, did):
            return self._read(db)

    def run_synthetic(self, send, *, cancelled=lambda: False):
        """Injected test transport only. No network, no real header timeout.
        A future real transport must supply a bounded, authoritative observation.
        A hung callback holds the lock; other callers time out safely.
        """
        if self.fault:
            raise Denied(self.fault)
        with self._exclusive(cancelled) as lid, self._db(lid) as (db, did):
            self._clock()
            s = self._read(db)
            if s.kind == "unknown":
                raise Denied("unknown:" + s.reason)
            if s.kind == "pending":
                self._append(db,s,"unknown",0,"lost-owner-pending",did,lid)
                raise Denied("unknown:lost-owner-pending")
            if cancelled():
                raise Denied("intent-cancelled")
            if s.kind == "hold":
                left = self._remaining(s)
                if left:
                    raise Denied("hold", left)
                s = self._append(db,s,"ready",0,"monotonic-hold-complete",did,lid)
            self._clock()
            pending = self._append(db,s,"pending",0,"before-dispatch",did,lid)
            if cancelled():
                self._append(db,pending,"ready",0,"cancelled-before-dispatch",did,lid)
                raise Denied("intent-cancelled")
            self._same_files(did,lid)
            try:
                o = send()
            except Exception:
                self._append(db,pending,"unknown",0,"transport-opaque",did,lid)
                raise Denied("unknown:transport-opaque")
            # The true observed outcome is committed even if caller cancelled
            # after dispatch; never clear an unknown by elapsed time or click.
            kind, duration, why = classify(o)
            s = self._append(db,pending,kind,duration,why,did,lid)
            if s.kind == "hold":
                self._remaining(s)
            return o

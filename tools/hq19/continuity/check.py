"""HQ19. Offline experiment on a temporary Git ref, independent of real chat state."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import zipfile

# Pin the exact fixture independently of the test archive.
FIXTURE = "58816d7e8d70bbd0934e483cc4041d8c776630f0b83f8d403030a228bf57a572"
REF = "refs/test/hq19"
ENV = {k: os.environ[k] for k in ("PATH", "SystemRoot") if k in os.environ}
ENV.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, LC_ALL="C")


def check(ok, what):
    if not ok:
        raise RuntimeError(what)
    print("OK", what, flush=True)


def git(root, *args, data=None):
    return sp.run(["git", *args], cwd=root, env=ENV, input=data,
                  stdout=sp.PIPE, check=True).stdout


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()


def exercise(root, evidence):
    root.mkdir()
    git(root, "init", "-q", "--bare", "--object-format=sha1")

    def put(data):
        return git(root, "hash-object", "-w", "--stdin", data=data).decode().strip()

    def read():
        # A clean reader starts with only the repository and ref name.
        return git(root, "cat-file", "blob", REF)

    def cas(new, expected):
        return ["git", "update-ref", REF, new, expected]

    def rejected(new, expected):
        p = sp.run(cas(new, expected), cwd=root, env=ENV, capture_output=True)
        return p.returncode != 0 and b"but expected" in p.stderr

    # Historical checkpoint. The old assignment cannot authorize a new task.
    old = encode(dict(writer="A", sources=evidence[:4], next="RISK01"))
    base = put(old)
    git(root, "update-ref", REF, base, "0" * 40)
    current = dict(sources=evidence, last="Г80 шаг 4 + RISK01 review 0d4140ab",
                   pending=["Б3 77-034", "0d4140ab peer review", "OPS03"],
                   holds=["Л1 без зачёта", "Л2 закрыт", "без торговли", "без расписаний"],
                   previous="HQ18 paused three pairs pending direct order",
                   order="Стас через Штаб 1.9 — возобновить неработающие пары",
                   actual_sessions="unknown", scope="handoff copy only",
                   review_queue=["DATA01", "экзамен Л1", "экран"])
    # Crash after staging the object but before publishing the reference.
    raw = encode(dict(current, writer="B"))
    stage = """import subprocess as sp, sys
data = sys.stdin.buffer.readline().rstrip(b'\\n')
blob = sp.check_output(['git','hash-object','-w','--stdin'], input=data).decode().strip()
print(blob, flush=True)
if sys.stdin.readline() == 'publish\\n':
    sp.check_call(['git','update-ref',sys.argv[1],blob,sys.argv[2]])
"""
    with sp.Popen([sys.executable, "-I", "-c", stage, REF, base], cwd=root,
                  env=ENV, stdin=sp.PIPE, stdout=sp.PIPE) as worker:
        worker.stdin.write(raw + b"\n")
        worker.stdin.flush()
        staged = worker.stdout.readline().decode().strip()
        worker.kill()
        worker.wait()
    check(worker.returncode != 0 and git(root, "cat-file", "blob", staged) == raw
          and read() == old, "interrupted save left prior checkpoint readable")
    # Two contenders submit from the same predecessor.
    plans = {w: encode(dict(current, writer=w)) for w in ("B", "C")}
    blobs = {w: put(payload) for w, payload in plans.items()}
    race = {w: sp.Popen(cas(oid, base), cwd=root, env=ENV, stderr=sp.PIPE)
            for w, oid in blobs.items()}
    errors = {w: p.communicate()[1] for w, p in race.items()}
    winners = [w for w, p in race.items() if p.returncode == 0]
    check(len(winners) == 1 and b"cannot lock ref" in b"".join(errors.values()),
          "two local CAS attempts from one predecessor, one accepted")
    winner = winners[0]
    anchor, payload = blobs[winner], plans[winner]
    check(read() == payload and json.loads(read()) == dict(current, writer=winner),
          "cold read, version, open steps, restrictions and order preserved")
    check(rejected(anchor, base) and read() == payload, "replay did not advance ref")
    check(rejected(put(encode(dict(writer="A", next="obsolete"))), base)
          and read() == payload, "former writer using old token refused")

    # Simulate loss of the temporary repository. Retain an external object ID.
    path = root.parent / "checkpoint.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("latest", read())
        archive.writestr("previous", old)
    restored = root.parent / "fresh"
    restored.mkdir()
    git(restored, "init", "-q", "--bare", "--object-format=sha1")

    def restore(data):
        oid = git(restored, "hash-object", "-w", "--stdin", data=data).decode().strip()
        if oid != anchor:
            return False
        git(restored, "update-ref", REF, oid, "0" * 40)
        return True

    with zipfile.ZipFile(path) as archive:
        latest = archive.read("latest")
        check(not restore(archive.read("previous")), "prior archive entry refused")
        check(not restore(latest[:-1]), "truncated checkpoint refused")
        for field in ("sources", "holds", "pending", "writer", "order"):
            modified = json.loads(latest)
            del modified[field]
            check(not restore(encode(modified)), "missing " + field + " refused")
        check(restore(latest) and git(restored, "cat-file", "blob", REF) == payload,
              "archive recovered into empty repository, byte match")
    # Simulated trusted dispatcher. Actor identity is an INPUT, not authentication.
    def submit(actor, expected, new):
        prior = json.loads(git(root, "cat-file", "blob", expected))
        if prior["writer"] != actor:
            return False
        return sp.run(cas(new, expected), cwd=root, env=ENV,
                      capture_output=True).returncode == 0

    other = next(w for w in plans if w != winner)
    check(not submit("A", anchor, base) and not submit(other, anchor, base)
          and read() == payload, "model dispatcher refuses former writer and loser with fresh token")
    next_id = put(encode(dict(current, writer=winner, receipt="ack")))
    check(submit(winner, anchor, next_id) and not submit(winner, anchor, next_id),
          "model dispatcher permits one receipt from winner")
    # Known limitation: a fresh token by itself does not authenticate an actor.
    git(root, "update-ref", REF, base, next_id)
    check(read() == old, "NEGATIVE CONTROL: A with fresh token CAN overwrite, no chat ACL")


if __name__ == "__main__":
    fixture = Path(__file__).with_name("snapshot.json").read_bytes()
    check(hashlib.sha256(fixture).hexdigest() == FIXTURE, "pinned UTF-8 excerpts")
    evidence = json.loads(fixture)
    if len(sys.argv) == 2:
        for item in evidence:
            lines = git(sys.argv[1], "show", item["sha"] + ":" + item["path"]).decode().splitlines()
            check(all(lines[int(n)-1] == v for n, v in item["lines"].items()),
                  item["sha"][:8] + " " + item["path"])
    check("— RISK01" in evidence[3]["lines"]["7"] and
          "— DATA01" in evidence[4]["lines"]["3"], "stale G80 instruction differs from HQ19")
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp) / "copy", evidence)

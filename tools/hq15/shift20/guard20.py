"""Offline L1 transport fixture. Real addresses; no media, model or learner calls.

Refuse promotion on any missing, extra, crossed, stale, cancelled, or changed
record. Local checklist assertions are NOT source material for the reviewers.
"""
import csv
import hashlib
import json
from copy import deepcopy
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMELINE = "c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65"
SRT = "1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c"
FLAC = "a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08"
LANES = ("A", "B")
# Inputs only. The two groups preserve the pause and the delayed answer.
GROUPS = (((615, 618),),
          ((619, 620), (621, 621), (622, 623), (624, 625),
           (626, 627), (628, 629), (630, 634)))
# Frozen, synthetic comparison key. Never added to a request.
KEY = {
    615: ["recollection", "617:precision_open"],
    619: ["question", "repeat:622", "answer:624"],
    621: ["pause", "short_ack:not_agreement"],
    622: ["question", "repeat_of:619", "answer:624"],
    624: ["personal_refusal", "scope:625", "question:619", "repeat:622"],
    626: ["reported_other_methods"],
    628: ["personal_stop", "size_unspecified"],
    630: ["hypothetical", "difficulty_repeated", "634:referent_open"],
}


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(obj):
    return hashlib.sha256(wire(obj).encode()).hexdigest()


def addresses():
    content = (ROOT / "school79/timeline.tsv").read_bytes()
    if hashlib.sha256(content).hexdigest() != TIMELINE:
        raise ValueError("changed timeline")
    index = json.loads((ROOT / "school67/cue_index.json").read_bytes())
    if (index["subtitles"], index["audio"]) != (SRT, FLAC):
        raise ValueError("changed source version")
    tab = list(csv.DictReader(content.decode().splitlines(), delimiter="\t"))
    out = {}
    for n in range(615, 635):
        r = tab[n-1]
        left, right = int(r["start_ms"]), int(r["end_ms"])
        note, begin, end = index["records"][str(n)][:3]
        if (int(r["cue"]), r["school/note"], left, right) != (n, f"67/{note}", begin, end):
            raise ValueError(f"index mismatch at {n}")
        out[n] = [n, left, right, note]
    return out


def plan(data, lane, attempt, *, packed, revision="fixture-v1"):
    if lane not in LANES or type(attempt) is not int or attempt < 1:
        raise ValueError("bad caller")
    result = []
    for group in GROUPS:
        ctx = [data[n] for n in range(group[0][0], group[-1][1]+1)]
        for part in ([group] if packed else [[p] for p in group]):
            # Include the whole layout. A different neighbour can affect a reply.
            req = dict(lane=lane, revision=revision, timeline=TIMELINE, audio=FLAC,
                       srt=SRT, context=ctx, targets=[list(p) for p in part])
            result.append(dict(request=req, request_id=fingerprint(req), attempt=attempt))
    return result


def simulate(requests):
    """Stand-in for independently supplied answers, never evidence of comprehension."""
    return [dict(request_id=q["request_id"], attempt=q["attempt"], lane=q["request"]["lane"],
                 rows=[dict(target=[a,b], facts=KEY[a][:], second_audio="open")
                       for a,b in q["request"]["targets"]]) for q in requests]


class Trial:
    """Single-owner, in-memory acceptance. Compare complete lanes before exposing output."""
    def __init__(self, data):
        self.data = deepcopy(data)
        self.attempt = 0
        self.accepted = None
        self.pending = None

    def begin(self, packed=True):
        if self.pending is not None or self.accepted is not None:
            raise ValueError("duplicate begin")
        self.attempt += 1
        self.pending = {lane: plan(self.data, lane, self.attempt, packed=packed) for lane in LANES}
        return deepcopy(self.pending)

    def cancel(self):
        self.pending = None

    def commit(self, sent, replies):
        if self.pending is None:
            raise ValueError("inactive generation")
        expected, self.pending = self.pending, None
        if wire(sent) != wire(expected):
            raise ValueError("wrong request, order or context")
        if type(replies) is not dict or set(replies) != set(LANES):
            raise ValueError("lane set")
        staged = {}
        for lane in LANES:
            got = replies[lane]
            oracle = simulate(expected[lane])
            if wire(got) != wire(oracle):
                raise ValueError("does not match frozen synthetic checklist")
            staged[lane] = [row for batch in got for row in batch["rows"]]
        self.accepted = wire(staged)
        return self.accepted


def checks():
    if not __debug__:
        raise RuntimeError("run with assertions")
    data = addresses()
    flat = [n for g in GROUPS for a,b in g for n in range(a,b+1)]
    assert flat == list(data) == list(range(615,635))
    assert list(KEY) == [a for g in GROUPS for a,_ in g]
    def reply(sent):
        return {lane:simulate(s) for lane,s in sent.items()}
    def rejects(t,s,r):
        try:
            t.commit(s,r)
        except ValueError:
            assert t.accepted is None
        else:
            raise AssertionError("accepted invalid case")

    base = Trial(data)
    plain = base.begin(False)
    old = base.commit(plain,reply(plain))
    t = Trial(data)
    packed = t.begin()
    correct = reply(packed)
    assert old == t.commit(packed,correct)
    assert not ({x["request_id"] for x in packed["A"]} &
                {x["request_id"] for x in packed["B"]})
    print("synthetic answers only; 20 cue addresses, 8 targets per lane, 2 simulated lanes")
    print("logical envelopes (two lanes):",sum(map(len,plain.values())), "->",sum(map(len,packed.values())),
          "identical projected records; real calls 0")
    counts = {}
    def bad(label,fn):
        t = Trial(data)
        s = t.begin()
        r = reply(s)
        fn(s,r)
        rejects(t,s,r)
        counts[label] = counts.get(label,0)+1

    for lane in LANES:
        other = "B" if lane=="A" else "A"
        bad("missing lane",lambda s,r:r.pop(lane))
        bad("copied lane",lambda s,r:r.update({lane:r[other]}))
        for ix,batch in enumerate(correct[lane]):
            def rows(r):
                return r[lane][ix]["rows"]
            bad("duplicate envelope",lambda s,r:r[lane].append(r[lane][ix]))
            bad("missing envelope",lambda s,r:r[lane].pop(ix))
            bad("wrong revision",lambda s,r:s[lane][ix]["request"].update(revision="old"))
            bad("reversed context",lambda s,r:s[lane][ix]["request"]["context"].reverse())
            bad("wrong attempt type",lambda s,r:r[lane][ix].update(attempt=True))
            for i,row in enumerate(batch["rows"]):
                bad("omission",lambda s,r:rows(r).pop(i))
                bad("duplicate",lambda s,r:rows(r).insert(i,rows(r)[i]))
                bad("extra condition",lambda s,r:rows(r)[i]["facts"].append("mandatory"))
                bad("invented second listener",lambda s,r:rows(r)[i].update(second_audio="verified"))
                bad("address change",lambda s,r:rows(r)[i]["target"].__setitem__(1,0))
                for j in range(len(row["facts"])):
                    bad("lost fact",lambda s,r:rows(r)[i]["facts"].pop(j))
            for i,j in combinations(range(len(batch["rows"])),2):
                def swap(s,r):
                    a,b=rows(r)[i],rows(r)[j]
                    a["facts"],b["facts"]=b["facts"],a["facts"]
                bad("exchanged answers",swap)
    bad("same false number both lanes", lambda s,r:[
        r[l][0]["rows"][0]["facts"].__setitem__(1,"617:exact") for l in LANES])
    print(sum(counts.values()),"bad reply/request trials rejected without partial acceptance:",wire(counts))
    for n in data:
        changed = deepcopy(data)
        changed[n][1] += 1
        fresh = Trial(changed)
        revised = fresh.begin()
        for lane in LANES:
            assert [a["request_id"]!=b["request_id"] for a,b in zip(packed[lane],revised[lane])] == [n<=618,n>=619]
        rejects(fresh,revised,correct)
    print("20 one-address changes: affected envelope invalidated on both lanes; all stale replies rejected")
    t = Trial(data)
    s = t.begin()
    stale = reply(s)
    t.cancel()
    rejects(t,s,stale)
    retry = t.begin()
    rejects(t,retry,stale)
    retry = t.begin()
    assert old == t.commit(retry,reply(retry))
    try:
        t.commit(retry,reply(retry))
    except ValueError:
        assert old==t.accepted
    else:
        raise AssertionError("double commit")
    print("cancel, stale callback after restart, clean retry, repeated commit: passed")
    print("NOT verified: model reasoning, true reviewer independence, media completeness, runtime, crash recovery")

if __name__=="__main__":
    checks()

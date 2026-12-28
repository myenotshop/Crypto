"""Квитанция-кандидат следующего обмена. Чистые функции: без сети, файлов, процессов и часов.
prepare() запускают, пока идёт ожидание ACK. resolve() — после приёмки, на заново прочитанном состоянии.
READY не отправляет ASK и не заменяет смысловую приёмку. Неизвестное = отказ."""
import hashlib, json, re

FIELDS = {  # строгая схема: ни одного поля для свободного текста
    "line": r"ENOT-HM", "prev_id": r"HM-V\d{1,2}-\d{1,5}", "prev_ask": int, "prev_ask_head": r"[0-9a-f]{40}",
    "next_id": r"HM-V\d{1,2}-\d{1,5}", "path": r"курс-транскрипции/[^/\n]{1,120}\.srt", "blob": r"[0-9a-f]{40}",
    "cue_from": int, "cue_to": int, "line_from": int, "line_to": int, "fragment_sha256": r"[0-9a-f]{64}",
    "rules_sha256": r"[0-9a-f]{64}", "digest": r"[0-9a-f]{64}"}
QUOTA_LIMIT, QUOTA_AGE = 0.90, 900

def h(x): return hashlib.sha256(x if isinstance(x, bytes) else json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
def blob_sha(b): return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def digest(c): return h({k: v for k, v in c.items() if k != "digest"})

def cues(data):
    """номер реплики -> (первая строка, последняя строка), строки с единицы"""
    L, out, i = data.decode("utf-8-sig").splitlines(), {}, 0
    while i < len(L):
        if L[i].strip().isdigit() and i + 1 < len(L) and "-->" in L[i + 1]:
            j = i + 2
            while j < len(L) and L[j].strip(): j += 1
            n = int(L[i])
            if n in out: raise ValueError("повтор реплики %d" % n)
            out[n] = (i + 1, j); i = j
        else: i += 1
    return out

def fragment(data, a, b):
    C = cues(data)
    if not (a <= b and all(n in C for n in range(a, b + 1))): raise ValueError("разрыв реплик")
    lo, hi = C[a][0], C[b][1]
    return lo, hi, h("\n".join(data.decode("utf-8-sig").splitlines()[lo - 1:hi]).encode())

def prepare(prev_id, prev_ask, prev_ask_head, prev_to, cue_to, path, data, rules):
    a = prev_to + 1; lo, hi, f = fragment(data, a, cue_to)
    c = dict(line="ENOT-HM", prev_id=prev_id, prev_ask=prev_ask, prev_ask_head=prev_ask_head, next_id=prev_id.rsplit("-", 1)[0] + "-%d" % a,
             path=path, blob=blob_sha(data), cue_from=a, cue_to=cue_to, line_from=lo, line_to=hi, fragment_sha256=f, rules_sha256=h(rules))
    c["digest"] = digest(c); return c

def _prs(s, kind, i): return [p for p in s["prs"] if p["title"].strip() == "ENOT-HM-%s %s" % (kind, i)]
def _pair(c, s):
    a, b = _prs(s, "ASK", c["prev_id"]), _prs(s, "ACK", c["prev_id"])
    return (a[0], b[0]) if len(a) == len(b) == 1 else (None, None)

def c_digest(c, s): return c["digest"] == digest(c)
def c_sealed(c, s):  # время наблюдения квитанции даёт внешняя сторона, не сама квитанция
    t = s["observed"].get(digest(c)); acks = [p["created"] for p in _prs(s, "ACK", c["prev_id"])]
    return t is not None and all(t < x for x in acks)
def c_events(c, s): return len(s["prs"]) == len({p["n"] for p in s["prs"]}) and {p["n"] for p in s["prs"]} == set(range(s["first_pr"], s["last_pr"] + 1))
def c_pair(c, s):
    a, b = _pair(c, s)
    return bool(a) and a["n"] == c["prev_ask"] and a["head"] == c["prev_ask_head"] and a["created"] < b["created"] and \
        a["ref"] == "enot-hm-ask-" + c["prev_id"] and all(p["user"] == "myenotshop" and p["same_repo"] and p["base"] == "main" for p in (a, b))
def c_accepted(c, s):  # приёмка смысла остаётся за участницей: читается только её готовый итог
    r = s["results"].get(c["prev_id"]); acks = _prs(s, "ACK", c["prev_id"])
    return bool(r) and r["status"] == "accepted" and r["ask_head"] == c["prev_ask_head"] and [p["head"] for p in acks] == [r["ack_head"]]
def c_unique(c, s): return not any(c["next_id"] in (p["title"] + " " + p["ref"]).replace("enot-hm-ask-", " ").split() for p in s["prs"]) and c["next_id"] not in s["results"] and c["next_id"] not in s["branches"]
def c_parallel(c, s): return not [p["n"] for p in s["prs"] if p["title"].startswith("ENOT-HM-ASK ") and p["title"].split()[-1] not in s["results"]
                                  and p["title"].split()[-1] not in (c["prev_id"], c["next_id"])]
def c_source(c, s):
    d = s["sources"].get(c["path"])
    return d is not None and blob_sha(d) == c["blob"] and fragment(d, c["cue_from"], c["cue_to"]) == (c["line_from"], c["line_to"], c["fragment_sha256"])
def c_rules(c, s): return s["rules"] is not None and h(s["rules"]) == c["rules_sha256"]
def c_continuity(c, s): return s["prev_to"] is not None and c["cue_from"] == s["prev_to"] + 1 and c["next_id"] == "%s-%d" % (c["prev_id"].rsplit("-", 1)[0], c["cue_from"])
def c_pause(c, s): return s["paused"] is False
def c_quota(c, s):
    q = s["quota"]; return q is not None and 0 <= q["used"] < QUOTA_LIMIT and 0 <= s["now"] - q["at"] <= QUOTA_AGE
CHECKS = dict(digest=c_digest, sealed=c_sealed, events=c_events, pair=c_pair, accepted=c_accepted, unique=c_unique, parallel=c_parallel,
              source=c_source, rules=c_rules, continuity=c_continuity, pause=c_pause, quota=c_quota)

def schema_ok(c):
    return isinstance(c, dict) and set(c) == set(FIELDS) and all(
        (type(c[k]) is int and c[k] > 0) if t is int else (type(c[k]) is str and re.fullmatch(t, c[k]) is not None) for k, t in FIELDS.items())

def resolve(c, s):
    if not schema_ok(c): return dict(status="REFUSED", why=["schema"])
    why = []
    for name, f in CHECKS.items():
        try: ok = f(c, s) is True
        except Exception: ok = False
        if not ok: why.append(name)
    return dict(status="REFUSED", why=why) if why else dict(status="READY", why=[])

def naive(c, s):
    """сравнение: заготовку отправляют, как только виден ACK"""
    return bool(_prs(s, "ACK", c.get("prev_id", ""))) if isinstance(c, dict) else False

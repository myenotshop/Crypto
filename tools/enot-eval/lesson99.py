"""Offline scorer for a frozen lesson exam. Never starts training or unlocks lessons."""
import json
import sys
from pathlib import Path

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def label(x):
    return type(x) is str and x.strip() == x and bool(x)

def unique_pairs(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON field")
    return obj

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)

def score(plan, run):
    """An external reviewer verifies source coverage, holdout provenance and freeze."""
    for key in ("lesson", "source", "rubric", "exam", "model"):
        require(label(plan[key]) and plan[key] == run[key], "wrong " + key)
    require(set(run) == {"lesson","source","rubric","exam","model","answers"}, "run fields")
    skills = plan["skills"]
    require(type(skills) is list and skills and all(label(s) for s in skills)
            and len(skills) == len(set(skills)), "skill list")
    counts = {s:[0,0] for s in skills}
    require(type(plan["cases"]) is list and plan["cases"], "empty exam")
    expected = {}
    disputed = {}
    omitted = {s:0 for s in skills}
    for case in plan["cases"]:
        key = case["episode"]
        require(label(key) and key not in expected, "repeated episode")
        targets = case["expected"]
        unclear = case.get("unresolved", {})
        require(type(targets) is dict and type(unclear) is dict and (targets or unclear)
                and (targets.keys() | unclear.keys()) <= counts.keys()
                and not (targets.keys() & unclear.keys())
                and all(label(reason) for reason in unclear.values()), "invalid reference")
        expected[key] = {}
        for skill, target in targets.items():
            options = [target] if label(target) else target
            require(type(options) is list and options and all(label(v) for v in options)
                    and len(set(options)) == len(options), "invalid options")
            expected[key][skill] = options
        disputed[key] = unclear
        for skill in unclear:
            omitted[skill] += 1
    minima = plan.get("minimum", {})
    require(type(minima) is dict and minima.keys() <= counts.keys()
            and all(type(n) is int and n > 0 for n in minima.values())
            and all(not n or s in minima for s,n in omitted.items()), "missing or invalid minimum")
    answers = run["answers"]
    require(type(answers) is dict and answers.keys() <= expected.keys(), "unknown episode")
    errors, review = [], []
    for key, targets in expected.items():
        got = answers.get(key,{})
        require(type(got) is dict and got.keys() <= (targets.keys() | disputed[key].keys()),
                "unmatched output")
        for skill, reason in disputed[key].items():
            review.append(dict(episode=key, skill=skill, reason=reason, answer=got.get(skill)))
        for skill, options in targets.items():
            ok = got.get(skill) in options
            counts[skill][0] += int(ok)
            counts[skill][1] += 1
            if not ok:
                errors.append([key,skill,"missing" if skill not in got else "wrong"])
    shortfall = {s: minima.get(s,1)-n for s,(_,n) in counts.items() if n < minima.get(s,1)}
    require(all(n or omitted[s] for s,(_,n) in counts.items()), "untested skill")
    good = lambda hit,n: n > 0 and 100*hit >= 99*n
    total = [sum(v) for v in zip(*counts.values())]
    passed = not shortfall and good(*total) and all(good(*v) for v in counts.values())
    return dict(status="score_met_review_required" if passed else "blocked",
                review=review,shortfall=shortfall,
                by_skill={s:dict(correct=h,total=n,unresolved=omitted[s],met=good(h,n) and s not in shortfall) for s,(h,n) in counts.items()},
                correct=total[0],total=total[1],errors=errors)

if __name__ == "__main__":
    try:
        require(len(sys.argv)==3, "lesson99.py reference.json first_answers.json")
        result = score(read(sys.argv[1]),read(sys.argv[2]))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        print(json.dumps(dict(status="blocked",reason=str(exc)),ensure_ascii=False))
        sys.exit(2)
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    sys.exit(0 if result["status"]=="score_met_review_required" else 1)

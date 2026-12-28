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
    for case in plan["cases"]:
        key = case["episode"]
        require(label(key) and key not in expected, "repeated episode")
        targets = case["expected"]
        require(type(targets) is dict and targets and targets.keys() <= counts.keys()
                and all(label(v) for v in targets.values()), "invalid reference")
        expected[key] = targets
    answers = run["answers"]
    require(type(answers) is dict and answers.keys() <= expected.keys(), "unknown episode")
    errors = []
    for key, targets in expected.items():
        got = answers.get(key,{})
        require(type(got) is dict and got.keys() <= targets.keys(), "unmatched output")
        for skill, target in targets.items():
            ok = target == got.get(skill)
            counts[skill][0] += int(ok)
            counts[skill][1] += 1
            if not ok:
                errors.append([key,skill,"missing" if skill not in got else "wrong"])
    require(all(n for _,n in counts.values()), "untested skill")
    good = lambda hit,n: 100*hit >= 99*n
    total = [sum(v) for v in zip(*counts.values())]
    passed = good(*total) and all(good(*v) for v in counts.values())
    return dict(status="score_met_review_required" if passed else "blocked",
                by_skill={s:dict(correct=h,total=n,met=good(h,n)) for s,(h,n) in counts.items()},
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

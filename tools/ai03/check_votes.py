"""AI03 c684c6cb: compare per-episode votes on frozen first answers."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as bench


def trial(frozen=None, inject=False):
    # Only the first run starts AI02. Replays require the same input sequence.
    original = bench.answer
    entries = [] if frozen is None else [json.loads(x) for x in frozen.splitlines()]
    n_first = 0
    trace = {}
    episodes = [row[0] for row in bench.cases()]
    schedule = iter((stage, ep, label)
                    for stage in ('on+A', 'on+B', 'on+AB')
                    for ep in episodes for label in stage[3:])

    def respond(p):
        nonlocal n_first
        assert not trace
        if frozen is None:
            out = original(p)
        else:
            item = entries[n_first]
            assert item['input'] == p
            out = item['answer']
        n_first += 1
        return out

    def observe(label, fn):
        def vote(p):
            assert n_first == 144
            if not trace:
                assert len((Path(d) / 'first.jsonl').read_bytes().splitlines()) == 144
            stage, ep, expected = next(schedule)
            assert expected == label
            raw = fn(p)
            # Deliberate fault in the test harness, not an observed model error.
            if inject and stage == 'on+A' and ep in ('0-0-full', '0-1-full'):
                raw = not raw
            trace[stage, ep, label] = (bench.encode(p), raw)
            return raw
        return vote

    with TemporaryDirectory() as d, patch.object(bench, 'answer', respond), \
            patch.object(bench, 'exact', observe('A', bench.exact)), \
            patch.object(bench, 'strict', observe('B', bench.strict)):
        summary, calls, journal = bench.run(Path(d))
    assert next(schedule, None) is None and len(trace) == 144
    saved = [json.loads(row) for row in journal.splitlines()]
    assert len(saved) == 144
    on = {row['ep']: row for row in saved if row['stage'] == 'on'}
    assert list(on) == episodes
    decisions = {}
    for (stage, ep, label), (payload, _) in trace.items():
        assert payload == bench.encode(on[ep]['input'])
        action = on[ep]['answer']['action']
        votes = tuple(trace[stage, ep, k][1] for k in stage[3:])
        if action in ('mark', 'candidate') and not all(votes):
            action = 'abstain'
        decisions[stage, ep] = (votes, action)
    assert len(decisions) == 108
    for counts in summary.values():
        del counts['max_ms']  # timing is bounded in run(), not a replay key
    return journal, calls, summary, decisions


if __name__ == '__main__':
    baseline = trial()
    assert trial(baseline[0]) == baseline
    perturbed = trial(baseline[0], inject=True)
    assert baseline[:3] == perturbed[:3]  # previous test + aggregate metrics
    before, after = baseline[3], perturbed[3]
    differences = {key: (before[key][1], after[key][1])
                   for key in before if before[key] != after[key]}
    assert differences == {
        ('on+A', '0-0-full'): ('mark', 'abstain'),
        ('on+A', '0-1-full'): ('abstain', 'mark'),
    }
    print('Clean replay matched 108/108. Injected differences:', differences)

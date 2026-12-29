"""Offline R1 transition checks. Read fixed inputs as bytes only, never import the pilot."""
import ast
import base64
import hashlib
import io
import itertools
from pathlib import Path
import sys
import zipfile


def require(value, message):
    if not value:
        raise ValueError(message)


def fixed(path, digest):
    data = Path(path).read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, 'wrong revision or line endings')
    return data


def check_sources(old, new, cmd):
    before = fixed(old, 'fda6ac0dbcd87e006f59816069f40412c900163b3f65f7531b0b8b7953e7f7a1')
    after = fixed(new, 'b5aa277b7d4252defd87a3b8bfb6fb1b4431ebb17be48f41718919341c338d90')
    app = fixed(cmd, '69cfe115c4b2da0d3c482aa3e1e05035efe31553845350ad73b5f0265ee76316')
    encoded = app.split(b'PACK="""', 1)[1].split(b'"""', 1)[0]
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(b''.join(encoded.split()), validate=True))) as archive:
        require(archive.testzip() is None and len(set(archive.namelist())) == 19
                and len(archive.namelist()) == 19, 'module inventory')
        require(archive.read('engine.py') == after, 'embedded engine mismatch')
    tree = ast.parse(after)
    choose = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == 'choose')
    added = choose.body.pop(-4)
    require(isinstance(added, ast.For) and 'selected.update((i - 1, i))' in ast.unparse(added),
            'unexpected selection change')
    layout = next(n for n in tree.body if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == 'LAYOUT')
    require(layout.value.value == 'L1-15pulse-r1', 'missing partition')
    layout.value.value = 'L1-15pulse'
    require(ast.dump(tree) == ast.dump(ast.parse(before)), 'other engine changes')


def validate_transition(old, new, count, expected, primary):
    require(new == sorted(set(new)) and new[0] == 0 and new[-1] == count - 1, 'timeline')
    require(set(old) <= set(new), 'missing previous evidence')
    require(expected == [cue for group in primary for cue in group], 'cue order or content')


def probes():
    # Two synthetic changes in one five-second silent interval. Frame 3 wins
    # the old peak. The two changes differ too much to be a paired pulse.
    hits = 0
    for left, magnitude, right in itertools.product((0, .009, .01), (.149, .15, .151), (0, .009, .01)):
        scores = [0.0]*40
        scores[3] = .7
        scores[23:26] = [left, magnitude, right]
        picks = {0, 3, 39}
        for j in range(1,39):
            if scores[j] >= .15 and max(scores[j-1], scores[j+1]) < .01:
                picks.update([j-1, j])
        validate_transition([0, 3, 39], sorted(picks), 40, [], [])
        hits += {23,24} <= picks
    require(hits == 8, 'threshold grid')
    cues = [(n, n//2, str(n)) for n in range(1,2325)]
    prior, current = [0,3,39], [0,3,23,24,39]
    for cut in range(len(cues)+1):
        validate_transition(prior, current, 40, cues, [cues[:cut], cues[cut:]])
    for picks, group in (([0,23,24,39], cues), (current[:-1], cues), (current, cues[:-1]),
                         (current, cues[::-1]), (current, cues[:1]+cues), (current, [(1,0,'x')]+cues[1:])):
        try:
            validate_transition(prior, picks, 40, cues, [group])
        except ValueError:
            continue
        raise AssertionError('mutation missed')
    print('27 synthetic neighborhoods, 8 pairs, 2325 partitions, 6 mutations caught')


if __name__ == '__main__':
    check_sources(*sys.argv[1:])
    probes()

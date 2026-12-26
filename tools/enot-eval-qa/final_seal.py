"""Exercise disclosure publication on disposable profiles, one writer at a time."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, sys.argv[1])
import case_desktop as d


def tree(home):
    return {p.relative_to(home): (p.read_bytes(), p.stat().st_mtime_ns)
            if p.is_file() else None for p in home.rglob('*')}


def write(s, name, cut):
    link, unlink = os.link, os.unlink
    published = None
    targets = {s.receipts/name/'outcome': 'receipt',
               s.disclosures/name/'complete': 'seal'}

    def publish(source, target, **kw):
        nonlocal published
        stage = targets.get(Path(target))
        if stage and cut == 'before-' + stage:
            os._exit(83)
        link(source, target, **kw)
        if stage:
            published = stage
            if cut == 'after-' + stage:
                os._exit(83)

    def cleanup(*args, **kw):
        unlink(*args, **kw)
        if published and cut == 'unlink-' + published:
            os._exit(83)

    with patch.object(os, 'link', publish), patch.object(os, 'unlink', cleanup):
        s.reveal(name)
        if cut == 'returned':
            os._exit(83)


def verify(s, name, other, cut):
    old = tree(s.home)
    receipt = s.receipts/name/'outcome'
    seal = s.disclosures/name/'complete'
    done = seal.exists()
    assert done == (cut in ('after-seal', 'unlink-seal', 'returned', 'control'))
    assert receipt.exists() == (cut != 'before-receipt')
    if done:
        guarded = (receipt.parent/d.LEGACY_GUARD).exists()
        assert seal.read_bytes() == (b'legacy-started\n' if guarded else b'') + receipt.read_bytes()
    with patch.object(d.case, '_world') as future, patch.object(d.case, 'reveal') as calculate:
        try:
            outcome = s.read(name)[1]
        except ValueError as exc:
            state = str(exc)
        else:
            assert done and outcome == json.loads(receipt.read_bytes())[1] and outcome
            state = 'readable'
        assert (state == 'readable') == (done and (sys.argv[2] == 'fixed' or cut in ('returned','control')))
        try:
            s.reveal(name)
        except ValueError:
            pass
        else:
            raise AssertionError('second disclosure')
        assert s.read(other)[1] is None and old == tree(s.home)
        future.assert_not_called()
        calculate.assert_not_called()
    assert s.reveal(other)
    print(cut, done, state, flush=True)


def run(root):
    seed = d.Episodes(root/'seed')
    name, other = seed.new(), seed.new()
    if sys.argv[3] == 'legacy':
        p = seed.receipts/name/'plan'
        p.write_bytes(d.as_bytes(json.loads(p.read_bytes())[:3]))
    initial = tree(seed.home)
    for cut in ('before-receipt','after-receipt','unlink-receipt','before-seal',
                'after-seal','unlink-seal','returned','control'):
        home = root/cut
        shutil.copytree(seed.home, home)
        args = [sys.executable, '-B', '-I', __file__, *sys.argv[1:], str(home), name, other, cut]
        code = subprocess.call(args + ['write'])
        assert code == (0 if cut == 'control' else 83), (cut, code)
        after = tree(home)
        assert all(after[k] == v for k,v in initial.items())
        subprocess.check_call(args + ['verify'])


if __name__ == '__main__':
    assert __debug__ and sys.argv[2] in ('fixed','original') and sys.argv[3] in ('current','legacy')
    if len(sys.argv) == 4:
        with TemporaryDirectory() as tmp:
            run(Path(tmp))
    else:
        home, name, other, cut, action = sys.argv[4:]
        if action == 'write':
            write(d.Episodes(home), name, cut)
        else:
            verify(d.Episodes(home), name, other, cut)


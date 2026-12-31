"""Read-only archive audit. Requires the MODEL28 patch on the pinned temporary copy."""
from pathlib import Path
from hashlib import sha256
import contextlib
import io
import runpy

if not __debug__:
    raise RuntimeError('checks require assertions')

BASE = Path(__file__).resolve().parent
TOPICS = (('adding', 603, 634), ('correction', 2017, 2068),
          ('engulfing', 2092, 2115), ('visibility', 2287, 2308))


def require(flag):
    if not flag:
        from bundle import Incomplete
        raise Incomplete('incomplete or inconsistent historical topic')


def matches(value, ref):
    if type(value) is not type(ref):
        return False
    if type(ref) is tuple:
        return len(value) == len(ref) and all(matches(a, b) for a, b in zip(value, ref))
    return value == ref


def open_archive():
    path = BASE/'witness.py'
    if sha256(path.read_bytes()).hexdigest() != 'b28d91ace19d9545b2b7f0e51ac8b374e0d92c873311dc0a9fa03e663ff676d5':
        raise RuntimeError('expected MODEL28 witness.py after git apply in a clean copy')
    with contextlib.redirect_stdout(io.StringIO()):
        witness = runpy.run_path(str(path))
    from bundle import address, read, Incomplete
    require(sha256(repr(TOPICS).encode()).hexdigest() ==
            '3065eaeb1967cc94af3caaaf0ddcecd638b7e0d2474b5b2daa4b6d102990b82b')

    # All four sources already checked by the patched witness: SRT, independent
    # timeline, 1507 archived responses, and 378 spans against request digests.
    cues = witness['frozen_cues']
    spans = witness['frozen_spans']
    records = dict(witness['archive'])
    require((len(cues), len(spans), len(records)) == (2324, 378, 1507))

    def restore(side, lo, hi):
        ids = tuple(i for i, (a,b) in enumerate(spans, 1) if a <= hi and b >= lo)
        keys = tuple(k for i in ids for k in address(records, side, i))
        data = read(records, keys, tuple(records[k] for k in keys))
        return side, lo, hi, cues[lo-1:hi], ids, keys, data

    # Materialize the immutable comparison pool. Receiving never consults the live producer.
    pool = tuple((name, side, restore(side, lo, hi))
                 for name, lo, hi in TOPICS for side in 'AB')
    require(len(pool) == 8)
    live = witness['m']['w']
    current = {name:(a,b) for name,a,b in TOPICS}

    def verify(topic, side, received):
        require(type(topic) is str and type(side) is str)
        for name, s, ref in pool:
            if (topic,side) == (name,s):
                require(matches(received, ref))
                return True
        raise Incomplete('unknown scope')

    def issue(topic, side):
        require(type(topic) is str and type(side) is str)
        try:
            lo, hi = current[topic]
            packet = live['get'](side, lo, hi)
            live['verify'](packet, side, lo, hi, True)
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise Incomplete('invalid live reference') from exc
        verify(topic, side, packet)
        return packet
    return issue, verify

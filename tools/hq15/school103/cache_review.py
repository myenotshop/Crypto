"""L1, instructor only. Read existing local data. No network, extraction or output files."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat

VIDEO = '01d17cd1b82328fad1473c151c332d95883a03cdb645a5ead19b42fc5ab02581'
SRT = 'c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c'
MAP = 'c5487b427a6976fd5ae4df6af5d572f51670bdaa6f45d9a2f4ecfbf85f3822cf'
COUNT = 411614
TARGETS = (245723, 264071, 298064, 298292)
GAPS = ((274026, 274155), (294380, 294509), (294693, 294800),
        (286006, 286073), (384886, 384941), (385126, 385228))
LIMIT = 450 * 1024**2


class Invalid(ValueError):
    pass


def check(ok, message):
    if not ok:
        raise Invalid(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(p, folder=False):
    check('..' not in p.parts and not p.drive.startswith('\\\\'), 'local paths only')
    for node in (*reversed(p.absolute().parents), p.absolute()):
        info = node.lstat()
        check(not stat.S_ISLNK(info.st_mode) and
              not getattr(info, 'st_file_attributes', 0) & 0x400, 'link or reparse point')
    check((stat.S_ISDIR if folder else stat.S_ISREG)(info.st_mode), 'wrong entry type')
    return info


def locate():
    root = Path(os.environ['LOCALAPPDATA'])/'EnotL1-015'/'EnotQuick'/VIDEO[:24]
    regular(root, True)
    options = [x for x in root.iterdir() if re.fullmatch('[a-f0-9]{18}', x.name)]
    check(len(options) == 1, 'expected exactly one cache')
    return options[0]


def read(p):
    check(0 < regular(p).st_size <= 32 * 1024**2, 'unexpected file size')
    return p.read_bytes()


def pairs(items):
    data = dict(items)
    check(len(items) == len(data), 'duplicate field')
    return data


def name(n):
    return f'f{n:08d}.png'


def signature(times, hashes):
    entries = [[n, times[n], hashes[name(n)]] for n in sorted(times)]
    return sha(json.dumps(entries, separators=(',', ':')).encode('ascii'))


def scan(raw, picks):
    rows = iter(raw.splitlines())
    check(next(rows, None) == b'frame,time_s,mafd_percent', 'timeline header')
    windows = {g: [] for g in GAPS}
    first, last = min(a for a,_ in GAPS), max(b for _,b in GAPS)
    prev = -1
    n = -1
    for n, line in enumerate(rows):
        frame, clock, metric = line.split(b',')
        t, change = float(clock), float(metric)
        check(str(n).encode() == frame and 0 <= t <= 6860.234 and prev <= t and
              0 <= change <= 100, 'timeline row')
        prev = t
        if n in picks:
            check((t, change) == picks[n], 'pick vs timeline')
        if first < n < last:
            for (left, right), points in windows.items():
                if left < n < right:
                    points.append((change, n, round(t * 1000)))
    check(n + 1 == COUNT, 'timeline length')
    peaks = {}
    for (left, right), points in windows.items():
        check(left in picks and right in picks and len(points) == right-left-1 and
              not any(i in picks for _, i, _ in points), 'window boundaries')
        top = max(x[0] for x in points)
        peaks[left, right] = top, [(i, ms) for x, i, ms in points if x == top]
    return peaks


def review(root, targets=TARGETS):
    regular(root, True)
    receipt = json.loads(read(root/'receipt.json'), object_pairs_hook=pairs)
    hashes = receipt['hashes']

    def checked(file):
        raw = read(root/file)
        check(sha(raw) == hashes[file], 'receipt mismatch')
        return raw

    meta = json.loads(checked('lesson.json'), object_pairs_hook=pairs)
    key = meta['key']
    check(re.fullmatch('[a-f0-9]{64}', key) and key == receipt['key'] and
          root.name == key[:18] and meta['source_sha256'] == VIDEO and
          meta['count'] == COUNT and meta['frame_base'] == 0, 'wrong cache')
    check(sha(checked('subtitles.srt')) == SRT, 'caption digest')
    picks = {}
    for row in meta['picks']:
        n, t, x = row['i'], row['t'], row['change']
        check(type(n) is int and n not in picks and 0 <= n < COUNT and
              type(t) in (float, int) and type(x) in (float, int) and
              math.isfinite(t) and math.isfinite(x), 'invalid pick')
        picks[n] = t, x
    times = {n: round(t*1000) for n, (t, _) in picks.items()}
    check(len(times) == 16673 and signature(times, hashes) == MAP, 'map vs 00 and v2')
    peaks = scan(checked('timeline.csv'), picks)
    result = []
    for n in targets:
        try:
            checked(name(n))
            status = 'MATCH'
        except FileNotFoundError:
            status = 'MISSING'
        except (Invalid, OSError):
            status = 'UNVERIFIED'
        result.append((n, times[n], status))
    return result, peaks


def snapshot(root, original, limit):
    regular(root, True)
    files = [original]
    for i in range(1, 9):
        parent = root/f'L1-{i:02d}-of-08'
        regular(parent, True)
        check([x.name for x in parent.iterdir()] == ['video.bin'], 'part folder contents')
        files.append(parent/'video.bin')
    stats = [regular(p) for p in files]
    check(len({(s.st_dev, s.st_ino) for s in stats}) == 9, 'reused file')
    check(all(s.st_size == limit for s in stats[1:8]) and
          0 < stats[8].st_size <= limit and
          stats[0].st_size == sum(s.st_size for s in stats[1:]), 'length mismatch')
    return {p: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns) for p, s in zip(files, stats)}


def compare(root, original, limit=LIMIT, expected=VIDEO):
    before = snapshot(root, original, limit)
    digest = hashlib.sha256()
    total = 0
    with original.open('rb') as src:
        for i, path in enumerate(list(before)[1:], 1):
            with path.open('rb') as part:
                while block := part.read(4 * 1024**2):
                    check(block == src.read(len(block)), f'different bytes in part {i}')
                    digest.update(block)
                    total += len(block)
            print(f'checked {i}/8', flush=True)
        check(not src.read(1) and total == before[original][2], 'unexpected end')
    check(digest.hexdigest() == expected, 'wrong video digest')
    check(before == snapshot(root, original, limit), 'files changed')
    return total


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='mode', required=True)
    sub.add_parser('cache').add_argument('folder', type=Path, nargs='?')
    video = sub.add_parser('compare')
    video.add_argument('unpacked', type=Path)
    video.add_argument('original', type=Path)
    opts = cli.parse_args()
    try:
        if opts.mode == 'compare':
            size = compare(opts.unpacked, opts.original)
            print('VIDEO MATCH', size, 'bytes')
            return 0
        rows, peaks = review(opts.folder or locate())
        print('16673 addresses verified, only 4 PNG requested')
        for n, ms, status in rows:
            print(name(n), ms, 'ms', status)
        for bounds, (peak, points) in peaks.items():
            print(*bounds, 'interior peak MAFD', peak, 'ties', len(points),
                  'first (frame,ms)', points[0], 'last', points[-1])
        return 0 if all(x == 'MATCH' for _, _, x in rows) else 1
    except Invalid as exc:
        print('NOT VERIFIED', exc)
    except (OSError, LookupError, ValueError, TypeError, OverflowError, RecursionError):
        print('NOT VERIFIED: missing or invalid input')
    return 2


if __name__ == '__main__':
    raise SystemExit(main())

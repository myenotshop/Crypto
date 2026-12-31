"""Две отметки одного момента: полный перебор на неизменном движке.

python3 -B contract.py ПУТЬ/tools/ui02/source/tools/enot-eval     версия 66920ceb
"""
from collections import Counter
from dataclasses import replace
import hashlib
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ENGINE = Path(sys.argv[1]).resolve()
PINS = {'listing_radar.py': '660efd4460ceada5c3b156c7b004954eef67fceb82718a67cbdce1e86c29eb31',
        'test_listing_radar.py': 'f294c7ca574236ef337eeff83531d42b585d60350145e248579a1fa6d949caf5'}
for name, digest in PINS.items():
    if hashlib.sha256((ENGINE / name).read_bytes()).hexdigest() != digest:
        raise SystemExit('Другая версия движка: ' + name)
sys.path.insert(0, str(ENGINE))
import entry_eligibility as entry
import listing_radar as lr
import test_listing_radar as fx

M, D, NEW, OTHER = fx.FIRST, fx.D, fx.NEW, 'TEST-E#1'
A, END = M.at_ms, M.deadline_ms
PLAN = replace(fx.PLAN, initial=(D,), moments=(M,))
KEY = lr.pin(PLAN)
# Порядок номеров — порядок объявления, время действия от него не зависит.
STORIES = {(): 'пусто', (('delist', D),): 'снята', (('list', OTHER),): 'новая',
           (('delist', D), ('list', NEW)): 'перевыпуск', (('list', OTHER), ('delist', D)): 'новая и снята'}


def worlds():
    for story in STORIES:
        for times in product((A - 1, A, A + 1), repeat=len(story)):
            if [k for k, _ in story] == ['delist', 'list'] and times[0] > times[1]:
                continue                                    # новый выпуск при живом старом невозможен
            yield [(n, kind, uid, t) for n, ((kind, uid), t) in enumerate(zip(story, times), 1)]


def truth(world):
    live = {D}
    for _, kind, uid, t in world:
        if t <= A:
            live = live | {uid} if kind == 'list' else live - {uid}
    return sorted(live)


def ask(messages):
    """Ответ движка: подтверждённый состав или None и допуск по каждой монете."""
    messages = sorted(messages, key=lambda r: r['got_ms'])
    try:
        with TemporaryDirectory() as tmp:
            row, = lr.resolve(PLAN, KEY, fx.capture(Path(tmp), PLAN, KEY, messages))
        events, marks, _ = lr._read(PLAN, messages, END)
    except ValueError:
        return None, {}
    says = {}
    for uid in (D, NEW, OTHER):
        try:
            says[uid] = entry.verdict(PLAN.initial, events, marks, uid, A)[0]
        except ValueError:
            says[uid] = 'unproven'
    return row['actual'], says


def sweep():
    out = {'честный': Counter(), 'нечестный': Counter()}
    for world in worlds():
        real = truth(world)
        least = max([n for n, _, _, t in world if t <= A], default=0)
        for lasts in product(range(len(world) + 1), repeat=2):
            side = out['честный' if min(lasts) >= least else 'нечестный']
            for got in product((A, END, None), repeat=len(world)):
                feed = [fx.change(n, k, u, t, g) for (n, k, u, t), g in zip(world, got) if g]
                feed += [dict(fx.mark(M, last), got_ms=A + 10 + i) for i, last in enumerate(lasts)]
                roster, says = ask(feed)
                wrong = roster is not None and roster != real
                # Допуск ошибочен, если уверенный ответ противоречит правде.
                slip = any(v != 'unproven' and (v == 'allowed') != (u in real) for u, v in says.items())
                stop = lasts[0] != lasts[1]                 # правило обёртки 30.12
                side['случаев'] += 1
                side['состав подтверждён'] += roster is not None
                side['ложный состав'] += wrong
                side['ложный допуск'] += slip
                side['верное закрыла бы обёртка'] += roster is not None and not wrong and stop
                side['ложное поймала бы обёртка'] += wrong and stop
    return {k: dict(v) for k, v in out.items()}


def receipts():
    """Правка отметки при сохранённом снаружи отпечатке журнала."""
    done = Counter()
    first, second = (dict(fx.mark(M, n), got_ms=A + 10 + i) for i, n in enumerate((0, 2)))
    for bad in ([second], [first], [], [dict(first, last=1), second], [first, dict(second, last=0)], [first, dict(second, got_ms=A + 12)]):
        with TemporaryDirectory() as tmp:
            good = fx.capture(Path(tmp), PLAN, KEY, [first, second])
            lr.resolve(PLAN, KEY, good)
            good.path.write_bytes(lr.as_bytes(bad))
            try:
                lr.resolve(PLAN, KEY, good)
                done['принято'] += 1
            except ValueError as e:
                done[str(e)] += 1
    return dict(done)


if __name__ == '__main__':
    result = dict(sweep=sweep(), receipts=receipts())
    print(json.dumps(result, ensure_ascii=False, indent=1))
    good, bad = result['sweep']['честный'], result['sweep']['нечестный']
    sys.exit(not (good['ложный состав'] == good['ложный допуск'] == 0 < bad['ложный состав']
                  and result['receipts'] == {'Listing journal changed': 6}))

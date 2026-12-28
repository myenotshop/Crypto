"""Read-only comparison of two explicitly named history copies: visible IDs and stages.

Two sequential catalog observations, not a transaction. A difference is not a
proven deletion and equality is not proven completeness. Nothing is chosen,
merged, restored or written to either source. Laboratory tool, not in the ZIP.
"""
import contextlib, importlib.util, io, json, os, sys, tempfile
from pathlib import Path

_spec = importlib.util.spec_from_file_location('history_catalog', Path(__file__).with_name('history_catalog.py'))
c = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c)

ROLES = ('reference', 'current')
STAGES = {'совместимый план': 'plan', 'проверенный результат': 'result', 'проверенный отказ': 'refusal'}
BROKEN = {'повреждённая': 'damaged', 'неполная': 'incomplete'}
LIMIT = ('Сравнены только видимые ID и стадии двух последовательных наблюдений. Отличие не доказывает удаление, '
         'потерю или причину. Контрольная копия сама может быть неполной. Одинаковое наблюдение не доказывает '
         'полноту или одинаковое содержимое')


class Refused(Exception):
    pass


def view(row):
    """What one catalog row supports. A stage needs reader evidence; structure is only a hint."""
    fits = [k for k in row['kits'] if k['state'] in STAGES]
    stages = {STAGES[k['state']] for k in fits}
    whole = row['record'] == 'целая'
    return dict(stage=stages.pop() if len(stages) == 1 else None,
                confidence='ambiguous' if len(fits) > 1 else 'confirmed' if fits
                else BROKEN.get(row['record'], 'unconfirmed'),
                structure=row['detail'] if whole else None,
                reason=None if whole or fits else row['detail'],
                refusal=sorted({k['raw']['refusal'] for k in fits if k['raw']['refusal']}),
                candidates=sorted(k['sha'] for k in fits))


def compare(reference, current):
    old, new = ({r['id']: view(r) for r in rows} for rows in (reference, current))
    if len(old) != len(reference) or len(new) != len(current):
        raise Refused('Повторный ID в ответе каталога')
    common = []
    for name in sorted(old.keys() & new.keys()):
        a, b = old[name], new[name]
        moved = a['stage'] and b['stage'] and a['stage'] != b['stage']
        common.append(dict(id=name, observed='stage_differs' if moved else 'evidence_differs' if a != b else 'same',
                           stages=f"{a['stage']}→{b['stage']}" if moved else None, reference=a, current=b))
    return dict(only_reference=[dict(id=n, **old[n]) for n in sorted(old.keys() - new.keys())],
                only_current=[dict(id=n, **new[n]) for n in sorted(new.keys() - old.keys())],
                common=common)


def observe(role, home, specs):
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        code = c.main(home, specs, closed=True)
    out = json.loads(stream.getvalue())
    if code != 0 or out['observed_same'] is not True:
        raise Refused(f'Источник {role} не проверен или изменился')
    # A kit lost between the two observations would look like lost evidence.
    if any(k['state'] == 'комплект не опознан' for r in out['episodes'] for k in r['kits']):
        raise Refused('Комплект изменился во время сверки')
    return out


def run(paths, specs):
    # Both readers use precisely the same verified module bytes. Original kits
    # are rechecked even for zero visible entries, where no row reports kit loss.
    checked = [c.load_kit(s) for s in specs]
    if not checked or any(data is None for _, data in checked):
        raise Refused('Нужны только опознанные комплекты SHA=KIT')
    homes = [c.checked_root(p) for p in paths]
    a, b = homes
    if os.path.samefile(a, b) or a in b.parents or b in a.parents:
        raise Refused('Источники совпадают или вложены друг в друга')
    roots = [c.temp_workspace(home) for home in homes]
    if roots[0] != roots[1]:
        raise Refused('Временная область изменилась')
    before = [c.snapshot_scan(h) for h in homes]
    with tempfile.TemporaryDirectory(prefix='enot-compare-', dir=roots[0]) as tmp:
        pinned = []
        for i, (sha, data) in enumerate(checked):
            folder = Path(tmp) / str(i)
            for name, raw in data.items():
                p = folder / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(raw)
            pinned.append(f'{sha}={folder}')
        def verify_kits():
            if any(c.load_kit(spec) != expected for spec, expected in zip(specs, checked)):
                raise Refused('Комплект изменился во время сверки (исходный)')
            if any(c.load_kit(spec) != expected for spec, expected in zip(pinned, checked)):
                raise Refused('Комплект изменился во время сверки (временный)')
        verify_kits()
        seen = []
        for role, home in zip(ROLES, homes):
            seen.append(observe(role, home, pinned))
            verify_kits()
    if [c.snapshot_scan(h) for h in homes] != before:
        raise Refused('Источник изменился между наблюдениями')
    found = compare(*(s['episodes'] for s in seen))
    differs = found['only_reference'] or found['only_current'] or any(x['observed'] != 'same' for x in found['common'])
    return dict(status='есть видимые отличия' if differs else 'видимых отличий нет' if found['common']
                else 'сравнивать нечего: видимых записей нет', **found,
                counts=dict(only_reference=len(found['only_reference']), only_current=len(found['only_current']),
                            **{k: sum(x['observed'] == k for x in found['common'])
                               for k in ('same', 'stage_differs', 'evidence_differs')}),
                structure={role: {k: s['accounting'][k] for k in ('status', 'reasons', 'episodes')}
                           for role, s in zip(ROLES, seen)},
                content='not_compared', atomic=False, limit=LIMIT)


def main(args):
    def emit(code, **values):
        print(json.dumps(values, ensure_ascii=False, indent=1))
        return code

    # Each source is named and attested by its own flag, before any path lookup.
    if (len(args) < 5 or args[0] != '--closed-reference' or args[2] != '--closed-current'
            or any(not x.strip() or x.startswith('-') for x in (args[1], args[3], *args[4:]))):
        return emit(2, status='отказ', precondition='not_attested',
                    error='usage: history_compare.py --closed-reference DIR --closed-current DIR SHA=KIT [SHA=KIT ...]')
    try:
        return emit(0, precondition=c.ATTESTED, **run((args[1], args[3]), args[4:]))
    except Refused as error:
        reason = str(error)
    except (OSError, ValueError, RecursionError):
        reason = 'Источник недоступен, изменился или не подходит для безопасного чтения'
    return emit(2, status='отказ', precondition=c.ATTESTED, error=reason)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    raise SystemExit(main(sys.argv[1:]))

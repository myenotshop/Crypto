"""Local field-level evidence check. No filesystem, learner or permission operations."""
from graphlib import TopologicalSorter
from hashlib import sha256
import json


def fingerprint(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':')).encode('utf-8')
    return sha256(data).hexdigest()


def named(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def names(row, key, default=()):
    values = row.get(key, default)
    if (not isinstance(values, (tuple, list)) or not all(map(named, values))
            or len(set(values)) != len(values)):
        raise ValueError(f'Проверь список {key}')
    return sorted(values)


def trace(fields, fragments, readings=()):
    """Map field IDs to evidence, binding, gaps and state for this snapshot only."""
    if not all(map(named, fields)):
        raise ValueError('У каждого поля должен быть адрес')
    graph = {key: names(row, 'depends') for key, row in fields.items()}
    reviews = {}
    for read in readings:
        if not isinstance(read, dict) or read.get('field') not in fields:
            raise ValueError('Чтение без поля')
        reviews.setdefault(read['field'], []).append(read)
    report = {}
    for key in TopologicalSorter(graph).static_order():
        if key not in fields:  # The consuming field reports a missing dependency.
            continue
        row = fields[key]
        required = names(row, 'readers', ('Л', 'С'))
        if not required or not set(required) <= {'Л', 'С'}:
            raise ValueError('Неверный состав проверки')
        gaps, sources, parents = [], {}, {}
        claim = row.get('claim')
        if row.get('clear') is not True or not named(claim) or claim == '?' or '[?]' in claim:
            gaps.append('unclear')
        for address in names(row, 'sources'):
            data = fragments.get(address)
            sources[address] = sha256(data).hexdigest() if isinstance(data, bytes) and data else None
            if sources[address] is None:
                gaps.append('source:' + address)
        for parent in graph[key]:
            proof = report.get(parent)
            parents[parent] = proof['evidence'] if proof else None
            if not proof or proof['state'] != 'documented':
                gaps.append('dependency:' + parent)
        if not sources and not parents:
            gaps.append('no-origin')

        # Не привязываем чтение к пустому месту. Сначала закрываются основания.
        binding = None if gaps else fingerprint([key, claim, sources, parents, required])
        active, stale = [], 0
        for read in reviews.get(key, ()):
            if binding is None or read.get('binding') != binding:
                stale += 1
            else:
                active.append(read)
        witnesses = {}
        if binding is not None:
            for reader in required:
                records = [r for r in active if r.get('reader') == reader]
                if len(records) != 1:
                    gaps.append('reading:' + reader)
            if any(r.get('reader') not in required for r in active):
                gaps.append('unexpected-reader')
            records = [r.get('record') for r in active]
            if not all(map(named, records)) or len(set(records)) != len(records):
                gaps.append('record')
            else:
                for r in active:
                    address = r['record']
                    data = fragments.get(address)
                    if not isinstance(data, bytes) or not data or address in sources:
                        gaps.append('record:' + address)
                        continue
                    digest = sha256(data).hexdigest()
                    if digest != r.get('digest') or digest in sources.values():
                        gaps.append('changed-record:' + address)
                    # Прежнее чтение нельзя просто переименовать в указателе.
                    try:
                        body = json.loads(data.decode('utf-8'))
                    except (UnicodeError, ValueError):
                        body = None
                    keys = ('field', 'binding', 'reader', 'result', 'direct', 'independent')
                    if (not isinstance(body, dict) or not named(body.get('note'))
                            or any(body.get(k) != r.get(k) for k in keys)
                            or body.get('direct') is not True or body.get('independent') is not True):
                        gaps.append('record-content:' + address)
                    witnesses[address] = digest
                if len(set(witnesses.values())) != len(witnesses):
                    gaps.append('shared-record')
            if any(r.get('direct') is not True or r.get('independent') is not True
                   or r.get('result') != 'supports' for r in active):
                gaps.append('unconfirmed')
        evidence = None if gaps else fingerprint([binding, witnesses, sorted(
            (r['reader'], r['record']) for r in active)])
        report[key] = {'state': 'open' if gaps else 'documented', 'gaps': gaps,
                       'sources': sources, 'depends': parents, 'binding': binding,
                       'records': witnesses, 'stale': stale, 'evidence': evidence}
    return report


def reopened(previous, current):
    """Also report previously documented fields removed from the new inventory."""
    return sorted(k for k, v in previous.items() if v['state'] == 'documented'
                  and current.get(k, {}).get('state') != 'documented')

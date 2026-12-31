"""Offline L1 reading for teachers. No cache, model answers or learner interface."""
from hashlib import sha256
from pathlib import Path
import re


class Incomplete(ValueError):
    """The selected topic or source is missing or changed."""


def scopes():
    # Immutable. The requester and the receiver choose a topic outside the packet.
    return (
        ('adding', ((603, 634),), ()),
        ('correction', ((2017, 2068),), ()),
        ('bos', ((2084, 2091),), ()),
        ('engulfing', ((2092, 2115),), ()),
        ('echo', ((2117, 2128), (2131, 2151)), ((2129, 2130),)),
        ('visibility', ((2287, 2308),), ()),
    )


def cautions(topic):
    # Editorial notes stay separate from immutable SRT text. Never assign a speaker here.
    if topic == 'echo':
        return (
            (2120, 2120, 'Конец вопроса и принадлежность реплики не установлены.'),
            (2126, 2127, 'Направление расходится с прежними примерами №1441–1444 и №2036–2055. Нужна сверка.'),
            (2128, 2128, 'Переход к следующему фрагменту.'),
            (2129, 2129, 'По этой фразе нельзя уверенно установить, какое именно условие выделено.'),
            (2150, 2150, 'Вероятно, повтор вопроса №2117. Окончание неясно. Отдельный термин не подтверждён.'),
        )
    if topic == 'bos':
        return ((2084, 2091, 'Небольшая пауза относится к примеру BOS или CONF. На определение коррекции это разрешение автоматически не переносится.'),)
    if topic == 'correction':
        return ((2059, 2068, 'Опыт и движение после минимума. Сопоставить запил, лёгкий откат и сильное встречное движение. Нет основания переносить это на любую свечу.'),)
    return ()


def pin(items, version):
    def check(v):
        if type(v) is tuple:
            for e in v:
                check(e)
        elif type(v) not in (str, int):
            raise Incomplete('mutable or foreign metadata')
    check(items)
    if sha256(repr(items).encode()).hexdigest() != version:
        raise Incomplete('changed reading list or editorial notes')
    return items


def source(raw):
    if type(raw) is not bytes or sha256(raw).hexdigest() != (
        '1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c'
    ):
        raise Incomplete('wrong L1 SRT bytes')
    stamp = r'\d\d:[0-5]\d:[0-5]\d,\d{3}'
    rows = []
    for i, block in enumerate(raw.decode('utf-8').removesuffix('\n').split('\n\n'), 1):
        number, timing, words = block.split('\n', 2)
        if number != str(i) or not words.strip() or not re.fullmatch(stamp + ' --> ' + stamp, timing):
            raise Incomplete('invalid cue')
        rows.append((i, timing, words))
    if len(rows) != 2324:
        raise Incomplete('missing cues')
    return tuple(rows)


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(same(a, b) for a, b in zip(actual, expected))
    return actual == expected


def check_receiver_bytes(raw):
    # Do not trust the sender's parser, including its digest check.
    import hashlib
    if type(raw) is not bytes or hashlib.sha256(raw).hexdigest() != (
        '1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c'
    ):
        raise Incomplete('receiver rejected SRT bytes')


def open_lesson(raw):
    """Freeze school notes and build a separate reference from original bytes once."""
    rows = source(raw)
    inventory = pin(scopes(), '1547bc284121d9f11c1e0d969f62669ae6a5889bb9c38bf9a430086fc0ae2b6d')
    notes = pin(tuple((name, cautions(name)) for name, _, _ in inventory),
                '82ef09903cfa9193de109ede82184344321544499dfbb6731000a26b370b2f26')

    # The receiver indexes the numbered raw blocks, never calling read() or source().
    check_receiver_bytes(raw)
    index = {}
    for block in raw.removesuffix(b'\n').split(b'\n\n'):
        num, time, text = block.split(b'\n', 2)
        index[int(num)] = (int(num), time.decode('ascii'), text.decode('utf-8'))

    def restore(bounds):
        return tuple((lo, hi, tuple(index[n] for n in range(lo, hi+1))) for lo, hi in bounds)

    pool = tuple((name, restore(main), note, restore(bridge))
                 for (name, main, bridge), (_, note) in zip(inventory, notes, strict=True))
    del index

    def verify(request, incoming):
        check_receiver_bytes(raw)
        for ref in pool:
            if (type(request) is str and request == ref[0]) or (
                type(request) is int and any(r[0] == request for _, _, part in ref[1]+ref[3] for r in part)
            ):
                if same(incoming, ref):
                    return True
                raise Incomplete('changed packet')
        raise Incomplete('no approved request')

    def take(bounds):
        return tuple((lo, hi, rows[lo-1:hi]) for lo, hi in bounds)

    def read(request):
        for i, (topic, main, bridge) in enumerate(inventory):
            if (type(request) is str and request == topic) or (
                type(request) is int and any(lo <= request <= hi for lo, hi in main+bridge)
            ):
                packet = topic, take(main), notes[i][1], take(bridge)
                verify(request, packet)
                return packet
        raise Incomplete('no approved scope for request')

    return read, verify


def display(raw, request, packet, show=False):
    """Return rows only after verifying the complete packet for an external request."""
    _, verify = open_lesson(raw)
    verify(request, packet)
    result = []
    topic, groups, notes, bridge = packet
    for lo, hi, caution in notes:
        result.append(f'[Редакционная пометка] {lo} {hi} {caution}')
    for lo, hi, rows in sorted(groups + bridge):
        label = '[Связующий контекст]' if (lo, hi, rows) in bridge else topic
        result.append(f'{label} {lo} {hi} {len(rows)} {rows[0][1][:12]} {rows[-1][1][-12:]}')
        if show:
            for n, timing, words in rows:
                result.append(f'{n}\t{timing}\t{words}')
    return tuple(result)


def test(raw):
    from unittest.mock import patch
    read, verify = open_lesson(raw)

    def reject(fn, *args):
        try:
            fn(*args)
        except Incomplete:
            return
        raise AssertionError('unexpected acceptance')

    def swap(items, i, value):
        return items[:i] + (value,) + items[i+1:]

    original = scopes()
    shifts = 0
    for i, entry in enumerate(original):
        for pos in (1, 2):
            for j, (lo, hi) in enumerate(entry[pos]):
                changed = swap(entry, pos, swap(entry[pos], j, (lo+1, hi+1)))
                with patch.dict(globals(), scopes=lambda: swap(original, i, changed)):
                    reject(open_lesson, raw)
                shifts += 1
    print('same-size shifts refused before opening', shifts)

    # A damaged upstream parser must not become the receiver's reference.
    damaged = swap(source(raw), 2128, (2129, 'invalid', 'invalid'))
    with patch.dict(globals(), source=lambda _: damaged):
        faulty, check = open_lesson(raw)
        reject(faulty, 2150)
        check(2150, read(2150))
    print('altered parser row rejected at issue, receiver retained original bytes')

    # Before the fix, source() was the sole gate on raw bytes. Reproduce a
    # parser that accepts a modified cue and builds its own matching record.
    clean = source(raw)
    blocks = raw.split(b'\n\n')
    modified = b'\n\n'.join(blocks[:2149]+[blocks[2149]+b'!']+blocks[2150:])
    altered_rows = swap(clean, 2149, clean[2149][:-1]+(clean[2149][-1]+'!',))
    with patch.dict(globals(), source=lambda _: altered_rows):
        reject(open_lesson, modified)
        reject(open_lesson, bytearray(raw))
        reject(display, modified, 2150, read(2150), True)
    print('receiver refused altered bytes and mutable input with sender parser replaced')

    class Note(str):
        pass

    substitutions = missing = subclasses = absent = 0
    old_notes = cautions
    for key in (2120, 2062, 2084):
        packet = read(key)
        topic, _, notes, _ = packet
        reject(verify, key, packet[:2] + packet[3:])
        missing += 1
        empty = swap(packet, 2, ())
        with patch.dict(globals(), cautions=lambda t: () if t == topic else old_notes(t)):
            reject(open_lesson, raw)
        reject(verify, key, empty)
        reject(display, raw, key, empty, True)
        reject(display, raw, key, packet[:2] + packet[3:], True)
        absent += 1
        for j, (lo, hi, note) in enumerate(notes):
            # Same content and same repr; exact type must still be checked.
            fake = swap(notes, j, (lo, hi, Note(note)))
            if repr(fake) != repr(notes):
                raise AssertionError('subclass control')
            with patch.dict(globals(), cautions=lambda t: fake if t == topic else old_notes(t)):
                reject(open_lesson, raw)
            reject(verify, key, swap(packet, 2, fake))
            reject(display, raw, key, swap(packet, 2, fake), True)
            subclasses += 1
            missing += 1
            reject(verify, key, swap(packet, 2, notes[:j] + notes[j+1:]))
            for bad in ('question', 'teacher', 'rule'):
                wrong = swap(notes, j, (lo, hi, bad))
                def altered(t):
                    return wrong if t == topic else old_notes(t)
                with patch.dict(globals(), cautions=altered):
                    reject(open_lesson, raw)
                    verify(key, packet)
                    if not same(read(key), packet):
                        raise AssertionError('late change visible')
                    reject(verify, key, swap(packet, 2, wrong))
                    substitutions += 1
    print(substitutions, 'note changes rejected on new open and after issue, old reads unchanged')
    print('missing note or note field refused', missing)
    print('empty notes refused at opening, verification and display', absent)
    print('string subclasses refused at opening, verification and display', subclasses)
    reject(display, raw, 2150, read(2084), True)
    reject(display, raw, 2150, swap(read(2150), 3, ()), False)
    print('display refused wrong topic and missing bridge')

    def block(lo, hi):
        return lo, hi, tuple((n, *lines[n-1].split('\n', 2)[1:]) for n in range(lo, hi+1))

    lines = raw.decode().removesuffix('\n').split('\n\n')
    total = cuts = 0
    for topic, main, bridge in original:
        packet = read(topic)
        rendered = [r.replace('\t','\n') for r in display(raw, topic, packet, True) if '\t' in r]
        if rendered != [lines[n-1] for lo, hi in sorted(main+bridge) for n in range(lo, hi+1)]:
            raise AssertionError('render mismatch')
        for pos in (1, 3):
            for j, (lo, hi, records) in enumerate(packet[pos]):
                print(topic if pos == 1 else 'bridge', lo, hi, len(records), records[0][1][:12], records[-1][1][-12:])
                def changed(window):
                    return swap(packet, pos, swap(packet[pos], j, window))
                for i, row in enumerate(records):
                    verify(lo+i, packet)
                    verify(topic, read(lo+i))
                    reject(verify, topic, changed((lo, hi, records[:i] + records[i+1:])))
                    for field in range(3):
                        other = swap(row, field, records[i-1][field])
                        if other == row:
                            other = swap(row, field, str(row[field]) + '!')
                        reject(verify, topic, changed((lo, hi, swap(records, i, other))))
                    total += 1
                for n in range(lo, hi):
                    reject(verify, topic, changed(block(lo, n)))
                    reject(verify, topic, changed(block(n+1, hi)))
                    cuts += 2

    echo = read(2150)
    a, b = echo[1]
    for pair in ((a,), (b,), (b, a), (a, a), (a, b, b), (block(2117, 2151),),
                 (block(2117, 2127), b), (block(2117, 2129), b), (a, block(2130, 2151)),
                 (block(2084, 2091), b), ((2117.0, a[1], a[2]), b)):
        reject(verify, 2150, swap(echo, 1, pair))
    for bad in (echo[:3], swap(echo, 3, ()), swap(echo, 3, (block(2128, 2129),)),
                swap(echo, 0, 'bos'), read(2084)):
        reject(verify, 2150, bad)
    reject(verify, 2084, echo)
    reject(verify, 2017, swap(read(2017), 1, (block(2017, 2025),)))
    for bad in (2116, 2152, True, 2150.0, 'unknown'):
        reject(read, bad)
        reject(verify, bad, echo)
    for bad in (raw[:-1], raw + b'\n', raw.replace(b'2150\n', b'2149\n', 1)):
        reject(open_lesson, bad)
    print('cue lookups, full display rows and individual omissions checked', total)
    print('single field replacements refused', 3 * total)
    print('left or right cuts refused', cuts)
    print('two-window controls, separate bridge and BOS, invalid requests and changed SRT passed')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('srt', type=Path)
    parser.add_argument('request', nargs='?', help='topic name or cue number, otherwise run checks')
    parser.add_argument('--show', action='store_true', help='print private source lines locally')
    args = parser.parse_args()
    raw = args.srt.read_bytes()
    if args.request is None:
        test(raw)
    else:
        key = int(args.request) if args.request.isdecimal() else args.request
        read, verify = open_lesson(raw)
        for line in display(raw, key, read(key), args.show):
            print(line)

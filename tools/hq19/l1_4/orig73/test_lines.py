"""python3 -B test_lines.py — контроль переносов линии: ни одного, один, два, три; вверх и вниз; остановка до третьего тела; касание и одно тело."""
import contextlib, io, sys
import lines
H = 3600000
def up(tops_, tail):
    rows = []
    for j, hi in enumerate(tops_): rows += [(99 - i, hi - i, 97 - i, 98 - i) for i in range(4 if not j else 3)]
    last = tops_[-1]
    return rows + [(last + 1 + i, last + 3 + i, last + i, last + 2 + i) for i in range(tail)]
def run(data, down=False):
    rows = [[i * H, o, h, l, c] if not down else [i * H, 1000 - o, 1000 - l, 1000 - h, 1000 - c] for i, (o, h, l, c) in enumerate(data)]
    with contextlib.redirect_stdout(io.StringIO()) as f: out = lines.show('контроль', rows, [('LL' if down else 'HH', 0)], len(rows) - 1, 1)
    return out, f.getvalue()
n = 0
for down in (False, True):
    P = (lambda v: 1000 - v) if down else (lambda v: v)
    for t in ([100], [100, 110], [100, 110, 120], [100, 110, 120, 130]):
        known = 3 if len(t) == 1 else 4 + 3 * (len(t) - 1)            # закрытие третьей встречной; свеча края сама встречная
        out, txt = run(up(t, 3), down)
        assert out == [dict(вид='CONF', автор=P(100), цена=P(t[-1]), доступна=known * H, событие=(4 + 3 * (len(t) - 1) + 3) * H)], (t, out)
        for j, v in enumerate(t[1:], 1): assert f'{P(v)} от 01.01 {1 + 3 * j:02}:00 с 01.01 {4 + 3 * j:02}:00' in txt, txt
        for tail in (0, 1, 2): assert run(up(t, tail), down)[0] == []
        n += 4
# Отступление от краёв: последний край пронзён тенью, но не признан — линия остаётся прежней.
rows = up([100, 110], 0) + [(95, 130, 94, 96)] + [(111 + i, 129, 110.5, 112 + i) for i in range(3)]
out, _ = run(rows); assert out[0]['цена'] == 110 and out[0]['доступна'] == 7 * H; n += 1
# Поломка прежней версии: цена последнего края с временем первой замены.
out, _ = run(up([100, 110, 120], 3)); assert out[0]['доступна'] == 10 * H != 7 * H; n += 1
# Свеча края: встречная входит в три, невстречная нет.
for first, want in (((99, 100, 97, 98), 3), ((98, 100, 97, 99), 4)):
    out, _ = run([first] + [(98 - i, 99 - i, 96 - i, 97 - i) for i in range(3)] + [(101 + i, 103 + i, 100.5, 102 + i) for i in range(3)])
    assert out[0]['доступна'] == want * H, out; n += 1
print('контроль переносов прошёл, случаев', n)

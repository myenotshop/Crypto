"""Второй расчёт A1 для сверки: другой способ — вся история сразу, поиск по времени, стороны записаны раздельно, без общего кода с detector.py.
Только для тестов: медленный, рассчитан на непрерывный ряд, начинающийся на границе H4."""
Q, H, F = 900_000, 3_600_000, 14_400_000

def group(m, step):
    k = step // Q; return {m[i].t: (m[i].o, max(b.h for b in m[i:i + k]), min(b.l for b in m[i:i + k]), m[i + k - 1].c) for i in range(0, len(m) - k + 1, k)}

def find(m, side):
    L = side == 'long'; q = {b.t: (b.o, b.h, b.l, b.c) for b in m}; h1, h4 = group(m, H), group(m, F); start = m[0].t; out = []
    zones = []                                                   # (создана, низ, верх, первое касание)
    for t in sorted(h4):
        if t - 2 * F in h4:
            a, c = h4[t - 2 * F], h4[t]; z = (a[1], c[2]) if L else (c[1], a[2])
            if z[0] < z[1]:
                made = t + F; hits = [u for u in h1 if u >= made and (h1[u][2] <= z[1] if L else h1[u][1] >= z[0])]
                zones.append((made, *z, min(hits, default=None)))
    for made, lo, hi, u in zones:
        if u is None: continue
        if any(n > made and n <= u and (f is None or f >= u) for n, _, _, f in zones): continue      # была более свежая нетронутая
        o, h, l, c = h1[u]; done = u + H
        def reject(T, why): out.append(('reject', side, T, made, u, why))
        if (h < lo) if L else (l > hi): reject(done, 'zone_jumped'); continue
        def last(high):
            for x in range(u - 2 * H, start, -H):
                p, r, s = h1[x - H], h1[x], h1[x + H]
                if high and r[1] > p[1] and r[1] > s[1]: return r[1]
                if not high and r[2] < p[2] and r[2] < s[2]: return r[2]
        low, top = last(False), last(True); ref, level = (low, top) if L else (top, low)
        if ref is None: reject(done, 'no_swing'); continue
        if not (l < ref < c if L else h > ref > c): reject(done, 'no_sweep'); continue
        def cancelled(T):
            """Отмена ровно в момент T. Сама H1 свипа закрыться за своим экстремумом не может."""
            if T % H == 0 and T > done and (h1[T - H][3] < l if L else h1[T - H][3] > h): return 'h1_close_beyond_sweep'
            if T % F == 0 and (h4[T - F][3] < lo if L else h4[T - F][3] > hi): return 'h4_close_beyond_zone'
        if cancelled(done): reject(done, cancelled(done)); continue
        if level is None: reject(done, 'no_choch_level'); continue
        out.append(('sweep', side, done, made, u, None)); over = False; when = None
        for k in range(1, 13):
            T = done + k * H
            if T - H not in h1: over = True; break
            if cancelled(T): reject(T, cancelled(T)); over = True; break
            if h1[T - H][3] > level if L else h1[T - H][3] < level: when = T; break
        if over: continue
        if when is None: reject(done + 12 * H, 'choch_timeout'); continue
        gaps = [(t + Q, (q[t - 2 * Q][1], q[t][2]) if L else (q[t][1], q[t - 2 * Q][2])) for t in range(done + 2 * Q, when, Q)]
        gaps = [g for g in gaps if g[1][0] < g[1][1]]
        if not gaps: reject(when, 'no_fvg'); continue
        born, (zl, zh) = max(gaps)
        if any(q[t][2] <= zh if L else q[t][1] >= zl for t in range(born, when, Q)): reject(when, 'fvg_touched_before_choch'); continue
        out.append(('choch', side, when, made, u, None))
        for k in range(1, 17):
            T = when + k * Q
            if T - Q not in q: break
            _, bh, bl, bc = q[T - Q]
            if cancelled(T): reject(T, cancelled(T)); break
            if bl <= zh if L else bh >= zl:
                if (bh < zl) if L else (bl > zh): reject(T, 'retest_jumped')
                elif (bc > zh) if L else (bc < zl): out.append(('reaction', side, T, made, u, None))
                else: reject(T, 'retest_closed_inside')
                break
            if k == 16: reject(T, 'retest_timeout')
    return out

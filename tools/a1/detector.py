"""A1: от зоны H4 до реакции на ретесте M15. Протокол — screener/workspace/BT-STAGE1.md, ece91d72.
Только логика: ни входа, ни стопа, ни результата сделки. Стандартная библиотека.

Свечи M15 подаются по одной после закрытия: Detector.feed(). Будущее недоступно по устройству: у детектора его просто нет.
Шорт — тот же код на зеркальных ценах, поэтому правила сторон не могут разойтись.
Неоднозначности протокола и принятые чтения перечислены в README.md, важные отмечены в коде как [Ч1]…[Ч5]."""
from collections import namedtuple
from decimal import Decimal

M15, H1, H4 = 900_000, 3_600_000, 14_400_000
CHOCH_BARS, RETEST_BARS = 12, 16
Bar = namedtuple('Bar', 't o h l c end')            # t — открытие, end — закрытие, мс UTC
Zone = namedtuple('Zone', 'low high made')          # made — закрытие третьей свечи

def bar(t, o, h, l, c, step=M15):
    """Цены: строки, int или Decimal. Двоичные дроби не принимаем: касание границы должно быть точным."""
    p = []
    for x in (o, h, l, c):
        if isinstance(x, (float, bool)): raise TypeError('цена должна быть строкой, int или Decimal')
        x = Decimal(x)
        if not x.is_finite() or x <= 0: raise ValueError(f'неверная цена: {x}')
        p.append(x)
    o, h, l, c = p
    if type(t) is not int or t % step: raise ValueError(f'открытие не на границе интервала: {t}')
    if h < max(o, c) or l > min(o, c): raise ValueError(f'неверная свеча: {t}')
    return Bar(t, o, h, l, c, t + step)

def join(bs): return Bar(bs[0].t, bs[0].o, max(b.h for b in bs), min(b.l for b in bs), bs[-1].c, bs[-1].end)
def flip(b): return Bar(b.t, -b.o, -b.l, -b.h, -b.c, b.end)

def aggregate(rows, step, src):
    """Мелкие свечи → полные крупные. Неполная группа не создаёт свечу; повтор или обратный порядок — ошибка."""
    out, buf, last = [], [], None
    for b in rows:
        if last is not None and b.t <= last: raise ValueError(f'повтор или нарушен порядок: {b.t}')
        last = b.t
        if buf and (b.t // step != buf[0].t // step or b.t != buf[-1].end): buf = []
        if buf or b.t % step == 0: buf.append(b)
        if buf and buf[-1].end % step == 0 and len(buf) == step // src: out.append(join(buf)); buf = []
    return out

class Side:
    """Лонг. Для шорта сюда приходят перевёрнутые свечи."""
    def __init__(self, name, contract):
        self.name, self.contract = name, contract; self.clear()

    def clear(self):
        self.h1, self.h4, self.m15, self.zones, self.ideas = [], [], [], [], []

    def price(self, x): return x if x is None or self.name == 'long' else -x
    def span(self, z):
        a = sorted((self.price(z.low), self.price(z.high))); return {'low': a[0], 'high': a[1], 'made': z.made}

    def event(self, kind, T, x, **more):
        return {'kind': kind, 'side': self.name, 'T': T, 'key': x['key'], 'zone': self.span(x['zone']), 'sweep_extreme': self.price(x['low']),
                'choch_level': self.price(x['level']), 'choch_T': x['choch'], 'fvg': x['fvg'] and self.span(x['fvg']), **more}

    @staticmethod
    def pivot(h1, high):
        """Последний экстремум, правая свеча которого уже закрылась (все h1 здесь закрыты до начала свипа)."""
        for i in range(len(h1) - 2, 0, -1):
            a, b, c = h1[i - 1:i + 2]
            if high and b.h > max(a.h, c.h): return b.h
            if not high and b.l < min(a.l, c.l): return b.l

    def step(self, m, h1, h4):
        """m — закрытая M15; h1, h4 — закрывшиеся в тот же момент свечи или None."""
        T, out = m.end, []
        self.m15.append(m); del self.m15[:-(CHOCH_BARS * 4 + 4)]
        old_h1 = list(self.h1)
        if h1: self.h1.append(h1); del self.h1[:-500]
        # 1. Отмена раньше любого другого события того же момента
        for x in list(self.ideas):
            why = 'h1_close_beyond_sweep' if h1 and h1.c < x['low'] else 'h4_close_beyond_zone' if h4 and h4.c < x['zone'].low else None
            if why: self.ideas.remove(x); out.append(self.event('reject', T, x, reason=why))
        # 2. Уже идущие идеи
        for x in list(self.ideas):
            res = self.retest(x, m) if x['choch'] else self.choch(x, h1) if h1 else None
            if res:
                self.ideas.remove(x); out.append(self.event(res[0], T, x, **({'reason': res[1]} if res[1] else {})))
            elif x['choch'] == T: out.append(self.event('choch', T, x))
        # 3. Новый свип: только закрытая H1 и зоны, известные до её открытия
        if h1: out += self.sweep(h1, h4, old_h1)
        # 4. Новая зона H4 становится известна последней: она доступна лишь следующей H1
        if h4:
            self.h4.append(h4); del self.h4[:-3]
            if len(self.h4) == 3 and self.h4[0].h < h4.l: self.zones.append(Zone(self.h4[0].h, h4.l, T))
        return out

    def sweep(self, h, h4, before):
        if not self.zones: return []
        z = self.zones[-1]                                                  # самая свежая ещё не тронутая
        hit = h.l <= z.high
        self.zones = [q for q in self.zones if h.l > q.high]                # [Ч1] тронутые более старые зоны списываются без проверки
        if not hit: return []
        x = {'zone': z, 'low': h.l, 'level': None, 'choch': None, 'fvg': None, 'left': CHOCH_BARS, 'sweep_end': h.end,
             'key': (self.contract, self.name, z.made, h.t)}
        no = lambda why: [self.event('reject', h.end, x, reason=why)]
        if h.h < z.low: return no('zone_jumped')                            # [Ч2]
        lo = self.pivot(before, False)
        if lo is None: return no('no_swing')
        if not (h.l < lo and h.c > lo): return no('no_sweep')
        x['level'] = self.pivot(before, True)
        if h4 and h4.c < z.low: return no('h4_close_beyond_zone')           # [Ч3] то же время: отмена первая
        if x['level'] is None: return no('no_choch_level')
        self.ideas.append(x); return [self.event('sweep', h.end, x)]

    def choch(self, x, h):
        x['left'] -= 1
        if h.c <= x['level']: return ('reject', 'choch_timeout') if not x['left'] else None    # [Ч4]
        w = [b for b in self.m15 if b.t >= x['sweep_end']]
        for i in range(len(w) - 1, 1, -1):
            if w[i - 2].h < w[i].l:
                x['fvg'] = Zone(w[i - 2].h, w[i].l, w[i].end)
                if any(b.l <= w[i].l for b in w[i + 1:]): return 'reject', 'fvg_touched_before_choch'
                x['choch'] = h.end; x['left'] = RETEST_BARS; return None
        return 'reject', 'no_fvg'

    def retest(self, x, m):
        x['left'] -= 1; z = x['fvg']
        if m.l > z.high: return ('reject', 'retest_timeout') if not x['left'] else None
        if m.h < z.low: return 'reject', 'retest_jumped'
        return ('reaction', None) if m.c > z.high else ('reject', 'retest_closed_inside')

class Detector:
    """feed(M15) → события, ставшие известными к её закрытию: sweep, choch, reaction, reject(reason)."""
    def __init__(self, contract):
        self.sides = [Side('long', contract), Side('short', contract)]; self.last = None; self.buf = {H1: [], H4: []}

    def reset(self, T, reason='reset'):
        """Граница периода или пропуск: незавершённые идеи закрываются с причиной, история и зоны забываются."""
        out = [s.event('reject', T, x, reason=reason) for s in self.sides for x in s.ideas]
        for s in self.sides: s.clear()
        self.buf = {H1: [], H4: []}; return out

    def feed(self, m):
        if type(m) is not Bar or m.end - m.t != M15 or m.t % M15: raise ValueError('нужна свеча M15 из bar()')
        out = []
        if self.last is not None:
            if m.t < self.last: raise ValueError(f'повтор или нарушен порядок: {m.t}')
            if m.t > self.last: out = self.reset(m.t, 'data_gap')           # [Ч5]
        self.last = m.end; done = {}
        for step, b in self.buf.items():
            if b or m.t % step == 0: b.append(m)                            # неполная первая группа пропускается
            done[step] = join(b) if b and m.end % step == 0 else None
            if done[step]: self.buf[step] = []
        for s, f in zip(self.sides, (lambda b: b, lambda b: b and flip(b))): out += s.step(f(m), f(done[H1]), f(done[H4]))
        return out

def detect(contract, rows):
    d = Detector(contract); return [e for m in rows for e in d.feed(m)]

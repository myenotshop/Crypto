/* SCR-001 · ядро отбора «Активные монеты», версия правил 0.1.
 * Чистые функции без сети и без DOM. Все сравнения с порогами — точные (рациональные числа на BigInt),
 * до округления. Округление только для показа. Корреляция с BTC — контекст, считается в float и не влияет на отбор.
 */
(function (root) {
  'use strict';

  // ---------- точные рациональные числа ----------
  function gcd(a, b) { a = a < 0n ? -a : a; b = b < 0n ? -b : b; while (b) { const t = a % b; a = b; b = t; } return a; }
  function R(p, q) {
    if (q === undefined) q = 1n;
    if (q === 0n) throw new Error('деление на ноль');
    if (q < 0n) { p = -p; q = -q; }
    const g = gcd(p, q);
    if (g > 1n) { p /= g; q /= g; }
    return { p, q };
  }
  function pow10(k) { let r = 1n; for (let i = 0; i < k; i++) r *= 10n; return r; }
  /** Строка или конечное число → точное значение. null — если не число. */
  function dec(v) {
    if (typeof v === 'number') { if (!Number.isFinite(v)) return null; v = String(v); }
    if (typeof v !== 'string') return null;
    const m = /^([+-]?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/.exec(v.trim());
    if (!m) return null;
    const frac = m[3] || '';
    const exp = m[4] ? parseInt(m[4], 10) : 0;
    let p = BigInt(m[2] + frac);
    if (m[1] === '-') p = -p;
    const scale = frac.length - exp;
    return scale >= 0 ? R(p, pow10(scale)) : R(p * pow10(-scale), 1n);
  }
  const add = (a, b) => R(a.p * b.q + b.p * a.q, a.q * b.q);
  const sub = (a, b) => R(a.p * b.q - b.p * a.q, a.q * b.q);
  const mul = (a, b) => R(a.p * b.p, a.q * b.q);
  const div = (a, b) => (b.p === 0n ? null : R(a.p * b.q, a.q * b.p));
  const cmp = (a, b) => { const d = a.p * b.q - b.p * a.q; return d > 0n ? 1 : d < 0n ? -1 : 0; };
  const isPos = (a) => a.p > 0n;
  const isNeg = (a) => a.p < 0n;
  const ZERO = R(0n), TWO = R(2n), HUNDRED = R(100n), TWO_HUNDRED = R(200n);
  function toNum(a) { return a == null ? null : Number(a.p) / Number(a.q); }
  /** Точное округление «половина от нуля» до d знаков, строка вида -1234.50 */
  function fixed(a, d) {
    if (a == null) return null;
    const neg = a.p < 0n;
    const n = (neg ? -a.p : a.p) * pow10(d);
    const v = (2n * n + a.q) / (2n * a.q);
    let s = v.toString().padStart(d + 1, '0');
    if (d > 0) s = s.slice(0, -d) + '.' + s.slice(-d);
    return (neg && v !== 0n ? '-' : '') + s;
  }

  // ---------- правила 0.1 ----------
  const DEFAULT_CFG = Object.freeze({
    version: '0.1',
    min24: '10000000',      // USDT, оборот за скользящие сутки, ≥
    min5: '100000',         // USDT, оборот последнего закрытого блока, ≥
    minRatio: '2',          // Q / медиана 12 блоков, ≥
    minRange: '1',          // %, ≥
    maxSpread: '0.1',       // %, ≤
    maxQuoteAgeS: '5',      // с, котировка старше — stale
    blockMin: 5,
    baseBlocks: 12,
  });
  const REASONS = ['gap', 'invalid', 'stale', 'low_24h', 'wide_spread', 'low_5m', 'normal_volume', 'narrow_range'];

  function reasonText(code, cfg) {
    cfg = cfg || DEFAULT_CFG;
    const n = (s) => fmtNum(toNum(dec(s)), 2, true);
    switch (code) {
      case 'gap': return 'Пропуск минут в окне 65 мин — данных недостаточно';
      case 'invalid': return 'Ошибочные или неполные данные';
      case 'stale': return 'Снимок котировки старше ' + n(cfg.maxQuoteAgeS) + ' с';
      case 'low_24h': return 'Оборот 24 ч ниже ' + fmtInt(toNum(dec(cfg.min24))) + ' USDT';
      case 'wide_spread': return 'Спред шире ' + fmtNum(toNum(dec(cfg.maxSpread)), 2) + '%';
      case 'low_5m': return 'Оборот 5 мин ниже ' + fmtInt(toNum(dec(cfg.min5))) + ' USDT';
      case 'normal_volume': return 'Рост оборота ниже ' + fmtNum(toNum(dec(cfg.minRatio)), 2) + '×';
      case 'narrow_range': return 'Размах ниже ' + fmtNum(toNum(dec(cfg.minRange)), 2) + '%';
      case 'active': return 'Прошла все пять условий';
      case 'no_ticker': return 'Нет данных суточного оборота';
      default: return code;
    }
  }

  /** Медиана 12 блоков: среднее 6-го и 7-го после сортировки (для любого чётного n — двух средних). */
  function median(list) {
    const s = list.slice().sort(cmp);
    const n = s.length;
    if (n === 0) return null;
    if (n % 2 === 1) return s[(n - 1) / 2];
    return div(add(s[n / 2 - 1], s[n / 2]), TWO);
  }

  /** Фикстура JSON → внутренний случай. */
  function fromFixture(c) {
    return {
      id: c.id, symbol: c.symbol,
      turnover24: c.turnover24_usdt, q5: c.q5_usdt, prev12: c.previous12_q5_usdt,
      open: c.start_price, close: c.close, high: c.high, low: c.low,
      bid: c.bid, ask: c.ask, quoteAgeS: c.quote_age_s,
      complete: c.complete_65m, btcCorr: c.btc_corr_60m,
      expected: c.expected,
    };
  }

  /**
   * Оценка одной пары. Порядок проверок и коды первой причины — как в задании SCR-001:
   * gap → invalid → stale → low_24h → wide_spread → low_5m → normal_volume → narrow_range → active.
   * Возвращает { symbol, status, problems[], m: {точные метрики|null} }.
   */
  function evaluate(c, cfg) {
    cfg = cfg || DEFAULT_CFG;
    const out = { id: c.id, symbol: c.symbol, status: null, problems: [], m: {}, corr: null, src: c };
    const m = out.m;
    // метрики считаем по возможности всегда — чтобы показывать причину с числами
    const f = {};
    for (const k of ['turnover24', 'q5', 'open', 'close', 'high', 'low', 'bid', 'ask', 'quoteAgeS']) f[k] = (c[k] && typeof c[k] === 'object' && typeof c[k].p === 'bigint') ? c[k] : dec(c[k]);
    const prev = Array.isArray(c.prev12) ? c.prev12.map(dec) : null;
    m.turnover24 = f.turnover24; m.q5 = f.q5; m.open = f.open; m.close = f.close; m.high = f.high; m.low = f.low;
    m.bid = f.bid; m.ask = f.ask; m.quoteAgeS = f.quoteAgeS;
    m.prev12 = prev;
    if (prev && prev.length === cfg.baseBlocks && prev.every(Boolean)) m.median = median(prev);
    if (m.median && f.q5 && m.median.p !== 0n) m.ratio = div(f.q5, m.median);
    if (f.high && f.low && f.open && isPos(f.open)) m.range = div(mul(HUNDRED, sub(f.high, f.low)), f.open);
    if (f.bid && f.ask && isPos(add(f.ask, f.bid))) m.spread = div(mul(TWO_HUNDRED, sub(f.ask, f.bid)), add(f.ask, f.bid));
    if (f.close && f.open && isPos(f.open)) m.change = mul(HUNDRED, sub(div(f.close, f.open), R(1n)));
    out.corr = (typeof c.btcCorr === 'number' && Number.isFinite(c.btcCorr)) ? c.btcCorr : null;

    // 1. gap
    if (c.complete !== true) { out.status = 'gap'; out.problems.push('нет полного ряда 65 закрытых минут'); return out; }
    // 2. invalid
    const P = out.problems;
    if (Array.isArray(c.minuteProblems)) for (const p of c.minuteProblems) P.push(p);
    for (const k of ['turnover24', 'q5', 'open', 'close', 'high', 'low', 'bid', 'ask', 'quoteAgeS']) {
      if (k === 'quoteAgeS' && c.quoteTimeBad) continue; // недостоверное время — это stale, а не invalid
      if (!f[k]) P.push('нет числа: ' + k);
    }
    if (!prev || prev.length !== cfg.baseBlocks) P.push('база: нужно ' + cfg.baseBlocks + ' блоков');
    else if (!prev.every(Boolean)) P.push('база: нечисловое значение');
    if (!P.length) {
      for (const k of ['open', 'close', 'high', 'low', 'bid', 'ask']) if (!isPos(f[k])) P.push('неположительная цена: ' + k);
      if (cmp(f.ask, f.bid) < 0) P.push('ask ниже bid');
      if (isNeg(f.turnover24) || isNeg(f.q5) || prev.some(isNeg)) P.push('отрицательный оборот');
      if (f.quoteAgeS && isNeg(f.quoteAgeS)) P.push('отрицательный возраст котировки');
      if (cmp(f.high, f.low) < 0) P.push('high ниже low');
      else if (cmp(f.high, f.open) < 0 || cmp(f.high, f.close) < 0 || cmp(f.low, f.open) > 0 || cmp(f.low, f.close) > 0) P.push('open/close вне диапазона high–low');
      if (m.median && m.median.p === 0n) P.push('нулевая база: медиана 12 блоков = 0');
      if (!m.median) P.push('нет базы');
    }
    if (P.length) { out.status = 'invalid'; return out; }
    // 3. stale
    if (c.quoteTimeBad) { out.status = 'stale'; out.problems.push(c.quoteTimeBad); return out; }
    if (cmp(f.quoteAgeS, dec(cfg.maxQuoteAgeS)) > 0) { out.status = 'stale'; return out; }
    // 4–8
    if (cmp(f.turnover24, dec(cfg.min24)) < 0) { out.status = 'low_24h'; return out; }
    if (cmp(m.spread, dec(cfg.maxSpread)) > 0) { out.status = 'wide_spread'; return out; }
    if (cmp(f.q5, dec(cfg.min5)) < 0) { out.status = 'low_5m'; return out; }
    if (cmp(m.ratio, dec(cfg.minRatio)) < 0) { out.status = 'normal_volume'; return out; }
    if (cmp(m.range, dec(cfg.minRange)) < 0) { out.status = 'narrow_range'; return out; }
    out.status = 'active';
    return out;
  }

  /** Порядок по умолчанию: рост оборота ↓, размах ↓, спред ↑, символ ↑ (кодовое сравнение строк). */
  function defaultCompare(a, b) {
    return (cmp(b.m.ratio, a.m.ratio)) || (cmp(b.m.range, a.m.range)) || (cmp(a.m.spread, b.m.spread)) ||
      (a.symbol < b.symbol ? -1 : a.symbol > b.symbol ? 1 : 0);
  }
  function sortActive(list) { return list.slice().sort(defaultCompare); }

  /** Отбор: { active: отсортированные, hidden: исключённые в порядке входа } */
  function screen(cases, cfg) {
    const res = cases.map((c) => evaluate(c, cfg));
    return { all: res, active: sortActive(res.filter((r) => r.status === 'active')), hidden: res.filter((r) => r.status !== 'active') };
  }

  // ---------- минутные данные ----------
  const MIN = 60000;
  /** Граница среза T: целая пятиминутка UTC не позже serverNow. */
  function boundary(serverNow, blockMin) { const b = (blockMin || 5) * MIN; return Math.floor(serverNow / b) * b; }

  /**
   * Слить строки klines Binance в кеш минут (Map openTime → свеча).
   * Незакрытые свечи (closeTime ≥ serverNow) не кешируются. Повтор минуты заменяет запись, а не добавляется.
   */
  function mergeKlines(cache, rows, serverNow) {
    let added = 0;
    for (const r of rows || []) {
      if (!Array.isArray(r) || r.length < 8) continue;
      const o = Number(r[0]), ct = Number(r[6]);
      if (!Number.isFinite(o) || !Number.isFinite(ct) || o % MIN !== 0) continue;
      if (!(ct < serverNow)) continue; // свеча не закрыта
      if (!cache.has(o)) added++;
      cache.set(o, { t: o, open: r[1], high: r[2], low: r[3], close: r[4], quote: r[7], closeTime: ct });
    }
    return added;
  }

  /** Минуты окна [T−65 мин, T), которых нет в кеше. */
  function missingMinutes(cache, T, blockMin, baseBlocks) {
    const span = (blockMin || 5) * ((baseBlocks || 12) + 1);
    const miss = [];
    for (let t = T - span * MIN; t < T; t += MIN) if (!cache || !cache.has(t)) miss.push(t);
    return miss;
  }

  /**
   * Проверка одной закрытой минуты до агрегации: все цены — положительные числа, low ≤ open, close ≤ high,
   * оборот — неотрицательное число. Возвращает список нарушений (пустой — минута годна).
   */
  function minuteProblems(k) {
    const P = [];
    const o = dec(k.open), h = dec(k.high), l = dec(k.low), c = dec(k.close), q = dec(k.quote);
    const names = { open: o, high: h, low: l, close: c };
    for (const n in names) {
      if (!names[n]) P.push(n + ' не число');
      else if (!isPos(names[n])) P.push(n + ' ≤ 0');
    }
    if (!q) P.push('оборот не число');
    else if (isNeg(q)) P.push('отрицательный оборот');
    if (!P.length) {
      if (cmp(l, h) > 0) P.push('low > high');
      else if (cmp(o, h) > 0 || cmp(c, h) > 0 || cmp(o, l) < 0 || cmp(c, l) < 0) P.push('open/close вне high–low');
    }
    return P;
  }
  function hm(t) { return new Date(t).toISOString().slice(11, 16) + ' UTC'; }

  /** 61 закрытие минут [T−61, T) для корреляции; null, если хоть одной минуты нет или close не положителен. */
  function closes61(cache, T) {
    if (!cache) return null;
    const out = [];
    for (let t = T - 61 * MIN; t < T; t += MIN) {
      const k = cache.get(t);
      const c = k ? Number(k.close) : NaN;
      if (!(c > 0) || !Number.isFinite(c)) return null;
      out.push(c);
    }
    return out;
  }

  /**
   * Агрегаты среза из кеша минут: Q, 12 блоков базы, OHLC текущего блока, 61 закрытие для корреляции.
   * Приоритет: сначала полнота окна (complete=false → gap), затем проверка каждой из 65 минут (minuteProblems → invalid),
   * и только потом суммы. Отрицательный оборот одной минуты не может быть скрыт положительной суммой блока.
   */
  function aggregate(cache, T, cfg) {
    cfg = cfg || DEFAULT_CFG;
    const bm = cfg.blockMin, nb = cfg.baseBlocks, span = bm * (nb + 1);
    const miss = missingMinutes(cache, T, bm, nb);
    if (miss.length) return { complete: false, missing: miss };
    const mins = [];
    for (let t = T - span * MIN; t < T; t += MIN) mins.push(cache.get(t));
    const out = { complete: true, missing: [], minuteProblems: [] };
    for (const k of mins) {
      const p = minuteProblems(k);
      if (p.length) out.minuteProblems.push('минута ' + hm(k.t) + ': ' + p.join(', '));
    }
    const q = mins.map((k) => dec(k.quote));
    const bad = q.some((x) => !x);
    const sumBlock = (i) => { let s = ZERO; for (let j = i * bm; j < (i + 1) * bm; j++) s = add(s, q[j]); return s; };
    if (bad) { out.q5 = null; out.prev12 = null; }
    else {
      const blocks = []; for (let i = 0; i <= nb; i++) blocks.push(sumBlock(i));
      out.prev12 = blocks.slice(0, nb).map(asStr);
      out.q5 = asStr(blocks[nb]);
    }
    const cur = mins.slice(nb * bm);
    out.open = cur[0].open; out.close = cur[cur.length - 1].close;
    let hi = null, lo = null, hiS = null, loS = null;
    for (const k of cur) {
      const h = dec(k.high), l = dec(k.low);
      if (!h || !l) { hiS = loS = null; hi = lo = 'bad'; break; }
      if (hi === null || cmp(h, hi) > 0) { hi = h; hiS = k.high; }
      if (lo === null || cmp(l, lo) < 0) { lo = l; loS = k.low; }
    }
    out.high = hiS; out.low = loS;
    out.closes61 = closes61(cache, T);
    return out;
  }

  /**
   * Срез T устарел, как только наступила следующая пятиминутная граница (serverNow ≥ T + 5 мин), и остаётся
   * устаревшим до получения свежего снимка. Без окна ожидания. null — срез текущий.
   */
  function sliceStale(T, serverNow, blockMin) {
    if (!Number.isFinite(T) || !Number.isFinite(serverNow)) return 'Нет времени среза или сервера.';
    const Tnow = boundary(serverNow, blockMin);
    if (Tnow > T) return 'Наступила следующая пятиминутная граница, свежего среза ещё нет.';
    return null;
  }

  /** Возраст котировки по времени снимка биржи относительно времени сервера. Нет/недостоверное время → не свежая. */
  const FUTURE_TOLERANCE_MS = 1000;
  function quoteAge(quoteTimeMs, serverNowMs) {
    if (typeof quoteTimeMs === 'string' && /^\d+$/.test(quoteTimeMs)) quoteTimeMs = Number(quoteTimeMs);
    if (typeof quoteTimeMs !== 'number' || !Number.isInteger(quoteTimeMs) || quoteTimeMs <= 0) return { bad: 'нет времени котировки' };
    if (!Number.isFinite(serverNowMs)) return { bad: 'нет времени сервера' };
    const d = Math.round(serverNowMs) - quoteTimeMs;
    if (d < -FUTURE_TOLERANCE_MS) return { bad: 'время котировки в будущем' };
    return { ageS: R(BigInt(Math.max(0, d)), 1000n) };
  }

  /**
   * Случай для evaluate из кеша минут (живой режим и эталон минут).
   * input: { symbol, cache, T, turnover24, bid, ask, quoteTime, serverNow, btcCache }
   */
  function caseFromMinutes(input, cfg) {
    const agg = aggregate(input.cache || new Map(), input.T, cfg);
    const qa = quoteAge(input.quoteTime, input.serverNow);
    const btc = closes61(input.btcCache, input.T);
    return {
      symbol: input.symbol, turnover24: input.turnover24, q5: agg.q5, prev12: agg.prev12,
      open: agg.open, close: agg.close, high: agg.high, low: agg.low,
      bid: input.bid, ask: input.ask,
      quoteAgeS: qa.ageS || null, quoteTimeBad: qa.bad || null,
      complete: agg.complete, minuteProblems: agg.minuteProblems || [],
      btcCorr: agg.complete && agg.closes61 && btc ? btcCorr(agg.closes61, btc) : null,
      missing: agg.missing ? agg.missing.length : 0,
    };
  }
  /** Точное значение → десятичная строка (знаменатель — степень 10 после сумм десятичных чисел). */
  function asStr(a) {
    let q = a.q, k = 0;
    while (q % 10n === 0n) { q /= 10n; k++; }
    if (q !== 1n) return fixed(a, 12); // не должно случаться для сумм десятичных строк
    return fixed(a, k);
  }

  function returns(closes) {
    if (!Array.isArray(closes) || closes.length !== 61) return null;
    const out = [];
    for (let i = 1; i < closes.length; i++) {
      const a = closes[i - 1], b = closes[i];
      if (!(a > 0) || !(b > 0)) return null;
      out.push(b / a - 1);
    }
    return out;
  }
  function pearson(x, y) {
    if (!x || !y || x.length !== y.length || x.length < 2) return null;
    const n = x.length;
    let mx = 0, my = 0; for (let i = 0; i < n; i++) { mx += x[i]; my += y[i]; } mx /= n; my /= n;
    let sxx = 0, syy = 0, sxy = 0;
    for (let i = 0; i < n; i++) { const dx = x[i] - mx, dy = y[i] - my; sxx += dx * dx; syy += dy * dy; sxy += dx * dy; }
    if (sxx === 0 || syy === 0) return null;
    const r = sxy / Math.sqrt(sxx * syy);
    return Math.max(-1, Math.min(1, r));
  }
  /** Корреляция 60 синхронных одноминутных доходностей; null — BTC недоступен или ряд постоянен. */
  function btcCorr(closesSym, closesBtc) { return pearson(returns(closesSym), returns(closesBtc)); }

  // ---------- форматирование (ru) ----------
  function fmtNum(x, d, trim) {
    if (x == null || !Number.isFinite(x)) return '—';
    let s = Math.abs(x).toFixed(d);
    if (trim && s.indexOf('.') >= 0) s = s.replace(/\.?0+$/, '');
    const [i, f] = s.split('.');
    const ii = i.replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0');
    return (x < 0 && Number(s) !== 0 ? '−' : '') + ii + (f ? ',' + f : '');
  }
  /** Форматирование точного значения: округление по правилам fixed, затем разделители. */
  function fmtR(a, d) {
    if (a == null) return '—';
    const s = fixed(a, d);
    const neg = s[0] === '-';
    const [i, f] = (neg ? s.slice(1) : s).split('.');
    return (neg ? '−' : '') + i.replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0') + (f ? ',' + f : '');
  }
  function fmtInt(x) { return fmtNum(x, 0); }
  function fmtShort(x) {
    if (x == null || !Number.isFinite(x)) return '—';
    const a = Math.abs(x);
    if (a >= 1e9) return fmtNum(x / 1e9, 2, true) + '\u00a0млрд';
    if (a >= 1e6) return fmtNum(x / 1e6, 1, true) + '\u00a0млн';
    if (a >= 1e3) return fmtNum(x / 1e3, 0) + '\u00a0тыс.';
    return fmtNum(x, 0);
  }
  const kyivFmt = new Intl.DateTimeFormat('ru-RU', { timeZone: 'Europe/Kyiv', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  const kyivHM = new Intl.DateTimeFormat('ru-RU', { timeZone: 'Europe/Kyiv', hour: '2-digit', minute: '2-digit', hour12: false });
  const kyivDate = new Intl.DateTimeFormat('ru-RU', { timeZone: 'Europe/Kyiv', day: '2-digit', month: '2-digit', year: 'numeric' });
  function kyiv(ms, withSec) { return (withSec === false ? kyivHM : kyivFmt).format(new Date(ms)); }
  function kyivDay(ms) { return kyivDate.format(new Date(ms)); }

  // ---------- SCR-002 · журнал первого обнаружения (основа, без F1/R1) ----------
  /*
   * ПРАВИЛО ИДЕНТИЧНОСТИ ИДЕИ — гипотеза 0.1 для проверки Людочкой:
   *  1. Идея открывается, когда пара впервые проходит все пять условий (status = 'active') на годном срезе
   *     открытых данных. Момент — время сервера в мс в момент расчёта, а не граница блока: обнаружение
   *     может прийти внутри блока T (котировка живая, stale и спред меняются; находка 2 отчёта D2).
   *  2. Пока пара остаётся в списке активных на каждом следующем годном срезе (в том же блоке или в
   *     новом), это та же идея: новая запись не создаётся, обновляются «последний раз видна», блок
   *     последнего появления и счётчик появлений. Метрики момента обнаружения не меняются.
   *  3. Первый годный срез, где пары нет среди активных, закрывает идею. Причина — код первой причины
   *     исключения (gap, invalid, stale, low_24h, wide_spread, low_5m, normal_volume, narrow_range,
   *     no_ticker) или 'missing', если пары нет в срезе вовсе.
   *     ПРАВКА 22.12.2026: «нет годных данных» — не «условие не выполнено». Если по паре данных нет
   *     (dataFailure ниже), идея остаётся открытой с отметкой noData и ждёт первого годного ответа.
   *     Счётчик появлений и «последний раз видна» при этом не растут.
   *  4. Новое попадание после закрытия — новая идея с новым id, даже в том же блоке.
   *  5. Негодный срез (устарел по sliceStale, ошибка загрузчика, нет времени) ничего не открывает и не
   *     закрывает: ни одной записи не меняется.
   *  6. Смена версии правил не переносит идеи: у идеи хранится версия, при которой она открыта.
   * Поля сетапа, точки реакции, отмены и срока ждут F1/R1 и остаются null.
   */
  const JOURNAL_VERSION = 'SCR-002/0.1';
  const PENDING_F1R1 = Object.freeze({ setup: null, reactionPoint: null, invalidation: null, expiry: null, note: 'ждёт F1/R1' });

  function emptyJournal() { return { version: JOURNAL_VERSION, seq: 0, ideas: [], lastApplied: null }; }

  /** Метрики момента обнаружения: точные значения как десятичные строки (12 знаков), корреляция — число. */
  function ideaMetrics(r) {
    const m = r.m || {};
    const s = (a) => (a == null ? null : fixed(a, 12).replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, ''));
    return {
      q5: s(m.q5), median: s(m.median), ratio: s(m.ratio), range: s(m.range), spread: s(m.spread),
      change: s(m.change), turnover24: s(m.turnover24), quoteAgeS: s(m.quoteAgeS),
      close: s(m.close), btcCorr: typeof r.corr === 'number' && Number.isFinite(r.corr) ? r.corr : null,
    };
  }

  /**
   * По паре нет годных данных — судить об идее нельзя. Возвращает код причины или null (данные годные).
   * gap, invalid, no_ticker — свечей, котировки или оборота нет либо они ошибочны; stale — только когда у
   * котировки нет достоверного времени (верное время старше порога — настоящая причина);
   * 'missing' — пары нет в справочнике, но биржа отдаёт по ней свежую котировку (snap.unlisted).
   */
  function dataFailure(row, symbol, snap) {
    if (!row) return Array.isArray(snap.unlisted) && snap.unlisted.indexOf(symbol) >= 0 ? 'missing' : null;
    if (row.status === 'gap' || row.status === 'invalid' || row.status === 'no_ticker') return row.status;
    if (row.status === 'stale' && row.src && row.src.quoteTimeBad) return 'stale';
    return null;
  }

  /**
   * Применить снимок к журналу. Чистая функция: возвращает новый журнал и список изменений.
   * snap: { T, asOf (сервер, мс), active[], hidden[], source, cfg }.
   * opts: { serverNow — для проверки устаревания (по умолчанию snap.asOf), error — ошибка загрузчика }.
   * → { journal, changes: { opened[], updated[], closed[], held[] }, skipped: null | причина }
   * held — идеи, по которым в этом срезе нет годных данных: остались открытыми, x.noData = { since, lastAt, reason, count }.
   */
  function journalApply(journal, snap, opts) {
    opts = opts || {};
    const j = journal && Array.isArray(journal.ideas) ? journal : emptyJournal();
    const none = (why) => ({ journal: j, changes: { opened: [], updated: [], closed: [], held: [] }, skipped: why });
    if (opts.error) return none('ошибка загрузчика: ' + opts.error);
    if (!snap || !Number.isFinite(snap.T) || !Number.isFinite(snap.asOf)) return none('нет среза или времени');
    if (!Array.isArray(snap.active) || !Array.isArray(snap.hidden)) return none('неполный срез');
    if (!snap.active.length && !snap.hidden.length) return none('в срезе нет ни одной пары — это сбой данных, а не ноль совпадений');
    const cfg = snap.cfg || DEFAULT_CFG;
    const now = Number.isFinite(opts.serverNow) ? opts.serverNow : snap.asOf;
    const stale = sliceStale(snap.T, now, cfg.blockMin);
    if (stale) return none('срез устарел: ' + stale);
    // момент обнаружения — время сервера в момент расчёта (evalAt); у старых снимков — asOf
    const at = Number.isFinite(snap.evalAt) ? snap.evalAt : snap.asOf;
    if (boundary(at, cfg.blockMin) !== snap.T) return none('время расчёта вне блока среза');
    // повтор того же снимка или более старый — не меняет журнал
    const la = j.lastApplied;
    if (la && (at < la.asOf || (at === la.asOf && snap.T === la.T))) return none('снимок не новее уже учтённого');

    const ideas = j.ideas.map((x) => Object.assign({}, x));
    let seq = j.seq || 0;
    const open = new Map();
    for (const x of ideas) if (x.state === 'open') open.set(x.symbol, x);
    const activeSet = new Set(snap.active.map((r) => r.symbol));
    const hiddenBy = new Map(snap.hidden.map((r) => [r.symbol, r]));
    const changes = { opened: [], updated: [], closed: [], held: [] };

    for (const r of snap.active) {
      const x = open.get(r.symbol);
      if (x) {
        x.lastSeenAt = at; x.lastSeenT = snap.T; x.seenCount = (x.seenCount || 1) + 1;
        delete x.noData; // данные снова годные
        if (x.blocksSeen && x.blocksSeen.indexOf(snap.T) < 0) x.blocksSeen = x.blocksSeen.concat([snap.T]);
        changes.updated.push(x.id);
        continue;
      }
      seq++;
      const id = r.symbol + '-' + at + '-' + seq;
      const idea = {
        id, symbol: r.symbol, state: 'open',
        detectedAt: at, T: snap.T, insideBlockMs: at - snap.T,
        metrics: ideaMetrics(r),
        rulesVersion: cfg.version || null, source: snap.source || null,
        lastSeenAt: at, lastSeenT: snap.T, seenCount: 1, blocksSeen: [snap.T],
        closedAt: null, closedT: null, closeReason: null,
        f1r1: Object.assign({}, PENDING_F1R1),
      };
      ideas.push(idea); open.set(r.symbol, idea);
      changes.opened.push(id);
    }
    for (const [sym, x] of open) {
      if (activeSet.has(sym)) continue;
      const h = hiddenBy.get(sym);
      const fail = dataFailure(h, sym, snap);
      if (fail) {
        const nd = x.noData;
        x.noData = { since: nd ? nd.since : at, lastAt: at, reason: fail, count: (nd ? nd.count : 0) + 1 };
        changes.held.push(x.id);
        continue;
      }
      x.state = 'closed'; x.closedAt = at; x.closedT = snap.T;
      x.closeReason = h ? h.status : 'missing';
      changes.closed.push(x.id);
    }
    return {
      journal: { version: JOURNAL_VERSION, seq, ideas, lastApplied: { T: snap.T, asOf: at } },
      changes, skipped: null,
    };
  }

  /** Проверка формы журнала после чтения из хранилища; при порче — пустой журнал и признак. */
  function journalRestore(raw) {
    let j = raw;
    if (typeof raw === 'string') { try { j = JSON.parse(raw); } catch (e) { return { journal: emptyJournal(), error: 'журнал не читается: ' + e.message }; } }
    if (!j || typeof j !== 'object') return { journal: emptyJournal(), error: 'журнал не читается: ожидался объект' };
    if (j.version !== JOURNAL_VERSION || !Array.isArray(j.ideas)) return { journal: emptyJournal(), error: 'неизвестная версия журнала: ' + j.version };
    return { journal: j, error: null };
  }

  // ---------- SCR-004 · запись полного среза (для D3 и V3) ----------
  /*
   * Одна запись — один расчёт (успешный) или одна ошибка обновления. Строка NDJSON, формат SLICE/0.1.
   * Успешный расчёт хранит ВСЕ пары справочника:
   *   rows — детально проверенные (оборот 24 ч ≥ порога): метрики и первая причина (status);
   *   pre  — отсеянные по обороту 24 ч до загрузки свечей: [символ, оборот 24 ч];
   *   noTicker — без суточного оборота.
   * Числа — десятичные строки (точные суммы как есть, отношения — до 10 знаков). Время — мс UTC сервера.
   * Покрытие наблюдением: граница без записи 'ok' значит «не наблюдали» (страница закрыта, сбой) —
   * это не то же самое, что «пара не прошла отбор».
   */
  const SLICE_VERSION = 'SLICE/0.1';
  const SLICE_COLS = ['symbol', 'status', 'q5', 'median', 'ratio', 'range', 'spread', 'change', 'turnover24',
    'open', 'high', 'low', 'close', 'bid', 'ask', 'quoteAgeS', 'btcCorr', 'missingMin', 'problems'];
  function sliceNum(a) {
    if (a == null) return null;
    const s = fixed(a, 10);
    return s.indexOf('.') >= 0 ? s.replace(/0+$/, '').replace(/\.$/, '') : s;
  }
  function sliceRecord(snap) {
    const cfg = snap.cfg || DEFAULT_CFG;
    const all = snap.active.concat(snap.hidden);
    const rows = [], pre = [], noTicker = [];
    for (const r of all) {
      if (r.prefilter) { pre.push([r.symbol, sliceNum(r.m && r.m.turnover24)]); continue; }
      if (r.status === 'no_ticker') { noTicker.push(r.symbol); continue; }
      const m = r.m || {};
      rows.push([r.symbol, r.status, sliceNum(m.q5), sliceNum(m.median), sliceNum(m.ratio), sliceNum(m.range), sliceNum(m.spread),
        sliceNum(m.change), sliceNum(m.turnover24), sliceNum(m.open), sliceNum(m.high), sliceNum(m.low), sliceNum(m.close),
        sliceNum(m.bid), sliceNum(m.ask), sliceNum(m.quoteAgeS),
        typeof r.corr === 'number' && Number.isFinite(r.corr) ? Number(r.corr.toFixed(6)) : null,
        r.src && r.src.missing ? r.src.missing : 0,
        r.problems && r.problems.length ? r.problems.join('; ') : null]);
    }
    const bySym = (a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
    rows.sort(bySym); pre.sort(bySym); noTicker.sort();
    const at = Number.isFinite(snap.evalAt) ? snap.evalAt : snap.asOf;
    const q = snap.quality || {};
    return {
      v: SLICE_VERSION, kind: 'ok', key: at, T: snap.T, evalAt: at, asOf: snap.asOf,
      rules: cfg.version || null,
      thresholds: { min24: cfg.min24, min5: cfg.min5, minRatio: cfg.minRatio, minRange: cfg.minRange, maxSpread: cfg.maxSpread, maxQuoteAgeS: cfg.maxQuoteAgeS },
      source: snap.source || null, newness: q.newness || null,
      checked: snap.checked, detailed: snap.detailed, btcOk: !!snap.btcOk,
      requests: snap.requests == null ? null : snap.requests, weight: snap.weight == null ? null : snap.weight,
      sourceErrors: q.sourceErrors || [],
      unlisted: snap.unlisted || [],
      active: snap.active.map((r) => r.symbol),
      cols: SLICE_COLS, rows, pre, noTicker,
    };
  }
  /** Запись об ошибке обновления: граница, на которой срез не получен, и показанный блок. */
  function sliceErrorRecord(serverNow, message, shownT, cfg) {
    cfg = cfg || DEFAULT_CFG;
    const at = Math.round(serverNow);
    return { v: SLICE_VERSION, kind: 'error', key: at, at, T: boundary(at, cfg.blockMin), shownT: Number.isFinite(shownT) ? shownT : null, message: String(message || '') };
  }

  const api = {
    SLICE_VERSION, SLICE_COLS, sliceRecord, sliceErrorRecord,
    R, dec, add, sub, mul, div, cmp, toNum, fixed, median,
    JOURNAL_VERSION, PENDING_F1R1, emptyJournal, ideaMetrics, dataFailure, journalApply, journalRestore,
    DEFAULT_CFG, REASONS, reasonText, fromFixture, evaluate, defaultCompare, sortActive, screen,
    MIN, boundary, mergeKlines, missingMinutes, minuteProblems, closes61, aggregate, quoteAge, caseFromMinutes, sliceStale, returns, pearson, btcCorr,
    fmtNum, fmtR, fmtInt, fmtShort, kyiv, kyivDay,
  };
  root.SCR = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);

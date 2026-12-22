/* SCR-001 · проверки ядра и режима открытых данных (без сети: источник подменяется имитацией). */
(async function () {
  'use strict';
  const S = window.SCR;
  const out = [];
  let group = '';
  const ok = (cond, name, info) => out.push({ group, name, pass: !!cond, info: info == null ? '' : String(info) });
  const eqR = (a, b) => a && b && S.cmp(a, b) === 0;
  const D = S.dec;
  const MIN = 60000;

  // ---------- 1. Фикстура ----------
  group = 'Фикстура SCR-001.json';
  const fx = await (await fetch('../fixture/SCR-001.json', { cache: 'no-store' })).json();
  const cases = fx.cases.map(S.fromFixture);
  const r = S.screen(cases);
  for (const x of r.all) ok(x.status === x.src.expected, x.id + ' ' + x.symbol + ' → ' + x.src.expected, 'получено ' + x.status);
  const matched = r.all.filter((x) => x.status === x.src.expected).length;
  ok(matched === 15 && r.all.length === 15, '15 из 15 expected совпадают', matched + '/' + r.all.length);
  ok(r.active.length === 6 && r.hidden.length === 9, 'видно 6 пар и 9 скрытых', r.active.length + ' / ' + r.hidden.length);
  ok(JSON.stringify(r.active.map((x) => x.symbol)) === JSON.stringify(fx.expected_order), 'порядок LUMA, NORD, SOLIS, JUNO, ORBI, MIRA', r.active.map((x) => x.symbol).join(','));
  ok(r.all.every((x) => /USDT$/.test(x.symbol)) && fx.synthetic === true, 'все строки — синтетические пары USDT');
  ok(r.hidden.every((x) => S.REASONS.indexOf(x.status) >= 0), 'у каждой скрытой — код первой причины из списка');
  const by = Object.fromEntries(r.all.map((x) => [x.symbol, x]));
  ok(eqR(by.LUMAUSDT.m.median, D('100000')) && eqR(by.LUMAUSDT.m.ratio, D('4.8')), 'LUMA: 480 000 / 100 000 = 4,8 (медиана — среднее 6-го и 7-го)', S.fixed(by.LUMAUSDT.m.ratio, 6));
  ok(by.NORDUSDT.status === 'active' && eqR(by.NORDUSDT.m.change, D('-1.25')), 'NORD с падением −1,25% остаётся в списке', S.fixed(by.NORDUSDT.m.change, 4));
  ok(by.BETAUSDT.status === 'wide_spread' && eqR(by.BETAUSDT.m.ratio, D('11')) && eqR(by.BETAUSDT.m.spread, D('0.11')), 'BETA при 11× отклоняется из-за спреда 0,11%', S.fixed(by.BETAUSDT.m.spread, 6));
  const mira = by.MIRAUSDT;
  ok(mira.status === 'active' && eqR(mira.m.ratio, D('2')) && eqR(mira.m.range, D('1')) && eqR(mira.m.spread, D('0.1')) &&
     eqR(mira.m.turnover24, D('10000000')) && eqR(mira.m.q5, D('100000')) && eqR(mira.m.quoteAgeS, D('5')) && mira.corr === null,
     'MIRA проходит ровно на границах без корреляции');
  const ju = by.JUNOUSDT, orb = by.ORBIUSDT;
  ok(eqR(ju.m.ratio, orb.m.ratio) && eqR(ju.m.range, orb.m.range) && eqR(ju.m.spread, orb.m.spread) &&
     r.active.findIndex((x) => x.symbol === 'JUNOUSDT') + 1 === r.active.findIndex((x) => x.symbol === 'ORBIUSDT'),
     'JUNO и ORBI равны по росту, размаху и спреду — сортируются по символу');
  ok(by.PICOUSDT.problems.some((p) => /нулевая база/.test(p)), 'PICO: invalid из-за нулевой базы');
  ok(by.ALBAUSDT.problems.some((p) => /ask ниже bid/.test(p)), 'ALBA: invalid из-за ask < bid');
  ok(by.CORAUSDT.status === 'gap' && by.ZETAUSDT.status === 'stale' && by.ARCOUSDT.status === 'low_24h', 'CORA gap, ZETA stale (6 с), ARCO low_24h (9,99 млн)');
  // перестановка входа не меняет порядок
  let stable = true;
  for (let k = 0; k < 25; k++) {
    const sh = cases.slice().sort(() => Math.random() - 0.5);
    if (JSON.stringify(S.screen(sh).active.map((x) => x.symbol)) !== JSON.stringify(fx.expected_order)) stable = false;
  }
  ok(stable, 'порядок предсказуем при любой перестановке входа (25 перемешиваний)');

  // ---------- 2. Точная арифметика и границы ----------
  group = 'Десятичная арифметика и границы';
  ok(eqR(S.add(D('0.1'), D('0.2')), D('0.3')), '0,1 + 0,2 = 0,3 точно');
  ok(eqR(D(1e-7), D('0.0000001')) && eqR(D('1E3'), D('1000')) && D('abc') === null && D(NaN) === null && D(null) === null, 'разбор чисел и отказ на нечисловых');
  ok(S.fixed(D('0.125'), 2) === '0.13' && S.fixed(D('-0.125'), 2) === '-0.13' && S.fixed(D('2'), 0) === '2', 'округление только для показа, половина от нуля');
  const base = S.fromFixture(fx.cases.find((c) => c.symbol === 'MIRAUSDT'));
  const mut = (p) => S.evaluate(Object.assign({}, base, p)).status;
  ok(mut({ quoteAgeS: 5.000001 }) === 'stale', 'котировка 5,000001 с → stale');
  ok(mut({ turnover24: 9999999.99 }) === 'low_24h', 'оборот 24 ч 9 999 999,99 → low_24h');
  ok(mut({ q5: 99999.99 }) === 'low_5m', 'оборот 5 мин 99 999,99 → low_5m');
  ok(mut({ ask: 99.6499 }) === 'wide_spread', 'спред чуть шире 0,10% → wide_spread');
  ok(mut({ high: 100.19999 }) === 'narrow_range', 'размах чуть меньше 1% → narrow_range');
  ok(mut({ q5: 99999.99, turnover24: 1 }) === 'low_24h', 'первая причина — по порядку проверок');
  ok(mut({ complete: false, ask: 1, bid: 2 }) === 'gap', 'gap проверяется раньше invalid');
  ok(mut({ ask: 1, bid: 2, quoteAgeS: 99 }) === 'invalid', 'invalid раньше stale');

  group = 'invalid: ошибочные и неполные числа';
  ok(mut({ bid: null }) === 'invalid', 'пустое значение');
  ok(mut({ close: NaN }) === 'invalid', 'NaN');
  ok(mut({ low: 0 }) === 'invalid', 'нулевая цена');
  ok(mut({ open: -1 }) === 'invalid', 'отрицательная цена');
  ok(mut({ turnover24: -5 }) === 'invalid', 'отрицательный оборот 24 ч');
  ok(mut({ prev12: base.prev12.slice(0, 11) }) === 'invalid', 'в базе 11 блоков вместо 12');
  ok(mut({ prev12: base.prev12.map((x, i) => (i === 3 ? -1 : x)) }) === 'invalid', 'отрицательный оборот блока базы');
  ok(mut({ high: 99 }) === 'invalid', 'high ниже low / вне диапазона');
  ok(mut({ quoteAgeS: 'x' }) === 'invalid', 'нечисловой возраст котировки');

  // ---------- 3. Минутные данные ----------
  group = 'Минутные данные: срез, дубли, разрыв';
  const T = Date.parse('2026-12-21T13:30:00Z');
  ok(S.boundary(Date.parse('2026-12-21T13:30:02Z')) === T && S.boundary(T - 1) === T - 5 * MIN, 'граница среза — целая пятиминутка UTC');
  // 70 минут истории: база 10 000 USDT/мин, текущий блок 25 000 USDT/мин
  function kl(t, q, o, h, l, c) { return [t, String(o), String(h), String(l), String(c), '1', t + MIN - 1, String(q), 1, '0', '0', '0']; }
  function series(T, opt) {
    const rows = [];
    for (let t = T - 70 * MIN; t < T; t += MIN) {
      const cur = t >= T - 5 * MIN;
      const i = (t - (T - 70 * MIN)) / MIN;
      const c = 100 + (cur ? (t - (T - 5 * MIN)) / MIN * 0.3 : Math.sin(i) * 0.05);
      rows.push(kl(t, cur ? opt.qCur : opt.qBase, c - 0.01, c + 0.1, c - 0.1, c));
    }
    return rows;
  }
  const rows = series(T, { qBase: '10000', qCur: '25000' });
  const serverNow = T + 3000;
  const c1 = new Map();
  S.mergeKlines(c1, rows, serverNow);
  const a1 = S.aggregate(c1, T);
  const e1 = S.evaluate(Object.assign({ symbol: 'XUSDT', turnover24: '50000000', bid: '101.19', ask: '101.21', quoteAgeS: '1' }, a1));
  ok(a1.complete && a1.q5 === '125000' && a1.prev12.every((x) => x === '50000'), 'Q и 12 блоков базы из 65 закрытых минут', a1.q5);
  ok(eqR(e1.m.ratio, D('2.5')) && e1.status === 'active', 'рост оборота 125 000 / 50 000 = 2,5', e1.status);
  ok(a1.closes61.length === 61, '61 закрытие для 60 доходностей');
  // незакрытая свеча
  const c2 = new Map();
  const unclosed = kl(T, '99999999', 100, 130, 90, 120);
  S.mergeKlines(c2, rows.concat([unclosed]), serverNow);
  const a2 = S.aggregate(c2, T);
  ok(!c2.has(T) && JSON.stringify(a2) === JSON.stringify(a1), 'незакрытая свеча не попадает в кеш и не меняет срез');
  // незакрытая свеча внутри окна (свеча T−1 мин ещё не закрыта на момент запроса)
  const c2b = new Map();
  S.mergeKlines(c2b, rows, T - 30000);
  ok(!c2b.has(T - MIN) && S.aggregate(c2b, T).complete === false, 'свеча, не закрытая на момент запроса, не кешируется → срез неполный, а не ложный');
  // повтор минуты
  const c3 = new Map();
  S.mergeKlines(c3, rows, serverNow);
  S.mergeKlines(c3, rows.slice(-10), serverNow);
  S.mergeKlines(c3, [rows[rows.length - 1], rows[rows.length - 1]], serverNow);
  ok(S.aggregate(c3, T).q5 === '125000', 'повтор минуты не удваивает оборот');
  // разрыв и восстановление: база без всплеска
  const flat = series(T, { qBase: '30000', qCur: '30000' });
  const c4 = new Map();
  S.mergeKlines(c4, flat.filter((k) => k[0] !== T - 30 * MIN && k[0] !== T - 31 * MIN), serverNow);
  const a4 = S.aggregate(c4, T);
  const e4 = S.evaluate(Object.assign({ symbol: 'YUSDT', turnover24: '50000000', bid: '101.19', ask: '101.21', quoteAgeS: '1' }, a4));
  ok(!a4.complete && a4.missing.length === 2 && e4.status === 'gap', 'разрыв двух минут → gap, пропуск не считается нулём', e4.status);
  S.mergeKlines(c4, flat, serverNow);
  const a5 = S.aggregate(c4, T);
  const e5 = S.evaluate(Object.assign({ symbol: 'YUSDT', turnover24: '50000000', bid: '101.19', ask: '101.21', quoteAgeS: '1' }, a5));
  ok(a5.complete && eqR(e5.m.ratio, D('1')) && e5.status === 'normal_volume', 'после догрузки рост оборота 1,0 — ложного всплеска нет', S.fixed(e5.m.ratio, 2));
  // разрыв в текущем блоке
  const c6 = new Map();
  S.mergeKlines(c6, flat.filter((k) => k[0] !== T - 2 * MIN), serverNow);
  ok(S.aggregate(c6, T).complete === false, 'разрыв в текущем блоке → gap');
  // пропущенная минута в начале окна (T−65)
  const c7 = new Map();
  S.mergeKlines(c7, flat.filter((k) => k[0] !== T - 65 * MIN), serverNow);
  ok(S.aggregate(c7, T).missing.length === 1 && S.missingMinutes(c7, T)[0] === T - 65 * MIN, 'окно ровно 65 минут [T−65, T)');
  // OHLC текущего блока
  ok(a1.open === rows[rows.length - 5][1] && a1.close === rows[rows.length - 1][4], 'open — первой минуты блока, close — последней');

  // ---------- 3a. Эталон минут Людочки (проект/SCR-001-minutes.json) ----------
  group = 'Эталон минут SCR-001-minutes.json (M01–M24)';
  const mfx = await (await fetch('../fixture/SCR-001-minutes.json', { cache: 'no-store' })).json();
  function ptr(path) { return path.split('/').slice(1).map((s) => s.replace(/~1/g, '/').replace(/~0/g, '~')); }
  function getAt(doc, parts) { let o = doc; for (const p of parts) o = o[p]; return o; }
  function applyPatch(doc, ops) {
    doc = JSON.parse(JSON.stringify(doc));
    for (const op of ops) {
      const parts = ptr(op.path), key = parts.pop(), parent = getAt(doc, parts);
      const put = (val) => { if (Array.isArray(parent)) parent.splice(key === '-' ? parent.length : Number(key), 0, val); else parent[key] = val; };
      if (op.op === 'add') put(op.value);
      else if (op.op === 'remove') { if (Array.isArray(parent)) parent.splice(Number(key), 1); else delete parent[key]; }
      else if (op.op === 'replace') parent[Array.isArray(parent) ? Number(key) : key] = op.value;
      else if (op.op === 'move') {
        const fp = ptr(op.from), fk = fp.pop(), fpar = getAt(doc, fp);
        const v = Array.isArray(fpar) ? fpar.splice(Number(fk), 1)[0] : fpar[fk];
        if (!Array.isArray(fpar)) delete fpar[fk];
        put(v);
      } else throw new Error('op ' + op.op);
    }
    return doc;
  }
  function runMinutes(b) {
    const Tm = S.boundary(b.as_of_ms);
    const cache = new Map();
    S.mergeKlines(cache, b.minutes.map((m) => [m[0], m[1], m[2], m[3], m[4], '0', m[0] + MIN - 1, m[5]]), b.as_of_ms);
    const btc = new Map();
    for (const x of b.btc) btc.set(x[0], { t: x[0], close: x[1] });
    const c = S.caseFromMinutes({ symbol: b.symbol, cache, T: Tm, turnover24: b.turnover24_usdt, bid: b.bid, ask: b.ask,
      quoteTime: b.quote_ms, serverNow: b.as_of_ms, btcCache: btc });
    return S.evaluate(c);
  }
  function resultOf(e) {
    return { code: e.status, q5_usdt: e.m.q5, previous12_q5_usdt: e.m.prev12, median_usdt: e.m.median, ratio: e.m.ratio,
      range_pct: e.m.range, change_pct: e.m.change, spread_pct: e.m.spread, btc_corr_60m: e.corr };
  }
  function sameVal(k, got, exp) {
    if (k === 'btc_corr_60m') return exp === null ? got === null : (got !== null && Math.abs(got - exp) <= 1e-8);
    if (k === 'code') return got === exp;
    if (Array.isArray(exp)) return Array.isArray(got) && got.length === exp.length && exp.every((x, i) => got[i] && S.cmp(got[i], D(x)) === 0);
    return got != null && S.cmp(got, D(exp)) === 0;
  }
  let mPass = 0;
  for (const mc of mfx.cases) {
    const e = runMinutes(applyPatch(mfx.base, mc.patch));
    const exp = Object.assign({}, mfx.expected_base, mc.expect);
    const res = resultOf(e);
    let good;
    if (exp.code !== 'active') good = res.code === exp.code;
    else good = Object.keys(exp).every((k) => sameVal(k, res[k], exp[k]));
    const bad = exp.code === 'active' ? Object.keys(exp).filter((k) => !sameVal(k, res[k], exp[k])) : [];
    if (good) mPass++;
    ok(good, mc.id + ' ' + mc.name + ' → ' + exp.code, 'получено ' + res.code + (bad.length ? '; расходятся ' + bad.join(', ') : '') + (e.problems.length ? '; ' + e.problems.join('; ') : ''));
  }
  ok(mPass === mfx.cases.length, mfx.cases.length + ' из ' + mfx.cases.length + ' случаев эталона минут', mPass);

  group = 'Регрессия M17: проверка каждой из 65 минут до агрегации';
  const mm = (patch) => runMinutes(applyPatch(mfx.base, patch));
  const e17 = mm([{ op: 'replace', path: '/minutes/63/5', value: '-1' }]);
  ok(e17.status === 'invalid' && e17.problems.some((p) => /отрицательный оборот/.test(p)), 'M17: отрицательный оборот одной минуты текущего блока → invalid', e17.status);
  ok(mm([{ op: 'replace', path: '/minutes/10/5', value: '-0.01' }]).status === 'invalid', 'отрицательный оборот минуты базы → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/12/1', value: '0' }]).status === 'invalid', 'нулевой open внутри базы → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/20/2', value: '0' }]).status === 'invalid', 'нулевой high внутри базы → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/30/3', value: '' }]).status === 'invalid', 'пустой low внутри базы → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/40/4', value: null }]).status === 'invalid', 'пустой close внутри базы → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/5/5', value: 'abc' }]).status === 'invalid', 'нечисловой оборот минуты базы → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/62/1', value: '-99.80' }]).status === 'invalid', 'отрицательный open промежуточной свечи текущего блока → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/25/3', value: '100.20' }]).status === 'invalid', 'low > high в минуте базы → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/61/1', value: '100.90' }]).status === 'invalid', 'open выше high в промежуточной свече → invalid');
  ok(mm([{ op: 'replace', path: '/minutes/63/5', value: '-1' }, { op: 'remove', path: '/minutes/20' }]).status === 'gap', 'при одновременном пропуске минуты приоритет у gap');
  ok(mm([{ op: 'replace', path: '/minutes/63/5', value: '0' }]).status !== 'invalid', 'нулевой оборот отдельной минуты допустим');

  group = 'Время котировки (M12/M13)';
  ok(mm([{ op: 'replace', path: '/quote_ms', value: 1797859797000 }]).status === 'active', 'ровно 5000 мс → свежая');
  ok(mm([{ op: 'replace', path: '/quote_ms', value: 1797859796999 }]).status === 'stale', '5001 мс → stale');
  ok(mm([{ op: 'remove', path: '/quote_ms' }]).status === 'stale', 'нет времени котировки → stale, не свежая');
  ok(mm([{ op: 'replace', path: '/quote_ms', value: 'abc' }]).status === 'stale', 'недостоверное время котировки → stale');
  ok(mm([{ op: 'replace', path: '/quote_ms', value: 1797859810000 }]).status === 'stale', 'время котировки из будущего (> 1 с) → stale');
  ok(mm([{ op: 'replace', path: '/quote_ms', value: 1797859802500 }]).status === 'active', 'опережение до 1 с (сдвиг часов) → возраст 0');

  group = 'Устаревание показанного среза (экран)';
  const Ts = Date.parse('2026-12-21T13:30:00Z');
  ok(S.sliceStale(Ts, Ts + 2000) === null && S.sliceStale(Ts, Ts + 299999) === null, 'до следующей границы срез текущий (T+2 с, T+299,999 с)');
  ok(S.sliceStale(Ts, Ts + 300000) !== null, 'T+5 мин ровно → устарел');
  ok(S.sliceStale(Ts, Ts + 390001) !== null, 'T+390 001 мс → устарел');
  ok(S.sliceStale(Ts, Ts + 600000) !== null && S.sliceStale(Ts, Ts + 600000 + 89999) !== null, 'T+10 мин и следующие 90 с → устарел, без окна «свежести»');
  ok(S.sliceStale(Ts, NaN) !== null, 'нет времени сервера → устарел');

  // ---------- 4. Корреляция ----------
  group = 'Связь с BTC';
  const cl = Array.from({ length: 61 }, (_, i) => 100 + Math.sin(i / 3) + i * 0.01);
  ok(Math.abs(S.btcCorr(cl, cl) - 1) < 1e-12, 'одинаковые ряды → 1');
  const inv = [100]; for (let i = 1; i < 61; i++) inv.push(inv[i - 1] * (1 - (cl[i] / cl[i - 1] - 1)));
  ok(S.btcCorr(cl, inv) < -0.999, 'зеркальные доходности → около −1', S.btcCorr(cl, inv));
  ok(S.btcCorr(cl, Array(61).fill(5)) === null, 'постоянный ряд BTC → «—»');
  ok(S.btcCorr(cl, null) === null, 'BTC недоступен → «—»');
  ok(S.btcCorr(cl.slice(1), cl.slice(1)) === null, 'меньше 61 закрытия → «—»');
  const e6 = S.evaluate(Object.assign({}, base, { btcCorr: -0.99 }));
  ok(e6.status === 'active', 'знак и величина корреляции не блокируют включение');

  // ---------- 5. Режим открытых данных на имитации ----------
  group = 'Открытые данные: имитация Binance';
  const T0 = Date.parse('2026-12-21T13:30:00Z');
  let clock = T0 + 2000;
  const log = [];
  let failMode = null;
  const SYMS = [
    { symbol: 'AAAUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'spike' },
    { symbol: 'BBBUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '20000000', kind: 'flat' },
    { symbol: 'CCCUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '5000000', kind: 'flat' },
    { symbol: 'BTCUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '9000000000', kind: 'btc' },
    { symbol: 'FFFUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '30000000', kind: 'hole' },
    { symbol: 'DDDUSDT', contractType: 'CURRENT_QUARTER', quoteAsset: 'USDT', status: 'TRADING', vol: '90000000', kind: 'flat' },
    { symbol: 'EEEUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'SETTLING', vol: '90000000', kind: 'flat' },
    { symbol: 'GGGUSDC', contractType: 'PERPETUAL', quoteAsset: 'USDC', status: 'TRADING', vol: '90000000', kind: 'flat' },
  ];
  function minuteRow(s, t) {
    const i = t / MIN;
    if (s.kind === 'hole' && t === T0 - 20 * MIN) return null;
    const blockStart = Math.floor(t / (5 * MIN)) * 5 * MIN;
    const spike = (s.kind === 'spike' || s.kind === 'neg') && blockStart === T0 - 5 * MIN;
    const c = 100 + (spike ? (t - blockStart) / MIN * 0.4 : Math.sin(i * (s.kind === 'btc' ? 0.7 : 0.9)) * 0.05);
    const qv = s.kind === 'neg' && t === T0 - 2 * MIN ? '-1' : spike ? '80000' : '30000';
    return kl(t, qv, (c - 0.01).toFixed(4), (c + 0.05).toFixed(4), (c - 0.06).toFixed(4), c.toFixed(4));
  }
  const mock = async (url) => {
    const u = new URL(url);
    log.push(u.pathname + u.search);
    if (failMode === 'net') throw new TypeError('Failed to fetch');
    const resp = (status, body, headers) => ({ ok: status >= 200 && status < 300, status, json: async () => body, headers: { get: (k) => (headers || {})[k] } });
    if (failMode === '429') return resp(429, {}, { 'Retry-After': '30' });
    const p = u.pathname, q = u.searchParams;
    if (p === '/fapi/v1/time') return resp(200, { serverTime: clock });
    if (p === '/fapi/v1/exchangeInfo') return resp(200, { symbols: SYMS.map(({ symbol, contractType, quoteAsset, status }) => ({ symbol, contractType, quoteAsset, status })) });
    if (p === '/fapi/v1/ticker/24hr') return resp(200, SYMS.map((s) => ({ symbol: s.symbol, quoteVolume: s.vol })));
    if (p === '/fapi/v1/ticker/bookTicker') return resp(200, SYMS.map((s) => {
      const b = { symbol: s.symbol, bidPrice: '101.99', askPrice: '102.01' };
      if (s.bookAge !== 'none') b.time = clock - (s.bookAge || 0);
      return b;
    }));
    if (p === '/fapi/v1/klines') {
      const s = SYMS.find((x) => x.symbol === q.get('symbol'));
      const iv = q.get('interval') === '5m' ? 5 * MIN : MIN;
      const end = Number(q.get('endTime') || clock), lim = Number(q.get('limit'));
      let start = q.get('startTime') ? Number(q.get('startTime')) : Math.floor(end / iv) * iv - (lim - 1) * iv;
      const out = [];
      for (let t = start; t <= end && out.length < lim; t += iv) { const k = minuteRow(s, t); if (k) { k[6] = t + iv - 1; out.push(k); } }
      // биржа отдаёт и текущую незакрытую свечу, если endTime её захватывает
      if (s.symbol === 'DUPUSDT' && out.length) out.push(out[out.length - 1].slice()); // источник повторил минуту
      return resp(200, out);
    }
    return resp(404, {});
  };
  const L = new window.SCRLive.LiveSource({ fetch: mock, now: () => clock, minRefreshMs: 0 });
  const s1 = await L.refresh();
  const st1 = Object.fromEntries(s1.active.concat(s1.hidden).map((x) => [x.symbol, x]));
  ok(s1.checked === 5, 'справочник: только бессрочные USDT в статусе TRADING (5 из 8)', s1.checked);
  ok(s1.detailed === 4, 'минутная история только для оборота 24 ч ≥ 10 млн (+BTC)', s1.detailed);
  ok(!log.some((x) => /symbol=CCCUSDT/.test(x)), 'для отсеянной по суткам пары свечи не запрашивались');
  ok(st1.AAAUSDT && st1.AAAUSDT.status === 'active' && eqR(st1.AAAUSDT.m.ratio, S.div(D('400000'), D('150000'))), 'AAA: всплеск 400 000 / 150 000 → active', st1.AAAUSDT && st1.AAAUSDT.status);
  ok(st1.AAAUSDT.corr !== null, 'связь с BTC посчитана по 60 доходностям', st1.AAAUSDT.corr);
  ok(st1.BBBUSDT.status === 'normal_volume', 'BBB: ровный оборот → normal_volume');
  ok(st1.CCCUSDT.status === 'low_24h' && st1.CCCUSDT.prefilter, 'CCC: low_24h до загрузки истории');
  ok(st1.FFFUSDT.status === 'gap' && s1.noData === 1, 'FFF: пропуск минуты на бирже → gap, «без данных» = 1');
  const kl1 = log.filter((x) => /klines/.test(x)).length;
  ok(kl1 === 4 && s1.requests === 8, 'первое обновление: 4 запроса свечей, всего 8 запросов', 'klines ' + kl1 + ', всего ' + s1.requests);
  // второй срез: догрузка только недостающих минут
  log.length = 0;
  clock = T0 + 5 * MIN + 4000;
  const s2 = await L.refresh();
  const aaaReq = log.find((x) => /klines\?symbol=AAAUSDT/.test(x));
  ok(s2.T === T0 + 5 * MIN && aaaReq && new URLSearchParams(aaaReq.split('?')[1]).get('startTime') === String(T0), 'следующий срез: свечи догружаются с первой недостающей минуты', aaaReq);
  ok(!log.some((x) => /exchangeInfo/.test(x)), 'справочник кешируется (не запрашивается каждый раз)');
  const st2 = Object.fromEntries(s2.active.concat(s2.hidden).map((x) => [x.symbol, x]));
  ok(st2.AAAUSDT.status === 'normal_volume', 'на новом срезе всплеск ушёл в базу — AAA выпала с причиной', st2.AAAUSDT.status);
  const q1 = s1.quality, q2 = s2.quality;
  ok(q1.newness === 'первый' && q2.newness === 'новый' && q1.boundaryOk && q2.boundaryOk, 'D2: срез помечен как первый, затем новый; граница совпадает со временем расчёта');
  ok(q1.added === q1.rows - q1.unclosed - q1.dupInResponse - q1.overlap && q2.added === q2.rows - q2.unclosed - q2.dupInResponse - q2.overlap, 'D2: счётчики строк свечей сходятся', JSON.stringify(q2));
  ok(q2.overlap > 0 && q2.requested === 4, 'D2: при догрузке FFF строки, уже бывшие в кеше, учтены как перекрытие и не добавлены', 'overlap ' + q2.overlap + ', запросов ' + q2.requested);
  log.length = 0;
  clock = T0 + 5 * MIN + 30000;
  const s2b = await L.refresh();
  ok(s2b.quality.newness === 'тот же блок' && s2b.quality.requested === 1 && s2b.quality.cached === 3, 'D2: повтор в том же блоке помечен «тот же блок», свечи из кеша (кроме пары с дырой)', JSON.stringify({ n: s2b.quality.newness, r: s2b.quality.requested, c: s2b.quality.cached }));
  // ошибка сети
  failMode = 'net';
  clock = T0 + 10 * MIN + 4000;
  const lastOk = L.lastSuccessAt;
  let threw = false;
  try { await L.refresh(); } catch (e) { threw = true; }
  ok(threw && L.error && L.snapshot.T === T0 + 5 * MIN && L.lastSuccessAt === lastOk, 'потеря сети: ошибка видна, прежний снимок и время успеха сохранены, новых кандидатов нет', L.error);
  // ограничение биржи
  failMode = '429';
  clock += 60000;
  threw = false;
  try { await L.refresh(); } catch (e) { threw = true; }
  ok(threw && L.backoffUntil === clock + 30000, '429: пауза по Retry-After, без повторов');
  threw = false; failMode = null; log.length = 0;
  try { await L.refresh(); } catch (e) { threw = true; }
  ok(threw && log.length === 0, 'во время паузы запросы не отправляются');
  // восстановление
  clock += 31000;
  const s3 = await L.refresh();
  ok(s3.T === T0 + 10 * MIN && !L.error, 'после паузы обновление проходит, ошибка снята');
  // срез устарел во время загрузки
  const L2 = new window.SCRLive.LiveSource({ fetch: async (u) => { const r = await mock(u); if (/bookTicker/.test(u)) clock += 6 * MIN; return r; }, now: () => clock, minRefreshMs: 0 });
  clock = T0 + 20 * MIN + 2000;
  threw = false;
  try { await L2.refresh(); } catch (e) { threw = /устарел/.test(e.message); }
  ok(threw && !L2.snapshot, 'старый последний блок к моменту расчёта → кандидаты не выдаются');
  // ровно следующая пятиминутка к моменту расчёта
  const L2b = new window.SCRLive.LiveSource({ fetch: async (u) => { const r = await mock(u); if (/bookTicker/.test(u)) clock = T0 + 25 * MIN; return r; }, now: () => clock, minRefreshMs: 0 });
  clock = T0 + 20 * MIN + 2000;
  threw = false;
  try { await L2b.refresh(); } catch (e) { threw = /устарел/.test(e.message); }
  ok(threw && !L2b.snapshot, 'ровно на следующей пятиминутке (T+5 мин) срез отвергается');
  // M13 и M17 через LiveSource
  SYMS.push(
    { symbol: 'NEGUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'neg' },
    { symbol: 'OLDUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'spike', bookAge: 5001 },
    { symbol: 'EDGUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'spike', bookAge: 5000 },
    { symbol: 'NOTUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'spike', bookAge: 'none' },
    { symbol: 'FUTUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'spike', bookAge: -60000 },
    { symbol: 'DUPUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'spike' },
  );
  clock = T0 + 2000;
  const L4 = new window.SCRLive.LiveSource({ fetch: mock, now: () => clock, minRefreshMs: 0 });
  const s4 = await L4.refresh();
  const st4 = Object.fromEntries(s4.active.concat(s4.hidden).map((x) => [x.symbol, x]));
  ok(st4.NEGUSDT.status === 'invalid' && st4.NEGUSDT.problems.some((p) => /отрицательный оборот/.test(p)), 'M17 через LiveSource: отрицательный оборот минуты → invalid', st4.NEGUSDT.status);
  ok(st4.OLDUSDT.status === 'stale', 'M13 через LiveSource: time котировки старше на 5001 мс → stale', st4.OLDUSDT.status);
  ok(st4.EDGUSDT.status === 'active', 'time котировки ровно 5000 мс → active', st4.EDGUSDT.status);
  ok(st4.NOTUSDT.status === 'stale', 'нет time в bookTicker → stale, не свежая', st4.NOTUSDT.status);
  ok(st4.FUTUSDT.status === 'stale', 'time котировки на минуту в будущем → stale', st4.FUTUSDT.status);
  ok(st4.AAAUSDT.status === 'active', 'свежая котировка (time = время сервера) → active');
  ok(s4.quality.dupInResponse >= 1 && st4.DUPUSDT.status === 'active' && S.cmp(st4.DUPUSDT.m.q5, D('400000')) === 0, 'D2: повтор минуты в ответе источника учтён и не удвоил оборот', s4.quality.dupInResponse);
  SYMS.splice(-6, 6);
  // защита от частых обновлений
  const L3 = new window.SCRLive.LiveSource({ fetch: mock, now: () => clock, minRefreshMs: 20000 });
  await L3.refresh();
  threw = false;
  try { await L3.refresh(); } catch (e) { threw = /часто/.test(e.message); }
  ok(threw, 'повторное обновление чаще 20 с отклоняется');

  // ---------- 6. SCR-002: журнал первого обнаружения ----------
  group = 'SCR-002: журнал первого обнаружения';
  {
  const JT = T0 + 60 * MIN;
  const act = (sym, q5) => ({ symbol: sym, status: 'active', m: { q5: D(q5 || '400000'), ratio: D('2.5'), range: D('1.2'), spread: D('0.02') }, corr: 0.31 });
  const hid = (sym, status) => ({ symbol: sym, status, m: {}, corr: null });
  const snap = (T, at, active, hidden) => ({ T, asOf: at + 5, evalAt: at, active, hidden: hidden || [], source: 'имитация', cfg: S.DEFAULT_CFG });
  const J = (j, s, o) => S.journalApply(j, s, o);
  // повторы той же пары
  let a1 = J(S.emptyJournal(), snap(JT, JT + 3000, [act('AAAUSDT'), act('BBBUSDT')]));
  let a2 = J(a1.journal, snap(JT, JT + 40000, [act('AAAUSDT', '999999'), act('BBBUSDT')]));
  let a3 = J(a2.journal, snap(JT + 5 * MIN, JT + 5 * MIN + 3000, [act('AAAUSDT'), act('BBBUSDT')]));
  const aaa = a3.journal.ideas.filter((x) => x.symbol === 'AAAUSDT');
  ok(a1.changes.opened.length === 2 && a3.journal.ideas.length === 2 && aaa.length === 1, 'три обновления одной пары (два в блоке, одно в следующем) — одна идея, без дублей', a3.journal.ideas.length);
  ok(aaa[0].seenCount === 3 && aaa[0].lastSeenAt === JT + 5 * MIN + 3000 && aaa[0].lastSeenT === JT + 5 * MIN && aaa[0].blocksSeen.length === 2,
    'повтор обновляет «последний раз видна», счётчик появлений и блоки', JSON.stringify({ n: aaa[0].seenCount, b: aaa[0].blocksSeen.length }));
  ok(aaa[0].detectedAt === JT + 3000 && aaa[0].T === JT && aaa[0].metrics.q5 === '400000' && a2.changes.updated.length === 2,
    'время и метрики момента обнаружения не переписываются повтором', aaa[0].metrics.q5);
  const m0 = aaa[0].metrics;
  ok(m0.ratio === '2.5' && m0.range === '1.2' && m0.spread === '0.02' && m0.btcCorr === 0.31 && aaa[0].rulesVersion === '0.1' && aaa[0].source === 'имитация',
    'запись хранит метрики, корреляцию BTC, версию правил 0.1 и источник');
  ok(aaa[0].f1r1 && aaa[0].f1r1.setup === null && aaa[0].f1r1.reactionPoint === null && aaa[0].f1r1.invalidation === null && aaa[0].f1r1.expiry === null && /F1\/R1/.test(aaa[0].f1r1.note),
    'поля сетапа, точки реакции, отмены и срока пустые: ждут F1/R1');
  const dup = J(a3.journal, snap(JT + 5 * MIN, JT + 5 * MIN + 3000, [act('AAAUSDT')]));
  ok(dup.skipped && dup.journal === a3.journal, 'повтор того же снимка не меняет журнал', dup.skipped);
  const older = J(a3.journal, snap(JT + 5 * MIN, JT + 5 * MIN + 1000, []));
  ok(older.skipped && older.journal === a3.journal, 'снимок старее учтённого не закрывает идеи', older.skipped);
  // закрытие с причиной
  const c1 = J(a3.journal, snap(JT + 10 * MIN, JT + 10 * MIN + 3000, [act('BBBUSDT')], [hid('AAAUSDT', 'normal_volume')]));
  const aC = c1.journal.ideas.find((x) => x.symbol === 'AAAUSDT');
  ok(aC.state === 'closed' && aC.closeReason === 'normal_volume' && aC.closedAt === JT + 10 * MIN + 3000 && aC.closedT === JT + 10 * MIN && c1.changes.closed.length === 1,
    'выпадение из списка закрывает идею с кодом первой причины', aC.closeReason);
  const c2 = J(c1.journal, snap(JT + 15 * MIN, JT + 15 * MIN + 3000, [], [hid('CCCUSDT', 'normal_volume')]));
  ok(c2.journal.ideas.find((x) => x.symbol === 'BBBUSDT').closeReason === 'missing', 'пары нет в срезе вовсе — причина missing');
  // повторное открытие
  const r1 = J(c1.journal, snap(JT + 15 * MIN, JT + 15 * MIN + 3000, [act('AAAUSDT'), act('BBBUSDT')]));
  const aR = r1.journal.ideas.filter((x) => x.symbol === 'AAAUSDT');
  ok(aR.length === 2 && aR[0].state === 'closed' && aR[1].state === 'open' && aR[0].id !== aR[1].id && aR[1].seenCount === 1 && aR[1].detectedAt === JT + 15 * MIN + 3000,
    'новое попадание после закрытия — новая идея с новым id; закрытая не меняется', aR.map((x) => x.id).join(' | '));
  // устаревший срез и ошибка загрузчика
  const before = JSON.stringify(a3.journal);
  const sStale = J(a3.journal, snap(JT + 10 * MIN, JT + 10 * MIN + 3000, [act('CCCUSDT')], [hid('AAAUSDT', 'stale')]), { serverNow: JT + 15 * MIN });
  ok(sStale.skipped && /устарел/.test(sStale.skipped) && JSON.stringify(sStale.journal) === before && !sStale.changes.opened.length && !sStale.changes.closed.length,
    'устаревший срез (наступила следующая граница) не создаёт и не закрывает идеи', sStale.skipped);
  const sErr = J(a3.journal, snap(JT + 10 * MIN, JT + 10 * MIN + 3000, [act('CCCUSDT')], []), { error: 'Нет связи с источником' });
  ok(sErr.skipped && /ошибка загрузчика/.test(sErr.skipped) && JSON.stringify(sErr.journal) === before, 'ошибка загрузчика не меняет журнал', sErr.skipped);
  const sNull = J(a3.journal, null, { error: 'обрыв' });
  ok(sNull.skipped && JSON.stringify(sNull.journal) === before, 'ошибка без снимка не меняет журнал');
  const sOut = J(a3.journal, snap(JT + 10 * MIN, JT + 15 * MIN, [act('CCCUSDT')]), { serverNow: JT + 10 * MIN + 1 });
  ok(sOut.skipped && JSON.stringify(sOut.journal) === before, 'время расчёта вне блока среза — снимок не учитывается', sOut.skipped);
  // обнаружение внутри блока (находка 2 D2): stale на первом расчёте, active на повторе в том же блоке
  const b1 = J(a3.journal, snap(JT + 10 * MIN, JT + 10 * MIN + 3000, [act('AAAUSDT')], [hid('EDNUSDT', 'stale'), hid('BBBUSDT', 'wide_spread')]));
  const b2 = J(b1.journal, snap(JT + 10 * MIN, JT + 10 * MIN + 74000, [act('AAAUSDT'), act('EDNUSDT')], [hid('BBBUSDT', 'wide_spread')]));
  const edn = b2.journal.ideas.find((x) => x.symbol === 'EDNUSDT');
  ok(edn && edn.T === JT + 10 * MIN && edn.detectedAt === JT + 10 * MIN + 74000 && edn.insideBlockMs === 74000 && b2.changes.opened.length === 1,
    'обнаружение внутри блока: момент — время расчёта (через 74 с после границы), блок тот же', edn && edn.insideBlockMs);
  // хранилище: перезагрузка сохраняет
  const mem = new Map();
  const memStore = { getItem: (k) => (mem.has(k) ? mem.get(k) : null), setItem: (k, v) => mem.set(k, String(v)), removeItem: (k) => mem.delete(k) };
  const js1 = new window.SCRLive.JournalStore(memStore, 'j');
  js1.apply(snap(JT, JT + 3000, [act('AAAUSDT')]));
  js1.apply(snap(JT, JT + 40000, [act('AAAUSDT')]));
  const js2 = new window.SCRLive.JournalStore(memStore, 'j'); // «перезагрузка страницы»
  const lj = js2.load();
  ok(lj.ideas.length === 1 && lj.ideas[0].seenCount === 2 && lj.lastApplied.asOf === JT + 40000, 'перезагрузка: новый экземпляр читает те же идеи и счётчики', JSON.stringify(lj.lastApplied));
  js2.apply(snap(JT, JT + 60000, [act('AAAUSDT')]));
  ok(js2.load().ideas.length === 1 && js2.load().ideas[0].seenCount === 3, 'после перезагрузки повтор той же пары не создаёт новую запись');
  js2.apply(null, { error: 'Нет связи' });
  ok(js2.load().ideas[0].seenCount === 3 && /ошибка/.test(js2.lastSkip.why), 'ошибка загрузчика через хранилище: запись не меняется, причина видна');
  const LS_TEST = 'scr002.journal.selftest';
  try {
    localStorage.removeItem(LS_TEST);
    new window.SCRLive.JournalStore(localStorage, LS_TEST).apply(snap(JT, JT + 3000, [act('AAAUSDT')]));
    const back = new window.SCRLive.JournalStore(localStorage, LS_TEST).load();
    ok(back.ideas.length === 1 && back.ideas[0].symbol === 'AAAUSDT' && back.version === S.JOURNAL_VERSION, 'localStorage браузера: запись читается новым экземпляром');
  } finally { localStorage.removeItem(LS_TEST); }
  mem.set('bad', '{не json');
  const jsBad = new window.SCRLive.JournalStore(memStore, 'bad');
  jsBad.apply(snap(JT, JT + 3000, [act('AAAUSDT')]));
  ok(mem.get('bad') === '{не json' && jsBad.error && /не читается/.test(jsBad.error), 'испорченная запись хранилища не перезаписывается молча, ошибка видна', jsBad.error);
  // Недоступное чтение при работающей записи не должно затирать сохранённый журнал.
  {
    const before = mem.get('j');
    let blocked = true, writes = 0;
    const guarded = new window.SCRLive.JournalStore({
      getItem(k) { if (blocked) throw Error('read denied'); return mem.get(k); },
      setItem(k, v) { writes++; mem.set(k, v); }
    }, 'j');
    const next = snap(JT, JT + 91000, [act('AAAUSDT')]);
    const skipped = guarded.apply(next);
    ok(skipped.skipped && guarded.readError && !writes && mem.get('j') === before, 'исключение чтения блокирует запись');
    ok(!guarded.save(S.emptyJournal()) && !writes, 'прямая запись также заблокирована');
    ok(guarded.exportObject() === null, 'при сбое чтения не выгружается ложный пустой журнал');
    blocked = false;
    const resumed = guarded.apply(next);
    ok(!resumed.skipped && !guarded.error && writes === 1 && resumed.journal.ideas[0].id === lj.ideas[0].id &&
       resumed.journal.ideas[0].seenCount === 4, 'чтение восстановлено, прежний id и счётчик сохранились');
    for (const value of ['null','0','false','"text"']) {
      mem.set('invalid', value);
      const broken = new window.SCRLive.JournalStore(memStore, 'invalid');
      ok(broken.apply(next).skipped && mem.get('invalid') === value, 'защита от записи поверх JSON ' + value);
    }
  }
  const ex = js2.exportObject();
  ok(ex.format === S.JOURNAL_VERSION && ex.journal.ideas.length === 1 && JSON.parse(JSON.stringify(ex)).journal.ideas[0].id === ex.journal.ideas[0].id, 'выгрузка JSON содержит журнал и формат');
  // через LiveSource: пара stale на первом расчёте становится активной внутри того же блока
  SYMS.push({ symbol: 'QQQUSDT', contractType: 'PERPETUAL', quoteAsset: 'USDT', status: 'TRADING', vol: '50000000', kind: 'spike', bookAge: 6000 });
  clock = T0 + 2000;
  const L5 = new window.SCRLive.LiveSource({ fetch: mock, now: () => clock, minRefreshMs: 0 });
  const js5 = new window.SCRLive.JournalStore(memStore, 'live5');
  const t5a = await L5.refresh();
  js5.apply(t5a, { serverNow: L5.serverNow() });
  SYMS[SYMS.length - 1].bookAge = 0;
  clock = T0 + 41000;
  const t5b = await L5.refresh();
  js5.apply(t5b, { serverNow: L5.serverNow() });
  const j5 = js5.load();
  const q5i = j5.ideas.find((x) => x.symbol === 'QQQUSDT');
  const a5i = j5.ideas.filter((x) => x.symbol === 'AAAUSDT');
  ok(t5a.hidden.some((x) => x.symbol === 'QQQUSDT' && x.status === 'stale') && q5i && q5i.T === T0 && q5i.insideBlockMs === 41000 && t5b.quality.newness === 'тот же блок',
    'LiveSource: QQQ stale в 13:30:02 UTC, активна в 13:30:41 — идея открыта внутри блока, T тот же', q5i && q5i.insideBlockMs);
  ok(a5i.length === 1 && a5i[0].seenCount === 2 && q5i.metrics.q5 === '400000' && q5i.rulesVersion === '0.1' && /Binance/.test(q5i.source),
    'LiveSource: AAA в обоих расчётах — одна идея; метрики и источник записаны', a5i.length);
  // устаревший к моменту записи снимок LiveSource не учитывается
  clock = T0 + 5 * MIN + 1000;
  const t5c = js5.apply(t5b, { serverNow: L5.serverNow() });
  ok(t5c.skipped && js5.load().ideas.length === j5.ideas.length, 'снимок, к записи которого наступила граница, журнал не меняет', t5c.skipped);
  SYMS.pop();
  }

  // ---------- 7. SCR-004: запись полного среза ----------
  group = 'SCR-004: запись полного среза';
  {
    clock = T0 + 2000;
    const L6 = new window.SCRLive.LiveSource({ fetch: mock, now: () => clock, minRefreshMs: 0 });
    const sn = await L6.refresh();
    const rec = S.sliceRecord(sn);
    const syms = rec.rows.map((x) => x[0]).concat(rec.pre.map((x) => x[0]), rec.noTicker);
    ok(rec.v === 'SLICE/0.1' && rec.kind === 'ok' && rec.key === sn.evalAt && rec.T === sn.T && rec.rules === '0.1', 'запись среза: формат, ключ = время расчёта, блок T, версия правил');
    ok(syms.length === sn.checked && new Set(syms).size === syms.length, 'в записи все пары справочника ровно по одному разу', syms.length + ' из ' + sn.checked);
    ok(rec.rows.length === sn.detailed && rec.pre.length === 1 && rec.pre[0][0] === 'CCCUSDT' && rec.pre[0][1] === '5000000', 'детально проверенные — строками с метриками, отсеянные по суткам — [символ, оборот 24 ч]', JSON.stringify(rec.pre));
    const ci = (n) => rec.cols.indexOf(n);
    const row = (s) => rec.rows.find((x) => x[0] === s);
    ok(rec.rows.every((x) => x.length === rec.cols.length), 'длина каждой строки равна числу столбцов');
    ok(row('AAAUSDT')[ci('status')] === 'active' && row('AAAUSDT')[ci('q5')] === '400000' && row('AAAUSDT')[ci('median')] === '150000' && row('AAAUSDT')[ci('ratio')] === '2.6666666667',
      'AAA: статус и метрики точными строками (400 000 / 150 000 = 2,6666666667)', JSON.stringify(row('AAAUSDT').slice(0, 5)));
    ok(row('BBBUSDT')[ci('status')] === 'normal_volume' && row('FFFUSDT')[ci('status')] === 'gap' && row('FFFUSDT')[ci('missingMin')] === 1,
      'отсеянные после проверки — с кодом первой причины; у gap записано число пропущенных минут');
    ok(JSON.stringify(rec.active) === JSON.stringify(sn.active.map((x) => x.symbol)) && rec.thresholds.min24 === '10000000', 'список активных и пороги правил записаны');
    ok(JSON.parse(JSON.stringify(rec)).rows.length === rec.rows.length, 'запись переводится в JSON без потерь');
    const er = S.sliceErrorRecord(T0 + 7 * MIN + 1234, 'Нет связи с источником', T0);
    ok(er.kind === 'error' && er.T === T0 + 5 * MIN && er.shownT === T0 && er.key === T0 + 7 * MIN + 1234, 'ошибка обновления: отдельная запись с границей и показанным блоком');
    // хранилище IndexedDB
    const DB = 'scr004-selftest';
    const SS = window.SCRLive.SliceStore;
    const st1 = new SS({ dbName: DB });
    await st1.destroy();
    const r2 = Object.assign({}, rec, { key: rec.key + 10 * MIN, evalAt: rec.key + 10 * MIN, T: rec.T + 10 * MIN });
    await st1.put(rec); await st1.put(er); await st1.put(r2);
    await st1.put(rec);
    const all1 = await st1.getAll();
    ok(all1.length === 3 && all1[0].key < all1[1].key && all1[1].key < all1[2].key, 'IndexedDB: повтор того же ключа не создаёт дубль, записи по возрастанию времени', all1.length);
    let s1 = await st1.stats();
    ok(s1.total === 3 && s1.unexported === 3 && s1.firstUnexported === rec.key && s1.last === r2.key, 'сводка хранилища без чтения содержимого', JSON.stringify(s1));
    st1.markExported(all1[1].key);
    s1 = await st1.stats();
    const fresh = await st1.getAll(st1.exportedUpTo());
    ok(s1.unexported === 1 && fresh.length === 1 && fresh[0].key === r2.key, '«Скачать новые» берёт только невыгруженные записи');
    const nd = SS.ndjson(all1);
    const lines = nd.trim().split('\n').map((l) => JSON.parse(l));
    ok(lines.length === 3 && lines[1].kind === 'error' && lines[0].rows.length === rec.rows.length, 'NDJSON: по строке на запись, читается обратно');
    const gz = await SS.gzip(nd);
    let back = null;
    if (gz && typeof DecompressionStream === 'function') back = await new Response(gz.stream().pipeThrough(new DecompressionStream('gzip'))).text();
    ok(gz && back === nd && gz.size < nd.length, 'gzip средствами браузера: распаковка даёт тот же текст, файл меньше', gz && (gz.size + ' / ' + nd.length));
    st1.db.close(); st1.db = null;
    const st2 = new SS({ dbName: DB }); // «перезагрузка страницы»
    ok((await st2.count()) === 3 && st2.exportedUpTo() === all1[1].key, 'перезагрузка: записи и отметка выгрузки сохраняются');
    await st2.destroy();
    const size = JSON.stringify(rec).length;
    ok(size < 20000, 'объём записи на имитации ' + size + ' байт (на рынке ~113 строк — см. отчёт)');
  }

  // ---------- SCR-004: автосохранение на диск (имитация сервера вместо fetch) ----------
  group = 'SCR-004 · автосохранение на диск';
  {
    const SS = window.SCRLive.SliceStore, DS = window.SCRLive.DiskSink;
    const DB = 'scr004-disktest';
    const store = new SS({ dbName: DB });
    await store.destroy();
    const mem = () => { const m = {}; return { getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, removeItem: (k) => { delete m[k]; } }; };
    // имитация POST /api/slices: mode — 'ok' | 'down' (нет связи) | 'old' (старый сервер, 405 текстом) | 'bad' (400 на ключ badKey)
    const srv = { mode: 'ok', got: [], calls: [], failOnKey: null, badKey: null };
    const fakeFetch = async (url, init) => {
      srv.calls.push({ url, init });
      const rec = JSON.parse(init.body);
      if (srv.mode === 'down' || rec.key === srv.failOnKey) throw new TypeError('Failed to fetch');
      if (srv.mode === 'old') return { ok: false, status: 405, json: async () => { throw new SyntaxError('not json'); } };
      if (rec.key === srv.badKey) return { ok: false, status: 400, json: async () => ({ ok: false, error: 'неизвестный формат' }) };
      const dup = srv.got.some((x) => x.key === rec.key);
      if (!dup) srv.got.push(rec);
      return { ok: true, status: 200, json: async () => ({ ok: true, dup, file: 'scr-slices-2026-12-21-kyiv.ndjson' }) };
    };
    const mk = (i) => ({ v: 'SLICE/0.1', kind: i % 4 === 3 ? 'error' : 'ok', key: 1766340000000 + i * 1000, T: 1766340000000 });
    const sink = new DS({ fetch: fakeFetch, meta: mem(), batch: 2 });
    ok(sink.state === 'unknown' && sink.sentUpTo() === null, 'до первой отправки: состояние «ждёт первой записи», отметки нет');
    for (const i of [0, 1, 2]) await store.put(mk(i));
    let n = await sink.sync(store);
    const c0 = srv.calls[0];
    ok(n === 3 && srv.got.map((x) => x.key).join() === [0, 1, 2].map((i) => mk(i).key).join(), 'досылка: 3 записи по порядку ключей (пачками по 2)', srv.got.map((x) => x.key).join());
    ok(c0.url === '/api/slices' && c0.init.method === 'POST' && c0.init.headers['Content-Type'] === 'application/json' && JSON.parse(c0.init.body).v === 'SLICE/0.1',
      'запрос: POST /api/slices, application/json, тело — та же запись');
    ok(sink.state === 'ok' && sink.sentUpTo() === mk(2).key && sink.lastSaved === mk(2).key && sink.lastFile === 'scr-slices-2026-12-21-kyiv.ndjson', 'отметка «отправлено до ключа» = последняя принятая, состояние «сохранено»');
    srv.calls.length = 0;
    n = await sink.sync(store);
    ok(n === 0 && srv.calls.length === 0, 'повторная досылка без новых записей не делает запросов');
    // нет связи: данные остаются, отметка не двигается
    srv.mode = 'down';
    await store.put(mk(3)); await store.put(mk(4));
    n = await sink.sync(store);
    ok(n === 0 && sink.state === 'offline' && sink.sentUpTo() === mk(2).key && (await store.count(sink.sentUpTo())) === 2, 'сервер недоступен: «нет связи», отметка на месте, 2 записи ждут в IndexedDB');
    srv.calls.length = 0;
    // связь вернулась: досылаются обе, по одной попытке на запись
    srv.mode = 'ok';
    n = await sink.sync(store);
    ok(n === 2 && srv.got.length === 5 && srv.calls.length === 2 && sink.state === 'ok', 'связь вернулась: дослано 2, без повторов', srv.calls.length + ' запросов');
    // сбой посреди пачки: отметка встаёт на последнюю принятую, дальше — с первой непринятой
    for (const i of [5, 6, 7]) await store.put(mk(i));
    srv.failOnKey = mk(6).key;
    n = await sink.sync(store);
    ok(n === 1 && sink.sentUpTo() === mk(5).key && sink.state === 'offline', 'сбой на середине: принята 1, отметка на ней');
    srv.failOnKey = null; srv.calls.length = 0;
    n = await sink.sync(store);
    ok(n === 2 && JSON.parse(srv.calls[0].init.body).key === mk(6).key && srv.got.length === 8, 'следующая досылка начинается с первой непринятой');
    // старый сервер (Скринер.cmd до этого изменения) отвечает 405 не-JSON
    srv.mode = 'old';
    await store.put(mk(8));
    n = await sink.sync(store);
    ok(n === 0 && sink.state === 'offline' && /405/.test(sink.error) && sink.sentUpTo() === mk(7).key, 'старый сервер (405): «нет связи с сервером», запись остаётся в IndexedDB', sink.error);
    // сервер отверг саму запись (400) — она пропускается, чтобы досылка не застряла
    srv.mode = 'ok'; srv.badKey = mk(8).key;
    await store.put(mk(9));
    n = await sink.sync(store);
    ok(n === 1 && sink.rejected === 1 && sink.sentUpTo() === mk(9).key && /неизвестный формат/.test(sink.rejectError) && srv.got.length === 9,
      'запись с ответом 400 пропущена и посчитана как отклонённая, следующая сохранена', sink.rejectError);
    srv.badKey = null;
    // два вызова подряд (запись среза во время досылки после загрузки) — без двойной отправки
    for (const i of [10, 11, 12]) await store.put(mk(i));
    srv.calls.length = 0;
    const [a1, a2] = await Promise.all([sink.sync(store), sink.sync(store)]);
    ok(srv.calls.length === 3 && srv.got.length === 12 && a1 === a2, 'одновременные досылки не отправляют запись дважды', srv.calls.length + ' запросов');
    // повтор на сервере (dup) — тоже «сохранено»
    const r = await sink.send(mk(0));
    ok(r === 'ok' && srv.got.length === 12, 'повтор того же ключа: сервер отвечает «уже есть», дубля нет');
    // без fetch (страница открыта как файл в очень старом браузере)
    const s2 = new DS({ fetch: null, meta: mem() }); s2.fetch = null;
    ok((await s2.send(mk(0))) === 'offline' && s2.state === 'offline', 'без fetch: «нет связи», без исключения');
    // перезагрузка страницы: отметка в хранилище метаданных переживает новый объект
    const meta = mem(); const s3 = new DS({ fetch: fakeFetch, meta }); s3.markSent(mk(12).key);
    ok(new DS({ fetch: fakeFetch, meta }).sentUpTo() === mk(12).key && (s3.markSent(mk(3).key), s3.sentUpTo() === mk(12).key), 'отметка сохраняется между загрузками и не откатывается назад');
    await store.destroy();
  }

  // ---------- 9. Сбой биржи — не «ноль совпадений» ----------
  group = 'SCR-004: пустой или некорректный ответ биржи';
  {
    const mem = new Map();
    const store = { getItem: (k) => (mem.has(k) ? mem.get(k) : null), setItem: (k, v) => mem.set(k, String(v)), removeItem: (k) => mem.delete(k) };
    const INFO = '/fapi/v1/exchangeInfo', T24 = '/fapi/v1/ticker/24hr', BOOK = '/fapi/v1/ticker/bookTicker', KL = '/fapi/v1/klines';
    const A = 'AAAUSDT';
    let n = 0;
    /** Идея AAA открыта на годном срезе; дальше ответы биржи подменяет broken(путь, тело, параметры) → новое тело. */
    async function open() {
      clock = T0 + 2000;
      const e = { broken: null, key: 'fail' + (n++) };
      e.L = new window.SCRLive.LiveSource({ now: () => clock, minRefreshMs: 0, fetch: async (url) => {
        const res = await mock(url), u = new URL(url);
        if (!e.broken || !res.ok) return res;
        const body = e.broken(u.pathname, await res.json(), u.searchParams);
        return Object.assign({}, res, { json: async () => body });
      } });
      e.js = new window.SCRLive.JournalStore(store, e.key);
      // как в app.js: годный снимок или ошибка загрузчика
      e.step = async (at, broken) => {
        clock = at; e.broken = broken || null; e.err = null; e.applied = null;
        try { const s = await e.L.refresh(); e.applied = e.js.apply(s, { serverNow: e.L.serverNow() }); }
        catch (x) { e.err = x.message; e.js.apply(null, { error: x.message }); }
        return e;
      };
      e.ideas = () => e.js.load().ideas.filter((x) => x.symbol === A);
      await e.step(T0 + 2000);
      return e;
    }
    const e0 = await open();
    ok(!e0.err && e0.ideas().length === 1 && e0.ideas()[0].state === 'open', 'исходное состояние: идея AAA открыта на годном срезе');

    // А. Негоден весь ответ: обновление — ошибка, журнал не меняется ни на байт, после восстановления та же идея
    const on = (path, f) => (p, b, q) => (p === path ? f(b, q) : b);
    const whole = [
      ['пустой справочник контрактов', on(INFO, () => ({ symbols: [] })), 'info'],
      ['в справочнике нет торгуемых бессрочных USDT', on(INFO, (b) => ({ symbols: b.symbols.filter((s) => s.quoteAsset !== 'USDT') })), 'info'],
      ['в справочнике нет BTCUSDT (ответ оборван)', on(INFO, (b) => ({ symbols: b.symbols.filter((s) => s.symbol === 'BBBUSDT') })), 'info'],
      ['справочник без списка symbols', on(INFO, () => ({ code: -1, msg: 'x' })), 'info'],
      ['пустой суточный оборот', on(T24, () => []), ''],
      ['суточный оборот из пустых объектов', on(T24, (b) => b.map(() => ({}))), ''],
      ['суточный оборот из null', on(T24, (b) => b.map(() => null)), ''],
      ['суточный оборот — объект с ошибкой', on(T24, () => ({ code: -1000 })), ''],
      ['суточный оборот нечисловой', on(T24, (b) => b.map((x) => ({ symbol: x.symbol, quoteVolume: 'NaN' }))), ''],
      ['пустые свечи у всех пар', on(KL, () => []), 'minutes'],
      ['свечи — мусор у всех пар', on(KL, (b) => b.map(() => ['x'])), 'minutes'],
      ['свечи с нулевыми ценами у всех пар', on(KL, (b) => b.map((k) => { const c = k.slice(); c[1] = c[2] = c[3] = c[4] = '0'; return c; })), 'minutes'],
      ['пустые котировки', on(BOOK, () => []), ''],
      ['котировки из пустых объектов', on(BOOK, (b) => b.map(() => ({}))), ''],
      ['котировки без цен', on(BOOK, (b) => b.map((x) => ({ symbol: x.symbol, bidPrice: '', askPrice: '', time: x.time }))), ''],
      ['котировки без времени у всех пар', on(BOOK, (b) => b.map((x) => ({ symbol: x.symbol, bidPrice: x.bidPrice, askPrice: x.askPrice }))), ''],
    ];
    for (const [name, broken, reset] of whole) {
      const e = await open();
      const raw = mem.get(e.key), id = e.ideas()[0].id, shown = e.L.snapshot;
      if (reset === 'info') e.L.infoAt = -Infinity;      // подошло время перечитать справочник
      if (reset === 'minutes') e.L.minutes.clear();
      await e.step(T0 + 40000, broken);
      const kept = mem.get(e.key) === raw, failed = !!e.err && !!e.L.error && e.L.snapshot === shown;
      await e.step(T0 + 80000);
      const a = e.ideas();
      ok(failed && kept && !e.err && a.length === 1 && a[0].id === id && a[0].state === 'open' && a[0].seenCount === 2,
        name + ' → ошибка обновления, журнал прежний, потом та же идея', JSON.stringify({ err: e.err, failed, kept, n: a.length, st: a.map((x) => x.state + '/' + x.closeReason) }));
    }

    // Б. Нет годных данных только по одной паре: её идея ждёт с отметкой, остальные пары судятся как обычно
    const one = (f) => (b) => b.flatMap((x) => { if (x.symbol !== A) return [x]; const y = f(x); return y ? [y] : []; });
    const pair = [
      ['нет свечей', on(KL, (b, q) => (q.get('symbol') === A ? [] : b)), 'gap', 'minutes'],
      ['свечи с нулевыми ценами', on(KL, (b, q) => (q.get('symbol') === A ? b.map((k) => { const c = k.slice(); c[1] = c[2] = c[3] = c[4] = '0'; return c; }) : b)), 'invalid', 'minutes'],
      ['нет суточного оборота', on(T24, one(() => null)), 'no_ticker', ''],
      ['суточный оборот не число', on(T24, one((x) => ({ symbol: x.symbol, quoteVolume: 'abc' }))), 'no_ticker', ''],
      ['суточный оборот отрицательный', on(T24, one((x) => ({ symbol: x.symbol, quoteVolume: '-5' }))), 'no_ticker', ''],
      ['нет котировки', on(BOOK, one(() => null)), 'invalid', ''],
      ['котировка без времени', on(BOOK, one((x) => ({ symbol: x.symbol, bidPrice: x.bidPrice, askPrice: x.askPrice }))), 'stale', ''],
      ['время котировки в будущем', on(BOOK, one((x) => Object.assign({}, x, { time: x.time + 60000 }))), 'stale', ''],
      ['нет в справочнике, но свежая котировка есть', on(INFO, (b) => ({ symbols: b.symbols.filter((s) => s.symbol !== A) })), 'missing', 'info'],
    ];
    const recs = [];
    for (const [name, broken, why, reset] of pair) {
      const e = await open();
      const id = e.ideas()[0].id;
      if (reset === 'info') e.L.infoAt = -Infinity;
      if (reset === 'minutes') e.L.minutes.clear();
      await e.step(T0 + 40000, broken);
      const h = e.ideas()[0];
      const held = !e.err && (e.applied.changes.held || []).length === 1 && h.state === 'open' && h.seenCount === 1 && h.lastSeenAt === T0 + 2000 &&
        h.noData && h.noData.reason === why && h.noData.since === T0 + 40000 && h.noData.count === 1;
      recs.push([why, S.sliceRecord(e.L.snapshot)]);
      await e.step(T0 + 50000, broken);
      const h2 = e.ideas()[0];
      const twice = h2.state === 'open' && h2.noData && h2.noData.since === T0 + 40000 && h2.noData.lastAt === T0 + 50000 && h2.noData.count === 2;
      if (reset === 'info') e.L.infoAt = -Infinity;
      await e.step(T0 + 80000);  // кеш минут не чистим: испорченные минуты обязаны запроситься заново
      const a = e.ideas();
      ok(held && twice && a.length === 1 && a[0].id === id && a[0].state === 'open' && a[0].seenCount === 2 && !a[0].noData,
        'одна пара: ' + name + ' → идея ждёт (' + why + '), потом та же идея без отметки', JSON.stringify({ err: e.err, h, n: a.length }));
    }
    ok(recs.every(([why, r]) => (why === 'missing') === ((r.unlisted || []).indexOf(A) >= 0)), 'в записи среза видно пару со свежей котировкой вне справочника (unlisted)');

    // В. Нормальный ноль и настоящие причины закрывают идею как раньше
    const z = await open();
    await z.step(T0 + 5 * MIN + 4000);
    ok(!z.err && z.L.snapshot.active.length === 0 && z.ideas()[0].state === 'closed' && z.ideas()[0].closeReason === 'normal_volume' && !z.ideas()[0].noData,
      'нормальный ноль: данные годные, совпадений нет — идея закрыта normal_volume, ошибки нет', z.err || z.ideas()[0].closeReason);
    const old = await open();
    await old.step(T0 + 40000, on(BOOK, one((x) => Object.assign({}, x, { time: x.time - 6000 }))));
    ok(old.ideas()[0].state === 'closed' && old.ideas()[0].closeReason === 'stale', 'котировка с верным временем старше 5 с — настоящая причина stale, идея закрыта');
    const low = await open();
    await low.step(T0 + 40000, on(T24, one((x) => ({ symbol: x.symbol, quoteVolume: '9999999' }))));
    ok(low.ideas()[0].state === 'closed' && low.ideas()[0].closeReason === 'low_24h', 'оборот 24 ч упал ниже порога — идея закрыта low_24h');
    const del = await open();
    del.L.infoAt = -Infinity;
    await del.step(T0 + 40000, on(INFO, (b) => ({ symbols: b.symbols.map((s) => (s.symbol === A ? Object.assign({}, s, { status: 'SETTLING' }) : s)) })));
    ok(del.ideas()[0].state === 'closed' && del.ideas()[0].closeReason === 'missing', 'контракт снят с торгов по справочнику — идея закрыта missing');
    const gone = await open();
    gone.L.infoAt = -Infinity;
    await gone.step(T0 + 40000, (p, b) => (p === INFO ? { symbols: b.symbols.filter((s) => s.symbol !== A) } : p === BOOK ? b.filter((x) => x.symbol !== A) : b));
    ok(gone.ideas()[0].state === 'closed' && gone.ideas()[0].closeReason === 'missing', 'пары нет ни в справочнике, ни в котировках — идея закрыта missing');
    const late = await open();
    await late.step(T0 + 40000, on(BOOK, one(() => null)));
    await late.step(T0 + 5 * MIN + 4000);
    const lt = late.ideas();
    ok(lt.length === 1 && lt[0].state === 'closed' && lt[0].closeReason === 'normal_volume' && lt[0].noData && lt[0].noData.since === T0 + 40000,
      'после ожидания пришли годные данные без совпадения — идея закрыта, отметка о пробеле сохранена', JSON.stringify(lt[0]));

    // Г. Ядро журнала само не верит срезу без единой пары
    const jr = late.js.load();
    const emp = S.journalApply(jr, { T: T0 + 10 * MIN, asOf: T0 + 10 * MIN + 3000, evalAt: T0 + 10 * MIN + 3000, active: [], hidden: [], cfg: S.DEFAULT_CFG });
    ok(emp.skipped && emp.journal === jr, 'срез без единой пары журнал не меняет', emp.skipped);
  }

  // ---------- вывод ----------
  const pass = out.filter((x) => x.pass).length;
  window.__TEST = { pass, fail: out.length - pass, total: out.length, items: out };
  const root = document.getElementById('out');
  const sum = document.getElementById('sum');
  sum.textContent = pass + ' из ' + out.length + ' проверок пройдено';
  sum.className = pass === out.length ? 'ok' : 'fail';
  let g = null;
  for (const x of out) {
    if (x.group !== g) { g = x.group; const h = document.createElement('h2'); h.textContent = g; root.append(h); }
    const p = document.createElement('div');
    p.className = x.pass ? 'ok' : 'fail';
    p.textContent = (x.pass ? '✓ ' : '✗ ') + x.name + (x.info && !x.pass ? ' — ' + x.info : '');
    root.append(p);
  }
})().catch((e) => {
  window.__TEST = { error: String(e && e.stack || e) };
  document.getElementById('sum').textContent = 'Ошибка: ' + e;
  document.getElementById('sum').className = 'fail';
});

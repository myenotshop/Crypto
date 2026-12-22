/* SCR-001 · интерфейс экрана «Активные монеты». */
(function () {
  'use strict';
  const S = window.SCR;
  const $ = (id) => document.getElementById(id);
  const MIN = 60000;
  const WATCH_KEY = 'scr001.watch';

  const st = {
    mode: 'demo',          // demo | live
    view: 'act',
    fixture: null,
    demo: null,            // снимок тестовых данных
    live: null,            // LiveSource
    snap: null,            // текущий показываемый снимок
    selected: null,        // символ
    sort: 'default',
    showHidden: false,
    progress: '',
    chart: new Map(),      // symbol|T → {rows}|{error}|'loading'
    selfcheck: null,
  };

  // ---------- наблюдение (локальный список без дублей) ----------
  function watchGet() { try { const a = JSON.parse(localStorage.getItem(WATCH_KEY) || '[]'); return Array.isArray(a) ? a.filter((x) => typeof x === 'string') : []; } catch (e) { return []; } }
  function watchSet(a) { localStorage.setItem(WATCH_KEY, JSON.stringify(Array.from(new Set(a)))); }
  function watchAdd(sym) { const a = watchGet(); if (a.indexOf(sym) < 0) { a.push(sym); watchSet(a); } }
  function watchDel(sym) { watchSet(watchGet().filter((x) => x !== sym)); }

  // ---------- D2: журнал обновлений открытых данных (только в этом браузере) ----------
  const D2_KEY = 'scr001.d2log';
  function d2Get() { try { const a = JSON.parse(localStorage.getItem(D2_KEY) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; } }
  function d2Log(kind, message) {
    const L = st.live, s = L && L.snapshot;
    const e = { at: Date.now(), kind, message: message || '' };
    if (kind === 'ok' && s) {
      Object.assign(e, { T: s.T, asOf: s.asOf, checked: s.checked, detailed: s.detailed, active: s.active.length,
        activeSymbols: s.active.map((x) => x.symbol), requests: s.requests, weight: s.weight }, s.quality || {});
    } else if (s) e.shownT = s.T;
    const log = d2Get(); log.push(e);
    while (log.length > 200) log.shift();
    try { localStorage.setItem(D2_KEY, JSON.stringify(log)); } catch (err) { /* переполнение хранилища не мешает экрану */ }
  }
  function renderD2() {
    const box = $('d2');
    box.hidden = st.mode !== 'live';
    if (box.hidden) return;
    const log = d2Get();
    $('d2-n').textContent = '(' + log.length + ')';
    const hm = (t) => (t ? S.kyiv(t - 5 * MIN, false) + '–' + S.kyiv(t, false) : '—');
    const n = (x) => (x == null ? '—' : String(x));
    $('d2-rows').replaceChildren(...log.slice().reverse().slice(0, 30).map((e) => el('tr', { class: e.kind === 'ok' ? '' : 'bad' },
      el('td', { text: S.kyiv(e.at) }),
      el('td', { text: e.kind === 'ok' ? 'успех' : 'ошибка' }),
      el('td', { text: e.kind === 'ok' ? hm(e.T) : 'показан ' + hm(e.shownT) }),
      el('td', { text: e.kind === 'ok' ? e.newness + (e.boundaryOk ? '' : ' · граница!') : '' }),
      el('td', { class: 'n', text: n(e.checked) }),
      el('td', { class: 'n', text: n(e.prefiltered) }),
      el('td', { class: 'n', text: n(e.detailed) }),
      el('td', { class: 'n', text: e.kind === 'ok' ? (e.gap + e.invalid + e.noTicker) + ' (' + e.gap + '/' + e.invalid + '/' + e.noTicker + ')' : '' }),
      el('td', { class: 'n', text: n(e.stale) }),
      el('td', { class: 'n', text: n(e.active) }),
      el('td', { class: 'n', text: e.kind === 'ok' ? e.rows + ' / ' + e.added : '' }),
      el('td', { class: 'n', text: e.kind === 'ok' ? e.unclosed + ' / ' + e.dupInResponse + ' / ' + e.overlap : '' }),
      el('td', { class: 'why', text: e.kind === 'ok' ? (e.sourceErrors && e.sourceErrors.length ? e.sourceErrors.join('; ') : 'нет') : e.message }))));
  }
  function d2Download() {
    const blob = new Blob([JSON.stringify({ version: 'SCR-001/D2', exported: new Date().toISOString(), log: d2Get() }, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'scr-001-d2-log.json';
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  // ---------- SCR-002: журнал первого обнаружения ----------
  const JOURNAL_KEY = 'scr002.journal';
  const journal = new window.SCRLive.JournalStore(window.localStorage, JOURNAL_KEY);
  const REASON_RU = {
    gap: 'пропуск минут', invalid: 'ошибочные данные', stale: 'котировка устарела', low_24h: 'оборот 24 ч ниже порога',
    wide_spread: 'спред шире порога', low_5m: 'оборот 5 мин ниже порога', normal_volume: 'рост оборота ниже порога',
    narrow_range: 'размах ниже порога', no_ticker: 'нет суточного оборота', missing: 'пары нет в срезе',
  };
  const fromStr = (s) => (s == null ? null : S.dec(s));
  function kyivFull(ms) { return S.kyivDay(ms) + ' ' + S.kyiv(ms); }

  function renderJournal() {
    const j = journal.load();
    const ideas = j.ideas || [];
    const openN = ideas.filter((x) => x.state === 'open').length;
    $('journal-count').textContent = String(openN);
    if (st.view !== 'journal') return;
    const alert = $('journal-alert');
    alert.hidden = !journal.error;
    alert.textContent = journal.error ? 'Журнал: ' + journal.error : '';
    const parts = ['идей: ' + ideas.length, 'открыты: ' + openN, 'закрыты: ' + (ideas.length - openN), 'формат ' + S.JOURNAL_VERSION];
    if (j.lastApplied) parts.push('последний учтённый срез ' + blockLabel(j.lastApplied.T) + ', расчёт ' + kyivFull(j.lastApplied.asOf));
    if (journal.lastSkip) parts.push('последний снимок не учтён: ' + journal.lastSkip.why);
    if (st.mode !== 'live') parts.push('записи появляются только в режиме «Открытые данные»');
    $('journal-meta').textContent = parts.join(' · ');
    const showClosed = $('journal-closed').checked;
    // открытые сверху; внутри — свежие обнаружения первыми
    const list = ideas.filter((x) => showClosed || x.state === 'open')
      .sort((a, b) => (a.state === b.state ? 0 : a.state === 'open' ? -1 : 1) || b.detectedAt - a.detectedAt);
    if (!list.length) {
      $('journal-list').replaceChildren(el('li', {}, el('span', { class: 'st', text: ideas.length ? 'Нет открытых идей.' : 'Журнал пуст. Включите «Открытые данные»: первая запись появится, когда пара впервые пройдёт все пять условий.' })));
      return;
    }
    $('journal-list').replaceChildren(...list.map((x) => {
      const m = x.metrics || {};
      const open = x.state === 'open';
      const ch = fromStr(m.change);
      return el('li', { class: open ? 'open' : 'closed', 'data-id': x.id },
        el('div', { class: 'jh' },
          el('b', { text: base(x.symbol) + '/USDT' }),
          el('span', { class: 'pill' + (open ? '' : ' out'), text: open ? 'открыта' : 'закрыта' }),
          el('span', { class: 'st', text: 'обнаружена ' + kyivFull(x.detectedAt) + ' · блок ' + blockLabel(x.T) + ' · через ' + Math.round(x.insideBlockMs / 1000) + ' с после границы' })),
        el('div', { class: 'jm' },
          el('span', { text: 'Q5 ' + short(fromStr(m.q5)) }),
          el('span', { text: 'медиана ' + short(fromStr(m.median)) }),
          el('span', { text: 'рост ' + ratioTxt(fromStr(m.ratio)) }),
          el('span', { text: 'размах ' + pct(fromStr(m.range)) }),
          el('span', { text: 'спред ' + pct(fromStr(m.spread), 3) }),
          el('span', { class: ch && ch.p < 0n ? 'down' : 'up', text: 'Δ ' + signPct(ch) }),
          el('span', { text: '24 ч ' + short(fromStr(m.turnover24)) }),
          el('span', { text: 'BTC ' + corrTxt(m.btcCorr) })),
        el('div', { class: 'st', text:
          'Видна последний раз ' + kyivFull(x.lastSeenAt) + ' (блок ' + blockLabel(x.lastSeenT) + ') · появлений: ' + x.seenCount +
          ', блоков: ' + (x.blocksSeen ? x.blocksSeen.length : 1) +
          (open ? '' : ' · закрыта ' + kyivFull(x.closedAt) + ', причина: ' + x.closeReason + ' — ' + (REASON_RU[x.closeReason] || x.closeReason)) }),
        x.noData ? el('div', { class: 'st', text: (open ? 'Нет годных данных с ' : 'Перед закрытием не было годных данных с ') + kyivFull(x.noData.since) +
          (open ? '' : ' по ' + kyivFull(x.noData.lastAt)) + ' (расчётов: ' + x.noData.count + '): ' + (REASON_RU[x.noData.reason] || x.noData.reason) + (open ? '. Идея ждёт.' : '.') }) : '',
        el('div', { class: 'st', text: 'Правила ' + (x.rulesVersion || '—') + ' · ' + (x.source || '—') + ' · id ' + x.id }),
        el('div', { class: 'st pend', text: 'Сетап, точка реакции, отмена, срок: ждёт F1/R1' }));
    }));
  }
  // ---------- SCR-004: запись полных срезов ----------
  const slices = new window.SCRLive.SliceStore({ dbName: 'scr004' });
  // автосохранение на диск через Скринер.cmd (POST /api/slices); без сервера данные остаются в IndexedDB
  const disk = new window.SCRLive.DiskSink({ dbName: 'scr004' });
  let sliceStats = null, diskUnsent = null;
  function refreshSliceStats() {
    return Promise.all([slices.stats(), slices.count(disk.sentUpTo()).catch(() => null)])
      .then(([s, u]) => { sliceStats = s; diskUnsent = u; renderSlices(); })
      .catch((e) => { slices.error = e.message || String(e); renderSlices(); });
  }
  /** Дослать на диск всё, что есть в IndexedDB после отметки «отправлено до ключа». */
  function diskSync() {
    return disk.sync(slices).catch((e) => { disk.state = 'offline'; disk.error = e.message || String(e); }).then(refreshSliceStats);
  }
  /** Записать срез: сначала IndexedDB, затем на диск. Если IndexedDB отказала — хотя бы на диск. */
  async function sliceSave(rec) {
    if (await slices.put(rec)) await diskSync();
    else { await disk.send(rec).catch(() => null); refreshSliceStats(); }
  }
  function renderSlices() {
    const dm = $('slices-disk');
    if (dm) {
      const dp = ['на диск: ' + (disk.state === 'ok' ? 'сохранено' : disk.state === 'offline' ? 'нет связи с сервером' : 'ждёт первой записи')];
      if (disk.state === 'ok' && disk.lastSaved) dp.push('последняя запись ' + kyivFull(disk.lastSaved) + (disk.lastFile ? ' → данные/срезы/live/' + disk.lastFile : ''));
      if (diskUnsent) dp.push('ждут отправки: ' + diskUnsent);
      if (disk.state === 'offline') dp.push('данные копятся в браузере и дошлются сами, когда страница будет открыта через Скринер.cmd');
      if (disk.rejected) dp.push('отклонено сервером: ' + disk.rejected + (disk.rejectError ? ' (' + disk.rejectError + ')' : ''));
      dm.textContent = dp.join(' · ');
      dm.className = 'meta' + (disk.state === 'offline' ? ' warn' : '');
    }
    const meta = $('slices-meta');
    if (!meta) return;
    const s = sliceStats;
    const parts = [];
    if (!s) parts.push('подсчёт…');
    else {
      parts.push('записей: ' + s.total, 'не выгружено: ' + s.unexported);
      if (s.firstUnexported) parts.push('невыгруженные с ' + kyivFull(s.firstUnexported));
      if (s.last) parts.push('последняя запись ' + kyivFull(s.last));
      if (s.exportedUpTo) parts.push('выгружено до ' + kyivFull(s.exportedUpTo));
    }
    if (slices.lastWrite) parts.push((slices.lastWrite.kind === 'ok' ? 'последний срез — блок ' : 'последняя ошибка — блок ') + blockLabel(slices.lastWrite.T));
    if (st.mode !== 'live') parts.push('запись идёт только в режиме «Открытые данные»');
    meta.textContent = parts.join(' · ');
    const al = $('slices-alert');
    const old = disk.state !== 'ok' && s && s.firstUnexported && Date.now() - s.firstUnexported > 24 * 3600e3;
    al.hidden = !slices.error && !old;
    al.textContent = slices.error ? 'Запись срезов: ' + slices.error : old ? 'Есть невыгруженные срезы старше суток. Нажмите «Скачать новые срезы».' : '';
    $('slices-dl-new').disabled = !s || !s.unexported;
  }
  function kyivStamp(ms) {
    const p = Object.fromEntries(new Intl.DateTimeFormat('ru-RU', { timeZone: 'Europe/Kyiv', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false })
      .formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
    return p.year + p.month + p.day + '-' + p.hour + p.minute;
  }
  async function slicesDownload(onlyNew) {
    try {
      const after = onlyNew ? slices.exportedUpTo() : null;
      const recs = await slices.getAll(after);
      if (!recs.length) { slices.error = null; await refreshSliceStats(); return; }
      const text = window.SCRLive.SliceStore.ndjson(recs);
      const gz = await window.SCRLive.SliceStore.gzip(text);
      const name = 'scr-slices-' + kyivStamp(recs[0].key) + '_' + kyivStamp(recs[recs.length - 1].key) + '-kyiv.ndjson' + (gz ? '.gz' : '');
      const blob = gz || new Blob([text], { type: 'application/x-ndjson' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = name;
      document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      if (onlyNew) slices.markExported(recs[recs.length - 1].key);
      slices.error = null;
    } catch (e) { slices.error = 'выгрузка не удалась: ' + (e.message || e); }
    await refreshSliceStats();
  }

  function journalDownload() {
    const snapshot = journal.exportObject();
    if (!snapshot) {
      $('journal-alert').hidden = false;
      $('journal-alert').textContent = 'Выгрузка отменена. ' + journal.error;
      return;
    }
    const blob = new Blob([JSON.stringify(snapshot, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'scr-002-journal.json';
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  // ---------- вспомогательное ----------
  const el = (tag, attrs, ...kids) => {
    const e = document.createElement(tag);
    for (const k in attrs || {}) {
      if (k === 'class') e.className = attrs[k];
      else if (k === 'text') e.textContent = attrs[k];
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] !== null && attrs[k] !== undefined && attrs[k] !== false) e.setAttribute(k, attrs[k]);
    }
    for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) e.append(c.nodeType ? c : String(c));
    return e;
  };
  const base = (sym) => sym.replace(/USDT$/, '');
  const pct = (r, d) => (r == null ? '—' : S.fmtR(r, d == null ? 2 : d) + '%');
  const signPct = (r) => (r == null ? '—' : (r.p > 0n ? '+' : '') + S.fmtR(r, 2) + '%');
  const usdt = (r) => (r == null ? '—' : S.fmtR(r, 0));
  const short = (r) => (r == null ? '—' : S.fmtShort(S.toNum(r)));
  const ratioTxt = (r) => (r == null ? '—' : S.fmtR(r, 1) + '×');
  const corrTxt = (c) => (c == null ? '—' : S.fmtNum(c, 2));
  function blockLabel(T) { return S.kyiv(T - 5 * MIN, false) + '–' + S.kyiv(T, false); }

  // ---------- данные ----------
  async function loadFixture() {
    const res = await fetch('../fixture/SCR-001.json', { cache: 'no-store' });
    if (!res.ok) throw new Error('Не удалось прочитать проект/SCR-001.json (' + res.status + ')');
    const fx = await res.json();
    st.fixture = fx;
    const cases = fx.cases.map(S.fromFixture);
    const r = S.screen(cases);
    const asOf = Date.parse(fx.as_of_utc);
    st.demo = {
      mode: 'demo', source: 'Синтетический снимок ' + fx.version + ' (проект/SCR-001.json)',
      T: S.boundary(asOf), asOf, checked: cases.length, detailed: cases.length,
      noData: r.hidden.filter((x) => x.status === 'gap' || x.status === 'invalid').length,
      active: r.active, hidden: r.hidden, btcOk: true, cfg: S.DEFAULT_CFG,
    };
    // сверка с эталоном
    const match = r.all.filter((x) => x.status === x.src.expected).length;
    const order = r.active.map((x) => x.symbol);
    st.selfcheck = {
      match, total: r.all.length,
      orderOk: JSON.stringify(order) === JSON.stringify(fx.expected_order),
      order, mism: r.all.filter((x) => x.status !== x.src.expected).map((x) => x.symbol + ': ' + x.status + ' ≠ ' + x.src.expected),
    };
  }

  function current() { return st.mode === 'demo' ? st.demo : (st.live && st.live.snapshot); }

  function isStale() {
    if (st.mode !== 'live') return null;
    const L = st.live; const snap = L && L.snapshot;
    if (!navigator.onLine) return 'Нет сети.';
    if (L && L.error) return 'Ошибка обновления: ' + L.error + '.';
    if (snap) {
      const why = S.sliceStale(snap.T, L.serverNow());
      if (why) return why + ' Граница ' + S.kyiv(S.boundary(L.serverNow()), false) + ' (Киев), показан блок ' + blockLabel(snap.T) + '.';
    }
    return null;
  }

  // ---------- сортировка (выбор хранится по символу) ----------
  function sorted(list) {
    if (st.sort === 'default') return S.sortActive(list);
    const [key, dir] = st.sort.split(':');
    const k = dir === 'desc' ? -1 : 1;
    return list.slice().sort((a, b) => {
      let c;
      if (key === 'symbol') c = a.symbol < b.symbol ? -1 : a.symbol > b.symbol ? 1 : 0;
      else c = S.cmp(a.m[key], b.m[key]);
      return (k * c) || S.defaultCompare(a, b);
    });
  }

  // ---------- отрисовка ----------
  function render() {
    const snap = current();
    const stale = isStale();
    document.body.dataset.mode = st.mode;
    $('m-demo').setAttribute('aria-checked', String(st.mode === 'demo'));
    $('m-live').setAttribute('aria-checked', String(st.mode === 'live'));
    $('live-ctl').hidden = st.mode !== 'live';
    const badge = $('mode-badge');
    if (st.mode === 'demo') { badge.className = 'badge demo'; badge.textContent = 'ТЕСТОВЫЕ ДАННЫЕ'; }
    else if (stale) { badge.className = 'badge stale'; badge.textContent = 'ДАННЫЕ УСТАРЕЛИ'; }
    else { badge.className = 'badge live'; badge.textContent = 'ОТКРЫТЫЕ ДАННЫЕ · ТОЛЬКО ЧТЕНИЕ'; }
    $('refresh').disabled = !!(st.live && st.live.busy);
    $('refresh').textContent = st.live && st.live.busy ? 'Обновление… ' + st.progress : 'Обновить';
    $('notice').textContent = st.mode === 'live' && st.notice ? st.notice : '';

    // баннер
    const b = $('banner');
    b.hidden = true; b.className = 'banner';
    if (st.mode === 'demo') {
      b.hidden = false;
      b.textContent = 'Тестовый снимок: 15 синтетических пар без сети. Числа — агрегаты для проверки отбора, не рынок. Цены внутри блоков не восстанавливаются.';
    } else if (stale) {
      b.hidden = false; b.className = 'banner bad';
      const ls = st.live.lastSuccessAt;
      b.textContent = 'Данные устарели. ' + stale + ' Последнее успешное обновление: ' + (ls ? S.kyivDay(ls) + ' ' + S.kyiv(ls) : 'ещё не было') +
        '. Новые кандидаты не выдаются до успешного обновления.';
    } else if (!snap) {
      b.hidden = false; b.className = 'banner info';
      b.textContent = st.live && st.live.busy ? 'Загрузка открытых данных: ' + st.progress + '…' : 'Открытые данные ещё не загружены. Нажмите «Обновить».';
    }

    // заголовок и метаданные
    $('subtitle').textContent = snap
      ? 'Бессрочные контракты USDT / Срез за 5 минут ' + blockLabel(snap.T) + ' / ' + S.kyiv(snap.asOf) + ', Киев'
      : 'Бессрочные контракты USDT / Срез за 5 минут';
    $('passed-n').textContent = snap ? (stale ? '—' : snap.active.length + ' из ' + snap.checked) : '—';
    $('passed-l').textContent = stale ? 'новые кандидаты не выдаются' : 'прошли фильтры';
    if (snap) {
      const parts = [
        'Источник: ' + snap.source,
        'снимок ' + S.kyivDay(snap.asOf) + ' ' + S.kyiv(snap.asOf) + ' (Киев)',
        'блок ' + new Date(snap.T - 5 * MIN).toISOString().slice(11, 16) + '–' + new Date(snap.T).toISOString().slice(11, 16) + ' UTC',
        'проверено пар: ' + snap.checked,
      ];
      if (snap.mode === 'live') parts.push('детально (оборот 24 ч ≥ 10 млн): ' + snap.detailed, 'без данных: ' + snap.noData,
        'BTC для связи: ' + (snap.btcOk ? 'есть' : 'нет'), 'запросов: ' + snap.requests + ', вес ' + snap.weight);
      else parts.push('без данных: ' + snap.noData);
      if (st.mode === 'live' && st.live.lastSuccessAt) parts.push('успешно обновлено ' + S.kyiv(st.live.lastSuccessAt));
      $('meta').textContent = parts.join(' · ');
    } else $('meta').textContent = '';

    const cfg = (snap && snap.cfg) || S.DEFAULT_CFG;
    $('chips').replaceChildren(
      el('li', { text: 'Оборот 24 ч ≥ ' + S.fmtShort(Number(cfg.min24)) }),
      el('li', { text: 'Оборот 5 м ≥ ' + S.fmtShort(Number(cfg.min5)) }),
      el('li', { text: 'Рост оборота ≥ ' + S.fmtNum(Number(cfg.minRatio), 2) + '×' }),
      el('li', { text: 'Размах ≥ ' + S.fmtNum(Number(cfg.minRange), 2) + '%' }),
      el('li', { text: 'Спред ≤ ' + S.fmtNum(Number(cfg.maxSpread), 2) + '%' }),
      el('li', { text: 'Котировка не старше ' + cfg.maxQuoteAgeS + ' с' }),
    );
    $('sort').value = st.sort;

    renderList(snap, stale);
    renderHidden(snap);
    renderSelfcheck();
    renderD2();
    renderCard(snap, stale);
    renderWatch();
    renderJournal();
    renderSlices();
  }

  function rowFor(r) {
    const tr = el('tr', {
      class: 'row', tabindex: '0', 'aria-selected': String(st.selected === r.symbol), 'data-sym': r.symbol,
      onclick: () => select(r.symbol), onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(r.symbol); } },
    },
    el('td', { class: 'sym' }, el('b', { text: base(r.symbol) }), el('small', { text: '/USDT' })),
    el('td', { class: 'n', text: short(r.m.q5) }),
    el('td', { class: 'n ratio', text: ratioTxt(r.m.ratio) }),
    el('td', { class: 'n ' + (r.m.change && r.m.change.p < 0n ? 'down' : 'up'), text: signPct(r.m.change) }),
    el('td', { class: 'n', text: pct(r.m.range) }),
    el('td', { class: 'n c-sp', text: pct(r.m.spread) }),
    el('td', { class: 'n c-btc', text: corrTxt(r.corr) }));
    return tr;
  }

  function renderList(snap, stale) {
    const body = $('rows');
    const list = snap ? sorted(snap.active) : [];
    const rows = [];
    for (const r of list) {
      rows.push(rowFor(r));
      if (st.selected === r.symbol) rows.push(el('tr', { class: 'detail' }, el('td', { colspan: '7' }, cardNode(snap, stale))));
    }
    // выбранная пара выпала: на телефоне показываем причину сверху списка
    if (snap && st.selected && !list.some((r) => r.symbol === st.selected)) {
      rows.unshift(el('tr', { class: 'detail' }, el('td', { colspan: '7' }, cardNode(snap, stale))));
    }
    body.replaceChildren(...rows);
    $('list').classList.toggle('stale-list', !!stale);
    const empty = $('empty');
    empty.hidden = !(snap && list.length === 0);
    empty.textContent = 'Нет пар, прошедших все пять условий на этом срезе.';
  }

  function renderHidden(snap) {
    const hidden = snap ? snap.hidden : [];
    $('hidden-n').textContent = String(hidden.length);
    $('hidden-btn').setAttribute('aria-expanded', String(st.showHidden));
    $('hidden-box').hidden = !st.showHidden;
    if (!st.showHidden) return;
    // порядок: проблемы данных, затем по коду причины, затем символ; отсев по 24 ч — в конце и свёрнуто
    const order = (s) => { const i = S.REASONS.indexOf(s); return i < 0 ? 99 : i; };
    const detailed = hidden.filter((r) => !r.prefilter).sort((a, b) => order(a.status) - order(b.status) || (a.symbol < b.symbol ? -1 : 1));
    const pre = hidden.filter((r) => r.prefilter);
    const mk = (r) => el('tr', {
      class: 'row', tabindex: '0', 'aria-selected': String(st.selected === r.symbol),
      onclick: () => select(r.symbol), onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(r.symbol); } },
    },
    el('td', { class: 'sym' }, el('b', { text: base(r.symbol) })),
    el('td', { class: 'why' }, el('code', { text: r.status }), ' — ', whyText(r)),
    el('td', { class: 'n c-q', text: short(r.m.turnover24) }));
    const shown = detailed.concat(pre.slice(0, st.showAllPre ? pre.length : 0));
    $('hidden-rows').replaceChildren(...shown.map(mk));
    const more = $('hidden-more');
    more.replaceChildren();
    if (pre.length) {
      more.append('Ещё ' + pre.length + ' пар отсеяны по обороту 24 ч до загрузки минутной истории (low_24h). ');
      more.append(el('button', { class: 'btn ghost', text: st.showAllPre ? 'Свернуть' : 'Показать', onclick: () => { st.showAllPre = !st.showAllPre; render(); } }));
    }
  }

  function whyText(r) {
    const cfg = S.DEFAULT_CFG;
    const m = r.m;
    switch (r.status) {
      case 'gap': return S.reasonText('gap') + (r.src && r.src.missing ? ' (нет ' + r.src.missing + ' мин)' : '');
      case 'invalid': return S.reasonText('invalid') + (r.problems.length ? ': ' + r.problems.join('; ') : '');
      case 'stale': return S.reasonText('stale', cfg) + ' (' + S.fmtR(m.quoteAgeS, 1) + ' с)';
      case 'low_24h': return 'Оборот 24 ч ' + usdt(m.turnover24) + ' < ' + S.fmtInt(Number(cfg.min24)) + ' USDT';
      case 'wide_spread': return 'Спред ' + pct(m.spread, 3) + ' > ' + S.fmtNum(Number(cfg.maxSpread), 2) + '%' + (m.ratio ? ' (рост оборота ' + ratioTxt(m.ratio) + ' не спасает)' : '');
      case 'low_5m': return 'Оборот 5 мин ' + usdt(m.q5) + ' < ' + S.fmtInt(Number(cfg.min5)) + ' USDT';
      case 'normal_volume': return 'Рост оборота ' + S.fmtR(m.ratio, 2) + '× < ' + S.fmtNum(Number(cfg.minRatio), 2) + '×';
      case 'narrow_range': return 'Размах ' + pct(m.range, 2) + ' < ' + S.fmtNum(Number(cfg.minRange), 2) + '%';
      case 'no_ticker': return S.reasonText('no_ticker');
      default: return S.reasonText(r.status, cfg);
    }
  }

  function renderSelfcheck() {
    const box = $('selfcheck');
    box.hidden = st.mode !== 'demo' || !st.selfcheck;
    if (box.hidden) return;
    const c = st.selfcheck;
    const ok = c.match === c.total && c.orderOk;
    box.replaceChildren(
      'Сверка с эталоном JSON: ',
      el('b', { class: c.match === c.total ? 'ok' : 'fail', text: c.match + ' из ' + c.total + ' совпали' }),
      ' · порядок ',
      el('b', { class: c.orderOk ? 'ok' : 'fail', text: c.orderOk ? 'совпал' : 'не совпал' }),
      ' (' + c.order.map(base).join(', ') + ')' + (ok ? '' : ' · расхождения: ' + c.mism.join('; ')),
      ' · ', el('a', { href: 'test.html', text: 'все проверки' }),
    );
  }

  function findSel(snap) {
    if (!snap || !st.selected) return null;
    return snap.active.find((r) => r.symbol === st.selected) || snap.hidden.find((r) => r.symbol === st.selected) || null;
  }

  function renderCard(snap, stale) {
    const side = $('side');
    side.replaceChildren(snap && st.selected ? cardNode(snap, stale) : el('div', { class: 'placeholder', text: 'Выберите пару в списке: здесь будут график, числа отбора и причина попадания в список.' }));
  }

  function cond(ok, title, formula) {
    const mark = ok === true ? el('span', { class: 'ok', text: '✓' }) : ok === false ? el('span', { class: 'no', text: '✗' }) : el('span', { class: 'na', text: '·' });
    return el('li', {}, mark, el('div', {}, el('span', { class: 'k', text: title + ' ' }), el('span', { class: 'f', text: formula })));
  }

  function cardNode(snap, stale) {
    const r = findSel(snap);
    const card = el('div', { class: 'card' });
    if (!r) {
      card.append(el('div', { class: 'pair', text: base(st.selected) + ' / USDT' }),
        el('div', { class: 'alert', text: 'Пары нет в текущем снимке (нет в справочнике или в данных источника). Выбор сохранён, другая пара не подставлена.' }),
        el('button', { class: 'btn ghost', text: 'Снять выбор', onclick: () => { st.selected = null; render(); } }));
      return card;
    }
    const m = r.m, cfg = snap.cfg || S.DEFAULT_CFG;
    const active = r.status === 'active';
    const watched = watchGet().indexOf(r.symbol) >= 0;
    card.append(el('div', { class: 'ch' },
      el('span', { class: 'pair', text: base(r.symbol) + ' / USDT' }),
      el('span', { class: 'pill' + (active ? '' : ' out'), text: active ? 'Наблюдение' : 'Скрыта: ' + r.status })));
    card.append(el('div', { class: 'px' }, el('b', { text: m.close ? S.fmtR(m.close, decimalsOf(m.close)) : '—' }),
      el('span', { class: m.change && m.change.p < 0n ? 'down' : 'up', text: signPct(m.change) }), ' за 5 мин (' + blockLabel(snap.T) + ')'));
    if (!active) {
      card.append(el('div', { class: 'alert', text: 'Пара не в списке на срезе ' + blockLabel(snap.T) + '. Первая причина: ' + whyText(r) + '.' }));
    }
    if (stale) card.append(el('div', { class: 'alert', text: 'Данные устарели: показан срез ' + blockLabel(snap.T) + ', новые кандидаты не выдаются.' }));
    card.append(chartNode(snap, r));

    const pass = (c, ok) => (c == null ? null : ok);
    const min24 = S.dec(cfg.min24), min5 = S.dec(cfg.min5), mr = S.dec(cfg.minRatio), mrg = S.dec(cfg.minRange), msp = S.dec(cfg.maxSpread);
    card.append(el('h3', { text: active ? 'Почему монета в списке?' : 'Проверка пяти условий' }));
    const baseStart = snap.T - 65 * MIN, baseEnd = snap.T - 5 * MIN;
    const chk = (v, f) => (v == null ? null : f(v));
    const c24 = chk(m.turnover24, (v) => S.cmp(v, min24) >= 0), c5 = chk(m.q5, (v) => S.cmp(v, min5) >= 0);
    const cr = chk(m.ratio, (v) => S.cmp(v, mr) >= 0), crg = chk(m.range, (v) => S.cmp(v, mrg) >= 0);
    const csp = chk(m.spread, (v) => S.cmp(v, msp) <= 0);
    const ge = (ok) => (ok === false ? '<' : '≥');
    card.append(el('ul', { class: 'conds' },
      // знак показывает фактическое сравнение: ≥ / < для нижних порогов, ≤ / > для спреда
      cond(c24, 'Оборот 24 ч', usdt(m.turnover24) + ' USDT ' + ge(c24) + ' ' + S.fmtInt(S.toNum(min24))),
      cond(c5, 'Оборот 5 мин', 'Q = ' + usdt(m.q5) + ' USDT за блок ' + blockLabel(snap.T) + ' ' + ge(c5) + ' ' + S.fmtInt(S.toNum(min5))),
      cond(cr, 'Рост оборота',
        usdt(m.q5) + ' / медиана ' + usdt(m.median) + ' = ' + (m.ratio ? S.fmtR(m.ratio, 2) : '—') + ' ' + ge(cr) + ' ' + S.fmtNum(S.toNum(mr), 2) +
        '. База — 12 блоков ' + S.kyiv(baseStart, false) + '–' + S.kyiv(baseEnd, false) + ', текущий блок не входит'),
      cond(crg, 'Размах',
        '100 × (' + num(m.high) + ' − ' + num(m.low) + ') / ' + num(m.open) + ' = ' + pct(m.range) + ' ' + ge(crg) + ' ' + S.fmtNum(S.toNum(mrg), 2) + '%'),
      cond(csp, 'Спред',
        '200 × (' + num(m.ask) + ' − ' + num(m.bid) + ') / (ask + bid) = ' + pct(m.spread, 3) + ' ' + (csp === false ? '>' : '≤') + ' ' + S.fmtNum(S.toNum(msp), 2) + '%' +
        (m.quoteAgeS ? ', котировке ' + S.fmtR(m.quoteAgeS, 1) + ' с' : '')),
      cond(null, 'Связь с BTC', corrTxt(r.corr) + ' — контекст, на отбор не влияет' + (r.corr == null ? ' (нет ряда BTC или ряд постоянен)' : '')),
    ));
    card.append(el('p', { class: 'note', text: (active ? base(r.symbol) + ' прошла все пять условий. ' : '') +
      'Рост оборота сам по себе не указывает направление сделки; движение вниз тоже учитывается. Статус «Наблюдение» — не команда на сделку.' }));
    card.append(el('div', { class: 'actions' },
      el('button', {
        class: 'btn primary' + (watched ? ' done' : ''), 'aria-pressed': String(watched), text: watched ? '✓ В наблюдении' : '＋ В наблюдение',
        onclick: () => { if (!watched) { watchAdd(r.symbol); render(); } },
      }),
      watched ? el('button', { class: 'btn ghost', text: 'Убрать', onclick: () => { watchDel(r.symbol); render(); } }) : null));
    return card;
  }
  function num(r) { return r ? S.fmtR(r, decimalsOf(r)) : '—'; }
  // наименьшее число знаков, при котором значение записывается точно (не меньше 2, не больше 10)
  function decimalsOf(r) { let p = 1n; for (let k = 0; k <= 10; k++) { if (p % r.q === 0n) return Math.max(2, k); p *= 10n; } return 10; }

  // ---------- график ----------
  function chartNode(snap, r) {
    if (snap.mode === 'demo') return demoChart(snap, r);
    const key = r.symbol + '|' + snap.T;
    const c = st.chart.get(key);
    if (!c) {
      st.chart.set(key, 'loading');
      st.live.chart(r.symbol, snap.T).then((rows) => { st.chart.set(key, { rows }); render(); })
        .catch((e) => { st.chart.set(key, { error: e.message }); render(); });
    }
    if (!c || c === 'loading') return el('p', { class: 'cap', text: 'Загрузка 5-минутных свечей…' });
    if (c.error) return el('p', { class: 'cap', text: 'График недоступен: ' + c.error });
    return liveChart(snap, r, c.rows);
  }

  const NS = 'http://www.w3.org/2000/svg';
  function sv(tag, attrs, text) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; }

  function demoChart(snap, r) {
    // только настоящие агрегаты фикстуры: 12 блоков базы + текущий; одна свеча OHLC текущего блока
    const wrap = el('div');
    const W = 440, H = 190, pad = 8, vx = 300;
    const svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'Оборот по 5-минутным блокам и OHLC текущего блока' });
    const vals = (r.m.prev12 || []).map(S.toNum).concat([S.toNum(r.m.q5)]).map((x) => (x == null ? 0 : x));
    const max = Math.max(1, ...vals) * 1.1;
    const bw = (vx - pad * 2) / 13;
    const y = (v) => H - 22 - (v / max) * (H - 40);
    vals.forEach((v, i) => {
      svg.append(sv('rect', { x: pad + i * bw + 2, y: y(v), width: bw - 4, height: Math.max(0, H - 22 - y(v)), rx: 2, fill: i === 12 ? '#5be4b2' : '#3a4c63' }));
    });
    if (r.m.median) {
      const my = y(S.toNum(r.m.median));
      svg.append(sv('line', { x1: pad, x2: vx - pad, y1: my, y2: my, stroke: '#ffcb7e', 'stroke-dasharray': '4 3' }));
      svg.append(sv('text', { x: pad + 2, y: my - 4, fill: '#ffcb7e', 'font-size': 11 }, 'медиана ' + short(r.m.median)));
    }
    svg.append(sv('text', { x: pad, y: H - 6, fill: '#6f8399', 'font-size': 11 }, S.kyiv(snap.T - 65 * MIN, false)));
    svg.append(sv('text', { x: vx - pad, y: H - 6, fill: '#6f8399', 'font-size': 11, 'text-anchor': 'end' }, S.kyiv(snap.T, false)));
    svg.append(sv('text', { x: pad, y: 12, fill: '#9caec2', 'font-size': 11 }, 'Оборот, USDT · 13 блоков по 5 мин'));
    // свеча текущего блока
    const o = S.toNum(r.m.open), h = S.toNum(r.m.high), l = S.toNum(r.m.low), c = S.toNum(r.m.close);
    if ([o, h, l, c].every((x) => x != null && x > 0) && h >= l) {
      const top = 24, bot = H - 22, span = (h - l) || 1;
      const py = (p) => top + (h - p) / span * (bot - top);
      const cx = vx + 70, col = c >= o ? '#5be4b2' : '#ff8a8a';
      svg.append(sv('line', { x1: cx, x2: cx, y1: py(h), y2: py(l), stroke: col, 'stroke-width': 2 }));
      svg.append(sv('rect', { x: cx - 14, y: Math.min(py(o), py(c)), width: 28, height: Math.max(2, Math.abs(py(o) - py(c))), fill: col }));
      svg.append(sv('text', { x: cx + 20, y: py(h) + 4, fill: '#9caec2', 'font-size': 11 }, 'H ' + S.fmtNum(h, 2)));
      svg.append(sv('text', { x: cx + 20, y: py(l) + 4, fill: '#9caec2', 'font-size': 11 }, 'L ' + S.fmtNum(l, 2)));
      svg.append(sv('text', { x: cx, y: 12, fill: '#9caec2', 'font-size': 11, 'text-anchor': 'middle' }, 'OHLC блока'));
    }
    wrap.append(svg, el('p', { class: 'cap', text: 'Тестовые агрегаты из JSON: обороты блоков и OHLC текущего блока. Цены внутри блоков не восстанавливаются, свечи прошлых блоков не рисуются.' }));
    return wrap;
  }

  function liveChart(snap, r, rows) {
    const wrap = el('div');
    if (!rows.length) { wrap.append(el('p', { class: 'cap', text: 'Нет закрытых 5-минутных свечей.' })); return wrap; }
    const W = 440, H = 230, pad = 6, priceH = 140, volTop = 160, volBot = H - 18;
    const svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': '5-минутные свечи и оборот ' + base(r.symbol) });
    const hi = Math.max(...rows.map((x) => x.h)), lo = Math.min(...rows.map((x) => x.l));
    const span = (hi - lo) || hi * 0.001 || 1;
    const py = (p) => 18 + (hi - p) / span * (priceH - 18);
    const qmax = Math.max(1, ...rows.map((x) => x.q));
    const vy = (q) => volBot - q / qmax * (volBot - volTop);
    const n = rows.length, bw = (W - 60 - pad) / n;
    // зона базы (12 блоков) и текущий блок
    const iBase = rows.findIndex((x) => x.t >= snap.T - 65 * MIN);
    if (iBase >= 0) svg.append(sv('rect', { x: pad + iBase * bw, y: 14, width: Math.max(0, (n - 1 - iBase)) * bw, height: H - 30, fill: '#172333' }));
    rows.forEach((x, i) => {
      const cx = pad + i * bw + bw / 2, col = x.c >= x.o ? '#5be4b2' : '#ff8a8a';
      const cur = x.t === snap.T - 5 * MIN;
      svg.append(sv('line', { x1: cx, x2: cx, y1: py(x.h), y2: py(x.l), stroke: col }));
      svg.append(sv('rect', { x: cx - bw * 0.35, y: Math.min(py(x.o), py(x.c)), width: bw * 0.7, height: Math.max(1, Math.abs(py(x.o) - py(x.c))), fill: col }));
      svg.append(sv('rect', { x: cx - bw * 0.35, y: vy(x.q), width: bw * 0.7, height: volBot - vy(x.q), fill: cur ? '#5be4b2' : '#3a4c63' }));
    });
    if (r.m.median) { const my = vy(S.toNum(r.m.median)); if (my >= volTop - 20) svg.append(sv('line', { x1: pad, x2: W - 60, y1: my, y2: my, stroke: '#ffcb7e', 'stroke-dasharray': '4 3' })); }
    svg.append(sv('text', { x: W - 56, y: py(hi) + 4, fill: '#9caec2', 'font-size': 10.5 }, S.fmtNum(hi, hi < 1 ? 5 : 2)));
    svg.append(sv('text', { x: W - 56, y: py(lo) + 4, fill: '#9caec2', 'font-size': 10.5 }, S.fmtNum(lo, lo < 1 ? 5 : 2)));
    svg.append(sv('text', { x: W - 56, y: volTop + 8, fill: '#9caec2', 'font-size': 10.5 }, short(S.dec(String(Math.round(qmax))))));
    svg.append(sv('text', { x: pad, y: 11, fill: '#9caec2', 'font-size': 11 }, 'Свечи 5 мин и оборот USDT · затемнено: база + текущий блок'));
    svg.append(sv('text', { x: pad, y: H - 4, fill: '#6f8399', 'font-size': 10.5 }, S.kyiv(rows[0].t, false)));
    svg.append(sv('text', { x: W - 60, y: H - 4, fill: '#6f8399', 'font-size': 10.5, 'text-anchor': 'end' }, S.kyiv(rows[n - 1].t + 5 * MIN, false)));
    wrap.append(svg, el('p', { class: 'cap', text: 'Binance klines 5m, закрытые блоки до ' + S.kyiv(snap.T, false) + ' (Киев). Медиана базы — пунктир.' }));
    return wrap;
  }

  function renderWatch() {
    const a = watchGet();
    $('watch-count').textContent = String(a.length);
    $('tab-act').setAttribute('aria-selected', String(st.view === 'act'));
    $('tab-watch').setAttribute('aria-selected', String(st.view === 'watch'));
    $('view-act').hidden = st.view !== 'act';
    $('view-watch').hidden = st.view !== 'watch';
    $('tab-journal').setAttribute('aria-selected', String(st.view === 'journal'));
    $('view-journal').hidden = st.view !== 'journal';
    if (st.view !== 'watch') return;
    const snap = current();
    const ul = $('watch-list');
    if (!a.length) { ul.replaceChildren(el('li', {}, el('span', { class: 'st', text: 'Список пуст. Добавьте пару кнопкой «В наблюдение» в карточке.' }))); return; }
    ul.replaceChildren(...a.map((sym) => {
      let stTxt = 'нет в текущем снимке';
      if (snap) {
        const r = snap.active.find((x) => x.symbol === sym) || snap.hidden.find((x) => x.symbol === sym);
        if (r) stTxt = r.status === 'active' ? 'сейчас в списке активных' : 'скрыта: ' + r.status;
      }
      return el('li', {},
        el('span', {}, el('b', { text: base(sym) + '/USDT' }), ' ', el('span', { class: 'st', text: stTxt })),
        el('span', {},
          el('button', { class: 'btn ghost', text: 'Открыть', onclick: () => { st.view = 'act'; select(sym); } }), ' ',
          el('button', { class: 'btn ghost', text: 'Убрать', onclick: () => { watchDel(sym); render(); } })));
    }));
  }

  // ---------- действия ----------
  function select(sym) {
    st.selected = sym;
    const snap = current();
    if (snap && snap.hidden.some((r) => r.symbol === sym) && !snap.active.some((r) => r.symbol === sym)) st.showHidden = true;
    render();
    const row = document.querySelector('#rows tr.row[data-sym="' + CSS.escape(sym) + '"]');
    if (row) row.focus({ preventScroll: true });
  }

  async function doRefresh(manual) {
    if (!st.live) st.live = new window.SCRLive.LiveSource();
    const L = st.live;
    if (L.busy) return;
    st.notice = '';
    try {
      await L.refresh((p) => { st.progress = p; render(); });
      d2Log('ok');
      // SCR-002: годный срез применяется к журналу; устаревание проверяется по времени сервера сейчас
      journal.apply(L.snapshot, { serverNow: L.serverNow() });
      // SCR-004: полный срез — на каждый успешный расчёт (в том числе повтор внутри блока)
      await sliceSave(S.sliceRecord(L.snapshot));
    } catch (e) {
      // отказ «слишком часто» не трогает L.error: прежняя ошибка и признак устаревания остаются
      if (/Слишком часто|уже идёт/.test(e.message)) { if (manual) st.notice = e.message; }
      else {
        d2Log('error', e.message || String(e)); journal.apply(null, { error: e.message || String(e) });
        await sliceSave(S.sliceErrorRecord(L.serverNow(), e.message || String(e), L.snapshot ? L.snapshot.T : null));
      }
    }
    st.progress = '';
    render();
  }

  function setMode(m) {
    if (st.mode === m) return;
    st.mode = m;
    if (m === 'live' && !(st.live && st.live.snapshot)) doRefresh(true);
    render();
  }

  // авто: проверка раз в секунду, запрос — только когда наступил новый 5-минутный блок
  // перерисовка по таймеру — только когда изменилось состояние «устарело», чтобы не сбивать фокус и прокрутку
  let lastStaleKey = null;
  function tick() {
    if (st.mode !== 'live' || !st.live) return;
    const key = String(isStale());
    if (key !== lastStaleKey) { lastStaleKey = key; render(); }
    if (!$('auto').checked) return;
    const L = st.live;
    const now = L.serverNow();
    const Tnow = S.boundary(now);
    const lastT = L.snapshot ? L.snapshot.T : 0;
    const sinceAttempt = L.lastAttemptAt ? Date.now() - L.lastAttemptAt : Infinity;
    if (!L.busy && Tnow > lastT && now - Tnow >= 3000 && Date.now() >= L.backoffUntil && sinceAttempt >= 60000) doRefresh(false);
  }

  // ---------- запуск ----------
  function bind() {
    $('m-demo').onclick = () => setMode('demo');
    $('m-live').onclick = () => setMode('live');
    $('refresh').onclick = () => doRefresh(true);
    $('d2-dl').onclick = d2Download;
    $('d2-clear').onclick = () => { localStorage.removeItem(D2_KEY); render(); };
    $('sort').onchange = (e) => { st.sort = e.target.value; render(); };
    $('hidden-btn').onclick = () => { st.showHidden = !st.showHidden; render(); };
    $('tab-act').onclick = () => { st.view = 'act'; render(); };
    $('tab-watch').onclick = () => { st.view = 'watch'; render(); };
    $('tab-journal').onclick = () => { st.view = 'journal'; render(); refreshSliceStats(); };
    $('journal-dl').onclick = journalDownload;
    $('slices-dl-new').onclick = () => slicesDownload(true);
    $('slices-dl-all').onclick = () => slicesDownload(false);
    $('journal-closed').onchange = render;
    $('journal-clear').onclick = () => { if (confirm('Удалить все записи журнала первого обнаружения в этом браузере? Сначала можно скачать JSON.')) { journal.clear(); render(); } };
    window.addEventListener('online', render);
    window.addEventListener('offline', render);
    window.addEventListener('storage', (e) => { if (e.key === WATCH_KEY || e.key === JOURNAL_KEY) render(); });
    setInterval(tick, 1000);
  }

  async function start() {
    bind();
    try { await loadFixture(); }
    catch (e) {
      const b = $('banner'); b.hidden = false; b.className = 'banner bad';
      b.textContent = 'Тестовые данные не загружены: ' + e.message + '. Откройте страницу через Скринер.cmd (локальный адрес http://localhost:8001/screener/).';
      return;
    }
    render();
    refreshSliceStats();
    diskSync(); // досылка накопленного в браузере, пока сервер не сохранял срезы
  }
  window.SCRApp = { st, render, select, setMode, doRefresh, isStale, journal, slices, disk, diskSync, refreshSliceStats };
  start();
})();

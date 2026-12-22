/* SCR-001 · режим открытых рыночных данных (только чтение).
 * Источник прототипа: Binance USDⓈ-M Futures, публичные REST-методы без ключей.
 * Это не выбор торговой площадки. Никаких ордеров, ключей и подписанных запросов здесь нет.
 *
 * Шаги одного обновления:
 *   time (1) → exchangeInfo (1, кеш 1 ч) → ticker/24hr (40) → отсев по обороту 24 ч
 *   → klines 1m только для прошедших отсев и BTCUSDT (1 на пару, догрузка с первой недостающей минуты)
 *   → ticker/bookTicker (5) непосредственно перед расчётом → отбор по правилам 0.1.
 * Закрытые минутные свечи кешируются в памяти страницы. Действия пользователя (выбор, сортировка) сеть не трогают.
 */
(function (root) {
  'use strict';
  const SCR = root.SCR;
  const MIN = 60000;

  function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

  class LiveSource {
    constructor(opts) {
      opts = opts || {};
      this.base = opts.base || 'https://fapi.binance.com';
      this.fetch = opts.fetch || ((u, o) => root.fetch(u, o));
      this.now = opts.now || (() => Date.now());
      this.cfg = opts.cfg || SCR.DEFAULT_CFG;
      this.budgetPerMin = opts.budgetPerMin || 900;   // свой потолок веса, у биржи лимит выше
      this.concurrency = opts.concurrency || 4;
      this.minRefreshMs = opts.minRefreshMs != null ? opts.minRefreshMs : 20000;
      this.btc = 'BTCUSDT';
      this.minutes = new Map();   // symbol → Map(openTime → свеча)
      this.charts = new Map();    // symbol|T → 5m klines
      this.weightLog = [];        // [{t, w}]
      this.info = null; this.infoAt = 0;
      this.offset = 0;
      this.busy = false;
      this.backoffUntil = 0;
      this.lastSuccessAt = null;  // локальное время последнего успешного обновления
      this.lastAttemptAt = null;
      this.lastStartAt = 0;
      this.error = null;
      this.snapshot = null;
      this.requests = 0;
    }

    serverNow() { return this.now() + this.offset; }
    weightLastMinute() { const c = this.now() - MIN; this.weightLog = this.weightLog.filter((x) => x.t > c); return this.weightLog.reduce((s, x) => s + x.w, 0); }

    async get(path, params, weight) {
      if (this.now() < this.backoffUntil) throw new Error('Биржа ограничила запросы, пауза до ' + SCR.kyiv(this.backoffUntil));
      // свой бюджет веса: ждём, пока окно минуты освободится
      for (let guard = 0; this.weightLastMinute() + weight > this.budgetPerMin; guard++) {
        if (guard > 70) throw new Error('Превышен собственный бюджет запросов');
        await sleep(1000);
      }
      this.weightLog.push({ t: this.now(), w: weight });
      const qs = Object.keys(params || {}).map((k) => encodeURIComponent(k) + '=' + encodeURIComponent(params[k])).join('&');
      const url = this.base + path + (qs ? '?' + qs : '');
      this.requests++;
      let res;
      try { res = await this.fetch(url, { cache: 'no-store', credentials: 'omit' }); }
      catch (e) { throw new Error('Нет связи с источником (' + path + ')'); }
      if (res.status === 429 || res.status === 418) {
        const ra = Number(res.headers && res.headers.get && res.headers.get('Retry-After')) || 60;
        this.backoffUntil = this.now() + ra * 1000;
        throw new Error('Биржа вернула ' + res.status + ' (ограничение запросов), пауза ' + ra + ' с');
      }
      if (!res.ok) throw new Error('Ответ ' + res.status + ' на ' + path);
      const data = await res.json();
      return { data, at: this.now() };
    }

    async syncTime() {
      const t0 = this.now();
      const { data, at } = await this.get('/fapi/v1/time', {}, 1);
      if (!data || !Number.isFinite(data.serverTime)) throw new Error('Нет времени сервера');
      this.offset = data.serverTime - Math.round((t0 + at) / 2);
    }

    async symbols() {
      if (!this.info || this.now() - this.infoAt > 3600e3) {
        const { data } = await this.get('/fapi/v1/exchangeInfo', {}, 1);
        if (!data || !Array.isArray(data.symbols)) throw new Error('Неполный справочник exchangeInfo');
        const info = data.symbols
          .filter((s) => s.contractType === 'PERPETUAL' && s.quoteAsset === 'USDT' && s.status === 'TRADING')
          .map((s) => s.symbol).sort();
        // пустой или оборванный справочник не запоминаем (кеш живёт час): BTCUSDT в нём есть всегда
        if (info.indexOf(this.btc) < 0) throw new Error('Пустой или неполный справочник exchangeInfo: нет ' + this.btc);
        this.info = info;
        this.listed = new Set(data.symbols.map((s) => s.symbol)); // все контракты, в том числе снятые с торгов
        this.infoAt = this.now();
      }
      return this.info;
    }

    /** Догрузка минут окна. qs — счётчики качества ответа источника (D2). */
    async ensureMinutes(sym, T, qs) {
      let c = this.minutes.get(sym);
      if (!c) { c = new Map(); this.minutes.set(sym, c); }
      // ошибочная минута не должна жить в кеше до конца окна: запрашиваем её заново
      for (const [t, k] of c) if (SCR.minuteProblems(k).length) c.delete(t);
      const miss = SCR.missingMinutes(c, T, this.cfg.blockMin, this.cfg.baseBlocks);
      if (!miss.length) { if (qs) qs.cached++; return 0; }
      const { data } = await this.get('/fapi/v1/klines', { symbol: sym, interval: '1m', startTime: miss[0], endTime: T - 1, limit: 99 }, 1);
      if (!Array.isArray(data)) throw new Error('Неполный ответ klines ' + sym);
      const now = this.serverNow();
      if (qs) {
        qs.requested++;
        const seen = new Set();
        for (const r of data) {
          const o = Number(r && r[0]);
          qs.rows++;
          if (seen.has(o)) qs.dupInResponse++;
          seen.add(o);
          if (!(Number(r[6]) < now)) qs.unclosed++;
          else if (c.has(o)) qs.overlap++;
        }
      }
      const added = SCR.mergeKlines(c, data, now);
      if (qs) qs.added += added;
      return added;
    }

    trim(T) {
      const keepFrom = T - 120 * MIN;
      for (const c of this.minutes.values()) for (const t of c.keys()) if (t < keepFrom) c.delete(t);
      for (const k of this.charts.keys()) if (Number(k.split('|')[1]) < T - 60 * MIN) this.charts.delete(k);
    }

    async pool(items, fn) {
      let i = 0; const errors = [];
      const worker = async () => { while (i < items.length) { const it = items[i++]; try { await fn(it); } catch (e) { errors.push([it, e]); } } };
      await Promise.all(Array.from({ length: Math.min(this.concurrency, items.length) }, worker));
      return errors;
    }

    /** Одно обновление. При ошибке бросает исключение, прежний снимок остаётся, новый не выдаётся. */
    async refresh(onProgress) {
      if (this.busy) throw new Error('Обновление уже идёт');
      if (this.now() - this.lastStartAt < this.minRefreshMs) throw new Error('Слишком часто: подождите несколько секунд');
      this.busy = true; this.lastStartAt = this.now(); this.lastAttemptAt = this.now();
      const progress = (s) => { if (onProgress) onProgress(s); };
      const w0 = this.weightLastMinute(), r0 = this.requests;
      try {
        progress('время сервера');
        await this.syncTime();
        progress('справочник контрактов');
        const syms = await this.symbols();
        progress('суточный оборот');
        const { data: t24 } = await this.get('/fapi/v1/ticker/24hr', {}, 40);
        if (!Array.isArray(t24)) throw new Error('Неполный ответ ticker/24hr');
        const vol = new Map(t24.map((x) => [x.symbol, x.quoteVolume]));
        const T = SCR.boundary(this.serverNow(), this.cfg.blockMin);
        const min24 = SCR.dec(this.cfg.min24);
        if (!syms.some((s) => SCR.dec(vol.get(s)))) throw new Error('Пустой или негодный ответ ticker/24hr: нет оборота ни по одной паре');
        const pre = [], cand = [];
        for (const s of syms) {
          const v = SCR.dec(vol.get(s));
          if (!v || v.p < 0n) pre.push({ symbol: s, status: 'no_ticker', m: {}, problems: ['нет суточного оборота'], corr: null });
          else if (SCR.cmp(v, min24) < 0) pre.push({ symbol: s, status: 'low_24h', m: { turnover24: v }, problems: [], corr: null, prefilter: true });
          else cand.push(s);
        }
        const need = cand.indexOf(this.btc) >= 0 ? cand.slice() : cand.concat([this.btc]);
        let done = 0;
        progress('минутные свечи 0/' + need.length);
        const qs = { requested: 0, cached: 0, rows: 0, added: 0, unclosed: 0, dupInResponse: 0, overlap: 0 };
        const errs = await this.pool(need, async (s) => { await this.ensureMinutes(s, T, qs); done++; if (done % 10 === 0) progress('минутные свечи ' + done + '/' + need.length); });
        // нет связи / ограничение — весь срез считается неполным
        const fatal = errs.find(([, e]) => /Нет связи|ограничени|бюджет/.test(e.message));
        if (fatal) throw fatal[1];
        progress('котировки');
        const { data: book } = await this.get('/fapi/v1/ticker/bookTicker', {}, 5);
        if (!Array.isArray(book)) throw new Error('Неполный ответ bookTicker');
        const q = new Map(book.map((x) => [x.symbol, x]));
        // возраст котировки — по полю time снимка биржи относительно времени сервера в момент расчёта
        const evalServerNow = this.serverNow();
        // наступила следующая пятиминутка (в том числе ровно на границе) — срез устарел, кандидатов не выдаём
        if (SCR.boundary(evalServerNow, this.cfg.blockMin) !== T) throw new Error('Срез устарел до окончания загрузки');
        const btcCache = this.minutes.get(this.btc) || new Map();
        const btcCloses = SCR.closes61(btcCache, T);
        const cases = cand.map((s) => {
          const b = q.get(s) || {};
          return SCR.caseFromMinutes({
            symbol: s, cache: this.minutes.get(s) || new Map(), T, turnover24: vol.get(s),
            bid: b.bidPrice, ask: b.askPrice, quoteTime: b.time, serverNow: evalServerNow, btcCache,
          }, this.cfg);
        });
        const res = SCR.screen(cases, this.cfg);
        // ни по одной паре нет годных данных — это сбой источника, а не «ноль совпадений»
        if (res.all.length && res.all.every((r) => SCR.dataFailure(r, r.symbol, {}))) {
          throw new Error('Нет годных свечей или котировок ни по одной паре из ' + res.all.length);
        }
        // пары нет в справочнике, но котировка по ней свежая — справочник неполный, а не снятие с торгов
        const maxAge = SCR.dec(this.cfg.maxQuoteAgeS);
        const unlisted = book.filter((b) => {
          if (!b || !/USDT$/.test(b.symbol) || this.listed.has(b.symbol)) return false;
          const a = SCR.quoteAge(b.time, evalServerNow).ageS;
          return !!a && SCR.cmp(a, maxAge) <= 0;
        }).map((b) => b.symbol).sort();
        const hidden = res.hidden.concat(pre);
        const noData = hidden.filter((r) => r.status === 'gap' || r.status === 'invalid' || r.status === 'no_ticker').length;
        this.trim(T);
        // D2: новизна среза относительно прошлого успешного
        const prevT = this.snapshot ? this.snapshot.T : null;
        const newness = prevT == null ? 'первый' : T > prevT ? 'новый' : T === prevT ? 'тот же блок' : 'старее прошлого';
        const count = (st) => hidden.filter((r) => r.status === st).length;
        this.snapshot = {
          mode: 'live', source: 'Binance USDⓈ-M · бессрочные USDT · TRADING', T, asOf: this.serverNow(), evalAt: evalServerNow,
          checked: syms.length, detailed: cand.length, noData,
          active: res.active, hidden, unlisted, weight: this.weightLastMinute() - w0, requests: this.requests - r0,
          btcOk: !!btcCloses, cfg: this.cfg,
          quality: Object.assign({}, qs, {
            prevT, newness, boundaryOk: SCR.boundary(evalServerNow, this.cfg.blockMin) === T,
            prefiltered: pre.filter((r) => r.prefilter).length, noTicker: count('no_ticker'),
            gap: count('gap'), invalid: count('invalid'), stale: count('stale'),
            sourceErrors: errs.map(([s, e]) => s + ': ' + (e.message || e)),
          }),
        };
        this.lastSuccessAt = this.now();
        this.error = null;
        return this.snapshot;
      } catch (e) {
        this.error = e.message || String(e);
        throw e;
      } finally {
        this.busy = false;
      }
    }

    /** 5-минутные свечи для графика выбранной пары: 36 закрытых блоков до T. Вес 1, кеш по (пара, T). */
    async chart(sym, T) {
      const key = sym + '|' + T;
      if (this.charts.has(key)) return this.charts.get(key);
      const { data } = await this.get('/fapi/v1/klines', { symbol: sym, interval: '5m', endTime: T - 1, limit: 36 }, 1);
      if (!Array.isArray(data)) throw new Error('Неполный ответ klines 5m');
      const now = this.serverNow();
      const rows = data.filter((r) => Number(r[6]) < now && Number(r[0]) < T).map((r) => ({
        t: Number(r[0]), o: Number(r[1]), h: Number(r[2]), l: Number(r[3]), c: Number(r[4]), q: Number(r[7]),
      }));
      this.charts.set(key, rows);
      return rows;
    }
  }

  /**
   * SCR-002 · хранилище журнала первого обнаружения (только в этом браузере).
   * Хранилище — localStorage или любой объект с getItem/setItem/removeItem (для проверок).
   * Перед каждым применением журнал перечитывается: вторая вкладка не затирает записи первой,
   * а снимок не новее уже учтённого отклоняется ядром.
   */
  class JournalStore {
    constructor(storage, key) {
      this.storage = storage || root.localStorage;
      this.key = key || 'scr002.journal';
      this.lastSkip = null;     // { at, why } — почему последний снимок не изменил журнал
      this.lastChanges = null;
      this.error = null;        // ошибка чтения или записи хранилища
      this.readError = null;
    }
    load() {
      // При временной ошибке повторяем чтение. Ошибку записи снимает только успешная запись.
      if (this.readError) this.error = null;
      this.readError = null;
      let raw = null;
      try { raw = this.storage.getItem(this.key); } catch (e) { this.error = this.readError = 'хранилище недоступно: ' + String(e && e.message || e); return SCR.emptyJournal(); }
      if (raw == null) return SCR.emptyJournal();
      const r = SCR.journalRestore(raw);
      if (r.error) this.error = this.readError = r.error;
      return r.journal;
    }
    save(j) {
      if (this.readError) return false;
      try { this.storage.setItem(this.key, JSON.stringify(j)); this.error = null; return true; }
      catch (e) { this.error = 'журнал не сохранён: ' + (e && e.message || e); return false; }
    }
    /** Применить снимок или ошибку загрузчика. Возвращает результат journalApply. */
    apply(snap, opts) {
      const j = this.load();
      if (this.readError) {
        // испорченную запись не перезаписываем молча: журнал не меняется, пока пользователь не решит
        const res = { journal: j, changes: { opened: [], updated: [], closed: [], held: [] }, skipped: this.error };
        this.lastSkip = { at: Date.now(), why: this.error };
        return res;
      }
      const res = SCR.journalApply(j, snap, opts);
      if (res.skipped) this.lastSkip = { at: Date.now(), why: res.skipped };
      else { this.lastSkip = null; this.lastChanges = res.changes; this.save(res.journal); }
      return res;
    }
    clear() { try { this.storage.removeItem(this.key); this.error = null; } catch (e) { this.error = e.message; } }
    exportObject() {
      const journal = this.load();
      if (this.readError) return null;
      return {
        format: SCR.JOURNAL_VERSION, exported: new Date().toISOString(),
        identityRule: 'гипотеза 0.1 с правкой 22.12.2026 (нет данных — не закрытие): см. scr-core.js (journalApply) и отчёт SCR-002',
        timeNote: 'detectedAt, lastSeenAt, closedAt, T — время сервера Binance в мс (UTC); показ на экране — Киев',
        journal,
      };
    }
  }

  /**
   * SCR-004 · хранилище полных срезов в IndexedDB браузера (встроено в браузер, установки не нужны).
   * Одна запись на расчёт или ошибку, ключ — время сервера (мс). Объём ~36 КБ на границу (~14 КБ в gzip),
   * ~10 МБ в сутки при непрерывной работе: localStorage для этого мал, IndexedDB — нет.
   * Выгрузка — NDJSON (по строке на запись), сжатый gzip средствами браузера, если они есть.
   * Отметка «выгружено до ключа» хранится в localStorage: «Скачать новые» не повторяет уже выгруженное.
   */
  class SliceStore {
    constructor(opts) {
      opts = opts || {};
      this.dbName = opts.dbName || 'scr004';
      this.idb = opts.indexedDB || root.indexedDB;
      this.meta = opts.meta || root.localStorage;
      this.metaKey = this.dbName + '.exportedUpTo';
      this.db = null;
      this.error = null;
      this.lastWrite = null;
    }
    open() {
      if (this.db) return Promise.resolve(this.db);
      if (!this.idb) return Promise.reject(new Error('IndexedDB недоступна в этом браузере'));
      return new Promise((res, rej) => {
        const rq = this.idb.open(this.dbName, 1);
        rq.onupgradeneeded = () => { const db = rq.result; if (!db.objectStoreNames.contains('slices')) db.createObjectStore('slices', { keyPath: 'key' }); };
        rq.onsuccess = () => { this.db = rq.result; res(this.db); };
        rq.onerror = () => rej(rq.error || new Error('IndexedDB не открылась'));
        rq.onblocked = () => rej(new Error('IndexedDB занята другой вкладкой'));
      });
    }
    tx(mode, fn) {
      return this.open().then((db) => new Promise((res, rej) => {
        const t = db.transaction('slices', mode);
        const st = t.objectStore('slices');
        let out;
        Promise.resolve(fn(st, (v) => { out = v; })).catch(rej);
        t.oncomplete = () => res(out);
        t.onerror = () => rej(t.error || new Error('ошибка IndexedDB'));
        t.onabort = () => rej(t.error || new Error('запись отменена (возможно, нет места)'));
      }));
    }
    /** Записать (put: повтор того же ключа не создаёт дубль). */
    async put(rec) {
      try {
        await this.tx('readwrite', (st) => { st.put(rec); });
        this.error = null; this.lastWrite = { key: rec.key, kind: rec.kind, T: rec.T };
        return true;
      } catch (e) { this.error = 'срез не записан: ' + (e && e.message || e); return false; }
    }
    /** Все записи с ключом > after (по возрастанию); limit — не больше стольких. */
    getAll(after, limit) {
      return this.tx('readonly', (st, done) => new Promise((res, rej) => {
        const range = Number.isFinite(after) ? IDBKeyRange.lowerBound(after, true) : undefined;
        const rq = limit > 0 ? st.getAll(range, limit) : st.getAll(range);
        rq.onsuccess = () => { done(rq.result || []); res(); };
        rq.onerror = () => rej(rq.error);
      }));
    }
    /** Число записей; after — только с ключом > after. */
    count(after) {
      return this.tx('readonly', (st, done) => new Promise((res, rej) => {
        const rq = Number.isFinite(after) ? st.count(IDBKeyRange.lowerBound(after, true)) : st.count();
        rq.onsuccess = () => { done(rq.result); res(); };
        rq.onerror = () => rej(rq.error);
      }));
    }
    /** Сводка без чтения содержимого: всего, не выгружено, первый невыгруженный и последний ключ. */
    stats() {
      const after = this.exportedUpTo();
      return this.tx('readonly', (st, done) => new Promise((res, rej) => {
        const out = { total: 0, unexported: 0, firstUnexported: null, last: null, exportedUpTo: after };
        const r1 = st.count();
        r1.onerror = () => rej(r1.error);
        r1.onsuccess = () => {
          out.total = r1.result;
          const range = after ? IDBKeyRange.lowerBound(after, true) : undefined;
          const r2 = st.count(range);
          r2.onerror = () => rej(r2.error);
          r2.onsuccess = () => {
            out.unexported = r2.result;
            const r3 = st.openKeyCursor ? st.openKeyCursor(range) : st.openCursor(range);
            r3.onerror = () => rej(r3.error);
            r3.onsuccess = () => {
              if (r3.result) out.firstUnexported = r3.result.key;
              const r4 = st.openKeyCursor ? st.openKeyCursor(null, 'prev') : st.openCursor(null, 'prev');
              r4.onerror = () => rej(r4.error);
              r4.onsuccess = () => { if (r4.result) out.last = r4.result.key; done(out); res(); };
            };
          };
        };
      }));
    }
    exportedUpTo() { const v = Number(this.meta && this.meta.getItem(this.metaKey)); return Number.isFinite(v) && v > 0 ? v : null; }
    markExported(key) { try { this.meta.setItem(this.metaKey, String(key)); } catch (e) { /* не критично */ } }
    /** Текст NDJSON по записям. */
    static ndjson(recs) { return recs.map((r) => JSON.stringify(r)).join('\n') + (recs.length ? '\n' : ''); }
    /** Сжатие gzip средствами браузера; null — если CompressionStream нет. */
    static async gzip(text) {
      if (typeof root.CompressionStream !== 'function') return null;
      const cs = new root.CompressionStream('gzip');
      const blob = new Blob([text]).stream().pipeThrough(cs);
      return new Response(blob).blob();
    }
    async clear() { await this.tx('readwrite', (st) => { st.clear(); }); try { this.meta.removeItem(this.metaKey); } catch (e) { /* */ } }
    async destroy() {
      if (this.db) { this.db.close(); this.db = null; }
      await new Promise((res) => { const rq = this.idb.deleteDatabase(this.dbName); rq.onsuccess = rq.onerror = rq.onblocked = () => res(); });
      try { this.meta.removeItem(this.metaKey); } catch (e) { /* */ }
    }
  }

  /**
   * SCR-004 · автосохранение срезов на диск через локальный сервер (POST /api/slices, Скринер.cmd).
   * Источник правды — IndexedDB; сервер дописывает запись в данные/срезы/live/ и сам убирает повторы ключа.
   * Отметка «отправлено до ключа» (localStorage) двигается только подряд: при сбое досылка начнётся с первой
   * неотправленной записи. Нет сервера (страница открыта не через Скринер.cmd, старый сервер) — данные
   * молча остаются в IndexedDB, на экране «нет связи с сервером».
   */
  class DiskSink {
    constructor(opts) {
      opts = opts || {};
      this.url = opts.url || '/api/slices';
      this.fetch = opts.fetch || (root.fetch ? root.fetch.bind(root) : null);
      this.meta = opts.meta || root.localStorage;
      this.metaKey = (opts.dbName || 'scr004') + '.diskUpTo';
      this.batch = opts.batch || 50;
      this.state = 'unknown';   // unknown | ok | offline
      this.lastSaved = null;    // ключ последней записи, принятой сервером
      this.lastFile = null;
      this.error = null;        // последняя ошибка сервера (запись отклонена или нет связи)
      this.rejected = 0;        // записей, отклонённых сервером как неверные (пропущены, остаются в IndexedDB)
      this.rejectError = null;  // текст последнего отказа сервера по самой записи
      this.sent = 0;            // принято сервером за сеанс страницы (включая повторы)
      this.running = null;
      this.again = false;
    }
    sentUpTo() { const v = Number(this.meta && this.meta.getItem(this.metaKey)); return Number.isFinite(v) && v > 0 ? v : null; }
    markSent(key) { if (!(key <= this.sentUpTo())) { try { this.meta.setItem(this.metaKey, String(key)); } catch (e) { /* не критично */ } } }
    /** Отправить одну запись. 'ok' — принята (или уже была), 'rejected' — сервер отверг саму запись, 'offline' — нет связи. */
    async send(rec) {
      if (!this.fetch) { this.state = 'offline'; this.error = 'нет fetch'; return 'offline'; }
      let resp, body = null;
      try {
        resp = await this.fetch(this.url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(rec), cache: 'no-store' });
        try { body = await resp.json(); } catch (e) { body = null; }
      } catch (e) { this.state = 'offline'; this.error = 'нет связи с сервером'; return 'offline'; }
      if (resp.ok && body && body.ok === true) {
        this.state = 'ok'; this.error = null; this.sent++;
        this.lastSaved = rec.key; this.lastFile = body.file || null;
        return 'ok';
      }
      // 400/413 с ответом сервера — отвергнута сама запись: пропустить, чтобы не застрять навсегда
      if (body && body.ok === false && (resp.status === 400 || resp.status === 413)) {
        this.state = 'ok'; this.rejected++; this.rejectError = 'сервер отклонил запись ' + rec.key + ': ' + body.error;
        return 'rejected';
      }
      // 403/404/405/415/5xx или чужой ответ — сервер не тот (старый Скринер.cmd) или запрет
      this.state = 'offline';
      this.error = body && body.error ? body.error : 'сервер не принимает срезы (ответ ' + resp.status + ')';
      return 'offline';
    }
    /** Дослать из хранилища всё после отметки, по порядку; при сбое связи — остановиться. Возвращает число отправленных. */
    sync(store) {
      if (this.running) { this.again = true; return this.running; }
      this.running = (async () => {
        let n = 0;
        try {
          do {
            this.again = false;
            for (;;) {
              const recs = await store.getAll(this.sentUpTo(), this.batch);
              if (!recs.length) break;
              for (const r of recs) {
                const res = await this.send(r);
                if (res === 'offline') return n;
                this.markSent(r.key);
                if (res === 'ok') n++;
              }
              if (recs.length < this.batch) break;
            }
          } while (this.again);
        } finally { this.running = null; }
        return n;
      })();
      return this.running;
    }
  }

  root.SCRLive = { LiveSource, JournalStore, SliceStore, DiskSink };
})(typeof window !== 'undefined' ? window : globalThis);

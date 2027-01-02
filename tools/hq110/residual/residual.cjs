'use strict';
// HQ110 · остаток раскрытых наблюдений.
// Получает готовую таблицу «вариант × наблюдение» и показывает, чего она не объясняет и не различает.
// Только считает: лучший вариант не выбирает, зачёта не ставит, ученика не подключает, файлов не читает.

const IN = 'hq110.residual.input/1';
const OUT = 'hq110.residual.output/1';
const MISSING = '?'; // ответ не посчитан: ключа нет
const ABSTAIN = '-'; // вариант воздержался: null

class ResidualError extends Error {
  constructor(code, where, text) {
    super(`${where}: ${text}`);
    this.name = 'ResidualError';
    this.code = code;
    this.where = where;
  }
}

const fail = (code, where, text) => { throw new ResidualError(code, where, text); };
const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0); // по кодам символов, от настроек языка не зависит
const isObject = x => x !== null && typeof x === 'object' && !Array.isArray(x);
const isScalar = x => typeof x === 'string' || typeof x === 'boolean' || (typeof x === 'number' && Number.isFinite(x));
// Значение с типом: строка «1» и число 1 — разные ответы. Знаки «?» и «-» с ними не пересекаются.
const token = x => (x === undefined ? MISSING : x === null ? ABSTAIN : (typeof x)[0] + ':' + String(x));
const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const cmpValue = (a, b) => cmp(typeof a, typeof b) || cmp(a, b); // сначала тип, внутри типа числа по величине; null (развилка не указана) отдельно

// ---------- чтение и проверка входа ----------

function read(input, issues) {
  if (!isObject(input)) fail('type', 'input', 'нужен объект');
  if (input.schema !== IN) fail('schema', 'schema', `нужно «${IN}»`);

  const extra = (o, allowed, where) => {
    for (const k of Object.keys(o).sort(cmp)) {
      if (!allowed.includes(k)) issues.push({ code: 'unknownKey', where: `${where}.${k}`, text: 'неизвестный ключ, значение не использовано' });
    }
  };
  const strings = (x, where) => {
    if (x === undefined) return [];
    if (!Array.isArray(x) || x.some(s => typeof s !== 'string' || !s)) fail('type', where, 'нужен список непустых строк');
    return [...new Set(x)].sort(cmp);
  };
  const flag = (x, where) => {
    if (x !== undefined && typeof x !== 'boolean') fail('type', where, 'нужно true или false');
    return x;
  };
  const text = (x, where) => {
    if (x !== undefined && (typeof x !== 'string' || !x)) fail('type', where, 'нужна непустая строка');
    return x;
  };
  const records = (x, where, required) => {
    if (x === undefined) {
      if (required) fail('required', where, 'обязательный список');
      return [];
    }
    if (!Array.isArray(x)) fail('type', where, 'нужен список');
    const seen = new Set();
    x.forEach((r, i) => {
      if (!isObject(r)) fail('type', `${where}[${i}]`, 'нужна запись');
      if (typeof r.id !== 'string' || !r.id) fail('id', `${where}[${i}].id`, 'нужен непустой строковый ID');
      if (seen.has(r.id)) fail('duplicate', `${where}[${i}].id`, `ID «${r.id}» повторяется`);
      seen.add(r.id);
    });
    return x;
  };

  extra(input, ['schema', 'title', 'language', 'factors', 'variants', 'groups', 'observations', 'answers', 'sources', 'dismissed', 'twins', 'options'], 'input');
  text(input.title, 'title');

  const options = input.options === undefined ? {} : input.options;
  if (!isObject(options)) fail('type', 'options', 'нужен объект');
  extra(options, ['minClusters', 'maxPairs'], 'options');
  const minClusters = options.minClusters === undefined ? 2 : options.minClusters;
  const maxPairs = options.maxPairs === undefined ? 500 : options.maxPairs;
  if (!Number.isInteger(minClusters) || minClusters < 1) fail('option', 'options.minClusters', 'нужно целое число от 1');
  if (!Number.isInteger(maxPairs) || maxPairs < 0) fail('option', 'options.maxPairs', 'нужно целое число от 0');

  // источники
  const sourcesGiven = input.sources !== undefined;
  const sources = records(input.sources, 'sources', false).map(s => {
    extra(s, ['id', 'note'], `sources.${s.id}`);
    return s.id;
  }).sort(cmp);
  const sourceSet = new Set(sources);
  const refs = (x, where) => {
    const list = strings(x, where);
    if (sourcesGiven) for (const s of list) if (!sourceSet.has(s)) fail('unknownSource', where, `источник «${s}» не объявлен`);
    return list;
  };

  // язык
  let terms = null;
  let languageId = null;
  if (input.language !== undefined) {
    if (!isObject(input.language)) fail('type', 'language', 'нужен объект');
    extra(input.language, ['id', 'terms'], 'language');
    languageId = text(input.language.id, 'language.id') || null;
    if (input.language.terms !== undefined) terms = new Set(strings(input.language.terms, 'language.terms'));
  }

  // развилки
  const factorsDeclared = input.factors !== undefined;
  const factors = records(input.factors, 'factors', false).map(f => {
    const where = `factors.${f.id}`;
    extra(f, ['id', 'origin', 'fixed', 'values', 'sources', 'note'], where);
    let values = null;
    if (f.values !== undefined) {
      if (!Array.isArray(f.values) || !f.values.every(isScalar)) fail('type', `${where}.values`, 'нужен список строк, чисел или логических значений');
      values = new Set(f.values.map(token));
    }
    return { id: f.id, origin: text(f.origin, `${where}.origin`) || null, fixed: flag(f.fixed, `${where}.fixed`) === true, values, sources: refs(f.sources, `${where}.sources`) };
  }).sort((a, b) => cmp(a.id, b.id));
  const factorById = new Map(factors.map(f => [f.id, f]));

  // варианты
  const variants = records(input.variants, 'variants', true).map(v => {
    const where = `variants.${v.id}`;
    extra(v, ['id', 'factors', 'sources', 'note'], where);
    let map = null;
    if (v.factors !== undefined) {
      if (!isObject(v.factors)) fail('type', `${where}.factors`, 'нужен объект «развилка: значение»');
      map = Object.create(null); // имя развилки может быть любым, в том числе «__proto__»
      for (const k of Object.keys(v.factors)) {
        if (factorsDeclared && !factorById.has(k)) fail('unknownFactor', `${where}.factors.${k}`, 'развилка не объявлена');
        if (!isScalar(v.factors[k])) fail('type', `${where}.factors.${k}`, 'значение развилки — строка, число или логическое');
        map[k] = v.factors[k];
      }
    }
    return { id: v.id, factors: map, sources: refs(v.sources, `${where}.sources`) };
  }).sort((a, b) => cmp(a.id, b.id));
  if (!variants.length) fail('required', 'variants', 'нужен хотя бы один вариант');
  const variantIndex = new Map(variants.map((v, i) => [v.id, i]));

  // группы
  const groups = records(input.groups, 'groups', true).map(g => {
    const where = `groups.${g.id}`;
    extra(g, ['id', 'seen', 'dependsOn', 'note'], where);
    const seen = flag(g.seen, `${where}.seen`);
    return { id: g.id, seen: seen === undefined ? null : seen, dependsOn: strings(g.dependsOn, `${where}.dependsOn`) };
  }).sort((a, b) => cmp(a.id, b.id));
  const groupSet = new Set(groups.map(g => g.id));
  for (const g of groups) for (const d of g.dependsOn) if (!groupSet.has(d)) fail('unknownGroup', `groups.${g.id}.dependsOn`, `группа «${d}» не объявлена`);

  // наблюдения
  const observations = records(input.observations, 'observations', true).map(o => {
    const where = `observations.${o.id}`;
    extra(o, ['id', 'group', 'value', 'sources', 'terms', 'independent', 'observer', 'control', 'situation', 'note'], where);
    if (typeof o.group !== 'string' || !groupSet.has(o.group)) fail('unknownGroup', `${where}.group`, 'группа не объявлена');
    if (o.value !== undefined && !isScalar(o.value)) fail('type', `${where}.value`, 'раскрытое значение — строка, число или логическое; если значения нет, ключ не указывать');
    return {
      id: o.id,
      group: o.group,
      value: o.value,
      sources: refs(o.sources, `${where}.sources`),
      terms: strings(o.terms, `${where}.terms`),
      independent: flag(o.independent, `${where}.independent`) === true,
      observer: text(o.observer, `${where}.observer`) || null,
      control: flag(o.control, `${where}.control`) === true,
      situation: text(o.situation, `${where}.situation`) || null,
    };
  }).sort((a, b) => cmp(a.id, b.id));
  const obsIndex = new Map(observations.map((o, i) => [o.id, i]));

  // ответы: нет ключа — не посчитано, null — воздержался
  if (input.answers === undefined) fail('required', 'answers', 'нужна таблица {вариант: {наблюдение: значение | null}}');
  if (!isObject(input.answers)) fail('type', 'answers', 'нужна таблица {вариант: {наблюдение: значение | null}}');
  const tokens = variants.map(() => observations.map(() => MISSING));
  for (const vid of Object.keys(input.answers)) {
    if (!variantIndex.has(vid)) fail('unknownVariant', `answers.${vid}`, 'вариант не объявлен');
    const row = input.answers[vid];
    if (!isObject(row)) fail('type', `answers.${vid}`, 'нужен объект «наблюдение: значение | null»');
    for (const oid of Object.keys(row)) {
      if (!obsIndex.has(oid)) fail('unknownObservation', `answers.${vid}.${oid}`, 'наблюдение не объявлено');
      if (row[oid] !== null && !isScalar(row[oid])) fail('type', `answers.${vid}.${oid}`, 'ответ — строка, число, логическое или null');
      tokens[variantIndex.get(vid)][obsIndex.get(oid)] = token(row[oid]);
    }
  }

  // отсев источников
  const dismissed = new Map();
  if (input.dismissed !== undefined) {
    if (!sourcesGiven) fail('dismissedWithoutSources', 'dismissed', 'отсев задан без списка sources');
    if (!Array.isArray(input.dismissed)) fail('type', 'dismissed', 'нужен список');
    input.dismissed.forEach((d, i) => {
      if (!isObject(d)) fail('type', `dismissed[${i}]`, 'нужна запись');
      if (typeof d.source !== 'string' || !sourceSet.has(d.source)) fail('unknownSource', `dismissed[${i}].source`, 'источник не объявлен');
      const where = `dismissed.${d.source}`;
      if (dismissed.has(d.source)) fail('duplicate', where, `источник «${d.source}» отсеян дважды`);
      extra(d, ['source', 'reason'], where);
      if (d.reason !== undefined && typeof d.reason !== 'string') fail('type', `${where}.reason`, 'причина — строка');
      dismissed.set(d.source, (d.reason || '').trim());
    });
  }

  // несущественные подмены: наборы наблюдений, где ответ меняться не должен
  const twins = records(input.twins, 'twins', false).map(t => {
    const where = `twins.${t.id}`;
    extra(t, ['id', 'observations', 'note'], where);
    const list = strings(t.observations, `${where}.observations`);
    if (list.length < 2) fail('type', `${where}.observations`, 'нужно не меньше двух разных наблюдений');
    for (const oid of list) {
      if (!obsIndex.has(oid)) fail('unknownObservation', `${where}.observations`, `наблюдение «${oid}» не объявлено`);
      if (observations[obsIndex.get(oid)].control) fail('twinControl', `${where}.observations`, `контрольное наблюдение «${oid}» в набор не входит`);
    }
    return { id: t.id, observations: list.map(oid => obsIndex.get(oid)) };
  }).sort((a, b) => cmp(a.id, b.id));

  return { title: input.title || null, languageId, terms, factorsDeclared, factors, factorById, variants, groups, observations, tokens, sourcesGiven, sources, dismissed, twins, minClusters, maxPairs };
}

// ---------- скопления: зависимые группы сливаются ----------

function clustersOf(groups) {
  const parent = new Map(groups.map(g => [g.id, g.id]));
  const find = x => { let r = x; while (parent.get(r) !== r) r = parent.get(r); return r; };
  for (const g of groups) {
    for (const d of g.dependsOn) {
      const a = find(g.id);
      const b = find(d);
      if (a !== b) parent.set(cmp(a, b) < 0 ? b : a, cmp(a, b) < 0 ? a : b); // корень — наименьший ID
    }
  }
  const members = new Map();
  for (const g of groups) {
    const root = find(g.id);
    if (!members.has(root)) members.set(root, []);
    members.get(root).push(g);
  }
  const of = new Map();
  const list = [...members.keys()].sort(cmp).map(root => {
    const inside = members.get(root);
    for (const g of inside) of.set(g.id, root);
    // свежее только то, что прямо помечено seen:false во всех группах
    const seen = inside.some(g => g.seen === true) ? true : inside.every(g => g.seen === false) ? false : null;
    return { id: root, groups: inside.map(g => g.id), seen, obs: [] };
  });
  return { list, of };
}

// ---------- счёт ----------

function analyze(input) {
  const issues = [];
  const m = read(input, issues);
  const V = m.variants.length;
  const T = m.tokens;
  const O = m.observations;
  const want = O.map(o => (o.value === undefined ? null : token(o.value)));
  const main = [];
  const controls = [];
  O.forEach((o, i) => (o.control ? controls : main).push(i));

  const { list: clusters, of: clusterOf } = clustersOf(m.groups);
  const clusterById = new Map(clusters.map(c => [c.id, c]));
  for (const oi of main) clusterById.get(clusterOf.get(O[oi].group)).obs.push(oi);
  const live = clusters.filter(c => c.obs.length > 0); // скопление только из контрольных наблюдений в основной счёт не входит
  // исходные группы — справочно: зависимые группы остаются одним свидетельством
  const perGroup = m.groups.map(g => ({ id: g.id, cluster: clusterOf.get(g.id), obs: main.filter(oi => O[oi].group === g.id) })).filter(g => g.obs.length > 0);
  const usedGroups = new Set(O.map(o => o.group));
  for (const g of m.groups) if (!usedGroups.has(g.id)) issues.push({ code: 'emptyGroup', where: `groups.${g.id}`, text: 'в группе нет наблюдений' });

  // одно наблюдение глазами всех вариантов
  const info = O.map((o, oi) => {
    let missing = 0;
    let abstained = 0;
    const sizes = new Map();
    for (let vi = 0; vi < V; vi++) {
      const t = T[vi][oi];
      if (t === MISSING) missing++;
      else if (t === ABSTAIN) abstained++;
      else sizes.set(t, (sizes.get(t) || 0) + 1);
    }
    let state = null; // значения нет — объяснение не проверяется
    let kind = null;
    if (want[oi] !== null) {
      const explainers = sizes.get(want[oi]) || 0;
      if (explainers === V) state = 'all';
      else if (explainers > 0) state = 'some';
      else if (missing > 0) state = 'undetermined';
      else {
        state = 'none';
        kind = sizes.size > 0 ? 'contradicted' : 'silent';
      }
    }
    return { missing, abstained, sizes, state, kind };
  });

  const missingMain = main.reduce((n, oi) => n + info[oi].missing, 0);
  if (missingMain) issues.push({ code: 'missingAnswers', where: 'answers', text: `не посчитано ответов: ${missingMain}; выводы по этим местам помечены как неизвестные` });

  const situationKey = oi => (O[oi].situation === null ? 'o:' + O[oi].id : 's:' + O[oi].situation);
  const situations = list => new Set(list.map(situationKey)).size;

  const tally = list => {
    const t = { valued: 0, byAll: 0, bySome: 0, byNone: 0, undetermined: 0 };
    for (const oi of list) {
      const s = info[oi].state;
      if (s === null) continue;
      t.valued++;
      if (s === 'all') t.byAll++;
      else if (s === 'some') t.bySome++;
      else if (s === 'none') t.byNone++;
      else t.undetermined++;
    }
    return t;
  };

  // сколько вариантов пережило раскрытые значения: только числа, состав не выдаётся
  const survive = list => {
    const valued = list.filter(oi => want[oi] !== null);
    let explainAll = 0;
    let neverContradicted = 0;
    let unknown = 0;
    let contradicted = 0;
    for (let vi = 0; vi < V; vi++) {
      let bad = false;
      let miss = false;
      let all = true;
      for (const oi of valued) {
        const t = T[vi][oi];
        if (t === want[oi]) continue;
        all = false;
        if (t === MISSING) miss = true;
        else if (t !== ABSTAIN) { bad = true; break; }
      }
      if (bad) contradicted++;
      else if (miss) unknown++;
      else {
        neverContradicted++;
        if (all) explainAll++;
      }
    }
    // вариантов не меньше одного, а без раскрытых значений опровергнуть некого: тогда noRule всегда false
    return { explainAll, neverContradicted, unknown, contradicted, noRule: contradicted === V };
  };

  // 1. чего варианты не объясняют
  const byNone = main.filter(oi => info[oi].state === 'none');
  const byNoneSet = new Set(byNone);
  const place = oi => ({ id: O[oi].id, group: O[oi].group, cluster: clusterOf.get(O[oi].group) });
  const totals = tally(main);
  const unexplained = {
    total: {
      ...totals,
      noValue: main.length - totals.valued,
      situations: { valued: situations(main.filter(oi => want[oi] !== null)), byNone: situations(byNone) },
    },
    byCluster: live.map(c => ({ cluster: c.id, ...tally(c.obs), variants: survive(c.obs) })),
    byGroup: perGroup.map(g => ({ group: g.id, cluster: g.cluster, ...tally(g.obs), variants: survive(g.obs) })),
    list: byNone.map(oi => ({
      ...place(oi),
      kind: info[oi].kind,
      answered: V - info[oi].abstained,
      abstained: info[oi].abstained,
      distinct: info[oi].sizes.size,
      situation: O[oi].situation,
      sources: O[oi].sources,
    })),
    undetermined: main.filter(oi => info[oi].state === 'undetermined').map(oi => ({ ...place(oi), missing: info[oi].missing })),
    variants: survive(main),
  };

  // 2. различимость
  // hard: оба ответили по-разному. Если жёсткого различия нет: soft — где-то один ответил, другой воздержался;
  // unknown — где-то ответ не посчитан. Мягкое и неизвестное друг друга не заслоняют.
  const relate = (a, b, list) => {
    let soft = false;
    let unknown = false;
    for (const oi of list) {
      const x = T[a][oi];
      const y = T[b][oi];
      if (x === MISSING || y === MISSING) { unknown = true; continue; }
      if (x === y) continue;
      if (x === ABSTAIN || y === ABSTAIN) { soft = true; continue; }
      return { hard: true, soft: false, unknown: false };
    }
    return { hard: false, soft, unknown };
  };
  const across = (a, b) => {
    const r = { hard: [], soft: [], unknown: [], fresh: 0 };
    for (const c of live) {
      const how = relate(a, b, c.obs);
      if (how.hard) {
        r.hard.push(c.id);
        if (c.seen === false) r.fresh++;
        continue;
      }
      if (how.soft) r.soft.push(c.id);
      if (how.unknown) r.unknown.push(c.id);
    }
    return r;
  };
  const classesOf = list => {
    const bySignature = new Map();
    for (let vi = 0; vi < V; vi++) {
      const key = JSON.stringify(list.map(oi => T[vi][oi]));
      if (!bySignature.has(key)) bySignature.set(key, []);
      bySignature.get(key).push(m.variants[vi].id); // варианты уже по порядку ID
    }
    return [...bySignature.values()].sort((a, b) => cmp(a[0], b[0]));
  };

  const spread = list => ({
    observations: list.length,
    informative: list.filter(oi => info[oi].sizes.size >= 2).length,
    softOnly: list.filter(oi => info[oi].sizes.size === 1 && info[oi].abstained > 0).length,
    classes: classesOf(list),
  });

  const classes = classesOf(main);
  const index = new Map(m.variants.map((v, i) => [v.id, i]));
  const byHard = {};
  const byFresh = {};
  const weak = [];
  let pairTotal = 0;
  for (let i = 0; i < classes.length; i++) {
    for (let j = i + 1; j < classes.length; j++) {
      const r = across(index.get(classes[i][0]), index.get(classes[j][0]));
      pairTotal++;
      byHard[r.hard.length] = (byHard[r.hard.length] || 0) + 1;
      byFresh[r.fresh] = (byFresh[r.fresh] || 0) + 1;
      if (r.hard.length < m.minClusters) weak.push({ a: classes[i][0], b: classes[j][0], ...r });
    }
  }
  weak.sort((x, y) => x.hard.length - y.hard.length || cmp(x.a, y.a) || cmp(x.b, y.b));

  const factors = factorsPart();
  const distinguish = {
    complete: missingMain === 0,
    observations: main.map(oi => ({
      ...place(oi),
      distinct: info[oi].sizes.size,
      abstained: info[oi].abstained,
      missing: info[oi].missing,
      split: [...info[oi].sizes.values()].sort((a, b) => b - a),
      informative: info[oi].sizes.size >= 2,
      softOnly: info[oi].sizes.size === 1 && info[oi].abstained > 0,
    })),
    clusters: live.map(c => ({ cluster: c.id, ...spread(c.obs) })),
    groups: perGroup.map(g => ({ group: g.id, cluster: g.cluster, ...spread(g.obs) })),
    classes,
    pairs: { classes: classes.length, total: pairTotal, min: m.minClusters, byHard, byFresh, weak: weak.slice(0, m.maxPairs), weakTotal: weak.length, truncated: weak.length > m.maxPairs },
    factors: factors.list,
  };

  // развилки: пары вариантов, отличающихся ровно одной развилкой
  function factorsPart() {
    const withMap = [];
    const without = [];
    m.variants.forEach((v, vi) => (v.factors ? withMap : without).push(vi));
    if (!withMap.length) return { list: [], gaps: [] };
    if (without.length) issues.push({ code: 'mixedFactors', where: 'variants', text: 'у части вариантов развилки не заданы, в счёт развилок они не входят', ids: without.map(vi => m.variants[vi].id) });
    const ids = m.factorsDeclared ? m.factors.map(f => f.id) : [...new Set(withMap.flatMap(vi => Object.keys(m.variants[vi].factors)))].sort(cmp);
    const at = (vi, f) => token(has(m.variants[vi].factors, f) ? m.variants[vi].factors[f] : undefined);
    const raw = (vi, f) => (has(m.variants[vi].factors, f) ? m.variants[vi].factors[f] : null);

    const full = new Map();
    for (const vi of withMap) {
      const key = JSON.stringify(ids.map(f => at(vi, f)));
      if (!full.has(key)) full.set(key, []);
      full.get(key).push(m.variants[vi].id);
    }
    for (const same of full.values()) if (same.length > 1) issues.push({ code: 'sameFactors', where: 'variants', text: 'у вариантов одинаковые значения всех развилок', ids: same });

    const list = [];
    const gaps = [];
    for (const f of ids) {
      const decl = m.factorById.get(f) || { origin: null, fixed: false, values: null };
      const others = ids.filter(x => x !== f);
      const buckets = new Map();
      const values = new Map();
      for (const vi of withMap) {
        const key = JSON.stringify(others.map(x => at(vi, x)));
        if (!buckets.has(key)) buckets.set(key, []);
        buckets.get(key).push(vi);
        values.set(at(vi, f), raw(vi, f));
        if (decl.values && at(vi, f) !== MISSING && !decl.values.has(at(vi, f))) {
          issues.push({ code: 'undeclaredValue', where: `variants.${m.variants[vi].id}.factors.${f}`, text: 'значение не входит в объявленные для развилки' });
        }
      }
      const rec = { pairs: 0, never: 0, soft: 0, unknown: 0, contexts: 0, contextsHard: 0 };
      const perCluster = new Map();
      const perValues = new Map();
      for (const key of [...buckets.keys()].sort(cmp)) {
        const inside = buckets.get(key);
        let any = false;
        let anyHard = false;
        for (let i = 0; i < inside.length; i++) {
          for (let j = i + 1; j < inside.length; j++) {
            const ta = at(inside[i], f);
            const tb = at(inside[j], f);
            if (ta === tb) continue;
            any = true;
            const r = across(inside[i], inside[j]);
            rec.pairs++;
            const [lo, hi] = cmpValue(values.get(ta), values.get(tb)) < 0 ? [ta, tb] : [tb, ta];
            const vk = JSON.stringify([lo, hi]);
            if (!perValues.has(vk)) perValues.set(vk, { a: values.get(lo), b: values.get(hi), pairs: 0, never: 0, clusters: new Set() });
            const pv = perValues.get(vk);
            pv.pairs++;
            if (r.hard.length) {
              anyHard = true;
              for (const c of r.hard) {
                perCluster.set(c, (perCluster.get(c) || 0) + 1);
                pv.clusters.add(c);
              }
            } else {
              rec.never++;
              pv.never++;
              if (r.soft.length) rec.soft++;
              if (r.unknown.length) rec.unknown++;
            }
          }
        }
        if (any) rec.contexts++;
        if (anyHard) rec.contextsHard++;
      }
      const where = [...perCluster.keys()].sort(cmp).map(c => ({ cluster: c, pairs: perCluster.get(c), seen: clusterById.get(c).seen }));
      const fresh = where.filter(c => c.seen === false).length;
      const used = [...values.values()].sort(cmpValue);
      const item = {
        id: f,
        origin: decl.origin,
        fixed: decl.fixed,
        values: used,
        ...rec,
        depends: rec.contextsHard > 0 && rec.contextsHard < rec.contexts, // различие видно не при всех значениях остальных развилок
        clusters: where,
        fresh,
        byValues: [...perValues.values()].sort((x, y) => cmpValue(x.a, y.a) || cmpValue(x.b, y.b)).map(pv => ({ a: pv.a, b: pv.b, pairs: pv.pairs, never: pv.never, clusters: [...pv.clusters].sort(cmp) })),
      };
      list.push(item);

      if (decl.fixed && used.length > 1) {
        issues.push({ code: 'fixedVaried', where: `factors.${f}`, text: 'развилка объявлена закреплённой, но варианты дают ей разные значения' });
        gaps.push({ id: 'X:' + f, kind: 'fixed', address: { factor: f }, unknown: 'закреплённая развилка варьируется: такой перебор не разрешён', related: { values: used } });
      }
      if (used.length > 1 && rec.pairs === 0) {
        issues.push({ code: 'noNeighbours', where: `factors.${f}`, text: 'нет пары вариантов, отличающихся только этой развилкой: её вклад по одному фактору не виден' });
      } else if (rec.pairs > 0 && where.length === 0) {
        const why = (rec.soft ? ' Есть различия «ответил — воздержался».' : '') + (rec.unknown ? ' Часть ответов не посчитана.' : '');
        gaps.push({ id: 'F:' + f, kind: 'factor', address: { factor: f }, unknown: 'раскрытые наблюдения не различают значения развилки ни в одном скоплении.' + why, related: { values: used } });
      } else if (rec.pairs > 0 && where.length < m.minClusters) {
        gaps.push({ id: 'F:' + f, kind: 'factor-weak', address: { factor: f, clusters: where.map(c => c.cluster) }, unknown: `скоплений, где значения развилки различаются: ${where.length} при нужных ${m.minClusters}` + (fresh ? '.' : '; свежих среди них нет.'), related: { values: used } });
      } else if (rec.pairs > 0 && fresh === 0) {
        gaps.push({ id: 'F:' + f, kind: 'factor-seen', address: { factor: f, clusters: where.map(c => c.cluster) }, unknown: 'значения развилки различаются только в скоплениях, уже известных при составлении вариантов: различие может быть завышено.', related: { values: used } });
      }
    }
    return { list, gaps };
  }

  // 3. источники
  const seenBy = new Map(); // источник → наблюдения основного счёта
  for (const oi of main) {
    for (const s of O[oi].sources) {
      if (!seenBy.has(s)) seenBy.set(s, []);
      seenBy.get(s).push(oi);
    }
  }
  const sources = (() => {
    const lang = new Set(); // источники, на которые ссылается язык: варианты и развилки
    for (const v of m.variants) v.sources.forEach(s => lang.add(s));
    for (const f of m.factors) f.sources.forEach(s => lang.add(s));
    const unsourced = {
      variants: m.variants.filter(v => !v.sources.length).map(v => v.id),
      factors: m.factors.filter(f => !f.sources.length).map(f => f.id),
      observations: main.filter(oi => !O[oi].sources.length).map(oi => O[oi].id),
    };
    if (!m.sourcesGiven) {
      issues.push({ code: 'noSources', where: 'sources', text: 'список источников не задан: неиспользованный источник найти нельзя' });
      return { given: false, unsourced };
    }
    for (const s of m.sources) {
      if (m.dismissed.has(s) && (lang.has(s) || seenBy.has(s))) issues.push({ code: 'dismissedUsed', where: `dismissed.${s}`, text: 'источник отсеян и одновременно использован' });
    }
    if (!lang.size) issues.push({ code: 'noLanguageSources', where: 'variants', text: 'ни у одного варианта и ни у одной развилки нет источников: связь «источник — правило» проверить нельзя' });
    return {
      given: true,
      total: m.sources.length,
      unused: m.sources.filter(s => !lang.has(s) && !seenBy.has(s) && !m.dismissed.has(s)),
      dismissed: m.sources.filter(s => m.dismissed.get(s)).map(s => ({ source: s, reason: m.dismissed.get(s) })),
      noReason: m.sources.filter(s => m.dismissed.has(s) && !m.dismissed.get(s)),
      linked: lang.size > 0,
      observedOnly: m.sources.filter(s => seenBy.has(s) && !lang.has(s)),
      languageOnly: m.sources.filter(s => lang.has(s) && !seenBy.has(s)),
      onlyUnexplained: m.sources.filter(s => {
        const valued = (seenBy.get(s) || []).filter(oi => want[oi] !== null);
        return valued.length > 0 && valued.every(oi => byNoneSet.has(oi));
      }),
      unsourced,
    };
  })();

  // 4. независимое наблюдение вне языка
  const outside = (() => {
    const independent = main.filter(oi => O[oi].independent);
    if (!independent.length) issues.push({ code: 'noIndependent', where: 'observations', text: 'независимых наблюдений нет: пустой список «вне языка» ничего не значит' });
    const list = [];
    let inside = 0;
    let uncomputed = 0;
    let unvalued = 0;
    for (const oi of independent) {
      const o = O[oi];
      const x = info[oi];
      const foreign = m.terms ? o.terms.filter(t => !m.terms.has(t)) : [];
      const reasons = foreign.length ? ['terms'] : [];
      let rest = null;
      if (x.sizes.size === 0) { // ни одного содержательного ответа
        if (x.missing === 0) reasons.push('silent');
        else rest = 'uncomputed';
      } else if (x.state === 'none') reasons.push('contradicted');
      else if (x.state === 'undetermined') rest = 'uncomputed';
      else if (x.state === null) rest = 'unvalued';
      if (reasons.length) list.push({ ...place(oi), observer: o.observer, reasons, terms: foreign, sources: o.sources });
      else if (rest === 'uncomputed') uncomputed++;
      else if (rest === 'unvalued') unvalued++;
      else inside++;
    }
    const foreignTerms = new Map();
    if (m.terms) {
      for (const oi of main) {
        for (const t of O[oi].terms) {
          if (m.terms.has(t)) continue;
          if (!foreignTerms.has(t)) foreignTerms.set(t, []);
          foreignTerms.get(t).push(O[oi].id);
        }
      }
    }
    return {
      vocabulary: m.terms !== null,
      independent: independent.length,
      inside,
      uncomputed,
      unvalued,
      list,
      terms: [...foreignTerms.keys()].sort(cmp).map(t => ({ term: t, observations: foreignTerms.get(t) })),
    };
  })();

  // 5. несущественная подмена: ответ варианта внутри набора меняться не должен
  const twins = m.twins.map(t => {
    const hard = [];
    const soft = [];
    let stable = 0;
    let unknown = 0;
    for (let vi = 0; vi < V; vi++) {
      const seen = new Set(t.observations.map(oi => T[vi][oi]));
      const answers = [...seen].filter(x => x !== MISSING && x !== ABSTAIN).length;
      if (answers >= 2) hard.push(m.variants[vi].id);
      else if (answers === 1 && seen.has(ABSTAIN)) soft.push(m.variants[vi].id);
      else if (seen.has(MISSING)) unknown++;
      else stable++;
    }
    const values = new Set(t.observations.filter(oi => want[oi] !== null).map(oi => want[oi]));
    return { id: t.id, observations: t.observations.map(oi => O[oi].id), stable, hard, soft, unknown, valueDiffers: values.size > 1 };
  });

  // контроль: выдуманные наблюдения, которых язык объяснять не должен
  const controlTally = tally(controls);
  const control = {
    total: controls.length,
    valued: controlTally.valued,
    bySome: controlTally.byAll + controlTally.bySome,
    byNone: controlTally.byNone,
    undetermined: controlTally.undetermined,
    explained: controls.filter(oi => info[oi].state === 'all' || info[oi].state === 'some').map(oi => O[oi].id),
  };

  // единый список пробелов с постоянными ID
  const gaps = [];
  if (unexplained.variants.noRule) {
    gaps.push({ id: 'N', kind: 'no-rule', address: {}, unknown: 'каждый вариант расходится хотя бы с одним раскрытым значением: все раскрытые наблюдения вместе не объясняет ни одно правило.', related: {} });
  }
  for (const c of unexplained.byCluster) {
    if (c.variants.noRule) gaps.push({ id: 'N:' + c.cluster, kind: 'no-rule-cluster', address: { cluster: c.cluster }, unknown: 'внутри скопления каждый вариант расходится хотя бы с одним раскрытым значением.', related: {} });
  }
  for (const r of unexplained.list) {
    gaps.push({
      id: 'R:' + r.id,
      kind: 'unexplained',
      address: { observation: r.id, group: r.group, cluster: r.cluster, sources: r.sources },
      unknown: r.kind === 'silent' ? 'раскрытое значение есть, но ни один вариант не отвечает.' : 'ни один вариант не даёт раскрытого значения: все ответившие отвечают иначе.',
      related: {},
    });
  }
  for (const r of unexplained.undetermined) {
    gaps.push({ id: 'U:' + r.id, kind: 'undetermined', address: { observation: r.id, group: r.group, cluster: r.cluster }, unknown: `посчитаны не все ответы (нет ${r.missing} из ${V}), вывод невозможен.`, related: {} });
  }
  for (const c of classes) {
    if (c.length > 1) gaps.push({ id: 'D:' + c[0], kind: 'indistinct', address: { variants: c }, unknown: 'раскрытые наблюдения не отличают эти варианты друг от друга' + (missingMain ? ' (часть ответов не посчитана).' : '.'), related: {} });
  }
  gaps.push(...factors.gaps);
  if (sources.given) {
    for (const s of sources.unused) gaps.push({ id: 'S:' + s, kind: 'source', address: { source: s }, unknown: 'источник не использован ни вариантом, ни наблюдением и не отсеян.', related: {} });
    for (const s of sources.noReason) gaps.push({ id: 'S:' + s, kind: 'source-no-reason', address: { source: s }, unknown: 'источник отсеян без причины.', related: {} });
    if (sources.linked) {
      for (const s of sources.observedOnly) {
        if (m.dismissed.has(s)) continue; // отсеянный и использованный уже в замечаниях
        gaps.push({ id: 'S:' + s, kind: 'source-no-rule', address: { source: s }, unknown: 'на источник ссылаются только наблюдения: связанного с ним варианта или развилки нет.', related: { observations: seenBy.get(s).map(oi => O[oi].id) } });
      }
    }
  }
  for (const r of outside.list) {
    gaps.push({ id: 'O:' + r.id, kind: 'outside', address: { observation: r.id, group: r.group, cluster: r.cluster, sources: r.sources }, unknown: 'независимое наблюдение вне языка: ' + r.reasons.join(', ') + '.', related: { terms: r.terms } });
  }
  for (const t of outside.terms) {
    gaps.push({ id: 'T:' + t.term, kind: 'term', address: { term: t.term }, unknown: 'слова нет в словаре языка.', related: { observations: t.observations } });
  }
  for (const t of twins) {
    if (!t.hard.length && !t.soft.length && !t.valueDiffers) continue;
    const parts = [];
    if (t.valueDiffers) parts.push('раскрытые значения внутри набора разные: подмена не нейтральна либо вход неверен');
    if (t.hard.length) parts.push(`ответ меняют вариантов: ${t.hard.length}`);
    if (t.soft.length) parts.push(`то отвечают, то воздерживаются вариантов: ${t.soft.length}`);
    gaps.push({ id: 'M:' + t.id, kind: 'twin', address: { twin: t.id, observations: t.observations }, unknown: parts.join('; ') + '.', related: { variants: [...t.hard, ...t.soft].sort(cmp) } });
  }
  gaps.sort((a, b) => cmp(a.id, b.id));
  issues.sort((a, b) => cmp(a.code, b.code) || cmp(a.where, b.where));

  return {
    schema: OUT,
    title: m.title,
    language: m.languageId,
    counts: {
      variants: V,
      observations: main.length,
      valued: totals.valued,
      situations: situations(main),
      independent: outside.independent,
      controls: controls.length,
      groups: m.groups.length,
      clusters: live.length,
      factors: factors.list.length,
      sources: m.sourcesGiven ? m.sources.length : null,
      twins: twins.length,
      missingAnswers: missingMain,
      gaps: gaps.length,
      issues: issues.length,
    },
    clusters: clusters.map(c => ({ id: c.id, groups: c.groups, seen: c.seen, observations: c.obs.length, controls: controls.filter(oi => clusterOf.get(O[oi].group) === c.id).length })),
    unexplained,
    distinguish,
    sources,
    outside,
    twins,
    controls: control,
    gaps,
    issues,
  };
}

// короткая сводка словами; решений в ней нет
function summarize(r) {
  const u = r.unexplained;
  const p = r.distinguish.pairs;
  const factors = kind => { const ids = r.gaps.filter(g => g.kind === kind).map(g => g.address.factor); return ids.length ? ids.join(', ') : 'нет'; };
  const lines = [
    `вариантов ${r.counts.variants}, наблюдений ${r.counts.observations} (с раскрытым значением ${r.counts.valued}, ситуаций ${r.counts.situations}), скоплений ${r.counts.clusters}`,
    `не объясняет ни один вариант: ${u.total.byNone}; вывод невозможен: ${u.total.undetermined}; ни одно правило: ${u.variants.noRule ? 'да' : 'нет'}`,
    `классов вариантов с одинаковыми ответами: ${p.classes} из ${r.counts.variants}; пар классов, различимых меньше чем в ${p.min} скоплениях: ${p.weakTotal} из ${p.total}; скоплений, где все варианты отвечают одинаково: ${r.distinguish.clusters.filter(c => c.classes.length === 1).length} из ${r.counts.clusters}`,
    `развилки: не различаются нигде — ${factors('factor')}; меньше чем в ${p.min} скоплениях — ${factors('factor-weak')}; только в известных — ${factors('factor-seen')}; закреплённые, но варьируются — ${factors('fixed')}`,
    r.sources.given ? `источники: не использовано ${r.sources.unused.length}, отсеяно без причины ${r.sources.noReason.length}, без связанного правила ${r.sources.observedOnly.length}` : 'источники: список не задан',
    `вне языка: ${r.outside.list.length} из ${r.outside.independent} независимых`,
    `подмены с изменением ответа: ${r.twins.filter(t => t.hard.length || t.soft.length || t.valueDiffers).length} из ${r.twins.length}`,
    `контроль: объяснено хотя бы одним вариантом ${r.controls.bySome} из ${r.controls.valued}`,
    `пробелов ${r.counts.gaps}, замечаний ко входу ${r.counts.issues}`,
  ];
  return lines.join('\n') + '\n';
}

module.exports = { analyze, summarize, ResidualError, SCHEMA: { input: IN, output: OUT } };

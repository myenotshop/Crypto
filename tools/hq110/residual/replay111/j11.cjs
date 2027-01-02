'use strict';
// HQ111-JOINT · последний повтор сохранённого теста на тех же 93 312 таблицах. D = d2e7f215, E = 5754202f, F = 2d45e56e.
// Выборка и определения счётчиков те же, что в j7.cjs и j10b.cjs; группа согласных целей задаётся по E, чтобы не менять её состав.
const path = require('path'), [dirD, dirE, dirF] = process.argv.slice(2).map(p => path.resolve(p));
const load = root => require(path.join(root, 'tools/hq110/joint/bridge.cjs')).inspect;
const D = load(dirD), E = load(dirE), F = load(dirF);
const { analyze, SCHEMA } = require(path.join(dirF, 'tools/hq110/residual/residual.cjs'));
const I = [0, 1, 2], L = ['x', 'y'], P = [[1, 1], [1, 2], [2, 1]], V = [undefined, 'А', 'Б'];
const fresh = r => Number(Object.keys(r.distinguish.pairs.byFresh)[0]), v = r => r.unexplained.variants;
const g = { группаСогласныхЦелей: 0, Fблок: 0, Fудерживает: 0, объясняющихВсёБольшеОбоих: 0, пропалоНиОдноПравилоОбоих: 0 };
const c0 = { всего: 0, отчётов: 0, опорБольшеЧемНапрямую: 0, спорПотерян: 0, разногласиеПотеряно: 0, лишнееНиОдноПравило: 0, блокБезПричины: 0,
  FопорБольшеЧемD: 0, FопорБольшеЧемE: 0, FопорМеньшеЧемE: 0, EотчётFблок: 0, EблокFотчёт: 0, порядокПроверен: 0, порядокРазошёлся: 0,
  объясняющихВсёБольшеОбоихВезде: 0, пропалоНиОдноПравилоВезде: 0, удержано: 0 };
const view = z => JSON.stringify([z.links.map(l => [l.a, l.b, l.reason].join()).sort(), z.unverified, z.claimedFreshGroups, z.controlContacts, z.unresolved, z.keySplits, z.withheldTargets, z.conflicts,
  z.report && [z.report.distinguish.pairs.byFresh, z.report.gaps.map(q => q.id).sort(), v(z.report)], z.inputDiagnostics.gaps.map(q => q.id).sort()]);
let n = 0;
for (let lab = 0; lab < 8; lab++) for (let pos = 0; pos < 27; pos++) for (let sn = 0; sn < 8; sn++) for (let val = 0; val < 27; val++) for (let dv = 0; dv < 2; dv++) {
  const labels = I.map(i => L[(lab >> i) & 1]), addr = I.map(i => P[Math.floor(pos / 3 ** i) % 3]), seen = I.map(i => !!((sn >> i) & 1));
  const vals = I.map(i => V[Math.floor(val / 3 ** i) % 3]);
  const c = { schema: SCHEMA.input, variants: [{ id: 'в1' }, { id: 'в2' }],
    groups: I.map(i => ({ id: 'г' + i, seen: seen[i] })),
    observations: I.map(i => ({ id: 'н' + i, group: 'г' + i, situation: labels[i], ...(vals[i] === undefined ? {} : { value: vals[i] }) })),
    answers: { в1: { н0: 'А', н1: dv ? 'В' : 'А', н2: 'А' }, в2: { н0: 'Б', н1: 'Б', н2: 'Б' } } };
  const book = I.map(i => ({ id: 'н' + i, origin: 'a'.repeat(64), offset: addr[i][0], question: addr[i][1] }));
  const raw = analyze(c), d = D(c, undefined, book), e = E(c, undefined, book), f = F(c, undefined, book);
  c0.всего++;
  if (e.report && !f.report) c0.EотчётFблок++; if (!e.report && f.report) c0.EблокFотчёт++;
  const rawDispute = raw.gaps.some(q => q.kind === 'conflict');
  const inG = e.report !== null && e.withheldTargets.length > 0 && !rawDispute;
  if (inG) { g.группаСогласныхЦелей++;
    if (f.report === null) g.Fблок++;
    else { if (f.withheldTargets.length) g.Fудерживает++;
      if (v(f.report).explainAll > Math.max(v(raw).explainAll, v(d.report).explainAll)) g.объясняющихВсёБольшеОбоих++;
      if (v(raw).noRule && v(d.report).noRule && !v(f.report).noRule) g.пропалоНиОдноПравилоОбоих++; } }
  if (f.report === null) { if (!f.conflicts.length && !f.unresolved.length) c0.блокБезПричины++; continue; }
  c0.отчётов++; if (f.withheldTargets.length) c0.удержано++;
  const named = f.keySplits.map(q => q.label), withheld = new Set(f.withheldTargets);
  if (fresh(f.report) > fresh(raw)) c0.опорБольшеЧемНапрямую++;
  if (d.report && fresh(f.report) > fresh(d.report)) c0.FопорБольшеЧемD++;
  if (e.report) { if (fresh(f.report) > fresh(e.report)) c0.FопорБольшеЧемE++; if (fresh(f.report) < fresh(e.report)) c0.FопорМеньшеЧемE++; }
  for (const q of raw.gaps.filter(q => q.kind === 'conflict')) { const ids = q.address.observations;
    if (!f.report.gaps.some(x => x.kind === 'conflict' && x.address.observations.some(id => ids.includes(id))) && !ids.every(id => withheld.has(id))) c0.спорПотерян++; }
  for (const q of raw.gaps.filter(q => q.kind === 'unstable')) { const ids = q.address.observations;
    if (!f.report.gaps.some(x => x.kind === 'unstable' && x.address.observations.some(id => ids.includes(id))) && !named.includes(q.address.situation)) c0.разногласиеПотеряно++; }
  if (!raw.gaps.some(q => q.kind === 'no-rule') && f.report.gaps.some(q => q.kind === 'no-rule')) c0.лишнееНиОдноПравило++;
  const quiet = !f.report.gaps.some(q => q.kind === 'conflict' || q.kind === 'unstable');
  if (quiet && v(f.report).explainAll > Math.max(v(raw).explainAll, v(d.report).explainAll)) c0.объясняющихВсёБольшеОбоихВезде++;
  if (quiet && v(raw).noRule && v(d.report).noRule && !v(f.report).noRule) c0.пропалоНиОдноПравилоВезде++;
  if (n++ % 37 === 0) { c0.порядокПроверен++;
    const r = structuredClone(c); r.observations.reverse(); r.groups.reverse();
    if (view(F(r, undefined, book.slice().reverse())) !== view(f)) c0.порядокРазошёлся++; }
}
console.log('группа', JSON.stringify(g)); console.log('контроль', JSON.stringify(c0));
// минимальный пример А, А, Б
const H = x => x.repeat(64);
const t = { schema: SCHEMA.input, variants: [{ id: 'в1' }, { id: 'в2' }], groups: ['г1', 'г2', 'г3'].map(id => ({ id, seen: false })),
  observations: [{ id: 'н1', group: 'г1', situation: 'k', value: 'А' }, { id: 'н2', group: 'г2', situation: 'k', value: 'А' }, { id: 'н3', group: 'г3', situation: 'm', value: 'Б' }],
  answers: { в1: { н1: 'А', н2: 'А', н3: 'А' }, в2: { н1: 'Б', н2: 'Б', н3: 'Б' } } };
const bk = [{ id: 'н1', origin: H('a'), offset: 5, question: 1 }, { id: 'н2', origin: H('a'), offset: 5, question: 2 }, { id: 'н3', origin: H('b'), offset: 1, question: 1 }];
for (const [name, fn] of [['E', E], ['F', F]]) { const z = fn(t, undefined, bk);
  console.log('пример', name, JSON.stringify({ keySplits: z.keySplits.map(q => q.label), withheld: z.withheldTargets, варианты: v(z.report), пробелы: z.report.gaps.map(q => q.id), byFresh: z.report.distinguish.pairs.byFresh, подтверждено: z.report.repeats.fresh.confirmed })); }
console.log('пример напрямую', JSON.stringify(v(analyze(t))));

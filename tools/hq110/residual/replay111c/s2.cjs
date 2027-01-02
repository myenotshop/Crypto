'use strict';
// HQ111-JOINT · b96f7842 против c31e0fd2 · второй и последний запуск серии: те же пары при полной описи,
// уточнённые счётчики, дополнение с третьим обычным наблюдением, неизменные свойства. Только выдуманные таблицы.
const path = require('path');
const [dirG, dirH] = process.argv.slice(2).map(p => path.resolve(p));
const inspectOf = d => require(path.join(d, 'tools/hq110/joint/bridge.cjs')).inspect;
const VERS = [['c31e0fd2', inspectOf(dirG)], ['b96f7842', inspectOf(dirH)]];
const { SCHEMA } = require(path.join(dirH, 'tools/hq110/residual/residual.cjs'));
const H = x => x.repeat(64), J = JSON.stringify;
function build(groups, list) {
  const observations = [], inventory = [], answers = { в1: {}, в2: {} };
  for (const [id, group, key, value, inv, control] of list) {
    const o = { id, group }; if (key != null) o.situation = key; if (value != null) o.value = value; if (control) o.control = true;
    observations.push(o); answers.в1[id] = 'А'; answers.в2[id] = 'Б';
    if (inv) inventory.push({ id, origin: H(inv[0]), offset: inv[1], question: inv[2] });
  }
  return { table: { schema: SCHEMA.input, variants: [{ id: 'в1' }, { id: 'в2' }], groups: groups.map(g => typeof g === 'string' ? { id: g, seen: false } : g), observations, answers }, inventory };
}
function sum(z, t) {
  const ctl = new Set(t.observations.filter(o => o.control === true).map(o => o.id));
  const o = { блок: z.report === null, связи: z.links.map(l => l.a + '+' + l.b + ' ' + l.reason).sort(), контакт: z.controlContacts.length > 0, безОписи: z.unverified.length > 0, спорКлюча: z.keySplits.length > 0,
    удержаноОбычных: z.withheldTargets.filter(id => !ctl.has(id)), утечка: z.conflicts.some(c => c.leakage), неразрешено: z.unresolved.length > 0, служебное: z.execution === false && z.accepted === false };
  if (z.report) { const r = z.report, cl = new Map(); for (const c of r.clusters) for (const g of c.groups) cl.set(g, c.id);
    const part = new Map(); for (const ob of t.observations) if (ob.control !== true) { const c = cl.get(ob.group) ?? '?'; if (!part.has(c)) part.set(c, []); part.get(c).push(ob.id); }
    o.вывод = r.unexplained.variants; o.N = r.gaps.some(g => g.kind === 'no-rule');
    o.скопления = [...part.values()].map(a => a.sort().join('+')).sort();
    o.Nгр = r.gaps.filter(g => g.kind === 'no-rule-cluster').map(g => (part.get(g.address.cluster) || ['?']).slice().sort().join('+')).sort();
    o.опор = Number(Object.keys(r.distinguish.pairs.byFresh)[0] ?? 0);
    o.C = r.gaps.filter(g => g.kind === 'conflict').length; o.A = r.gaps.filter(g => g.kind === 'unstable').length; }
  return o;
}
const run = (fn, b) => sum(fn(b.table, undefined, b.inventory), b.table);
const bump = (o, k) => { o[k] = (o[k] || 0) + 1; };
function compare(c, r0, r1) {
  c.пар++;
  if (r0.блок) { c.основаБлок++; return; }
  if (r1.блок) { c.блокИзЗаК++; bump(c.блокПричина, r1.утечка ? 'утечка' : r1.неразрешено ? 'ключ без описи' : 'другое'); return; }
  c.отчётов++;
  const newLinks = r1.связи.filter(l => !r0.связи.includes(l)), reasons = [...new Set(newLinks.map(l => l.split(' ')[1]))].sort().join('+') || 'без связи';
  if (J([r0.вывод, r0.N]) !== J([r1.вывод, r1.N])) c.общийВыводИзменился++;
  if (r1.вывод.explainAll > r0.вывод.explainAll) c.объясняющихВсёБольше++; if (r1.вывод.explainAll < r0.вывод.explainAll) c.объясняющихВсёМеньше++;
  if (r1.N && !r0.N) c.NПоявилось++; if (!r1.N && r0.N) c.NИсчезло++;
  if (J(r0.скопления) !== J(r1.скопления)) { c.скопленияСлились++; bump(c.слияниеЧерез, reasons); }
  if (r1.Nгр.length > r0.Nгр.length) { c.NгрПоявилось++; bump(c.NгрЧерез, reasons); }
  if (J(r0.Nгр) !== J(r1.Nгр) && r1.Nгр.length <= r0.Nгр.length) c.NгрИначе++;
  if (r1.опор < r0.опор) { c.опорМеньше++; bump(c.опорМеньшеПричина, [r1.контакт && 'контакт', r1.спорКлюча && 'спор ключа', r1.безОписи && 'без описи'].filter(Boolean).join('+') || 'не названа'); }
  if (r1.опор > r0.опор) c.опорБольше++;
  if (J(r1.удержаноОбычных) !== J(r0.удержаноОбычных)) c.удержаноОбычныхИзменилось++;
  if (r1.C < r0.C) c.спорCПропал++; if (r1.C > r0.C) c.спорCПоявился++; if (r1.A !== r0.A) c.AИзменилось++;
}
const blank = () => ({ пар: 0, основаБлок: 0, блокИзЗаК: 0, блокПричина: {}, отчётов: 0, общийВыводИзменился: 0, объясняющихВсёБольше: 0, объясняющихВсёМеньше: 0, NПоявилось: 0, NИсчезло: 0,
  скопленияСлились: 0, слияниеЧерез: {}, NгрПоявилось: 0, NгрЧерез: {}, NгрИначе: 0, опорМеньше: 0, опорМеньшеПричина: {}, опорБольше: 0, удержаноОбычныхИзменилось: 0, спорCПропал: 0, спорCПоявился: 0, AИзменилось: 0 });
const V3 = [null, 'А', 'Б'];
function two(key2, title) {
  const out = VERS.map(blank), K5 = { вызовов: 0, входИзменён: 0, служебноеНеЛожь: 0, переименованиеИПорядок: 0 };
  for (const place2 of [['b', 1, 1], ['a', 1, 2]]) for (const v1 of V3) for (const v2 of V3) for (const s1 of [false, true]) for (const s2 of [false, true])
  for (const kg of ['г3', 'г2']) for (const kinv of [['c', 1, 1], ['a', 1, 3], ['a', 1, 1]]) for (const kkey of ['d', 'p', null]) for (const kval of [null, 'А', 'В']) {
    const base = [['н1', 'г1', 'p', v1, ['a', 1, 1]], ['н2', 'г2', key2, v2, place2]], G0 = [{ id: 'г1', seen: s1 }, { id: 'г2', seen: s2 }], G1 = kg === 'г3' ? [...G0, { id: 'г3', seen: false }] : G0;
    const b0 = build(G0, base), b1 = build(G1, [...base, ['к', kg, kkey, kval, kinv, true]]);
    VERS.forEach(([, fn], i) => compare(out[i], run(fn, b0), run(fn, b1)));
    // неизменные свойства на новой версии: вход цел, служебные поля ложны, имя контроля и порядок строк не влияют
    const fn = VERS[1][1], before = J(b1), r1 = run(fn, b1); K5.вызовов++;
    if (J(b1) !== before) K5.входИзменён++; if (!r1.служебное) K5.служебноеНеЛожь++;
    const b2 = build(G1.slice().reverse(), [['я', kg, kkey, kval, kinv, true], ...base.slice().reverse()]); b2.inventory.reverse();
    const r2 = run(fn, b2), pick = r => J([r.блок, r.вывод, r.N, r.Nгр, r.скопления, r.опор, r.C, r.A, r.удержаноОбычных, r.контакт, r.спорКлюча, r.утечка, r.связи.length]);
    if (pick(r1) !== pick(r2)) K5.переименованиеИПорядок++;
  }
  console.log('=== ' + title); VERS.forEach(([v], i) => console.log(v + ' ' + J(out[i]))); console.log('неизменное на b96f7842 ' + J(K5));
}
two('q', 'по записи, только полная опись: ключ н2 = q');
two('p', 'дополнение, только полная опись: ключ н2 = p');
// дополнение с третьим обычным наблюдением: н3 под ключом m на полном адресе н1 либо на своём месте
{ const out = VERS.map(blank); let shown = false;
  for (const place2 of [['b', 1, 1], ['a', 1, 2]]) for (const v1 of V3) for (const v2 of V3) for (const v3 of ['А', 'В']) for (const place3 of [['a', 1, 1], ['d', 1, 1]])
  for (const kg of ['г4', 'г2']) for (const kinv of [['c', 1, 1], ['a', 1, 3], ['a', 1, 1]]) for (const kkey of ['d', 'p', null]) for (const kval of [null, 'А', 'В']) {
    const base = [['н1', 'г1', 'p', v1, ['a', 1, 1]], ['н2', 'г2', 'p', v2, place2], ['н3', 'г3', 'm', v3, place3]], G0 = ['г1', 'г2', 'г3'];
    const b0 = build(G0, base), b1 = build(kg === 'г4' ? [...G0, 'г4'] : G0, [...base, ['к', kg, kkey, kval, kinv, true]]);
    const rs = VERS.map(([, fn], i) => { const r0 = run(fn, b0), r1 = run(fn, b1); compare(out[i], r0, r1); return [r0, r1]; });
    if (!shown && !rs[0][0].блок && !rs[0][1].блок && J([rs[0][0].вывод, rs[0][0].N]) !== J([rs[0][1].вывод, rs[0][1].N])) { shown = true;
      console.log('=== первый случай смены общего вывода на c31e0fd2: ' + J({ основа: base, к: ['к', kg, kkey, kval, kinv] }));
      VERS.forEach(([v], i) => console.log(v + ': без к ' + J(rs[i][0].вывод) + ' C ' + rs[i][0].C + ' · с к ' + J(rs[i][1].вывод) + ' C ' + rs[i][1].C + ' удержано ' + rs[i][1].удержаноОбычных)); }
  }
  console.log('=== дополнение с третьим обычным наблюдением, полная опись'); VERS.forEach(([v], i) => console.log(v + ' ' + J(out[i]))); }
// схема 1 отклоняется
{ const b = build(['г1'], [['н1', 'г1', 'p', 'А', ['a', 1, 1]]]); b.table.schema = 'hq110.residual.input/1';
  try { VERS[1][1](b.table, undefined, b.inventory); console.log('схема 1 принята'); } catch (e) { console.log('схема 1 отклонена: ' + (e.code || e.message)); } }

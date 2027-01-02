'use strict';
// HQ111-JOINT · разбор расхождения при переименовании диагностического вопроса и обращении порядка (дополнение, ключ н2 = p).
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
const view = (fn, b) => { const z = fn(b.table, undefined, b.inventory), r = z.report; if (!r) return { блок: true };
  const ctl = new Set(b.table.observations.filter(o => o.control).map(o => o.id)), key = id => ctl.has(id) ? 'контроль' : id;
  return { вывод: [r.unexplained.variants.explainAll, r.unexplained.variants.contradicted, r.unexplained.variants.noRule], опор: Number(Object.keys(r.distinguish.pairs.byFresh)[0] ?? 0),
    C: r.gaps.filter(g => g.kind === 'conflict').length, A: r.gaps.filter(g => g.kind === 'unstable').length, P: r.gaps.filter(g => g.kind === 'control-repeat').length,
    копии: r.controls.copies.map(key), контрольУточки: r.repeats.control.map(c => c.main.join('+') + '←' + c.observations.filter(id => ctl.has(id)).length).sort(),
    удержано: z.withheldTargets.map(key).sort(), связей: z.links.length, причины: [...new Set(z.links.map(l => l.reason))].sort(),
    скопления: r.clusters.filter(c => c.observations).map(c => c.groups.join('+')).sort(), Nгр: r.gaps.filter(g => g.kind === 'no-rule-cluster').length,
    свежесть: J(r.repeats.fresh), точекСконтролем: z.physicalDiagnostics.control.length, физКопии: z.physicalDiagnostics.copies.map(key) }; };
const stats = VERS.map(() => ({ всего: 0, толькоИмя: 0, толькоПорядок: 0, имяИПорядок: 0, поля: {} }));
let printed = 0;
for (const place2 of [['b', 1, 1], ['a', 1, 2]]) for (const v1 of [null, 'А', 'Б']) for (const v2 of [null, 'А', 'Б']) for (const s1 of [false, true]) for (const s2 of [false, true])
for (const kg of ['г3', 'г2']) for (const kinv of [['c', 1, 1], ['a', 1, 3], ['a', 1, 1]]) for (const kkey of ['d', 'p', null]) for (const kval of [null, 'А', 'В']) {
  const base = [['н1', 'г1', 'p', v1, ['a', 1, 1]], ['н2', 'г2', 'p', v2, place2]], G0 = [{ id: 'г1', seen: s1 }, { id: 'г2', seen: s2 }], G1 = kg === 'г3' ? [...G0, { id: 'г3', seen: false }] : G0;
  const mk = (name, rev) => { const list = [...base, [name, kg, kkey, kval, kinv, true]], b = build(rev ? G1.slice().reverse() : G1, rev ? list.slice().reverse() : list); if (rev) b.inventory.reverse(); return b; };
  VERS.forEach(([v, fn], i) => { const s = stats[i]; s.всего++;
    const a = view(fn, mk('к', false)), n = view(fn, mk('я', false)), o = view(fn, mk('к', true)), both = view(fn, mk('я', true));
    if (J(a) !== J(n)) s.толькоИмя++; if (J(a) !== J(o)) s.толькоПорядок++;
    if (J(a) !== J(both)) { s.имяИПорядок++; for (const k of Object.keys(a)) if (J(a[k]) !== J(both[k])) s.поля[k] = (s.поля[k] || 0) + 1;
      if (i === 1 && printed < 2 && J(a) !== J(n)) { printed++; console.log('случай: ' + J({ основа: base, seen: [s1, s2], контроль: [kg, kkey, kval, kinv] })); console.log('  имя к: ' + J(a)); console.log('  имя я: ' + J(n)); } } });
}
VERS.forEach(([v], i) => console.log(v + ' ' + J(stats[i])));

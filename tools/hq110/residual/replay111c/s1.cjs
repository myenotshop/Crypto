'use strict';
// HQ111-JOINT · b96f7842 против c31e0fd2 · серия Светочки: примеры из criteria.md и перебор 5 184 пар.
// Аргументы: выгрузка c31e0fd2, выгрузка b96f7842. Только выдуманные таблицы.
const path = require('path');
const [dirG, dirH] = process.argv.slice(2).map(p => path.resolve(p));
const inspectOf = d => require(path.join(d, 'tools/hq110/joint/bridge.cjs')).inspect;
const VERS = [['c31e0fd2', inspectOf(dirG)], ['b96f7842', inspectOf(dirH)]];
const { analyze, SCHEMA } = require(path.join(dirH, 'tools/hq110/residual/residual.cjs'));
const H = x => x.repeat(64), J = JSON.stringify;
// наблюдение: [id, группа, ключ | null, значение | null, опись [буква, смещение, вопрос] | null, контроль]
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
  const o = { блок: z.report === null,
    связи: z.links.map(l => l.a + '+' + l.b + ' ' + l.reason).sort(), контакты: z.controlContacts.map(c => c.controls.join('+') + '|' + c.ordinary.join('+')),
    безОписи: z.unverified, спорКлюча: z.keySplits.map(s => s.label + ':' + s.addresses.map(a => a.id).join('+')), неразрешено: z.unresolved.map(u => u.label),
    удержано: z.withheldTargets, конфликты: z.conflicts.map(c => c.ids.join('+') + (c.disagree ? ' disagree' : '') + (c.leakage ? ' leakage' : '') + (c.divergent.length ? ' divergent' : '')) };
  if (z.physicalDiagnostics) o.физика = { control: z.physicalDiagnostics.control.length, copies: z.physicalDiagnostics.copies, list: z.physicalDiagnostics.list.length, gaps: z.physicalDiagnostics.gaps.map(g => g.kind) };
  if (z.report) { const r = z.report, cl = new Map(); for (const c of r.clusters) for (const g of c.groups) cl.set(g, c.id);
    const part = new Map(); for (const ob of t.observations) if (ob.control !== true) { const c = cl.get(ob.group) ?? '?'; if (!part.has(c)) part.set(c, []); part.get(c).push(ob.id); }
    o.вывод = r.unexplained.variants; o.N = r.gaps.some(g => g.kind === 'no-rule');
    o.скопления = [...part.values()].map(a => a.sort().join('+')).sort();
    o.Nгр = r.gaps.filter(g => g.kind === 'no-rule-cluster').map(g => (part.get(g.address.cluster) || ['?']).slice().sort().join('+')).sort();
    o.опор = Number(Object.keys(r.distinguish.pairs.byFresh)[0] ?? 0); o.подтв = r.repeats.fresh.confirmed;
    o.CA = r.gaps.filter(g => g.kind === 'conflict' || g.kind === 'unstable').length; o.P = r.gaps.filter(g => g.kind === 'control-repeat').length; o.копии = r.controls.copies; }
  return o;
}
const run = (fn, b) => { try { return sum(fn(b.table, undefined, b.inventory), b.table); } catch (e) { return { ошибка: String(e.message || e) }; } };
const short = s => s.ошибка ? 'ОШИБКА ' + s.ошибка : [s.блок ? 'БЛОК' : `вывод ${s.вывод.explainAll}/${s.вывод.contradicted}${s.N ? ' N' : ''} · N:скопл [${s.Nгр}] · скопления [${s.скопления.join(' | ')}] · опор ${s.опор}, подтв ${s.подтв}${s.CA ? ' · C/A ' + s.CA : ''}${s.P ? ' · P ' + s.P : ''}${s.копии.length ? ' · копии ' + s.копии : ''}`,
  s.связи.length ? 'связи: ' + s.связи.join('; ') : '', s.контакты.length ? 'контакт: ' + s.контакты.join('; ') : '', s.безОписи.length ? 'без описи: ' + s.безОписи : '', s.спорКлюча.length ? 'спор ключа: ' + s.спорКлюча : '',
  s.неразрешено.length ? 'неразрешено: ' + s.неразрешено : '', s.удержано.length ? 'удержано: ' + s.удержано : '', s.конфликты.length ? 'конфликты: ' + s.конфликты.join('; ') : '',
  s.физика && (s.физика.control || s.физика.list || s.физика.gaps.length) ? 'физика: ' + J(s.физика) : ''].filter(Boolean).join(' · ');
const Н1 = ['н1', 'г1', 'p', 'А', ['a', 1, 1]], Н2 = ['н2', 'г2', 'q', 'Б', ['b', 1, 1]];
const EX = [
  ['О1', build(['г1', 'г2'], [Н1, Н2])],
  ['Д1', build(['г1', 'г2', 'г3'], [Н1, Н2, ['к', 'г3', 'd', 'В', ['c', 1, 1], true]])],
  ['Д2', build(['г1', 'г2', 'г3'], [Н1, Н2, ['к', 'г3', 'd', 'В', ['a', 1, 2], true]])],
  ['Д3', build(['г1', 'г2'], [Н1, Н2, ['к', 'г2', 'd', 'В', ['a', 1, 2], true]])],
  ['Д4', build(['г1', 'г2'], [Н1, Н2, ['к', 'г2', 'd', 'В', ['a', 1, 1], true]])],
  ['Д5', build(['г1', 'г2', 'г3'], [Н1, Н2, ['к', 'г3', 'd', null, null, true]])],
  ['Д6', build(['г1', 'г2'], [Н1, Н2, ['к', 'г2', 'p', 'В', ['c', 1, 1], true]])],
  ['Ф1', build(['г1', 'г2'], [Н1, ['н2', 'г2', 'q', 'Б', ['a', 1, 2]]])],
  ['Ф2', build(['г1', 'г2', 'г3'], [Н1, ['н2', 'г2', 'q', 'Б', ['a', 1, 2]], ['н3', 'г3', 'r', 'А', ['b', 1, 1]], ['к', 'г3', 'd', 'В', ['a', 1, 3], true]])],
  ['Ф2 без к', build(['г1', 'г2', 'г3'], [Н1, ['н2', 'г2', 'q', 'Б', ['a', 1, 2]], ['н3', 'г3', 'r', 'А', ['b', 1, 1]]])],
  ['А1', build(['г1', 'г2'], [Н1, ['н2', 'г2', 'point:' + H('a') + ':1:1', 'Б', null]])],
];
console.log('=== примеры');
for (const [name, b] of EX) { const a = VERS.map(([, fn]) => short(run(fn, b)));
  if (a[0] === a[1]) console.log(name + ' · обе версии: ' + a[0]); else VERS.forEach(([v], i) => console.log(name + ' · ' + v + ': ' + a[i])); }
// прямой счёт: основной счёт не зависит от контроля
const dv = n => { const b = EX.find(e => e[0] === n)[1], r = analyze(b.table); return J([r.unexplained.variants, r.gaps.filter(g => g.kind.startsWith('no-rule')).map(g => g.id), r.clusters.filter(c => c.observations).length]); };
console.log('напрямую О1 ' + dv('О1') + ' · Д3 ' + dv('Д3') + ' · Д6 ' + dv('Д6'));
// перебор
function family(key2) {
  const out = VERS.map(() => ({ пар: 0, основаБлок: 0, блокИзЗаК: 0, блокУтечка: 0, блокНеразрешено: 0, отчётов: 0, общийВыводИзменился: 0, NгрИзменилось: 0, NгрПоявилось: 0, NгрИсчезло: 0, скопленияСлились: 0,
    опорМеньше: 0, опорБольше: 0, подтвБольше: 0, безНазваннойПричины: 0, CAизменилось: 0, удержаноИзЗаК: 0, слияниеПричины: {}, NгрПоявилосьПричины: {} }));
  let differ = 0, first = null;
  for (const place2 of [['b', 1, 1], ['a', 1, 2]]) for (const v1 of [null, 'А', 'Б']) for (const v2 of [null, 'А', 'Б']) for (const s1 of [false, true]) for (const s2 of [false, true])
  for (const kg of ['г3', 'г2']) for (const kinv of [['c', 1, 1], ['a', 1, 3], ['a', 1, 1], null]) for (const kkey of ['d', 'p', null]) for (const kval of [null, 'А', 'В']) {
    const base = [['н1', 'г1', 'p', v1, ['a', 1, 1]], ['н2', 'г2', key2, v2, place2]], G0 = [{ id: 'г1', seen: s1 }, { id: 'г2', seen: s2 }];
    const b0 = build(G0, base), b1 = build(kg === 'г3' ? [...G0, { id: 'г3', seen: false }] : G0, [...base, ['к', kg, kkey, kval, kinv, true]]);
    const sums = VERS.map(([, fn], i) => { const c = out[i], r0 = run(fn, b0), r1 = run(fn, b1); c.пар++;
      if (r0.ошибка || r1.ошибка) throw Error('ошибка вызова: ' + (r0.ошибка || r1.ошибка));
      if (r0.блок) { c.основаБлок++; return J(r1); }
      if (r1.блок) { c.блокИзЗаК++; if (r1.конфликты.some(x => x.includes('leakage'))) c.блокУтечка++; if (r1.неразрешено.length) c.блокНеразрешено++; return J(r1); }
      c.отчётов++;
      const gen = J([r0.вывод, r0.N]) !== J([r1.вывод, r1.N]), nrc = J(r0.Nгр) !== J(r1.Nгр), merged = J(r0.скопления) !== J(r1.скопления);
      const newLinks = r1.связи.filter(l => !r0.связи.includes(l)), reasons = [...new Set(newLinks.map(l => l.split(' ')[1]))].sort().join('+') || 'нет связи';
      if (gen) c.общийВыводИзменился++; if (nrc) c.NгрИзменилось++;
      if (r1.Nгр.length > r0.Nгр.length) { c.NгрПоявилось++; c.NгрПоявилосьПричины[reasons] = (c.NгрПоявилосьПричины[reasons] || 0) + 1; }
      if (r1.Nгр.length < r0.Nгр.length) c.NгрИсчезло++;
      if (merged) { c.скопленияСлились++; c.слияниеПричины[reasons] = (c.слияниеПричины[reasons] || 0) + 1; }
      if (r1.опор < r0.опор) c.опорМеньше++; if (r1.опор > r0.опор) c.опорБольше++; if (r1.подтв > r0.подтв) c.подтвБольше++;
      if (r1.CA !== r0.CA) c.CAизменилось++; if (r1.удержано.length > r0.удержано.length) c.удержаноИзЗаК++;
      if ((gen || nrc || merged || r1.опор < r0.опор) && !newLinks.length && !r1.контакты.length && !r1.безОписи.length && !r1.спорКлюча.length && !r1.удержано.length) c.безНазваннойПричины++;
      return J(r1); });
    if (sums[0] !== sums[1]) { differ++; if (!first) first = { основа: base, к: ['к', kg, kkey, kval, kinv], seen: [s1, s2] }; }
  }
  VERS.forEach(([v], i) => console.log(v + ' ' + J(out[i])));
  console.log('ответы версий различаются в ' + differ + ' парах' + (first ? ' · первая: ' + J(first) : ''));
}
console.log('=== перебор по записи: ключ н2 = q'); family('q');
console.log('=== дополнение после чтения изменения: ключ н2 = p, как у н1'); family('p');

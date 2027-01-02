'use strict';
// HQ111-JOINT · разбор двух ненулевых контрольных счётчиков j11 на той же выборке; новых входов нет
const path = require('path'), [dirD, dirE, dirF] = process.argv.slice(2).map(p => path.resolve(p));
const load = root => require(path.join(root, 'tools/hq110/joint/bridge.cjs')).inspect;
const D = load(dirD), E = load(dirE), F = load(dirF);
const { analyze, SCHEMA } = require(path.join(dirF, 'tools/hq110/residual/residual.cjs'));
const I = [0, 1, 2], L = ['x', 'y'], P = [[1, 1], [1, 2], [2, 1]], V = [undefined, 'А', 'Б'], v = r => r.unexplained.variants;
const a = { N_вF_нетНапрямую: 0, изНихНеустойчивыйОтветПоКлючам: 0, изНихПоОписиТожеНиОдноПравило: 0, изНихСпорПоКлючам: 0, изНихAвоВходныхПробелах: 0, изНихКлючНазван: 0 };
const b = { E_тихоБольшеОбоих_вГруппе: 0, E_тихоБольшеОбоих_внеГруппы: 0, F_тихоБольшеОбоих_вГруппе: 0, F_тихоБольшеОбоих_внеГруппы: 0, F_внеГруппы_спорПоКлючамИУдержано: 0 };
for (let lab = 0; lab < 8; lab++) for (let pos = 0; pos < 27; pos++) for (let sn = 0; sn < 8; sn++) for (let val = 0; val < 27; val++) for (let dv = 0; dv < 2; dv++) {
  const labels = I.map(i => L[(lab >> i) & 1]), addr = I.map(i => P[Math.floor(pos / 3 ** i) % 3]), seen = I.map(i => !!((sn >> i) & 1));
  const vals = I.map(i => V[Math.floor(val / 3 ** i) % 3]);
  const c = { schema: SCHEMA.input, variants: [{ id: 'в1' }, { id: 'в2' }],
    groups: I.map(i => ({ id: 'г' + i, seen: seen[i] })),
    observations: I.map(i => ({ id: 'н' + i, group: 'г' + i, situation: labels[i], ...(vals[i] === undefined ? {} : { value: vals[i] }) })),
    answers: { в1: { н0: 'А', н1: dv ? 'В' : 'А', н2: 'А' }, в2: { н0: 'Б', н1: 'Б', н2: 'Б' } } };
  const book = I.map(i => ({ id: 'н' + i, origin: 'a'.repeat(64), offset: addr[i][0], question: addr[i][1] }));
  const f = F(c, undefined, book); if (f.report === null) continue;
  const raw = analyze(c), d = D(c, undefined, book).report, e = E(c, undefined, book);
  const rawDispute = raw.gaps.some(q => q.kind === 'conflict'), inG = e.withheldTargets.length > 0 && !rawDispute;
  if (!raw.gaps.some(q => q.kind === 'no-rule') && f.report.gaps.some(q => q.kind === 'no-rule')) { a.N_вF_нетНапрямую++;
    if (raw.gaps.some(q => q.kind === 'unstable')) a.изНихНеустойчивыйОтветПоКлючам++;
    if (v(d).noRule) a.изНихПоОписиТожеНиОдноПравило++; if (rawDispute) a.изНихСпорПоКлючам++;
    if (f.inputDiagnostics.gaps.some(q => q.kind === 'unstable')) a.изНихAвоВходныхПробелах++; if (f.keySplits.length) a.изНихКлючНазван++; }
  for (const [name, z] of [['E', e], ['F', f]]) {
    const quiet = !z.report.gaps.some(q => q.kind === 'conflict' || q.kind === 'unstable');
    if (quiet && v(z.report).explainAll > Math.max(v(raw).explainAll, v(d).explainAll)) { b[name + '_тихоБольшеОбоих_' + (inG ? 'вГруппе' : 'внеГруппы')]++;
      if (name === 'F' && !inG && rawDispute && z.withheldTargets.length) b.F_внеГруппы_спорПоКлючамИУдержано++; } }
}
console.log(JSON.stringify(a)); console.log(JSON.stringify(b));

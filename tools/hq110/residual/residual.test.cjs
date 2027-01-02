'use strict';
// Автономные проверки residual.cjs. Только выдуманные таблицы, без ученика, цен и сети.
// Запуск: node residual.test.cjs
// RESIDUAL_MODULE=путь подменяет проверяемый модуль (так работает mutants.cjs); проверки командной строки тогда пропускаются.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const swapped = Boolean(process.env.RESIDUAL_MODULE);
const R = require(process.env.RESIDUAL_MODULE || path.join(__dirname, 'residual.cjs'));
const { analyze, summarize, ResidualError } = R;
const IN = 'hq110.residual.input/2';
const OUT = 'hq110.residual.output/2';
const example = () => JSON.parse(fs.readFileSync(path.join(__dirname, 'example.json'), 'utf8'));

const tests = [];
const test = (name, fn) => tests.push([name, fn]);

// Таблица словами. obs: 'н1:г1=А@т1' (значение и ключ точки необязательны). rows: {в1: 'А Б - ?'}: «-» воздержался, «?» не посчитано.
// keyed: true — каждое наблюдение без ключа получает свой ключ «т:<ID>», то есть объявляется отдельной точкой.
function make({ obs, rows, groups, keyed, ...rest }) {
  const observations = obs.map(s => {
    const m = /^([^:=@]+):([^=@]+)(?:=([^@]*))?(?:@(.+))?$/.exec(s);
    const o = { id: m[1], group: m[2] };
    if (m[3] !== undefined) o.value = m[3];
    if (m[4] !== undefined) o.situation = m[4];
    else if (keyed) o.situation = 'т:' + m[1];
    return o;
  });
  const answers = {};
  for (const [v, line] of Object.entries(rows)) {
    const cells = line.trim().split(/\s+/);
    assert.equal(cells.length, observations.length, `строка ${v}`);
    answers[v] = {};
    cells.forEach((c, i) => { if (c !== '?') answers[v][observations[i].id] = c === '-' ? null : c; });
  }
  return {
    schema: IN,
    variants: Object.keys(rows).map(id => ({ id })),
    groups: groups || [...new Set(observations.map(o => o.group))].map(id => ({ id })),
    observations,
    answers,
    ...rest,
  };
}
const ids = list => list.map(x => x.id);
const gap = (r, id) => r.gaps.find(g => g.id === id);
const codes = r => r.issues.map(i => i.code);
const throws = (fn, code) => assert.throws(fn, e => e instanceof ResidualError && e.code === code, `ожидалась ошибка ${code}`);

// ---------- 1. чего варианты не объясняют ----------

test('остаток: все иначе, все молчат, часть объясняет, все объясняют', () => {
  const r = analyze(make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=А', 'н4:г=А'], rows: { в1: 'А А Б -', в2: 'А Б Б -' } }));
  assert.deepEqual(r.unexplained.total, { valued: 4, byAll: 1, bySome: 1, byNone: 2, undetermined: 0, disputed: 0, noValue: 0, situations: { keyed: { valued: 0, byNone: 0, disputed: 0 }, unkeyed: { valued: 4, byNone: 2 } } });
  assert.deepEqual(r.unexplained.list.map(x => [x.id, x.kind, x.answered, x.abstained, x.distinct]), [['н3', 'contradicted', 2, 0, 1], ['н4', 'silent', 0, 2, 0]]);
  assert.equal(gap(r, 'R:н3').kind, 'unexplained');
  assert.match(gap(r, 'R:н3').unknown, /иначе/);
  assert.match(gap(r, 'R:н4').unknown, /не отвечает/);
  assert.equal(r.counts.gaps, r.gaps.length);
});

test('воздержался и не посчитано не смешиваются', () => {
  const one = rows => analyze(make({ obs: ['н1:г=А'], rows }));
  let r = one({ в1: 'Б', в2: '-' });
  assert.deepEqual([r.unexplained.total.byNone, r.unexplained.total.undetermined, r.unexplained.list[0].kind], [1, 0, 'contradicted']);
  assert.equal(r.distinguish.complete, true);
  r = one({ в1: 'Б', в2: '?' });
  assert.deepEqual([r.unexplained.total.byNone, r.unexplained.total.undetermined], [0, 1]);
  assert.deepEqual(r.unexplained.undetermined, [{ id: 'н1', group: 'г', cluster: 'г', missing: 1, unstable: 0 }]);
  assert.equal(gap(r, 'U:н1').kind, 'undetermined');
  assert.equal(gap(r, 'U:н1').unknown, 'не посчитано ответов: 1 из 2: вывод невозможен.');
  assert.equal(gap(r, 'R:н1'), undefined);
  assert.ok(codes(r).includes('missingAnswers'));
  assert.equal(r.counts.missingAnswers, 1);
  assert.equal(r.distinguish.complete, false);
  r = one({ в1: '-', в2: '-' });
  assert.equal(r.unexplained.list[0].kind, 'silent');
  r = one({ в1: '-', в2: '?' });
  assert.equal(r.unexplained.total.undetermined, 1);
  r = one({ в1: 'А', в2: '?' }); // объясняющий есть: непосчитанное вывод не отменяет
  assert.deepEqual([r.unexplained.total.bySome, r.unexplained.total.undetermined], [1, 0]);
});

test('строка и число — разные значения', () => {
  const r = analyze({
    schema: IN,
    variants: [{ id: 'в1' }, { id: 'в2' }],
    groups: [{ id: 'г' }],
    observations: [{ id: 'н1', group: 'г', value: 1 }, { id: 'н2', group: 'г', value: true }],
    answers: { в1: { н1: '1', н2: 'true' }, в2: { н1: 1, н2: true } },
  });
  assert.equal(r.unexplained.total.bySome, 2);
  assert.equal(r.distinguish.classes.length, 2);
  assert.deepEqual(r.unexplained.variants, { explainAll: 1, neverContradicted: 1, unknown: 0, contradicted: 1, noRule: false });
});

test('ни одно правило — только когда опровергнут каждый вариант', () => {
  const one = rows => analyze(make({ obs: ['н1:г=А', 'н2:г=А'], rows }));
  let r = one({ в1: 'Б А', в2: 'А В' });
  assert.deepEqual(r.unexplained.variants, { explainAll: 0, neverContradicted: 0, unknown: 0, contradicted: 2, noRule: true });
  assert.equal(gap(r, 'N').kind, 'no-rule');
  assert.equal(gap(r, 'N:г').kind, 'no-rule-cluster');
  r = one({ в1: 'Б А', в2: 'А -' }); // второй только воздержался
  assert.deepEqual(r.unexplained.variants, { explainAll: 0, neverContradicted: 1, unknown: 0, contradicted: 1, noRule: false });
  assert.equal(gap(r, 'N'), undefined);
  r = one({ в1: 'Б А', в2: 'А ?' }); // у второго не посчитано
  assert.deepEqual(r.unexplained.variants, { explainAll: 0, neverContradicted: 0, unknown: 1, contradicted: 1, noRule: false });
  r = one({ в1: 'А А', в2: 'А -' });
  assert.deepEqual(r.unexplained.variants, { explainAll: 1, neverContradicted: 2, unknown: 0, contradicted: 0, noRule: false });
  r = analyze(make({ obs: ['н1:г', 'н2:г'], rows: { в1: 'Б А' } })); // раскрытых значений нет
  assert.equal(r.unexplained.variants.noRule, false);
  assert.equal(r.unexplained.total.noValue, 2);
});

test('ни одно правило по скоплениям считается отдельно', () => {
  const r = analyze(make({ obs: ['н1:г1=А', 'н2:г2=А'], rows: { в1: 'Б А', в2: 'В А' } }));
  assert.deepEqual(r.unexplained.byCluster.map(c => [c.cluster, c.byNone, c.variants.contradicted, c.variants.noRule]), [['г1', 1, 2, true], ['г2', 0, 0, false]]);
  assert.ok(gap(r, 'N:г1'));
  assert.equal(gap(r, 'N:г2'), undefined);
});

// ---------- 2. различимость ----------

test('равный счёт не значит одинаковые ответы', () => {
  const r = analyze(make({ obs: ['н1:г=А', 'н2:г=А'], rows: { в1: 'А Б', в2: 'Б А', в3: 'А Б' } }));
  assert.deepEqual(r.distinguish.classes, [['в1', 'в3'], ['в2']]);
  assert.deepEqual(gap(r, 'D:в1').address, { variants: ['в1', 'в3'] });
  assert.equal(gap(r, 'D:в2'), undefined);
});

test('скопления: зависимость в одну сторону и по цепочке, свежесть только явная', () => {
  const input = make({
    obs: ['н1:а=А', 'н2:б=А', 'н3:в=А', 'н4:г=А', 'н5:д=А', 'н6:е=А', 'н7:ж=А'],
    rows: { в1: 'А А А А А А А' },
    groups: [
      { id: 'ж', seen: false },
      { id: 'е', seen: true, dependsOn: ['г'] },
      { id: 'д' },
      { id: 'г', seen: false },
      { id: 'в', dependsOn: ['б'] },
      { id: 'б', seen: false, dependsOn: ['а'] },
      { id: 'а', seen: false },
    ],
  });
  const r = analyze(input);
  assert.deepEqual(r.clusters.map(c => [c.id, c.groups, c.seen, c.observations]), [['а', ['а', 'б', 'в'], null, 3], ['г', ['г', 'е'], true, 2], ['д', ['д'], null, 1], ['ж', ['ж'], false, 1]]);
  assert.equal(r.counts.clusters, 4);
  assert.equal(r.counts.groups, 7);
});

test('пары классов: жёстко, мягко, неизвестно, свежие скопления, порог и обрезка', () => {
  const input = make({
    obs: ['н1:г1=А', 'н2:г2=А', 'н3:г3=А'],
    rows: { в1: 'А А А', в2: 'Б А А', в3: 'А - А', в4: 'А А ?', в5: 'Б Б Б' },
    groups: [{ id: 'г1', seen: false }, { id: 'г2', seen: true }, { id: 'г3', seen: false }],
    keyed: true,
  });
  let p = analyze(input).distinguish.pairs;
  assert.deepEqual([p.classes, p.total, p.min, p.weakTotal, p.truncated], [5, 10, 2, 6, false]);
  assert.deepEqual(p.byHard, { 0: 3, 1: 3, 2: 3, 3: 1 });
  assert.deepEqual(p.byFresh, { 0: 3, 1: 5, 2: 2 });
  assert.deepEqual(p.byDeclared, { 0: 3, 1: 5, 2: 2 }); // ключи есть у всех: заявленное подтверждено
  assert.deepEqual(p.weak, [
    { a: 'в1', b: 'в3', hard: [], soft: ['г2'], unknown: [], fresh: 0, declared: 0 },
    { a: 'в1', b: 'в4', hard: [], soft: [], unknown: ['г3'], fresh: 0, declared: 0 },
    { a: 'в3', b: 'в4', hard: [], soft: ['г2'], unknown: ['г3'], fresh: 0, declared: 0 },
    { a: 'в1', b: 'в2', hard: ['г1'], soft: [], unknown: [], fresh: 1, declared: 1 },
    { a: 'в2', b: 'в3', hard: ['г1'], soft: ['г2'], unknown: [], fresh: 1, declared: 1 },
    { a: 'в2', b: 'в4', hard: ['г1'], soft: [], unknown: ['г3'], fresh: 1, declared: 1 },
  ]);
  p = analyze({ ...input, options: { maxPairs: 2 } }).distinguish.pairs;
  assert.deepEqual([p.weak.length, p.weakTotal, p.truncated], [2, 6, true]);
  p = analyze({ ...input, options: { minClusters: 1 } }).distinguish.pairs;
  assert.deepEqual([p.min, p.weakTotal], [1, 3]);
  p = analyze({ ...input, options: { minClusters: 4 } }).distinguish.pairs;
  assert.equal(p.weakTotal, 10);
});

test('пара: мягкое и неизвестное в одном скоплении видны оба, жёсткое их снимает', () => {
  const weak = rows => analyze(make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=А'], rows })).distinguish.pairs.weak;
  assert.deepEqual(weak({ в1: 'А А А', в2: '- ? А' }), [{ a: 'в1', b: 'в2', hard: [], soft: ['г'], unknown: ['г'], fresh: 0, declared: 0 }]);
  assert.deepEqual(weak({ в1: 'А А А', в2: '- ? Б' }), [{ a: 'в1', b: 'в2', hard: ['г'], soft: [], unknown: [], fresh: 0, declared: 0 }]);
  assert.deepEqual(weak({ в1: '- А А', в2: '? А А' }), [{ a: 'в1', b: 'в2', hard: [], soft: [], unknown: ['г'], fresh: 0, declared: 0 }]); // воздержался против непосчитанного — неизвестно
  assert.deepEqual(weak({ в1: '- А А', в2: '- А А', в3: 'А А А' }), [{ a: 'в1', b: 'в3', hard: [], soft: ['г'], unknown: [], fresh: 0, declared: 0 }]);
});

test('зависимые группы считаются одним скоплением', () => {
  const obs = ['н1:г1=А', 'н2:г2=А'];
  const rows = { в1: 'А А', в2: 'Б Б' };
  const apart = analyze(make({ obs, rows })).distinguish.pairs;
  assert.deepEqual([apart.byHard, apart.weakTotal], [{ 2: 1 }, 0]);
  const merged = analyze(make({ obs, rows, groups: [{ id: 'г1' }, { id: 'г2', dependsOn: ['г1'] }] })).distinguish.pairs;
  assert.deepEqual([merged.byHard, merged.weakTotal], [{ 1: 1 }, 1]); // два различия в одном скоплении — одно свидетельство
});

test('наблюдение: число разных ответов и расклад', () => {
  const r = analyze(make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=А', 'н4:г=А'], rows: { в1: 'А А А Б', в2: 'А А А В', в3: 'Б А А В', в4: '- - А А', в5: '? А А А' } }));
  assert.deepEqual(r.distinguish.observations, [
    { id: 'н1', group: 'г', cluster: 'г', distinct: 2, abstained: 1, missing: 1, unstable: 0, split: [2, 1], informative: true, softOnly: false },
    { id: 'н2', group: 'г', cluster: 'г', distinct: 1, abstained: 1, missing: 0, unstable: 0, split: [4], informative: false, softOnly: true },
    { id: 'н3', group: 'г', cluster: 'г', distinct: 1, abstained: 0, missing: 0, unstable: 0, split: [5], informative: false, softOnly: false },
    { id: 'н4', group: 'г', cluster: 'г', distinct: 3, abstained: 0, missing: 0, unstable: 0, split: [2, 2, 1], informative: true, softOnly: false }, // расклад по убыванию, а не по порядку вариантов
  ]);
  assert.deepEqual(r.distinguish.clusters.map(c => [c.cluster, c.observations, c.informative, c.softOnly]), [['г', 4, 2, 1]]);
});

test('классы внутри скопления отличаются от общих', () => {
  const r = analyze(make({ obs: ['н1:г1=А', 'н2:г2=А'], rows: { в1: 'А А', в2: 'А Б', в3: 'Б Б' } }));
  assert.deepEqual(r.distinguish.classes, [['в1'], ['в2'], ['в3']]);
  assert.deepEqual(r.distinguish.clusters.map(c => c.classes), [[['в1', 'в2'], ['в3']], [['в1'], ['в2', 'в3']]]);
});

const square = (rows, keyed = true) => make({
  obs: ['н1:г1=А', 'н2:г2=А'],
  rows,
  groups: [{ id: 'г1', seen: true }, { id: 'г2', seen: false }],
  factors: [{ id: 'п', origin: 'договорённость', values: [1, 2] }, { id: 'к', values: ['x', 'y'] }],
  keyed,
});
const withFactors = input => {
  const maps = { в1: { п: 1, к: 'x' }, в2: { п: 1, к: 'y' }, в3: { п: 2, к: 'x' }, в4: { п: 2, к: 'y' } };
  input.variants.forEach(v => { v.factors = maps[v.id]; });
  return input;
};

test('развилка: не различается нигде, различается в одном известном скоплении', () => {
  const r = analyze(withFactors(square({ в1: 'А А', в2: 'А А', в3: 'Б А', в4: 'Б А' })));
  const [k, p] = r.distinguish.factors;
  assert.deepEqual(k, { id: 'к', origin: null, fixed: false, values: ['x', 'y'], pairs: 2, never: 2, soft: 0, unknown: 0, contexts: 2, contextsHard: 0, depends: false, clusters: [], fresh: 0, declared: 0, byValues: [{ a: 'x', b: 'y', pairs: 2, never: 2, clusters: [] }] });
  assert.deepEqual(p, { id: 'п', origin: 'договорённость', fixed: false, values: [1, 2], pairs: 2, never: 0, soft: 0, unknown: 0, contexts: 2, contextsHard: 2, depends: false, clusters: [{ cluster: 'г1', pairs: 2, seen: true, fresh: false }], fresh: 0, declared: 0, byValues: [{ a: 1, b: 2, pairs: 2, never: 0, clusters: ['г1'] }] });
  assert.equal(gap(r, 'F:к').kind, 'factor');
  assert.equal(gap(r, 'F:п').kind, 'factor-weak');
  assert.match(gap(r, 'F:п').unknown, /: 1 при нужных 2; свежих среди них нет\./);
  assert.deepEqual(gap(r, 'F:п').address, { factor: 'п', clusters: ['г1'] });
  assert.equal(r.counts.factors, 2);
});

test('развилка: различие зависит от значения другой развилки', () => {
  const r = analyze(withFactors(square({ в1: 'А А', в2: 'А Б', в3: 'Б А', в4: 'Б А' })));
  const k = r.distinguish.factors[0];
  assert.deepEqual([k.id, k.pairs, k.never, k.contexts, k.contextsHard, k.depends, k.fresh], ['к', 2, 1, 2, 1, true, 1]);
  assert.deepEqual(k.clusters, [{ cluster: 'г2', pairs: 1, seen: false, fresh: true }]);
  assert.equal(gap(r, 'F:к').kind, 'factor-weak');
  assert.doesNotMatch(gap(r, 'F:к').unknown, /свежих среди них нет/);
});

test('развилка: только известные скопления, и случай без пробела', () => {
  const seen = withFactors(square({ в1: 'А А', в2: 'А А', в3: 'Б А', в4: 'Б А' }));
  seen.options = { minClusters: 1 };
  assert.equal(gap(analyze(seen), 'F:п').kind, 'factor-seen');
  const fresh = withFactors(square({ в1: 'А А', в2: 'А А', в3: 'А Б', в4: 'А Б' }));
  fresh.options = { minClusters: 1 };
  assert.equal(gap(analyze(fresh), 'F:п'), undefined);
  const both = withFactors(square({ в1: 'А А', в2: 'А А', в3: 'Б Б', в4: 'Б Б' }));
  assert.equal(gap(analyze(both), 'F:п'), undefined); // два скопления, одно свежее
});

test('развилка: различие только там, где свежесть заявлена, но не подтверждена', () => {
  const input = withFactors(square({ в1: 'А А', в2: 'А А', в3: 'А Б', в4: 'А Б' }, false)); // ключей нет
  input.options = { minClusters: 1 };
  let r = analyze(input);
  const p = r.distinguish.factors[1];
  assert.equal(gap(r, 'F:п').kind, 'factor-unconfirmed');
  assert.deepEqual(gap(r, 'F:п').address, { factor: 'п', clusters: ['г2'] });
  assert.deepEqual(p.clusters, [{ cluster: 'г2', pairs: 2, seen: false, fresh: false }]);
  assert.deepEqual([p.fresh, p.declared], [0, 1]);
  input.options = { minClusters: 2 };
  r = analyze(input);
  assert.equal(gap(r, 'F:п').kind, 'factor-weak');
  assert.match(gap(r, 'F:п').unknown, /: 1 при нужных 2; свежесть заявленных среди них не подтверждена\./);
  const both = withFactors(square({ в1: 'А А', в2: 'А А', в3: 'Б Б', в4: 'Б Б' }, false)); // известное и неподтверждённое
  assert.equal(gap(analyze(both), 'F:п').kind, 'factor-unconfirmed');
  assert.deepEqual(analyze(both).distinguish.factors[1].clusters.map(c => [c.cluster, c.seen, c.fresh]), [['г1', true, false], ['г2', false, false]]);
});

test('развилка: мягкое и неизвестное различие жёстким не считаются', () => {
  let r = analyze(withFactors(square({ в1: 'А А', в2: 'А А', в3: '- А', в4: 'А А' })));
  let p = r.distinguish.factors[1];
  assert.deepEqual([p.pairs, p.never, p.soft, p.unknown], [2, 2, 1, 0]);
  assert.match(gap(r, 'F:п').unknown, /воздержался/);
  r = analyze(withFactors(square({ в1: 'А А', в2: 'А А', в3: '? А', в4: 'А А' })));
  p = r.distinguish.factors[1];
  assert.deepEqual([p.pairs, p.never, p.soft, p.unknown], [2, 2, 0, 1]);
  assert.match(gap(r, 'F:п').unknown, /не посчитана/);
  assert.doesNotMatch(gap(r, 'F:п').unknown, /воздержался/);
  r = analyze(withFactors(square({ в1: 'А А', в2: 'А А', в3: '? -', в4: 'А А' }))); // одна пара: и мягко, и неизвестно
  p = r.distinguish.factors[1];
  assert.deepEqual([p.pairs, p.never, p.soft, p.unknown], [2, 2, 1, 1]);
  assert.match(gap(r, 'F:п').unknown, /воздержался.*не посчитана/);
});

test('развилка: закреплённая, необъявленное значение, нет соседей, повторы', () => {
  const base = () => make({ obs: ['н1:г=А'], rows: { в1: 'А', в2: 'Б' } });
  let input = base();
  input.factors = [{ id: 'п', origin: 'решение владельца', fixed: true }];
  input.variants[0].factors = { п: 1 };
  input.variants[1].factors = { п: 2 };
  let r = analyze(input);
  assert.equal(gap(r, 'X:п').kind, 'fixed');
  assert.ok(codes(r).includes('fixedVaried'));
  assert.equal(r.distinguish.factors[0].fixed, true);

  input = base();
  input.factors = [{ id: 'п', values: [2, 3] }];
  input.variants[0].factors = { п: 1 };
  input.variants[1].factors = { п: 2 };
  r = analyze(input);
  assert.deepEqual(r.issues.filter(i => i.code === 'undeclaredValue').map(i => i.where), ['variants.в1.factors.п']);

  input = base();
  input.variants[0].factors = { п: 1, к: 'x' };
  input.variants[1].factors = { п: 2, к: 'y' };
  r = analyze(input);
  assert.deepEqual(r.issues.filter(i => i.code === 'noNeighbours').map(i => i.where), ['factors.к', 'factors.п']);
  assert.equal(r.gaps.filter(g => g.id.startsWith('F:')).length, 0);

  input = base();
  input.variants[0].factors = { п: 1 };
  input.variants[1].factors = { п: 1 };
  r = analyze(input);
  assert.deepEqual(r.issues.find(i => i.code === 'sameFactors').ids, ['в1', 'в2']);

  input = base();
  input.variants[0].factors = { п: 1 };
  r = analyze(input);
  assert.deepEqual(r.issues.find(i => i.code === 'mixedFactors').ids, ['в2']);

  input = base();
  r = analyze(input);
  assert.deepEqual(r.distinguish.factors, []);
});

test('исходные группы даны справочно, свидетельством остаётся скопление', () => {
  const r = analyze(make({
    obs: ['н1:г1=А', 'н2:г2=А', 'н3:г2=А', 'н4:г3=А'],
    rows: { в1: 'А Б А А', в2: 'Б Б А А' },
    groups: [{ id: 'г1' }, { id: 'г2', dependsOn: ['г1'] }, { id: 'г3' }, { id: 'г4' }],
  }));
  assert.deepEqual(r.unexplained.byGroup.map(g => [g.group, g.cluster, g.valued, g.byAll, g.bySome, g.byNone, g.variants.contradicted, g.variants.noRule]), [
    ['г1', 'г1', 1, 0, 1, 0, 1, false],
    ['г2', 'г1', 2, 1, 0, 1, 2, true],
    ['г3', 'г3', 1, 1, 0, 0, 0, false],
  ]);
  assert.deepEqual(r.distinguish.groups, [
    { group: 'г1', cluster: 'г1', observations: 1, informative: 1, softOnly: 0, classes: [['в1'], ['в2']] },
    { group: 'г2', cluster: 'г1', observations: 2, informative: 0, softOnly: 0, classes: [['в1', 'в2']] },
    { group: 'г3', cluster: 'г3', observations: 1, informative: 0, softOnly: 0, classes: [['в1', 'в2']] },
  ]);
  assert.deepEqual(r.distinguish.clusters.map(c => [c.cluster, c.observations, c.informative, c.classes]), [['г1', 3, 1, [['в1'], ['в2']]], ['г3', 1, 0, [['в1', 'в2']]]]);
  assert.deepEqual(r.unexplained.byCluster.map(c => [c.cluster, c.valued, c.byNone, c.variants.noRule]), [['г1', 3, 1, true], ['г3', 1, 0, false]]);
  assert.ok(gap(r, 'N:г1'));
  assert.equal(gap(r, 'N:г2'), undefined); // пробел «ни одно правило» выдаётся только по скоплению
  assert.deepEqual(r.issues.filter(i => i.code === 'emptyGroup').map(i => i.where), ['groups.г4']);
});

test('значения развилки: числа по величине, тип раньше записи, пропуск — отдельное значение', () => {
  const input = make({ obs: ['н1:г=А'], rows: { в1: 'А', в2: 'Б', в3: 'В', в4: 'Г', в5: 'Д' } });
  const set = [10, 2, 9, '10', undefined];
  input.variants.forEach((v, i) => { v.factors = set[i] === undefined ? {} : { п: set[i] }; });
  const f = analyze(input).distinguish.factors[0];
  assert.deepEqual(f.values, [2, 9, 10, null, '10']);
  assert.deepEqual(f.byValues.map(x => [x.a, x.b]), [[2, 9], [2, 10], [2, null], [2, '10'], [9, 10], [9, null], [9, '10'], [10, null], [10, '10'], [null, '10']]);
  assert.deepEqual([f.pairs, f.never, f.contexts, f.contextsHard], [10, 0, 1, 1]);
});

test('имя развилки может быть любым', () => {
  const input = JSON.parse('{"schema":"hq110.residual.input/2","variants":[{"id":"в1","factors":{"__proto__":1,"constructor":"x"}},{"id":"в2","factors":{"__proto__":2,"constructor":"x"}}],"groups":[{"id":"г"}],"observations":[{"id":"н1","group":"г","value":"А"}],"answers":{"в1":{"н1":"А"},"в2":{"н1":"А"}}}');
  const r = analyze(input);
  assert.deepEqual(r.distinguish.factors.map(f => [f.id, f.values, f.pairs, f.never]), [['__proto__', [1, 2], 1, 1], ['constructor', ['x'], 0, 0]]);
  assert.equal(gap(r, 'F:__proto__').kind, 'factor');
});

// ---------- 3. источники ----------

const sourced = () => {
  const input = make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=А'], rows: { в1: 'А Б А' } });
  input.variants[0].sources = ['с1', 'с4'];
  input.observations[0].sources = ['с1'];
  input.observations[1].sources = ['с2'];
  input.observations[2].sources = ['с3'];
  input.sources = ['с7', 'с6', 'с5', 'с4', 'с3', 'с2', 'с1'].map(id => ({ id }));
  input.dismissed = [{ source: 'с5', reason: 'шум' }, { source: 'с6', reason: '   ' }];
  return input;
};

test('источник: не использован, отсеян, отсеян без причины, односторонний', () => {
  const r = analyze(sourced());
  assert.deepEqual(r.sources, {
    given: true,
    total: 7,
    unused: ['с7'],
    dismissed: [{ source: 'с5', reason: 'шум' }],
    noReason: ['с6'],
    linked: true,
    observedOnly: ['с2', 'с3'],
    languageOnly: ['с4'],
    onlyUnexplained: ['с2'],
    unsourced: { variants: [], factors: [], observations: [] },
  });
  assert.equal(gap(r, 'S:с7').kind, 'source');
  assert.equal(gap(r, 'S:с6').kind, 'source-no-reason');
  assert.equal(gap(r, 'S:с5'), undefined);
  assert.equal(gap(r, 'S:с2').kind, 'source-no-rule');
  assert.deepEqual(gap(r, 'S:с3').related, { observations: ['н3'] });
  assert.equal(gap(r, 'S:с4'), undefined); // источник только у языка — список есть, пробела нет
  assert.equal(gap(r, 'S:с1'), undefined);
  assert.equal(r.counts.sources, 7);
  assert.ok(!codes(r).includes('noLanguageSources'));
});

test('источник: отсеянный и замеченный в наблюдениях даёт один пробел, без языка связь не проверяется', () => {
  let input = sourced();
  input.dismissed.push({ source: 'с2' });
  let r = analyze(input);
  assert.deepEqual([r.sources.noReason, r.sources.observedOnly], [['с2', 'с6'], ['с2', 'с3']]);
  assert.deepEqual(r.gaps.filter(g => g.address.source === 'с2').map(g => g.kind), ['source-no-reason']);
  assert.equal(new Set(ids(r.gaps)).size, r.gaps.length);
  input = sourced();
  delete input.variants[0].sources;
  r = analyze(input);
  assert.deepEqual([r.sources.linked, r.sources.observedOnly], [false, ['с1', 'с2', 'с3']]);
  assert.equal(r.gaps.filter(g => g.kind === 'source-no-rule').length, 0);
  assert.ok(codes(r).includes('noLanguageSources'));
});

test('источник: утверждение без источника, отсеянный и использованный, список не задан', () => {
  let input = sourced();
  delete input.variants[0].sources;
  delete input.observations[2].sources;
  input.dismissed.push({ source: 'с1', reason: 'ошибочно' });
  let r = analyze(input);
  assert.deepEqual(r.sources.unsourced, { variants: ['в1'], factors: [], observations: ['н3'] });
  assert.deepEqual(r.issues.filter(i => i.code === 'dismissedUsed').map(i => i.where), ['dismissed.с1']);
  assert.deepEqual(r.sources.unused, ['с3', 'с4', 'с7']);

  input = sourced();
  delete input.sources;
  delete input.dismissed;
  input.observations[0].sources = ['где-то'];
  r = analyze(input);
  assert.equal(r.sources.given, false);
  assert.equal(r.counts.sources, null);
  assert.ok(codes(r).includes('noSources'));
  assert.equal(r.gaps.filter(g => g.id.startsWith('S:')).length, 0);
});

test('источник: контрольное наблюдение использованием не считается', () => {
  const input = make({ obs: ['н1:г=А', 'к1:г=А'], rows: { в1: 'А А' } });
  input.observations[1].control = true;
  input.observations[1].sources = ['с1'];
  input.sources = [{ id: 'с1' }];
  assert.deepEqual(analyze(input).sources.unused, ['с1']);
});

// ---------- 4. независимое наблюдение вне языка ----------

const reader = () => {
  const input = make({ obs: ['н1:г=А', 'н2:г=В', 'н3:г=А', 'н4:г=А', 'н5:г', 'н6:г=В', 'н7:г', 'н8:г=А'], rows: { в1: 'А - Б ? А Б - Б', в2: 'А - Б ? Б Б - ?' } });
  input.language = { id: 'язык', terms: ['А', 'Б'] };
  [0, 1, 2, 3, 4, 6, 7].forEach(i => { input.observations[i].independent = true; input.observations[i].observer = 'читатель'; });
  input.observations[0].terms = ['А'];
  input.observations[1].terms = ['В'];
  input.observations[2].terms = ['А'];
  input.observations[5].terms = ['В'];
  return input;
};

test('вне языка: слово, молчание, иной ответ; внутри, не посчитано, без значения', () => {
  const r = analyze(reader());
  assert.deepEqual(r.outside.list.map(x => [x.id, x.reasons, x.terms, x.observer]), [
    ['н2', ['terms', 'silent'], ['В'], 'читатель'],
    ['н3', ['contradicted'], [], 'читатель'],
    ['н7', ['silent'], [], 'читатель'],
  ]);
  assert.deepEqual([r.outside.vocabulary, r.outside.independent, r.outside.inside, r.outside.uncomputed, r.outside.unvalued], [true, 7, 1, 2, 1]); // н4 никем не посчитано, н8 посчитано не всеми
  assert.deepEqual(r.outside.terms, [{ term: 'В', observations: ['н2', 'н6'] }]);
  assert.equal(gap(r, 'O:н2').kind, 'outside');
  assert.equal(gap(r, 'O:н6'), undefined); // не независимое: остаётся обычным остатком
  assert.ok(gap(r, 'R:н6'));
  assert.deepEqual(gap(r, 'T:В').related, { observations: ['н2', 'н6'] });
  assert.equal(r.counts.independent, 7);
  assert.ok(!codes(r).includes('noIndependent'));
});

test('вне языка: без словаря и без независимых наблюдений', () => {
  const input = reader();
  delete input.language;
  let r = analyze(input);
  assert.deepEqual([r.outside.vocabulary, r.outside.terms], [false, []]);
  assert.deepEqual(r.outside.list.map(x => [x.id, x.reasons]), [['н2', ['silent']], ['н3', ['contradicted']], ['н7', ['silent']]]);
  input.observations.forEach(o => { delete o.independent; });
  r = analyze(input);
  assert.deepEqual([r.outside.independent, r.outside.list], [0, []]);
  assert.ok(codes(r).includes('noIndependent'));
});

// ---------- 5. несущественная подмена ----------

test('подмена: ответ меняется, то отвечает, то молчит, не посчитано, значения разные', () => {
  const input = make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=Б'], rows: { в1: 'А А А', в2: 'А Б А', в3: 'А - А', в4: 'А ? А' } });
  input.twins = [{ id: 'п2', observations: ['н3', 'н1'] }, { id: 'п1', observations: ['н1', 'н2'] }];
  const r = analyze(input);
  assert.deepEqual(r.twins, [
    { id: 'п1', observations: ['н1', 'н2'], stable: 1, hard: ['в2'], soft: ['в3'], unknown: 1, valueDiffers: false },
    { id: 'п2', observations: ['н1', 'н3'], stable: 4, hard: [], soft: [], unknown: 0, valueDiffers: true },
  ]);
  assert.deepEqual(gap(r, 'M:п1').related, { variants: ['в2', 'в3'] });
  assert.match(gap(r, 'M:п2').unknown, /не нейтральна/);
  assert.equal(r.counts.twins, 2);
});

test('подмена: устойчивый набор пробелом не считается, два ответа важнее непосчитанного', () => {
  let input = make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=А'], rows: { в1: 'А А А', в2: '- - -' } });
  input.twins = [{ id: 'п', observations: ['н1', 'н2', 'н3'] }];
  let r = analyze(input);
  assert.deepEqual([r.twins[0].stable, r.twins[0].hard, r.twins[0].soft, r.twins[0].unknown], [2, [], [], 0]);
  assert.equal(gap(r, 'M:п'), undefined);
  input = make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=А'], rows: { в1: 'А Б ?' } });
  input.twins = [{ id: 'п', observations: ['н1', 'н2', 'н3'] }];
  r = analyze(input);
  assert.deepEqual([r.twins[0].hard, r.twins[0].unknown], [['в1'], 0]);
});

// ---------- контроль и ситуации ----------

test('контроль не входит в основной счёт', () => {
  const input = make({ obs: ['н1:г=А', 'к1:г=Б', 'к2:к=В', 'к3:к', 'к4:к=А', 'к5:к=Г'], rows: { в1: 'А Б А А А ?', в2: 'А А А ? А А' } });
  [1, 2, 3, 4, 5].forEach(i => { input.observations[i].control = true; });
  const r = analyze(input);
  assert.deepEqual(r.controls, { total: 5, copies: [], valued: 4, bySome: 2, byNone: 1, undetermined: 1, explained: ['к1', 'к4'] });
  assert.deepEqual([r.counts.observations, r.counts.controls, r.counts.clusters, r.counts.missingAnswers], [1, 5, 1, 0]);
  assert.deepEqual(r.unexplained.total.valued, 1);
  assert.deepEqual(r.distinguish.classes, [['в1', 'в2']]); // различие есть только на контроле
  assert.equal(r.distinguish.complete, true); // непосчитанное на контроле основному счёту не мешает
  assert.equal(r.gaps.length, 1); // только неразличимость двух вариантов; контроль пробелов не даёт
  assert.deepEqual(r.clusters, [{ id: 'г', groups: ['г'], seen: null, fresh: false, unkeyed: 1, observations: 1, controls: 1 }, { id: 'к', groups: ['к'], seen: null, fresh: false, unkeyed: 0, observations: 0, controls: 4 }]);
  assert.deepEqual(ids(r.unexplained.byCluster.map(c => ({ id: c.cluster }))), ['г']);
  assert.ok(!codes(r).includes('emptyGroup'));
});

test('предъявления и точки считаются отдельно, наблюдения без ключа — поштучно', () => {
  const r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т', 'н3:г=А', 'н4:г', 'н5:г=А@у', 'н6:г@ф', 'н7:г=В'], rows: { в1: 'Б Б А А А А Б' } }));
  assert.deepEqual([r.counts.observations, r.counts.valued, r.counts.situations, r.counts.unkeyed], [7, 5, 3, 3]);
  assert.deepEqual(r.unexplained.total.situations, { keyed: { valued: 2, byNone: 1, disputed: 0 }, unkeyed: { valued: 2, byNone: 1 } });
  assert.deepEqual(r.unexplained.list.map(x => x.situation), ['т', 'т', null]);
  assert.deepEqual([r.repeats.keyed, r.repeats.unkeyed, r.repeats.situations, r.repeats.repeated], [4, 3, 3, 1]);
  assert.deepEqual(r.issues.find(i => i.code === 'unkeyed').ids, ['н3', 'н4', 'н7']);
});

// ---------- повторы точек: ключ situation ----------

const freshPair = () => [{ id: 'г1', seen: false }, { id: 'г2', seen: false }];
const twoPoints = (a, b, groups = freshPair()) => {
  const input = make({ obs: ['н1:г1=А', 'н2:г2=А'], rows: { в1: 'А А', в2: 'Б Б' }, groups });
  if (a !== null) input.observations[0].situation = a;
  if (b !== null) input.observations[1].situation = b;
  return analyze(input);
};

test('одна точка в двух группах — одно скопление и одна опора', () => {
  let r = twoPoints('т1', 'т2'); // разные точки: два свежих свидетельства
  assert.deepEqual([r.counts.clusters, r.distinguish.pairs.byHard, r.distinguish.pairs.byFresh, r.repeats.links, r.repeats.repeated], [2, { 2: 1 }, { 2: 1 }, [], 0]);
  r = twoPoints('т', 'т'); // одна точка: свидетельство одно, хотя связь групп не объявлена
  assert.deepEqual([r.counts.clusters, r.distinguish.pairs.byHard, r.distinguish.pairs.byFresh, r.distinguish.pairs.byDeclared, r.distinguish.pairs.weakTotal], [1, { 1: 1 }, { 1: 1 }, { 1: 1 }, 1]);
  assert.deepEqual(r.clusters, [{ id: 'г1', groups: ['г1', 'г2'], seen: false, fresh: true, unkeyed: 0, observations: 2, controls: 0 }]);
  assert.deepEqual(r.repeats.links, [{ situation: 'т', groups: ['г1', 'г2'] }]);
  assert.deepEqual(r.repeats.list, [{ situation: 'т', cluster: 'г1', groups: ['г1', 'г2'], observations: ['н1', 'н2'], conflict: false, sides: [['н1', 'н2']], stable: 2, hard: [], soft: [], unknown: 0 }]);
  assert.deepEqual([r.counts.observations, r.counts.situations, r.unexplained.total.situations.keyed.valued], [2, 1, 1]);
  assert.deepEqual(ids(r.gaps), []);
  r = twoPoints('т', 'т', [{ id: 'г1', seen: true }, { id: 'г2', seen: false }]); // точка уже известна: свежей опоры нет
  assert.deepEqual([r.counts.clusters, r.clusters[0].seen, r.clusters[0].fresh, r.distinguish.pairs.byFresh, r.distinguish.pairs.byDeclared], [1, true, false, { 0: 1 }, { 0: 1 }]);
  assert.deepEqual(r.repeats.fresh, { declared: 0, confirmed: 0, unkeyed: [], known: [] });
  r = twoPoints('т', 'т', [{ id: 'г1' }, { id: 'г2', seen: false }]); // у одной из групп свежесть не заявлена
  assert.deepEqual([r.clusters[0].seen, r.clusters[0].fresh, r.distinguish.pairs.byFresh], [null, false, { 0: 1 }]);
  r = twoPoints('т', 'т', [{ id: 'г1', seen: false }, { id: 'г2', seen: false, dependsOn: ['г1'] }]); // связь уже объявлена: ключ ничего не добавил
  assert.deepEqual([r.counts.clusters, r.repeats.links, r.repeats.repeated], [1, [], 1]);
});

test('ключ связывает группы по цепочке, каждая связь названа', () => {
  const all = names => names.map(id => ({ id, seen: false }));
  let r = analyze(make({
    obs: ['н1:а=А@1', 'н2:б=А@1', 'н3:б=А@2', 'н4:в=А@2', 'н5:г=А@3', 'н6:д=А@9', 'н7:а=А@1'],
    rows: { в1: 'А А А А А А А' },
    groups: all(['д', 'г', 'в', 'б', 'а']),
  }));
  assert.deepEqual(r.clusters.map(c => [c.id, c.groups, c.observations]), [['а', ['а', 'б', 'в'], 5], ['г', ['г'], 1], ['д', ['д'], 1]]);
  assert.deepEqual(r.repeats.links, [{ situation: '1', groups: ['а', 'б'] }, { situation: '2', groups: ['б', 'в'] }]);
  assert.deepEqual(r.repeats.list.map(p => [p.situation, p.cluster, p.groups, p.observations]), [['1', 'а', ['а', 'б'], ['н1', 'н2', 'н7']], ['2', 'а', ['б', 'в'], ['н3', 'н4']]]);
  assert.deepEqual([r.repeats.keyed, r.repeats.situations, r.repeats.repeated, r.repeats.fresh.declared, r.repeats.fresh.confirmed], [7, 4, 2, 3, 3]);
  r = analyze(make({ obs: ['н1:в=А@т', 'н2:а=А@т', 'н3:б=А@т'], rows: { в1: 'А А А' }, groups: all(['в', 'б', 'а']) })); // одна точка в трёх группах
  assert.deepEqual([r.clusters.map(c => [c.id, c.groups]), r.repeats.links], [[['а', ['а', 'б', 'в']]], [{ situation: 'т', groups: ['а', 'б', 'в'] }]]);
  // местная нумерация: в каждой группе свои «1» и «2». Равные ключи заявляют одну точку, поэтому группы слились; связь видна по ключам
  r = analyze(make({ obs: ['н1:г1=А@1', 'н2:г1=А@2', 'н3:г2=А@1', 'н4:г2=А@2', 'н5:г3=А@1', 'н6:г4=А@2'], rows: { в1: 'А А А А А А' }, groups: all(['г1', 'г2', 'г3', 'г4']) }));
  assert.deepEqual([r.counts.clusters, r.repeats.links], [1, [{ situation: '1', groups: ['г1', 'г2', 'г3'] }, { situation: '2', groups: ['г1', 'г2', 'г4'] }]]);
  // ключ — любая непустая строка, в том числе совпадающая со служебным именем
  const odd = make({ obs: ['н1:г1=А', 'н2:г2=А', 'н3:г3=А', 'н4:г1=Б'], rows: { в1: 'А А А А' }, groups: all(['г1', 'г2', 'г3']) });
  ['__proto__', '__proto__', 'constructor', 'constructor'].forEach((k, i) => { odd.observations[i].situation = k; });
  r = analyze(odd);
  assert.deepEqual([r.repeats.links, r.counts.clusters, r.counts.situations, ids(r.gaps)], [[{ situation: '__proto__', groups: ['г1', 'г2'] }, { situation: 'constructor', groups: ['г1', 'г3'] }], 1, 2, ['C:constructor']]);
  // связь через зависимость и через ключ вместе: г2 зависит от г1, ключ добавляет г3
  r = analyze(make({ obs: ['н1:г1=А@т', 'н2:г2=А@т', 'н3:г3=А@т', 'н4:г4=А@у'], rows: { в1: 'А А А А' }, groups: [{ id: 'г1', seen: false }, { id: 'г2', seen: false, dependsOn: ['г1'] }, { id: 'г3', seen: false }, { id: 'г4', seen: false }] }));
  assert.deepEqual([r.clusters.map(c => c.groups), r.repeats.links], [[['г1', 'г2', 'г3'], ['г4']], [{ situation: 'т', groups: ['г1', 'г2', 'г3'] }]]);
});

test('ключ сравнивается буквально: похожие записи не склеиваются, но названы', () => {
  const hint = r => r.issues.filter(i => i.code === 'similarSituations').map(i => [i.where, i.ids]);
  const alike = [
    ['One', 'one'], ['т 1', 'т1'], ['т1', 'т1 '], ['т-1', 'т\u20141'], ['т-01', 'т-1'], ['т007', 'т7'], ['ёж', 'еж'], ['KOT', 'КОТ'], ['сом', 'coм'], ['T1', 'т1'],
    ['\u0439', '\u0438\u0306'], ['т\u200b1', 'т1'], ['\uff54\uff11', 't1'], ['т\t1', 'т1'], ['Хек', 'xek'],
  ];
  for (const [a, b] of alike) {
    const r = twoPoints(a, b);
    assert.notEqual(a, b);
    assert.deepEqual([r.counts.clusters, r.counts.situations, r.repeats.repeated, r.repeats.links, r.distinguish.pairs.byFresh], [2, 2, 0, [], { 2: 1 }], `${JSON.stringify(a)} и ${JSON.stringify(b)}`);
    assert.deepEqual(hint(r), [['situation.' + [a, b].sort()[0], [a, b].sort()]], `${JSON.stringify(a)} и ${JSON.stringify(b)}`);
  }
  for (const [a, b] of [['т-10', 'т-1'], ['т100', 'т10'], ['т1', 'т2'], ['кот', 'kot'], ['т-0', 'т-'], ['а', 'б'], ['т_1', 'т-1']]) assert.deepEqual(hint(twoPoints(a, b)), [], `${a} и ${b}`);
  // известная цена подсказки: группа цифр после точки читается и как часть даты, и как дробная часть.
  // «18.06» и «18.6» — одна дата, «0.05» и «0.5» — разные числа; названы оба случая, счёт от подсказки не зависит
  for (const [a, b] of [['18.06', '18.6'], ['0.05', '0.5']]) {
    const r = twoPoints(a, b);
    assert.deepEqual([r.counts.clusters, r.distinguish.pairs.byFresh, hint(r)], [2, { 2: 1 }, [['situation.' + a, [a, b]]]], `${a} и ${b}`);
  }
  const same = twoPoints('т 1', 'т 1'); // буквально равные ключи — одна точка, подсказки нет
  assert.deepEqual([same.counts.clusters, hint(same)], [1, []]);
  const three = analyze(make({ obs: ['н1:г=А@Т1', 'н2:г=А@т1', 'н3:г=А@т 1', 'н4:г=А@у', 'н5:г=А@У'], rows: { в1: 'А А А А А' } }));
  assert.deepEqual(hint(three), [['situation.Т1', ['Т1', 'т 1', 'т1']], ['situation.У', ['У', 'у']]]);
  assert.match(three.issues.find(i => i.code === 'similarSituations').text, /повод проверить, а не вывод.*не склеивает/);
});

test('без ключа свежесть не подтверждается', () => {
  const groups = [{ id: 'г1', seen: true }, { id: 'г2', seen: false }, { id: 'г3', seen: false }];
  const rows = { в1: 'А А А', в2: 'Б Б Б' };
  const view = r => [r.clusters.map(c => c.fresh), r.distinguish.pairs.byHard, r.distinguish.pairs.byFresh, r.distinguish.pairs.byDeclared, ids(r.gaps.filter(g => g.kind === 'fresh-unconfirmed')), r.repeats.fresh];
  // ключи у всех: обе заявленные свежими группы подтверждены
  assert.deepEqual(view(analyze(make({ obs: ['н1:г1=А@1', 'н2:г2=А@2', 'н3:г3=А@3'], rows, groups }))), [[false, true, true], { 3: 1 }, { 2: 1 }, { 2: 1 }, [], { declared: 2, confirmed: 2, unkeyed: [], known: [] }]);
  // нет ключа в свежей группе: не подтверждена только она
  assert.deepEqual(view(analyze(make({ obs: ['н1:г1=А@1', 'н2:г2=А', 'н3:г3=А@3'], rows, groups }))), [[false, false, true], { 3: 1 }, { 1: 1 }, { 2: 1 }, ['Q:г2'], { declared: 2, confirmed: 1, unkeyed: [{ cluster: 'г2', observations: ['н2'] }], known: [] }]);
  // нет ключа у известного наблюдения: оно может оказаться любой из «свежих» точек — не подтверждена ни одна
  assert.deepEqual(view(analyze(make({ obs: ['н1:г1=А', 'н2:г2=А@2', 'н3:г3=А@3'], rows, groups }))), [[false, false, false], { 3: 1 }, { 0: 1 }, { 2: 1 }, ['Q:г2', 'Q:г3'], { declared: 2, confirmed: 0, unkeyed: [], known: ['н1'] }]);
  // то же, если о свежести группы ничего не сказано
  const silent = [{ id: 'г1' }, { id: 'г2', seen: false }, { id: 'г3', seen: false }];
  assert.deepEqual(view(analyze(make({ obs: ['н1:г1=А', 'н2:г2=А@2', 'н3:г3=А@3'], rows, groups: silent }))), [[false, false, false], { 3: 1 }, { 0: 1 }, { 2: 1 }, ['Q:г2', 'Q:г3'], { declared: 2, confirmed: 0, unkeyed: [], known: ['н1'] }]);
  // ключей нет вовсе
  assert.deepEqual(view(analyze(make({ obs: ['н1:г1=А', 'н2:г2=А', 'н3:г3=А'], rows, groups }))), [[false, false, false], { 3: 1 }, { 0: 1 }, { 2: 1 }, ['Q:г2', 'Q:г3'], { declared: 2, confirmed: 0, unkeyed: [{ cluster: 'г2', observations: ['н2'] }, { cluster: 'г3', observations: ['н3'] }], known: ['н1'] }]);
  // известные наблюдения без ключа перечислены по ID, а не по скоплениям
  assert.deepEqual(analyze(make({ obs: ['н1:б=А', 'н2:а=А', 'н3:в=А@3'], rows, groups: [{ id: 'а', seen: true }, { id: 'б' }, { id: 'в', seen: false }] })).repeats.fresh.known, ['н1', 'н2']);
  // наблюдение без раскрытого значения тоже предъявлено: без ключа оно свежесть не подтверждает
  let r = analyze(make({ obs: ['н1:г1=А@1', 'н2:г2=А@2', 'н3:г3=А@3', 'н4:г2'], rows: { в1: 'А А А А', в2: 'Б Б Б Б' }, groups }));
  assert.deepEqual([r.clusters.map(c => [c.fresh, c.unkeyed]), r.repeats.fresh.unkeyed], [[[false, 0], [false, 1], [true, 0]], [{ cluster: 'г2', observations: ['н4'] }]]);
  // текст и адрес пробела
  r = analyze(make({ obs: ['н1:г1=А', 'н2:г2=А', 'н3:г3=А@3', 'н4:г1=А'], rows: { в1: 'А А А А', в2: 'Б Б Б Б' }, groups, options: { minClusters: 4 } }));
  assert.deepEqual(gap(r, 'Q:г2'), { id: 'Q:г2', kind: 'fresh-unconfirmed', address: { cluster: 'г2' }, unknown: 'свежесть заявлена, но не подтверждена: в самом скоплении наблюдений без ключа: 1; там, где свежесть не заявлена, наблюдений без ключа: 2. Точка без ключа может оказаться повтором уже известной.', related: { observations: ['н2'] } });
  assert.deepEqual(gap(r, 'Q:г3'), { id: 'Q:г3', kind: 'fresh-unconfirmed', address: { cluster: 'г3' }, unknown: 'свежесть заявлена, но не подтверждена: там, где свежесть не заявлена, наблюдений без ключа: 2. Точка без ключа может оказаться повтором уже известной.', related: { observations: [] } });
  assert.deepEqual(r.repeats.fresh, { declared: 2, confirmed: 0, unkeyed: [{ cluster: 'г2', observations: ['н2'] }], known: ['н1', 'н4'] });
  assert.deepEqual(r.distinguish.pairs.weak, [{ a: 'в1', b: 'в2', hard: ['г1', 'г2', 'г3'], soft: [], unknown: [], fresh: 0, declared: 2 }]);
  r = analyze(make({ obs: ['н1:г1=А@1', 'н2:г2=А', 'н3:г3=А@3'], rows, groups, options: { minClusters: 4 } }));
  assert.deepEqual(r.distinguish.pairs.weak, [{ a: 'в1', b: 'в2', hard: ['г1', 'г2', 'г3'], soft: [], unknown: [], fresh: 1, declared: 2 }]);
  assert.match(gap(r, 'Q:г2').unknown, /^свежесть заявлена, но не подтверждена: в самом скоплении наблюдений без ключа: 1\. Точка/);
});

test('разные раскрытые значения у одной точки — отдельная находка, а не «ни одно правило»', () => {
  const rows = { в1: 'А А', в2: 'Б Б' };
  // без ключей это два наблюдения, и каждый вариант опровергнут одним из них
  let r = analyze(make({ obs: ['н1:г=А', 'н2:г=Б'], rows }));
  assert.deepEqual([r.unexplained.variants.noRule, r.unexplained.variants.contradicted, r.unexplained.total.bySome, ids(r.gaps)], [true, 2, 2, ['N', 'N:г']]);
  // с общим ключом: значения спорят между собой, варианты тут ни при чём
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=Б@т'], rows }));
  assert.deepEqual(r.unexplained.variants, { explainAll: 2, neverContradicted: 2, unknown: 0, contradicted: 0, noRule: false });
  assert.deepEqual(r.unexplained.total, { valued: 2, byAll: 0, bySome: 0, byNone: 0, undetermined: 0, disputed: 2, noValue: 0, situations: { keyed: { valued: 1, byNone: 0, disputed: 1 }, unkeyed: { valued: 0, byNone: 0 } } });
  assert.deepEqual(ids(r.gaps), ['C:т']);
  assert.deepEqual(gap(r, 'C:т'), { id: 'C:т', kind: 'conflict', address: { situation: 'т', cluster: 'г', observations: ['н1', 'н2'] }, unknown: 'у одной точки разных раскрытых значений: 2. Либо ключ присвоен разным точкам, либо значение записано неверно. Эти наблюдения отложены: ни объяснёнными, ни необъяснёнными не считаются и вариантов не опровергают.', related: {} });
  assert.deepEqual(r.repeats.list, [{ situation: 'т', cluster: 'г', groups: ['г'], observations: ['н1', 'н2'], conflict: true, sides: [['н1'], ['н2']], stable: 2, hard: [], soft: [], unknown: 0 }]);
  assert.deepEqual([r.repeats.conflicts, r.repeats.unstable, r.counts.unstableAnswers, r.distinguish.complete], [1, 0, 0, true]);
  assert.deepEqual(r.distinguish.pairs.byHard, { 1: 1 }); // ответы остаются ответами: различимость вариантов от спора о значении не зависит
  assert.deepEqual([r.unexplained.byCluster[0].disputed, r.unexplained.byGroup[0].disputed, r.unexplained.byCluster[0].variants.noRule], [2, 2, false]);
  // спор между группами: ключ сначала связывает группы, потом сверяет значения
  r = analyze(make({ obs: ['н1:г1=А@т', 'н2:г2=Б@т'], rows, groups: freshPair() }));
  assert.deepEqual([r.counts.clusters, ids(r.gaps), gap(r, 'C:т').address, r.unexplained.byGroup.map(g => g.disputed)], [1, ['C:т'], { situation: 'т', cluster: 'г1', observations: ['н1', 'н2'] }, [1, 1]]);
  // три предъявления и одно без значения: спорят все раскрытые, какое верно — неизвестно
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т', 'н3:г=Б@т', 'н4:г@т', 'н5:г=А@у'], rows: { в1: 'А А А А А', в2: 'Б Б Б Б Б' } }));
  assert.deepEqual(r.repeats.list.map(p => [p.situation, p.observations, p.conflict, p.sides]), [['т', ['н1', 'н2', 'н3', 'н4'], true, [['н1', 'н2'], ['н3']]]]);
  assert.deepEqual([r.unexplained.total.valued, r.unexplained.total.disputed, r.unexplained.total.noValue, r.unexplained.total.bySome], [4, 3, 1, 1]);
  assert.deepEqual(gap(r, 'C:т').address.observations, ['н1', 'н2', 'н3']);
  assert.deepEqual(r.unexplained.variants, { explainAll: 1, neverContradicted: 1, unknown: 0, contradicted: 1, noRule: false }); // судит только н5
  // одно раскрытое значение и предъявление без значения — спора нет
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г@т'], rows }));
  assert.deepEqual([r.repeats.list[0].conflict, r.repeats.list[0].sides, r.unexplained.total.disputed, gap(r, 'C:т')], [false, [['н1']], 0, undefined]);
  r = analyze(make({ obs: ['н1:г@т', 'н2:г@т'], rows }));
  assert.deepEqual([r.repeats.list[0].conflict, r.repeats.list[0].sides], [false, []]);
  // строка и число — разные значения и здесь
  const typed = make({ obs: ['н1:г@т', 'н2:г@т'], rows });
  typed.observations[0].value = 1;
  typed.observations[1].value = '1';
  assert.deepEqual([analyze(typed).repeats.conflicts, analyze(typed).unexplained.total.disputed], [1, 2]);
  // набор подмен сверяет значения как записаны, спор их не прячет
  const swap = make({ obs: ['н1:г=А@т', 'н2:г=Б@т', 'н3:г=В@у'], rows: { в1: 'А А А' } });
  swap.twins = [{ id: 'п', observations: ['н1', 'н3'] }];
  assert.deepEqual([analyze(swap).twins[0].valueDiffers, ids(analyze(swap).gaps)], [true, ['C:т', 'M:п', 'N', 'N:г', 'R:н3']]);
  // спорное наблюдение не попадает ни в остаток, ни во «вне языка», ни в источники с одним остатком
  const input = make({ obs: ['н1:г=А@т', 'н2:г=Б@т', 'н3:г=А@у'], rows: { в1: 'В В В' } });
  input.sources = [{ id: 'с1' }, { id: 'с2' }];
  input.observations[0].sources = ['с1'];
  input.observations[1].sources = ['с1'];
  input.observations[2].sources = ['с2'];
  input.observations[0].independent = true;
  r = analyze(input);
  assert.deepEqual([r.sources.onlyUnexplained, r.outside.disputed, ids(r.outside.list), ids(r.unexplained.list), r.unexplained.variants.noRule], [['с2'], 1, [], ['н3'], true]);
  input.observations.forEach(o => { delete o.situation; });
  r = analyze(input); // те же строки без ключей
  assert.deepEqual([r.sources.onlyUnexplained, r.outside.disputed, ids(r.outside.list), ids(r.unexplained.list)], [['с1', 'с2'], 0, ['н1'], ['н1', 'н2', 'н3']]);
});

test('вариант отвечает на одну точку по-разному — отдельная находка, а не опровержение', () => {
  // без ключей: в1 опровергнут вторым наблюдением, в2 — обоими
  let r = analyze(make({ obs: ['н1:г=А', 'н2:г=А'], rows: { в1: 'А Б', в2: 'В В' } }));
  assert.deepEqual([r.unexplained.variants.noRule, r.unexplained.variants.contradicted, ids(r.unexplained.list), r.distinguish.pairs.byHard], [true, 2, ['н2'], { 1: 1 }]);
  // с общим ключом: ответ в1 на этой точке не определён
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т'], rows: { в1: 'А Б', в2: 'В В' } }));
  assert.deepEqual(r.unexplained.variants, { explainAll: 0, neverContradicted: 0, unknown: 1, contradicted: 1, noRule: false });
  assert.deepEqual(r.unexplained.total, { valued: 2, byAll: 0, bySome: 0, byNone: 0, undetermined: 2, disputed: 0, noValue: 0, situations: { keyed: { valued: 1, byNone: 0, disputed: 0 }, unkeyed: { valued: 0, byNone: 0 } } });
  assert.deepEqual(r.unexplained.undetermined, [{ id: 'н1', group: 'г', cluster: 'г', missing: 0, unstable: 1 }, { id: 'н2', group: 'г', cluster: 'г', missing: 0, unstable: 1 }]);
  assert.deepEqual(ids(r.gaps), ['A:т', 'U:н1', 'U:н2']);
  assert.deepEqual(gap(r, 'A:т'), { id: 'A:т', kind: 'unstable', address: { situation: 'т', cluster: 'г', observations: ['н1', 'н2'] }, unknown: 'на одной точке ответ меняют вариантов: 1. Либо ключ присвоен разным точкам, либо ответ варианта зависит не только от точки. Такой ответ отложен: он не объясняет, не опровергается и не различает.', related: { variants: ['в1'] } });
  assert.equal(gap(r, 'U:н1').unknown, 'вариантов, отвечающих на эту точку по-разному: 1: вывод невозможен.');
  assert.deepEqual([r.counts.unstableAnswers, r.counts.missingAnswers, r.distinguish.complete, r.repeats.unstable, r.repeats.conflicts], [2, 0, false, 1, 0]);
  assert.deepEqual(r.repeats.list, [{ situation: 'т', cluster: 'г', groups: ['г'], observations: ['н1', 'н2'], conflict: false, sides: [['н1', 'н2']], stable: 1, hard: ['в1'], soft: [], unknown: 0 }]);
  assert.deepEqual(r.distinguish.pairs.weak, [{ a: 'в1', b: 'в2', hard: [], soft: [], unknown: ['г'], fresh: 0, declared: 0 }]); // неопределённый ответ не различает
  assert.deepEqual(r.distinguish.observations.map(o => [o.id, o.distinct, o.abstained, o.missing, o.unstable, o.split]), [['н1', 1, 0, 0, 1, [1]], ['н2', 1, 0, 0, 1, [1]]]);
  assert.ok(!codes(r).includes('missingAnswers'));
  // раньше такая таблица давала «ни одно правило»: каждый вариант расходился с одним из предъявлений
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т'], rows: { в1: 'А Б', в2: 'Б А' } }));
  assert.deepEqual([r.unexplained.variants.noRule, r.unexplained.variants.unknown, gap(r, 'N'), gap(r, 'A:т').related.variants, r.distinguish.classes], [false, 2, undefined, ['в1', 'в2'], [['в1', 'в2']]]);
  assert.equal(gap(r, 'D:в1').unknown, 'раскрытые наблюдения не отличают эти варианты друг от друга (часть ответов на повторных точках не определена).');
  // третий вариант отвечает устойчиво и объясняет: наблюдение объяснено частью вариантов
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т'], rows: { в1: 'А Б', в2: 'В В', в3: 'А А' } }));
  assert.deepEqual([r.unexplained.total.bySome, r.unexplained.total.undetermined, r.unexplained.variants], [2, 0, { explainAll: 1, neverContradicted: 1, unknown: 1, contradicted: 1, noRule: false }]);
  // то отвечает, то воздерживается: тоже не определён
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т'], rows: { в1: 'А -', в2: 'А А' } }));
  assert.deepEqual([r.repeats.list[0].stable, r.repeats.list[0].hard, r.repeats.list[0].soft, r.repeats.list[0].unknown], [1, [], ['в1'], 0]);
  assert.deepEqual([r.unexplained.total.byAll, r.unexplained.total.bySome, r.counts.unstableAnswers], [0, 2, 2]);
  assert.equal(gap(r, 'A:т').unknown, 'на одной точке то отвечают, то воздерживаются вариантов: 1. Либо ключ присвоен разным точкам, либо ответ варианта зависит не только от точки. Такой ответ отложен: он не объясняет, не опровергается и не различает.');
  assert.deepEqual(r.distinguish.observations.map(o => [o.abstained, o.unstable]), [[0, 1], [0, 1]]); // отложенное воздержание воздержанием не считается
  assert.deepEqual(r.distinguish.pairs.weak.map(p => [p.soft, p.unknown]), [[[], ['г']]]);
  // оба вида сразу
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т'], rows: { в3: 'А -', в1: 'А Б', в2: 'А А' } }));
  assert.deepEqual([r.repeats.list[0].hard, r.repeats.list[0].soft, gap(r, 'A:т').related.variants], [['в1'], ['в3'], ['в1', 'в3']]);
  assert.match(gap(r, 'A:т').unknown, /^на одной точке ответ меняют вариантов: 1; то отвечают, то воздерживаются вариантов: 1\. /);
  // посчитано не везде, но посчитанное совпадает: это не разногласие
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т'], rows: { в1: 'А ?', в2: '- -' } }));
  assert.deepEqual([r.repeats.list[0].stable, r.repeats.list[0].unknown, r.repeats.unstable, r.counts.unstableAnswers, r.counts.missingAnswers, gap(r, 'A:т')], [1, 1, 0, 0, 1, undefined]);
  // непосчитанная клетка остаётся непосчитанной
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т', 'н3:г=А@т'], rows: { в1: '? А Б', в2: 'А А А' } }));
  assert.deepEqual(r.distinguish.observations.map(o => [o.missing, o.unstable]), [[1, 0], [0, 1], [0, 1]]);
  assert.deepEqual([r.counts.missingAnswers, r.counts.unstableAnswers, r.unexplained.total.bySome], [1, 2, 3]);
  // на других точках тот же вариант судится как обычно
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=А@т', 'н3:г=А@у'], rows: { в1: 'А Б Б' } }));
  assert.deepEqual([r.unexplained.variants, ids(r.unexplained.list), ids(r.unexplained.undetermined)], [{ explainAll: 0, neverContradicted: 0, unknown: 0, contradicted: 1, noRule: true }, ['н3'], ['н1', 'н2']]);
  // все молчат, но один из молчащих на другом предъявлении отвечает: это не «молчание языка», а неизвестность
  const quiet = make({ obs: ['н1:г=А@т', 'н2:г=А@т'], rows: { в1: '- А', в2: '- -' } });
  quiet.observations[0].independent = true;
  r = analyze(quiet);
  assert.deepEqual([ids(r.outside.list), r.outside.uncomputed, r.outside.inside], [[], 1, 0]);
  quiet.observations.forEach(o => { delete o.situation; });
  assert.deepEqual(ids(analyze(quiet).outside.list), ['н1']);
  // набор подмен смотрит на ответы как они даны: разногласие на точке в него не переносится
  const swap = make({ obs: ['н1:г=А@т', 'н2:г=А@т', 'н3:г=А@у'], rows: { в1: 'А Б А', в2: 'А А А' } });
  swap.twins = [{ id: 'п', observations: ['н1', 'н3'] }];
  r = analyze(swap);
  assert.deepEqual([r.twins, gap(r, 'M:п'), gap(r, 'A:т').related.variants], [[{ id: 'п', observations: ['н1', 'н3'], stable: 2, hard: [], soft: [], unknown: 0, valueDiffers: false }], undefined, ['в1']]);
  // спор о значении и разногласие варианта на одной точке видны оба
  r = analyze(make({ obs: ['н1:г=А@т', 'н2:г=Б@т'], rows: { в1: 'А Б', в2: 'А А' } }));
  assert.deepEqual([ids(r.gaps), r.unexplained.total.disputed, r.unexplained.total.undetermined, r.counts.unstableAnswers], [['A:т', 'C:т'], 2, 0, 2]);
});

const asControl = input => { input.observations.forEach(o => { if (o.id[0] === 'к') o.control = true; }); return input; };

test('граница контроля: контрольное предъявление основного счёта не меняет', () => {
  const groups = [{ id: 'г1', seen: false }, { id: 'г2', seen: false }, { id: 'к', seen: true }];
  const base = () => make({ obs: ['н1:г1=А@т1', 'н2:г2=А@т2', 'к1:к=Б@т1', 'к2:к=Б@т2', 'к3:к=Б'], rows: { в1: 'А А А А А', в2: 'Б Б Б Б Б' }, groups });
  const r = analyze(asControl(base()));
  // контроль лежит в известной группе и несёт ключи обеих точек: групп не связал, свежести не снял, спора о значении не создал
  assert.deepEqual(r.clusters.map(c => [c.id, c.groups, c.fresh, c.observations, c.controls]), [['г1', ['г1'], true, 1, 0], ['г2', ['г2'], true, 1, 0], ['к', ['к'], false, 0, 3]]);
  assert.deepEqual([r.repeats.links, r.repeats.repeated, r.repeats.conflicts, r.unexplained.total.disputed, r.distinguish.pairs.byFresh, r.counts.situations], [[], 0, 0, 0, { 2: 1 }, 2]);
  assert.deepEqual(r.repeats.control, [
    { situation: 'т1', observations: ['к1'], main: ['н1'], copies: [], hard: [], soft: [] },
    { situation: 'т2', observations: ['к2'], main: ['н2'], copies: [], hard: [], soft: [] },
  ]);
  assert.deepEqual(r.controls, { total: 3, copies: [], valued: 3, bySome: 3, byNone: 0, undetermined: 0, explained: ['к1', 'к2', 'к3'] });
  assert.deepEqual(ids(r.gaps), []);
  assert.ok(!codes(r).includes('unkeyed')); // ключ нужен только основным наблюдениям
  // те же строки без пометки контроля — обычные наблюдения: группы связаны, значения спорят, свежести нет
  const plain = analyze(base());
  assert.deepEqual([plain.counts.clusters, plain.clusters[0].seen, plain.repeats.conflicts, plain.unexplained.total.disputed, plain.distinguish.pairs.byFresh, codes(plain).includes('unkeyed')], [1, true, 2, 4, { 0: 1 }, true]);
  // копия: тот же ключ и то же раскрытое значение — наблюдение не выдумано
  const copy = asControl(base());
  copy.observations.find(o => o.id === 'к1').value = 'А';
  let c = analyze(copy);
  assert.deepEqual(c.controls, { total: 3, copies: ['к1'], valued: 2, bySome: 2, byNone: 0, undetermined: 0, explained: ['к2', 'к3'] });
  assert.deepEqual(gap(c, 'P:т1'), { id: 'P:т1', kind: 'control-repeat', address: { situation: 'т1', observations: ['к1'], main: ['н1'] }, unknown: 'контрольных наблюдений с раскрытым значением основной точки: 1; они не выдуманы и в счёт контроля не входят, основной счёт и свежесть от них не меняются.', related: { copies: ['к1'], variants: [] } });
  assert.deepEqual([ids(c.gaps), c.unexplained, c.distinguish, c.clusters], [['P:т1'], r.unexplained, r.distinguish, r.clusters]);
  // вариант отвечает на контрольном предъявлении иначе, чем на основном
  const drift = asControl(base());
  drift.answers['в2']['к1'] = 'В';
  drift.answers['в1']['к2'] = null;
  c = analyze(drift);
  assert.deepEqual(c.repeats.control.map(p => [p.situation, p.hard, p.soft]), [['т1', ['в2'], []], ['т2', [], ['в1']]]);
  assert.deepEqual(c.controls, { total: 3, copies: [], valued: 3, bySome: 2, byNone: 0, undetermined: 1, explained: ['к2', 'к3'] });
  assert.deepEqual([c.unexplained, c.distinguish, c.counts.unstableAnswers, c.repeats.unstable], [r.unexplained, r.distinguish, 0, 0]); // основной счёт тот же
  assert.deepEqual(ids(c.gaps), ['P:т1', 'P:т2']);
  assert.deepEqual([gap(c, 'P:т1').related, gap(c, 'P:т2').related], [{ copies: [], variants: ['в2'] }, { copies: [], variants: ['в1'] }]);
  assert.equal(gap(c, 'P:т1').unknown, 'на контрольном предъявлении ответ меняют вариантов: 1.');
  assert.equal(gap(c, 'P:т2').unknown, 'на контрольном предъявлении то отвечают, то воздерживаются вариантов: 1.');
  // вариант расходится уже между основными предъявлениями: на контроле его ответ тоже не в счёт, а находка одна — A
  const inner = analyze(asControl(make({ obs: ['н1:г=А@т', 'н2:г=А@т', 'к1:к=Б@т'], rows: { в1: 'А Б Б', в2: 'А А А' } })));
  assert.deepEqual([inner.repeats.list[0].hard, inner.repeats.control[0].hard, gap(inner, 'P:т'), inner.controls.bySome, inner.controls.undetermined, ids(inner.gaps)], [['в1'], [], undefined, 0, 1, ['A:т']]);
  const innerSoft = analyze(asControl(make({ obs: ['н1:г=А@т', 'н2:г=А@т', 'к1:к=Б@т'], rows: { в1: 'А - А', в2: 'А А А' } })));
  assert.deepEqual([innerSoft.repeats.list[0].soft, innerSoft.repeats.control[0].soft, gap(innerSoft, 'P:т'), ids(innerSoft.gaps)], [['в1'], [], undefined, ['A:т']]);
  // без раскрытых значений копии нет: сравнивать нечего
  const blank = analyze(asControl(make({ obs: ['н1:г@т', 'к1:к@т', 'к2:к=Б@т'], rows: { в1: 'А А А' } })));
  assert.deepEqual([blank.repeats.control[0].copies, blank.controls.copies, blank.controls.valued], [[], [], 1]);
  // два контрольных предъявления одной точки без основного: значения не сверяются, ответы — сверяются
  const only = analyze(asControl(make({ obs: ['н1:г=А@у', 'к1:к=Б@т', 'к2:к=В@т'], rows: { в1: 'А Б В', в2: 'А Г Г' } })));
  assert.deepEqual(only.repeats.control, [{ situation: 'т', observations: ['к1', 'к2'], main: [], copies: [], hard: ['в1'], soft: [] }]);
  assert.deepEqual([only.controls.bySome, only.controls.byNone, only.controls.undetermined, only.repeats.repeated, only.repeats.conflicts, only.counts.situations], [0, 0, 2, 0, 0, 1]);
  // одно контрольное предъявление с собственным ключом повтором не считается
  const lone = analyze(asControl(make({ obs: ['н1:г=А@у', 'к1:к=Б@т'], rows: { в1: 'А Б' } })));
  assert.deepEqual([lone.repeats.control, lone.controls.bySome], [[], 1]);
  // контроль внутри основной группы, ключ чужой точки: группы не связаны
  const inside = analyze(asControl(make({ obs: ['н1:г1=А@т', 'н2:г2=А@у', 'к1:г2=Б@т'], rows: { в1: 'А А А', в2: 'Б Б Б' }, groups: freshPair() })));
  assert.deepEqual([inside.counts.clusters, inside.repeats.links, inside.distinguish.pairs.byFresh, inside.clusters.map(c => c.controls)], [2, [], { 2: 1 }, [0, 1]]);
  // контроль без ключа в известной группе свежести не мешает, а такое же основное наблюдение — мешает
  const mixed = () => make({ obs: ['н1:г1=А@т', 'к1:г2=Б', 'н2:г2=А@у'], rows: { в1: 'А А А', в2: 'Б Б Б' }, groups: [{ id: 'г1', seen: false }, { id: 'г2', seen: true }] });
  assert.deepEqual([analyze(asControl(mixed())).clusters.map(c => c.fresh), analyze(mixed()).clusters.map(c => c.fresh)], [[true, false], [false, false]]);
});

// ---------- свойства всего модуля ----------

const deepFreeze = x => { if (x && typeof x === 'object') { Object.values(x).forEach(deepFreeze); Object.freeze(x); } return x; };
const reversed = input => {
  const r = { ...input };
  for (const k of ['variants', 'groups', 'observations', 'sources', 'factors', 'twins', 'dismissed']) if (r[k]) r[k] = [...r[k]].reverse();
  r.answers = {};
  for (const v of Object.keys(input.answers).reverse()) {
    r.answers[v] = {};
    for (const o of Object.keys(input.answers[v]).reverse()) r.answers[v][o] = input.answers[v][o];
  }
  return r;
};
const allKeys = (x, out = new Set()) => {
  if (Array.isArray(x)) x.forEach(y => allKeys(y, out));
  else if (x && typeof x === 'object') for (const k of Object.keys(x)) { out.add(k); allKeys(x[k], out); }
  return out;
};
const FORBIDDEN = /best|score|rank|winner|pass|fail|verdict|grade|accept|лучш|зач[её]т|оценк/i;

test('пример: числа сходятся с ручным расчётом', () => {
  const r = analyze(example());
  assert.deepEqual(r.counts, { variants: 4, observations: 15, valued: 15, situations: 10, unkeyed: 1, independent: 2, controls: 4, groups: 6, clusters: 3, factors: 3, sources: 8, twins: 2, missingAnswers: 2, unstableAnswers: 2, gaps: 18, issues: 2 });
  assert.deepEqual(r.clusters.map(c => [c.id, c.groups, c.seen, c.fresh, c.unkeyed, c.observations, c.controls]), [
    ['г1', ['г1', 'г2'], true, false, 0, 4, 0],
    ['г3', ['г3', 'г4'], false, true, 0, 10, 0], // г3 и г4 связал ключ точки
    ['г5', ['г5'], false, false, 1, 1, 0], // свежесть заявлена, но у наблюдения нет ключа
    ['к', ['к'], false, false, 0, 0, 4], // только контроль: в основной счёт не входит, подтверждать нечего
  ]);
  assert.deepEqual(r.unexplained.total, { valued: 15, byAll: 2, bySome: 7, byNone: 3, undetermined: 1, disputed: 2, noValue: 0, situations: { keyed: { valued: 10, byNone: 3, disputed: 1 }, unkeyed: { valued: 1, byNone: 0 } } });
  assert.deepEqual(r.unexplained.list.map(x => [x.id, x.kind, x.answered, x.abstained, x.distinct]), [['н04', 'contradicted', 4, 0, 1], ['н06', 'silent', 0, 4, 0], ['н08', 'silent', 0, 4, 0]]);
  assert.deepEqual(r.unexplained.undetermined, [{ id: 'н07', group: 'г3', cluster: 'г3', missing: 2, unstable: 0 }]);
  assert.deepEqual(r.unexplained.variants, { explainAll: 0, neverContradicted: 0, unknown: 0, contradicted: 4, noRule: true });
  const survived = v => [v.explainAll, v.neverContradicted, v.unknown, v.contradicted, v.noRule];
  assert.deepEqual(r.unexplained.byCluster.map(c => [c.cluster, c.valued, c.byAll, c.bySome, c.byNone, c.undetermined, c.disputed, survived(c.variants)]), [
    ['г1', 4, 1, 2, 1, 0, 0, [0, 0, 0, 4, true]],
    ['г3', 10, 1, 4, 2, 1, 2, [0, 1, 1, 2, false]], // в2 на точке-10 не определён: не опровергнут и не подтверждён
    ['г5', 1, 0, 1, 0, 0, 0, [2, 2, 0, 2, false]],
  ]);
  assert.deepEqual(r.unexplained.byGroup.map(g => [g.group, g.cluster, g.valued, g.byAll, g.bySome, g.byNone, g.undetermined, g.disputed, survived(g.variants)]), [
    ['г1', 'г1', 2, 1, 1, 0, 0, 0, [2, 2, 0, 2, false]],
    ['г2', 'г1', 2, 0, 1, 1, 0, 0, [0, 0, 0, 4, true]],
    ['г3', 'г3', 6, 1, 2, 2, 1, 0, [0, 1, 1, 2, false]],
    ['г4', 'г3', 4, 0, 2, 0, 0, 2, [1, 1, 1, 2, false]],
    ['г5', 'г5', 1, 0, 1, 0, 0, 0, [2, 2, 0, 2, false]],
  ]);
  assert.deepEqual(r.repeats, {
    keyed: 14,
    unkeyed: 1,
    situations: 10,
    repeated: 4,
    conflicts: 1,
    unstable: 1,
    links: [{ situation: 'точка-05', groups: ['г3', 'г4'] }, { situation: 'точка-10', groups: ['г3', 'г4'] }], // точка-02 групп не связывала: г2 уже зависит от г1
    list: [
      { situation: 'точка-02', cluster: 'г1', groups: ['г1', 'г2'], observations: ['н02', 'н03'], conflict: false, sides: [['н02', 'н03']], stable: 4, hard: [], soft: [], unknown: 0 },
      { situation: 'точка-05', cluster: 'г3', groups: ['г3', 'г4'], observations: ['н05', 'н11'], conflict: false, sides: [['н05', 'н11']], stable: 4, hard: [], soft: [], unknown: 0 },
      { situation: 'точка-10', cluster: 'г3', groups: ['г3', 'г4'], observations: ['н10', 'н14'], conflict: false, sides: [['н10', 'н14']], stable: 3, hard: ['в2'], soft: [], unknown: 0 },
      { situation: 'точка-12', cluster: 'г3', groups: ['г4'], observations: ['н12', 'н13'], conflict: true, sides: [['н12'], ['н13']], stable: 4, hard: [], soft: [], unknown: 0 },
    ],
    control: [
      { situation: 'точка-01', observations: ['к04'], main: ['н01'], copies: [], hard: [], soft: [] },
      { situation: 'точка-02', observations: ['к03'], main: ['н02', 'н03'], copies: ['к03'], hard: [], soft: [] },
    ],
    fresh: { declared: 2, confirmed: 1, unkeyed: [{ cluster: 'г5', observations: ['н15'] }], known: [] },
  });
  assert.deepEqual(r.distinguish.classes, [['в1'], ['в2'], ['в3'], ['в4']]);
  assert.equal(r.distinguish.complete, false);
  assert.deepEqual(r.distinguish.pairs.byHard, { 0: 2, 2: 2, 3: 2 });
  assert.deepEqual(r.distinguish.pairs.byFresh, { 0: 4, 1: 2 });
  assert.deepEqual(r.distinguish.pairs.byDeclared, { 0: 2, 1: 2, 2: 2 });
  assert.deepEqual(r.distinguish.pairs.weak, [
    { a: 'в1', b: 'в2', hard: [], soft: [], unknown: ['г3'], fresh: 0, declared: 0 }, // единственное различие было на точке-10, где в2 не определён
    { a: 'в3', b: 'в4', hard: [], soft: ['г3'], unknown: ['г3'], fresh: 0, declared: 0 },
  ]);
  assert.deepEqual(r.distinguish.factors.map(f => [f.id, f.pairs, f.never, f.soft, f.unknown, f.contexts, f.contextsHard, f.depends, f.clusters.map(c => [c.cluster, c.pairs, c.seen, c.fresh]), f.fresh, f.declared]), [
    ['край', 2, 2, 1, 2, 2, 0, false, [], 0, 0],
    ['порог', 2, 0, 0, 0, 2, 2, false, [['г1', 2, true, false], ['г3', 1, false, true], ['г5', 2, false, false]], 1, 2],
    ['счёт', 0, 0, 0, 0, 0, 0, false, [], 0, 0],
  ]);
  assert.deepEqual(r.distinguish.groups.map(g => [g.group, g.observations, g.informative, g.softOnly, g.classes.length]), [['г1', 2, 1, 0, 2], ['г2', 2, 1, 0, 2], ['г3', 6, 1, 1, 4], ['г4', 4, 1, 1, 4], ['г5', 1, 1, 0, 2]]);
  assert.deepEqual(r.distinguish.clusters.map(c => [c.cluster, c.observations, c.informative, c.softOnly, c.classes.length]), [['г1', 4, 2, 0, 2], ['г3', 10, 2, 2, 4], ['г5', 1, 1, 0, 2]]);
  assert.deepEqual(r.distinguish.observations.filter(o => o.unstable).map(o => [o.id, o.distinct, o.unstable, o.split]), [['н10', 2, 1, [2, 1]], ['н14', 2, 1, [2, 1]]]);
  assert.deepEqual([r.sources.unused, r.sources.noReason, r.sources.observedOnly, r.sources.languageOnly, r.sources.onlyUnexplained], [['с7'], ['с6'], ['с4', 'с8'], [], ['с4', 'с8']]);
  assert.deepEqual([r.outside.independent, r.outside.inside, r.outside.uncomputed, r.outside.unvalued, r.outside.disputed], [2, 1, 0, 0, 0]);
  assert.deepEqual(r.outside.list.map(o => [o.id, o.reasons, o.terms]), [['н08', ['terms', 'silent'], ['Г']]]);
  assert.deepEqual(r.twins.map(t => [t.id, t.stable, t.hard, t.soft, t.unknown, t.valueDiffers]), [['п1', 4, [], [], 0, false], ['п2', 3, ['в2'], [], 0, false]]);
  assert.deepEqual(r.controls, { total: 4, copies: ['к03'], valued: 3, bySome: 1, byNone: 2, undetermined: 0, explained: ['к01'] });
  assert.deepEqual(r.gaps.map(g => g.id + ' ' + g.kind), [
    'A:точка-10 unstable', 'C:точка-12 conflict', 'F:край factor', 'M:п2 twin', 'N no-rule', 'N:г1 no-rule-cluster', 'O:н08 outside', 'P:точка-02 control-repeat', 'Q:г5 fresh-unconfirmed',
    'R:н04 unexplained', 'R:н06 unexplained', 'R:н08 unexplained', 'S:с4 source-no-rule', 'S:с6 source-no-reason', 'S:с7 source', 'S:с8 source-no-rule', 'T:Г term', 'U:н07 undetermined',
  ]);
  assert.deepEqual(gap(r, 'A:точка-10'), { id: 'A:точка-10', kind: 'unstable', address: { situation: 'точка-10', cluster: 'г3', observations: ['н10', 'н14'] }, unknown: gap(r, 'A:точка-10').unknown, related: { variants: ['в2'] } });
  assert.deepEqual(gap(r, 'C:точка-12').address, { situation: 'точка-12', cluster: 'г3', observations: ['н12', 'н13'] });
  assert.deepEqual([gap(r, 'P:точка-02').address, gap(r, 'P:точка-02').related], [{ situation: 'точка-02', observations: ['к03'], main: ['н02', 'н03'] }, { copies: ['к03'], variants: [] }]);
  assert.deepEqual([gap(r, 'Q:г5').address, gap(r, 'Q:г5').related], [{ cluster: 'г5' }, { observations: ['н15'] }]);
  assert.deepEqual(r.issues.map(i => [i.code, i.ids]), [['missingAnswers', undefined], ['unkeyed', ['н15']]]);
});

// Сохранённый выход ловит любое изменение примера, поэтому при подмене модуля (mutants.cjs) он отключён:
// нарочные поломки должны ловиться проверками по существу, а не снимком.
if (!swapped) {
  test('пример: сохранённый выход совпадает с расчётом', () => {
    const saved = JSON.parse(fs.readFileSync(path.join(__dirname, 'example.out.json'), 'utf8'));
    assert.deepEqual(analyze(example()), saved);
  });
}

test('перестановка входа не меняет результат', () => {
  assert.deepEqual(analyze(reversed(example())), analyze(example()));
  const odd = example(); // замечания тоже не зависят от порядка: адрес идёт по ID записи
  odd.observations[3].extra = 1;
  odd.observations[7].extra = 1;
  odd.variants[2].extra = 1;
  odd.sources[5].extra = 1;
  odd.dismissed[0].extra = 1;
  odd.twins[1].extra = 1;
  odd.groups[1].extra = 1;
  odd.factors[0].extra = 1;
  const r = analyze(odd);
  assert.deepEqual(r.issues.filter(i => i.code === 'unknownKey').map(i => i.where), ['dismissed.с5.extra', 'factors.порог.extra', 'groups.г2.extra', 'observations.н04.extra', 'observations.н08.extra', 'sources.с6.extra', 'twins.п2.extra', 'variants.в3.extra']);
  assert.deepEqual(analyze(reversed(odd)), r);
});

test('вход не меняется, повтор даёт то же, выход — чистый JSON', () => {
  const input = deepFreeze(example());
  const a = analyze(input);
  const b = analyze(input);
  assert.deepEqual(a, b);
  assert.deepEqual(JSON.parse(JSON.stringify(a)), a);
  assert.equal(a.schema, OUT);
  assert.deepEqual(R.SCHEMA, { input: IN, output: OUT });
});

test('в выходе нет выбора и зачёта', () => {
  const r = analyze(example());
  for (const k of allKeys(r)) assert.doesNotMatch(k, FORBIDDEN, `ключ ${k}`);
  for (const v of Object.values(r.unexplained.variants)) assert.ok(typeof v === 'number' || typeof v === 'boolean');
  for (const c of r.unexplained.byCluster) for (const v of Object.values(c.variants)) assert.ok(typeof v === 'number' || typeof v === 'boolean');
  assert.doesNotMatch(summarize(r), FORBIDDEN);
  // единственный неопровергнутый вариант не называется: есть только его число
  const one = analyze(make({ obs: ['н1:г=А', 'н2:г=А'], rows: { победитель: 'А А', в2: 'Б А', в3: 'А Б' } }));
  assert.deepEqual(one.unexplained.variants, { explainAll: 1, neverContradicted: 1, unknown: 0, contradicted: 2, noRule: false });
  const findings = [one.unexplained, one.gaps, one.outside, one.twins, one.controls, one.issues, one.counts, one.clusters];
  assert.doesNotMatch(JSON.stringify(findings), /победитель/);
  assert.deepEqual(one.distinguish.classes, [['в2'], ['в3'], ['победитель']]); // классы идут по ID, а не по числу совпадений
  assert.deepEqual(one.sources.unsourced.variants, ['в2', 'в3', 'победитель']); // общий перечень, тоже по ID
});

// ---------- точная форма выхода: то, что описано в README, проверяется на каждом результате ----------

class Any { constructor(list) { this.list = list; } }
class MapOf { constructor(shape) { this.shape = shape; } }
class OneOf { constructor(values) { this.values = values; } }
class Opt { constructor(shape) { this.shape = shape; } }
const any = (...list) => new Any(list);
const mapOf = shape => new MapOf(shape);
const oneOf = (...values) => new OneOf(values);
const opt = shape => new Opt(shape);
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const plain = x => x !== null && typeof x === 'object' && !Array.isArray(x);

function conform(shape, x, where) {
  if (shape instanceof Opt) return conform(shape.shape, x, where);
  if (shape instanceof Any) {
    const why = [];
    for (const option of shape.list) {
      try { conform(option, x, where); return; } catch (e) { if (!(e instanceof assert.AssertionError)) throw e; why.push(e.message); }
    }
    assert.fail(`${where}: ни одна форма не подошла (${why.join(' | ')})`);
  }
  if (shape instanceof OneOf) return assert.ok(shape.values.includes(x), `${where}: ${JSON.stringify(x)} вне перечня`);
  if (shape instanceof MapOf) {
    assert.ok(plain(x), `${where}: нужен объект`);
    for (const k of Object.keys(x)) conform(shape.shape, x[k], `${where}.${k}`);
    return;
  }
  if (Array.isArray(shape)) {
    assert.ok(Array.isArray(x), `${where}: нужен список`);
    x.forEach((y, i) => conform(shape[0], y, `${where}[${i}]`));
    return;
  }
  if (shape === 'null') return assert.equal(x, null, `${where}: нужен null`);
  if (shape === 'int') return assert.ok(Number.isInteger(x) && x >= 0, `${where}: нужно целое от 0, получено ${JSON.stringify(x)}`);
  if (typeof shape === 'string') return assert.equal(typeof x, shape, `${where}: нужен тип ${shape}`);
  assert.ok(plain(x), `${where}: нужен объект`);
  for (const k of Object.keys(x)) assert.ok(own(shape, k), `${where}: лишний ключ «${k}»`);
  for (const k of Object.keys(shape)) {
    if (!own(x, k)) { assert.ok(shape[k] instanceof Opt, `${where}: нет ключа «${k}»`); continue; }
    conform(shape[k], x[k], `${where}.${k}`);
  }
}

const ID = 'string';
const SCALAR = any('string', 'number', 'boolean');
const TALLY = { valued: 'int', byAll: 'int', bySome: 'int', byNone: 'int', undetermined: 'int', disputed: 'int' };
const SURVIVE = { explainAll: 'int', neverContradicted: 'int', unknown: 'int', contradicted: 'int', noRule: 'boolean' };
const SPREAD = { observations: 'int', informative: 'int', softOnly: 'int', classes: [[ID]] };
const PLACE = { id: ID, group: ID, cluster: ID };
const UNSOURCED = { variants: [ID], factors: [ID], observations: [ID] };
const GAP = (kind, address, related) => ({ id: 'string', kind: oneOf(kind), address, unknown: 'string', related });
const OUTPUT = {
  schema: oneOf(OUT),
  title: any('string', 'null'),
  language: any('string', 'null'),
  counts: { variants: 'int', observations: 'int', valued: 'int', situations: 'int', unkeyed: 'int', independent: 'int', controls: 'int', groups: 'int', clusters: 'int', factors: 'int', sources: any('int', 'null'), twins: 'int', missingAnswers: 'int', unstableAnswers: 'int', gaps: 'int', issues: 'int' },
  clusters: [{ id: ID, groups: [ID], seen: any('boolean', 'null'), fresh: 'boolean', unkeyed: 'int', observations: 'int', controls: 'int' }],
  unexplained: {
    total: { ...TALLY, noValue: 'int', situations: { keyed: { valued: 'int', byNone: 'int', disputed: 'int' }, unkeyed: { valued: 'int', byNone: 'int' } } },
    byCluster: [{ cluster: ID, ...TALLY, variants: SURVIVE }],
    byGroup: [{ group: ID, cluster: ID, ...TALLY, variants: SURVIVE }],
    list: [{ ...PLACE, kind: oneOf('contradicted', 'silent'), answered: 'int', abstained: 'int', distinct: 'int', situation: any('string', 'null'), sources: [ID] }],
    undetermined: [{ ...PLACE, missing: 'int', unstable: 'int' }],
    variants: SURVIVE,
  },
  distinguish: {
    complete: 'boolean',
    observations: [{ ...PLACE, distinct: 'int', abstained: 'int', missing: 'int', unstable: 'int', split: ['int'], informative: 'boolean', softOnly: 'boolean' }],
    clusters: [{ cluster: ID, ...SPREAD }],
    groups: [{ group: ID, cluster: ID, ...SPREAD }],
    classes: [[ID]],
    pairs: { classes: 'int', total: 'int', min: 'int', byHard: mapOf('int'), byFresh: mapOf('int'), byDeclared: mapOf('int'), weak: [{ a: ID, b: ID, hard: [ID], soft: [ID], unknown: [ID], fresh: 'int', declared: 'int' }], weakTotal: 'int', truncated: 'boolean' },
    factors: [{
      id: ID, origin: any('string', 'null'), fixed: 'boolean', values: [any(SCALAR, 'null')],
      pairs: 'int', never: 'int', soft: 'int', unknown: 'int', contexts: 'int', contextsHard: 'int', depends: 'boolean',
      clusters: [{ cluster: ID, pairs: 'int', seen: any('boolean', 'null'), fresh: 'boolean' }], fresh: 'int', declared: 'int',
      byValues: [{ a: any(SCALAR, 'null'), b: any(SCALAR, 'null'), pairs: 'int', never: 'int', clusters: [ID] }],
    }],
  },
  sources: any(
    { given: oneOf(false), unsourced: UNSOURCED },
    { given: oneOf(true), total: 'int', unused: [ID], dismissed: [{ source: ID, reason: 'string' }], noReason: [ID], linked: 'boolean', observedOnly: [ID], languageOnly: [ID], onlyUnexplained: [ID], unsourced: UNSOURCED },
  ),
  outside: {
    vocabulary: 'boolean', independent: 'int', inside: 'int', uncomputed: 'int', unvalued: 'int', disputed: 'int',
    list: [{ ...PLACE, observer: any('string', 'null'), reasons: [oneOf('terms', 'silent', 'contradicted')], terms: ['string'], sources: [ID] }],
    terms: [{ term: 'string', observations: [ID] }],
  },
  twins: [{ id: ID, observations: [ID], stable: 'int', hard: [ID], soft: [ID], unknown: 'int', valueDiffers: 'boolean' }],
  controls: { total: 'int', copies: [ID], valued: 'int', bySome: 'int', byNone: 'int', undetermined: 'int', explained: [ID] },
  repeats: {
    keyed: 'int', unkeyed: 'int', situations: 'int', repeated: 'int', conflicts: 'int', unstable: 'int',
    links: [{ situation: 'string', groups: [ID] }],
    list: [{ situation: 'string', cluster: ID, groups: [ID], observations: [ID], conflict: 'boolean', sides: [[ID]], stable: 'int', hard: [ID], soft: [ID], unknown: 'int' }],
    control: [{ situation: 'string', observations: [ID], main: [ID], copies: [ID], hard: [ID], soft: [ID] }],
    fresh: { declared: 'int', confirmed: 'int', unkeyed: [{ cluster: ID, observations: [ID] }], known: [ID] },
  },
  gaps: [any(
    GAP('no-rule', {}, {}),
    GAP('no-rule-cluster', { cluster: ID }, {}),
    GAP('unexplained', { observation: ID, group: ID, cluster: ID, sources: [ID] }, {}),
    GAP('undetermined', { observation: ID, group: ID, cluster: ID }, {}),
    GAP('indistinct', { variants: [ID] }, {}),
    GAP('factor', { factor: ID }, { values: [any(SCALAR, 'null')] }),
    GAP('factor-weak', { factor: ID, clusters: [ID] }, { values: [any(SCALAR, 'null')] }),
    GAP('factor-seen', { factor: ID, clusters: [ID] }, { values: [any(SCALAR, 'null')] }),
    GAP('factor-unconfirmed', { factor: ID, clusters: [ID] }, { values: [any(SCALAR, 'null')] }),
    GAP('conflict', { situation: 'string', cluster: ID, observations: [ID] }, {}),
    GAP('unstable', { situation: 'string', cluster: ID, observations: [ID] }, { variants: [ID] }),
    GAP('control-repeat', { situation: 'string', observations: [ID], main: [ID] }, { copies: [ID], variants: [ID] }),
    GAP('fresh-unconfirmed', { cluster: ID }, { observations: [ID] }),
    GAP('fixed', { factor: ID }, { values: [any(SCALAR, 'null')] }),
    GAP('source', { source: ID }, {}),
    GAP('source-no-reason', { source: ID }, {}),
    GAP('source-no-rule', { source: ID }, { observations: [ID] }),
    GAP('outside', { observation: ID, group: ID, cluster: ID, sources: [ID] }, { terms: ['string'] }),
    GAP('term', { term: 'string' }, { observations: [ID] }),
    GAP('twin', { twin: ID, observations: [ID] }, { variants: [ID] }),
  )],
  issues: [{
    code: oneOf('unknownKey', 'emptyGroup', 'missingAnswers', 'mixedFactors', 'sameFactors', 'undeclaredValue', 'fixedVaried', 'noNeighbours', 'noSources', 'noLanguageSources', 'dismissedUsed', 'noIndependent', 'unkeyed', 'similarSituations'),
    where: 'string', text: 'string', ids: opt([ID]),
  }],
};
const GAP_PREFIX = { 'no-rule': 'N', 'no-rule-cluster': 'N:', unexplained: 'R:', undetermined: 'U:', indistinct: 'D:', factor: 'F:', 'factor-weak': 'F:', 'factor-seen': 'F:', 'factor-unconfirmed': 'F:', conflict: 'C:', unstable: 'A:', 'control-repeat': 'P:', 'fresh-unconfirmed': 'Q:', fixed: 'X:', source: 'S:', 'source-no-reason': 'S:', 'source-no-rule': 'S:', outside: 'O:', term: 'T:', twin: 'M:' };

// форма и внутренняя согласованность счётчиков
function wellFormed(r, label) {
  conform(OUTPUT, r, label);
  const t = r.unexplained.total;
  assert.equal(t.byAll + t.bySome + t.byNone + t.undetermined + t.disputed, t.valued, label);
  assert.equal(t.valued + t.noValue, r.counts.observations, label);
  assert.equal(r.unexplained.list.length, t.byNone, label);
  assert.equal(r.unexplained.undetermined.length, t.undetermined, label);
  const v = r.unexplained.variants;
  assert.equal(v.neverContradicted + v.unknown + v.contradicted, r.counts.variants, label);
  assert.ok(v.explainAll <= v.neverContradicted, label);
  for (const part of [r.unexplained.byCluster, r.unexplained.byGroup]) {
    for (const k of Object.keys(TALLY)) assert.equal(part.reduce((n, c) => n + c[k], 0), t[k], `${label}: сумма ${k}`);
    for (const c of part) assert.equal(c.variants.neverContradicted + c.variants.unknown + c.variants.contradicted, r.counts.variants, label);
  }
  assert.equal(r.distinguish.observations.length, r.counts.observations, label);
  assert.equal(r.distinguish.observations.reduce((n, o) => n + o.missing, 0), r.counts.missingAnswers, label);
  assert.equal(r.distinguish.observations.reduce((n, o) => n + o.unstable, 0), r.counts.unstableAnswers, label);
  for (const o of r.distinguish.observations) assert.equal(o.split.reduce((a, b) => a + b, 0) + o.abstained + o.missing + o.unstable, r.counts.variants, label);
  // повторы точек и свежесть
  const x = r.repeats;
  const s = t.situations;
  assert.equal(x.keyed + x.unkeyed, r.counts.observations, label);
  assert.deepEqual([x.unkeyed, x.situations], [r.counts.unkeyed, r.counts.situations], label);
  assert.ok(x.situations <= x.keyed && x.repeated <= x.situations && x.conflicts <= x.repeated && x.unstable <= x.repeated, label);
  assert.ok(s.keyed.valued <= x.situations && s.keyed.byNone + s.keyed.disputed <= s.keyed.valued && s.unkeyed.valued <= x.unkeyed && s.unkeyed.byNone <= s.unkeyed.valued, label);
  assert.equal(s.keyed.disputed, x.conflicts, label);
  assert.equal(x.list.length, x.repeated, label);
  assert.equal(x.list.filter(p => p.conflict).length, x.conflicts, label);
  assert.equal(x.list.filter(p => p.hard.length + p.soft.length > 0).length, x.unstable, label);
  assert.equal(x.list.reduce((n, p) => n + (p.conflict ? p.sides.flat().length : 0), 0), t.disputed, label);
  assert.equal(x.list.reduce((n, p) => n + p.observations.length, 0) - x.list.length, x.keyed - x.situations, label); // лишние предъявления
  const clusterOf = Object.fromEntries(r.clusters.flatMap(c => c.groups.map(g => [g, c.id])));
  for (const p of x.list) {
    assert.equal(p.stable + p.hard.length + p.soft.length + p.unknown, r.counts.variants, label);
    assert.ok(p.observations.length >= 2 && p.groups.length >= 1 && p.groups.length <= p.observations.length, label);
    assert.equal(p.conflict, p.sides.length > 1, label);
    assert.ok(p.sides.flat().every(o => p.observations.includes(o)) && new Set(p.sides.flat()).size === p.sides.flat().length, label);
    assert.ok(p.groups.every(g => clusterOf[g] === p.cluster), `${label}: точка ${p.situation} оказалась в разных скоплениях`);
  }
  for (const l of x.links) {
    assert.ok(l.groups.length >= 2 && new Set(l.groups.map(g => clusterOf[g])).size === 1, label);
    assert.deepEqual(x.list.find(p => p.situation === l.situation).groups, l.groups, label);
  }
  const alive = r.clusters.filter(c => c.observations > 0);
  assert.equal(r.clusters.reduce((n, c) => n + c.unkeyed, 0), x.unkeyed, label);
  assert.equal(alive.filter(c => c.seen === false).length, x.fresh.declared, label);
  assert.equal(r.clusters.filter(c => c.fresh).length, x.fresh.confirmed, label);
  assert.ok(x.fresh.confirmed <= x.fresh.declared, label);
  for (const c of r.clusters) assert.ok(!c.fresh || (c.seen === false && c.unkeyed === 0 && c.observations > 0 && x.fresh.known.length === 0), label);
  assert.equal(x.fresh.known.length, alive.filter(c => c.seen !== false).reduce((n, c) => n + c.unkeyed, 0), label);
  assert.deepEqual(x.fresh.unkeyed.map(u => [u.cluster, u.observations.length]), alive.filter(c => c.seen === false && c.unkeyed > 0).map(c => [c.id, c.unkeyed]), label);
  assert.deepEqual(ids(r.gaps.filter(g => g.kind === 'fresh-unconfirmed')), alive.filter(c => c.seen === false && !c.fresh).map(c => 'Q:' + c.id), label);
  assert.deepEqual(ids(r.gaps.filter(g => g.kind === 'conflict')), x.list.filter(p => p.conflict).map(p => 'C:' + p.situation), label);
  assert.deepEqual(ids(r.gaps.filter(g => g.kind === 'unstable')), x.list.filter(p => p.hard.length + p.soft.length > 0).map(p => 'A:' + p.situation), label);
  assert.deepEqual(ids(r.gaps.filter(g => g.kind === 'control-repeat')), x.control.filter(p => p.copies.length + p.hard.length + p.soft.length > 0).map(p => 'P:' + p.situation), label);
  assert.equal(codes(r).includes('unkeyed'), x.unkeyed > 0, label);
  for (const p of x.control) assert.ok(p.observations.length >= 1 && p.observations.length + p.main.length >= 2 && p.copies.every(o => p.observations.includes(o)), label);
  assert.equal(r.clusters.reduce((n, c) => n + c.observations, 0), r.counts.observations, label);
  assert.equal(r.clusters.reduce((n, c) => n + c.controls, 0), r.counts.controls, label);
  assert.equal(r.clusters.filter(c => c.observations > 0).length, r.counts.clusters, label);
  assert.equal(r.clusters.reduce((n, c) => n + c.groups.length, 0), r.counts.groups, label);
  for (const list of [r.distinguish.classes, ...r.distinguish.clusters.map(c => c.classes), ...r.distinguish.groups.map(g => g.classes)]) {
    assert.equal(list.flat().length, r.counts.variants, label);
    assert.equal(new Set(list.flat()).size, r.counts.variants, label);
  }
  const p = r.distinguish.pairs;
  assert.equal(p.classes, r.distinguish.classes.length, label);
  assert.equal(p.total, p.classes * (p.classes - 1) / 2, label);
  assert.equal(Object.values(p.byHard).reduce((a, b) => a + b, 0), p.total, label);
  assert.equal(Object.values(p.byFresh).reduce((a, b) => a + b, 0), p.total, label);
  assert.equal(Object.values(p.byDeclared).reduce((a, b) => a + b, 0), p.total, label);
  const weighted = map => Object.entries(map).reduce((n, [k, count]) => n + Number(k) * count, 0);
  assert.ok(weighted(p.byFresh) <= weighted(p.byDeclared) && weighted(p.byDeclared) <= weighted(p.byHard), label);
  assert.ok(Object.keys(p.byFresh).every(k => Number(k) <= x.fresh.confirmed) && Object.keys(p.byDeclared).every(k => Number(k) <= x.fresh.declared), label);
  assert.equal(Object.entries(p.byHard).reduce((n, [k, count]) => n + (Number(k) < p.min ? count : 0), 0), p.weakTotal, label);
  assert.equal(p.truncated, p.weak.length < p.weakTotal, label);
  for (const w of p.weak) {
    assert.ok(w.hard.length < p.min && w.fresh <= w.declared && w.declared <= w.hard.length, label);
    assert.ok(!w.soft.some(c => w.hard.includes(c)) && !w.unknown.some(c => w.hard.includes(c)), label);
  }
  for (const f of r.distinguish.factors) {
    assert.ok(f.never <= f.pairs && f.soft <= f.never && f.unknown <= f.never && f.contextsHard <= f.contexts && f.contexts <= f.pairs && f.fresh <= f.declared && f.declared <= f.clusters.length, label);
    assert.deepEqual([f.fresh, f.declared], [f.clusters.filter(c => c.fresh).length, f.clusters.filter(c => c.seen === false).length], label);
    assert.equal(f.byValues.reduce((n, x) => n + x.pairs, 0), f.pairs, label);
    assert.equal(f.byValues.reduce((n, x) => n + x.never, 0), f.never, label);
    assert.equal(f.never === f.pairs, f.clusters.length === 0, label);
  }
  const o = r.outside;
  assert.equal(o.list.length + o.inside + o.uncomputed + o.unvalued + o.disputed, o.independent, label);
  assert.ok(o.disputed <= t.disputed, label);
  assert.equal(o.independent, r.counts.independent, label);
  for (const tw of r.twins) assert.equal(tw.stable + tw.hard.length + tw.soft.length + tw.unknown, r.counts.variants, label);
  const c = r.controls;
  assert.equal(c.bySome + c.byNone + c.undetermined, c.valued, label);
  assert.equal(c.explained.length, c.bySome, label);
  assert.ok(c.valued + c.copies.length <= c.total && c.total === r.counts.controls, label);
  assert.deepEqual(c.copies, x.control.flatMap(p => p.copies).sort(), label);
  assert.ok(!c.copies.some(o => c.explained.includes(o)), label);
  assert.equal(r.counts.gaps, r.gaps.length, label);
  assert.equal(r.counts.issues, r.issues.length, label);
  assert.equal(new Set(ids(r.gaps)).size, r.gaps.length, `${label}: ID пробелов повторяются`);
  assert.deepEqual(ids(r.gaps), [...ids(r.gaps)].sort(), `${label}: пробелы не по порядку ID`);
  for (const g of r.gaps) assert.ok(g.kind === 'no-rule' ? g.id === 'N' : g.id.startsWith(GAP_PREFIX[g.kind]) && g.id.length > GAP_PREFIX[g.kind].length, `${label}: ID ${g.id} для ${g.kind}`);
  assert.equal(r.gaps.filter(g => g.kind === 'unexplained').length, t.byNone, label);
  assert.equal(r.gaps.filter(g => g.kind === 'undetermined').length, t.undetermined, label);
  assert.equal(r.gaps.filter(g => g.kind === 'indistinct').length, r.distinguish.classes.filter(k => k.length > 1).length, label);
  assert.equal(r.gaps.filter(g => g.kind === 'outside').length, o.list.length, label);
  assert.equal(r.gaps.filter(g => g.kind === 'term').length, o.terms.length, label);
  assert.equal(r.gaps.some(g => g.kind === 'no-rule'), v.noRule, label);
  if (r.sources.given) {
    assert.equal(r.gaps.filter(g => g.kind === 'source').length, r.sources.unused.length, label);
    assert.equal(r.gaps.filter(g => g.kind === 'source-no-reason').length, r.sources.noReason.length, label);
    assert.equal(r.sources.total, r.counts.sources, label);
  } else {
    assert.equal(r.counts.sources, null, label);
  }
  assert.equal(r.distinguish.complete, r.counts.missingAnswers === 0 && r.counts.unstableAnswers === 0, label);
}

test('форма выхода точно такая, как описано, и счётчики сходятся между собой', () => {
  wellFormed(analyze(example()), 'пример');
  wellFormed(analyze(make({ obs: ['н1:г=А'], rows: { в1: 'А' } })), 'без источников');
  wellFormed(analyze({ schema: IN, variants: [{ id: 'в1' }], groups: [{ id: 'г' }], observations: [], answers: {} }), 'без наблюдений');
  const fixed = make({ obs: ['н1:г=А', 'н2:г'], rows: { в1: 'А -', в2: 'Б ?', в3: 'Б А' } });
  fixed.factors = [{ id: 'п', fixed: true, values: [1] }];
  fixed.variants.forEach((v, i) => { if (i < 2) v.factors = { п: i + 1 }; });
  fixed.twins = [{ id: 'п', observations: ['н1', 'н2'] }];
  fixed.sources = [{ id: 'с1' }];
  const r = analyze(fixed);
  wellFormed(r, 'закреплённая развилка');
  assert.deepEqual(codes(r), ['fixedVaried', 'mixedFactors', 'missingAnswers', 'noIndependent', 'noLanguageSources', 'undeclaredValue', 'unkeyed'].sort());
  // сама проверка формы не пустая: лишний и пропавший ключ, чужой тип и чужое значение перечня она ловит
  const spoil = change => { const bad = analyze(example()); change(bad); assert.throws(() => conform(OUTPUT, bad, 'порча'), assert.AssertionError); };
  spoil(x => { x.best = 'в1'; });
  spoil(x => { x.unexplained.variants.ids = ['в1']; });
  spoil(x => { delete x.controls.explained; });
  spoil(x => { x.counts.gaps = '14'; });
  spoil(x => { x.gaps[0].kind = 'verdict'; });
  spoil(x => { x.gaps[0].address.extra = 1; });
  spoil(x => { x.unexplained.list[0].kind = 'wrong'; });
  spoil(x => { x.distinguish.pairs.byHard[1] = -1; });
  spoil(x => { x.repeats.list[0].sides = ['н02']; });
  spoil(x => { delete x.repeats.fresh.known; });
  spoil(x => { x.clusters[0].fresh = null; });
});

test('модуль ничего не подключает и ничего не читает', () => {
  const src = fs.readFileSync(path.join(__dirname, 'residual.cjs'), 'utf8');
  for (const word of ['require(', 'import ', 'import(', 'process.', 'globalThis', 'fetch(', 'eval(', 'Function(', 'Date', 'Math.random']) assert.ok(!src.includes(word), `в residual.cjs есть «${word}»`);
  const cli = fs.readFileSync(path.join(__dirname, 'cli.cjs'), 'utf8');
  assert.deepEqual([...cli.matchAll(/require\('([^']+)'\)/g)].map(m => m[1]), ['node:fs', './residual.cjs']);
});

test('сводка словами', () => {
  const s = summarize(analyze(example()));
  assert.equal(s.split('\n').length, 11); // десять строк и завершающий перевод строки
  assert.match(s, /наблюдений 15 \(с раскрытым значением 15; точек с ключом 10, наблюдений без ключа 1\), скоплений 3/);
  assert.match(s, /не объясняет ни один вариант: 3; вывод невозможен: 1; раскрытое значение спорно: 2; ни одно правило: да/);
  assert.match(s, /повторы: точек с несколькими предъявлениями 4; ключ соединил несвязанные группы: 2; разные раскрытые значения у одной точки: 1; вариант отвечает на одну точку по-разному: 1; свежих скоплений заявлено 2, подтверждено 1/);
  assert.match(s, /пар классов, различимых меньше чем в 2 скоплениях: 2 из 6/);
  assert.match(s, /не различаются нигде — край; меньше чем в 2 скоплениях — нет; только в известных — нет; свежесть не подтверждена — нет/);
  assert.match(s, /скоплений, где все варианты отвечают одинаково: 0 из 3/);
  assert.match(s, /без связанного правила 2/);
  assert.match(s, /контроль: объяснено хотя бы одним вариантом 1 из 3; не выдуманы, повторяют основную точку: 1/);
  assert.match(s, /пробелов 18, замечаний ко входу 2\n$/);
  const bare = summarize(analyze(make({ obs: ['н1:г=А'], rows: { в1: 'А', в2: 'А' } })));
  assert.match(bare, /источники: список не задан/);
  assert.match(bare, /ни одно правило: нет/);
  assert.match(bare, /скоплений, где все варианты отвечают одинаково: 1 из 1/);
  assert.match(bare, /свежих скоплений заявлено 0, подтверждено 0/);
  const unconfirmed = withFactors(square({ в1: 'А А', в2: 'А А', в3: 'Б Б', в4: 'Б Б' }, false));
  assert.match(summarize(analyze(unconfirmed)), /только в известных — нет; свежесть не подтверждена — п; /);
  assert.match(s, /вне языка: 1 из 2 независимых/);
});

test('ID пробелов не зависят от посторонних добавлений', () => {
  const before = analyze(example());
  const input = example();
  input.groups.push({ id: 'г9', seen: false });
  input.observations.push({ id: 'н99', group: 'г9', value: 'А', sources: ['с1'], terms: ['А'], situation: 'точка-99' });
  for (const v of Object.keys(input.answers)) input.answers[v]['н99'] = 'А';
  const after = analyze(input);
  assert.deepEqual(after.gaps, before.gaps);
  delete input.observations[input.observations.length - 1].situation; // без ключа добавление уже не постороннее: появляется свой пробел
  assert.deepEqual(ids(analyze(input).gaps).filter(id => !ids(before.gaps).includes(id)), ['Q:г9']);
});

test('неизвестные ключи попадают в замечания, счёт идёт', () => {
  const input = make({ obs: ['н1:г=А'], rows: { в1: 'А' } });
  input.dismised = [];
  input.observations[0].valeu = 'Б';
  input.observations[0].note = 'пометка разрешена';
  input.variants[0].note = 'пометка разрешена';
  input.variants[0].score = 1;
  input.groups[0].note = 'пометка разрешена';
  input.options = { minCluster: 3 };
  const r = analyze(input);
  assert.deepEqual(r.issues.filter(i => i.code === 'unknownKey').map(i => i.where), ['input.dismised', 'observations.н1.valeu', 'options.minCluster', 'variants.в1.score']);
  assert.equal(r.counts.issues, r.issues.length);
});

test('ошибки входа останавливают счёт', () => {
  const ok = () => make({ obs: ['н1:г=А', 'н2:г=А'], rows: { в1: 'А А', в2: 'А Б' } });
  const bad = (code, change) => throws(() => { const input = ok(); const other = change(input); analyze(other === undefined ? input : other); }, code);
  bad('type', () => null);
  bad('type', () => []);
  bad('schema', i => { i.schema = 'hq110.residual.input/3'; });
  bad('schema', i => { i.schema = 'hq110.residual.input/1'; }); // прежняя версия: ключи точек значили другое
  bad('schema', i => { delete i.schema; });
  assert.throws(() => analyze({ ...ok(), schema: 'hq110.residual.input/1' }), /input\/2.*с версии 2 равные ключи situation означают одну точку/);
  assert.throws(() => analyze({ ...ok(), schema: 'hq110.residual.input/3' }), e => /input\/2»$/.test(e.message));
  bad('type', i => { i.observations[0].situation = ''; });
  bad('type', i => { i.observations[0].situation = 7; });
  bad('required', i => { delete i.variants; });
  bad('required', i => { i.variants = []; });
  bad('required', i => { delete i.groups; });
  bad('required', i => { delete i.observations; });
  bad('required', i => { delete i.answers; });
  bad('type', i => { i.answers = []; });
  bad('type', i => { i.answers = null; });
  bad('type', i => { i.variants = {}; });
  bad('type', i => { i.variants[0] = 'в1'; });
  bad('id', i => { delete i.variants[0].id; });
  bad('id', i => { i.observations[0].id = ''; });
  bad('duplicate', i => { i.variants[1].id = 'в1'; });
  bad('duplicate', i => { i.observations[1].id = 'н1'; });
  bad('duplicate', i => { i.groups.push({ id: 'г' }); });
  bad('unknownGroup', i => { i.observations[0].group = 'нет'; });
  bad('unknownGroup', i => { i.groups[0].dependsOn = ['нет']; });
  bad('unknownVariant', i => { i.answers['в9'] = {}; });
  bad('unknownObservation', i => { i.answers['в1']['н9'] = 'А'; });
  bad('type', i => { i.answers['в1'] = 'А'; });
  bad('type', i => { i.answers['в1']['н1'] = { a: 1 }; });
  bad('type', i => { i.answers['в1']['н1'] = NaN; });
  bad('type', i => { i.observations[0].value = null; });
  bad('type', i => { i.observations[0].value = ['А']; });
  bad('type', i => { i.observations[0].independent = 'да'; });
  bad('type', i => { i.observations[0].terms = 'А'; });
  bad('type', i => { i.groups[0].seen = 0; });
  bad('type', i => { i.variants[0].factors = { п: null }; });
  bad('type', i => { i.factors = [{ id: 'п', values: [[1]] }]; });
  bad('type', i => { i.language = { terms: [1] }; });
  bad('type', i => { i.options = []; });
  bad('option', i => { i.options = { minClusters: 0 }; });
  bad('option', i => { i.options = { minClusters: 1.5 }; });
  bad('option', i => { i.options = { maxPairs: -1 }; });
  bad('unknownFactor', i => { i.factors = [{ id: 'п' }]; i.variants[0].factors = { к: 1 }; });
  bad('unknownSource', i => { i.sources = [{ id: 'с1' }]; i.observations[0].sources = ['с2']; });
  bad('unknownSource', i => { i.sources = [{ id: 'с1' }]; i.variants[0].sources = ['с2']; });
  bad('unknownSource', i => { i.sources = [{ id: 'с1' }]; i.factors = [{ id: 'п', sources: ['с2'] }]; });
  bad('unknownSource', i => { i.sources = [{ id: 'с1' }]; i.dismissed = [{ source: 'с2', reason: 'x' }]; });
  bad('duplicate', i => { i.sources = [{ id: 'с1' }]; i.dismissed = [{ source: 'с1', reason: 'x' }, { source: 'с1', reason: 'y' }]; });
  bad('dismissedWithoutSources', i => { i.dismissed = [{ source: 'с1', reason: 'x' }]; });
  bad('type', i => { i.twins = [{ id: 'п', observations: ['н1'] }]; });
  bad('type', i => { i.twins = [{ id: 'п', observations: ['н1', 'н1'] }]; });
  bad('unknownObservation', i => { i.twins = [{ id: 'п', observations: ['н1', 'н9'] }]; });
  bad('twinControl', i => { i.observations[1].control = true; i.twins = [{ id: 'п', observations: ['н1', 'н2'] }]; });
  assert.equal(analyze(ok()).schema, OUT); // сам образец верен
});

test('пустые края: нет наблюдений, один вариант, пустая группа', () => {
  let r = analyze({ schema: IN, variants: [{ id: 'в1' }], groups: [{ id: 'г' }], observations: [], answers: {} });
  assert.deepEqual([r.counts.observations, r.counts.clusters, r.distinguish.classes, r.distinguish.pairs.total, r.unexplained.variants.noRule], [0, 0, [['в1']], 0, false]);
  assert.ok(codes(r).includes('emptyGroup'));
  r = analyze(make({ obs: ['н1:г=А'], rows: { в1: '?' } }));
  assert.deepEqual([r.unexplained.total.undetermined, r.unexplained.variants.unknown], [1, 1]);
  r = analyze({ schema: IN, variants: [{ id: 'в1' }, { id: 'в2' }], groups: [{ id: 'г' }], observations: [{ id: 'н1', group: 'г', value: 'А' }], answers: {} }); // строк ответов нет вовсе
  assert.deepEqual([r.counts.missingAnswers, r.distinguish.classes, r.unexplained.total.undetermined], [2, [['в1', 'в2']], 1]);
  assert.match(gap(r, 'D:в1').unknown, /не посчитана/);
});

// ---------- второй счёт другим способом на случайных таблицах ----------

function lcg(seed) {
  let s = seed >>> 0;
  return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
}

function randomInput(rand) {
  const pick = n => Math.floor(rand() * n);
  const nV = 1 + pick(5);
  const nG = 1 + pick(4);
  const nO = pick(11);
  const letters = ['А', 'Б', 'В'];
  const groups = [];
  const fresh = rand() < 0.3; // часть таблиц целиком из свежих групп: иначе подтверждённая свежесть почти не встречается
  for (let g = 0; g < nG; g++) {
    const rec = { id: 'г' + g };
    const roll = rand();
    if (fresh || roll >= 0.66) rec.seen = false;
    else if (roll < 0.33) rec.seen = true;
    if (g > 0 && rand() < 0.35) rec.dependsOn = ['г' + pick(g)];
    groups.push(rec);
  }
  // ключи точек: у части таблиц их нет вовсе, у части они есть у всех наблюдений, у части — только в группах,
  // заявленных свежими, у остальных — вперемешку
  const keys = rand();
  const declared = Object.fromEntries(groups.map(g => [g.id, g.seen === false]));
  const pool = 2 + pick(2 * nO + 2);
  const observations = [];
  const first = {}; // первое предъявление каждой точки
  for (let o = 0; o < nO; o++) {
    const rec = { id: 'н' + o, group: 'г' + pick(nG) };
    if (rand() < 0.8) rec.value = letters[pick(3)];
    if (rand() < 0.25) rec.independent = true;
    if (rand() < 0.18) rec.control = true;
    if (rand() < 0.7) rec.sources = ['с' + pick(4)];
    if (keys >= 0.15 && (keys < 0.45 || (keys < 0.65 ? declared[rec.group] : rand() < 0.7))) {
      const used = Object.keys(first);
      rec.situation = rec.control && used.length && rand() < 0.5 ? used[pick(used.length)] : 'т' + pick(pool); // контроль часто берёт уже предъявленную точку
      if (first[rec.situation] === undefined) first[rec.situation] = rec;
      else if (rand() < (rec.control ? 0.3 : 0.7)) { // повторное предъявление чаще всего несёт то же раскрытое значение; контрольное — реже
        if (first[rec.situation].value === undefined) delete rec.value;
        else rec.value = first[rec.situation].value;
      }
    }
    observations.push(rec);
  }
  const variants = [];
  const useFactors = nV <= 4 && rand() < 0.7;
  for (let v = 0; v < nV; v++) {
    const rec = { id: 'в' + v };
    if (useFactors) rec.factors = { п: v & 1, к: (v >> 1) & 1 };
    if (rand() < 0.5) rec.sources = ['с' + pick(4)];
    variants.push(rec);
  }
  const answers = {};
  for (const v of variants) {
    answers[v.id] = {};
    for (const o of observations) {
      const earlier = o.situation === undefined ? o : first[o.situation];
      if (earlier !== o && rand() < (o.control ? 0.55 : 0.8)) { // на повторном предъявлении вариант чаще всего отвечает так же
        if (Object.prototype.hasOwnProperty.call(answers[v.id], earlier.id)) answers[v.id][o.id] = answers[v.id][earlier.id];
        continue;
      }
      const roll = rand();
      if (roll < 0.1) continue;
      answers[v.id][o.id] = roll < 0.28 ? null : letters[pick(3)];
    }
  }
  const input = { schema: IN, variants, groups, observations, answers, sources: [0, 1, 2, 3, 4, 5].map(i => ({ id: 'с' + i })) };
  if (rand() < 0.5) input.dismissed = [rand() < 0.5 ? { source: 'с' + pick(6), reason: 'шум' } : { source: 'с' + pick(6) }];
  const plain = observations.filter(o => !o.control).map(o => o.id);
  if (plain.length >= 2 && rand() < 0.6) {
    const a = pick(plain.length);
    const b = (a + 1 + pick(plain.length - 1)) % plain.length;
    const third = pick(plain.length);
    input.twins = [{ id: 'п', observations: third !== a && third !== b && rand() < 0.4 ? [plain[a], plain[b], plain[third]] : [plain[a], plain[b]] }];
  }
  return input;
}

// Намеренно другой способ: по сырым значениям и ID, без меток, обходом в ширину и попарным сравнением.
// Общее с модулем у этого счёта одно — прочтение правил; ошибку самого прочтения он не ловит.
function naive(input) {
  const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const ans = (v, o) => (own(input.answers, v) && own(input.answers[v], o) ? input.answers[v][o] : undefined);
  const vs = input.variants.map(v => v.id).sort();
  const rec = Object.fromEntries(input.observations.map(o => [o.id, o]));
  const obs = input.observations.filter(o => !o.control).map(o => o.id).sort();
  const ctl = input.observations.filter(o => o.control).map(o => o.id).sort();
  const sorted = set => [...set].sort();
  const keyOf = o => (own(rec[o], 'situation') ? rec[o].situation : undefined);
  const hasValue = o => own(rec[o], 'value');
  const sameIn = (o, pool) => (keyOf(o) === undefined ? [o] : pool.filter(p => keyOf(p) === keyOf(o))); // предъявления той же точки
  const varies = (v, list) => new Set(list.map(p => ans(v, p)).filter(x => x !== undefined)).size > 1; // посчитанные ответы на одной точке разные

  // основной счёт: ответ не определён, если на основных предъявлениях точки он разный
  const LOST = { lost: true };
  const eff = (v, o) => (ans(v, o) !== undefined && varies(v, sameIn(o, obs)) ? LOST : ans(v, o));
  const blind = x => x === undefined || x === LOST;
  const says = x => !blind(x) && x !== null;
  const disputed = obs.filter(o => hasValue(o) && sameIn(o, obs).some(p => hasValue(p) && rec[p].value !== rec[o].value));
  const judged = obs.filter(o => hasValue(o) && !disputed.includes(o));

  const none = judged.filter(o => vs.every(v => !blind(eff(v, o)) && eff(v, o) !== rec[o].value));
  const undetermined = judged.filter(o => vs.every(v => eff(v, o) !== rec[o].value) && vs.some(v => blind(eff(v, o))));
  const noRule = vs.every(v => judged.some(o => says(eff(v, o)) && eff(v, o) !== rec[o].value));

  const classes = [];
  for (const v of vs) {
    const home = classes.find(c => obs.every(o => eff(c[0], o) === eff(v, o)));
    if (home) home.push(v);
    else classes.push([v]);
  }

  // скопления: обход в ширину по объявленным зависимостям и по общим ключам основных наблюдений
  const names = input.groups.map(g => g.id).sort();
  const rootsBy = edges => {
    const next = Object.fromEntries(names.map(g => [g, new Set()]));
    for (const [x, y] of edges) { next[x].add(y); next[y].add(x); }
    const root = {};
    for (const g of names) {
      if (own(root, g)) continue;
      const queue = [g];
      root[g] = g;
      while (queue.length) for (const n of next[queue.shift()]) if (!own(root, n)) { root[n] = g; queue.push(n); }
    }
    return root;
  };
  const declaredEdges = input.groups.flatMap(g => (g.dependsOn || []).map(d => [g.id, d]));
  const keyEdges = [];
  for (const x of obs) for (const y of obs) if (keyOf(x) !== undefined && keyOf(x) === keyOf(y)) keyEdges.push([rec[x].group, rec[y].group]);
  const apart = rootsBy(declaredEdges);
  const root = rootsBy([...declaredEdges, ...keyEdges]);
  const clusters = {};
  for (const g of names) (clusters[root[g]] = clusters[root[g]] || []).push(g);
  const at = o => root[rec[o].group];

  // свежесть: заявлена всеми группами скопления; подтверждена, если без ключа нет ни одного наблюдения ни в нём, ни там, где она не заявлена
  const group = Object.fromEntries(input.groups.map(g => [g.id, g]));
  const alive = Object.keys(clusters).filter(c => obs.some(o => at(o) === c));
  const declared = c => clusters[c].every(g => group[g].seen === false);
  const keyless = c => obs.filter(o => at(o) === c && keyOf(o) === undefined);
  const known = alive.filter(c => !declared(c)).flatMap(keyless).sort();
  const confirmed = c => declared(c) && keyless(c).length === 0 && known.length === 0;
  const fresh = Object.fromEntries(alive.map(c => [c, confirmed(c)]));

  const hardIn = (a, b) => new Set(obs.filter(o => says(eff(a, o)) && says(eff(b, o)) && eff(a, o) !== eff(b, o)).map(at));
  const byHard = {};
  const byFresh = {};
  const byDeclared = {};
  const weak = [];
  for (let i = 0; i < classes.length; i++) for (let j = i + 1; j < classes.length; j++) {
    const a = classes[i][0];
    const b = classes[j][0];
    const hard = hardIn(a, b);
    const nFresh = [...hard].filter(confirmed).length;
    const nDeclared = [...hard].filter(declared).length;
    byHard[hard.size] = (byHard[hard.size] || 0) + 1;
    byFresh[nFresh] = (byFresh[nFresh] || 0) + 1;
    byDeclared[nDeclared] = (byDeclared[nDeclared] || 0) + 1;
    if (hard.size >= 2) continue;
    const soft = new Set(obs.filter(o => (eff(a, o) === null && says(eff(b, o))) || (says(eff(a, o)) && eff(b, o) === null)).map(at));
    const unknown = new Set(obs.filter(o => blind(eff(a, o)) || blind(eff(b, o))).map(at));
    weak.push({ a, b, hard: sorted(hard), soft: sorted(soft).filter(c => !hard.has(c)), unknown: sorted(unknown).filter(c => !hard.has(c)), fresh: nFresh, declared: nDeclared });
  }
  weak.sort((x, y) => x.hard.length - y.hard.length || (x.a < y.a ? -1 : x.a > y.a ? 1 : x.b < y.b ? -1 : 1));

  const noneByGroup = {};
  const disputedByGroup = {};
  for (const g of names) {
    if (!obs.some(o => rec[o].group === g)) continue;
    noneByGroup[g] = none.filter(o => rec[o].group === g).length;
    disputedByGroup[g] = disputed.filter(o => rec[o].group === g).length;
  }

  // повторы: точки с двумя и более основными предъявлениями
  const unsteady = list => {
    const hard = [];
    const soft = [];
    for (const v of vs) {
      const got = list.map(o => ans(v, o));
      const distinct = new Set(got.filter(x => x !== undefined && x !== null)).size;
      if (distinct >= 2) hard.push(v);
      else if (distinct === 1 && got.includes(null)) soft.push(v);
    }
    return { hard, soft };
  };
  const allKeys = sorted(new Set(input.observations.filter(o => own(o, 'situation')).map(o => o.situation)));
  const points = [];
  const links = [];
  const crossing = [];
  const copies = [];
  for (const k of allKeys) {
    const inMain = obs.filter(o => keyOf(o) === k);
    const inControl = ctl.filter(o => keyOf(o) === k);
    const groupsOf = sorted(new Set(inMain.map(o => rec[o].group)));
    if (new Set(groupsOf.map(g => apart[g])).size > 1) links.push({ situation: k, groups: groupsOf });
    const own2 = inMain.length >= 2 ? unsteady(inMain) : { hard: [], soft: [] };
    if (inMain.length >= 2) {
      points.push({ situation: k, cluster: at(inMain[0]), observations: inMain, conflict: new Set(inMain.filter(hasValue).map(o => rec[o].value)).size > 1, ...own2 });
    }
    if (inControl.length >= 1 && inMain.length + inControl.length >= 2) {
      const both = unsteady([...inMain, ...inControl]);
      const already = [...own2.hard, ...own2.soft];
      const same = inControl.filter(o => hasValue(o) && inMain.some(p => hasValue(p) && rec[p].value === rec[o].value));
      copies.push(...same);
      crossing.push({ situation: k, observations: inControl, main: inMain, copies: same, hard: both.hard.filter(v => !already.includes(v)), soft: both.soft.filter(v => !already.includes(v)) });
    }
  }

  // контроль: ответ варианта не в счёт, если на всех предъявлениях точки, основных и контрольных, он разный
  const effC = (v, o) => (ans(v, o) !== undefined && varies(v, sameIn(o, [...obs, ...ctl])) ? LOST : ans(v, o));
  const counted = ctl.filter(o => hasValue(o) && !copies.includes(o));
  const control = {
    copies: sorted(copies),
    bySome: counted.filter(o => vs.some(v => effC(v, o) === rec[o].value)),
    byNone: counted.filter(o => vs.every(v => !blind(effC(v, o)) && effC(v, o) !== rec[o].value)).length,
    undetermined: counted.filter(o => vs.every(v => effC(v, o) !== rec[o].value) && vs.some(v => blind(effC(v, o)))).length,
    lost: counted.filter(o => vs.some(v => effC(v, o) === LOST)).length, // контрольных наблюдений, где чей-то ответ отложен
  };

  const twins = (input.twins || []).map(t => {
    const { hard, soft } = unsteady(t.observations);
    return { id: t.id, hard, soft };
  });

  const undecided = [];
  const maps = input.variants.filter(v => v.factors);
  if (maps.length) {
    for (const f of [...new Set(maps.flatMap(v => Object.keys(v.factors)))].sort()) {
      let pairs = 0;
      let hard = 0;
      for (const a of maps) for (const b of maps) {
        if (a.id >= b.id || a.factors[f] === b.factors[f]) continue;
        if (Object.keys(a.factors).some(k => k !== f && a.factors[k] !== b.factors[k])) continue;
        pairs++;
        if (hardIn(a.id, b.id).size) hard++;
      }
      if (pairs && !hard) undecided.push(f);
    }
  }

  const usedSources = new Set();
  const ruleSources = new Set();
  for (const v of input.variants) for (const s of v.sources || []) { usedSources.add(s); ruleSources.add(s); }
  for (const o of obs) for (const s of rec[o].sources || []) usedSources.add(s);
  const thrown = new Set((input.dismissed || []).map(d => d.source));
  const unused = input.sources.map(s => s.id).filter(s => !usedSources.has(s) && !thrown.has(s)).sort();
  const noRuleSources = ruleSources.size
    ? input.sources.map(s => s.id).filter(s => !ruleSources.has(s) && !thrown.has(s) && obs.some(o => (rec[o].sources || []).includes(s))).sort()
    : [];
  const onlyUnexplained = input.sources.map(s => s.id).filter(s => {
    const cited = judged.filter(o => (rec[o].sources || []).includes(s));
    return cited.length > 0 && cited.every(o => none.includes(o));
  }).sort();

  const outside = obs.filter(o => rec[o].independent && vs.every(v => !blind(eff(v, o))) && (vs.every(v => eff(v, o) === null) || (judged.includes(o) && vs.every(v => eff(v, o) !== rec[o].value))));

  return { none, undetermined, disputed, noRule, classes, clusters, fresh, known, byHard, byFresh, byDeclared, weak, noneByGroup, disputedByGroup, points, links, crossing, control, twins, undecided, unused, noRuleSources, onlyUnexplained, outside };
}

// Граница контроля: то же без контрольных наблюдений. Основная часть результата обязана совпасть.
const withoutControls = input => {
  const gone = new Set(input.observations.filter(o => o.control).map(o => o.id));
  const answers = {};
  for (const v of Object.keys(input.answers)) {
    answers[v] = {};
    for (const o of Object.keys(input.answers[v])) if (!gone.has(o)) answers[v][o] = input.answers[v][o];
  }
  return { ...input, observations: input.observations.filter(o => !o.control), answers };
};
const mainPart = r => {
  const { control, ...repeats } = r.repeats;
  return {
    clusters: r.clusters.map(({ controls, ...c }) => c),
    unexplained: r.unexplained,
    distinguish: r.distinguish,
    sources: r.sources,
    outside: r.outside,
    twins: r.twins,
    repeats,
    gaps: r.gaps.filter(g => g.kind !== 'control-repeat'),
    issues: r.issues.filter(i => i.code !== 'emptyGroup' && i.code !== 'similarSituations'), // группа из одного контроля пустеет; подсказка о ключах смотрит и на контрольные
  };
};

test('граница контроля на примере и на порче: без контрольных наблюдений основной счёт тот же', () => {
  const r = analyze(example());
  assert.deepEqual(mainPart(analyze(withoutControls(example()))), mainPart(r));
  assert.equal(analyze(withoutControls(example())).counts.controls, 0);
  // сама сверка не пустая: основное наблюдение, выданное за контрольное, счёт меняет
  const moved = example();
  moved.observations.find(o => o.id === 'к04').control = false;
  assert.notDeepEqual(mainPart(analyze(moved)), mainPart(r));
});

test('второй счёт другим способом: 600 случайных выдуманных таблиц', () => {
  const rand = lcg(20270102);
  let withGaps = 0;
  const hit = {}; // сколько таблиц задели каждую ветку: второй счёт не должен быть пустым
  const mark = (name, yes) => { if (yes) hit[name] = (hit[name] || 0) + 1; };
  const total = 600;
  for (let n = 0; n < total; n++) {
    const input = randomInput(rand);
    const r = analyze(input);
    const x = naive(input);
    const label = `таблица ${n}`;
    assert.deepEqual(ids(r.unexplained.list), x.none, label);
    assert.deepEqual(ids(r.unexplained.undetermined), x.undetermined, label);
    assert.equal(r.unexplained.total.disputed, x.disputed.length, label);
    assert.equal(r.unexplained.variants.noRule, x.noRule, label);
    assert.deepEqual(r.distinguish.classes, x.classes, label);
    assert.deepEqual(Object.fromEntries(r.clusters.map(c => [c.id, c.groups])), x.clusters, label);
    assert.deepEqual(Object.fromEntries(r.clusters.filter(c => c.observations > 0).map(c => [c.id, c.fresh])), x.fresh, label);
    assert.deepEqual(r.repeats.fresh.known, x.known, label);
    assert.deepEqual(r.distinguish.pairs.byHard, x.byHard, label);
    assert.deepEqual(r.distinguish.pairs.byFresh, x.byFresh, label);
    assert.deepEqual(r.distinguish.pairs.byDeclared, x.byDeclared, label);
    assert.deepEqual(r.distinguish.pairs.weak, x.weak, label);
    assert.deepEqual(Object.fromEntries(r.unexplained.byGroup.map(g => [g.group, g.byNone])), x.noneByGroup, label);
    assert.deepEqual(Object.fromEntries(r.unexplained.byGroup.map(g => [g.group, g.disputed])), x.disputedByGroup, label);
    assert.deepEqual(r.repeats.list.map(p => ({ situation: p.situation, cluster: p.cluster, observations: p.observations, conflict: p.conflict, hard: p.hard, soft: p.soft })), x.points, label);
    assert.deepEqual(r.repeats.links, x.links, label);
    assert.deepEqual(r.repeats.control, x.crossing, label);
    assert.deepEqual([r.controls.copies, r.controls.explained, r.controls.byNone, r.controls.undetermined], [x.control.copies, x.control.bySome, x.control.byNone, x.control.undetermined], label);
    assert.deepEqual(r.twins.map(t => ({ id: t.id, hard: t.hard, soft: t.soft })), x.twins, label);
    assert.deepEqual(r.gaps.filter(g => g.kind === 'source-no-rule').map(g => g.address.source), x.noRuleSources, label);
    assert.deepEqual(r.gaps.filter(g => g.kind === 'factor').map(g => g.address.factor), x.undecided, label);
    assert.deepEqual(r.sources.unused, x.unused, label);
    assert.deepEqual(r.sources.onlyUnexplained, x.onlyUnexplained, label);
    assert.deepEqual(ids(r.outside.list), x.outside, label);
    assert.deepEqual(analyze(reversed(input)), r, label);
    assert.deepEqual(mainPart(analyze(withoutControls(input))), mainPart(r), `${label}: контроль изменил основной счёт`);
    for (const k of allKeys(r)) assert.doesNotMatch(k, FORBIDDEN, label);
    wellFormed(r, label);
    if (r.gaps.length) withGaps++;
    const weight = map => Object.entries(map).reduce((sum, [k, count]) => sum + Number(k) * count, 0);
    mark('остаток', x.none.length);
    mark('вывод невозможен', x.undetermined.length);
    mark('вывод невозможен из-за разногласия варианта', r.unexplained.undetermined.some(u => u.unstable > 0 && u.missing === 0));
    mark('ни одно правило', x.noRule);
    mark('хотя бы один вариант не опровергнут', !x.noRule && r.unexplained.total.valued > 0);
    mark('неразличимые варианты', x.classes.some(k => k.length > 1));
    mark('слитые группы', Object.values(x.clusters).some(k => k.length > 1));
    mark('пара мягко', x.weak.some(p => p.soft.length));
    mark('пара неизвестно', x.weak.some(p => p.unknown.length));
    mark('мягко и неизвестно в одном скоплении', x.weak.some(p => p.soft.some(k => p.unknown.includes(k))));
    mark('подмена жёстко', x.twins.some(t => t.hard.length));
    mark('подмена мягко', x.twins.some(t => t.soft.length));
    mark('развилка без различия', x.undecided.length);
    mark('источник без правила', x.noRuleSources.length);
    mark('источник только с остатком', x.onlyUnexplained.length);
    mark('отсеян и использован', r.issues.some(i => i.code === 'dismissedUsed'));
    mark('вне языка', x.outside.length);
    mark('контроль', r.controls.total);
    mark('повтор точки', x.points.length);
    mark('повтор без спора и разногласий', x.points.some(p => !p.conflict && !p.hard.length && !p.soft.length));
    mark('ключ связал группы', x.links.length);
    mark('спор о значении', x.points.some(p => p.conflict));
    mark('вариант меняет ответ на точке', x.points.some(p => p.hard.length));
    mark('вариант то отвечает, то воздерживается на точке', x.points.some(p => p.soft.length));
    mark('свежесть подтверждена', Object.values(x.fresh).some(Boolean));
    mark('свежесть заявлена, но не подтверждена', r.repeats.fresh.declared > r.repeats.fresh.confirmed);
    mark('известное наблюдение без ключа сняло свежесть', x.known.length > 0 && r.repeats.fresh.declared > 0 && r.repeats.fresh.unkeyed.length < r.repeats.fresh.declared);
    mark('подтверждённая свежая опора у пары', weight(x.byFresh) > 0);
    mark('заявленных свежих опор больше, чем подтверждённых', weight(x.byDeclared) > weight(x.byFresh));
    mark('контрольное предъявление точки', x.crossing.length);
    mark('копия в контроле', x.control.copies.length);
    mark('расхождение ответа на контроле', x.crossing.some(p => p.hard.length || p.soft.length));
    mark('ответ на контроле не в счёт', x.control.lost);
  }
  if (process.env.RESIDUAL_HITS) process.stdout.write(JSON.stringify(hit, null, 1) + '\n');
  assert.ok(withGaps > total / 2, `случайные таблицы должны давать пробелы, дали ${withGaps}`);
  for (const name of [
    'остаток', 'вывод невозможен', 'вывод невозможен из-за разногласия варианта', 'ни одно правило', 'хотя бы один вариант не опровергнут', 'неразличимые варианты', 'слитые группы',
    'пара мягко', 'пара неизвестно', 'мягко и неизвестно в одном скоплении', 'подмена жёстко', 'подмена мягко', 'развилка без различия', 'источник без правила', 'источник только с остатком',
    'отсеян и использован', 'вне языка', 'контроль', 'повтор точки', 'повтор без спора и разногласий', 'ключ связал группы', 'спор о значении', 'вариант меняет ответ на точке',
    'вариант то отвечает, то воздерживается на точке', 'свежесть подтверждена', 'свежесть заявлена, но не подтверждена', 'известное наблюдение без ключа сняло свежесть',
    'подтверждённая свежая опора у пары', 'заявленных свежих опор больше, чем подтверждённых', 'контрольное предъявление точки', 'копия в контроле', 'расхождение ответа на контроле', 'ответ на контроле не в счёт',
  ]) {
    assert.ok((hit[name] || 0) >= 20, `ветка «${name}» задета ${hit[name] || 0} раз из ${total}`);
  }
});

// ---------- командная строка ----------

if (!swapped) {
  const cli = path.join(__dirname, 'cli.cjs');
  const run = (args, input) => spawnSync(process.execPath, [cli, ...args], { encoding: 'utf8', input });
  const tmp = name => path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'residual-')), name);

  test('командная строка: выход совпадает с сохранённым, код 0 при любых находках', () => {
    const out = run([path.join(__dirname, 'example.json')]);
    assert.equal(out.status, 0);
    assert.equal(out.stdout, fs.readFileSync(path.join(__dirname, 'example.out.json'), 'utf8'));
    assert.ok(JSON.parse(out.stdout).gaps.length > 0);
    const text = run([path.join(__dirname, 'example.json'), '--text']);
    assert.equal(text.status, 0);
    assert.equal(text.stdout, summarize(analyze(example())));
  });

  test('командная строка: стандартный ввод, метка BOM, запись в файл', () => {
    const body = fs.readFileSync(path.join(__dirname, 'example.json'), 'utf8');
    const piped = run(['-'], '\uFEFF' + body);
    assert.equal(piped.status, 0);
    assert.deepEqual(JSON.parse(piped.stdout), analyze(example()));
    const file = tmp('out.json');
    const saved = run([path.join(__dirname, 'example.json'), '--out', file]);
    assert.deepEqual([saved.status, saved.stdout], [0, '']);
    assert.deepEqual(JSON.parse(fs.readFileSync(file, 'utf8')), analyze(example()));
  });

  test('командная строка: неверный вход — код 2, нет файла или неверный вызов — код 1', () => {
    const file = tmp('bad.json');
    fs.writeFileSync(file, JSON.stringify({ schema: IN, variants: [] }));
    const bad = run([file]);
    assert.equal(bad.status, 2);
    assert.match(bad.stderr, /ошибка входа \[required\]/);
    assert.equal(bad.stdout, '');
    assert.equal(run([file + '.нет']).status, 1);
    fs.writeFileSync(file, '{не json');
    assert.equal(run([file]).status, 1);
    assert.equal(run([]).status, 1);
    assert.equal(run(['--unknown', file]).status, 1);
    assert.equal(run([file, file]).status, 1);
  });
}

// ---------- запуск ----------

let failed = 0;
for (const [name, fn] of tests) {
  try {
    fn();
  } catch (e) {
    failed++;
    process.stdout.write(`НЕ ПРОШЛО · ${name}\n${e.stack || e}\n`);
  }
}
process.stdout.write(`${tests.length - failed} из ${tests.length} проверок прошли\n`);
process.exitCode = failed ? 1 : 0;

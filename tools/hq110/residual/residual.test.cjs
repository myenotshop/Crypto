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
const IN = 'hq110.residual.input/1';
const example = () => JSON.parse(fs.readFileSync(path.join(__dirname, 'example.json'), 'utf8'));

const tests = [];
const test = (name, fn) => tests.push([name, fn]);

// Таблица словами. obs: 'н1:г1=А' (значение необязательно). rows: {в1: 'А Б - ?'}: «-» воздержался, «?» не посчитано.
function make({ obs, rows, groups, ...rest }) {
  const observations = obs.map(s => {
    const m = /^([^:=]+):([^=]+)(?:=(.*))?$/.exec(s);
    const o = { id: m[1], group: m[2] };
    if (m[3] !== undefined) o.value = m[3];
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
  assert.deepEqual(r.unexplained.total, { valued: 4, byAll: 1, bySome: 1, byNone: 2, undetermined: 0, noValue: 0, situations: { valued: 4, byNone: 2 } });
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
  assert.deepEqual(r.unexplained.undetermined, [{ id: 'н1', group: 'г', cluster: 'г', missing: 1 }]);
  assert.equal(gap(r, 'U:н1').kind, 'undetermined');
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
  });
  let p = analyze(input).distinguish.pairs;
  assert.deepEqual([p.classes, p.total, p.min, p.weakTotal, p.truncated], [5, 10, 2, 6, false]);
  assert.deepEqual(p.byHard, { 0: 3, 1: 3, 2: 3, 3: 1 });
  assert.deepEqual(p.byFresh, { 0: 3, 1: 5, 2: 2 });
  assert.deepEqual(p.weak, [
    { a: 'в1', b: 'в3', hard: [], soft: ['г2'], unknown: [], fresh: 0 },
    { a: 'в1', b: 'в4', hard: [], soft: [], unknown: ['г3'], fresh: 0 },
    { a: 'в3', b: 'в4', hard: [], soft: ['г2'], unknown: ['г3'], fresh: 0 },
    { a: 'в1', b: 'в2', hard: ['г1'], soft: [], unknown: [], fresh: 1 },
    { a: 'в2', b: 'в3', hard: ['г1'], soft: ['г2'], unknown: [], fresh: 1 },
    { a: 'в2', b: 'в4', hard: ['г1'], soft: [], unknown: ['г3'], fresh: 1 },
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
  assert.deepEqual(weak({ в1: 'А А А', в2: '- ? А' }), [{ a: 'в1', b: 'в2', hard: [], soft: ['г'], unknown: ['г'], fresh: 0 }]);
  assert.deepEqual(weak({ в1: 'А А А', в2: '- ? Б' }), [{ a: 'в1', b: 'в2', hard: ['г'], soft: [], unknown: [], fresh: 0 }]);
  assert.deepEqual(weak({ в1: '- А А', в2: '? А А' }), [{ a: 'в1', b: 'в2', hard: [], soft: [], unknown: ['г'], fresh: 0 }]); // воздержался против непосчитанного — неизвестно
  assert.deepEqual(weak({ в1: '- А А', в2: '- А А', в3: 'А А А' }), [{ a: 'в1', b: 'в3', hard: [], soft: ['г'], unknown: [], fresh: 0 }]);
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
    { id: 'н1', group: 'г', cluster: 'г', distinct: 2, abstained: 1, missing: 1, split: [2, 1], informative: true, softOnly: false },
    { id: 'н2', group: 'г', cluster: 'г', distinct: 1, abstained: 1, missing: 0, split: [4], informative: false, softOnly: true },
    { id: 'н3', group: 'г', cluster: 'г', distinct: 1, abstained: 0, missing: 0, split: [5], informative: false, softOnly: false },
    { id: 'н4', group: 'г', cluster: 'г', distinct: 3, abstained: 0, missing: 0, split: [2, 2, 1], informative: true, softOnly: false }, // расклад по убыванию, а не по порядку вариантов
  ]);
  assert.deepEqual(r.distinguish.clusters.map(c => [c.cluster, c.observations, c.informative, c.softOnly]), [['г', 4, 2, 1]]);
});

test('классы внутри скопления отличаются от общих', () => {
  const r = analyze(make({ obs: ['н1:г1=А', 'н2:г2=А'], rows: { в1: 'А А', в2: 'А Б', в3: 'Б Б' } }));
  assert.deepEqual(r.distinguish.classes, [['в1'], ['в2'], ['в3']]);
  assert.deepEqual(r.distinguish.clusters.map(c => c.classes), [[['в1', 'в2'], ['в3']], [['в1'], ['в2', 'в3']]]);
});

const square = rows => make({
  obs: ['н1:г1=А', 'н2:г2=А'],
  rows,
  groups: [{ id: 'г1', seen: true }, { id: 'г2', seen: false }],
  factors: [{ id: 'п', origin: 'договорённость', values: [1, 2] }, { id: 'к', values: ['x', 'y'] }],
});
const withFactors = input => {
  const maps = { в1: { п: 1, к: 'x' }, в2: { п: 1, к: 'y' }, в3: { п: 2, к: 'x' }, в4: { п: 2, к: 'y' } };
  input.variants.forEach(v => { v.factors = maps[v.id]; });
  return input;
};

test('развилка: не различается нигде, различается в одном известном скоплении', () => {
  const r = analyze(withFactors(square({ в1: 'А А', в2: 'А А', в3: 'Б А', в4: 'Б А' })));
  const [k, p] = r.distinguish.factors;
  assert.deepEqual(k, { id: 'к', origin: null, fixed: false, values: ['x', 'y'], pairs: 2, never: 2, soft: 0, unknown: 0, contexts: 2, contextsHard: 0, depends: false, clusters: [], fresh: 0, byValues: [{ a: 'x', b: 'y', pairs: 2, never: 2, clusters: [] }] });
  assert.deepEqual(p, { id: 'п', origin: 'договорённость', fixed: false, values: [1, 2], pairs: 2, never: 0, soft: 0, unknown: 0, contexts: 2, contextsHard: 2, depends: false, clusters: [{ cluster: 'г1', pairs: 2, seen: true }], fresh: 0, byValues: [{ a: 1, b: 2, pairs: 2, never: 0, clusters: ['г1'] }] });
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
  assert.deepEqual(k.clusters, [{ cluster: 'г2', pairs: 1, seen: false }]);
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
  const input = JSON.parse('{"schema":"hq110.residual.input/1","variants":[{"id":"в1","factors":{"__proto__":1,"constructor":"x"}},{"id":"в2","factors":{"__proto__":2,"constructor":"x"}}],"groups":[{"id":"г"}],"observations":[{"id":"н1","group":"г","value":"А"}],"answers":{"в1":{"н1":"А"},"в2":{"н1":"А"}}}');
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
  assert.deepEqual(r.controls, { total: 5, valued: 4, bySome: 2, byNone: 1, undetermined: 1, explained: ['к1', 'к4'] });
  assert.deepEqual([r.counts.observations, r.counts.controls, r.counts.clusters, r.counts.missingAnswers], [1, 5, 1, 0]);
  assert.deepEqual(r.unexplained.total.valued, 1);
  assert.deepEqual(r.distinguish.classes, [['в1', 'в2']]); // различие есть только на контроле
  assert.equal(r.distinguish.complete, true); // непосчитанное на контроле основному счёту не мешает
  assert.equal(r.gaps.length, 1); // только неразличимость двух вариантов; контроль пробелов не даёт
  assert.deepEqual(r.clusters, [{ id: 'г', groups: ['г'], seen: null, observations: 1, controls: 1 }, { id: 'к', groups: ['к'], seen: null, observations: 0, controls: 4 }]);
  assert.deepEqual(ids(r.unexplained.byCluster.map(c => ({ id: c.cluster }))), ['г']);
  assert.ok(!codes(r).includes('emptyGroup'));
});

test('предъявления и ситуации считаются отдельно', () => {
  const input = make({ obs: ['н1:г=А', 'н2:г=А', 'н3:г=А', 'н4:г'], rows: { в1: 'Б Б А А' } });
  input.observations[0].situation = 'сит';
  input.observations[1].situation = 'сит';
  const r = analyze(input);
  assert.deepEqual([r.counts.observations, r.counts.situations], [4, 3]);
  assert.deepEqual(r.unexplained.total.situations, { valued: 2, byNone: 1 });
  assert.deepEqual(r.unexplained.list.map(x => x.situation), ['сит', 'сит']);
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
  assert.deepEqual(r.unexplained.total, { valued: 10, byAll: 2, bySome: 4, byNone: 3, undetermined: 1, noValue: 0, situations: { valued: 9, byNone: 3 } });
  assert.deepEqual(r.unexplained.variants, { explainAll: 0, neverContradicted: 0, unknown: 0, contradicted: 4, noRule: true });
  assert.deepEqual(r.unexplained.byCluster.map(c => [c.cluster, c.byNone, c.undetermined, c.variants.neverContradicted, c.variants.noRule]), [['г1', 1, 0, 0, true], ['г3', 2, 1, 1, false]]);
  assert.deepEqual(r.distinguish.classes, [['в1'], ['в2'], ['в3'], ['в4']]);
  assert.deepEqual(r.distinguish.pairs.byHard, { 0: 1, 1: 3, 2: 2 });
  assert.deepEqual(r.distinguish.pairs.weak.map(p => [p.a, p.b, p.hard, p.soft, p.unknown, p.fresh]), [
    ['в3', 'в4', [], ['г3'], ['г3'], 0],
    ['в1', 'в2', ['г3'], [], [], 1],
    ['в2', 'в3', ['г1'], [], ['г3'], 0],
    ['в2', 'в4', ['г1'], ['г3'], ['г3'], 0],
  ]);
  assert.deepEqual(r.distinguish.factors.map(f => [f.id, f.pairs, f.never, f.soft, f.unknown, f.contexts, f.contextsHard, f.depends, f.clusters.map(c => c.cluster), f.fresh]), [
    ['край', 2, 1, 1, 1, 2, 1, true, ['г3'], 1],
    ['порог', 2, 0, 0, 0, 2, 2, false, ['г1', 'г3'], 1],
    ['счёт', 0, 0, 0, 0, 0, 0, false, [], 0],
  ]);
  assert.deepEqual(r.unexplained.byGroup.map(g => [g.group, g.cluster, g.valued, g.byNone, g.undetermined, g.variants.noRule]), [['г1', 'г1', 2, 0, 0, false], ['г2', 'г1', 2, 1, 0, true], ['г3', 'г3', 6, 2, 1, false]]);
  assert.deepEqual(r.distinguish.groups.map(g => [g.group, g.observations, g.informative, g.softOnly, g.classes.length]), [['г1', 2, 1, 0, 2], ['г2', 2, 1, 0, 2], ['г3', 6, 1, 1, 4]]);
  assert.deepEqual(r.distinguish.clusters.map(c => [c.cluster, c.observations, c.informative, c.softOnly, c.classes.length]), [['г1', 4, 2, 0, 2], ['г3', 6, 1, 1, 4]]);
  assert.deepEqual([r.sources.unused, r.sources.noReason, r.sources.observedOnly, r.sources.languageOnly, r.sources.onlyUnexplained], [['с7'], ['с6'], ['с4', 'с8'], [], ['с4', 'с8']]);
  assert.deepEqual(r.outside.list.map(o => [o.id, o.reasons, o.terms]), [['н08', ['terms', 'silent'], ['Г']]]);
  assert.deepEqual(r.twins.map(t => [t.id, t.stable, t.hard, t.soft, t.valueDiffers]), [['п1', 4, [], [], false], ['п2', 3, ['в2'], [], false]]);
  assert.deepEqual(r.controls, { total: 2, valued: 2, bySome: 1, byNone: 1, undetermined: 0, explained: ['к01'] });
  assert.deepEqual(r.gaps.map(g => g.id + ' ' + g.kind), ['F:край factor-weak', 'M:п2 twin', 'N no-rule', 'N:г1 no-rule-cluster', 'O:н08 outside', 'R:н04 unexplained', 'R:н06 unexplained', 'R:н08 unexplained', 'S:с4 source-no-rule', 'S:с6 source-no-reason', 'S:с7 source', 'S:с8 source-no-rule', 'T:Г term', 'U:н07 undetermined']);
  assert.deepEqual(codes(r), ['missingAnswers']);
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
  assert.equal(a.schema, 'hq110.residual.output/1');
  assert.deepEqual(R.SCHEMA, { input: IN, output: 'hq110.residual.output/1' });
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
const TALLY = { valued: 'int', byAll: 'int', bySome: 'int', byNone: 'int', undetermined: 'int' };
const SURVIVE = { explainAll: 'int', neverContradicted: 'int', unknown: 'int', contradicted: 'int', noRule: 'boolean' };
const SPREAD = { observations: 'int', informative: 'int', softOnly: 'int', classes: [[ID]] };
const PLACE = { id: ID, group: ID, cluster: ID };
const UNSOURCED = { variants: [ID], factors: [ID], observations: [ID] };
const GAP = (kind, address, related) => ({ id: 'string', kind: oneOf(kind), address, unknown: 'string', related });
const OUTPUT = {
  schema: oneOf('hq110.residual.output/1'),
  title: any('string', 'null'),
  language: any('string', 'null'),
  counts: { variants: 'int', observations: 'int', valued: 'int', situations: 'int', independent: 'int', controls: 'int', groups: 'int', clusters: 'int', factors: 'int', sources: any('int', 'null'), twins: 'int', missingAnswers: 'int', gaps: 'int', issues: 'int' },
  clusters: [{ id: ID, groups: [ID], seen: any('boolean', 'null'), observations: 'int', controls: 'int' }],
  unexplained: {
    total: { ...TALLY, noValue: 'int', situations: { valued: 'int', byNone: 'int' } },
    byCluster: [{ cluster: ID, ...TALLY, variants: SURVIVE }],
    byGroup: [{ group: ID, cluster: ID, ...TALLY, variants: SURVIVE }],
    list: [{ ...PLACE, kind: oneOf('contradicted', 'silent'), answered: 'int', abstained: 'int', distinct: 'int', situation: any('string', 'null'), sources: [ID] }],
    undetermined: [{ ...PLACE, missing: 'int' }],
    variants: SURVIVE,
  },
  distinguish: {
    complete: 'boolean',
    observations: [{ ...PLACE, distinct: 'int', abstained: 'int', missing: 'int', split: ['int'], informative: 'boolean', softOnly: 'boolean' }],
    clusters: [{ cluster: ID, ...SPREAD }],
    groups: [{ group: ID, cluster: ID, ...SPREAD }],
    classes: [[ID]],
    pairs: { classes: 'int', total: 'int', min: 'int', byHard: mapOf('int'), byFresh: mapOf('int'), weak: [{ a: ID, b: ID, hard: [ID], soft: [ID], unknown: [ID], fresh: 'int' }], weakTotal: 'int', truncated: 'boolean' },
    factors: [{
      id: ID, origin: any('string', 'null'), fixed: 'boolean', values: [any(SCALAR, 'null')],
      pairs: 'int', never: 'int', soft: 'int', unknown: 'int', contexts: 'int', contextsHard: 'int', depends: 'boolean',
      clusters: [{ cluster: ID, pairs: 'int', seen: any('boolean', 'null') }], fresh: 'int',
      byValues: [{ a: any(SCALAR, 'null'), b: any(SCALAR, 'null'), pairs: 'int', never: 'int', clusters: [ID] }],
    }],
  },
  sources: any(
    { given: oneOf(false), unsourced: UNSOURCED },
    { given: oneOf(true), total: 'int', unused: [ID], dismissed: [{ source: ID, reason: 'string' }], noReason: [ID], linked: 'boolean', observedOnly: [ID], languageOnly: [ID], onlyUnexplained: [ID], unsourced: UNSOURCED },
  ),
  outside: {
    vocabulary: 'boolean', independent: 'int', inside: 'int', uncomputed: 'int', unvalued: 'int',
    list: [{ ...PLACE, observer: any('string', 'null'), reasons: [oneOf('terms', 'silent', 'contradicted')], terms: ['string'], sources: [ID] }],
    terms: [{ term: 'string', observations: [ID] }],
  },
  twins: [{ id: ID, observations: [ID], stable: 'int', hard: [ID], soft: [ID], unknown: 'int', valueDiffers: 'boolean' }],
  controls: { total: 'int', valued: 'int', bySome: 'int', byNone: 'int', undetermined: 'int', explained: [ID] },
  gaps: [any(
    GAP('no-rule', {}, {}),
    GAP('no-rule-cluster', { cluster: ID }, {}),
    GAP('unexplained', { observation: ID, group: ID, cluster: ID, sources: [ID] }, {}),
    GAP('undetermined', { observation: ID, group: ID, cluster: ID }, {}),
    GAP('indistinct', { variants: [ID] }, {}),
    GAP('factor', { factor: ID }, { values: [any(SCALAR, 'null')] }),
    GAP('factor-weak', { factor: ID, clusters: [ID] }, { values: [any(SCALAR, 'null')] }),
    GAP('factor-seen', { factor: ID, clusters: [ID] }, { values: [any(SCALAR, 'null')] }),
    GAP('fixed', { factor: ID }, { values: [any(SCALAR, 'null')] }),
    GAP('source', { source: ID }, {}),
    GAP('source-no-reason', { source: ID }, {}),
    GAP('source-no-rule', { source: ID }, { observations: [ID] }),
    GAP('outside', { observation: ID, group: ID, cluster: ID, sources: [ID] }, { terms: ['string'] }),
    GAP('term', { term: 'string' }, { observations: [ID] }),
    GAP('twin', { twin: ID, observations: [ID] }, { variants: [ID] }),
  )],
  issues: [{
    code: oneOf('unknownKey', 'emptyGroup', 'missingAnswers', 'mixedFactors', 'sameFactors', 'undeclaredValue', 'fixedVaried', 'noNeighbours', 'noSources', 'noLanguageSources', 'dismissedUsed', 'noIndependent'),
    where: 'string', text: 'string', ids: opt([ID]),
  }],
};
const GAP_PREFIX = { 'no-rule': 'N', 'no-rule-cluster': 'N:', unexplained: 'R:', undetermined: 'U:', indistinct: 'D:', factor: 'F:', 'factor-weak': 'F:', 'factor-seen': 'F:', fixed: 'X:', source: 'S:', 'source-no-reason': 'S:', 'source-no-rule': 'S:', outside: 'O:', term: 'T:', twin: 'M:' };

// форма и внутренняя согласованность счётчиков
function wellFormed(r, label) {
  conform(OUTPUT, r, label);
  const t = r.unexplained.total;
  assert.equal(t.byAll + t.bySome + t.byNone + t.undetermined, t.valued, label);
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
  assert.equal(Object.entries(p.byHard).reduce((n, [k, count]) => n + (Number(k) < p.min ? count : 0), 0), p.weakTotal, label);
  assert.equal(p.truncated, p.weak.length < p.weakTotal, label);
  for (const w of p.weak) {
    assert.ok(w.hard.length < p.min && w.fresh <= w.hard.length, label);
    assert.ok(!w.soft.some(c => w.hard.includes(c)) && !w.unknown.some(c => w.hard.includes(c)), label);
  }
  for (const f of r.distinguish.factors) {
    assert.ok(f.never <= f.pairs && f.soft <= f.never && f.unknown <= f.never && f.contextsHard <= f.contexts && f.contexts <= f.pairs && f.fresh <= f.clusters.length, label);
    assert.equal(f.byValues.reduce((n, x) => n + x.pairs, 0), f.pairs, label);
    assert.equal(f.byValues.reduce((n, x) => n + x.never, 0), f.never, label);
    assert.equal(f.never === f.pairs, f.clusters.length === 0, label);
  }
  const o = r.outside;
  assert.equal(o.list.length + o.inside + o.uncomputed + o.unvalued, o.independent, label);
  assert.equal(o.independent, r.counts.independent, label);
  for (const tw of r.twins) assert.equal(tw.stable + tw.hard.length + tw.soft.length + tw.unknown, r.counts.variants, label);
  const c = r.controls;
  assert.equal(c.bySome + c.byNone + c.undetermined, c.valued, label);
  assert.equal(c.explained.length, c.bySome, label);
  assert.ok(c.valued <= c.total && c.total === r.counts.controls, label);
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
  assert.equal(r.distinguish.complete, r.counts.missingAnswers === 0, label);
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
  assert.deepEqual(codes(r), ['fixedVaried', 'mixedFactors', 'missingAnswers', 'noIndependent', 'noLanguageSources', 'undeclaredValue'].sort());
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
});

test('модуль ничего не подключает и ничего не читает', () => {
  const src = fs.readFileSync(path.join(__dirname, 'residual.cjs'), 'utf8');
  for (const word of ['require(', 'import ', 'import(', 'process.', 'globalThis', 'fetch(', 'eval(', 'Function(', 'Date', 'Math.random']) assert.ok(!src.includes(word), `в residual.cjs есть «${word}»`);
  const cli = fs.readFileSync(path.join(__dirname, 'cli.cjs'), 'utf8');
  assert.deepEqual([...cli.matchAll(/require\('([^']+)'\)/g)].map(m => m[1]), ['node:fs', './residual.cjs']);
});

test('сводка словами', () => {
  const s = summarize(analyze(example()));
  assert.equal(s.split('\n').length, 10);
  assert.match(s, /ни одно правило: да/);
  assert.match(s, /меньше чем в 2 скоплениях — край/);
  assert.match(s, /скоплений, где все варианты отвечают одинаково: 0 из 2/);
  assert.match(s, /без связанного правила 2/);
  assert.match(s, /контроль: объяснено хотя бы одним вариантом 1 из 2/);
  const bare = summarize(analyze(make({ obs: ['н1:г=А'], rows: { в1: 'А', в2: 'А' } })));
  assert.match(bare, /источники: список не задан/);
  assert.match(bare, /ни одно правило: нет/);
  assert.match(bare, /скоплений, где все варианты отвечают одинаково: 1 из 1/);
  assert.match(s, /вне языка: 1 из 2 независимых/);
});

test('ID пробелов не зависят от посторонних добавлений', () => {
  const before = analyze(example());
  const input = example();
  input.groups.push({ id: 'г9', seen: false });
  input.observations.push({ id: 'н99', group: 'г9', value: 'А', sources: ['с1'], terms: ['А'] });
  for (const v of Object.keys(input.answers)) input.answers[v]['н99'] = 'А';
  const after = analyze(input);
  assert.deepEqual(after.gaps, before.gaps);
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
  bad('schema', i => { i.schema = 'hq110.residual.input/2'; });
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
  assert.equal(analyze(ok()).schema, 'hq110.residual.output/1'); // сам образец верен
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
  for (let g = 0; g < nG; g++) {
    const rec = { id: 'г' + g };
    const roll = rand();
    if (roll < 0.33) rec.seen = true;
    else if (roll < 0.66) rec.seen = false;
    if (g > 0 && rand() < 0.35) rec.dependsOn = ['г' + pick(g)];
    groups.push(rec);
  }
  const observations = [];
  for (let o = 0; o < nO; o++) {
    const rec = { id: 'н' + o, group: 'г' + pick(nG) };
    if (rand() < 0.8) rec.value = letters[pick(3)];
    if (rand() < 0.25) rec.independent = true;
    if (rand() < 0.12) rec.control = true;
    if (rand() < 0.7) rec.sources = ['с' + pick(4)];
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
function naive(input) {
  const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const ans = (v, o) => (own(input.answers, v) && own(input.answers[v], o) ? input.answers[v][o] : undefined);
  const real = x => x !== undefined && x !== null;
  const vs = input.variants.map(v => v.id).sort();
  const rec = Object.fromEntries(input.observations.map(o => [o.id, o]));
  const obs = input.observations.filter(o => !o.control).map(o => o.id).sort();
  const valued = obs.filter(o => own(rec[o], 'value'));

  const none = valued.filter(o => vs.every(v => ans(v, o) !== undefined && ans(v, o) !== rec[o].value));
  const undetermined = valued.filter(o => vs.every(v => ans(v, o) !== rec[o].value) && vs.some(v => ans(v, o) === undefined));
  const noRule = valued.length > 0 && vs.every(v => valued.some(o => real(ans(v, o)) && ans(v, o) !== rec[o].value));

  const classes = [];
  for (const v of vs) {
    const home = classes.find(c => obs.every(o => ans(c[0], o) === ans(v, o)));
    if (home) home.push(v);
    else classes.push([v]);
  }

  const next = Object.fromEntries(input.groups.map(g => [g.id, new Set()]));
  for (const g of input.groups) for (const d of g.dependsOn || []) { next[g.id].add(d); next[d].add(g.id); }
  const root = {};
  for (const g of input.groups.map(x => x.id).sort()) {
    if (own(root, g)) continue;
    const queue = [g];
    root[g] = g;
    while (queue.length) for (const n of next[queue.shift()]) if (!own(root, n)) { root[n] = g; queue.push(n); }
  }
  const clusters = {};
  for (const g of Object.keys(root).sort()) (clusters[root[g]] = clusters[root[g]] || []).push(g);

  const hardIn = (a, b) => new Set(obs.filter(o => real(ans(a, o)) && real(ans(b, o)) && ans(a, o) !== ans(b, o)).map(o => root[rec[o].group]));
  const sorted = set => [...set].sort();
  const byHard = {};
  const weak = [];
  for (let i = 0; i < classes.length; i++) for (let j = i + 1; j < classes.length; j++) {
    const a = classes[i][0];
    const b = classes[j][0];
    const hard = hardIn(a, b);
    byHard[hard.size] = (byHard[hard.size] || 0) + 1;
    if (hard.size >= 2) continue;
    const silent = x => x === null;
    const soft = new Set(obs.filter(o => (silent(ans(a, o)) && real(ans(b, o))) || (real(ans(a, o)) && silent(ans(b, o)))).map(o => root[rec[o].group]));
    const unknown = new Set(obs.filter(o => ans(a, o) === undefined || ans(b, o) === undefined).map(o => root[rec[o].group]));
    weak.push({ a, b, hard: sorted(hard), soft: sorted(soft).filter(c => !hard.has(c)), unknown: sorted(unknown).filter(c => !hard.has(c)) });
  }
  weak.sort((x, y) => x.hard.length - y.hard.length || (x.a < y.a ? -1 : x.a > y.a ? 1 : x.b < y.b ? -1 : 1));

  const noneByGroup = {};
  for (const g of Object.keys(root).sort()) {
    const inside = valued.filter(o => rec[o].group === g);
    if (obs.some(o => rec[o].group === g)) noneByGroup[g] = inside.filter(o => none.includes(o)).length;
  }

  const twins = (input.twins || []).map(t => {
    const hard = [];
    const soft = [];
    for (const v of vs) {
      const got = t.observations.map(o => ans(v, o));
      const distinct = new Set(got.filter(real)).size;
      if (distinct >= 2) hard.push(v);
      else if (distinct === 1 && got.includes(null)) soft.push(v);
    }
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

  const outside = obs.filter(o => rec[o].independent && vs.every(v => ans(v, o) !== undefined) && (vs.every(v => ans(v, o) === null) || (own(rec[o], 'value') && vs.every(v => ans(v, o) !== rec[o].value))));

  return { none, undetermined, noRule, classes, clusters, byHard, weak, noneByGroup, twins, undecided, unused, noRuleSources, outside };
}

test('второй счёт другим способом: 400 случайных выдуманных таблиц', () => {
  const rand = lcg(20270102);
  let withGaps = 0;
  const hit = {}; // сколько таблиц задели каждую ветку: второй счёт не должен быть пустым
  const mark = (name, yes) => { if (yes) hit[name] = (hit[name] || 0) + 1; };
  for (let n = 0; n < 400; n++) {
    const input = randomInput(rand);
    const r = analyze(input);
    const x = naive(input);
    const label = `таблица ${n}`;
    assert.deepEqual(ids(r.unexplained.list), x.none, label);
    assert.deepEqual(ids(r.unexplained.undetermined), x.undetermined, label);
    assert.equal(r.unexplained.variants.noRule, x.noRule, label);
    assert.deepEqual(r.distinguish.classes, x.classes, label);
    assert.deepEqual(Object.fromEntries(r.clusters.map(c => [c.id, c.groups])), x.clusters, label);
    assert.deepEqual(r.distinguish.pairs.byHard, x.byHard, label);
    assert.deepEqual(r.distinguish.pairs.weak.map(({ fresh, ...pair }) => pair), x.weak, label);
    assert.deepEqual(Object.fromEntries(r.unexplained.byGroup.map(g => [g.group, g.byNone])), x.noneByGroup, label);
    assert.deepEqual(r.twins.map(t => ({ id: t.id, hard: t.hard, soft: t.soft })), x.twins, label);
    assert.deepEqual(r.gaps.filter(g => g.kind === 'source-no-rule').map(g => g.address.source), x.noRuleSources, label);
    assert.deepEqual(r.gaps.filter(g => g.kind === 'factor').map(g => g.address.factor), x.undecided, label);
    assert.deepEqual(r.sources.unused, x.unused, label);
    assert.deepEqual(ids(r.outside.list), x.outside, label);
    assert.deepEqual(analyze(reversed(input)), r, label);
    for (const k of allKeys(r)) assert.doesNotMatch(k, FORBIDDEN, label);
    wellFormed(r, label);
    if (r.gaps.length) withGaps++;
    mark('остаток', x.none.length);
    mark('вывод невозможен', x.undetermined.length);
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
    mark('отсеян и использован', r.issues.some(i => i.code === 'dismissedUsed'));
    mark('вне языка', x.outside.length);
    mark('контроль', r.controls.total);
  }
  assert.ok(withGaps > 200, `случайные таблицы должны давать пробелы, дали ${withGaps}`);
  for (const name of ['остаток', 'вывод невозможен', 'ни одно правило', 'хотя бы один вариант не опровергнут', 'неразличимые варианты', 'слитые группы', 'пара мягко', 'пара неизвестно', 'мягко и неизвестно в одном скоплении', 'подмена жёстко', 'подмена мягко', 'развилка без различия', 'источник без правила', 'отсеян и использован', 'вне языка', 'контроль']) {
    assert.ok((hit[name] || 0) >= 20, `ветка «${name}» задета ${hit[name] || 0} раз из 400`);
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

'use strict';
// Нарочные поломки residual.cjs. Каждая должна быть поймана проверками residual.test.cjs.
// Запуск: node mutants.cjs [--list]
// Код выхода: 0 — все поломки пойманы; 1 — есть непойманная, незапустившаяся или место поломки не найдено.
// Это проверка самих проверок. К зачёту вариантов или ученика она отношения не имеет.

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const modulePath = path.join(__dirname, 'residual.cjs');
const testPath = path.join(__dirname, 'residual.test.cjs');
const source = fs.readFileSync(modulePath, 'utf8');

// [что сломано, точный фрагмент (встречается ровно один раз), замена]
const MUTANTS = [
  // состояния ответа
  ['тип значения не различается: «1» и 1 — одно и то же', "(typeof x)[0] + ':' + String(x)", "'v:' + String(x)"],
  ['«воздержался» записан как «не посчитано»', 'tokens[variantIndex.get(vid)][obsIndex.get(oid)] = token(row[oid]);', 'tokens[variantIndex.get(vid)][obsIndex.get(oid)] = row[oid] === null ? MISSING : token(row[oid]);'],
  ['«не посчитано» записано как «воздержался»', 'const tokens = variants.map(() => observations.map(() => MISSING));', 'const tokens = variants.map(() => observations.map(() => ABSTAIN));'],
  // остаток
  ['непосчитанное выдаётся за «никто не объясняет»', "else if (missing > 0) state = 'undetermined';", "else if (missing < 0) state = 'undetermined';"],
  ['молчание и иной ответ перепутаны', "kind = sizes.size > 0 ? 'contradicted' : 'silent';", "kind = sizes.size > 0 ? 'silent' : 'contradicted';"],
  ['«объясняют все» при одном объяснившем', "if (explainers === V) state = 'all';", "if (explainers >= 1) state = 'all';"],
  ['в счёте остатка перепутаны «никто» и «неизвестно»', "else if (s === 'none') t.byNone++;\n      else t.undetermined++;", "else if (s === 'none') t.undetermined++;\n      else t.byNone++;"],
  ['воздержание считается опровержением', 'else if (t !== ABSTAIN) { bad = true; break; }', 'else { bad = true; break; }'],
  ['непосчитанное важнее опровержения', 'if (bad) contradicted++;\n      else if (miss) unknown++;', 'if (miss) unknown++;\n      else if (bad) contradicted++;'],
  ['«объясняет всё» не сбрасывается', '        all = false;\n', ''],
  ['«ни одно правило» при любом опровергнутом варианте', 'noRule: contradicted === V };', 'noRule: contradicted > 0 };'],
  ['«ни одно правило», когда опровергнуты не все', 'noRule: contradicted === V };', 'noRule: contradicted >= V - 1 };'],
  ['наблюдения без значения попадают в счёт выживших', 'const valued = list.filter(oi => want[oi] !== null);\n    let explainAll = 0;', 'const valued = list.slice();\n    let explainAll = 0;'],
  ['ситуации не склеиваются', "const situationKey = oi => (O[oi].situation === null ? 'o:' + O[oi].id : 's:' + O[oi].situation);", "const situationKey = oi => 'o:' + O[oi].id;"],
  // скопления
  ['зависимые группы не сливаются', 'if (a !== b) parent.set(', 'if (a === b) parent.set('],
  ['корень скопления — не наименьший ID', 'parent.set(cmp(a, b) < 0 ? b : a, cmp(a, b) < 0 ? a : b);', 'parent.set(cmp(a, b) < 0 ? a : b, cmp(a, b) < 0 ? b : a);'],
  ['группа без пометки считается свежей', 'inside.every(g => g.seen === false) ? false : null', 'inside.every(g => g.seen !== true) ? false : null'],
  ['известная группа не делает скопление известным', 'inside.some(g => g.seen === true) ? true : ', 'inside.every(g => g.seen === true) ? true : '],
  ['скопление из одного контроля входит в основной счёт', 'const live = clusters.filter(c => c.obs.length > 0);', 'const live = clusters.slice();'],
  ['контроль попадает в основной счёт', 'O.forEach((o, i) => (o.control ? controls : main).push(i));', 'O.forEach((o, i) => { main.push(i); if (o.control) controls.push(i); });'],
  ['непосчитанное на контроле портит основной счёт', 'const missingMain = main.reduce((n, oi) => n + info[oi].missing, 0);', 'const missingMain = info.reduce((n, x) => n + x.missing, 0);'],
  ['разбивка по группам считает всё скопление', 'obs: main.filter(oi => O[oi].group === g.id) }))', 'obs: main.filter(oi => clusterOf.get(O[oi].group) === clusterOf.get(g.id)) }))'],
  // различимость
  ['мягкое различие считается жёстким', '      if (x === ABSTAIN || y === ABSTAIN) { soft = true; continue; }\n', ''],
  ['непосчитанное не отмечается', 'if (x === MISSING || y === MISSING) { unknown = true; continue; }', 'if (x === MISSING || y === MISSING) { continue; }'],
  ['непосчитанное считается различием', 'if (x === MISSING || y === MISSING) { unknown = true; continue; }', 'if (x === MISSING && y === MISSING) { unknown = true; continue; }'],
  ['мягкое заслоняет неизвестное', '      if (how.unknown) r.unknown.push(c.id);', '      if (how.unknown && !how.soft) r.unknown.push(c.id);'],
  ['свежим считается любое непомеченное скопление', 'if (c.seen === false) r.fresh++;', 'if (c.seen !== true) r.fresh++;'],
  ['классы по числу совпадений, а не по ответам', 'const key = JSON.stringify(list.map(oi => T[vi][oi]));', 'const key = String(list.filter(oi => T[vi][oi] === want[oi]).length);'],
  ['порог слабых пар сдвинут', 'if (r.hard.length < m.minClusters) weak.push(', 'if (r.hard.length <= m.minClusters) weak.push('],
  ['слабые пары не обрезаются', 'weak: weak.slice(0, m.maxPairs)', 'weak: weak.slice()'],
  ['обрезка слабых пар не отмечена', 'truncated: weak.length > m.maxPairs', 'truncated: false'],
  ['счёт свежих скоплений подменён счётом жёстких', 'byFresh[r.fresh] = (byFresh[r.fresh] || 0) + 1;', 'byFresh[r.hard.length] = (byFresh[r.hard.length] || 0) + 1;'],
  ['наблюдение с одним ответом названо различающим', 'informative: info[oi].sizes.size >= 2,', 'informative: info[oi].sizes.size >= 1,'],
  ['«только мягко» при любом воздержании', 'softOnly: info[oi].sizes.size === 1 && info[oi].abstained > 0,', 'softOnly: info[oi].abstained > 0,'],
  ['в скоплении различающим названо наблюдение с одним ответом', 'informative: list.filter(oi => info[oi].sizes.size >= 2).length,', 'informative: list.filter(oi => info[oi].sizes.size >= 1).length,'],
  ['расклад ответов не упорядочен', 'split: [...info[oi].sizes.values()].sort((a, b) => b - a),', 'split: [...info[oi].sizes.values()],'],
  // развилки
  ['соседями считаются любые варианты', 'const key = JSON.stringify(others.map(x => at(vi, x)));', "const key = '';"],
  ['зависимость от других развилок: нет различия нигде тоже считается', 'depends: rec.contextsHard > 0 && rec.contextsHard < rec.contexts,', 'depends: rec.contextsHard < rec.contexts,'],
  ['зависимость от других развилок не отмечается', 'depends: rec.contextsHard > 0 && rec.contextsHard < rec.contexts,', 'depends: false,'],
  ['неразличённая пара не считается', '              rec.never++;\n', ''],
  ['мягкое различие развилки не считается', '              if (r.soft.length) rec.soft++;\n', ''],
  ['непосчитанное у развилки не считается', '              if (r.unknown.length) rec.unknown++;\n', ''],
  ['развилка без различия не даёт пробела', '} else if (rec.pairs > 0 && where.length === 0) {', '} else if (rec.pairs > 0 && where.length < 0) {'],
  ['порог скоплений для развилки сдвинут', '} else if (rec.pairs > 0 && where.length < m.minClusters) {', '} else if (rec.pairs > 0 && where.length <= m.minClusters) {'],
  ['различие только в известных скоплениях не отмечается', '} else if (rec.pairs > 0 && fresh === 0) {', '} else if (rec.pairs > 0 && fresh < 0) {'],
  ['свежесть скопления у развилки не проверяется', 'const fresh = where.filter(c => c.seen === false).length;', 'const fresh = where.length;'],
  ['закреплённая развилка может варьироваться', 'if (decl.fixed && used.length > 1) {', 'if (decl.fixed && used.length > 2) {'],
  ['необъявленное значение не замечено', '!decl.values.has(at(vi, f))) {', 'decl.values.has(at(vi, f))) {'],
  ['отсутствие соседей не замечено', 'if (used.length > 1 && rec.pairs === 0) {', 'if (used.length > 1 && rec.pairs < 0) {'],
  ['одинаковые наборы развилок не замечены', 'if (same.length > 1) issues.push({ code: \'sameFactors\'', 'if (same.length > 2) issues.push({ code: \'sameFactors\''],
  ['варианты без развилок не замечены', "if (without.length) issues.push({ code: 'mixedFactors'", "if (!without.length) issues.push({ code: 'mixedFactors'"],
  ['значения развилки упорядочены как строки', 'const cmpValue = (a, b) => cmp(typeof a, typeof b) || cmp(a, b);', 'const cmpValue = (a, b) => cmp(String(a), String(b));'],
  ['имя развилки «__proto__» теряется', 'map = Object.create(null);', 'map = {};'],
  // источники
  ['отсеянный источник считается неиспользованным', 'unused: m.sources.filter(s => !lang.has(s) && !seenBy.has(s) && !m.dismissed.has(s)),', 'unused: m.sources.filter(s => !lang.has(s) && !seenBy.has(s)),'],
  ['источник у наблюдения не считается использованием', 'unused: m.sources.filter(s => !lang.has(s) && !seenBy.has(s) && !m.dismissed.has(s)),', 'unused: m.sources.filter(s => !lang.has(s) && !m.dismissed.has(s)),'],
  ['причина из пробелов принимается', "dismissed.set(d.source, (d.reason || '').trim());", "dismissed.set(d.source, d.reason || '');"],
  ['контрольное наблюдение считается использованием источника', 'const seenBy = new Map(); // источник → наблюдения основного счёта\n  for (const oi of main) {', 'const seenBy = new Map(); // источник → наблюдения основного счёта\n  for (let oi = 0; oi < O.length; oi++) {'],
  ['источник развилки не считается источником языка', '    for (const f of m.factors) f.sources.forEach(s => lang.add(s));\n', ''],
  ['«только необъяснённое» при одном необъяснённом', 'return valued.length > 0 && valued.every(oi => byNoneSet.has(oi));', 'return valued.some(oi => byNoneSet.has(oi));'],
  ['источники «только у наблюдений» и «только у языка» перепутаны', 'observedOnly: m.sources.filter(s => seenBy.has(s) && !lang.has(s)),', 'observedOnly: m.sources.filter(s => lang.has(s) && !seenBy.has(s)),'],
  ['отсеянный источник даёт второй пробел', '        if (m.dismissed.has(s)) continue; // отсеянный и использованный уже в замечаниях\n', ''],
  ['источник без правила даёт пробел и без источников у языка', '    if (sources.linked) {\n', '    {\n'],
  ['отсеянный и использованный не замечен', 'if (m.dismissed.has(s) && (lang.has(s) || seenBy.has(s))) issues.push(', 'if (false) issues.push('],
  ['отсутствие списка источников не замечено', "issues.push({ code: 'noSources'", "void ({ code: 'noSources'"],
  ['вариант без источника не замечен', 'variants: m.variants.filter(v => !v.sources.length).map(v => v.id),', 'variants: [],'],
  // вне языка
  ['вне языка ищется среди всех наблюдений', 'const independent = main.filter(oi => O[oi].independent);', 'const independent = main.slice();'],
  ['чужим названо слово из словаря', 'const foreign = m.terms ? o.terms.filter(t => !m.terms.has(t)) : [];', 'const foreign = m.terms ? o.terms.filter(t => m.terms.has(t)) : [];'],
  ['молчанием названо непосчитанное', "if (x.missing === 0) reasons.push('silent');", "if (x.missing >= 0) reasons.push('silent');"],
  ['иной ответ всех вариантов не выводит наблюдение из языка', "} else if (x.state === 'none') reasons.push('contradicted');", "} else if (x.state === 'none') rest = null;"],
  ['наблюдение без значения считается объяснённым', "else if (x.state === null) rest = 'unvalued';", "else if (x.state === null) rest = null;"],
  ['непосчитанное считается объяснённым', "else if (x.state === 'undetermined') rest = 'uncomputed';", "else if (x.state === 'undetermined') rest = null;"],
  ['отсутствие независимых наблюдений не замечено', "if (!independent.length) issues.push({ code: 'noIndependent'", "if (false) issues.push({ code: 'noIndependent'"],
  ['чужие слова собираются только у независимых', '      for (const oi of main) {\n        for (const t of O[oi].terms) {', '      for (const oi of independent) {\n        for (const t of O[oi].terms) {'],
  // подмены
  ['смена ответа при подмене не замечена', 'if (answers >= 2) hard.push(m.variants[vi].id);', 'if (answers >= 3) hard.push(m.variants[vi].id);'],
  ['непосчитанное при подмене названо мягким различием', 'else if (answers === 1 && seen.has(ABSTAIN)) soft.push(m.variants[vi].id);', 'else if (answers === 1 && seen.size > 1) soft.push(m.variants[vi].id);'],
  ['непосчитанное при подмене названо устойчивостью', 'else if (seen.has(MISSING)) unknown++;', 'else if (false) unknown++;'],
  ['разные раскрытые значения в наборе не замечены', 'valueDiffers: values.size > 1 };', 'valueDiffers: values.size > 2 };'],
  ['подмена с разными значениями не даёт пробела', 'if (!t.hard.length && !t.soft.length && !t.valueDiffers) continue;', 'if (!t.hard.length && !t.soft.length) continue;'],
  // контроль
  ['контроль, объяснённый всеми, не считается', 'bySome: controlTally.byAll + controlTally.bySome,', 'bySome: controlTally.bySome,'],
  ['в списке объяснённого контроля нет объяснённых всеми', "explained: controls.filter(oi => info[oi].state === 'all' || info[oi].state === 'some').map(oi => O[oi].id),", "explained: controls.filter(oi => info[oi].state === 'some').map(oi => O[oi].id),"],
  // пробелы и порядок
  ['пробелы не упорядочены', '  gaps.sort((a, b) => cmp(a.id, b.id));\n', ''],
  ['замечания не упорядочены', '  issues.sort((a, b) => cmp(a.code, b.code) || cmp(a.where, b.where));\n', ''],
  ['неразличимые варианты не дают пробела', "if (c.length > 1) gaps.push({ id: 'D:' + c[0]", "if (c.length > 2) gaps.push({ id: 'D:' + c[0]"],
  ['«ни одно правило» по скоплению не даёт пробела', "if (c.variants.noRule) gaps.push({ id: 'N:' + c.cluster", "if (false) gaps.push({ id: 'N:' + c.cluster"],
  ['порядок вариантов зависит от входа', "return { id: v.id, factors: map, sources: refs(v.sources, `${where}.sources`) };\n  }).sort((a, b) => cmp(a.id, b.id));", "return { id: v.id, factors: map, sources: refs(v.sources, `${where}.sources`) };\n  });"],
  ['порядок наблюдений зависит от входа', "      situation: text(o.situation, `${where}.situation`) || null,\n    };\n  }).sort((a, b) => cmp(a.id, b.id));", "      situation: text(o.situation, `${where}.situation`) || null,\n    };\n  });"],
  ['порядок групп зависит от входа', "dependsOn: strings(g.dependsOn, `${where}.dependsOn`) };\n  }).sort((a, b) => cmp(a.id, b.id));", "dependsOn: strings(g.dependsOn, `${where}.dependsOn`) };\n  });"],
  ['порядок источников зависит от входа', "    return s.id;\n  }).sort(cmp);", "    return s.id;\n  });"],
  ['вход изменяется', '    return x;\n  };\n\n  extra(input,', '    return x.sort((a, b) => cmp(a.id, b.id));\n  };\n\n  extra(input,'],
  // проверка входа
  ['повтор ID пропускается', "if (seen.has(r.id)) fail('duplicate',", "if (false) fail('duplicate',"],
  ['чужая схема принимается', "if (input.schema !== IN) fail('schema',", "if (false) fail('schema',"],
  ['ответ на необъявленное наблюдение пропускается', "if (!obsIndex.has(oid)) fail('unknownObservation', `answers.${vid}.${oid}`, 'наблюдение не объявлено');", 'if (!obsIndex.has(oid)) continue;'],
  ['ответы необъявленного варианта пропускаются', "if (!variantIndex.has(vid)) fail('unknownVariant', `answers.${vid}`, 'вариант не объявлен');", 'if (!variantIndex.has(vid)) continue;'],
  ['раскрытое значение не проверяется', "if (o.value !== undefined && !isScalar(o.value)) fail('type',", "if (false) fail('type',"],
  ['ответ-объект принимается', "if (row[oid] !== null && !isScalar(row[oid])) fail('type',", "if (false) fail('type',"],
  ['необъявленный источник принимается', "if (sourcesGiven) for (const s of list) if (!sourceSet.has(s)) fail('unknownSource',", "if (false) for (const s of list) if (!sourceSet.has(s)) fail('unknownSource',"],
  ['необъявленная группа в зависимости принимается', "if (!groupSet.has(d)) fail('unknownGroup', `groups.${g.id}.dependsOn`", "if (false) fail('unknownGroup', `groups.${g.id}.dependsOn`"],
  ['необъявленная развилка принимается', "if (factorsDeclared && !factorById.has(k)) fail('unknownFactor',", "if (false) fail('unknownFactor',"],
  ['отсев без списка источников принимается', "if (!sourcesGiven) fail('dismissedWithoutSources',", "if (false) fail('dismissedWithoutSources',"],
  ['контроль в наборе подмен принимается', "if (observations[obsIndex.get(oid)].control) fail('twinControl',", "if (false) fail('twinControl',"],
  ['набор подмен из одного наблюдения принимается', "if (list.length < 2) fail('type', `${where}.observations`", "if (list.length < 1) fail('type', `${where}.observations`"],
  ['порог скоплений 0 принимается', "if (!Number.isInteger(minClusters) || minClusters < 1) fail('option',", "if (!Number.isInteger(minClusters) || minClusters < 0) fail('option',"],
  ['неизвестный ключ не замечен', "if (!allowed.includes(k)) issues.push({ code: 'unknownKey'", "if (false) issues.push({ code: 'unknownKey'"],
  ['пустая группа не замечена', "if (!usedGroups.has(g.id)) issues.push({ code: 'emptyGroup'", "if (false) issues.push({ code: 'emptyGroup'"],
  ['NaN принимается за значение', "(typeof x === 'number' && Number.isFinite(x))", "typeof x === 'number'"],
];

function run(file) {
  const out = spawnSync(process.execPath, [testPath], { env: { ...process.env, RESIDUAL_MODULE: file }, encoding: 'utf8' });
  const m = /(\d+) из (\d+) проверок прошли\s*$/.exec(out.stdout || '');
  return { status: out.status, passed: m ? Number(m[1]) : null, total: m ? Number(m[2]) : null, out: out.stdout || '' };
}

function main(argv) {
  if (argv.includes('--list')) {
    MUTANTS.forEach(([name], i) => process.stdout.write(`${i + 1}. ${name}\n`));
    return 0;
  }
  const base = run(modulePath);
  if (base.status !== 0 || base.passed === null || base.passed !== base.total) {
    process.stdout.write('исходный модуль не проходит проверки: поломки не запускались\n');
    return 1;
  }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'residual-mutants-'));
  const problems = [];
  let caught = 0;
  try {
    MUTANTS.forEach(([name, find, replace], i) => {
      const parts = source.split(find);
      if (parts.length !== 2) { problems.push(`${i + 1}. ${name}: место поломки найдено ${parts.length - 1} раз, нужно ровно 1`); return; }
      const file = path.join(dir, `m${i + 1}.cjs`);
      fs.writeFileSync(file, parts.join(replace));
      const r = run(file);
      if (r.passed === null) problems.push(`${i + 1}. ${name}: поломка не запустилась (код ${r.status})`);
      else if (r.status === 1 && r.passed < r.total) caught++;
      else problems.push(`${i + 1}. ${name}: не поймана`);
    });
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  for (const p of problems) process.stdout.write(p + '\n');
  process.stdout.write(`${caught} из ${MUTANTS.length} поломок пойманы (при ${base.total} проверках без снимка)\n`);
  return problems.length ? 1 : 0;
}

process.exitCode = main(process.argv.slice(2));

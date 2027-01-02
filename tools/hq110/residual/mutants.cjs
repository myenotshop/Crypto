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
  ['непосчитанное выдаётся за «никто не объясняет»', "else if (missing > 0 || unstable > 0) state = 'undetermined';", "else if (unstable > 0) state = 'undetermined';"],
  ['неопределённый ответ выдаётся за «никто не объясняет»', "else if (missing > 0 || unstable > 0) state = 'undetermined';", "else if (missing > 0) state = 'undetermined';"],
  ['молчание и иной ответ перепутаны', "kind = sizes.size > 0 ? 'contradicted' : 'silent';", "kind = sizes.size > 0 ? 'silent' : 'contradicted';"],
  ['«объясняют все» при одном объяснившем', "if (explainers === V) state = 'all';", "if (explainers >= 1) state = 'all';"],
  ['в счёте остатка перепутаны «никто» и «неизвестно»', "else if (s === 'none') t.byNone++;\n      else if (s === 'disputed') t.disputed++;\n      else t.undetermined++;", "else if (s === 'none') t.undetermined++;\n      else if (s === 'disputed') t.disputed++;\n      else t.byNone++;"],
  ['спорное значение считается необъяснённым', "else if (s === 'disputed') t.disputed++;", "else if (s === 'disputed') t.byNone++;"],
  ['воздержание считается опровержением', 'else if (t !== ABSTAIN) { bad = true; break; }', 'else { bad = true; break; }'],
  ['непосчитанное важнее опровержения', 'if (bad) contradicted++;\n      else if (miss) unknown++;', 'if (miss) unknown++;\n      else if (bad) contradicted++;'],
  ['«объясняет всё» не сбрасывается', '        all = false;\n', ''],
  ['«ни одно правило» при любом опровергнутом варианте', 'noRule: contradicted === V };', 'noRule: contradicted > 0 };'],
  ['«ни одно правило», когда опровергнуты не все', 'noRule: contradicted === V };', 'noRule: contradicted >= V - 1 };'],
  ['наблюдения без значения попадают в счёт выживших', 'const valued = list.filter(oi => want[oi] !== null);\n    let explainAll = 0;', 'const valued = list.slice();\n    let explainAll = 0;'],
  ['точки с ключом считаются по наблюдениям', 'const keyCount = list => new Set(list.filter(oi => O[oi].situation !== null).map(oi => O[oi].situation)).size;', 'const keyCount = list => list.filter(oi => O[oi].situation !== null).length;'],
  ['наблюдения без ключа в счёт точек не входят', 'const bare = list => list.filter(oi => O[oi].situation === null).length;', 'const bare = () => 0;'],
  ['спорные значения выпадают из счёта точек с раскрытым значением', 'const valuedMain = main.filter(oi => revealed[oi] !== null);', 'const valuedMain = main.filter(oi => want[oi] !== null);'],
  ['спорные точки считаются по наблюдениям', 'disputed: keyCount(main.filter(oi => disputed[oi])) },', 'disputed: main.filter(oi => disputed[oi]).length },'],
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
  ['непосчитанное не отмечается', 'if (blind(x) || blind(y)) { unknown = true; continue; }', 'if (blind(x) || blind(y)) { continue; }'],
  ['непосчитанное считается различием', 'if (blind(x) || blind(y)) { unknown = true; continue; }', 'if (blind(x) && blind(y)) { unknown = true; continue; }'],
  ['неопределённый ответ считается ответом', 'const blind = t => t === MISSING || t === UNSTABLE;', 'const blind = t => t === MISSING;'],
  ['непосчитанное перестало быть неизвестным', 'const blind = t => t === MISSING || t === UNSTABLE;', 'const blind = t => t === UNSTABLE;'],
  ['различимость считается по сырым ответам', 'const x = E[a][oi];\n      const y = E[b][oi];', 'const x = T[a][oi];\n      const y = T[b][oi];'],
  ['мягкое заслоняет неизвестное', '      if (how.unknown) r.unknown.push(c.id);', '      if (how.unknown && !how.soft) r.unknown.push(c.id);'],
  ['заявленным свежим считается любое непомеченное скопление', 'if (c.seen === false) r.declared++;', 'if (c.seen !== true) r.declared++;'],
  ['подтверждённой свежей опорой считается любая заявленная', 'if (c.fresh) r.fresh++;', 'if (c.seen === false) r.fresh++;'],
  ['классы по числу совпадений, а не по ответам', 'const key = JSON.stringify(list.map(oi => E[vi][oi]));', 'const key = String(list.filter(oi => E[vi][oi] === want[oi]).length);'],
  ['классы считаются по сырым ответам', 'const key = JSON.stringify(list.map(oi => E[vi][oi]));', 'const key = JSON.stringify(list.map(oi => T[vi][oi]));'],
  ['порог слабых пар сдвинут', 'if (r.hard.length < m.minClusters) weak.push(', 'if (r.hard.length <= m.minClusters) weak.push('],
  ['слабые пары не обрезаются', 'weak: weak.slice(0, m.maxPairs)', 'weak: weak.slice()'],
  ['обрезка слабых пар не отмечена', 'truncated: weak.length > m.maxPairs', 'truncated: false'],
  ['счёт свежих скоплений подменён счётом жёстких', 'byFresh[r.fresh] = (byFresh[r.fresh] || 0) + 1;', 'byFresh[r.hard.length] = (byFresh[r.hard.length] || 0) + 1;'],
  ['счёт заявленных свежих опор подменён подтверждёнными', 'byDeclared[r.declared] = (byDeclared[r.declared] || 0) + 1;', 'byDeclared[r.fresh] = (byDeclared[r.fresh] || 0) + 1;'],
  ['полнота различимости не учитывает неопределённые ответы', 'complete: missingMain === 0 && unstableMain === 0,', 'complete: missingMain === 0,'],
  ['неопределённые ответы не считаются', 'const unstableMain = main.reduce((n, oi) => n + info[oi].unstable, 0);', 'const unstableMain = 0;'],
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
  ['свежесть скопления у развилки не проверяется', 'const fresh = where.filter(c => c.fresh).length;', 'const fresh = where.length;'],
  ['у развилки подтверждённой считается любая заявленная свежесть', 'const fresh = where.filter(c => c.fresh).length;', 'const fresh = where.filter(c => c.seen === false).length;'],
  ['заявленная свежесть у развилки не считается', 'const declared = where.filter(c => c.seen === false).length;', 'const declared = 0;'],
  ['неподтверждённая свежесть у развилки названа известностью', "if (declared) gaps.push({ id: 'F:' + f, kind: 'factor-unconfirmed'", "if (false) gaps.push({ id: 'F:' + f, kind: 'factor-unconfirmed'"],
  ['у слабой развилки неподтверждённая свежесть названа отсутствием свежих', "declared ? '; свежесть заявленных среди них не подтверждена.' : '; свежих среди них нет.'", "'; свежих среди них нет.'"],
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
  ['молчанием названо непосчитанное', "if (x.missing === 0 && x.unstable === 0) reasons.push('silent');", "if (x.unstable === 0) reasons.push('silent');"],
  ['молчанием названо разногласие варианта', "if (x.missing === 0 && x.unstable === 0) reasons.push('silent');", "if (x.missing === 0) reasons.push('silent');"],
  ['спорное независимое наблюдение считается объяснённым', "else if (x.state === 'disputed') rest = 'disputed';", "else if (x.state === 'disputed') rest = null;"],
  ['иной ответ всех вариантов не выводит наблюдение из языка', "} else if (x.state === 'none') reasons.push('contradicted');", "} else if (x.state === 'none') rest = null;"],
  ['наблюдение без значения считается объяснённым', "else if (x.state === null) rest = 'unvalued';", "else if (x.state === null) rest = null;"],
  ['непосчитанное считается объяснённым', "else if (x.state === 'undetermined') rest = 'uncomputed';", "else if (x.state === 'undetermined') rest = null;"],
  ['отсутствие независимых наблюдений не замечено', "if (!independent.length) issues.push({ code: 'noIndependent'", "if (false) issues.push({ code: 'noIndependent'"],
  ['чужие слова собираются только у независимых', '      for (const oi of main) {\n        for (const t of O[oi].terms) {', '      for (const oi of independent) {\n        for (const t of O[oi].terms) {'],
  // подмены
  ['смена ответа при подмене и на повторе точки не замечена', 'if (answers >= 2) r.hard.push(m.variants[vi].id);', 'if (answers >= 3) r.hard.push(m.variants[vi].id);'],
  ['непосчитанное при подмене названо мягким различием', 'else if (answers === 1 && seen.has(ABSTAIN)) r.soft.push(m.variants[vi].id);', 'else if (answers === 1 && seen.size > 1) r.soft.push(m.variants[vi].id);'],
  ['непосчитанное при подмене названо устойчивостью', 'else if (seen.has(MISSING)) r.unknown++;', 'else if (false) r.unknown++;'],
  ['набор подмен считает по отложенным ответам', 'const seen = new Set(list.map(oi => T[vi][oi]));', 'const seen = new Set(list.map(oi => E[vi][oi]));'],
  ['разные раскрытые значения в наборе не замечены', 'valueDiffers: values.size > 1 };', 'valueDiffers: values.size > 2 };'],
  ['набор подмен сверяет только неоспоренные значения', 'const values = new Set(t.observations.filter(oi => revealed[oi] !== null).map(oi => revealed[oi]));', 'const values = new Set(t.observations.filter(oi => want[oi] !== null).map(oi => want[oi]));'],
  ['подмена с разными значениями не даёт пробела', 'if (!t.hard.length && !t.soft.length && !t.valueDiffers) continue;', 'if (!t.hard.length && !t.soft.length) continue;'],
  // контроль
  ['контроль, объяснённый всеми, не считается', 'bySome: controlTally.byAll + controlTally.bySome,', 'bySome: controlTally.bySome,'],
  ['в списке объяснённого контроля нет объяснённых всеми', "explained: counted.filter(oi => info[oi].state === 'all' || info[oi].state === 'some').map(oi => O[oi].id),", "explained: counted.filter(oi => info[oi].state === 'some').map(oi => O[oi].id),"],
  // граница контроля
  ['контрольное предъявление связывает группы', 'const inGroups = [...new Set(points.get(k).main.map(oi => O[oi].group))].sort(cmp);', 'const inGroups = [...new Set([...points.get(k).main, ...points.get(k).control].map(oi => O[oi].group))].sort(cmp);'],
  ['контрольное предъявление записано в основные', "points.get(o.situation)[o.control ? 'control' : 'main'].push(oi);", 'points.get(o.situation).main.push(oi);'],
  ['значение контроля спорит с основным', '      for (const oi of p.main) {\n        if (revealed[oi] === null) continue;', '      for (const oi of [...p.main, ...p.control]) {\n        if (revealed[oi] === null) continue;'],
  ['копия в контроле считается выдуманным наблюдением', 'const counted = controls.filter(oi => !copies.has(oi));', 'const counted = controls.slice();'],
  ['копии в контроле не перечислены', 'copies: idsOf(controls.filter(oi => copies.has(oi))),', 'copies: [],'],
  ['копией названо любое контрольное предъявление основной точки', 'const same = p.control.filter(oi => revealed[oi] !== null && p.main.some(pi => revealed[pi] === revealed[oi]));', 'const same = p.control.filter(oi => revealed[oi] !== null && p.main.length > 0);'],
  ['контроль без значения назван копией', 'const same = p.control.filter(oi => revealed[oi] !== null && p.main.some(pi => revealed[pi] === revealed[oi]));', 'const same = p.control.filter(oi => p.main.some(pi => revealed[pi] === revealed[oi]));'],
  ['расхождение ответа на контроле не откладывается', 'unsettle([...everywhere.hard, ...everywhere.soft], p.control);', ''],
  ['на контроле откладывается только смена ответа', 'unsettle([...everywhere.hard, ...everywhere.soft], p.control);', 'unsettle(everywhere.hard, p.control);'],
  ['расхождение на контроле откладывает и основной ответ', 'unsettle([...everywhere.hard, ...everywhere.soft], p.control);', 'unsettle([...everywhere.hard, ...everywhere.soft], [...p.main, ...p.control]);'],
  ['смена ответа в основной части названа ещё и на контроле', 'hard: everywhere.hard.filter(id => !before.has(id)),', 'hard: everywhere.hard,'],
  ['«то отвечает, то воздерживается» в основной части названо ещё и на контроле', 'soft: everywhere.soft.filter(id => !before.has(id)),', 'soft: everywhere.soft,'],
  ['одиночное контрольное предъявление названо повтором', 'if (p.control.length > 0 && p.main.length + p.control.length >= 2) {', 'if (p.control.length > 0) {'],
  ['расхождение ответа на контроле не даёт пробела', 'if (!p.copies.length && !p.hard.length && !p.soft.length) continue;', 'if (!p.copies.length) continue;'],
  ['копия в контроле не даёт пробела', 'if (!p.copies.length && !p.hard.length && !p.soft.length) continue;', 'if (!p.hard.length && !p.soft.length) continue;'],
  ['контрольный повтор без находок даёт пробел', '    if (!p.copies.length && !p.hard.length && !p.soft.length) continue;\n', ''],
  ['контроль без ключа назван наблюдением без ключа', 'const unkeyedMain = main.filter(oi => O[oi].situation === null);', 'const unkeyedMain = O.map((o, oi) => oi).filter(oi => O[oi].situation === null);'],
  ['контроль без ключа снимает свежесть', 'const unkeyedIn = c => c.obs.filter(oi => O[oi].situation === null);', 'const unkeyedIn = c => O.map((o, oi) => oi).filter(oi => clusterOf.get(O[oi].group) === c.id && O[oi].situation === null);'],
  ['точки считаются вместе с контрольными', 'situations: keyCount(main),', 'situations: keyCount(O.map((o, oi) => oi)),'],
  // повторы точек
  ['общий ключ не связывает группы', '  for (const [x, y] of ties) join(x, y);\n', ''],
  ['порядок точек зависит от входа', 'const keys = [...points.keys()].sort(cmp);', 'const keys = [...points.keys()];'],
  ['группы точки не упорядочены', 'groups: [...new Set(p.main.map(oi => O[oi].group))].sort(cmp),', 'groups: [...new Set(p.main.map(oi => O[oi].group))],'],
  ['у скопления развилки свежесть названа по заявлению', 'fresh: clusterById.get(c).fresh }));', 'fresh: clusterById.get(c).seen === false }));'],
  ['в перечне скоплений свежесть названа по заявлению', 'seen: c.seen, fresh: c.fresh, unkeyed: c.unkeyed.length,', 'seen: c.seen, fresh: c.seen === false, unkeyed: c.unkeyed.length,'],
  ['в перечне скоплений не сосчитаны наблюдения без ключа', 'seen: c.seen, fresh: c.fresh, unkeyed: c.unkeyed.length,', 'seen: c.seen, fresh: c.fresh, unkeyed: 0,'],
  ['ключ связывает только первые две группы', 'for (const g of inGroups.slice(1)) ties.push([inGroups[0], g]);', 'for (const g of inGroups.slice(1, 2)) ties.push([inGroups[0], g]);'],
  ['связь по ключу названа и там, где группы уже зависимы', 'if (new Set(inGroups.map(g => alone.get(g))).size > 1) links.push(', 'if (inGroups.length > 1) links.push('],
  ['связь по ключу не названа', 'if (new Set(inGroups.map(g => alone.get(g))).size > 1) links.push(', 'if (false) links.push('],
  ['ключи склеиваются без учёта регистра', "situation: text(o.situation, `${where}.situation`) || null,", "situation: (text(o.situation, `${where}.situation`) || '').toLowerCase() || null,"],
  ['ключи склеиваются после обрезки пробелов', "situation: text(o.situation, `${where}.situation`) || null,", "situation: (text(o.situation, `${where}.situation`) || '').trim() || null,"],
  ['ключи склеиваются после приведения формы записи', "situation: text(o.situation, `${where}.situation`) || null,", "situation: (text(o.situation, `${where}.situation`) || '').normalize('NFC') || null,"],
  ['похожие ключи склеиваются автоматически', "situation: text(o.situation, `${where}.situation`) || null,", "situation: (o.situation === undefined ? null : fold(text(o.situation, `${where}.situation`))),"],
  ['подсказка о похожих ключах пропала', "if (same.length > 1) issues.push({ code: 'similarSituations'", "if (false) issues.push({ code: 'similarSituations'"],
  ['подсказка: форма записи не приводится', "const fold = s => s.normalize('NFKC')", 'const fold = s => s'],
  ['подсказка: похожие заглавные латинские буквы не замечены', '.replace(/[ABCEHKMOPTXYacekopxy]/g, c => LOOKALIKE[c])', '.replace(/[acekopxy]/g, c => LOOKALIKE[c])'],
  ['подсказка: похожие строчные латинские буквы не замечены', '.replace(/[ABCEHKMOPTXYacekopxy]/g, c => LOOKALIKE[c])', '.replace(/[ABCEHKMOPTXY]/g, c => LOOKALIKE[c])'],
  ['подсказка: регистр не приводится', "  .toLowerCase()\n", ''],
  ['подсказка: пробелы и невидимые знаки не убираются', "  .replace(/[\\s\\p{Z}\\p{Cc}\\p{Cf}]/gu, '')\n", ''],
  ['подсказка: табуляция и управляющие знаки не убираются', "  .replace(/[\\s\\p{Z}\\p{Cc}\\p{Cf}]/gu, '')", "  .replace(/[ \\p{Cf}]/gu, '')"],
  ['подсказка: виды тире не сводятся', "  .replace(/\\p{Pd}/gu, '-')\n", ''],
  ['подсказка: ё и е не сводятся', "  .replace(/ё/g, 'е')\n", ''],
  ['подсказка: ведущие нули не убираются', "  .replace(/(?<!\\d)0+(?=\\d)/g, '');", ';'],
  ['подсказка: нули убираются и внутри числа', "  .replace(/(?<!\\d)0+(?=\\d)/g, '');", "  .replace(/0+(?=\\d)/g, '');"],
  ['наблюдения без ключа не замечены', "if (unkeyedMain.length) issues.push({ code: 'unkeyed'", "if (false) issues.push({ code: 'unkeyed'"],
  ['одно предъявление считается повтором', 'const inMain = p.main.length >= 2 ? steady(p.main) : null;', 'const inMain = p.main.length >= 1 ? steady(p.main) : null;'],
  ['разные раскрытые значения у одной точки не замечены', 'const conflict = sides.size > 1;', 'const conflict = sides.size > 2;'],
  ['спорными названы не все предъявления точки', 'if (conflict) for (const side of sides.values()) for (const oi of side) disputed[oi] = true;', 'if (conflict) for (const side of [...sides.values()].slice(1)) for (const oi of side) disputed[oi] = true;'],
  ['спорное значение продолжает судить варианты', 'const want = O.map((o, oi) => (disputed[oi] ? null : revealed[oi]));', 'const want = O.map((o, oi) => revealed[oi]);'],
  ['спорное значение выдаётся за отсутствие значения', "    if (disputed[oi]) state = 'disputed';\n    else if (want[oi] !== null) {", '    if (want[oi] !== null) {'],
  ['предъявление без значения участвует в споре', '        if (revealed[oi] === null) continue;\n', ''],
  ['разногласие варианта на точке не откладывается', '      unsettle([...inMain.hard, ...inMain.soft], p.main);\n', ''],
  ['«то отвечает, то воздерживается» на точке не откладывается', 'unsettle([...inMain.hard, ...inMain.soft], p.main);', 'unsettle(inMain.hard, p.main);'],
  ['непосчитанная клетка названа неопределённой', 'if (T[index.get(id)][oi] !== MISSING) E[index.get(id)][oi] = UNSTABLE;', 'E[index.get(id)][oi] = UNSTABLE;'],
  ['неопределённый ответ считается содержательным', "      else if (t === UNSTABLE) unstable++;\n", ''],
  ['остаток считается по сырым ответам', 'for (let vi = 0; vi < V; vi++) {\n      const t = E[vi][oi];\n      if (t === MISSING) missing++;', 'for (let vi = 0; vi < V; vi++) {\n      const t = T[vi][oi];\n      if (t === MISSING) missing++;'],
  ['выжившие варианты считаются по сырым ответам', 'for (const oi of valued) {\n        const t = E[vi][oi];', 'for (const oi of valued) {\n        const t = T[vi][oi];'],
  ['разногласие варианта на точке считается опровержением', 'if (blind(t)) miss = true;', 'if (t === MISSING) miss = true;'],
  ['спор о значении не даёт пробела', "if (p.conflict) {\n      gaps.push({ id: 'C:' + p.situation", "if (false) {\n      gaps.push({ id: 'C:' + p.situation"],
  ['«то отвечает, то воздерживается» на точке не даёт пробела', 'if (p.hard.length > 0 || p.soft.length > 0) {', 'if (p.hard.length > 0) {'],
  ['смена ответа на точке не даёт пробела', 'if (p.hard.length > 0 || p.soft.length > 0) {', 'if (p.soft.length > 0) {'],
  ['в счёт разногласий входят только смены ответа', 'unstable: repeated.filter(p => p.hard.length > 0 || p.soft.length > 0).length,', 'unstable: repeated.filter(p => p.hard.length > 0).length,'],
  ['число спорных точек не считается', 'conflicts: repeated.filter(p => p.conflict).length,', 'conflicts: 0,'],
  ['число наблюдений с ключом не считается', 'keyed: main.length - unkeyedMain.length,', 'keyed: main.length,'],
  ['в пробеле не названо разногласие варианта', "    if (r.unstable) parts.push(`вариантов, отвечающих на эту точку по-разному: ${r.unstable}`);\n", ''],
  ['в пробеле не названо непосчитанное', "    if (r.missing) parts.push(`не посчитано ответов: ${r.missing} из ${V}`);\n", ''],
  ['у неразличимых вариантов не названа неопределённость ответов', "  if (unstableMain) dim.push('часть ответов на повторных точках не определена');\n", ''],
  ['у неразличимых вариантов не названо непосчитанное', "  if (missingMain) dim.push('часть ответов не посчитана');\n", ''],
  // подтверждение свежести
  ['наблюдение без ключа свежести не мешает', 'c.fresh = c.obs.length > 0 && c.seen === false && c.unkeyed.length === 0 && known.length === 0;', 'c.fresh = c.obs.length > 0 && c.seen === false && known.length === 0;'],
  ['известное наблюдение без ключа свежести не мешает', 'c.fresh = c.obs.length > 0 && c.seen === false && c.unkeyed.length === 0 && known.length === 0;', 'c.fresh = c.obs.length > 0 && c.seen === false && c.unkeyed.length === 0;'],
  ['свежесть подтверждается без заявления', 'c.fresh = c.obs.length > 0 && c.seen === false && c.unkeyed.length === 0 && known.length === 0;', 'c.fresh = c.obs.length > 0 && c.seen !== true && c.unkeyed.length === 0 && known.length === 0;'],
  ['скопление из одного контроля названо свежим', 'c.fresh = c.obs.length > 0 && c.seen === false && c.unkeyed.length === 0 && known.length === 0;', 'c.fresh = c.seen === false && c.unkeyed.length === 0 && known.length === 0;'],
  ['наблюдение без ключа в чужом свежем скоплении снимает свежесть со всех', 'const known = live.filter(c => c.seen !== false).flatMap(unkeyedIn).sort((a, b) => a - b);', 'const known = live.flatMap(unkeyedIn).sort((a, b) => a - b);'],
  ['непомеченное скопление без ключей свежести не мешает', 'const known = live.filter(c => c.seen !== false).flatMap(unkeyedIn).sort((a, b) => a - b);', 'const known = live.filter(c => c.seen === true).flatMap(unkeyedIn).sort((a, b) => a - b);'],
  ['известные наблюдения без ключа перечислены по скоплениям', 'const known = live.filter(c => c.seen !== false).flatMap(unkeyedIn).sort((a, b) => a - b);', 'const known = live.filter(c => c.seen !== false).flatMap(unkeyedIn);'],
  ['неподтверждённая свежесть не даёт пробела', 'if (c.seen !== false || c.fresh) continue;', 'continue;'],
  ['пробел о свежести выдаётся и подтверждённым скоплениям', 'if (c.seen !== false || c.fresh) continue;', 'if (c.seen !== false) continue;'],
  ['заявленные свежими скопления не считаются отдельно', 'declared: live.filter(c => c.seen === false).length,', 'declared: live.length,'],
  ['подтверждённые свежие скопления подменены заявленными', 'confirmed: live.filter(c => c.fresh).length,', 'confirmed: live.filter(c => c.seen === false).length,'],
  ['в списке свежих скоплений без ключа оказались известные', 'unkeyed: live.filter(c => c.seen === false && c.unkeyed.length > 0).map(', 'unkeyed: live.filter(c => c.unkeyed.length > 0).map('],
  ['в сводке подтверждённые свежие скопления подменены заявленными', 'подтверждено ${x.fresh.confirmed}`', 'подтверждено ${x.fresh.declared}`'],
  ['в сводке не названа развилка с неподтверждённой свежестью', "свежесть не подтверждена — ${factors('factor-unconfirmed')}", "свежесть не подтверждена — ${factors('factor-seen')}"],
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
  ['чужая схема принимается', 'if (input.schema !== IN) {', 'if (false) {'],
  ['прежняя версия входа принимается', 'if (input.schema !== IN) {', 'if (input.schema !== IN && input.schema !== IN_OLD) {'],
  ['причина отказа прежней версии не названа', 'const why = input.schema === IN_OLD ? ', 'const why = false ? '],
  ['пустой ключ точки принимается', "situation: text(o.situation, `${where}.situation`) || null,", 'situation: (typeof o.situation === \'string\' && o.situation) || null,'],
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

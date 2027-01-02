# residual · точная схема входа и выхода

Версии: вход `hq110.residual.input/1`, выход `hq110.residual.output/1`. Обе строки экспортируются как `SCHEMA.input` и `SCHEMA.output`.

Форма выхода записана ещё раз в проверках (`OUTPUT` в `residual.test.cjs`) и сверяется на каждом результате: лишний ключ, пропавший ключ или чужой тип проверку не проходят. Если этот файл и код разойдутся, верить проверке.

**Скаляр** — строка, конечное число или логическое значение. Сравнение точное и с учётом типа: `"1"` и `1` — разные ответы. **ID** — непустая строка. Целые в выходе неотрицательные.

## Вход

| Ключ | Тип | Нужен | Смысл |
|---|---|---|---|
| `schema` | `"hq110.residual.input/1"` | да | версия входа |
| `title` | строка | нет | подпись, переносится в выход |
| `language.id` | строка | нет | название языка описания |
| `language.terms` | [строка] | нет | словарь языка. Без него чужие слова не ищутся |
| `factors[]` | записи | нет | развилки. Если список задан, варианты ссылаются только на объявленные |
| `factors[].id` | ID | да | |
| `factors[].origin` | строка | нет | откуда развилка: текст, договорённость, решение |
| `factors[].fixed` | логическое | нет | закреплена решением, варьировать нельзя |
| `factors[].values` | [скаляр] | нет | разрешённые значения |
| `factors[].sources` | [ID источника] | нет | |
| `variants[]` | записи | да, не меньше одной | известные варианты |
| `variants[].id` | ID | да | |
| `variants[].factors` | {развилка: скаляр} | нет | значения развилок. Развилка без значения считается отдельным значением `null` |
| `variants[].sources` | [ID источника] | нет | |
| `groups[]` | записи | да | группы наблюдений |
| `groups[].id` | ID | да | |
| `groups[].seen` | логическое | нет | `true` — группа была известна при составлении вариантов. `false` — прямо заявлено, что не была. Без ключа свежей не считается |
| `groups[].dependsOn` | [ID группы] | нет | зависимые группы. Достаточно указать с одной стороны. Цепочка сливается целиком |
| `observations[]` | записи | да, можно пустой список | раскрытые наблюдения |
| `observations[].id` | ID | да | постоянный адрес |
| `observations[].group` | ID группы | да | |
| `observations[].value` | скаляр | нет | раскрытое значение. Если его нет, ключ не указывать. `null` — ошибка |
| `observations[].sources` | [ID источника] | нет | |
| `observations[].terms` | [строка] | нет | слова, которыми наблюдение описано |
| `observations[].independent` | логическое | нет | наблюдение независимого читателя |
| `observations[].observer` | строка | нет | кто наблюдал |
| `observations[].control` | логическое | нет | контроль: в основной счёт не входит |
| `observations[].situation` | строка | нет | ключ ситуации. Несколько предъявлений одной точки получают один ключ |
| `answers` | {вариант: {наблюдение: скаляр или `null`}} | да | `null` — вариант воздержался. Ключа нет — ответ не посчитан |
| `sources[]` | записи `{id}` | нет | полный перечень источников. Без него неиспользованный источник найти нельзя |
| `dismissed[]` | `{source, reason}` | нет | отсеянные источники с причиной. Только вместе с `sources` |
| `twins[]` | `{id, observations}` | нет | набор из двух и более неконтрольных наблюдений, где подмена несущественна и ответ меняться не должен |
| `options.minClusters` | целое от 1 | нет, 2 | граница списков «различимо меньше чем в N скоплениях». Это не порог зачёта: полная раскладка дана независимо от неё |
| `options.maxPairs` | целое от 0 | нет, 500 | предел длины списка слабых пар |

У записей `factors`, `variants`, `groups`, `observations`, `sources`, `twins` разрешён ключ `note`. Он не используется.

**Ошибки входа.** Счёт не идёт, `analyze` бросает `ResidualError` с полями `code` и `where`.

| `code` | Когда |
|---|---|
| `type` | поле не того типа; значение или ответ не скаляр; `value: null`; в наборе подмен меньше двух наблюдений |
| `schema` | `schema` не равна версии входа |
| `required` | нет `variants`, `groups`, `observations` или `answers`; вариантов ноль |
| `id` | у записи нет непустого строкового `id` |
| `duplicate` | ID повторяется внутри списка; источник отсеян дважды |
| `option` | `minClusters` или `maxPairs` вне допустимого |
| `unknownSource` | ссылка на необъявленный источник, когда `sources` задан |
| `unknownFactor` | вариант называет необъявленную развилку, когда `factors` задан |
| `unknownGroup` | группа наблюдения или зависимости не объявлена |
| `unknownVariant` | строка ответов для необъявленного варианта |
| `unknownObservation` | ответ или подмена для необъявленного наблюдения |
| `dismissedWithoutSources` | отсев задан без `sources` |
| `twinControl` | контрольное наблюдение в наборе подмен |

## Выход

Порядок везде постоянный: по ID в порядке кодов символов, если не сказано иначе. `issues` идут по `code`, затем по `where`; `where` называет запись по её ID, например `observations.н04.value`. Перестановка входа выход не меняет.

```
schema     "hq110.residual.output/1"
title      строка | null
language   строка | null                       // language.id
counts     { variants, observations, valued, situations, independent, controls, groups, clusters,
             factors, sources: целое | null, twins, missingAnswers, gaps, issues }
clusters   [ { id, groups: [ID], seen: true | false | null, observations, controls } ]
```

`counts.observations`, `valued`, `situations`, `independent`, `clusters`, `missingAnswers` считают только основные наблюдения, без контроля. `clusters` перечисляет все скопления; ID скопления — наименьший ID его групп. `seen` у скопления: `true`, если известна хоть одна группа; `false`, только если все группы помечены `seen: false`; иначе `null`.

```
unexplained
  total        { valued, byAll, bySome, byNone, undetermined, noValue, situations: { valued, byNone } }
  byCluster    [ { cluster, valued, byAll, bySome, byNone, undetermined, variants: ВЫЖИЛО } ]
  byGroup      [ { group, cluster, valued, byAll, bySome, byNone, undetermined, variants: ВЫЖИЛО } ]
  list         [ { id, group, cluster, kind: "contradicted" | "silent", answered, abstained, distinct,
                   situation: строка | null, sources: [ID] } ]
  undetermined [ { id, group, cluster, missing } ]
  variants     ВЫЖИЛО

ВЫЖИЛО = { explainAll, neverContradicted, unknown, contradicted, noRule: логическое }
```

- `byAll`, `bySome`, `byNone` — раскрытое значение дали все варианты, часть, ни один. `undetermined` — никто не дал, но посчитаны не все ответы.
- `list` — наблюдения `byNone`. `contradicted`: кто-то ответил, и все ответившие иначе. `silent`: все воздержались.
- `ВЫЖИЛО` — только числа вариантов, состав не выдаётся. `contradicted`: вариант хоть раз ответил иначе. `unknown`: не опровергнут, но часть его ответов не посчитана. `neverContradicted`: не опровергнут и посчитан полностью. `explainAll`: из них дал раскрытое значение везде. `noRule`: опровергнут каждый вариант.
- `byGroup` дан справочно. Зависимые группы остаются одним свидетельством, поэтому пробел «ни одно правило» выдаётся по скоплению.

```
distinguish
  complete      логическое                     // все ответы основного счёта посчитаны
  observations  [ { id, group, cluster, distinct, abstained, missing, split: [целое], informative, softOnly } ]
  clusters      [ { cluster, observations, informative, softOnly, classes: [[ID]] } ]
  groups        [ { group, cluster, observations, informative, softOnly, classes: [[ID]] } ]
  classes       [[ID]]
  pairs         { classes, total, min, byHard: {число: целое}, byFresh: {число: целое},
                  weak: [ { a, b, hard: [скопление], soft: [скопление], unknown: [скопление], fresh } ],
                  weakTotal, truncated }
  factors       [ { id, origin: строка | null, fixed, values: [скаляр | null],
                    pairs, never, soft, unknown, contexts, contextsHard, depends,
                    clusters: [ { cluster, pairs, seen } ], fresh,
                    byValues: [ { a, b, pairs, never, clusters: [ID] } ] } ]
```

- `distinct` — сколько разных содержательных ответов дали варианты. `split` — размеры этих групп по убыванию. `informative`: `distinct` не меньше двух. `softOnly`: ответ один, но кто-то воздержался.
- `classes` — варианты с одинаковой строкой таблицы, включая непосчитанные клетки. Классы идут по наименьшему ID, никакого порядка по качеству нет.
- `pairs` — пары классов; `a` и `b` — первые варианты классов. `hard`: скопления, где оба ответили по-разному. Для скоплений без жёсткого различия: `soft` — есть «один ответил, другой воздержался», `unknown` — есть непосчитанный ответ; одно другого не заслоняет. `fresh` — сколько из `hard` свежих. `byHard[k]` и `byFresh[k]` — число пар с `k` такими скоплениями. `weak` — пары с `hard` меньше `min`, сначала с наименьшим числом; `weakTotal` — сколько их всего.
- `factors` — только пары вариантов, отличающихся ровно одной развилкой. `never`: такие пары без жёсткого различия; из них `soft` и `unknown`. `contexts` — сколько наборов остальных развилок дают такую пару, `contextsHard` — в скольких из них различие видно. `depends`: различие видно не во всех наборах, то есть развилки взаимодействуют. `clusters` — где пары различаются; `fresh` — сколько из этих скоплений свежих. Значения идут по типу, затем по величине.

```
sources   { given: false, unsourced }
        | { given: true, total, unused: [ID], dismissed: [ { source, reason } ], noReason: [ID],
            linked, observedOnly: [ID], languageOnly: [ID], onlyUnexplained: [ID], unsourced }
unsourced = { variants: [ID], factors: [ID], observations: [ID] }
```

`unused`: никто не ссылается и источник не отсеян. `noReason`: отсеян без причины. `observedOnly`: ссылаются только наблюдения, связанного варианта или развилки нет. `languageOnly`: ссылается только язык. `onlyUnexplained`: все раскрытые наблюдения источника никто не объясняет. `linked`: хоть у одного варианта или развилки есть источник. Контрольное наблюдение использованием не считается.

```
outside   { vocabulary, independent, inside, uncomputed, unvalued,
            list: [ { id, group, cluster, observer: строка | null,
                      reasons: ["terms" | "silent" | "contradicted"], terms: [строка], sources: [ID] } ],
            terms: [ { term, observations: [ID] } ] }
twins     [ { id, observations: [ID], stable, hard: [вариант], soft: [вариант], unknown, valueDiffers } ]
controls  { total, valued, bySome, byNone, undetermined, explained: [ID] }
gaps      [ { id, kind, address: {…}, unknown: строка, related: {…} } ]
issues    [ { code, where, text, ids?: [ID] } ]
```

- `outside.list` — независимые наблюдения вне языка. `terms`: есть слово вне словаря. `silent`: все варианты воздержались. `contradicted`: все ответившие иначе. Остальные независимые разложены на `inside`, `uncomputed`, `unvalued`. `outside.terms` — чужие слова по всем основным наблюдениям.
- `twins`: вариант `hard` дал внутри набора два разных ответа; `soft` — то отвечает, то воздерживается; `unknown` — число вариантов, где помешало непосчитанное; `valueDiffers` — раскрытые значения внутри набора разные.
- `controls`: `bySome` — сколько контрольных наблюдений объяснил хоть один вариант, `explained` — какие.

## Пробелы

ID строится из ID входа и не зависит от остального материала. Пробел исчезает из списка, когда выполняется условие в последнем столбце.

| `kind` | ID | `address` | `related` | Исчезает, когда |
|---|---|---|---|---|
| `no-rule` | `N` | `{}` | `{}` | есть вариант, не расходящийся ни с одним раскрытым значением |
| `no-rule-cluster` | `N:скопление` | `{cluster}` | `{}` | то же внутри скопления |
| `unexplained` | `R:наблюдение` | `{observation, group, cluster, sources}` | `{}` | хоть один вариант даёт раскрытое значение |
| `undetermined` | `U:наблюдение` | `{observation, group, cluster}` | `{}` | посчитаны все ответы |
| `indistinct` | `D:первый вариант класса` | `{variants}` | `{}` | строки вариантов в таблице различаются |
| `factor` | `F:развилка` | `{factor}` | `{values}` | соседние варианты жёстко различаются хоть в одном скоплении |
| `factor-weak` | `F:развилка` | `{factor, clusters}` | `{values}` | таких скоплений не меньше `minClusters` |
| `factor-seen` | `F:развилка` | `{factor, clusters}` | `{values}` | среди них есть свежее |
| `fixed` | `X:развилка` | `{factor}` | `{values}` | у закреплённой развилки одно значение |
| `source` | `S:источник` | `{source}` | `{}` | на источник есть ссылка или он отсеян |
| `source-no-reason` | `S:источник` | `{source}` | `{}` | у отсева есть причина |
| `source-no-rule` | `S:источник` | `{source}` | `{observations}` | на источник ссылается вариант или развилка |
| `outside` | `O:наблюдение` | `{observation, group, cluster, sources}` | `{terms}` | чужих слов нет, и неверно, что все варианты молчат или все ответившие отвечают иначе |
| `term` | `T:слово` | `{term}` | `{observations}` | слово в словаре |
| `twin` | `M:набор` | `{twin, observations}` | `{variants}` | каждый вариант отвечает внутри набора одинаково и раскрытые значения совпадают |

`source-no-rule` выдаётся, только если `linked`. Иначе вместо множества пробелов одно замечание `noLanguageSources`.

Если у наблюдения `unexplained` часть ответов перестаёт быть посчитанной, пробел переходит в `undetermined`: вывод по нему снова невозможен.

## Замечания ко входу

Счёт идёт, замечание попадает в `issues`.

| `code` | Что значит |
|---|---|
| `unknownKey` | неизвестный ключ, значение не использовано |
| `emptyGroup` | в группе нет наблюдений |
| `missingAnswers` | часть ответов основного счёта не посчитана |
| `mixedFactors` | у части вариантов развилки не заданы (`ids`), в счёт развилок они не входят |
| `sameFactors` | у вариантов одинаковые значения всех развилок (`ids`) |
| `undeclaredValue` | значение развилки не входит в объявленные |
| `fixedVaried` | закреплённая развилка варьируется |
| `noNeighbours` | нет пары вариантов, отличающихся только этой развилкой |
| `noSources` | список источников не задан |
| `noLanguageSources` | ни у одного варианта и развилки нет источников |
| `dismissedUsed` | источник отсеян и одновременно использован |
| `noIndependent` | независимых наблюдений нет: пустой список «вне языка» ничего не значит |

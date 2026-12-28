# HQ-UI01-SCOUT-VERIFIED-RESULT-COST-DETAIL · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №929](https://github.com/myenotshop/Crypto/pull/929), автор myenotshop, head `c5f71d9755feee91855e7b17537628193500f55a`.
- Рабочая база: `86c064b9ed6efa37f93ce33708c870239779d4fd`, дерево `3df9dac5d890e157fbbab998cc1bab9a144510e1` (сверено).
- Независимость: запись `-до.md` и её выводы не читала. Был открыт итог предыдущей задачи (PACKAGED-LOCAL-HISTORY-PAGE), это другой вопрос.

Для Стаса — теперь по подтверждённой учебной попытке можно увидеть вход, выход, результат до комиссий, комиссии и итог. Если исход неизвестен или запись повреждена, чисел нет. Проверено только на синтетике, в продукт не внесено.

## Решение

Отдельная лабораторная программа `history_money.py`, контракт `enot-scout-cost-detail/1`, вывод только JSON в stdout. 35 модулей reader, каталог, отчёт, UI, ZIP и схемы хранения не изменены.

1. Проверяется SHA-256 `history_catalog.py`, исполняются ровно эти байты. В памяти расширена одна строка дочернего чтения: то же чтение, которое подтверждает результат, отдаёт проводки счетов. Второго чтения нет.
2. Числа открываются, только если запись подтвердил как `result` ровно один из указанных комплектов. Неопознанный комплект в списке даёт код 2 без списка, иначе он скрыл бы неоднозначность.
3. Родительский процесс не доверяет суммам и пересчитывает их из проводок: непрерывность остатка от 101, комиссия 1 за сторону, `gross = exit - entry`, `net = gross - fees.total = остаток - 101`. Расхождение даёт `not_reconciled` без чисел.
4. Итог сверяется с вариантом, где деньги резервируются при входе. Если варианты расходятся или резервный не рассчитан, ставится `basis_dependent` без чисел.

| Ситуация | Что в ответе |
|---|---|
| `closed` | вход, выход, gross, комиссии входа, выхода и всего, net |
| `pass`, `capital`, `denied` | доказанные нули, вход и выход null |
| `missing_exit`, `withheld`, `outcome_unproven`, `basis_dependent` | только состояние, все числа null |
| план, отказ, неоднозначность, повреждение, чужой комплект | `accounts:null` |

Единица — условная целая, не валюта, количество 1. Funding, спред и проскальзывание имеют значение null и `not_modelled`: в примере их нет, поэтому **net здесь «после комиссий», а не «после всех расходов»**. `local`, `A`, `B` — отдельные счета вариантов одного решения, суммы нигде нет.

## Контрпримеры: почему нельзя просто показать поля reader

| Случай, вариант local | Поля reader как есть | Новый контракт |
|---|---|---|
| обычный | net 6, комиссии 2 | 60 → 68, gross 8, комиссии 1+1, net 6 |
| нет цены выхода | net null, **комиссии 1**, похоже на полный расход | `missing_exit`, чисел нет |
| запрет входа A получен после решения | **net −7, комиссии 2**; с резервом 0 и 0 | `basis_dependent`, чисел нет |
| испорчена квитанция исхода | в сохранённой странице всё ещё «+6 чистыми» | `unconfirmed`, чисел нет |

Случаи 2 и 3 получены подменой учебного продолжения и разрешений в тестовом профиле. Штатная кнопка всегда использует обычный пример. Старый отчёт истории денег не показывает вовсе.

## Проверки

Python 3.13, Linux, комплекты `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157` (старый) и `8e65772b36f8008a801cc556d2917a1040e536ba` (формат 39).

- Новый набор: 14 тестов, OK. 11 сценариев на обоих комплектах, ещё 2 (отказ по котировке, конфликт ленты) только на новом: в старом нет типизированных отказов. Ожидаемые цены выписаны вручную из синтетической ленты, не из проводок.
- Повреждения: 9 видов на обоих комплектах, а также подмена суммы на странице с перевыпуском описи и печати. Чисел нет ни в одном.
- Изменение источника во время чтения, неоднозначность, чужой комплект, запуск без `--closed` или без `-I`: чисел нет. Профиль до и после совпал, включая mtime.
- Чувствительность тестов: сначала две ослабленные проверки (сходимость итога, предварительная сверка комплектов) остались незамеченными. Добавлены два теста. После этого пойманы все 9 мутаций.
- Прежние наборы на базе и после правки прошли: history_catalog 5, history_report 14, history_page 9, history_save 11, history_compare 21, accounting 12, snapshot_catalog 11, catalog_launch 11, test_package код 0.

## Ограничения

- Полностью согласованную подделку профиля, где пересобраны журнал и все квитанции, программа не отличит. Это прежняя граница доверия.
- Единственность комплекта — среди указанных. У `4aee75359d90ca00f182d3037f091897ee05bd15` тот же движок, что у `8e65772b…`: если указать оба, будет `ambiguous`.
- Все попытки используют один пример. Повторы не дают новой статистики, а числа раскрытой попытки подсказывают исход соседнего нераскрытого плана. Это записано в поле `limit`.
- При `outcome_unproven` скрыт и вариант B, хотя его отказ от входа известен. Выбрана осторожная сторона.
- `withheld` скрывает и уже уплаченную комиссию входа, чтобы её не приняли за полный расход.
- `--closed` остаётся обещанием пользователя. Windows, NTFS, Tk и настоящие профили не проверялись. Нужны LF-концы строк, иначе закреплённый SHA не совпадёт.
- Расход квоты из этого запуска не виден. Fast, доплаты, новые ASK и повторные запуски не использовались.

## Воспроизведение

Блок ниже — полный diff от точной базы. SHA-256 файла `money.patch`: `af44027f9e738441fd36275377047d7e4190f46086f35e0a691f7ba68ac66d80`.

~~~sh
git fetch origin enot-ui01-packaged-page-ack914
git worktree add --detach ../money 86c064b9ed6efa37f93ce33708c870239779d4fd
sed -n '/^~~~~diff$/,/^~~~~$/p' "обсуждения/обмен/HQ-UI01-SCOUT-VERIFIED-RESULT-COST-DETAIL-ответ.md" | sed '1d;$d' > money.patch
sha256sum money.patch && git -C ../money apply "$PWD/money.patch"
# OLD_KIT и NEW_KIT: git archive SHA tools/enot-eval tools/brain02, распакованный в отдельную папку
cd ../money && python3 -B tools/scout-ui/test_history_money.py OLD_KIT NEW_KIT
python3 -I -B tools/scout-ui/history_money.py --closed PROFILE SHA=KIT
~~~

~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index bf4cb4e..1628aaf 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -85,3 +85,14 @@ SHA-256 четырёх программ закреплены в `history_page.py
 
 
 Отказ здесь означает проверенное основание отказа, **не доказательство отсутствия виртуального входа либо остатка**. Например, `TapeConflict` может возникнуть при раскрытии после плана; итог скрыт, остаток возможен. Это видно и при неоднозначном комплекте. Структурные пары «целая запись / специальный отказ» требуют объектов в обеих папках sessions и receipts; противоречащий им JSON не отображается как сводка. Отчёт явно обозначен как учебный: происхождение от рыночного наблюдения не подтверждено.
+
+## Исход и расходы подтверждённого результата (лаборатория, не в ZIP)
+
+`history_money.py` отдаёт JSON по контракту `enot-scout-cost-detail/1`. Каталог, reader и отчёт не меняются: закреплённые байты каталога выполняются как есть, но его единственное проверенное чтение дополнительно передаёт проводки счетов.
+
+```sh
+python3 -I -B tools/scout-ui/history_money.py --closed PROFILE SHA=KIT [SHA=KIT ...]
+python3 -B tools/scout-ui/test_history_money.py OLD_KIT NEW_KIT
+```
+
+Числа есть только при `evidence:result` и `detail:recalculated`: вход, выход, `gross`, комиссии по сторонам, `net`. Они пересчитаны из проводок заново: `gross = exit - entry`, `net = gross - fees.total`. Единица — условная целая, не валюта. `local`, `A` и `B` — варианты одного решения с отдельными счетами, складывать их нельзя. Состояния `missing_exit`, `withheld`, `outcome_unproven` и `basis_dependent` (вариант с резервом даёт другой итог или не рассчитан) не содержат чисел. `other_costs` со значениями null означает «не моделировалось», а не ноль. План, отказ, неоднозначность и неподтверждённая запись дают `accounts:null`. Код 2 — без списка. После правки `history_catalog.py` обновить его SHA-256 в `history_money.py`.
diff --git a/tools/scout-ui/history_money.py b/tools/scout-ui/history_money.py
new file mode 100644
index 0000000..ba5946a
--- /dev/null
+++ b/tools/scout-ui/history_money.py
@@ -0,0 +1,175 @@
+"""Read-only cost detail of confirmed results. Laboratory tool, not in the ZIP.
+
+python3 -I -B history_money.py --closed PROFILE SHA=KIT [SHA=KIT ...]
+
+The catalog runs unchanged except that its ONE verified read also hands over the
+account rows it has just recomputed. Numbers appear only for a result confirmed by
+exactly one supplied kit, and only after an independent recalculation here.
+Exit code 0: answer. 2: refusal with no episodes and no numbers.
+"""
+import contextlib, io, json, sys
+from hashlib import sha256
+from pathlib import Path
+
+CONTRACT = 'enot-scout-cost-detail/1'
+CATALOG = '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'
+INITIAL, FEE = 101, 1        # the only registered fixture rules; anything else is refused
+ROLES = ('local', 'A', 'B')  # separate accounts, alternatives of one decision
+KNOWN = ('closed', 'pass', 'capital', 'denied')
+UNKNOWN = ('missing_exit', 'withheld')
+FITS = {'совместимый план': 'plan', 'проверенный результат': 'result', 'проверенный отказ': 'refusal'}
+UNITS = dict(money='synthetic_integer_unit', quantity='one_synthetic_unit', real_currency=None)
+NOT_MODELLED = dict(funding=None, spread=None, slippage=None, state='not_modelled')
+LIMIT = ('Синтетический учебный пример, не рыночные данные и не сделки. local, A и B — отдельные варианты одного '
+         'решения со своим счётом, их нельзя складывать. net учитывает только комиссии примера: funding, спред и '
+         'проскальзывание не моделировались и неизвестны. Все попытки используют один и тот же пример, поэтому '
+         'повторы не являются независимыми наблюдениями, а число раскрытой попытки подсказывает исход нераскрытой')
+
+ANCHOR = "    out['read'] = 'result' if store.read(name)[1] else 'plan'\n"
+PROBE = r'''    checked = store.read(name)
+    out['read'] = 'result' if checked[1] else 'plan'
+    if checked[1]:
+        report = checked[3]
+        single = report['single_case']
+        variants = report['entry_round']['variants'] if single else []
+        out['money'] = dict(
+            basis=report['ledger_basis'], initial=app.case.linked.INITIAL, fee=app.case.linked.FEE,
+            roles=single and {role: dict(
+                state=v['state'], net=v['net'], fees=v['fees'],
+                rows=[{k: r[k] for k in ('action', 'before', 'after', 'locked', 'fee', 'net')} for r in v['ledger']],
+                reserve=[s and [s['net'], s['fees']] for s in (x['accounts'][role]['settled'] for x in variants)])
+                for role, v in single['values'].items()})
+'''
+
+
+class Refused(Exception):
+    pass
+
+
+def need(ok, reason):
+    if not ok:
+        raise Refused(reason)
+
+
+def catalog():
+    """A private module made from exactly the pinned bytes, with one extended read."""
+    path = Path(__file__).with_name('history_catalog.py')
+    raw = path.read_bytes()
+    need(sha256(raw).hexdigest() == CATALOG, 'Каталог не совпадает с закреплённым SHA-256')
+    space = {'__name__': 'history_catalog', '__file__': str(path)}
+    exec(compile(raw, str(path), 'exec'), space)
+    need(space['CHILD'].count(ANCHOR) == 1, 'В каталоге нет ожидаемой точки чтения')
+    space['CHILD'] = space['CHILD'].replace(ANCHOR, PROBE)
+    return space
+
+
+def whole(*values):
+    return all(type(x) is int for x in values)
+
+
+def blank(state):
+    return dict(state=state, entry=None, exit=None, gross=None, fees=None, other_costs=None, net=None)
+
+
+def account(role):
+    """Recalculate one account from its rows. An unknown outcome carries no numbers at all."""
+    need(type(role) is dict and role['state'] in KNOWN + UNKNOWN, 'Незнакомое состояние счёта')
+    state, rows = role['state'], role['rows']
+    if state in UNKNOWN:
+        need(role['net'] is None, 'Неизвестный исход содержит итог')
+        return blank(state)
+    need(whole(role['net'], role['fees']), 'Итог или комиссии не целые')
+    cash, price = INITIAL, dict(enter=None, exit=None)
+    fees = dict(enter=0, exit=0)
+    for r in rows:
+        need(whole(r['before'], r['after'], r['locked'], r['fee']) and r['before'] == cash, 'Разрыв остатка счёта')
+        cash, action = r['after'], r['action']
+        if action == 'skip':
+            need(r['fee'] == 0 and r['after'] == r['before'], 'Пропуск изменил счёт')
+            continue
+        need(action in price and price[action] is None and r['fee'] == FEE, 'Неожиданная проводка или комиссия')
+        if action == 'enter':
+            need(price['exit'] is None, 'Вход после выхода')
+            paid = r['before'] - r['after'] - r['fee']
+            need(paid > 0 and r['locked'] == paid, 'Цена входа не сходится')
+        else:
+            paid = r['after'] - r['before'] + r['fee']
+            need(price['enter'] is not None and paid > 0 and r['locked'] == 0 and r['net'] == role['net'],
+                 'Цена выхода не сходится')
+        price[action], fees[action] = paid, r['fee']
+    traded = price['enter'] is not None
+    need(traded == (price['exit'] is not None) == (state == 'closed'), 'Состояние не следует из проводок')
+    gross = price['exit'] - price['enter'] if traded else 0
+    total = sum(fees.values())
+    need(total == role['fees'] and gross - total == role['net'] == cash - INITIAL, 'Расчёт итога не сходится')
+    # The same decision settled with an entry reserve must agree, or the number is a choice of method.
+    need(type(role['reserve']) is list, 'Нет варианта с резервом')
+    if not role['reserve'] or any(x != [role['net'], role['fees']] for x in role['reserve']):
+        return blank('basis_dependent')
+    return dict(state=state, entry=price['enter'], exit=price['exit'], gross=gross,
+                fees=dict(entry=fees['enter'], exit=fees['exit'], total=total),
+                other_costs=dict(NOT_MODELLED), net=role['net'])
+
+
+def detail(money):
+    need(type(money) is dict and money['basis'] == 'retrospective'
+         and whole(money['initial'], money['fee']) and (money['initial'], money['fee']) == (INITIAL, FEE),
+         'Незнакомые правила примера')
+    roles = money['roles']
+    if roles is None:
+        return {role: blank('outcome_unproven') for role in ROLES}
+    need(type(roles) is dict and set(roles) == set(ROLES), 'Незнакомый набор счетов')
+    return {role: account(roles[role]) for role in ROLES}
+
+
+def episode(row):
+    """Only one confirming kit and a result open the numbers; nothing else leaves this function."""
+    need(all(k['state'] != 'комплект не опознан' for k in row['kits']), 'Комплект не опознан')
+    fits = [k for k in row['kits'] if k['state'] in FITS]
+    kind = 'ambiguous' if len(fits) > 1 else FITS[fits[0]['state']] if fits else 'unconfirmed'
+    out = dict(id=row['id'], evidence=kind, kit=None, detail='not_applicable', accounts=None)
+    if kind in ('ambiguous', 'unconfirmed'):
+        return out
+    need(row['fit'] == fits[0]['sha'], 'Выбор комплекта противоречив')
+    out['kit'] = row['fit']
+    if kind == 'result':
+        try:
+            out.update(accounts=detail(fits[0]['raw']['money']), detail='recalculated')
+        except (Refused, LookupError, TypeError):
+            out['detail'] = 'not_reconciled'
+    return out
+
+
+def run(home, specs):
+    space = catalog()
+    need(specs and all(space['load_kit'](s)[1] for s in specs), 'Нужны только опознанные комплекты SHA=KIT')
+    stream = io.StringIO()
+    with contextlib.redirect_stdout(stream):
+        code = space['main'](home, specs, closed=True)
+    answer = json.loads(stream.getvalue())
+    need(code == 0 and answer['observed_same'] is True, 'Каталог отказал: источник недоступен или изменился')
+    return dict(precondition=answer['precondition'], episodes=[episode(r) for r in answer['episodes']])
+
+
+def main(args):
+    def emit(code, **values):
+        print(json.dumps(dict(contract=CONTRACT, synthetic=True, **values), ensure_ascii=False, indent=1))
+        return code
+
+    if len(args) < 3 or args[0] != '--closed' or any(not x.strip() or x.startswith('-') for x in args[1:]):
+        return emit(2, episodes=[], error='usage: history_money.py --closed PROFILE SHA=KIT [SHA=KIT ...]')
+    try:
+        return emit(0, units=UNITS, basis='retrospective', limit=LIMIT, **run(args[1], args[2:]))
+    except Refused as error:
+        reason = str(error)
+    except (OSError, ValueError, LookupError, TypeError, RecursionError):
+        reason = 'Источник или ответ каталога не подходит для безопасного чтения'
+    return emit(2, episodes=[], error=reason)
+
+
+if __name__ == '__main__':
+    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
+    if not sys.flags.isolated:
+        print('{"contract": "%s", "synthetic": true, "episodes": [], "error": "Run with: python3 -I -B"}' % CONTRACT)
+        raise SystemExit(2)
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_history_money.py b/tools/scout-ui/test_history_money.py
new file mode 100644
index 0000000..ea124f3
--- /dev/null
+++ b/tools/scout-ui/test_history_money.py
@@ -0,0 +1,301 @@
+"""Cost detail on disposable synthetic profiles. No network.
+
+python3 -B test_history_money.py OLD_KIT NEW_KIT
+"""
+import contextlib, copy, io, json, shutil, subprocess, sys, tempfile, unittest
+from concurrent.futures import ThreadPoolExecutor
+from pathlib import Path
+from unittest.mock import patch
+import history_catalog as c
+import history_money as m
+
+OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
+NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
+SAME = '4aee75359d90ca00f182d3037f091897ee05bd15'
+KITS = dict(zip((OLD, NEW), (str(Path(x).resolve()) for x in sys.argv[1:3])))
+sys.argv[:] = sys.argv[:1]
+SPECS = [f'{k}={v}' for k, v in KITS.items()]
+
+MAKE = r'''
+import json, shutil, sys
+from unittest.mock import patch
+code, home, op = sys.argv[1:]
+sys.path.insert(0, code + '/tools/enot-eval')
+import case_desktop as d
+s = d.Episodes(home)
+prepare, world, obs = d.case.prepare, d.case._world, d.case.fx.obs
+perm, _, name = op.partition('/')
+def future(_):
+    w = world('demo' if name == 'conflict' else name)
+    if name == 'conflict':
+        rows = w['messages'][d.case.A]
+        rows.append(dict(rows[-2], price=69, received_ms=d.case.Q+4999))
+    return w
+def shifted(v, at, *a, **k):
+    return obs(v + (1 if v == 60 else -1) if perm == 'quote' and at == d.case.T+1100 else v, at, *a, **k)
+fixture = perm if perm in ('held', 'held-b', 'unconfirmed', 'late-entry') else 'normal'
+with patch.object(d.case, 'prepare', lambda r: prepare(r, fixture)), patch.object(d.case, '_world', future), \
+        patch.object(d.case.fx, 'obs', shifted):
+    try:
+        n = s.new()
+        if perm == 'legacy':
+            p = s.paths(n)[1] / 'plan'
+            p.write_bytes(d.as_bytes(json.loads(p.read_bytes())[:3]))
+        if name:
+            s.reveal(n)
+    except (d.QuoteMismatch, d.TapeConflict) as e:
+        n = getattr(e, 'name', None) or n
+print(n)
+'''
+CASES = ('normal/', 'normal/demo', 'legacy/demo', 'normal/reverse', 'normal/even', 'normal/gap', 'normal/gap-both',
+         'held/demo', 'held-b/demo', 'unconfirmed/demo', 'late-entry/demo', 'quote/', 'normal/conflict')
+
+
+def closed(entry, out):
+    return dict(state='closed', entry=entry, exit=out, gross=out-entry, fees=dict(entry=1, exit=1, total=2),
+                other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=out-entry-2)
+
+
+# Written by hand from the synthetic tape: last price before the horizon, not from the ledger.
+A, B = closed(60, 68), closed(70, 65)
+WHAT = {
+    'normal/demo': (A, B), 'legacy/demo': (A, B),
+    'normal/reverse': (closed(60, 53), closed(70, 82)), 'normal/even': (A, closed(70, 72)),
+    'normal/gap': (m.blank('missing_exit'), B), 'normal/gap-both': (m.blank('missing_exit'),) * 2,
+    'held/demo': (m.blank('withheld'), B), 'held-b/demo': (A, m.blank('withheld')),
+    'unconfirmed/demo': (m.blank('outcome_unproven'),) * 2,
+    'late-entry/demo': (m.blank('basis_dependent'), B)}
+PASS = dict(state='pass', entry=None, exit=None, gross=0, fees=dict(entry=0, exit=0, total=0),
+            other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=0)
+
+
+def make(sha, home, op):
+    done = subprocess.run([sys.executable, '-I', '-B', '-c', MAKE, KITS[sha], str(home), op],
+                          capture_output=True, text=True)
+    if done.returncode:
+        raise AssertionError(done.stderr)
+    return done.stdout.strip()
+
+
+def ask(home, *specs):
+    stream = io.StringIO()
+    with contextlib.redirect_stdout(stream):
+        code = m.main(['--closed', str(home), *specs])
+    return code, json.loads(stream.getvalue())
+
+
+def numbers(x):
+    """Every number anywhere in an answer, however deep."""
+    if isinstance(x, dict):
+        return [n for v in x.values() for n in numbers(v)]
+    if isinstance(x, list):
+        return [n for v in x for n in numbers(v)]
+    return [x] if isinstance(x, (int, float)) and not isinstance(x, bool) else []
+
+
+class Money(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        cls.root = Path(tmp.name)
+        cls.home = cls.root / 'профиль с пробелом'
+        # The old build has no typed refusals to record.
+        jobs = [(sha, op) for sha in KITS for op in CASES if sha == NEW or op not in ('quote/', 'normal/conflict')]
+        # Separate homes while writing in parallel: the profile allows one writer.
+        with ThreadPoolExecutor(4) as pool:
+            names = list(pool.map(lambda i: make(jobs[i][0], cls.root / f'w{i}', jobs[i][1]), range(len(jobs))))
+        for i in range(len(jobs)):
+            shutil.copytree(cls.root / f'w{i}', cls.home, dirs_exist_ok=True)
+        cls.labels = dict(zip(names, jobs))
+        cls.before = c.tree(cls.home, True)
+        cls.code, cls.out = ask(cls.home, *SPECS)
+        cls.after = c.tree(cls.home, True)
+
+    def one(self, op='normal/demo', sha=NEW):
+        """A disposable copy of a single episode."""
+        name = next(n for n, x in self.labels.items() if x == (sha, op))
+        home = Path(tempfile.mkdtemp(dir=self.root)) / 'p'
+        for part in c.SECTIONS:
+            if (self.home / part / name).is_dir():
+                shutil.copytree(self.home / part / name, home / part / name)
+        return home, name
+
+    def silent(self, home, *specs, evidence='unconfirmed'):
+        code, out = ask(home, *(specs or SPECS))
+        self.assertEqual(code, 0)
+        self.assertEqual([(e['evidence'], e['accounts']) for e in out['episodes']], [(evidence, None)])
+        self.assertEqual(numbers(out), [])
+
+    def test_every_case_in_both_kits(self):
+        self.assertEqual((self.code, self.out['contract'], self.out['synthetic']), (0, m.CONTRACT, True))
+        self.assertEqual({e['id'] for e in self.out['episodes']}, set(self.labels))
+        for e in self.out['episodes']:
+            sha, op = self.labels[e['id']]
+            with self.subTest(kit=sha[:4], op=op):
+                self.assertEqual(e['kit'], sha)
+                if op in WHAT:
+                    local, leader = WHAT[op]
+                    idle = m.blank('outcome_unproven') if op == 'unconfirmed/demo' else PASS
+                    self.assertEqual((e['evidence'], e['detail']), ('result', 'recalculated'))
+                    self.assertEqual(e['accounts'], dict(local=local, A=leader, B=idle))
+                else:
+                    self.assertEqual((e['evidence'], e['accounts'], numbers(e)),
+                                     ('plan' if op == 'normal/' else 'refusal', None, []))
+
+    def test_profile_untouched_and_no_totals(self):
+        self.assertEqual(self.before, self.after)
+        self.assertEqual(set(self.out), {'contract', 'synthetic', 'units', 'basis', 'limit', 'precondition', 'episodes'})
+        for e in self.out['episodes']:
+            self.assertEqual(set(e), {'id', 'evidence', 'kit', 'detail', 'accounts'})
+            self.assertIn(set(e['accounts'] or m.ROLES), (set(m.ROLES),))
+
+    def test_ambiguous_kits_have_no_numbers(self):
+        home, _ = self.one()
+        self.silent(home, SPECS[1], f'{SAME}={KITS[NEW]}', evidence='ambiguous')
+
+    def test_wrong_reader_only(self):
+        self.silent(self.one()[0], SPECS[0])
+
+    def test_one_unknown_kit_refuses_everything(self):
+        home, _ = self.one()
+        for spec in (f'{SAME}={KITS[OLD]}', 'f' * 40 + '=' + KITS[NEW], f'{NEW}={self.root}/none'):
+            code, out = ask(home, SPECS[1], spec)
+            self.assertEqual((code, out['episodes'], numbers(out)), (2, [], []))
+        empty = Path(tempfile.mkdtemp(dir=self.root))
+        self.assertEqual(ask(empty, SPECS[1])[0], 0)
+        self.assertEqual(ask(empty, SPECS[1], f'{SAME}={KITS[OLD]}')[0], 2)
+
+    def test_damage_removes_numbers(self):
+        def append(p): p.write_bytes(p.read_bytes() + b' ')
+        def money(p): p.write_text(p.read_text().replace('+6', '+9'))
+        hits = {
+            'receipt': lambda h, n: append(h / 'receipts' / n / 'outcome'),
+            'plan receipt': lambda h, n: append(h / 'receipts' / n / 'plan'),
+            'journal': lambda h, n: append(h / 'sessions' / n / 'outcome/journal/released'),
+            'tape': lambda h, n: append(h / 'sessions' / n / 'outcome/journal/trial/outcome.json'),
+            'page number': lambda h, n: money(h / 'sessions' / n / 'outcome/screen/after.html'),
+            'seal': lambda h, n: append(h / 'disclosures' / n / 'complete'),
+            'seal lost': lambda h, n: shutil.rmtree(h / 'disclosures' / n),
+            'outcome lost': lambda h, n: shutil.rmtree(h / 'sessions' / n / 'outcome'),
+            'extra file': lambda h, n: (h / 'sessions' / n / 'outcome/x').write_text('6')}
+        for sha in KITS:
+            for label, hit in hits.items():
+                with self.subTest(kit=sha[:4], damage=label):
+                    home, name = self.one(sha=sha)
+                    was = c.tree(home)
+                    hit(home, name)
+                    self.assertNotEqual(c.tree(home), was)
+                    self.silent(home, f'{sha}={KITS[sha]}')
+
+    def test_resealed_page_number(self):
+        """A forged amount with a matching inventory receipt and seal still fails the reader's own recalculation."""
+        home, name = self.one()
+        page = home / 'sessions' / name / 'outcome/screen/after.html'
+        text = page.read_text()
+        self.assertIn('+6 чистыми', text)
+        page.write_text(text.replace('+6 чистыми', '+9 чистыми'))
+        receipt, seal = home / 'receipts' / name / 'outcome', home / 'disclosures' / name / 'complete'
+        old = receipt.read_bytes()
+        row = json.loads(old)
+        row[2] = c.tree(home / 'sessions' / name / 'outcome')
+        receipt.write_bytes(c.canon(row))
+        seal.write_bytes(seal.read_bytes().replace(old, c.canon(row)))
+        self.assertEqual(c.integrity(home, name), ('целая', 'result'))
+        self.silent(home, SPECS[1])
+
+    def test_source_changed_during_read(self):
+        home, name = self.one()
+        real = subprocess.run
+        def swap(*a, **k):
+            (home / 'sessions' / name / 'late').write_text('x')
+            return real(*a, **k)
+        with patch.object(subprocess, 'run', swap):
+            code, out = ask(home, SPECS[1])
+        self.assertEqual((code, out['episodes'], numbers(out)), (2, [], []))
+
+    def test_command_line(self):
+        home, _ = self.one()
+        script = str(Path(m.__file__).resolve())
+        def cli(*flags, args):
+            r = subprocess.run([sys.executable, *flags, '-B', script, *args], capture_output=True)
+            return r.returncode, json.loads(r.stdout.decode('utf-8'))
+        good = ['--closed', str(home), SPECS[1]]
+        code, out = cli('-I', args=good)
+        self.assertEqual((code, out['episodes'][0]['accounts']['local']['net']), (0, 6))
+        for flags, args in ((['-I'], good[1:]), (['-I'], good[:2]), (['-I'], ['--closed', '', SPECS[1]]), ([], good)):
+            code, out = cli(*flags, args=args)
+            self.assertEqual((code, out['episodes'], numbers(out)), (2, [], []))
+
+    def test_changed_catalog_is_not_executed(self):
+        folder = Path(tempfile.mkdtemp(dir=self.root))
+        (folder / 'history_catalog.py').write_bytes(Path(c.__file__).read_bytes() + b'\nraise SystemExit(7)\n')
+        with patch.object(m, '__file__', str(folder / 'history_money.py')):
+            code, out = ask(self.home, *SPECS)
+        self.assertEqual((code, out['episodes']), (2, []))
+
+
+class Recalculation(unittest.TestCase):
+    """The parent does not trust the child's sums."""
+    GOOD = dict(basis='retrospective', initial=101, fee=1, roles=dict(
+        local=dict(state='closed', net=6, fees=2, reserve=[[6, 2]], rows=[
+            dict(action='enter', before=101, after=40, locked=60, fee=1, net=None),
+            dict(action='skip', before=40, after=40, locked=60, fee=0, net=0),
+            dict(action='exit', before=40, after=107, locked=0, fee=1, net=6)]),
+        A=dict(state='missing_exit', net=None, fees=1, reserve=[None], rows=[
+            dict(action='enter', before=101, after=30, locked=70, fee=1, net=None)]),
+        B=dict(state='pass', net=0, fees=0, reserve=[[0, 0]], rows=[])))
+
+    def row(self, money):
+        return dict(id='x', fit=NEW, kits=[dict(sha=NEW, state='проверенный результат', raw=dict(money=money))])
+
+    def test_good(self):
+        self.assertEqual(m.episode(self.row(self.GOOD))['accounts'], dict(local=A, A=m.blank('missing_exit'), B=PASS))
+
+    def test_contradictions(self):
+        def at(*path, value):
+            x = copy.deepcopy(self.GOOD)
+            y = x
+            for k in path[:-1]:
+                y = y[k]
+            y[path[-1]] = value
+            return x
+        L = ('roles', 'local')
+        both = at(*L, 'net', value=7)  # the same wrong total in the summary and in the row
+        both['roles']['local']['rows'][2]['net'] = 7
+        bad = dict(both=both,
+            net=at(*L, 'net', value=7), fees=at(*L, 'fees', value=1), floats=at(*L, 'net', value=6.0),
+            boolean=at('fee', value=True), unit=at('initial', value=10100), basis=at('basis', value='entry_round'),
+            entry_fee=at(*L, 'rows', 0, 'fee', value=0), exit_fee=at(*L, 'rows', 2, 'fee', value=2),
+            price=at(*L, 'rows', 0, 'locked', value=61), gap=at(*L, 'rows', 2, 'before', value=41),
+            skip=at(*L, 'rows', 1, 'after', value=39), held=at(*L, 'rows', 2, 'locked', value=1),
+            row_net=at(*L, 'rows', 2, 'net', value=5), state=at(*L, 'state', value='pass'),
+            word=at(*L, 'state', value='won'), action=at(*L, 'rows', 1, 'action', value='funding'),
+            no_exit=at(*L, 'rows', value=self.GOOD['roles']['local']['rows'][:2]),
+            unknown_net=at('roles', 'A', 'net', value=0), idle=at('roles', 'B', 'state', value='closed'),
+            role=at('roles', 'C', value=self.GOOD['roles']['B']), empty=None, missing={})
+        for label, money in bad.items():
+            with self.subTest(label):
+                e = m.episode(self.row(money))
+                self.assertEqual((e['evidence'], e['detail'], e['accounts']), ('result', 'not_reconciled', None))
+
+    def test_reserve_disagreement(self):
+        for other in ([], [None], [[0, 0]], [[6, 2], [0, 0]]):
+            x = copy.deepcopy(self.GOOD)
+            x['roles']['local']['reserve'] = other
+            e = m.episode(self.row(x))
+            self.assertEqual(e['accounts']['local'], m.blank('basis_dependent'))
+            self.assertEqual(e['accounts']['B'], PASS)
+
+    def test_numbers_of_a_non_result_never_leave(self):
+        for state, kind in (('совместимый план', 'plan'), ('проверенный отказ', 'refusal'), ('неизвестно', 'unconfirmed')):
+            row = self.row(self.GOOD)
+            row['kits'][0]['state'] = state
+            if kind == 'unconfirmed':
+                row['fit'] = None
+            e = m.episode(row)
+            self.assertEqual((e['evidence'], e['accounts'], numbers(e)), (kind, None, []))
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
~~~~

"""Candidate layer for training kit 4: the learner picks ONE of the paper variants already shown in the plan, before reveal.

Used by training_kit4.py on top of the unchanged training_start.py (pinned) and training_choice.py (pinned, kit 3).
Nothing here computes prices, fees, risk or the model's local/A/B decisions; those stay the engine's.

Plan contract (read from the engine's own plan, no future): before['row']['answers'] holds, per role local/A/B,
one row per candidate symbol with status 'idea' (a paper order: entry, trigger, cancel, target levels) or 'pass'.
A role with at least one 'idea' is an enterable paper variant. A role with only 'pass' rows is NOT an entry:
it is shown as "без входа по плану" and cannot be chosen as a variant; the learner's own refusal is «пропуск».

Profile format 3 (enot-scout-training/3) = format 1 plus the section «Выбор». In it one receipt per episode:
  Выбор/<episode>.json = {"format": "enot-scout-choice/2", "synthetic": true, "profile": <mark id>, "episode": <id>,
                          "pin": <full plan pin>, "choice": "enter" | "skip", "variant": "local" | "A" | "B" | null,
                          "variant_rows": <sha256 of that role's plan rows> | null, "before_reveal": true}
canonical bytes only, published by an exclusive hard link of a fully written and re-read file, never replaced.
Reveal starts only after the receipt is read back intact for exactly this profile, id, pin and the same plan rows;
then an exclusive <episode>.reveal.json (enot-scout-choice-reveal/2) records the receipt digest before the engine runs.

After reveal the window shows the learner's line apart from the model's grid:
  skip    -> execution 0, no trade (a choice, not a refusal and not a missing choice);
  enter X -> the engine's verified account of variant X after fees, only if that account is closed with a confirmed
             net and its bought instrument is one of X's own planned ideas; otherwise "итог не подтверждён"
             with the engine's state (held, open, unknown), never a price, size, stop or zero invented here.
No best variant is substituted after the outcome; the other variants stay the model's scenarios.

Formats 1 and 2 open read-only: list and reading; no new attempt, no choice, no reveal, no migration.
A format-2 binary choice is shown as it was (вход/пропуск) with "вариант не фиксировался": no money is attributed.
Old kits refuse a format-3 profile by their own mark check. Integrity only, not a signature or a lock.
"""
import json, os, re, stat, types, uuid
from hashlib import sha256

PROFILE = 'enot-scout-training/3'
CHOICES = 'Выбор'
RECEIPT = 'enot-scout-choice/2'
REVEAL = 'enot-scout-choice-reveal/2'
ROLES = ('local', 'A', 'B')
KINDS = {'enter': 'бумажный вход по варианту плана', 'skip': 'пропуск'}
EPISODE = re.compile(r'[0-9]{8}-[0-9]{6}-[a-f0-9]{10}')
PIN = re.compile(r'[0-9a-f]{64}')
ANCHOR = re.compile(r'[0-9]{8}-[0-9]{6}-[a-f0-9]{10}\.reveal\.json')
PART = re.compile(r'\.part-[0-9a-f]{32}')
LEGACY = ('Профиль прежнего формата открыт только для чтения: выбор варианта до раскрытия в нём не фиксируется, '
          'новая попытка и раскрытие здесь недоступны. Для выбора варианта создайте новую тренировку')


class ChoiceRefused(ValueError):
    """The window hides results on ValueError; the reason is the text."""


def seal(path, number):
    place = sha256(os.path.normcase(str(path)).encode()).hexdigest()
    return (json.dumps(dict(format=PROFILE, synthetic=True, id=number, place=place), indent=1) + '\n').encode()


def receipt(profile, name, pin, kind, variant, rows):
    body = dict(format=RECEIPT, synthetic=True, profile=profile, episode=name, pin=pin, choice=kind,
                variant=variant, variant_rows=rows, before_reveal=True)
    return (json.dumps(body, ensure_ascii=False, indent=1) + '\n').encode()


def variants(before):
    """The plan's own paper variants, from the plan only. {role: dict(enter, rows, ideas)}; never the future."""
    answers = before['row']['answers']
    out = {}
    for role in ROLES:
        rows = [a for a in answers if a.get('actor') == role]
        ideas = [a['symbol'] for a in rows if a.get('status') == 'idea']
        digest = sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        out[role] = dict(enter=bool(ideas), rows=digest, ideas=ideas)
    return out


def paper_result(got, before, report):
    """The learner's own line after reveal. Only reads the engine's verified accounts; computes no money.

    kind: skip (execution 0), money (net, fees, paid of the chosen variant), unconfirmed (no confirmed net),
    legacy (format 1/2: no variant recorded) or damaged (choice not proven).
    """
    if got['state'] == 'legacy':
        return dict(kind='legacy', choice=got.get('choice'))
    if got['state'] != 'fixed':
        return dict(kind='damaged')
    if got['choice'] == 'skip':
        return dict(kind='skip', net=0)
    role = got['variant']
    plan = variants(before).get(role)
    if not plan or not plan['enter'] or plan['rows'] != got['variant_rows']:
        return dict(kind='damaged')
    summary = (report or {}).get('single_case')
    if not summary:
        return dict(kind='unconfirmed', role=role, why=(report or {}).get('status') or 'нет результата')
    value = summary['values'].get(role) or {}
    key, net = value.get('key'), value.get('net')
    verified = (report.get('status') == 'complete' or report.get('unused_permission') is not None)
    if (value.get('state') == 'closed' and type(net) is int and verified and key and key[1] in plan['ideas']
            and type(value.get('fees')) is int and type(value.get('paid')) is int):
        return dict(kind='money', role=role, net=net, fees=value['fees'], paid=value['paid'], symbol=key[1])
    return dict(kind='unconfirmed', role=role, why=value.get('state') or report.get('status') or 'нет результата')


def layer(base, chooser):
    """Bound to one loaded training_start module and the kit-3 choice layer built on it (for formats 1 and 2)."""
    need, Refused = base.need, base.Refused

    class Gate(chooser.Gate):
        """A format-3 mark with «Выбор» here; formats 1 and 2 are judged by the kit-3 gate unchanged."""
        def existing(self, name):
            path = self.real(self.outside(name))
            mark, home, choices = path / base.MARK, path / base.HISTORY, path / CHOICES
            try:
                need(os.path.lexists(mark), 'Это не папка тренировки: нет отметки. Содержимое не читалось')
                st = mark.lstat()
                need(not self.catalog.linked(mark) and mark.is_file() and st.st_nlink == 1 and st.st_size < 1000,
                     'Отметка тренировки подменена')
                raw = mark.read_bytes()
                found = re.search(rb'"id": "([0-9a-f]{32})"', raw)
                need(found, 'Отметка тренировки изменена или перенесена из другой папки')
                if raw != seal(path, found[1].decode()):
                    return super().existing(name)
                self.real(home)
                self.real(path / base.TEMP)
                self.real(choices)
                for folder, known in ((path, {base.MARK, base.HISTORY, base.TEMP, CHOICES}), (home, base.SECTIONS)):
                    for item in folder.iterdir():
                        leftover = folder == home and item.name.startswith(('.probe-', '.receipt-')) and item.is_dir()
                        need(not self.catalog.linked(item) and (item.name in known or leftover
                                                                or item.name.lower() in base.SYSTEM and item.is_file()),
                             'В папке тренировки есть посторонний файл или ссылка')
                        need(item.name not in base.SECTIONS or item.is_dir(), 'Вместо раздела тренировки лежит файл')
                for item in choices.iterdir():
                    need(not self.catalog.linked(item) and item.is_file()
                         and (EPISODE.fullmatch(item.stem) and item.suffix == '.json' or ANCHOR.fullmatch(item.name)
                              or PART.fullmatch(item.name)),
                         'В разделе выбора есть посторонний файл или ссылка')
                self.check_tree_links(path)
                ids = (path, home, path / base.TEMP, choices)
                state = (raw, 3, *((x.stat().st_dev, x.stat().st_ino) for x in ids))
            except OSError:
                raise Refused('Папка тренировки недоступна') from None
            return path, state

        def create(self, path):
            """Exclusive; the format-3 mark goes last, so an interrupted folder is never accepted."""
            path = self.vacant(str(path))
            try:
                path.mkdir()
                self.real(path)
                (path / base.HISTORY).mkdir()
                (path / base.TEMP).mkdir()
                (path / CHOICES).mkdir()
                with (path / base.MARK).open('xb') as f:
                    f.write(seal(path, uuid.uuid4().hex))
                    f.flush()
                    os.fsync(f.fileno())
            except OSError as error:
                raise Refused(f'Тренировка не создана: {type(error).__name__}. Выберите другое новое имя') from None
            return self.existing(str(path))

    def legacy_store(app, gate, path, state):
        inner = chooser.store(app, gate, path, state)
        fmt = state[1]

        class ReadOnly(type(inner)):
            format = fmt

            def new(self):
                raise ChoiceRefused(LEGACY)

            def choose(self, *args, **named):
                raise ChoiceRefused(LEGACY)

            def reveal(self, name, *, expected_pin=None):
                raise ChoiceRefused(LEGACY)

            def choice(self, name):
                got = super().choice(name)
                if fmt == 2 and got['state'] == 'fixed':
                    # As it was: a binary choice. No variant is attributed after the fact.
                    return dict(state='legacy', episode=name, choice=got['choice'], receipt=got['receipt'], variant=None)
                if got['state'] in ('legacy', 'none'):
                    return dict(state='legacy', episode=name, choice=None, variant=None)
                return got

        inner.__class__ = ReadOnly
        return inner

    def store(app, gate, path, state):
        if state[1] != 3:
            return legacy_store(app, gate, path, state)
        inner = base.store(app, gate, path, state)
        number = json.loads(state[0])['id']
        folder = path / CHOICES

        def want(ok, reason):
            if not ok:
                raise ChoiceRefused(reason)

        def same():
            try:
                ok = gate.existing(str(path)) == (path, state)
            except Refused as error:
                raise ChoiceRefused(str(error)) from None
            if not ok:
                raise ChoiceRefused('Папка тренировки подменена')

        def started(name):
            # Metadata only, before asking the engine to read a possibly revealed outcome.
            return any(os.path.lexists(x) for x in (
                path / base.HISTORY / 'receipts' / name / app.START,
                path / base.HISTORY / 'receipts' / name / app.LEGACY_GUARD,
                path / base.HISTORY / 'disclosures' / name,
                path / base.HISTORY / 'sessions' / name / 'outcome'))

        def anchor_path(name):
            return folder / f'{name}.reveal.json'

        def anchor_bytes(name, pin, digest):
            return (json.dumps(dict(format=REVEAL, synthetic=True, profile=number, episode=name, pin=pin, receipt=digest),
                               indent=1) + '\n').encode()

        def bounded(target):
            st = target.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_size > 2000 or st.st_nlink > 2:
                raise ChoiceRefused('Квитанция повреждена или не подтверждена')
            with target.open('rb') as src:
                return src.read(2001)

        def publish(target, raw):
            same()
            part = folder / f'.part-{uuid.uuid4().hex}'
            with part.open('xb') as out:
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
            want(bounded(part) == raw, 'Квитанция не подтверждена')
            os.link(part, target)             # exclusive; never replaces
            part.unlink()
            if hasattr(os, 'O_DIRECTORY'):
                handle = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(handle)
                finally:
                    os.close(handle)
            same()
            want(bounded(target) == raw, 'Квитанция не подтверждена')

        def parse(name, raw):
            try:
                body = json.loads(raw)
            except (ValueError, RecursionError):
                return None
            if not isinstance(body, dict):
                return None
            kind, role, rows, pin = (body.get(x) for x in ('choice', 'variant', 'variant_rows', 'pin'))
            if not (isinstance(pin, str) and PIN.fullmatch(pin) and isinstance(kind, str) and kind in KINDS):
                return None
            if kind == 'skip' and (role is not None or rows is not None):
                return None
            if kind == 'enter' and not (isinstance(role, str) and role in ROLES and isinstance(rows, str) and PIN.fullmatch(rows)):
                return None
            if raw != receipt(number, name, pin, kind, role, rows):
                return None
            return body

        class Variants(type(inner)):
            format = 3

            def choice(self, name):
                """Only reads. state: fixed, none or damaged. Never inferred from the outcome."""
                want(isinstance(name, str) and EPISODE.fullmatch(name), 'Нет такого эпизода')
                same()
                target, anchor = folder / f'{name}.json', anchor_path(name)
                begun = started(name)
                damaged = dict(state='damaged', episode=name)
                try:
                    raw = bounded(target)
                except FileNotFoundError:
                    return damaged if begun or os.path.lexists(anchor) else dict(state='none', episode=name)
                except ChoiceRefused:
                    return damaged
                body = parse(name, raw)
                if body is None:
                    return damaged
                if begun or os.path.lexists(anchor):
                    try:
                        if bounded(anchor) != anchor_bytes(name, body['pin'], sha256(raw).hexdigest()):
                            return damaged
                    except (OSError, ChoiceRefused):
                        return damaged
                if not begun:
                    try:
                        current, result, before, _ = self.read(name)
                    except (OSError, ValueError):
                        return damaged
                    if current != body['pin'] or result is not None or before.get('origin_problem'):
                        return damaged
                    if body['choice'] == 'enter':
                        plan = variants(before)[body['variant']]
                        if not plan['enter'] or plan['rows'] != body['variant_rows']:
                            return damaged
                same()
                return dict(state='fixed', episode=name, pin=body['pin'], choice=body['choice'], variant=body['variant'],
                            variant_rows=body['variant_rows'], receipt=sha256(raw).hexdigest())

            def choose(self, name, pin, kind, variant=None):
                """Fix the learner's own paper choice for one admitted, unrevealed plan. No future is read."""
                want(isinstance(kind, str) and kind in KINDS, 'Нужен выбор: вход по одному варианту плана или пропуск')
                want(isinstance(pin, str) and PIN.fullmatch(pin), 'Нет показанного плана')
                if kind == 'skip':
                    want(variant is None, 'Пропуск не относится к варианту плана')
                else:
                    want(isinstance(variant, str) and variant in ROLES, 'Нужен один из показанных вариантов плана')
                got = self.choice(name)
                if got['state'] == 'damaged':
                    raise ChoiceRefused('Квитанция выбора повреждена или не подтверждена. Выбор не меняется, раскрытие недоступно')
                if got['state'] == 'fixed':
                    if got['pin'] == pin and got['choice'] == kind and got['variant'] == variant:
                        return got
                    raise ChoiceRefused('Выбор уже зафиксирован до раскрытия и не меняется')
                want(not started(name), 'Исход уже раскрыт или раскрытие началось. Выбор задним числом не фиксируется')
                current, result, before, _ = self.read(name)     # refusals and unfinished records raise here
                want(current == pin, 'План изменился. Выбор не сохранён')
                want(result is None, 'Исход уже раскрыт. Выбор задним числом не фиксируется')
                want(not before.get('origin_problem'), 'План не допущен. Выбор невозможен, это не пропуск')
                rows = None
                if kind == 'enter':
                    plan = variants(before)[variant]
                    want(plan['enter'], 'В этом варианте плана входа нет. Это не вариант входа; для отказа от сделки выберите пропуск')
                    rows = plan['rows']
                raw = receipt(number, name, pin, kind, variant, rows)
                publish(folder / f'{name}.json', raw)
                done = self.choice(name)
                want(done['state'] == 'fixed' and done['pin'] == pin and done['choice'] == kind and done['variant'] == variant,
                     'Квитанция выбора не подтверждена')
                return done

            def reveal(self, name, *, expected_pin=None):
                got = self.choice(name)
                if got['state'] != 'fixed':
                    raise ChoiceRefused('Раскрытие не начато: ваш выбор до раскрытия не зафиксирован или квитанция '
                                        'повреждена. Будущее не читалось')
                if expected_pin is not None and got['pin'] != expected_pin:
                    raise ChoiceRefused('Квитанция выбора относится к другому плану. Раскрытие не начато')
                want(not started(name), 'Раскрытие уже началось. Повтор запрещён')
                anchor = anchor_path(name)
                raw = anchor_bytes(name, got['pin'], got['receipt'])
                if not os.path.lexists(anchor):
                    publish(anchor, raw)
                want(bounded(anchor) == raw and self.choice(name) == got,
                     'Квитанция раскрытия не подтверждена. Будущее не читалось')
                return super().reveal(name, expected_pin=got['pin'])

        inner.__class__ = Variants
        return inner

    def window(app):
        """The engine's window plus one panel: the learner's chosen variant and its own result, apart from the grid."""
        refusals = tuple(getattr(app, x) for x in (
            'LateListing', 'SelectionRefused', 'MinuteUnresolved', 'PriorityRefused', 'BudgetRefused', 'QuoteMismatch',
            'ExpiredIdea', 'PriceOriginRefused', 'InputRefused', 'QuoteUnconfirmed', 'DecisionMissing', 'RoleFailure'))

        class Window(app.Window):
            def safe_choice(self, name):
                try:
                    return self.store.choice(name)
                except (OSError, ValueError):
                    return dict(state='damaged', episode=name)

            def draw(self, pin, result, before, report, *, name):
                super().draw(pin, result, before, report, name=name)
                got = self.safe_choice(name)
                names = app._role_names(None, before)
                plan = variants(before)
                box = self.tk.Frame(self.body, bg='white', padx=12, pady=10)
                box.pack(fill='x', pady=8)
                say = lambda text, bold=False: self.label(box, text, 11, '#183b56', bold).pack(anchor='w')
                say('Ваш выбор (бумажный, до раскрытия) — один из показанных вариантов плана или пропуск', True)
                if result is None and before.get('origin_problem'):
                    say('Не было допуска: выбор невозможен. Это не пропуск и не сделка.')
                    return
                if result is None:
                    if got['state'] == 'fixed' and got['pin'] == pin:
                        what = (f"вход по варианту «{names[got['variant']]}»" if got['choice'] == 'enter' else 'пропуск')
                        say(f"Зафиксировано до раскрытия: {what} · эпизод {name} · план {pin[:12]} · "
                            f"квитанция {got['receipt'][:12]}. Теперь можно раскрыть.")
                    elif got['state'] == 'none':
                        say('Выбор не сделан. Раскрытие недоступно, пока выбор не сохранён. Отсутствие выбора — не пропуск.')
                        for role in ROLES:
                            if plan[role]['enter']:
                                self.tk.Button(box, text=f'Мой выбор: вход как «{names[role]}» ({", ".join(plan[role]["ideas"])})',
                                               command=lambda r=role: self.choose(name, pin, 'enter', r),
                                               bg='#183b56', fg='white', takefocus=True).pack(anchor='w', pady=2)
                            else:
                                say(f'«{names[role]}»: без входа по плану — это не вариант входа. Для отказа от сделки выберите пропуск.')
                        self.tk.Button(box, text='Мой выбор: пропуск', command=lambda: self.choose(name, pin, 'skip'),
                                       bg='#183b56', fg='white', takefocus=True).pack(anchor='w', pady=2)
                    elif got['state'] == 'legacy':
                        say(LEGACY + '.')
                    else:
                        say('Квитанция выбора повреждена, не подтверждена или относится к другому плану. Раскрытие недоступно.')
                    return
                line = paper_result(got if got.get('pin', pin) == pin else dict(state='damaged'), before, report)
                if line['kind'] == 'legacy':
                    told = {'enter': 'вход', 'skip': 'пропуск'}.get(line['choice'])
                    say(f'Выбор обучающегося (прежняя версия): {told}; конкретный вариант не фиксировался. '
                        'Денежный итог не приписывается, задним числом вариант не назначается.' if told else
                        'Выбор обучающегося: не фиксировался (запись до этой версии). Задним числом не приписывается.')
                elif line['kind'] == 'damaged':
                    say('Выбор обучающегося: квитанция повреждена или не подтверждена. Выбор до раскрытия не доказан, '
                        'личный итог не показывается.')
                elif line['kind'] == 'skip':
                    say(f"Выбор обучающегося: пропуск, зафиксирован до раскрытия, квитанция {got['receipt'][:12]}.")
                    say('Исполнение по вашему выбору: 0 — сделки не было.')
                else:
                    say(f"Выбор обучающегося: вход по варианту «{names[line['role']]}», зафиксирован до раскрытия, "
                        f"квитанция {got['receipt'][:12]}.")
                    if line['kind'] == 'money':
                        value = f"{line['net']:+d}" if line['net'] else '0'
                        say(f"Итог выбранного варианта в проверенной имитации после комиссий: {line['symbol']} · "
                            f"вложено {line['paid']} · комиссии {line['fees']} · чистыми {value}.")
                    else:
                        say(f"Итог выбранного варианта не подтверждён ({line['why']}). Денежный итог не показывается; "
                            'цена, размер, стоп и ноль не подставляются.')
                say('Остальные сценарии local/A/B в этом окне — расчёт модели, не ваш результат. '
                    'Лучший вариант после исхода не подставляется.')

            def choose(self, name, pin, kind, variant=None):
                if self.active != name or self.shown_pin != pin:
                    return
                try:
                    self.store.choose(name, pin, kind, variant)
                except (OSError, ValueError) as error:
                    self.clear()
                    self.label(self.body, 'Выбор не сохранён. Раскрытие недоступно.', 15, '#a63521', True).pack(pady=24)
                    self.label(self.body, str(error) if isinstance(error, ChoiceRefused) else type(error).__name__).pack()
                    return
                self.load('open')

            def load(self, action):
                super().load(action)
                name = self.active
                if name and self.shown_pin:
                    got = self.safe_choice(name)
                    if not (got['state'] == 'fixed' and got['pin'] == self.shown_pin):
                        self.show_button.configure(state='disabled')
                    return
                name = name or self.picker.get()
                if action in ('new', 'open') and name and not self.active:
                    try:
                        self.store.read(name)
                    except refusals:
                        self.label(self.body, 'Не было допуска: выбор обучающегося невозможен. Это не пропуск и не сделка.',
                                   11, '#a63521', True).pack(pady=6)
                    except (OSError, ValueError):
                        pass
        return Window

    def shim(app):
        made = types.ModuleType(app.__name__)
        made.__dict__.update(app.__dict__)
        made.Window = window(app)
        return made

    def main(ask=None, protect=()):
        """base.main with the format-3 gate, the variant store and the window panel; the same refusals."""
        say = lambda text: base.sys.stderr and base.sys.stderr.write(text + '\n')
        try:
            app, gate = base.engine(), Gate(protect)
            ask = ask or base.Ask()
            action = ask.action()
            name = ask.folder(action) if action in ('new', 'open') else None
            if name is None:
                say('Отменено. Ничего не создано и не открыто.')
                return 1
            path, state = (gate.vacant(name), None) if action == 'new' else gate.existing(name)
            what = 'Будет создана новая папка:' if action == 'new' else 'Будет открыта прежняя тренировка:'
            text = base.AGREE.format(what=what, path=path)
            if state is not None and state[1] != 3:
                text = text.replace('\nПродолжить?', f'\n{LEGACY}.\nПродолжить?')
            if ask.agree(text) is not True:
                say('Отменено. Ничего не создано и не открыто.')
                return 1
            if action == 'new':
                path, state = gate.create(path)
            else:
                need(gate.existing(str(path)) == (path, state), 'Папка тренировки подменена после согласия')
            ask.show(shim(app), store(app, gate, path, state), path)
            return 0
        except (Exception, KeyboardInterrupt) as error:
            text = f'Тренировка не открыта. {error if isinstance(error, Refused) else "Прервано ошибкой " + type(error).__name__}'
            say(text)
            try:
                ask and ask.refuse(text)
            except Exception:
                pass
            return 2

    return types.SimpleNamespace(Gate=Gate, store=store, window=window, shim=shim, main=main)

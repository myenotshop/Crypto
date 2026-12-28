"""Candidate layer for the training window: the learner's own paper choice, fixed before the outcome is revealed.

Used by training kit 3 (training_kit3.py) on top of the unchanged training_start.py, whose bytes stay pinned.
Nothing here computes prices, fees, risk or the model's local/A/B decisions; those stay the engine's.

Profile format 2 (enot-scout-training/2) = format 1 plus one section «Выбор». In it one receipt per episode:
  Выбор/<episode>.json = {"format": "enot-scout-choice/1", "synthetic": true, "profile": <mark id>,
                          "episode": <id>, "pin": <full plan pin>, "choice": "enter" | "skip", "before_reveal": true}
canonical bytes only; a receipt is published by an exclusive hard link of a fully written and re-read file,
never replaced. Reveal of a format-2 episode starts only after a receipt for exactly this profile, id and pin
is read back intact; otherwise nothing is reserved and the future is not touched.
A format-1 profile opens read-only here: list and reading; no new attempt, no choice, no reveal, no migration.
Old kits refuse a format-2 profile by their own mark check. Integrity only, not a signature or a lock:
a receipt planted by hand after a reveal cannot be told from one made before it.
"""
import json, os, re, stat, tempfile, types, uuid
from hashlib import sha256
from pathlib import Path

PROFILE = 'enot-scout-training/2'
CHOICES = 'Выбор'
RECEIPT = 'enot-scout-choice/1'
KINDS = {'enter': 'виртуальный вход (бумажный)', 'skip': 'пропуск'}
EPISODE = re.compile(r'[0-9]{8}-[0-9]{6}-[a-f0-9]{10}')
PART = re.compile(r'\.part-[0-9a-f]{32}')
LEGACY = ('Профиль прежнего формата открыт только для чтения: выбор до раскрытия в нём не фиксируется, '
          'новая попытка и раскрытие здесь недоступны. Для выбора создайте новую тренировку')


class ChoiceRefused(ValueError):
    """The window hides results on ValueError; the reason is the text."""


def seal(path, number):
    place = sha256(os.path.normcase(str(path)).encode()).hexdigest()
    return (json.dumps(dict(format=PROFILE, synthetic=True, id=number, place=place), indent=1) + '\n').encode()


def receipt(profile, name, pin, kind):
    body = dict(format=RECEIPT, synthetic=True, profile=profile, episode=name, pin=pin, choice=kind, before_reveal=True)
    return (json.dumps(body, ensure_ascii=False, indent=1) + '\n').encode()


def layer(base):
    """Everything bound to one loaded training_start module (a private copy in the kit, the repository file in tests)."""
    need, Refused = base.need, base.Refused

    class Gate(base.Gate):
        """Accepts a format-1 mark (read-only) or a format-2 mark with its section «Выбор»."""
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
                number = found[1].decode()
                if raw == seal(path, number):
                    fmt = 2
                else:
                    need(raw == base.seal(path, number), 'Отметка тренировки изменена или перенесена из другой папки')
                    fmt = 1
                self.real(home)
                self.real(path / base.TEMP)
                top = {base.MARK, base.HISTORY, base.TEMP} | ({CHOICES} if fmt == 2 else set())
                if fmt == 2:
                    self.real(choices)
                for folder, known in ((path, top), (home, base.SECTIONS)):
                    for item in folder.iterdir():
                        leftover = folder == home and item.name.startswith(('.probe-', '.receipt-')) and item.is_dir()
                        need(not self.catalog.linked(item) and (item.name in known or leftover
                                                                or item.name.lower() in base.SYSTEM and item.is_file()),
                             'В папке тренировки есть посторонний файл или ссылка')
                        need(item.name not in base.SECTIONS or item.is_dir(), 'Вместо раздела тренировки лежит файл')
                if fmt == 2:
                    for item in choices.iterdir():
                        need(not self.catalog.linked(item) and item.is_file()
                             and (EPISODE.fullmatch(item.stem) and item.suffix == '.json' or PART.fullmatch(item.name)),
                             'В разделе выбора есть посторонний файл или ссылка')
                self.check_tree_links(path)
                ids = (path, home, path / base.TEMP) + ((choices,) if fmt == 2 else ())
                state = (raw, fmt, *((x.stat().st_dev, x.stat().st_ino) for x in ids))
            except OSError:
                raise Refused('Папка тренировки недоступна') from None
            return path, state

        def create(self, path):
            """Exclusive; the format-2 mark goes last, so an interrupted folder is never accepted."""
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

    def profile_of(state):
        return json.loads(state[0])['id'], state[1]

    def store(app, gate, path, state):
        inner = base.store(app, gate, path, state)
        number, fmt = profile_of(state)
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

        def legacy():
            if fmt != 2:
                raise ChoiceRefused(LEGACY)

        class Choosing(type(inner)):
            format = fmt

            def new(self):
                legacy()
                return super().new()

            def choice(self, name):
                """Only reads. state: fixed, none, damaged or legacy. Never inferred from the outcome."""
                want(EPISODE.fullmatch(name or ''), 'Нет такого эпизода')
                if fmt != 2:
                    return dict(state='legacy', episode=name)
                same()
                target = folder / f'{name}.json'
                try:
                    st = target.lstat()
                except FileNotFoundError:
                    return dict(state='none', episode=name)
                if not stat.S_ISREG(st.st_mode) or st.st_size > 2000 or st.st_nlink > 2:
                    return dict(state='damaged', episode=name)
                raw = target.read_bytes()
                try:
                    body = json.loads(raw)
                    good = (isinstance(body, dict) and body.get('choice') in KINDS and isinstance(body.get('pin'), str)
                            and raw == receipt(number, name, body['pin'], body['choice']))
                except ValueError:
                    good = False
                same()
                if not good:
                    return dict(state='damaged', episode=name)
                return dict(state='fixed', episode=name, pin=body['pin'], choice=body['choice'],
                            receipt=sha256(raw).hexdigest())

            def choose(self, name, pin, kind):
                """Fix the learner's own paper choice for one admitted, unrevealed plan. No future is read."""
                legacy()
                want(kind in KINDS, 'Нужен выбор: виртуальный вход или пропуск')
                want(isinstance(pin, str) and pin, 'Нет показанного плана')
                got = self.choice(name)
                if got['state'] == 'damaged':
                    raise ChoiceRefused('Квитанция выбора повреждена или не подтверждена. Выбор не меняется, раскрытие недоступно')
                if got['state'] == 'fixed':
                    if got['pin'] == pin and got['choice'] == kind:
                        return got
                    raise ChoiceRefused('Выбор уже зафиксирован до раскрытия и не меняется')
                current, result, before, _ = self.read(name)     # refusals and unfinished records raise here
                want(current == pin, 'План изменился. Выбор не сохранён')
                want(result is None, 'Исход уже раскрыт. Выбор задним числом не фиксируется')
                want(not before.get('origin_problem'), 'План не допущен. Выбор невозможен, это не пропуск')
                same()
                raw = receipt(number, name, pin, kind)
                part = folder / f'.part-{uuid.uuid4().hex}'
                with part.open('xb') as out:
                    out.write(raw)
                    out.flush()
                    os.fsync(out.fileno())
                want(part.read_bytes() == raw, 'Квитанция выбора не подтверждена')
                os.link(part, folder / f'{name}.json')          # exclusive: never replaces a receipt
                part.unlink()
                if hasattr(os, 'O_DIRECTORY'):
                    handle = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
                    try:
                        os.fsync(handle)
                    finally:
                        os.close(handle)
                done = self.choice(name)
                want(done['state'] == 'fixed' and done['pin'] == pin and done['choice'] == kind,
                     'Квитанция выбора не подтверждена')
                return done

            def reveal(self, name, *, expected_pin=None):
                legacy()
                got = self.choice(name)
                if got['state'] != 'fixed':
                    raise ChoiceRefused('Раскрытие не начато: ваш выбор до раскрытия не зафиксирован или квитанция '
                                        'повреждена. Будущее не читалось')
                if expected_pin is not None and got['pin'] != expected_pin:
                    raise ChoiceRefused('Квитанция выбора относится к другому плану. Раскрытие не начато')
                return super().reveal(name, expected_pin=got['pin'])

        inner.__class__ = Choosing
        return inner

    def window(app):
        """The engine's window plus one panel: the learner's choice, apart from the model's scenario results."""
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
                box = self.tk.Frame(self.body, bg='white', padx=12, pady=10)
                box.pack(fill='x', pady=8)
                say = lambda text, bold=False: self.label(box, text, 11, '#183b56', bold).pack(anchor='w')
                say('Ваш выбор (бумажный, до раскрытия) — отдельно от результатов имитации модели', True)
                if result is None and before.get('origin_problem'):
                    say('Не было допуска: выбор невозможен. Это не пропуск и не сделка.')
                elif result is None:
                    if got['state'] == 'fixed' and got['pin'] == pin:
                        say(f"Зафиксировано до раскрытия: {KINDS[got['choice']]} · эпизод {name} · план {pin[:12]} · "
                            f"квитанция {got['receipt'][:12]}. Теперь можно раскрыть.")
                    elif got['state'] == 'none':
                        say('Выбор не сделан. Раскрытие недоступно, пока выбор не сохранён. Отсутствие выбора — не пропуск.')
                        for kind, title in (('enter', 'Мой выбор: виртуальный вход'), ('skip', 'Мой выбор: пропуск')):
                            self.tk.Button(box, text=title, command=lambda k=kind: self.choose(name, pin, k),
                                           bg='#183b56', fg='white', takefocus=True).pack(side='left', padx=(0, 8), pady=4)
                    elif got['state'] == 'legacy':
                        say(LEGACY + '.')
                    else:
                        say('Квитанция выбора повреждена, не подтверждена или относится к другому плану. Раскрытие недоступно.')
                else:
                    if got['state'] == 'fixed' and got['pin'] == pin:
                        say(f"Выбор обучающегося: {KINDS[got['choice']]}, зафиксирован до раскрытия, "
                            f"квитанция {got['receipt'][:12]}.")
                        say('Исполнение по вашему выбору: 0 — сделки не было.' if got['choice'] == 'skip' else
                            'Исполнение по вашему выбору: бумажный вход, отдельный денежный итог в этой версии не считается.')
                    elif got['state'] == 'damaged':
                        say('Выбор обучающегося: квитанция повреждена или не подтверждена.')
                    else:
                        say('Выбор обучающегося: не фиксировался (запись до этой версии). Задним числом не приписывается.')
                    say('Результат имитации: сценарии local/A/B в этом окне, после комиссий, рассчитаны моделью и от вашего выбора не зависят.')

            def choose(self, name, pin, kind):
                if self.active != name or self.shown_pin != pin:
                    return
                try:
                    self.store.choose(name, pin, kind)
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
        """base.main with the format-2 gate, the choosing store and the window panel; the same refusals."""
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
            if state is not None and state[1] != 2:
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

"""Загрузка M1 USD-M из data.binance.vision со сверкой CHECKSUM.

Без утверждённых параметров в config.json сеть не используется. Закрытый резерв отклоняется
по полному охвату каждого файла, а не только по запрошенным датам.
"""
import csv
import datetime as dt
import hashlib
import io
import json
import os
from fractions import Fraction
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

from path6h import MIN, Bars, minute

HOST = 'https://data.binance.vision/'
LISTING = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision'
ROOT = 'data/futures/um/'
D = dt.date
ONE = dt.timedelta(days=1)
RESERVE = D(2026, 7, 1), D(2026, 11, 9)
VIEWED = (D(2025, 3, 1), D(2025, 6, 30)), (D(2026, 11, 10), D(2026, 12, 23))
CONFIG = Path(__file__).with_name('config.json')


class Refused(Exception):
    """Запрещено правилами: резерв, просмотренный период или нет утверждения."""


def overlap(a, b, c, d):
    return a <= d and c <= b


def guard_reserve(first, last):
    if first > last:
        raise ValueError('начало позже конца')
    if overlap(first, last, *RESERVE):
        raise Refused(f'{first}…{last} задевает закрытый резерв {RESERVE[0]}…{RESERVE[1]}')


def month_span(day):
    first = day.replace(day=1)
    return first, (first + 31 * ONE).replace(day=1) - ONE


def plan(start, end):
    """Файлы на период с сутками прогрева и хвостом: [('monthly'|'daily', метка, начало, конец)]."""
    if start > end:
        raise Refused('начало позже конца')
    guard_reserve(start - ONE, end + ONE)
    for span in VIEWED:
        if overlap(start, end, *span):
            raise Refused(f'{start}…{end} задевает просмотренный период {span[0]}…{span[1]}')
    files, day = [], start - ONE
    while day <= end + ONE:
        first, last = month_span(day)
        if day == first and last <= end + ONE:
            files.append(('monthly', f'{day:%Y-%m}', first, last))
            day = last + ONE
        else:
            files.append(('daily', day.isoformat(), day, day))
            day += ONE
    return files


def approved(path=CONFIG):
    """Утверждённые параметры или Refused."""
    cfg = json.loads(Path(path).read_text(encoding='utf-8'))
    a = cfg.get('approved')
    fields = {'start', 'end', 'stop_pct', 'fee_pct_per_side', 'min_effect_pp', 'by', 'date'}
    if not isinstance(a, dict) or set(a) != fields or not all(a.values()):
        raise Refused('период, стоп и расходы не утверждены: заполнить approved в config.json')
    try:
        for k in ('start', 'end', 'date'):
            if D.fromisoformat(a[k]).isoformat() != a[k]:
                raise ValueError
        if not isinstance(a['by'], str) or not a['by'].strip():
            raise ValueError
        for k in ('stop_pct','fee_pct_per_side'):
            if not isinstance(a[k],str) or not re.fullmatch(r'[0-9]+(?:[.][0-9]+)?', a[k]):
                raise ValueError
            if not 0 < Fraction(a[k]) < 100:
                raise ValueError
        if type(a['min_effect_pp']) is not int or not 0 < a['min_effect_pp'] <= 100:
            raise ValueError
    except (TypeError, ValueError):
        raise Refused('некорректные утверждённые параметры') from None
    return a


def valid_symbols(names):
    if (not isinstance(names, list) or not names
            or any(not isinstance(s,str) or not s.endswith('USDT') or len(s)<=4
                   or not s.isalnum() for s in names) or names != sorted(set(names))):
        raise ValueError('некорректный список пар')
    return names


def save_bytes(path, data):
    """После обрыва под именем path лежит либо прежний файл, либо новый целиком."""
    temp = path.with_name(path.name + '.part')
    with open(temp, 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)
    if os.name == 'posix':                             # в Windows папку так не открыть
        folder = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)


def save_json(path, data):
    save_bytes(path, json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False).encode('utf-8'))


def load_json(path):
    """Содержимое или None, если файл не читается как JSON."""
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except ValueError:                                 # JSONDecodeError и UnicodeDecodeError
        return None


def http_get(url, tries=4):
    """Содержимое или None при 404. Любой другой сбой остаётся ошибкой, а не пропуском данных."""
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code < 500 or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        time.sleep(2 ** i)


def file_url(symbol, kind, label):
    s = urllib.parse.quote(symbol)
    return f'{HOST}{ROOT}{kind}/klines/{s}/1m/{s}-1m-{label}.zip'


def verify(blob, checksum, name):
    parts = checksum.decode('utf-8').split()
    if len(parts) != 2 or parts[1].lstrip('*') != name or not re.fullmatch('[0-9a-f]{64}', parts[0]):
        raise ValueError(f'неверный CHECKSUM для {name}')
    if hashlib.sha256(blob).hexdigest() != parts[0]:
        raise ValueError(f'SHA-256 не совпал: {name}')
    return parts[0]


class Loader:
    def __init__(self, folder, config=CONFIG, get=http_get):
        self.params = approved(config)
        self.start, self.end = (D.fromisoformat(self.params[k]) for k in ('start', 'end'))
        self.files = plan(self.start, self.end)
        self.folder, self.get = Path(folder), get

    def universe(self):
        """Контракты к USDT с месячным архивом M1 за месяц перед периодом. Список сохраняется один раз."""
        out = self.folder / 'symbols.json'
        first, last = month_span(self.start.replace(day=1) - ONE)
        guard_reserve(first, last)
        lock = self.folder / 'selection.json'
        if out.exists() and not lock.is_file():
            raise Refused('старый список пар без привязки к периоду, нужна новая папка')
        if lock.exists():
            # selection.json пишется первым, поэтому обрыв после него не требует нового листинга.
            meta = load_json(lock)
            if not isinstance(meta, dict):
                raise Refused('selection.json повреждён, период списка пар не подтвердить, нужна новая папка')
            names = load_json(out) if out.exists() else None
            restore = names is None
            names = valid_symbols(meta.get('symbols') if restore else names)
            self.freeze(names)
            if restore:
                save_json(out, names)
            return names
        names, marker, prefix = [], '', ROOT + 'monthly/klines/'
        while True:
            query = urllib.parse.urlencode(dict(delimiter='/', prefix=prefix, marker=marker))
            tree = ET.fromstring(self.get(f'{LISTING}?{query}'))
            tag = tree.tag[:tree.tag.index('}') + 1] if '}' in tree.tag else ''
            names += [e.text[len(prefix):-1] for e in tree.iter(tag + 'Prefix')
                      if e.text and e.text != prefix]
            if tree.findtext(tag + 'IsTruncated') != 'true':
                break
            following = tree.findtext(tag + 'NextMarker')
            if not following or following == marker:
                raise ValueError('список пар оборван')
            marker = following
        found = sorted(s for s in set(names) if s.endswith('USDT') and '_' not in s
                       and self.get(file_url(s, 'monthly', f'{first:%Y-%m}') + '.CHECKSUM'))
        if not found:
            raise ValueError('список пар пуст')
        self.folder.mkdir(parents=True, exist_ok=True)
        valid_symbols(found)
        self.freeze(found)
        save_json(out,found)
        return found

    def freeze(self,names):
        meta = dict(params=self.params, symbols=valid_symbols(names),
                    labels=[label for _,label,_,_ in self.files])
        lock = self.folder/'selection.json'
        if lock.exists():
            if json.loads(lock.read_text(encoding='utf-8')) != meta:
                raise Refused('параметры или список пар изменились, нужна новая папка')
        else:
            save_json(lock,meta)

    def download(self, symbol):
        """Скачать недостающие файлы монеты. -> {имя: SHA-256 или None, если файла в архиве нет}"""
        out = {}
        lock = self.folder/'manifest.json'
        frozen = load_json(lock) if lock.exists() else {}
        if not isinstance(frozen,dict):
            raise ValueError('повреждён manifest.json')
        for kind, label, first, last in self.files:
            guard_reserve(first, last)
            url = file_url(symbol, kind, label)
            name = f'{symbol}-1m-{label}.zip'
            path = self.folder / name
            sums = path.with_name(name + '.CHECKSUM')
            out[name] = self.stored(path, sums) or self.fetch(url, path, sums)
            if frozen.get(name) not in (None,out[name]):
                raise ValueError(f'файл исчез или изменился относительно manifest.json: {name}')
        return out

    @staticmethod
    def stored(path, sums):
        """SHA-256 целой пары на диске или None, если её нет или она повреждена."""
        if path.exists() and sums.exists():
            try:
                return verify(path.read_bytes(), sums.read_bytes(), path.name)
            except ValueError:
                return None

    def fetch(self, url, path, sums):
        """Получить пару заново. Файл на диске меняется только после сверки замены."""
        name = path.name
        checksum = self.get(url + '.CHECKSUM')
        if checksum is not None and path.exists():
            blob = path.read_bytes()                   # ZIP мог уцелеть, тогда повторно не качаем
            try:
                verify(blob, checksum, name)
            except ValueError:
                blob = self.get(url)
        else:
            blob = self.get(url)
        if checksum is None and blob is None:
            if path.exists() or sums.exists():
                raise ValueError(f'файл на диске не подтверждён, а в источнике его больше нет: {name}')
            return None
        if checksum is None or blob is None:
            raise ValueError(f'в архиве только половина пары ZIP и CHECKSUM: {name}')
        digest = verify(blob, checksum, name)
        manifest = self.folder / 'manifest.json'
        if manifest.exists():
            known = load_json(manifest)
            if not isinstance(known, dict) or known.get(name) not in (None, digest):
                raise ValueError(f'замена не совпала с manifest.json: {name}')
        self.folder.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != blob:
            save_bytes(path, blob)
        save_bytes(sums, checksum)
        return verify(path.read_bytes(), sums.read_bytes(), name)

    def raw(self, symbol):
        """Строки свечей из уже скачанных файлов: (время, open, high, low, close, оборот USDT)."""
        for kind, label, first, last in self.files:
            guard_reserve(first, last)
            path = self.folder / f'{symbol}-1m-{label}.zip'
            if path.exists():
                blob = path.read_bytes()
                verify(blob, path.with_name(path.name + '.CHECKSUM').read_bytes(), path.name)
                yield from read_zip(blob, f'{symbol}-1m-{label}.csv', first, last)

    def bars(self, symbol):
        return Bars({t: minute(*row) for t, *row in self.raw(symbol)})


def day_ms(day):
    return int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp()) * 1000


def read_zip(blob, member, first, last):
    lo, hi, prev = day_ms(first), day_ms(last + ONE), -1
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        text = z.read(member).decode('utf-8')          # заодно проверяет CRC
    for i, r in enumerate(csv.reader(io.StringIO(text))):
        if i == 0 and r and r[0] == 'open_time':
            continue
        if len(r) != 12:
            raise ValueError(f'{member}: в строке {i + 1} не 12 полей')
        t = int(r[0])
        if t % MIN or not lo <= t < hi or t <= prev or int(r[6]) != t + MIN - 1:
            raise ValueError(f'{member}: неверное время в строке {i + 1}')
        prev = t
        yield t, r[1], r[2], r[3], r[4], r[7]

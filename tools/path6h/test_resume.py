"""SCR-005-RESUME: обрыв питания при записи ZIP, CHECKSUM и списка пар. Всё искусственное, без сети.

Обрыв имитируется на каждом шаге записи: до fsync временный файл остаётся пустым или обрезанным,
до и после замены имени. Затем загрузка повторяется новым Loader в той же папке.
"""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import loader
from test_path6h import D, archive

NAMES = ['AUSDT', 'BUSDT']
DAYS = ['2025-10-04', '2025-10-05', '2025-10-06']
ZIP = 'AUSDT-1m-2025-10-04.zip'
SUM = ZIP + '.CHECKSUM'
SOURCE = {}
for _s in NAMES:
    for _d in DAYS:
        _day = D.fromisoformat(_d)
        _u = loader.file_url(_s, 'daily', _d)
        SOURCE[_u], SOURCE[_u + '.CHECKSUM'] = archive(_s, _d, _day, _day)


class PowerCut(BaseException):
    """Не Exception: код загрузчика не должен его перехватить."""


class Resume(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.web, self.asked, self.listing = dict(SOURCE), [], list(NAMES)
        self.cfg = self.root / 'config.json'
        self.cfg.write_text(json.dumps(dict(approved=dict(
            start='2025-10-05', end='2025-10-05', stop_pct='1', fee_pct_per_side='0.04',
            min_effect_pp=5, by='тест', date='2026-01-01'))), encoding='utf-8')
        self.folder = self.root / 'data'

    def get(self, url):
        self.asked.append(url)
        if url.startswith(loader.LISTING):
            return ('<R>' + ''.join(f'<Prefix>{loader.ROOT}monthly/klines/{n}/</Prefix>'
                                    for n in self.listing) + '</R>').encode()
        return b'x' if '2025-09.zip.CHECKSUM' in url else self.web.get(url)

    def load(self):
        """Полный проход, как команда download."""
        ld = loader.Loader(self.folder, self.cfg, self.get)
        sums = {}
        for s in ld.universe():
            sums |= ld.download(s)
        loader.save_json(self.folder / 'manifest.json', sums)
        return sums

    def files(self):
        return {f.name: f.read_bytes() for f in self.folder.iterdir() if f.suffix != '.part'}

    def marks(self):
        """Имя -> (номер файла, время записи): меняется при любой перезаписи."""
        return {f.name: (f.stat().st_ino, f.stat().st_mtime_ns) for f in self.folder.iterdir()}

    def whole_pairs(self):
        have = self.files()
        return {n for z in have if z.endswith('.zip') and z + '.CHECKSUM' in have
                and SOURCE[loader.file_url(z.split('-')[0], 'daily', z[-14:-4])] == have[z]
                for n in (z, z + '.CHECKSUM')}

    def cut_at(self, step, torn):
        """Прервать download на шаге step. False, если шагов меньше и загрузка закончилась."""
        count = 0
        fsync, replace = os.fsync, os.replace

        def cut(action, spoil=lambda: None):
            nonlocal count
            for when in ('before', 'after'):
                if count == step:
                    if when == 'before':
                        spoil()
                    raise PowerCut
                count += 1
                if when == 'before':
                    action()

        def fake_fsync(fd):
            def spoil():                               # данные не дошли до диска
                if not os.path.isdir(f'/proc/self/fd/{fd}'):
                    os.truncate(fd, 0 if torn == 'empty' else os.fstat(fd).st_size // 2)
            cut(lambda: fsync(fd), spoil)

        with patch.object(os, 'fsync', fake_fsync), \
                patch.object(os, 'replace', lambda a, b: cut(lambda: replace(a, b))):
            try:
                self.load()
            except PowerCut:
                return True
        return False

    @unittest.skipUnless(os.path.isdir('/proc/self/fd'), 'имитация обрыва записи рассчитана на Linux')
    def test_cut_at_every_step(self):
        self.load()
        want = self.files()
        for torn in ('empty', 'half'):
            step = 0
            while True:
                self.folder = self.root / f'{torn}{step}'
                if not self.cut_at(step, torn):
                    break
                with self.subTest(torn=torn, step=step):
                    whole = self.whole_pairs() if self.folder.exists() else set()
                    before = self.marks() if self.folder.exists() else {}
                    self.listing = [*NAMES, 'NEWUSDT'] if 'selection.json' in before else list(NAMES)
                    self.asked.clear()
                    self.load()
                    self.assertEqual(self.files(), want)
                    after = self.marks()
                    self.assertEqual({n: before[n] for n in whole}, {n: after[n] for n in whole})
                    self.assertFalse([u for u in self.asked for n in whole if u.endswith('/' + n)])
                self.listing = list(NAMES)
                step += 1
            # 15 файлов: 2 списка, 6 ZIP, 6 CHECKSUM, manifest; у каждого не меньше 4 точек обрыва
            self.assertGreaterEqual(step, 15 * 4)

    def test_data_is_synced_before_rename(self):
        log, fsync, replace = [], os.fsync, os.replace
        with patch.object(os, 'fsync', lambda fd: (log.append('fsync'), fsync(fd))), \
                patch.object(os, 'replace', lambda a, b: (log.append('replace'), replace(a, b))):
            self.load()
        self.assertGreater(log.count('replace'), 0)
        for i, x in enumerate(log):
            if x == 'replace':
                self.assertEqual(log[i - 1], 'fsync')

    def spoil(self, name, how):
        f = self.folder / name
        data = f.read_bytes()
        if how == 'missing':
            f.unlink()
        else:
            f.write_bytes({'empty': b'', 'half': data[:len(data) // 2], 'zeros': bytes(len(data))}[how])

    def test_damaged_pair_is_repaired_alone(self):
        self.load()
        want = self.files()
        for name in (ZIP, SUM):
            for how in ('missing', 'empty', 'half', 'zeros'):
                with self.subTest(name=name, how=how):
                    before = self.marks()
                    self.spoil(name, how)
                    self.asked.clear()
                    self.load()
                    self.assertEqual(self.files(), want)
                    keep = set(before) - {ZIP, SUM, 'manifest.json'} | ({ZIP} if name == SUM else set())
                    after = self.marks()
                    self.assertEqual({n: before[n] for n in keep}, {n: after[n] for n in keep})
                    tail = [SUM] if name == SUM else [SUM, ZIP]     # целый ZIP повторно не качается
                    self.assertEqual([u.rsplit('/', 1)[1] for u in self.asked], tail)

    def test_verified_files_survive_a_bad_source(self):
        self.load()
        before = self.marks()
        self.web = {u: b'broken' for u in self.web}
        ld = loader.Loader(self.folder, self.cfg, self.get)
        self.asked.clear()
        for s in ld.universe():
            ld.download(s)
        self.assertEqual((self.marks(), self.asked), (before, []))

    def test_failed_repair_changes_nothing(self):
        self.load()
        url = loader.file_url('AUSDT', 'daily', DAYS[0])

        def fail(*_):
            raise OSError('сеть пропала')
        other = archive('AUSDT', DAYS[0], D(2025, 10, 4), D(2025, 10, 4), damage=lambda x: x[:-1])
        cases = [('источник 404', {url: None, url + '.CHECKSUM': None}, 'в источнике его больше нет'),
                 ('битая замена', {url: b'broken'}, 'SHA-256'),
                 ('нет ZIP', {url: None}, 'половина'),
                 ('другая версия', dict(zip((url, url + '.CHECKSUM'), other)), 'manifest')]
        self.spoil(ZIP, 'half')
        before = self.marks()
        for name, change, message in cases:
            with self.subTest(name):
                self.web = SOURCE | change
                with self.assertRaisesRegex(ValueError, message):
                    self.load()
                self.assertEqual(self.marks(), before)
        with patch.object(self, 'get', fail), self.assertRaises(OSError):
            self.load()
        self.assertEqual(self.marks(), before)

    def test_whole_zip_without_checksum_is_not_called_absent(self):
        self.load()
        self.spoil(SUM, 'missing')
        (self.folder / 'manifest.json').unlink()
        self.web = {u: b for u, b in SOURCE.items() if DAYS[0] not in u}
        with self.assertRaisesRegex(ValueError, 'в источнике его больше нет'):
            self.load()
        self.assertTrue((self.folder / ZIP).exists())

    def test_list_is_restored_without_listing(self):
        self.load()
        want = self.files()
        self.listing = ['AUSDT', 'NEWUSDT']
        for how in ('missing', 'empty', 'half', 'zeros'):
            with self.subTest(how):
                self.spoil('symbols.json', how)
                self.asked.clear()
                self.load()
                self.assertEqual((self.files(), self.asked), (want, []))

    def test_list_guards_stay(self):
        self.load()
        good = self.files()
        loader.save_json(self.folder / 'symbols.json', ['AUSDT'])      # читается, но это другой список
        with self.assertRaisesRegex(loader.Refused, 'изменились'):
            self.load()
        (self.folder / 'symbols.json').unlink()
        cfg = json.loads(self.cfg.read_text(encoding='utf-8'))
        cfg['approved']['stop_pct'] = '2'
        self.cfg.write_text(json.dumps(cfg), encoding='utf-8')
        with self.assertRaisesRegex(loader.Refused, 'изменились'):
            self.load()
        self.assertFalse((self.folder / 'symbols.json').exists())
        for how in ('empty', 'half', 'zeros'):
            (self.folder / 'selection.json').write_bytes(good['selection.json'])
            self.spoil('selection.json', how)
            with self.assertRaisesRegex(loader.Refused, 'повреждён'):
                self.load()



    def test_manifest_rejects_locally_consistent_replacement(self):
        self.load()
        previous=(self.folder/'manifest.json').read_bytes()
        day=D(2025,10,4)
        a,b=archive('AUSDT',DAYS[0],day,day,damage=lambda lines:lines[:-1])
        (self.folder/ZIP).write_bytes(a)
        (self.folder/SUM).write_bytes(b)
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.load()
        self.assertEqual((self.folder/'manifest.json').read_bytes(),previous)

    def test_known_archive_disappeared_from_disk_and_source(self):
        self.load()
        previous=(self.folder/'manifest.json').read_bytes()
        (self.folder/ZIP).unlink()
        (self.folder/SUM).unlink()
        self.web.clear()
        with self.assertRaisesRegex(ValueError,'manifest'):
            self.load()
        self.assertEqual((self.folder/'manifest.json').read_bytes(),previous)


if __name__ == '__main__':
    unittest.main()

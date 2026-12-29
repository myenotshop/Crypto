"""Offline regression. Only local test code runs. Product sources are parsed as data."""
from pathlib import Path
import ast
import base64
import hashlib
import io
import tempfile
import unittest
import zipfile

IntakeError = RuntimeError

def linked(path):
    return path.is_symlink() or path.is_junction()

def transition_edges(rows):
    # Keep both ends of each run above light pointer noise, including EOF.
    start = None
    peak = 0.0
    for i in range(1, len(rows) + 1):
        value = rows[i][1] if i < len(rows) else 0
        if value >= .05:
            if start is None:
                start = i
            peak = max(peak, value)
        elif start is not None:
            if peak >= .15:
                yield start - 1
                yield i - 1
            start = None
            peak = 0.0


def cache_match(obj, digest, legacy, side, ids, dedicated):
    if obj['input'] in ((digest,) if dedicated else (digest, legacy)) and obj['side'] == side and obj['images'] == ids:
        return True
    if dedicated:
        raise ValueError('Ответ не соответствует контрольной сумме имени')
    return False


def response_path(root, label, digest):
    return root / (label + '-' + digest[:20] + '.json')


def delivery_action(pending, retry_only):
    if linked(pending):
        raise IntakeError('Проверьте папку передачи. Ссылка недопустима.')
    try:
        pending.lstat()
    except FileNotFoundError:
        if retry_only:
            raise IntakeError('Для этого урока нет пакета. Новый разбор не запускался.')
        return 'review'
    if not pending.is_file():
        raise IntakeError('Вместо пакета найден другой объект. Разбор остановлен.')
    if not retry_only:
        raise IntakeError('Есть готовый пакет. Не удаляйте его. Для передачи прежнего разбора выберите «Дослать». Новые кадры туда не войдут.')
    return 'deliver'


def route(path, retry, known=False, offline=False):
    try:
        action = delivery_action(path, retry)
    except (OSError, IntakeError):
        return 'stop'
    if offline:
        return 'stop'
    if action == 'deliver':
        return 'check_saved'
    return 'skip' if known else 'review'


class Check(unittest.TestCase):
    def test_source_and_archive(self):
        root = Path(__file__).resolve().parent
        data = (root / 'Enot-L1.cmd').read_bytes()
        header, encoded, _ = data.split(b'"""')
        payload = base64.b64decode(b''.join(encoded.split()), validate=True)
        digest = hashlib.sha256(payload).hexdigest().encode()
        self.assertIn(digest, header)
        self.assertIn(b'app-' + digest[:16], header)
        ref = ast.parse(Path(__file__).read_bytes())
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            self.assertEqual(len(set(z.namelist())), 20)
            self.assertEqual(len(z.namelist()), 20)
            self.assertLess(sum(i.file_size for i in z.infolist()), 3000000)
            self.assertIsNone(z.testzip())
            for n in z.namelist():
                ast.parse(z.read(n))
            for file, names in [('engine.py', ['transition_edges']), ('readers.py', ['cache_match', 'response_path']), ('quick.py', ['delivery_action'])]:
                src = (root / 'work' / file).read_bytes()
                self.assertEqual(src, z.read(file))
                for name in names:
                    def body(tree):
                        return [ast.dump(x) for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == name]
                    self.assertEqual(len(body(ref)), 1)
                    self.assertEqual(body(ref), body(ast.parse(src)))
                if file == 'quick.py':
                    self.assertLess(src.index(b'delivery_action(pending,False)'), src.index(b'=review('))
                    self.assertIn(b'if retry_only or row.get', src)
                if file == 'readers.py':
                    self.assertIn(b'path=alternate', src)
                    self.assertIn(b'if not cache_match(', src)
                if file == 'engine.py':
                    self.assertIn(b'selected.update(transition_edges(rows))', src)

    def test_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'example.json'
            self.assertEqual(route(p, True), 'stop')
            self.assertEqual(route(p, False), 'review')
            self.assertEqual(route(p, False, known=True), 'skip')
            self.assertEqual(route(p, False, offline=True), 'stop')
            p.write_bytes(b'old packet')
            for known in (True, False):
                for offline in (True, False):
                    self.assertEqual(route(p, False, known, offline), 'stop')
                    self.assertEqual(route(p, True, known, offline), 'stop' if offline else 'check_saved')
                    self.assertEqual(p.read_bytes(), b'old packet')
            p.unlink()
            p.mkdir()
            self.assertEqual(route(p, True), 'stop')
            self.assertEqual(route(p, False), 'stop')

    def test_reverse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plain = root / 'part-7.json'
            saved = response_path(root, 'part-7', 'a' * 64)
            plain.write_bytes(b'R1')
            plain.write_bytes(b'L1')
            self.assertNotEqual(plain.read_bytes(), b'R1')
            saved.write_bytes(b'new')
            plain.write_bytes(b'L1 again')
            self.assertEqual(saved.read_bytes(), b'new')
            self.assertNotEqual(saved, response_path(root, 'part-7', 'b' * 64))

    def test_mismatch(self):
        good = dict(input='new', images=[3, 9, 10], side='B')
        args = ('new', 'old', 'B', [3, 9, 10])
        self.assertTrue(cache_match(good, *args, True))
        self.assertTrue(cache_match(dict(good, input='old'), *args, False))
        for change in [dict(input='x'), dict(side='A'), dict(images=[3, 10])]:
            self.assertFalse(cache_match(good | change, *args, False))
            with self.assertRaises(ValueError):
                cache_match(good | change, *args, True)

    def test_changes(self):
        for floor in (0, .016, .0219, .049):
            for width in (1, 4, 7):
                for start in (1, 32, 97 - width):
                    rows = [(i/24, .36 if start <= i < start + width else floor) for i in range(97)]
                    self.assertEqual(list(transition_edges(rows)), [start-1, start+width-1])
            self.assertEqual(list(transition_edges([(i, floor) for i in range(97)])), [])
        rows = [(i/30, {44: .32, 63: .53}.get(i, .018)) for i in range(151)]
        # Prior five-second maximum + threshold and silent neighbours.
        old = {0, 150, max(range(151), key=lambda i: rows[i][1])}
        self.assertFalse(old.intersection(range(44, 63)))
        self.assertEqual(old.union(transition_edges(rows)), {0, 43, 44, 62, 63, 150})
        self.assertEqual(list(transition_edges([(i,.07) for i in range(20)])), [])


    def test_pipeline_model(self):
        # Same source key, different pictures. No network or real client.
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'lesson.json'
            p.write_bytes(b'old')
            def trace(updated, retry=False, online=True, known=False):
                action = route(p, retry, known, not online) if updated else 'review'
                if action == 'review':
                    return (2, 'conflict' if p.exists() and p.read_bytes()!=b'new' else 'new')
                return (0, action)
            self.assertEqual(trace(False), (2, 'conflict'))
            self.assertEqual(trace(True), (0, 'stop'))
            self.assertEqual(trace(True, True, False), (0, 'stop'))
            self.assertEqual(trace(True, True), (0, 'check_saved'))
            self.assertEqual(p.read_bytes(), b'old')
            p.unlink()
            self.assertEqual(trace(True, True), (0, 'stop'))
            self.assertEqual(trace(True, known=True), (0, 'skip'))
            self.assertEqual(trace(True), (2, 'new'))

    def test_pointer(self):
        import re
        import subprocess
        import shutil
        if not shutil.which('ffmpeg'):
            self.skipTest('FFmpeg not installed')
        frames = []
        for i in range(101):
            b = bytearray(640*360)
            for y in range(30, 55):
                start = y*640 + (100 if i < 31 else 145 if i < 48 else 208)
                b[start:start+25] = bytes([210])*25
            for y in range(80, 85):
                start = y*640 + i*6
                b[start:start+5] = bytes([180])*5
            frames.append(b)
        result = subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo',
            '-pix_fmt','gray','-s','640x360','-r','20','-i','pipe:0','-vf',
            'format=rgb24,scdet,metadata=mode=print:key=lavfi.scd.mafd:file=-',
            '-f','null','-'], input=b''.join(frames), capture_output=True, check=True, timeout=20)
        values = list(map(float, re.findall(rb'mafd=([0-9.]+)',result.stdout)))
        self.assertEqual(len(values), 101)
        self.assertTrue(.01 < values[30] < .05)
        self.assertEqual(list(transition_edges(list(enumerate(values)))), [30,31,47,48])


if __name__ == '__main__':
    unittest.main()

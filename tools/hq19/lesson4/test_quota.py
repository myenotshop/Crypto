"""Запуск без цен и сторонних зависимостей. См. README.md."""
from contextlib import redirect_stdout
from io import StringIO
import unittest

from quota import check, count, deficits, QUOTA


class Quotas(unittest.TestCase):
    def setUp(self):
        self.full = [(f'{q}-{g}-{i}', q, g) for (q, g), n in QUOTA.items() for i in range(n)]

    def status(self, rows):
        with redirect_stdout(StringIO()):
            return check(rows)

    def test_full(self):
        self.assertEqual((len(QUOTA), len(self.full)), (51, 1280))
        self.assertEqual(self.status(self.full), 0)

    def test_each_required_type_absent_and_short(self):
        for key, n in QUOTA.items():
            with self.subTest(key=key):
                other = [r for r in self.full if r[1:] != key]
                self.assertEqual(deficits(count(other)), {key: n})
                self.assertEqual(self.status(other), 1)
                one_short = other + [r for r in self.full if r[1:] == key][1:]
                self.assertEqual(deficits(count(one_short)), {key: 1})
                self.assertEqual(self.status(one_short), 1)

    def test_shift_quota_same_total(self):
        changed = [(i, q, 'М15 рост, Н1 рост' if g == 'М15 ждать, Н1 ждать' else g)
                   for i, q, g in self.full]
        self.assertEqual(self.status(changed), 1)
        self.assertEqual(deficits(count(changed)), {('12', 'М15 ждать, Н1 ждать'): 20})

    def test_empty_input(self):
        self.assertEqual(self.status([]), 1)

    def test_duplicate_or_unknown(self):
        for bad in (self.full[0], ('новый', '1', 'HH'), ('', '2', 'HH')):
            with self.assertRaises(ValueError):
                count(self.full + [bad])


if __name__ == '__main__':
    unittest.main(verbosity=2)

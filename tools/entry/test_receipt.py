"""Purely local checks on the derived 10 s sample and deliberately broken copies."""
import json
import unittest
from hashlib import sha256

from receipt_sample import audit, SAMPLE


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        raw = SAMPLE.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         '8c840045856925d677fb223f69e4a5f3c8543382a0fccb7d56e65ee424858140')
        self.data = json.loads(raw)
        self.rows = self.data['events']
        self.first = next(i for i,r in enumerate(self.rows) if r[0] == 'trade')

    def test_reproduce(self):
        self.assertEqual(audit(self.data),
                         dict(books=86, trades=36, later_receipt=0, changed_top=10))

    def test_first_trade(self):
        i = self.first
        self.assertEqual(self.rows[i][1:4], [1798112645605, 1798112645385, 5926])
        # A depth update newer than the trade reached the recorder first.
        self.assertLess(self.rows[i-1][1], self.rows[i][1])
        self.assertGreater(self.rows[i-1][2], self.rows[i][2])
        self.assertEqual([self.rows[j][4][0][0] for j in (i-2, i-1)], [5927, 5926])

    def test_reorder(self):
        self.rows.sort(key=lambda row: row[2])
        with self.assertRaisesRegex(ValueError, 'arrival order'):
            audit(self.data)

    def test_stale(self):
        del self.rows[1:self.first]
        with self.assertRaisesRegex(ValueError, 'incomplete trade'):
            audit(self.data)

    def test_crossed(self):
        self.rows[0][3][0][0] = self.rows[0][4][0][0]
        with self.assertRaisesRegex(ValueError, 'invalid book'):
            audit(self.data)

    def test_volume(self):
        self.rows[self.first][4] = 0
        with self.assertRaisesRegex(ValueError, 'incomplete trade'):
            audit(self.data)


if __name__ == '__main__':
    unittest.main()

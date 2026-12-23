from decimal import Decimal as D
from unittest import TestCase, main
from replay import Book, Replica


def seed():
    b = Book()
    for j in range(1, 102):
        b.update('bid', D('100')-D(j)/100, D(1))
        b.update('ask', D('100')+D(j)/100, D(2))
    return b


class ReplayTest(TestCase):
    def test_absolute_and_remove(self):
        b = seed()
        b.update('bid', D('99.99'), D(4))
        self.assertEqual(b.top()[3], 4)
        b.update('bid', D('99.99'), D(0))
        self.assertEqual(b.top()[2], D('99.98'))
        self.assertEqual(b.frame(10)['bids'], [10]*5)
        self.assertEqual(b.frame(10)['asks'], [20]*5)

    def test_gap_until_checkpoint(self):
        b, r = seed(), Replica()
        r.apply(1, [])
        self.assertIsNone(r.book)
        r.checkpoint(2,b)
        r.apply(4, [])
        self.assertIsNone(r.book)
        r.apply(5, [])
        self.assertIsNone(r.book)
        with self.assertRaises(ValueError):
            r.checkpoint(4,b)
        r.checkpoint(6,b)
        r.apply(7, [('ask',D('100.01'),D('12'))])
        self.assertEqual(r.book.top()[1],12)
        self.assertEqual(b.top()[1],2)

    def test_invalid_book(self):
        b = seed()
        b.update('bid',D('101'),D(1))
        with self.assertRaises(ValueError):
            b.top()
        b.reset()
        with self.assertRaises(ValueError):
            b.top()


if __name__ == '__main__':
    main()

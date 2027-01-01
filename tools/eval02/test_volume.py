"""python3 -m unittest test_volume — поиск срока у самого предела. numpy и scipy, секунды."""
import unittest
import numpy as np
import volume


def flat(need):
    """Ровный ряд: «есть» начинается ровно с блока need."""
    return np.array([1.]), lambda x: np.full(len(x), x.shape[1] >= need)


class Shortest(unittest.TestCase):
    def test_every_length(self):
        for top in (2, 3, 100, 128, 1304):
            for need in {1, 2, 3, top // 2, top // 2 + 1, top - 1, top, top + 1, top * 3}:
                want = None if need > top else max(2, need)
                self.assertEqual(volume.shortest(*flat(need), top=top), want, (need, top))

    def test_default_limit(self):
        self.assertEqual(int(100 * volume.YEAR), 1304)
        for need, want in ((1024, 1024), (1025, 1025), (1100, 1100), (1304, 1304), (1305, None)):
            self.assertEqual(volume.shortest(*flat(need)), want)


if __name__ == '__main__': unittest.main()

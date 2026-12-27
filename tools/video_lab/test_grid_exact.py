"""Independent RGB oracle. No codec, input files or private material needed."""
import random
import unittest
import regions
import screen


class PixelEquivalence(unittest.TestCase):
    def test_all_bytes(self):
        rng = random.Random(2712)
        for width, height in [(1, 1), (3, 7), (257, 2), (511, 5), (1920, 1)]:
            span = width * height * 3
            a = rng.randbytes(span)
            for offset in (None, 0, 1, 2, 767, 768, span - 1, 'noise'):
                b = bytearray(a)
                if offset == 'noise':
                    b[:] = rng.randbytes(span)
                elif offset is not None:
                    b[offset % span] ^= 255
                b = bytes(b)
                expected = max(abs(x-y) for x,y in zip(a,b)), sum(
                    a[j:j+3] != b[j:j+3] for j in range(0, span, 3))
                for np in (None, screen.np):
                    def tile(data):
                        return data if np is None else np.frombuffer(data, np.uint8).reshape(height,width,3)
                    self.assertEqual(regions.Grid(width,height,1,np).compare(tile(a),tile(b)),expected)

    def test_stream(self):
        if screen.np is None:
            self.skipTest("optional NumPy backend")
        rng = random.Random(27122026)
        for w,h in [(1,5),(19,13),(131,79)]:
            for threshold in (1,10,255):
                plain, fast = [regions.Grid(w,h,threshold,n) for n in (None,screen.np)]
                frame = bytearray(w*h*3)
                for i in range(70):
                    frame[(i//3)%len(frame)] = i
                    if i % 7 == 0:
                        frame[rng.randrange(len(frame))] = 255
                    if i == 40:
                        frame[:] = rng.randbytes(len(frame))
                    self.assertEqual(plain.scan(bytes(frame)), fast.scan(bytes(frame)))
                    self.assertEqual(plain.count, fast.count)
                    self.assertEqual(plain.activity, fast.activity)

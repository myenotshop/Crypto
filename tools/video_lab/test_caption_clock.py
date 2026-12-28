"""Independent external text controls. All signals are generated locally."""
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import wave

from media import fingerprint
from speech import prepare


def signal(root, starts, delay):
    with wave.open(str(root/'tones.wav'), 'wb') as w:
        w.setparams((1, 2, 32000, 0, 'NONE', ''))
        buf = bytearray(32000*4*2)
        for ms in starts:
            for i in range(1920):
                struct.pack_into('<h', buf, 2*(32*ms+i),
                                 round(15000*math.cos(2*math.pi*1350*i/32000)))
        w.writeframes(buf)
    movie = root/'sample.mp4'
    subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-f','lavfi','-i',
                    'color=s=96x64:r=25:d=4.4','-itsoffset',str(delay),'-i',
                    str(root/'tones.wav'),'-c:v','libx264','-bf','0','-threads','1',
                    '-c:a','aac',str(movie)], check=True, timeout=30)
    return movie


def measure(folder):
    with wave.open(str(folder/'sound.wav'), 'rb') as w:
        data = w.readframes(w.getnframes())
        rate = w.getframerate()
    last = -rate
    events = []
    for i, (x,) in enumerate(struct.iter_unpack('<h', data)):
        if abs(x) > 5500:
            if i-last > rate//10:
                events.append(i*1000/rate)
            last = i
    return events


def stamp(ms):
    return f'00:00:{ms//1000:02d},{ms%1000:03d}'


class ExternalClock(unittest.TestCase):
    def test_offsets_and_local_edit(self):
        original = [300, 1000, 1800, 2400, 3400]
        for delay, events in [(0, original), (.2, original),
                              (0, [300, 1000, 1800, 2800, 3400]),
                              (0, [round(x*1.1) for x in original])]:
            with self.subTest(delay=delay, events=events), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                movie = signal(root, events, delay)
                sha = fingerprint(movie)
                folder, bare = prepare(movie, root)
                self.assertNotIn('external_timing', bare)
                observed = measure(folder)
                self.assertEqual(len(observed), len(events))
                base = bare['sound']['origin_pts_s']*1000
                actual = [t+base for t in observed]
                for x, y in zip(actual, events):
                    self.assertAlmostEqual(x, y+delay*1000, delta=1)
                for clock, marks, offset in [('audio', original, 0), ('video', original, 0),
                                             ('audio', list(map(round, observed)), 0),
                                             ('video', original, 200), ('pts', original, -100),
                                             ('container', original, 0)]:
                    sub = root/'text.srt'
                    raw = '\n\n'.join(f'{i}\n{stamp(x)} --> {stamp(x+60)}\nтон {i}'
                                      for i, x in enumerate(marks, 1)).encode()
                    sub.write_bytes(raw)
                    path, data = prepare(movie, root, captions=sub, clock=clock, offset_ms=offset)
                    self.assertEqual(sub.read_bytes(), raw)
                    self.assertEqual((path/'source.srt').read_bytes(), raw)
                    self.assertEqual(data['sound']['sha256'], bare['sound']['sha256'])
                    rows = data['captions']['rows']
                    self.assertEqual(len(rows), len(events))
                    self.assertFalse(data['captions']['speech_verified'])
                    self.assertEqual(data['captions']['origin_pts_s'], base/1000 if clock=='audio' else 0)
                    for row, x in zip(rows, marks):
                        self.assertAlmostEqual(row['start_pts_s']*1000,
                                               x+offset+(base if clock=='audio' else 0))
                        self.assertEqual('manual_offset_unverified' in row['flags'], bool(offset))
                    errors = [round(r['start_pts_s']*1000-t, 3) for r, t in zip(rows, actual)]
                    if marks != original and clock=='audio':
                        self.assertLessEqual(max(map(abs, errors)), .5)
                    if clock=='video' and not offset and events[3]==2800:
                        self.assertEqual(list(map(round, errors)), [0, 0, 0, -400, 0])
                    timing = json.loads((path/'result.json').read_bytes())['external_timing']
                    self.assertFalse(timing['verified'])
                    self.assertEqual(timing['origins_pts_s'][clock], data['captions']['origin_pts_s'])
                    self.assertTrue(all('external_timing_unverified' in r['flags'] for r in rows))
                self.assertEqual(fingerprint(movie), sha)

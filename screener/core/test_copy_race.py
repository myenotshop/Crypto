"""Run with python -m unittest -v test_copy_race. Only temporary files."""
import json
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from test_freshness import journal, ENTER, EXIT
import EnotStartup as app


def attempt(cfg, cursor):
    raw = journal(cursor, [ENTER,EXIT] if cursor>=2347 else [ENTER])
    try:
        return app.local_copy(cfg,raw)['cursor']
    except (ValueError, BlockingIOError, PermissionError):
        # Contending writers may safely refuse the lock on Windows.
        return None


class Race(unittest.TestCase):
    def test_interleaving(self):
        with ProcessPoolExecutor(max_workers=4,mp_context=get_context('spawn')) as pool:
            for _ in range(8):
                with tempfile.TemporaryDirectory() as d:
                    ref=Path(d)/'original.json'
                    ref.write_bytes(journal(2345).encode())
                    cfg=dict(folder=d,reference=str(ref),hash=app.digest(ref.read_bytes()))
                    cursors=[2346,2348,2347,2349,2346,2348,2347,2349]
                    results=list(pool.map(attempt,[cfg]*len(cursors),cursors))
                    successful=[n for n in results if n is not None]
                    self.assertTrue(successful)
                    with app.folder_lock(Path(d)):
                        latest,head=app.latest_copy(cfg)
                    self.assertEqual(latest['state']['cursor'],max(successful))
                    self.assertEqual(json.loads(head.read_bytes())['cursor'],max(successful))
                    # Ensure the newest version is present even if its first attempt was busy.
                    self.assertEqual(attempt(cfg,2349),2349)
                    self.assertEqual(list(pool.map(attempt,[cfg]*4,[2348,2346,2347,2345])),[None]*4)
                    self.assertEqual(ref.read_bytes(),journal(2345).encode())
                    self.assertEqual(len(list(Path(d).glob('enot-trial-v1-*.json'))),len(successful)+1)
                    self.assertFalse(list(Path(d).glob('*.tmp')))


if __name__=='__main__':
    unittest.main()

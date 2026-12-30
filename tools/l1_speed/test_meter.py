import json, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace
from meter import measured,summarize

class Check(unittest.TestCase):
    def test_concurrency_and_privacy(self):
        barrier=Barrier(4)
        def fake(side,exe,prompt,images,folder):
            if not images:raise RuntimeError('private_error')
            barrier.wait(timeout=4)
            return prompt
        client=SimpleNamespace(request=fake)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'events.jsonl'
            with measured(client,path):
                with ThreadPoolExecutor(4) as pool:
                    result=list(pool.map(lambda _:client.request('A','secret','private_text',
                        [Path('sheet003.png')],'private_folder'),range(4)))
                self.assertEqual(result,['private_text']*4)
                with self.assertRaises(RuntimeError):
                    client.request('B','','',[],'')
            self.assertIs(client.request,fake)
            raw=path.read_text()
            self.assertNotIn('private',raw)
            self.assertNotIn('secret',raw)
            data=list(map(json.loads,raw.splitlines()))
            summary=summarize(data)
            self.assertEqual(summary['peak'],{'A':4,'B':1})
            self.assertEqual(summary['counts'],{'A_sheet_return':4,'B_text_error':1})
            self.assertGreater(summary['summed_ns'],summary['union_ns'])
            with self.assertRaises(ValueError):summarize(data[:-1])
            with self.assertRaises(FileExistsError):
                with measured(client,path):pass

import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import history, seen

class Known(unittest.TestCase):
    def test_lines(self):
        t = history.known('BTCUSDT,ETHUSDT', '2024-01', '2026-06')
        self.assertIn('BTCUSDT · видели · исход', t); self.assertIn('ETHUSDT · видели · исход', t); self.assertIn('Запиши эту загрузку', t)
    def test_last_month_is_whole(self):
        calls, ask = [], seen.ask
        seen.ask = lambda rows, *a: calls.append(a) or ask(rows, *a)
        try: history.known('BTCUSDT', '2024-11', '2024-12'); history.known('BTCUSDT', '2024-02', '2024-02')
        finally: seen.ask = ask
        self.assertEqual(calls, [('BTCUSDT', '2024-11-01', '2025-01-01'), ('BTCUSDT', '2024-02-01', '2024-03-01')])
    def test_broken_registry(self):
        load = seen.load
        def bad(): raise ValueError('порча')
        seen.load = bad
        try: self.assertIn('Считать период виденным', history.known('BTCUSDT', '2024-01', '2024-02'))
        finally: seen.load = load
    def test_no_registry_file(self):
        old, seen.load = seen.load, lambda: open('/нет/такого')
        try: self.assertIn('Считать период виденным', history.known('BTCUSDT', '2024-01', '2024-02'))
        finally: seen.load = old
    def test_closed(self):
        with self.assertRaises(SystemExit): history.months('BTCUSDT', '2026-06', '2026-07', 'нет')

if __name__ == '__main__': unittest.main()

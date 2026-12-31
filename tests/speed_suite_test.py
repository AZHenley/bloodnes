"""Exercise the 50-game benchmark without local ROMs or emulator binaries."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import speed_suite


class SpeedSuiteTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_resolve_orders_by_hash_and_requires_exact_revision(self):
        rows = [dict(game=name, sha256=sha256(name.encode()).hexdigest())
                for name in ('B', 'A')]
        first = self.root / 'z.zip'
        second = self.root / 'a.nes'
        second.write_bytes(b'A')
        with ZipFile(first, 'w') as archive:
            archive.writestr('cart.nes', b'B')
        with patch.object(speed_suite, 'games', return_value=rows):
            self.assertEqual(speed_suite.resolve(self.root), [first, second])
            second.write_bytes(b'A2')
            with self.assertRaisesRegex(ValueError, 'Missing exact cartridges for A'):
                speed_suite.resolve(self.root)

    def test_all_games_and_trials_required(self):
        rows = speed_suite.games()
        self.assertEqual(len(rows), 50)
        report = dict(frames=1500, width=256, height=240, samples=1200000)
        games = [dict(script=i, median_fps=12, trials_fps=[10, 11, 13, 80], report=report)
                 for i in range(2)]
        pair = dict(frames=1500, native_video=True, check_pcm=False,
                    programs=[dict(label=name, games=games)
                              for name in ('Bloodnes', 'core A', 'core B', 'core C')])
        output = self.root / 'rates.csv'
        for i in range(0, 50, 2):
            path = self.root / f'native-{i:02d}.json'
            path.write_text(json.dumps(pair))
        with patch('builtins.print'):
            speed_suite.summarize(self.root, output, 'test')
        with output.open() as f:
            rates = list(csv.DictReader(f))
        self.assertEqual([r['game'] for r in rates], [r['game'] for r in rows] * 4)
        self.assertEqual({float(r['median_fps']) for r in rates}, {12})
        games[1]['trials_fps'].pop()
        path.write_text(json.dumps(pair))
        with self.assertRaisesRegex(ValueError, 'Unexpected result'):
            speed_suite.summarize(self.root, output, 'test')
        games.pop()
        path.write_text(json.dumps(pair))
        with self.assertRaisesRegex(ValueError, 'Missing game result'):
            speed_suite.summarize(self.root, output, 'test')


if __name__ == '__main__':
    unittest.main()

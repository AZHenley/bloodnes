"""Exercise the 50-game benchmark without local ROMs or emulator binaries."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import speed_report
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
        self.assertEqual([wins for _, _, wins in speed_report.standings(output)], [0]*4)
        games[1]['trials_fps'].pop()
        path.write_text(json.dumps(pair))
        with self.assertRaisesRegex(ValueError, 'Unexpected result'):
            speed_suite.summarize(self.root, output, 'test')
        games.pop()
        path.write_text(json.dumps(pair))
        with self.assertRaisesRegex(ValueError, 'Missing game result'):
            speed_suite.summarize(self.root, output, 'test')

    def test_lemurs_comparison_rotates_all_participants_and_rejects_mixed_builds(self):
        output = self.root / 'rates.csv'
        report = dict(frames=1500, width=256, height=240, samples=1197960)
        for names in (['Bloodnes','core Lemurs 1234567'],
                      ['Bloodnes','core A','core B','core C','core Lemurs 1234567']):
            trials = 2*len(names)
            programs = []
            for i, name in enumerate(names):
                rates = [float(x+i+1) for x in range(trials)]
                games = [dict(script=j,median_fps=(rates[0]+rates[-1])/2,
                              trials_fps=rates,report=report) for j in range(2)]
                programs.append(dict(label=name,games=games))
            pair = dict(frames=1500,native_video=True,check_pcm=False,programs=programs)
            for i in range(0,50,2):
                path = self.root / f'native-{i:02d}.json'
                path.write_text(json.dumps(pair))
            with patch('builtins.print') as printed:
                speed_suite.summarize(self.root,output,'test',trials,len(names),True)
                printed.assert_called_with('Bloodnes faster than Lemurs in 0/50 games')
            with output.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),50*len(names))
            self.assertEqual(rows[-1]['emulator'],'Lemurs 1234567')
            self.assertEqual(rows[-1][f'fps_{trials}'],f'{rates[-1]:.3f}')
            ranking = speed_report.standings(output)
            self.assertEqual(ranking[0][0], 'Lemurs 1234567')
            self.assertAlmostEqual(ranking[0][1], (rates[0]+rates[-1])/2)
            self.assertEqual([r[2] for r in ranking], [50]+[0]*(len(names)-1))
            programs[-1]['label']='core Lemurs 7654321'
            path.write_text(json.dumps(pair))
            with self.assertRaisesRegex(ValueError,'Core order or versions changed'):
                speed_suite.summarize(self.root,output,'test',trials,len(names),True)
            programs[-1]['label']='core D'
            path.write_text(json.dumps(pair))
            with self.assertRaisesRegex(ValueError,'versioned Lemurs'):
                speed_suite.summarize(self.root,output,'test',trials,len(names),True)

    def test_report_rejects_bad_medians_and_missing_or_duplicate_games(self):
        output = self.root / 'results.csv'
        header = 'emulator,game,script,frames,median_fps,fps_1,fps_2\n'
        row = 'A,The Legend of Zelda,0,1500,12.000,11.000,13.001\n'
        output.write_text(header + row)
        with self.assertRaisesRegex(ValueError, 'all 50 games'):
            speed_report.standings(output)
        output.write_text(header + row*2)
        with self.assertRaisesRegex(ValueError, 'Unexpected entry'):
            speed_report.standings(output)
        for bad in ['13.003', 'nan', 'inf', '']:
            output.write_text(header + row.replace('13.001', bad))
            with self.assertRaisesRegex(ValueError, 'Invalid trials'):
                speed_report.standings(output)


if __name__ == '__main__':
    unittest.main()

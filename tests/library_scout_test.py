"""Offline checks for the library explorer, using a generated controller ROM."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from library_scout import main, scout, verify, verify_report
from protocol import probe


class CaptureTest(unittest.TestCase):
    def test_alternate_start_without_prior_report(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root/'capture'
            rom = root/'pad.nes'
            rom.write_bytes(probe())
            args = ['library_scout.py', str(root), str(out), '--rounds', '2']
            with patch('sys.argv', args + ['--alternate-start']):
                self.assertEqual(main(), 0)
            evidence, = out.glob('*/evidence.json')
            data = json.loads(evidence.read_text())
            self.assertTrue(data['retry'])
            self.assertEqual(len(data['checks']), 2)
            self.assertGreater(data['checks'][0]['frame'], 2150)
            with patch('sys.argv', args + ['--verify']):
                self.assertEqual(main(), 0)

    def test_controller_paths(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root/'capture', root/'repeat'
            a.mkdir()
            b.mkdir()
            cart = probe()
            digest = sha256(cart[16:]).hexdigest()
            rows = []
            for name, width in [('pad.nes', 3), ("Hogan's Alley.nes", 5)]:
                rom = root/name
                rom.write_bytes(cart)
                row = scout(rom, a, digest, 1)
                self.assertEqual((row['status'], row['probes']), ('captured', 15))
                rows.append(row)
                self.assertEqual(row, scout(rom, b, digest, 1))
                target = a/row['key']
                for filename in ['inputs.bin', '2150.png', 'evidence.json']:
                    self.assertEqual((target/filename).read_bytes(),
                                     (b/row['key']/filename).read_bytes())
                self.assertEqual((target/'inputs.bin').stat().st_size, 2150*width)
            with (a/'report.csv').open('w', newline='') as f:
                writer = csv.DictWriter(f, list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            self.assertEqual(verify_report(root, a, 2), 0)
            evidence = target/'evidence.json'
            data = json.loads(evidence.read_text())
            data['checks'][0]['memory_crc'] ^= 1
            evidence.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'replay diverged'):
                verify(rom, target)
            (target/'inputs.bin').write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'stream changed'):
                verify(rom, target)
            rom.write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'cartridge changed'):
                verify(rom, target)
            report = a/'report.csv'
            report.write_text(report.read_text().replace('pad.nes', '../pad.nes'))
            with self.assertRaisesRegex(ValueError, 'invalid or incomplete'):
                verify_report(root, a, 1)


if __name__ == '__main__':
    unittest.main()

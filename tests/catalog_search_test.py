"""Catalog joins must preserve ambiguity, chip order and the original coverage."""
import unittest
import xml.etree.ElementTree as ET

from catalog_search import DIGEST, mame_index, search


class SearchTests(unittest.TestCase):
    def test_reload_is_one_chip_and_incomplete_records_are_rejected(self):
        def index(extra, status='good'):
            return mame_index(ET.fromstring(f'''
              <softwarelist><software name="test"><description>Test</description>
              <part interface="nes_cart"><dataarea name="prg" size="32768">
              <rom size="16384" sha1="abc" status="{status}"/>{extra}</dataarea>
              <dataarea name="chr" size="8192"><rom size="8192" sha1="def"/></dataarea>
              </part></software></softwarelist>'''))

        reload = '<rom offset="0x4000" size="16384" loadflag="reload"/>'
        chips = (('prg', 16384, 'ABC'), ('chr', 8192, 'DEF'))
        self.assertEqual(index(reload), {chips: {('test', 'Test')}})
        self.assertFalse(index(''))
        self.assertFalse(index(reload, 'baddump'))
        self.assertFalse(index(reload.replace('0x4000', '0x2000')))
        self.assertFalse(index(reload.replace('reload', 'continue')))
        self.assertNotIn(chips, index('<rom offset="0x4000" size="16384" sha1="abc"/>'))

    def test_shared_payload_and_revision_scope(self):
        def game(title, digest, attr='', region='USA'):
            return f'''<game name="{title}" region="{region}" class="Licensed">
              <cartridge system="NES-NTSC" dump="ok" sha1="{digest}" crc="0000" {attr}>
              <board mapper="2"><prg size="16k" sha1="ABC"/></board>
              </cartridge></game>'''

        root = ET.fromstring('<database>' + game('A', 'A1') + game('A', 'A2', 'revision="A"')
                             + game('B', 'B1', 'prototype="1"') + game('B', 'B1', region='Canada')
                             + game('C', 'C1') + game('D', 'D1', 'prototype="1"') + '</database>')
        report = dict(catalog=DIGEST, scope='nes', cases=[
            dict(payload=k, mapper=2, region='ntsc', status='replayed' if k == 'A1' else 'missing')
            for k in ('A1', 'A2', 'B1', 'C1', 'D1')])
        rows = search(root, report, {(8192, 'C1'): {'Wrong.unh'}, (16384, 'C1'): {'Right.unh'}}, {})
        self.assertEqual([r['uncovered_us'] for r in rows], ['C', '', '', ''])
        self.assertEqual(rows[0]['no_intro'], 'Right')
        self.assertEqual(rows[1]['cartridges'], 'USA Rev A')
        self.assertEqual(rows[2]['type'], 'retail')
        self.assertEqual(rows[3]['type'], 'prototype')
        self.assertFalse(rows[0]['new_mapper'])
        report['cases'].pop()
        with self.assertRaises(ValueError):
            search(root, report, {}, {})


if __name__ == '__main__':
    unittest.main()

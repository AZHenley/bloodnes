"""Metadata index and image matching tests with synthetic cartridge data."""
from hashlib import sha1
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from catalog_gaps import components, partial_matches

from catalog_triage import classify, entries
from protocol import probe


def line(name,data):
    return f' rom ( name "{name}" size {len(data)} crc 00000000 sha1 {sha1(data).hexdigest()} )'


class TriageTests(unittest.TestCase):
    def test_shared_chip_does_not_mix_types_or_archives(self):
        data=probe()
        digest=sha1(data[16:]).hexdigest().upper()
        root=ET.fromstring(f"""<database><game class="Licensed">
            <cartridge system="NES-NTSC" dump="ok" sha1="game">
              <board mapper="0"><prg size="32k" sha1="{digest}"/></board>
            </cartridge>
            <cartridge system="NES-PAL-A" dump="ok" sha1="pal">
              <board mapper="0"><chr size="32k" sha1="{digest}"/></board>
            </cartridge></game></database>""")
        key=('GAME','ntsc',0)
        chips=components(root,{key,('PAL','pal',0)})
        with TemporaryDirectory() as td:
            path=Path(td)/'probe.nes'
            path.write_bytes(data)
            archive=sha256(data).hexdigest()
            self.assertEqual(partial_matches(chips,path.parent,{archive}),{key:{('prg',archive)}})
            self.assertFalse(partial_matches(chips,path.parent,set()))
            path.write_bytes(data+b'footer')
            with self.assertRaisesRegex(ValueError,'changed'):
                partial_matches(chips,path.parent,{archive})

    def test_payload_and_whole_image_have_distinct_scope(self):
        data=probe()+bytes(128)
        payload=data[16:-128]
        a=entries(line('Example (Japan).unh',payload),'.unh')
        b=entries(line('Example [h].nes',data),'.nes')
        self.assertEqual(classify(data,a,b)['category'],'No-Intro Japan')
        self.assertEqual(classify(data,a,b)['tosec'],'Example [h].nes')
        self.assertFalse(classify(data[:-128],a,b)['tosec'])
        self.assertEqual(classify(data,{},b)['category'],'TOSEC only')
        changed=bytearray(data)
        changed[16]^=1
        self.assertEqual(classify(changed,a,b)['category'],'unidentified')

    def test_multiple_labels_and_wrong_size(self):
        data=probe()
        payload=data[16:]
        text=line('Example (USA) (Unl).unh',payload)
        self.assertEqual(classify(data,entries(text,'.unh'),{})['category'],'No-Intro unlicensed')
        text+='\n'+line('Sample (USA) (Proto).unh',payload)
        self.assertEqual(classify(data,entries(text,'.unh'),{})['category'],'No-Intro ambiguous')
        wrong=text.replace('size 32768','size 1')
        self.assertEqual(classify(data,entries(wrong,'.unh'),{})['category'],'unidentified')


if __name__=='__main__':
    unittest.main()

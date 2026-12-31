"""Synthetic coverage checks. No downloaded metadata or cartridge files required."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zlib
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from compatibility import OVERDUMPS, UNROM_WINDOWS, chip_image, changed, evidence, identify, inventory, parts, releases
from protocol import probe
from compatibility import ordered_entries, soak_replay
from soak_movies import movies
from soak_review import followup


class CatalogTests(unittest.TestCase):
    def test_revisions_boards_and_regional_variants(self):
        root=ET.Element('database')
        def case(name,timing='NES-NTSC',digest='A',mapper='4',kind='',quality='ok'):
            game=ET.SubElement(root,'game',{'name':name,'class':'Licensed','subclass':kind})
            c=ET.SubElement(game,'cartridge',system=timing,sha1=digest,dump=quality)
            ET.SubElement(c,'board',mapper=mapper)
        case('original')
        case('revision',digest='B')
        case('alternate',mapper='206')
        case('europe','NES-PAL-A')
        case('europe','NES-PAL-B')
        case('unreleased',kind='Unreleased')
        case('bad',quality='bad')
        case('service',kind='Test Cart')
        case('Japan','Famicom')
        japan=releases(root,'famicom')
        self.assertEqual(list(japan),[('A','ntsc',4)])
        self.assertEqual([l['name'] for l in japan['A','ntsc',4]],['Japan'])
        cases=releases(root)
        self.assertEqual(set(cases),{('A','ntsc',4),('A','ntsc',206),('B','ntsc',4),('A','pal',4)})
        self.assertEqual(len(cases['A','pal',4]),2)
        self.assertEqual(len(cases['A','ntsc',4]),1)

    def test_trainer_footer_and_exact_before_mirrors(self):
        original=probe()
        header=bytearray(original[:16])
        header[6]|=4
        data=header+bytes(512)+original[16:]+bytes(128)
        self.assertEqual(parts(data),parts(original))
        with self.assertRaises(ValueError):
            parts(data[:-129])
        full=sha1(original[16:]).hexdigest().upper()
        half=sha1(original[16:16+16384]).hexdigest().upper()
        self.assertEqual(identify(data,{full,half}),(full,'exact'))
        self.assertEqual(identify(data,{half}),(half,'mirrored'))
        data[529]^=1
        self.assertEqual(identify(data,{half})[1],'unmatched')

    def test_overdump_requires_complete_container_and_catalog_chip(self):
        prg=bytes(32768)
        chip=bytes([3])*16384
        container=prg+bytes([255])*16384+chip
        data=b'NES\x1a'+bytes([2,4,48,0])+bytes(8)+container
        digest=sha1(prg+chip).hexdigest().upper()
        crc=zlib.crc32(container)
        entry=(3,2,4,2,2,zlib.crc32(prg+chip))
        self.assertEqual(identify(data,{digest})[1],'unmatched')
        with patch.dict(OVERDUMPS,{crc:entry}):
            self.assertEqual(identify(data,{digest}),(digest,'overdump'))
            self.assertEqual(identify(data,set())[1],'unmatched')
            for at,mask in [(6,16),(7,8),(16,1),(40000,1),(60000,1)]:
                changed=bytearray(data)
                changed[at]^=mask
                self.assertEqual(identify(changed,{digest})[1],'unmatched')
            OVERDUMPS[crc]=(*entry[:5],0)
            self.assertEqual(identify(data,{digest})[1],'unmatched')

    def test_fixed_bank_windows_require_identical_copies_and_chip_hash(self):
        banks=[bytes([i])*16384 for i in range(8)]
        chip=b''.join(banks)
        raw=b''.join(b+banks[-1] for b in banks)
        header=b'NES\x1a'+bytes([16,0,0x70,0])+bytes(8)
        data=header+raw
        digest=sha1(chip).hexdigest().upper()
        self.assertEqual(identify(data,{digest})[1],'unmatched')
        entry={zlib.crc32(raw):zlib.crc32(chip)}
        with patch.dict(UNROM_WINDOWS,entry):
            self.assertEqual(identify(data,{digest}),(digest,'overdump'))
            self.assertEqual(chip_image(data,digest,2,[{'mirror':1}]),
                             b'NES\x1a'+bytes([8,0,0x21,0])+bytes(8)+chip)
            for at in [4,6,7,16,16+16384]:
                modified=bytearray(data)
                modified[at]^={4:24,7:8}.get(at,1)
                if at>=16:
                    # Even a known container CRC must pass the chip checks.
                    UNROM_WINDOWS[zlib.crc32(modified[16:])]=zlib.crc32(chip)
                self.assertEqual(identify(modified,{digest})[1],'unmatched')

    def test_prefer_compared_archive_without_demoting_better_chips(self):
        new=('exact',Path('a.zip'),'new')
        old=('exact',Path('z.zip'),'old')
        mirror=('mirrored',Path('m.zip'),'other')
        records=[mirror,old,new]
        self.assertEqual(ordered_entries(records),[new,old,mirror])
        self.assertEqual(ordered_entries(records,'old'),[old,new,mirror])
        self.assertEqual(ordered_entries(records,'absent'),[new,old,mirror])
        self.assertEqual(ordered_entries(records,'other'),[new,old,mirror])

    def test_duplicate_files_and_invalid_archives(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            data=probe()
            digest=sha1(data[16:]).hexdigest().upper()
            (folder/'plain.nes').write_bytes(data)
            with ZipFile(folder/'other.zip','w') as z:
                z.writestr('different-name.nes',data)
            (folder/'bad.zip').write_bytes(b'bad')
            index,counts,_=inventory(folder,{digest})
            self.assertEqual(len(index),1)
            self.assertEqual(counts,{'exact':2,'invalid':1})

    def test_comparison_rejects_losses_and_new_disagreements(self):
        base=dict(status='replayed',active=1,idle=2,start=3)
        reviewed=dict(base,comparison='COMPARED',review_frames=[150])
        self.assertFalse(changed(base,reviewed))
        self.assertTrue(changed(reviewed,base))
        self.assertTrue(changed(base,dict(base,status='missing')))
        self.assertTrue(changed(base,dict(base,active=2)))
        self.assertTrue(changed(reviewed,dict(reviewed,review_frames=[150,250])))
        self.assertFalse(changed(reviewed,dict(reviewed,review_frames=[])))
        scored=dict(reviewed,exact_frames=[294],reference_profile={'host':'a'})
        self.assertTrue(changed(scored,dict(scored,exact_frames=[])))
        self.assertTrue(changed(scored,dict(scored,reference_profile={'host':'b'})))
        self.assertFalse(changed(scored,dict(scored,exact_frames=[150,294])))

    def test_late_replay_and_movie_export(self):
        class Session:
            frame=540
            def export_state(self):
                return self.frame
            def import_state(self,frame):
                self.frame=frame
            def run(self,moves,expected):
                self.frame+=sum(m[0] for m in moves)
                return dict(frame=self.frame,image_crc=1,memory_crc=self.frame)

        for region,frames in [('pal',3000),('ntsc',3600)]:
            session=Session()
            soak=soak_replay(session,session.run,region)
            self.assertEqual(session.frame,540+frames)
            self.assertTrue(soak['static_video'])
            self.assertFalse(soak['static_ram'])
            case=dict(status='replayed',active=dict(frame=540),region=region,soak=soak,archive='a')
            movie,=movies([case,dict(case,alternate_header=True)],region,True)
            total=0
            for step in movie['steps']:
                total+=sum(m[0] for m in step['moves'])
                self.assertEqual(total,step['end']['frame'])
            self.assertEqual(total,session.frame)
            self.assertTrue(changed(case,dict(case,soak={})))
            broken=Session()
            broken.import_state=lambda frame: None
            with self.assertRaisesRegex(ValueError,'late replay diverged'):
                soak_replay(broken,broken.run,region)

    def test_followup_requires_original_timeline(self):
        profile=dict(host='host',window=2,cores=['one','two'])
        case=dict(status='replayed',region='ntsc',mapper=0,archive='a',payload='game',
                  labels=[dict(name='test')],reference_profile=profile,active=dict(frame=540),
                  exact_frames=[],soak=dict(samples=[dict(frame=840+i*300) for i in range(12)]))
        movie,=movies([case],'ntsc',review_only=True)
        actions=[s['moves'] for s in movie['steps']]
        digest=sha256(json.dumps(actions,separators=(',',':')).encode()).hexdigest()
        samples=[dict(frame=s['end']['frame'],cores=[dict(error=0),dict(error=0)],
                      between=dict(error=0)) for s in movie['steps']]
        ref=dict(profile,mapper=0,movie=digest,status='COMPARED',samples=samples)
        result=followup(case,ref,True,profile['cores'])
        self.assertEqual(len(result['both']),13)
        self.assertEqual(case['exact_frames'],[])
        for field in (dict(movie='other'),dict(samples=samples[:-1]),dict(mapper=1),dict(cores=['one','x'])):
            with self.assertRaises(ValueError):
                followup(case,dict(ref,**field),True,profile['cores'])

    def test_separate_board_and_accessory_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'scores'
            row=dict(sha256='cart',region='ntsc',movie='same',build='build',cores=['a','b'])
            unscored=dict(row,status='ACCESSORY')
            measured=dict(row,power_pad=True,status='COMPARED',samples=[dict(cores=[{},{}],between={})])
            other=dict(measured,alternate_mapper=206)
            for sequence in ([unscored,measured,other],[other,measured,unscored]):
                path.write_text(''.join(json.dumps(r)+'\n' for r in sequence))
                scores=evidence([path],'build')
                self.assertEqual(scores['cart','ntsc'],measured)
                self.assertEqual(scores['cart','ntsc',206],other)
            for rows in ([dict(measured,samples=[])],[dict(measured,scan=[1,3])],
                         [measured,dict(unscored,movie='new')]):
                path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                with self.assertRaises(ValueError):
                    evidence([path],'build')

    def test_evidence_scope(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'scores'
            row=dict(sha256='cart',build='build',cores=['a','b'])
            path.write_text(''.join(json.dumps(dict(row,region=r))+'\n' for r in ['pal','ntsc']))
            self.assertEqual(len(evidence([path],'build')),2)
            with self.assertRaises(ValueError):
                evidence([path],'stale')
            with self.assertRaises(ValueError):
                evidence([path,path],'build')


if __name__=='__main__':
    unittest.main()

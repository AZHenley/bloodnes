"""Fast self-checks for playthrough parsers, measurements and classifications."""
import csv
from io import BytesIO
from hashlib import sha256
from match_inputs import MULTICARTS, mario_menu, TEAM_COURSES, super_team
from match_inputs import match_stream, MATCHES, tournament, TRACK_MEETS, wild_gunman
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from playthroughs import FIELDS, HERE, goal_status, poll_stream, traces, validate
from target_inputs import GALLERIES, balloon, gangster, pinwheel, bottle
from quiz_inputs import QUIZZES, keyboard, response
from route_inputs import archive_url, decode, unpack
from route_evidence import counts
from route_cartridges import identify, recorded_hash
from playthrough_report import PRIORITY, count_outcomes, group_misses, summarize


FM2 = b'version 3\npalFlag 0\nport0 1\nport1 1\nport2 0\nfourscore 0\n'
KEY = b'LogKey:#Power|Reset|#P1 Up|P1 Down|P1 Left|P1 Right|P1 Start|P1 Select|P1 B|P1 A|'


def bk2(rows, key=KEY, framed=True):
    data = BytesIO()
    with ZipFile(data, 'w') as z:
        z.writestr('Header.txt', 'Platform NES\r\nPAL 0\r\n')
        body = key+b'\n'+rows
        z.writestr('Input Log.txt', b'[Input]\n'+body+b'[/Input]\n' if framed else body)
    return data.getvalue()


def fcm(events, frames=4):
    data = bytearray(52)
    data[:4] = b'FCM\x1a'
    for pos, value in ((4, 2), (8, 2), (12, frames), (20, len(events)), (28, 52)):
        data[pos:pos+4] = value.to_bytes(4, 'little')
    return bytes(data) + events


class ControllerTests(unittest.TestCase):
    def test_famtasia(self):
        header = b'FMV\x1a'+bytes([0, 128])+bytes(138)
        two = header[:5]+bytes([192])+header[6:]
        data, connected = decode(header+bytes([0,1,2,4,8,16,32,64,128]), 1)
        self.assertFalse(connected)
        self.assertEqual(data[1::3], bytes([128,64,16,32,2,1,4,8]))
        self.assertFalse(any(data[::3]+data[2::3]))
        self.assertEqual(decode(two+bytes([3,48]), 0), (bytes([0,192,3]), True))
        for bad in (header, two+b'x', header[:4]+bytes([128,128])+bytes(140),
                    header[:5]+bytes([160])+bytes(140)):
            with self.assertRaises(ValueError):
                decode(bad, 0)
        digest = b'0123456789ABCDEF'*2
        self.assertEqual(recorded_hash(FM2+b'romChecksum 0x'+digest+b'\r\n'),
                         digest.decode().lower())

    def test_fcm(self):
        # Cold reset and A at boot, then player two holds Right from frame 3.
        movie = fcm(bytes([0x81, 0, 0x2f, 2, 0xa0, 2]))
        self.assertEqual(decode(movie, 0), (bytes([0,1,0]*2+[0,1,128]*2), True))
        with self.assertRaises(ValueError):
            decode(movie, 1)
        # Mid-run reset and a button released on the same frame.
        movie = fcm(bytes([1, 0xa1, 2, 1]))
        self.assertEqual(decode(movie, 0)[0], bytes([0,2,0]*2+[1,0,0,0,0,0]))
        movie = fcm(bytes([0x20, 0, 1]), 257)
        self.assertEqual(decode(movie, 0)[0], bytes(3*256)+bytes([0,1,0]))

    def test_four_score_fcm(self):
        movie = fcm(bytes([0x30, 1, 31, 0xa1, 1, 16, 0x3f, 1]))
        self.assertEqual(decode(movie, 1, 'four-score'),
                         (bytes([0,0,0,1,128, 1,0,0,0,128, 0,0,0,0,0]), True))
        with self.assertRaises(ValueError):
            decode(movie, 0)
        with self.assertRaises(ValueError):
            decode(movie, 0, 'zapper')

    def test_fcm_conversion(self):
        movie = fcm(bytes([0xa7, 2, 1]))
        self.assertEqual(decode(movie, 0, ignored=((2,7),))[0],
                         bytes(6)+bytes([0,2,0]*2))
        for events in ((), ((1,7),), ((2,7),(3,7))):
            with self.assertRaises(ValueError):
                decode(movie, 0, ignored=events)

    def test_archive_names(self):
        for key, url in [('12', '12M'), ('s12', '12S')]:
            self.assertEqual(archive_url(key), f'https://tasvideos.org/{url}?handler=Download')
        for name in ('s', '../12', '12S', '', 's1.zip'):
            with self.assertRaises(ValueError):
                archive_url(name)

    def test_fcm_rejects_bad_events(self):
        for events in ([16], [0x20], [0x20, 5], [0xa3, 1], [0x83]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                decode(fcm(bytes(events)), 0)
        with self.assertRaises(ValueError):
            decode(fcm(bytes([0]))[:-1], 0)

    def test_two_pads(self):
        movie = FM2+b'|2|........|........||\n|0|R......A|.L..T...||\n|1|..D.....|.....S..||'
        self.assertEqual(decode(movie, 1), (bytes([0,129,72,1,32,4]), True))
        self.assertEqual(decode(movie, -1)[0], bytes(3)+decode(movie,0)[0])

    def test_one_pad(self):
        data = bk2(b'|..|U..R...A|\n|.r|.DL.SsB.|\n')
        self.assertEqual(decode(data, 0), (bytes([0,145,0,1,110,0]), False))
        with self.assertRaises(ValueError):
            decode(data, 1)

    def test_bk2_layouts(self):
        rows = b'|..|.......A|\r\n'
        self.assertEqual(decode(bk2(rows, framed=False), 0), (bytes([0,1,0]), False))
        key = KEY.replace(b'#Power', b'#Reset Cycle|Power')
        self.assertEqual(decode(bk2(b'|    0,..|.......A|\n', key), 0), (bytes([0,1,0]), False))
        with self.assertRaises(ValueError):
            decode(bk2(b'|62000,.r|........|\n', key), 0)
        pad = '#P1 ↑|P1 ↓|P1 ←|P1 →|P1 开始|P1 选择|P1 B|P1 A|'
        key = ('LogKey:#电源|重设|'+pad+pad.replace('P1','P2')).encode()
        self.assertEqual(decode(bk2(b'|..|...R....|......B.|\n', key), 0),
                         (bytes([0,128,2]), True))
        with self.assertRaises(ValueError):
            decode(bk2(rows, key=b'LogKey:'), 0)

    def test_editor_projects(self):
        header = FM2+b'length 2\n'
        tail = b'\x03\0\0\0editor data\n|0|........|........||'
        binary = header+b'binary 1\n|'+bytes([2,0,0,0,129,64])
        text = header+b'|2|........|........||\n|0|R......A|.L......||\n'
        for movie in (text, binary):
            self.assertEqual(decode(movie+tail, 1), (bytes([0,129,64]), True))
        single = binary.replace(b'port1 1', b'port1 0').split(b'|')[0]+b'|'
        self.assertEqual(decode(single+bytes([0,8,2,4])+tail, 0),
                         (bytes([0,8,0,2,4,0]), False))
        plain = binary.replace(b'length 2\n', b'')
        self.assertEqual(decode(plain, 1), (bytes([0,129,64]), True))
        for bad in (plain[:-1], plain+tail, single, single+bytes([0,0,4,0]), binary[:-1],
                    binary.replace(b'length 2', b'length -1'),
                    binary.replace(b'length 2', b'length 1\nlength 2'),
                    text[:text.rfind(b'\n|')]):
            with self.assertRaises(ValueError):
                decode(bad, 0)

    def test_multiframe_alignment(self):
        movie = FM2 + b'|0|........|........||\n'*3 + b'|0|.......A|........||\n'
        self.assertEqual(decode(movie, -3)[0], bytes(18) + bytes([0, 1, 0]))
        self.assertEqual(decode(movie, 3)[0], bytes([0, 1, 0]))
        for trim in (-9, 4, 9):
            with self.assertRaises(ValueError):
                decode(movie + b'|0|........|........||\n', trim)

    def test_power_cycles(self):
        fm = FM2.replace(b'port1 1', b'port1 0') + b'|2|........||\n|2|.......A||'
        self.assertEqual(decode(fm, 0), (bytes([0,0,0,2,1,0]), False))
        with self.assertRaises(ValueError):
            decode(fm.replace(b'A||', b'A|X|'), 0)
        self.assertEqual(decode(bk2(b'|..|........|\n|P.|........|\n'), 0)[0],
                         bytes([0,0,0,2,0,0]))
        self.assertEqual(decode(fcm(bytes([0xa2, 1])), 0)[0],
                         bytes(3)+bytes([2,0,0])+bytes(6))

    def test_unsupported_commands(self):
        inputs = b'|0|........|........||\n|2|........|........||'
        for movie in (FM2+inputs.replace(b'|2|', b'|3|'), FM2.replace(b'palFlag 0', b'palFlag 1')+inputs[:24],
                      FM2+b'savestate abc\n'+inputs[:24], bk2(b'|..|........|\n|X.|........|\n')):
            with self.assertRaises(ValueError):
                decode(movie, 0)
        data = BytesIO()
        with ZipFile(data, 'w') as z:
            z.writestr('other.nes', b'')
        with self.assertRaises(ValueError):
            unpack(data.getvalue())

    def test_four_score(self):
        header = FM2.replace(b'fourscore 0', b'fourscore 1')
        fm2 = header + b'|0|.......A|......B.|....T...|R.......||'
        key = b'LogKey:#Power|Reset|' + b''.join(
            f'#P{n} A|P{n} B|P{n} Select|P{n} Start|P{n} Up|P{n} Down|P{n} Left|P{n} Right|'.encode()
            for n in range(1, 5))
        bk = bk2(b'|..|A.......|.B......|...S....|.......R|\n', key)
        for movie in (fm2, bk):
            self.assertEqual(decode(movie, 0, 'four-score'), (bytes([0,1,2,8,128]), True))
            with self.assertRaises(ValueError):
                decode(movie, 0)
        with self.assertRaises(ValueError):
            decode(fm2.replace(b'R.......|', b'|'), 0, 'four-score')

    def test_power_pad(self):
        key = KEY+b'#P2 PP2|P2 PP1|P2 PP5|P2 PP9|P2 PP6|P2 PP10|P2 PP11|P2 PP7|P2 PP4|P2 PP3|P2 PP12|P2 PP8|'
        movie = bk2(b'|..|........|............|\n|..|....S...|2..9......C.|\n', key)
        self.assertEqual(decode(movie, 1, 'mat'), (bytes([0,8,2,9]), True))
        with self.assertRaises(ValueError):
            decode(movie, 0)
        with self.assertRaises(ValueError):
            decode(bk2(b'|..|........|1|\n', key), 0, 'mat')

    def test_zapper(self):
        key = KEY+b'#P2 Zapper X|P2 Zapper Y|P2 Fire|'
        movie = bk2(b'|..|........|  130,   45,.|\n|..|.......A|  210,   84,F|\n', key)
        self.assertEqual(decode(movie, -1, 'zapper'),
                         (bytes([0,0,130,45,0])*2 + bytes([0,1,210,84,1]), True))
        header = FM2.replace(b'port1 1', b'port1 2')
        self.assertEqual(decode(header+b'|0|........|135 20 1 5 72143||', 0, 'zapper'),
                         (bytes([0,0,135,20,1]), True))
        for value in (b'0 241 0 0 0', b'256 0 0 0 0', b'0 240 2 0 0'):
            with self.assertRaises(ValueError):
                decode(header + b'|0|........|'+value+b'||', 0, 'zapper')
        with self.assertRaises(ValueError):
            decode(bk2(b'|..|........|  120,   85,F|\n'*2, key), 1, 'zapper')

    def test_poll_adjustment(self):
        data = bytes([0,0,8,0,0,1])
        self.assertEqual(poll_stream(data, -2), bytes(4)+data)
        self.assertEqual(poll_stream(data, 1), data[2:])
        self.assertEqual(poll_stream(data, 0), data)
        for stream, trim in ((data, 2), (data, -9), (data[:-1], 0), (bytes(2), 1)):
            with self.assertRaises(ValueError):
                poll_stream(stream, trim)

    def test_checkpoint_error(self):
        row = dict.fromkeys(FIELDS, 1)
        row['halt'] = 0
        validate([row], [row])
        for changed in ([], [row, row], [dict(row, pcm=2)], [dict(row, video=2)]):
            with self.assertRaises(ValueError):
                validate([row], changed)
        failed = dict(row, halt=True, input_frame=0)
        with self.assertRaises(ValueError):
            validate([failed], [failed])
        validate([failed], [failed], True)
        after = dict(failed, input_frame=1, frames=2)
        validate([row, after], [row, after], True)
        with self.assertRaises(ValueError):
            validate([failed, after], [failed, after], True)
        with self.assertRaises(ValueError):
            validate([row], [row], True)

    def test_maze_score(self):
        from pacman_maze import verify_maze
        ram = bytearray(2048)
        ram[0x68] = 22
        for cleared, value in [(835, 9998800), (836, 10880), (999, 1979920)]:
            ram[0x70:0x76] = bytes(map(int, f'{value//10:06d}'[::-1]))
            self.assertEqual(verify_maze(cleared, ram), value)
            with self.assertRaises(ValueError):
                verify_maze(cleared-1, ram)
        ram[0x70] = 10
        with self.assertRaises(ValueError):
            verify_maze(999, ram)

    def test_reference_summary(self):
        frames = ['1800','3600','5400','7200','9000']
        a = [0,0,0.2,None,0.4]
        b = [0,0.1,0,0.2,0.3]
        samples = [{n:dict(error=e) for n,e in zip(frames, errors)} for errors in (a,b)]
        self.assertEqual(counts(samples, frames),
                         dict(checkpoints=5, both=1, fceumm_only=1, nestopia_only=1,
                              neither=1, inconclusive=1, first_neither='9000'))
        with self.assertRaises(ValueError):
            counts(samples, frames[:-1])

    def test_recorded_cartridges(self):
        from hashlib import sha1
        head = b'NES\x1a' + bytes([1, 1, 0, 0]) + bytes(8)
        body = bytes(24576)
        image = head + body
        digest = sha1(image).hexdigest()
        self.assertEqual(identify(image, digest), ('image', head.hex()))
        self.assertEqual(identify(image, sha1(body).hexdigest()), ('payload', ''))
        self.assertEqual(identify(head[:7]+b'DiskDude!'+body, digest), ('header', head.hex()))
        self.assertEqual(identify(image[:-1]+b'1', digest), ('unconfirmed', ''))
        self.assertEqual(identify(image, ''), ('unrecorded', ''))
        self.assertEqual(recorded_hash(b'romChecksum base64:AQID\n|'), '010203')
        with (HERE/'playthroughs.csv').open() as file:
            cases = {r['route']: r for r in csv.DictReader(file)
                     if r['observation'].startswith(('Alternate cartridge.', 'Different header.'))}
        with (HERE.parent/'docs/route-cartridges.csv').open() as file:
            for r in csv.DictReader(file):
                case = cases.pop(r['route'])
                self.assertEqual(case['game'], r['game'])
                header = case['observation'].startswith('Different header.')
                self.assertEqual(header, r['match'] == 'header')
                self.assertEqual(bool(r['matching_header']), header)
                if header:
                    self.assertRegex(r['matching_header'], r'^4e45531a[0-9a-f]{24}$')
        self.assertFalse(cases)

    def test_reference_file(self):
        checks = traces(HERE/'route_checks.csv')
        seen = set()
        with (HERE.parent/'docs/route-comparisons.csv').open() as file:
            for r in csv.DictReader(file):
                key = r['route']
                self.assertNotIn(key, seen)
                seen.add(key)
                total = sum(int(r[k]) for k in ('both','fceumm_only','nestopia_only',
                                                'neither','inconclusive'))
                self.assertEqual(total, len(checks[key]))
                self.assertEqual(total, int(r['checkpoints']))
                if int(r['neither']):
                    self.assertIn(int(r['first_neither']), [x['frames'] for x in checks[key]])
                else:
                    self.assertEqual(r['first_neither'], '')
        self.assertTrue(seen)

    def test_strict_goals(self):
        goals = [dict(status=s) for s in ('ending', 'result')]
        self.assertEqual(goal_status(goals), 0)
        for status in ('miss', 'review', 'halt', 'loss', 'draw', 'milestone'):
            self.assertEqual(goal_status(goals+[dict(status=status)]), 2)

    def test_report_groups(self):
        rows = [dict(game='A', cart_sha256=cart, status=status) for cart, status in
                [('a', 'miss'), ('a', 'milestone'), ('b', 'ending'), ('b', 'ending')]]
        self.assertEqual(count_outcomes(rows, 'game'), {'ending': 1})
        self.assertEqual(count_outcomes(rows, 'cart_sha256'), {'ending': 1, 'milestone': 1})

    def test_missed_game_comparisons(self):
        rows = [dict(game=k[0], route=k, status='miss') for k in
                ('A1', 'B1', 'C1', 'C2', 'D1', 'D2', 'E1')]
        rows.append(dict(game='E', route='E2', status='ending'))
        refs = [dict(route=k, neither=n, inconclusive=i) for k, n, i in
                [('B1', '0', '2'), ('C1', '0', '0'), ('C2', '1', '0'),
                 ('D1', '0', '0'), ('D2', '0', '1'), ('E1', '4', '0')]]
        self.assertEqual(dict(group_misses(rows, refs)), {
            'A': 'no comparison', 'B': 'partly inconclusive',
            'C': 'differed from both', 'D': 'matched a reference throughout a route'})

    def test_catalog_outcomes(self):
        statuses = {}
        for prefix, filename in [('', 'playthroughs.csv'), ('variant/', 'variant_routes.csv')]:
            with (HERE/filename).open() as file:
                for row in csv.DictReader(file):
                    statuses[prefix+row['route']] = row['status']
        with (HERE.parent/'docs/playthrough-coverage.csv').open() as file:
            for row in csv.DictReader(file):
                routes = row['routes'].split()
                if routes:
                    best = min((statuses[k] for k in routes), key=PRIORITY.index)
                    self.assertEqual(row['status'], best, row['game'])
                else:
                    self.assertIn(row['status'], ('unavailable', 'unrouted'), row['game'])

    def test_saved_script(self):
        from playthroughs import saved_script
        from tempfile import TemporaryDirectory
        data = bytes([0, 16, 0])
        case = dict(route='match130', stream_sha256=sha256(data).hexdigest())
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertIsNone(saved_script(case, folder))
            self.assertIsNone(saved_script(case, None))
            path = folder/'match130'/'inputs.bin'
            path.parent.mkdir()
            path.write_bytes(data)
            self.assertEqual(saved_script(case, folder), data)
            path.write_bytes(data + b'0')
            with self.assertRaises(ValueError):
                saved_script(case, folder)
            with self.assertRaises(ValueError):
                saved_script(dict(case, route='../match130'), folder)

    def test_captured_inputs(self):
        from playthroughs import captured
        from tempfile import TemporaryDirectory
        data = bytes([0, 16, 0, 0, 0, 0])
        digest = sha256(data).hexdigest()
        case = dict(route='legacy12', source='legacy', port2='pad', stream_sha256=digest)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder/digest/'inputs.bin'
            path.parent.mkdir()
            path.write_bytes(data)
            by_frame = dict(expected={})
            by_poll = dict(expected={'polls': 3})
            self.assertEqual(captured(case, by_frame, folder), ('frames', data, True))
            self.assertEqual(captured(case, by_poll, folder), ('polls', data, True))
            self.assertEqual(captured(dict(case, source='r08'), None, folder), ('polls', data, True))
            unplugged = dict(case, source='tasvideos', port2='empty')
            self.assertEqual(captured(unplugged, None, folder), ('frames', data, False))
            with self.assertRaises(ValueError):
                captured(dict(case, stream_sha256='../other'), None, folder)
            path.write_bytes(data[:-1])
            with self.assertRaises(ValueError):
                captured(case, by_frame, folder)
            route = folder/case['route']/'inputs.bin'
            route.parent.mkdir()
            route.write_bytes(data)
            self.assertEqual(captured(case, by_poll, folder), ('polls', data, True))

    def test_flipper_controls(self):
        import pinball
        self.assertEqual(pinball.points([9, 8, 7, 6, 5, 4, 2]), 987654)
        self.assertEqual(pinball.moves(bytes([0, 17, 17, 16])),
                         [[1, 0, 'unplugged'], [2, 17, 'unplugged'], [1, 16, 'unplugged']])
        self.assertEqual(len(pinball.START + pinball.LAUNCH), 379)

    def test_target_selection(self):
        tiles = [dict(tile=228, x=16, y=46)]*4
        self.assertEqual(pinwheel(tiles), (24, 54))
        self.assertIsNone(pinwheel(tiles[:-1]))
        self.assertEqual(bottle([dict(tile=8, x=42, y=67)]), (46, 82))
        self.assertIsNone(bottle(tiles))
        balloons = [dict(tile=3, x=65, y=y) for y in (10, 118, 54)]
        self.assertEqual(balloon(balloons), (65, 58))
        self.assertIsNone(balloon([dict(tile=3, x=5, y=90)]))
        civilians = [dict(tile=k, x=60, y=80) for k in (73, 93, 113)]
        self.assertIsNone(gangster(civilians + [dict(tile=134, x=60, y=92)]))
        for k in (1, 24, 49):
            self.assertEqual(gangster(civilians + [dict(tile=k, x=188, y=80)]), (192, 112))

    def test_quiz_inputs(self):
        self.assertEqual(response(b"Ab & 1+~ignored\r"), b"Ab & 1+")
        self.assertEqual(response(b"OK\rjunk"), b"OK")
        for invalid in (b"\r", b"NO END", b"\x00\r"):
            with self.assertRaises(ValueError):
                response(invalid)
        with self.assertRaises(ValueError):
            list(keyboard(b' ...'))
        # A, B, 1 and END on the 10-column keyboard, starting at A.
        self.assertEqual(list(keyboard(b'a b+1')),
                         [1, 128, 1, 16, 1] + [32]*3 + [128]*8 + [1])

    def test_match_inputs(self):
        from match_inputs import RACES
        for name in (*MATCHES, *RACES):
            stream = match_stream(name, 4000)
            self.assertEqual(len(stream), 12000)
            self.assertFalse(any(stream[::3]) or any(stream[2::3]))
            self.assertEqual(stream[1::3][300:304], bytes([8, 8, 8, 0]))
            self.assertEqual(stream[:1800], match_stream(name, 600))
            for n in (3599, 3600, 3601):
                self.assertEqual(stream[:3*n], match_stream(name, n))
        for name, frames in (('invalid', 1), ('match001', 0), ('match001', 1000001)):
            with self.assertRaises(ValueError):
                match_stream(name, frames)

    def test_foreman_opener(self):
        stream = match_stream('match148', 16021)
        self.assertFalse(any(stream[::3]) or any(stream[2::3]))
        buttons = stream[1::3]
        self.assertEqual(buttons[:1380], match_stream('match136', 1380)[1::3])
        self.assertEqual([i for i, pad in enumerate(buttons) if i >= 1380 and pad == 8],
                         [5940, 10830, 12960, 13650, 16020])
        with self.assertRaises(ValueError):
            match_stream('match148', 16020)

    def test_perfect_bowling_inputs(self):
        stream = match_stream('match147', 13783)
        self.assertFalse(any(stream[::3]) or any(stream[2::3]))
        buttons = stream[1::3]
        self.assertEqual(len(buttons), 583 + 12*1100)
        for i in range(583, len(buttons), 1100):
            roll = buttons[i:i+1100]
            self.assertIn(64, roll)
            self.assertEqual(roll.count(b'\x00\x01'), 3)
        with self.assertRaises(ValueError):
            match_stream('match147', 13782)

    def test_alternate_payloads(self):
        from playthroughs import variant_cases
        with (HERE/'playthroughs.csv').open() as file:
            cases = {row['route']: row for row in csv.DictReader(file)}
        variants = variant_cases(cases)
        main = traces(HERE/'route_checks.csv')
        other = traces(HERE/'variant_checks.csv')
        self.assertTrue(variants)
        self.assertEqual(variants.keys(), other.keys())
        for key, row in variants.items():
            self.assertNotEqual(cases[key]['cart_sha256'], row['cart_sha256'])
            self.assertEqual(cases[key]['stream_sha256'], row['stream_sha256'])
            self.assertIn(row['status'], ('miss','review','ending','result','loss','draw','milestone'))
            validate(other[key], other[key])
            end = other[key][-1]
            self.assertEqual(end['frames'], int(row['frames'])+int(row['tail']))
            self.assertEqual(end['input_frame'], int(row['frames']))
            first = next((str(v['frames']) for v, w in zip(other[key], main[key]) if v != w), '')
            self.assertEqual(row['first_difference'], first)
            if not first:
                self.assertEqual(other[key], main[key])

    def test_manifest(self):
        with (HERE/'playthroughs.csv').open() as f:
            cases = list(csv.DictReader(f))
        self.assertIn(summarize(cases), (HERE.parent/'docs/playthroughs.md').read_text())
        old = {row['movie']:row for row in json.loads((HERE/'endings.json').read_text())}
        checks = traces(HERE/'route_checks.csv')
        self.assertEqual({row['route'] for row in cases}, checks.keys())
        self.assertEqual(len(checks), len(cases))
        self.assertEqual(len({row['input_sha256'] for row in cases}),len(cases))
        for r in cases:
            self.assertRegex(r['route'], r'^(?:(tas|sub|legacy|poll|match|track|duel|warp|duck)[0-9]+|duckgame)$')
            self.assertIn(r['status'], ['ending','result','loss','draw','milestone','miss','review','halt'])
            self.assertIn(r['ram'], ['zero','striped','ones'])
            self.assertIn(r['port2'], ['empty','pad','mat','zapper','four-score'])
            if r['source']=='legacy':
                ref = old.pop(r['movie'])
                for field in ('cart_sha256','input_sha256'):
                    self.assertEqual(r[field], ref[field])
            elif r['route'] in ('warp2', 'warp3'):
                size = int(r['route'][-1])
                wait, cart = MULTICARTS[size]
                self.assertEqual((r['movie'], r['source'], r['port2'], r['cart_sha256']),
                                 (r['route'], 'script', 'pad', cart))
                self.assertEqual(len(mario_menu(size, b'')), (wait+1)*3)
                self.assertEqual(int(r['frames']), 17867+wait+1)
                self.assertEqual(r['input_sha256'], r['stream_sha256'])
            elif r['route'] in ('duck2', 'duck3'):
                from record_duck import COMBOS
                size = int(r['route'][-1])
                self.assertEqual((r['movie'], r['source'], r['port2'], r['cart_sha256']),
                                 (r['route'], 'script', 'zapper', MULTICARTS[size][1]))
                self.assertEqual(int(r['frames']), COMBOS[size][-2])
                self.assertEqual(r['input_sha256'], r['stream_sha256'])
            elif r['route']=='duckgame':
                self.assertEqual((r['movie'], r['source'], r['port2'], r['frames']),
                                 ('duckgame', 'script', 'zapper', '341329'))
                self.assertEqual(r['input_sha256'], r['stream_sha256'])
            elif r['route'] in TEAM_COURSES:
                data = super_team(TEAM_COURSES[r['route']])
                self.assertEqual((r['source'], r['movie'], r['port2'], r['trim']),
                                 ('script', r['route'], 'mat', '0'))
                self.assertEqual(len(data), int(r['frames'])*4)
                for field in ('input_sha256', 'stream_sha256'):
                    self.assertEqual(r[field], sha256(data).hexdigest())
            elif r['route'] in TRACK_MEETS or r['route'] == 'duel002':
                gun = r['route'] == 'duel002'
                data = wild_gunman() if gun else tournament(r['route'])
                self.assertEqual((r['source'], r['movie'], r['port2'], r['trim']),
                                 ('script', r['route'], 'zapper' if gun else 'mat', '0'))
                self.assertEqual(len(data), int(r['frames'])*(5 if gun else 4))
                for field in ('input_sha256', 'stream_sha256'):
                    self.assertEqual(r[field], sha256(data).hexdigest())
            elif r['route'] == 'match131':
                from match_inputs import finish_tecmo_bowl
                prefix = next(c for c in cases if c['route'] == 'sub524')
                self.assertEqual((r['source'], r['movie'], r['trim']), ('script', 'match131', '0'))
                for key in ('ram', 'port2', 'cart_sha256'):
                    self.assertEqual(r[key], prefix[key])
                self.assertEqual(int(prefix['frames']), 72769)
                with self.assertRaises(ValueError):
                    finish_tecmo_bowl(b'')
                data = finish_tecmo_bowl(bytes(72769*3))
                self.assertEqual(len(data), int(r['frames'])*3)
                self.assertEqual(data[72769*3:72770*3], bytes([0, 81, 0]))
                self.assertEqual(r['input_sha256'], r['stream_sha256'])
            elif r['route'] == 'match130':
                import pinball
                self.assertEqual((r['source'], r['movie'], r['port2'], r['trim']),
                                 ('script', r['route'], 'empty', '0'))
                self.assertEqual(r['cart_sha256'], pinball.CART)
                self.assertEqual(int(r['frames']), pinball.FINISH)
                self.assertEqual(r['input_sha256'], r['stream_sha256'])
            elif r['route'] in GALLERIES:
                self.assertEqual((r['source'], r['movie'], r['port2'], r['trim']),
                                 ('script', r['route'], 'zapper', '0'))
                self.assertEqual(int(r['frames']), GALLERIES[r['route']][-1])
                self.assertEqual(r['input_sha256'], r['stream_sha256'])
            elif r['route'] in QUIZZES:
                self.assertEqual((r['source'], r['movie'], r['port2'], r['trim']),
                                 ('script', r['route'], 'pad', '0'))
                self.assertEqual(int(r['frames']), QUIZZES[r['route']][1])
                self.assertEqual(r['input_sha256'], r['stream_sha256'])
            elif r['source']=='script':
                self.assertEqual(r['movie'], r['route'])
                data = match_stream(r['movie'], int(r['frames']))
                for field in ('input_sha256', 'stream_sha256'):
                    self.assertEqual(r[field], sha256(data).hexdigest())
                self.assertEqual((r['port2'], r['trim']), ('pad', '0'))
            elif r['source']=='r08':
                self.assertRegex(r['route'], r'^poll[0-9]+$')
                self.assertRegex(r['movie'], r'^[A-Za-z0-9_]+\.r08$')
            else:
                self.assertEqual(r['source'], 'tasvideos')
                movie = r['movie']
                self.assertEqual(r['route'], 'sub'+movie[1:] if movie.startswith('s') else 'tas'+movie)
            seq = checks[r['route']]
            validate(seq, seq, r['status']=='halt')
            last = seq[-1]['frames']
            at = int(r['frames'])
            marks = set(range(1800, last+1, 1800)) | {last}
            if r['status']!='halt':
                self.assertEqual(last, at+int(r['tail']))
            else:
                self.assertLessEqual(last, at+int(r['tail']))
            marks.update(n for n in (at,at+300,at+900) if n<=last)
            for point in seq:
                self.assertEqual(point['input_frame'], at if point['frames'] >= at else 0)
            self.assertEqual([v['frames'] for v in seq], sorted(marks))
            for x,y in zip(seq,seq[1:]):
                self.assertLess(x['cycles'],y['cycles'])
                self.assertLess(x['samples'],y['samples'])
        self.assertFalse(old)


if __name__ == '__main__':
    unittest.main()

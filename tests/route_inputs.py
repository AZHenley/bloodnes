"""Decode the controller-only subset of archived NES FM2, FM3, FMV, FCM and BK2 recordings.

Cart and input SHA-256 pins in the route manifest select the actual bytes.
Reset is applied at the start of its frame, followed by the two pad masks.
"""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from endings import LIMIT


def member(z, name, limit=64*1024*1024):
    if z.getinfo(name).file_size > limit:
        raise ValueError('oversized input log')
    return z.read(name)


def unpack(raw):
    if len(raw) > LIMIT:
        raise ValueError('oversized controller archive')
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        if len(names) != 1 or not names[0].lower().endswith(('.fm2', '.fm3', '.bk2', '.fcm', '.fmv')):
            raise ValueError('expected one FM2, FM3, FMV, FCM or BK2')
        return member(z, names[0])


@lru_cache(maxsize=1024)
def buttons(data, bizhawk):
    if len(data) != 8:
        raise ValueError('expected eight buttons')
    order = (4, 5, 6, 7, 3, 2, 1, 0) if bizhawk else (7, 6, 5, 4, 3, 2, 1, 0)
    return sum(1 << i for c, i in zip(data, order) if c not in (32, 46))



def legacy_events(movie, four=False, ignored=()):
    """FCM v2. Read only timestamped controller changes, ignoring state data."""
    def word(i):
        return int.from_bytes(movie[i:i+4], 'little')
    if len(movie) < 52 or word(4) != 2 or movie[8] & 36 or not (movie[8] & 10):
        raise ValueError('expected NTSC power or reset FCM v2')
    size, start, count = word(20), word(28), word(12)
    if start < 52 or start + size > len(movie) or not 0 < count <= 10000000:
        raise ValueError('invalid event extent')
    pos, end, frame, state = start, start+size, 0, 0
    width = 5 if four else 3
    data = bytearray(width*count)
    skipped = []
    while pos < end:
        op = movie[pos]
        pos += 1
        length = (op >> 5) & 3
        delay = int.from_bytes(movie[pos:pos+length], 'little')
        pos += length
        # Some early encoders stored one additional high byte on wrap.
        if length in (1, 2) and delay == 0 and pos < end:
            delay = movie[pos] << (length*8)
            pos += 1
        until = frame + delay
        if pos > end or until > count:
            raise ValueError('FCM event outside movie')
        for i in range(1, width):
            data[width*frame+i:width*until:width] = bytes([state >> (8*(i-1)) & 255])*delay
        frame = until
        key = op & 31
        if op & 128:
            if key in (1, 2) and 0 < frame < count:
                data[frame*width] = key
            elif key and not (frame == 0 and key in (1,2)):
                # FCEUX's oldmovie converter keeps only reset and power.
                # Allow other events solely for explicitly pinned conversions.
                if (frame, key) not in ignored:
                    raise ValueError('unsupported FCM console command')
                skipped.append((frame, key))
        elif key < 8*(width-1):
            state ^= 1 << key
        else:
            raise ValueError('expected two standard pads')
    if tuple(skipped) != ignored:
        raise ValueError('unexpected FCM event history')
    for i in range(1, width):
        data[width*frame+i::width] = bytes([state >> (8*(i-1)) & 255])*(count-frame)
    return data


FOUR_KEY = b''.join(
    f'#P{n} A|P{n} B|P{n} Select|P{n} Start|P{n} Up|P{n} Down|P{n} Left|P{n} Right|'.encode()
    for n in range(1, 5))
MAT_ORDER = (2, 1, 5, 9, 6, 10, 11, 7, 4, 3, 12, 8)
PORT2_KEYS = {
    'four-score': FOUR_KEY,
    'mat': b'#' + b''.join(f'P2 PP{n}|'.encode() for n in MAT_ORDER),
    'zapper': b'#P2 Zapper X|P2 Zapper Y|P2 Fire|',
}


def accessory_row(field, device, bk):
    if device == 'mat':
        if len(field) != 12:
            raise ValueError('expected twelve Power Pad sensors')
        mask = sum(1 << (n-1) for c, n in zip(field, MAT_ORDER) if c != ord('.'))
        return mask.to_bytes(2, 'little')
    if bk:
        x, y, fire = field.split(b',')
        if fire not in (b'.', b'F'):
            raise ValueError('invalid Zapper trigger')
        trigger = int(fire == b'F')
    else:
        # The last two FM2 columns describe FCEUX internal gun timing.
        x, y, trigger, _, _ = map(int, field.split())
    if not (0 <= int(x) <= 255 and 0 <= int(y) <= 240 and trigger in (0, 1)):
        raise ValueError('invalid Zapper aim')
    return bytes([int(x), int(y), trigger])


FMV_BUTTONS = bytes(sum(((value >> bit) & 1) << target
                        for bit, target in enumerate((7, 6, 4, 5, 1, 0, 2, 3)))
                    for value in range(256))


def famtasia(movie, trim):
    if len(movie) <= 144 or movie[4] or movie[5] not in (128, 192):
        raise ValueError('expected reset-based FMV with one or two pads')
    two = movie[5] == 192
    width = 2 if two else 1
    count, extra = divmod(len(movie)-144, width)
    if extra or count > 10000000:
        raise ValueError('invalid FMV extent')
    data = bytearray(3*count)
    data[1::3] = movie[144::width].translate(FMV_BUTTONS)
    if two:
        data[2::3] = movie[145::width].translate(FMV_BUTTONS)
    return shift(data, trim), two


FCM_CONVERSIONS = {
    '2164': ((26495, 24), (144888, 26)),
    '686': ((20351, 7), (27437, 7)),
}


def decode(movie, trim, device="pad", *, ignored=()):
    """Return reset, pad 1 and pad 2 bytes per frame, plus port 2 topology."""
    if device != 'pad' and device not in PORT2_KEYS:
        raise ValueError('unknown accessory')
    accessory = device != 'pad'
    four = device == 'four-score'
    if movie.startswith(b'FMV\x1a'):
        if accessory:
            raise ValueError('expected standard controllers')
        return famtasia(movie, trim)
    if movie.startswith(b'FCM\x1a'):
        if accessory and not four:
            raise ValueError('expected standard controllers')
        data = legacy_events(movie, four, ignored)
        return shift(data, trim, 5 if four else 3), True
    bk = movie.startswith(b'PK')
    if bk:
        with ZipFile(BytesIO(movie)) as z:
            modern = 'Header.txt' in z.namelist()
            header = member(z, 'Header.txt' if modern else 'Header', LIMIT).decode('utf-8-sig', errors='replace').splitlines()
            lines = member(z, 'Input Log.txt' if modern else 'Input Log').rstrip(b'\r\n').splitlines()
        if 'Platform NES' not in header or 'PAL 1' in header or not lines:
            raise ValueError('unsupported BK2 header')
        # Older BizHawk projects start directly with LogKey.
        if lines[0] == b'[Input]':
            if lines[-1] != b'[/Input]':
                raise ValueError('incomplete BK2 input section')
            lines = lines[1:-1]
        if len(lines) < 2:
            raise ValueError('missing BK2 input')
        key = lines[0]
        pad = b'#P1 Up|P1 Down|P1 Left|P1 Right|P1 Start|P1 Select|P1 B|P1 A|'
        localized = '#P1 ↑|P1 ↓|P1 ←|P1 →|P1 开始|P1 选择|P1 B|P1 A|'
        if key == ('LogKey:#电源|重设|'+localized+localized.replace('P1','P2')).encode():
            key = b'LogKey:#Power|Reset|'+pad+pad.replace(b'P1', b'P2')
        cycle = key.startswith(b'LogKey:#Reset Cycle|')
        if cycle:
            key = key.replace(b'#Reset Cycle|', b'#', 1)
        two = b'P2 Up' in key
        controls = pad + (pad.replace(b'P1', b'P2') if two else b'')
        if accessory:
            two = True
            controls = FOUR_KEY if four else pad + PORT2_KEYS[device]
        if key not in (b'LogKey:#Power|Reset|'+controls, b'LogKey:#Reset|Power|'+controls):
            raise ValueError('unsupported BK2 controllers')
        lines = lines[1:]
    else:
        text, mark, body = movie.partition(b'\n|')
        header = text.decode('utf-8-sig', errors='replace').splitlines()
        two = 'port1 1' in header
        # Some older FCEUX files omit palFlag or carry a stale expansion
        # port number. No expansion bytes are accepted below.
        required = {'port0 1', 'port1 1' if two else 'port1 0', 'fourscore 0'}
        if device == 'mat':
            raise ValueError('expected BK2 for Power Pad')
        if four:
            required = {'fourscore 1'}
            two = True
        if device == 'zapper':
            required = {'port0 1', 'port1 2', 'fourscore 0'}
            two = True
        if not mark or not required.issubset(header) or 'palFlag 1' in header:
            raise ValueError('unsupported FM2 controllers or region')
        lines = None
    if any(line.lower().startswith(('savestate ', 'startsfromsavestate 1',
                                    'startsfromsaveram 1')) for line in header):
        raise ValueError('requires initial state')
    if not bk:
        # FM3 stores the frame count before the input log. Stop there,
        # without interpreting editor history, bookmarks or save states.
        lengths = [line[7:] for line in header if line.startswith('length ')]
        if lengths and (len(lengths) != 1 or not lengths[0].isdecimal()
                        or not 0 < int(lengths[0]) <= 10000000):
            raise ValueError('invalid FM3 input length')
        count = int(lengths[0]) if lengths else None
        if 'binary 1' in header:
            if (accessory or 'port2 0' not in header or
                    'microphone 1' in header):
                raise ValueError('expected a bounded binary pad recording')
            width = 3 if two else 2
            if count is None:
                # Standalone binary FM2 has no editor data after the last frame.
                count, extra = divmod(len(body), width)
                if extra or not 0 < count <= 10000000:
                    raise ValueError('invalid binary FM2 extent')
            if len(body) < width*count:
                raise ValueError('truncated binary input')
            body = body[:width*count]
            if any(command > 2 for command in body[::width]):
                raise ValueError('unsupported binary event')
            data = bytearray(3*count)
            data[::3] = body[::width]
            data[0] = 0
            data[1::3] = body[1::width]
            if two:
                data[2::3] = body[2::width]
            return shift(data, trim), two
        if count:
            stream = BytesIO(b'|'+body)
            def frames():
                for _ in range(count):
                    row = stream.readline().rstrip(b'\r\n')
                    if not row.startswith(b'|'):
                        raise ValueError('truncated text input')
                    yield row
            lines = frames()
        else:
            lines = (b'|'+body).splitlines()
    data = bytearray()
    for line in lines:
        if not line or (not bk and line.startswith((b'subtitle ', b'#'))):
            continue
        fields = line.split(b'|')
        # Some BizHawk archives omit all released buttons on the second
        # pad, or retain an extra empty field for a disconnected port.
        if bk and not accessory and len(fields) == 4 and two and fields[-1] == b'':
            fields.insert(3, b'........')
        if bk and len(fields) == 5 and not two and fields[3:] == [b'', b'']:
            fields.pop()
        # Older one-pad FM2 files omit the unused expansion field.
        if not bk and not two and len(fields) == 5 and fields[3:] == [b'', b'']:
            fields.append(b'')
        width = (7 if bk else 8) if four else ((5 if two else 4) if bk else 6)
        if (len(fields) != width or fields[0] or any(fields[6 if four else 4:]) or
                (not two and fields[3])):
            raise ValueError('malformed controller frame')
        command = fields[1]
        if bk:
            if cycle:
                if not command.startswith(b'    0,'):
                    raise ValueError('unsupported subframe reset')
                command = command[6:]
            command = command.upper()
            if command not in (b'..', b'R.', b'.R', b'P.', b'.P'):
                raise ValueError('unknown BK2 command')
            power, reset = b'P' in command, b'R' in command
        else:
            if command not in (b'0', b'1', b'2'):
                raise ValueError('unknown FM2 command')
            power, reset = command == b'2', command == b'1'
        # First-frame power/reset coincides with a cold boot.
        event = (2 if power else int(reset)) if data else 0
        if four:
            data.append(event)
            # Four Score BK2 uses A..Right, the reverse of FM2's Right..A.
            data.extend(buttons(pad[::-1] if bk else pad, False) for pad in fields[2:6])
            continue
        data.extend((event, buttons(fields[2], bk)))
        if accessory:
            data.extend(accessory_row(fields[3], device, bk))
        else:
            data.append(buttons(fields[3], bk) if two else 0)
    if accessory:
        width = 4 if device == 'mat' else 5
        if trim not in (-1, 0, 1) or len(data) <= width*trim or not data:
            raise ValueError('invalid accessory startup trim')
        first = data[:width]
        active = any(first) if device != 'zapper' else any(first[:2]) or first[4]
        if trim and active:
            raise ValueError('active accessory input at startup')
        # Keep the initial sight position when adding an idle gun frame.
        return bytes(first*max(-trim, 0) + data[max(trim, 0)*width:]), True
    return shift(data, trim), two


def shift(data, trim, width=3):
    if not -8 <= trim <= 8 or not data or len(data) <= trim*width or any(data[:max(0, trim*width)]):
        raise ValueError('invalid neutral startup trim')
    return bytes(max(0, -trim*width)) + bytes(data[max(0, trim*width):])


def archive_url(number):
    if not re.fullmatch('s?[0-9]+', number):
        raise ValueError('expected a TASVideos publication or submission ID')
    key = number[1:]+'S' if number.startswith('s') else number+'M'
    return f'https://tasvideos.org/{key}?handler=Download'


def recording(case, folder, fetch):
    number = case['movie']
    url = archive_url(number)
    path = Path(folder)/(number+'.zip')
    if path.exists():
        raw = path.read_bytes()
    elif fetch:
        raw = subprocess.check_output(['curl', '-fsSL', '--max-time', '60',
                                       '--max-filesize', str(LIMIT), url])
    else:
        raise ValueError('missing controller archive (use --fetch)')
    movie = unpack(raw)
    if sha256(movie).hexdigest() != case['input_sha256']:
        raise ValueError('controller checksum mismatch')
    device = case['port2'] if case['port2'] in PORT2_KEYS else 'pad'
    data, two = decode(movie, int(case['trim']), device, ignored=FCM_CONVERSIONS.get(number, ()))
    if not path.exists():
        path.write_bytes(raw)
    return data, two

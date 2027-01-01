"""Controller scripts for single matches without a published movie.

Each script stops on a reviewed result, including losses. The game runs
from power-on. No memory writes, savestates or emulator cheats are used.
"""

# Number of Start taps needed to enter play and initial direction index.
MATCHES = {
    'match000': (3, 0),  # 10-Yard Fight
    'match001': (2, 1),  # Soccer
    'match015': (3, 3),  # Tecmo NBA Basketball
    'match025': (3, 1),  # R.B.I. Baseball
    'match032': (7, 2),  # WCW World Championship Wrestling
}


def match_stream(name, frames):
    if name not in MATCHES or not 1 <= frames <= 1_000_000:
        raise ValueError('unknown match or invalid frame count')
    starts, phase = MATCHES[name]
    # Hold and release Start, then confirm default options with A.
    intro = bytes(300) + (bytes([8])*3 + bytes(117))*starts
    intro += (bytes([1])*4 + bytes(44))*35
    # Cycle the stick, attack, release, and attempt an upward action.
    directions = (128, 144, 160, 0, 64, 128)
    loop = bytearray()
    for direction in directions[phase:] + directions[:phase]:
        for n, pad in ((8, direction|1), (12, direction), (6, direction|2),
                       (10, 0), (12, 17), (12, 0)):
            loop.extend(bytes([pad])*n)
    stream = bytearray(3*frames)
    stream[1::3] = (intro + loop*(frames//len(loop)+1))[:frames]
    return bytes(stream)


# Frame offsets at which the runners take their marks. The opponent and
# the length of the celebration change the wait between races.
TRACK_MEETS = {
    'track001': (637, 2447, 5067, 6727, 9227, 10767, 13147, 14537, 16827, 18127, 20357, 21567),
    'track003': (952, 2792, 5292, 6952, 9392, 10902, 13252, 14672, 16842, 18142, 20312, 21522),
    'track002': (637, 2447, 4887, 6577, 8927, 10437, 12787, 14177, 16377, 17707, 19877, 21117),
}


def tournament(name):
    """Power Pad tournament, six opponents with two events each."""
    # Four bytes per frame. Reset, controller 1, then 12 sensors little-endian.
    if name == 'track003':
        # Choose World Class Track Meet on the three-game cartridge.
        stream = bytearray(100*4)
        stream.extend((bytes([0, 4, 0, 0]) + bytes(90*4))*2)
        stream.extend((0, 8, 0, 0))
        stream.extend(bytes(52*4))
    else:
        stream = bytearray(20*4)
    stream.extend((0, 8, 0, 0))
    left, right, both, off = (bytes((0, 0, mask, 0)) for mask in (1, 2, 3, 0))
    sprint = (right + off*2 + left + off*2)*100
    hurdles = (right*6 + off)*120
    for race, start in enumerate(TRACK_MEETS[name]):
        stream.extend(bytes(start*4 - len(stream)))
        stream.extend(both*210)
        stream.extend(hurdles if race % 2 else sprint)
    return bytes(stream)


def wild_gunman():
    """Game A. Trigger offsets from our search for the 999,900 score."""
    shots = (
        875, 1904, 2913, 3894, 4907, 5890, 6895, 7876,
        8867, 9833, 10867, 11852, 12821, 13818, 14834, 15807,
        16799, 17782, 18775, 19769, 20751, 21746, 22743, 23729,
        24706, 25673, 26743, 27726, 28723, 29620, 30580, 31547,
        32482, 33438, 34442, 35358, 36350, 37284, 38264, 39219,
        40176, 41132, 42114, 43042, 43982, 44980, 45925, 46910,
        47858, 48796, 49769, 50703, 51677, 52651, 53608, 54558,
        55551, 56461, 57386, 58389, 59322, 60302, 61269, 62193,
        63178, 64118, 65091, 66054, 66999, 67973, 68929, 69825,
        70780, 71734, 72658, 73623, 74587, 75499, 76460, 77431,
    )
    # Keep the light sensor on target after releasing the trigger. The
    # game checks the screen flash several frames after the last press.
    frames = shots[-1] + 5 + 1000
    data = bytearray((0, 0, 128, 120, 0))*frames
    data[8*5+1] = 8
    for t in shots:
        data[5*t+4:5*(t+5):5] = bytes([1])*5
    return bytes(data)


# The two menu animations accept Start at different times.
MULTICARTS = {
    2: (500, '94ab6aad0b0770fa87d1d213c902816b1e928dd1b8d7626f32e122b5d1103c6b'),
    3: (100, '26977a6c51a6f1e1af895b8863e8e7d57c5321621f29cf58ebfbf85163a999dd'),
}


def mario_menu(size, stream):
    """Launch Super Mario Bros. from a combination cartridge."""
    wait, _ = MULTICARTS[size]
    return bytes(wait*3) + bytes([0, 8, 0]) + stream

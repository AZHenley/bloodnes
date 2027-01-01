"""Controller scripts for sports matches and other game objectives.

Each script stops on a reviewed result, including losses. The game runs
from power-on. No memory writes, savestates or emulator cheats are used.
"""

# Number of Start taps needed to enter play and initial direction index.
MATCHES = {
    'match000': (3, 0),  # 10-Yard Fight
    'match001': (2, 1),  # Soccer
    'match006': (3, 0),  # Arch Rivals
    'match008': (3, 2),  # All-Pro Basketball
    'match009': (3, 3),  # Goal!
    'match010': (3, 4),  # KlashBall
    'match012': (6, 0),  # Wayne Gretzky Hockey
    'match015': (3, 3),  # Tecmo NBA Basketball
    'match017': (3, 5),  # Tecmo Super Bowl
    'match018': (3, 0),  # Ultimate Basketball
    'match019': (4, 1),  # Cyberball
    'match020': (3, 2),  # NFL
    'match021': (6, 3),  # NES Play Action Football
    'match025': (3, 1),  # R.B.I. Baseball
    'match032': (7, 2),  # WCW World Championship Wrestling
    'match132': (3, 0),  # Magic Johnson's Fast Break
    'match133': (5, 1),  # Hoops
    'match134': (7, 2),  # Bad News Baseball
    'match135': (5, 1),  # Pro Sport Hockey
    'match136': (9, 0),  # George Foreman's KO Boxing
    'match137': (3, 0),  # John Elway's Quarterback
    'match138': (5, 1),  # Roundball
    'match139': (3, 0),  # Magic Darts
    'match140': (7, 2),  # Super Spike V'Ball on the two-game cartridge
    'match141': (4, 4),  # Tag Team Wrestling
    'match142': (3, 0),  # Ultimate League Soccer
}


# Start taps, throttle button, and whether to tap Start between shifts.
RACES = {
    'match143': (3, 1, False),  # Monster Truck Rally
    'match145': (9, 2, True),   # Galaxy 5000
    'match146': (7, 1, True),   # Ferrari Grand Prix Challenge
}


def racing_stream(name, frames):
    starts, gas, tap = RACES[name]
    intro = bytes(300) + (bytes([8])*3 + bytes(117))*starts
    intro += (bytes([1])*4 + bytes(44))*18
    loop = bytearray()
    for direction in (0, 64, 128, 0, 128, 64):
        loop.extend(bytes([gas])*180 + bytes([gas|16])*12 + bytes([gas])*100)
        loop.extend(bytes([gas|direction])*32 + bytes([3])*8 + bytes([gas])*80 + bytes(8))
        if tap:
            loop.extend(bytes([8])*2 + bytes(178))
    stream = bytearray(3*frames)
    stream[1::3] = (intro + loop*(frames//len(loop)+1))[:frames]
    return bytes(stream)


# Delay, repeat period, A hold time and D-pad mask in solo 301.
DARTS = (
    (30, 48, 24, 0), (20, 56, 41, 0), (58, 41, 38, 0), (38, 34, 27, 64),
    (30, 45, 6, 0), (5, 51, 22, 0), (21, 39, 29, 0), (53, 67, 17, 64),
    (46, 42, 5, 0), (6, 67, 52, 0),
)


def bowling_stream():
    """Play a single 300 game of Championship Bowling from power-on."""
    buttons = bytearray(583)
    buttons[31] = buttons[151] = 8
    for frame in (252, 269, 286, 303, 321):
        buttons[frame] = 1
    # Each throw gets 1,100 frames including the pinsetter animation.
    # Wait, left hold, release, then the intervals between three A presses.
    throws = (
        (0, 45, 2, 23, 33), (4, 34, 2, 19, 32), (11, 38, 2, 23, 32),
        (0, 36, 2, 23, 33), (9, 30, 2, 19, 32), (0, 36, 2, 23, 33),
        (0, 36, 2, 23, 33), (9, 51, 2, 28, 33), (10, 54, 2, 23, 32),
        (4, 56, 2, 28, 33), (5, 54, 1, 19, 34), (4, 52, 2, 19, 33),
    )
    for wait, left, release, aim, power in throws:
        roll = bytearray(1100)
        roll[wait:wait+left] = bytes([64])*left
        first = wait + left + release
        roll[first] = 1
        roll[first+aim:first+aim+2] = bytes([1, 1])
        roll[first+aim+power] = 1
        buttons.extend(roll)
    stream = bytearray(3*len(buttons))
    stream[1::3] = buttons
    return bytes(stream)


def foreman_stream():
    """Win the three-round opening bout against Luciano from power-on."""
    buttons = bytearray(300)
    buttons.extend((bytes([8])*3 + bytes(117))*9)
    # Each character selects 120 frames of controller input. Digits give
    # the interval between alternating A and B punches. L and D combine
    # punches with left and down. G holds down without punching.
    patterns = {}
    for key, direction, interval in (
        ('2', 0, 2), ('3', 0, 3), ('4', 0, 4), ('5', 0, 5),
        ('7', 0, 7), ('L', 64, 3), ('D', 32, 4),
    ):
        cycle = b''.join(bytes([direction | punch])*2 + bytes([direction])*(interval-2)
                         for punch in (1, 2))
        patterns[key] = (cycle*(120//len(cycle)+1))[:120]
    patterns['G'] = bytes([32])*120
    # Start advances the round summaries and toggles a pause in round 3.
    segments = (
        '43L333LD2L43733L3D3L52L33L33L33GG33333',
        '333L333L3333DL52444LLL3D3DD33L33GGG33333',
        '333L333L33LL33333', '33333', '333333LL373L4333333',
    )
    for index, segment in enumerate(segments):
        if index:
            buttons.extend(bytes(89))
        buttons.extend(b''.join(patterns[key] for key in segment))
        buttons.append(8)
    # Stop on the last Start press. The neutral tail reveals the decision.
    stream = bytearray(3*len(buttons))
    stream[1::3] = buttons
    return bytes(stream)


def match_stream(name, frames):
    if name == 'match148':
        data = foreman_stream()
        if len(data) != 3*frames:
            raise ValueError('expected a full Foreman opening bout')
        return data
    if name == 'match147':
        data = bowling_stream()
        if len(data) != 3*frames:
            raise ValueError('expected a full Championship Bowling game')
        return data
    if name in WHEEL:
        data = wheel(name)
        if len(data) != 3*frames:
            raise ValueError('expected a full Wheel of Fortune match')
        return data
    if name in RACES and 1 <= frames <= 1_000_000:
        return racing_stream(name, frames)
    if name not in MATCHES or not 1 <= frames <= 1_000_000:
        raise ValueError('unknown match or invalid frame count')
    starts, phase = MATCHES[name]
    # Hold and release Start, then confirm default options with A.
    intro = bytes(300) + (bytes([8])*3 + bytes(117))*starts
    intro += (bytes([1])*4 + bytes(44))*35
    if name == 'match139':
        # The bot tried five different cadences per 600-frame window.
        # Keep just the selected controller timings for deterministic replay.
        buttons = bytearray(intro[:1020])
        for wait, period, hold, direction in DARTS:
            pattern = bytes([direction|1])*hold + bytes([direction])*(period-hold)
            buttons.extend((bytes(wait) + pattern*(600//period+1))[:600])
        stream = bytearray(3*frames)
        stream[1::3] = buttons[:frames].ljust(frames, b'\0')
        return bytes(stream)
    if name == 'match136':
        # Alternate punches every four frames. Advance past the punch
        # statistics once and let the referee announce the decision.
        punches = bytes([2, 2, 0, 0, 1, 1, 0, 0])
        opening = intro[:1380] + (punches*503)[:4020] + bytes([8])
        stream = bytearray(3*frames)
        stream[1::3] = opening[:frames].ljust(frames, b'\0')
        return bytes(stream)
    # Cycle the stick, attack, release, and attempt an upward action.
    directions = (128, 144, 160, 0, 64, 128)
    loop = bytearray()
    for direction in directions[phase:] + directions[:phase]:
        for n, pad in ((8, direction|1), (12, direction), (6, direction|2),
                       (10, 0), (12, 17), (12, 0)):
            loop.extend(bytes([pad])*n)
    # Preserve the opening menu and first play when trying a different
    # cadence. In particular, rapid changes can prevent the football snap.
    cycle = None
    if name in ('match017', 'match132', 'match137', 'match142'):
        cycle = bytes([129])*6 + bytes([128])*42 + bytes(312)
    elif name in ('match019', 'match134', 'match140'):
        cycle = bytes([65])*6 + bytes([64])*42 + bytes(17) + bytes([2])*6 + bytes(169)
    elif name in ('match133', 'match135', 'match138', 'match141'):
        cycle = loop
    split = min(3600, frames) if cycle else frames
    stream = bytearray(3*frames)
    stream[1:3*split:3] = (intro + loop*(split//len(loop)+1))[:split]
    if split < frames:
        count = frames - split
        stream[3*split+1::3] = (cycle*(count//len(cycle)+1))[:count]
    return bytes(stream)


def finish_tecmo_bowl(prefix):
    """Continue submission 524 after the third-quarter play selection."""
    if len(prefix) != 72769*3:
        raise ValueError('unexpected Tecmo Bowl prefix')
    tail = bytearray((93600-72769)*3)
    for t in range(len(tail)//3):
        # Release the stick between plays and allow the CPU time to snap.
        tail[3*t+1] = (80 if t%240 < 80 else 0) | (1 if t%97 < 7 else 0)
    return prefix + tail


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


TEAM_COURSES = {'track004': 0, 'track005': 1, 'track006': 2, 'track007': 3}


def super_team(course):
    """Super Team Games against Ollie, starting at power-on."""
    if course not in range(4):
        raise ValueError('invalid Super Team Games course')

    def hold(n, mat=0, pad=0):
        return bytes([0, pad, mat & 255, mat >> 8])*n

    # Select the course, accept Ollie, then stand on sensors 5 and 6.
    menu = [0, 8, 0, 8, 0] + [4]*course + [8, 0, 1, 0, 8, 0, 1, 0]
    start = b''.join(hold(5, pad=b)+hold(155) for b in menu) + hold(250, 48)
    # Run, jump, walk sideways on the outer pads and pump up the bubble.
    stride = (hold(3, 16)+hold(3, 32))*10 + hold(30)
    crab = (hold(3, 9)+hold(3, 6))*550
    pump = hold(3, 1)+hold(3, 2)
    if course == 0:
        approach = (start+stride*72)[:8800*4]
        wall = (stride*38)[:3400*4]
        return approach + crab + wall + pump*233 + stride*94 + hold(3000)
    if course == 1:
        return start + stride*180 + hold(4200)
    if course == 2:
        return start + stride*33 + crab + stride*28 + pump*240 + stride*84 + hold(4200)
    # Skateboard Race. We tested 16 possible sequences every 100 frames
    # and chose the one that advanced furthest over the next 200 frames.
    # The low two bits specify which 20-frame step to replace with a jump.
    choices = (
        0, 0, 0, 0, 0, 2, 2, 0, 0, 0, 0, 0, 2, 2, 0, 10,
        10, 7, 4, 0, 2, 10, 0, 3, 2, 2, 2, 2, 2, 8, 8, 0,
        0, 10, 10, 7, 2, 0, 0, 0, 0, 0, 2, 2, 0, 0, 0, 2,
        2, 9, 0, 0, 0, 9, 0, 0, 0, 0, 8, 0, 0, 0,
    )
    lanes = [(272,), (544,), (272, 288, 544, 528), (272, 528, 544, 288)]
    stream = bytearray(start)
    for choice in choices:
        sensors = lanes[choice//4]
        slide = b''.join(hold(20//len(sensors), mask) for mask in sensors)
        for step in (3, 2, None, None, 1):
            stream.extend(hold(20) if choice % 4 == step else slide)
    return bytes(stream) + hold(7500)


# Family, Junior and Vanna White editions, respectively. The first two
# use the END key to submit, the third uses Start and wraps the alphabet.
WHEEL = {
    'match100': ('MARTIN LUTHER', 'FUNGO BAT', 'ANDRE AGASSI', 'THE LOVE OF MY LIFE'),
    'match101': ('BACK TO THE FUTURE', 'FIREHOUSE', 'MISSISSIPPI RIVER', 'SCRAMBLED EGGS'),
    'match102': ('PERSIMMON TREE', 'HOT DOG STAND BY ME', 'ANDY HARDY', 'NELLIE BLY'),
}


def wheel(name):
    """Re-enter the solutions with ordinary pad presses from cold boot."""
    a, start, left, right = 1, 8, 64, 128
    pads = bytearray()
    white = name == 'match102'

    def tap(button, frames, times=1):
        pads.extend((bytes([button, button])+bytes(frames-2))*times)

    def enter(phrase, shown=''):
        gap = 5 if white else 10
        cursor = 0
        for letter in phrase:
            if letter == ' ' or letter in shown:
                continue
            target = ord(letter)-65
            delta = target-cursor
            if white:
                delta %= 26
                if delta > 13:
                    delta -= 26
            tap(right if delta > 0 else left, gap, abs(delta))
            tap(a, gap)
            cursor = target
        if not white:
            tap(right, gap, 26-cursor)
            pads.extend(bytes(40))
            tap(right, 40, 2)
            tap(a, 10)

    puzzles = WHEEL[name]
    if white:
        pads.extend(bytes(1000))
        tap(start, 180, 3)
        tap(right, 30)
        tap(a, 180)
        tap(a, 30)
        tap(start, 240)
        tap(a, 780)
        for phrase, duration in zip(puzzles, (2050, 2250, 2250, 2100)):
            tap(right, 30, 2)
            tap(a, 100)
            enter(phrase)
            tap(start, duration)
        # Select W and add D, F, G and I to the default bonus letters.
        tap(a, 260)
        tap(start, 1650)
        tap(right, 10, 2)
        tap(a, 60, 3)
        tap(right, 20)
        tap(a, 1100)
        tap(right, 10, 7)  # O is the only missing letter.
        tap(a, 30)
        tap(start, 1450)
    else:
        pads.extend(bytes(1200))
        tap(start, 80, 2)
        tap(right, 20)
        tap(a, 90)
        tap(a, 20)
        tap(left, 20)
        tap(a, 540)
        for phrase, delay in zip(puzzles[:2], (1680, 2050)):
            tap(left, 20)
            tap(a, 90)
            enter(phrase)
            pads.extend(bytes(delay))
        tap(right, 10, 18)
        tap(a, 750)
        tap(a, 100)
        enter(puzzles[2], 'S')
        pads.extend(bytes(1650))
        tap(right, 20)
        tap(a, 400)
        # Choose B, C, D, F, G and E before solving the bonus round.
        for steps in (1, 1, 1, 2, 1):
            tap(right, 20 if steps == 2 else 10, steps)
            tap(a, 20)
        pads.extend(bytes(80))
        tap(left, 20, 2)
        tap(a, 790)
        tap(left, 10, 4)
        enter(puzzles[3], 'BCDFGE')
        pads.extend(bytes(1500))
    stream = bytearray(3*len(pads))
    stream[1::3] = pads
    return bytes(stream)

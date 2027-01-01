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

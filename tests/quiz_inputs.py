"""Play solo Jeopardy from power-on, reading each response from local game RAM."""
import re
from protocol import Bloodnes

# Address of the response field and number of frames in the recorded match.
QUIZZES = {
    'match110': (0x506, 121985),  # Junior
    'match111': (0x534, 127655),  # 25th Anniversary
    'match112': (0x4a4, 123345),  # Original
}
A, START, UP, DOWN, LEFT, RIGHT = 1, 8, 16, 32, 64, 128


def response(field):
    match = re.match(rb"([A-Za-z !'+.&0-9?,-]+)[~\r]", field)
    if not match:
        raise ValueError('missing or invalid response')
    return match[1]


def keyboard(raw):
    text = re.sub('[^A-Z0-9&]', '', raw.decode('ascii').upper())
    if not text:
        raise ValueError('empty response')
    x, y = 0, 1
    for char in text + '!':  # END is in the bottom right corner
        row, col = divmod('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ&  !'.index(char), 10)
        yield from [DOWN if row > y else UP] * abs(row-y)
        yield from [RIGHT if col > x else LEFT] * abs(col-x)
        yield A
        x, y = col, row


def quiz_stream(name, rom, env):
    offset, frames = QUIZZES[name]
    data = bytearray()
    with Bloodnes(rom, env=env) as nes:
        def play(*steps):
            moves = []
            for button, duration in steps:
                if button:
                    moves.append([2, button, 0])
                    duration -= 2
                moves.append([duration, 0, 0])
            for n, mask, _ in moves:
                data.extend(bytes([0, mask, 0])*n)
            for start in range(0, len(moves), 180):
                nes.request('run', moves=moves[start:start+180])

        def field():
            return response(nes.ram()[offset:offset+90])

        def enter(raw):
            play(*[(button, 10) for button in keyboard(raw)])

        play((0, 1000), (START, 180), (A, 90), (A, 90), (RIGHT, 30), (A, 90),
             (A, 30), (LEFT, 30), (DOWN, 30), (A, 180), (A, 300), (0, 600))
        select = [(A, 100), (A, 300), (RIGHT, 300)]
        doubles = 0
        previous = None
        for clue in range(60):
            play(*select)
            if clue == 30:
                play((0, 800), *select)  # Double Jeopardy transition
            raw = field()
            if raw == previous:
                # A Daily Double keeps the previous field until we wager.
                play((A, 25), (LEFT, 20), (A, 30), *[(RIGHT, 20)]*5, (DOWN, 20), (A, 400))
                doubles += 1
                raw = field()
                if raw == previous:
                    raise ValueError('no new clue after wager')
            enter(raw)
            play((0, 700))
            previous = raw
        if doubles != 3:
            raise ValueError('unexpected Daily Double count')
        play(*select)
        play((START, 250), (RIGHT, 20), (A, 20), (LEFT, 20), *[(A, 20)]*4,
             *[(RIGHT, 20)]*5, (DOWN, 20), (A, 150), (0, 300))
        enter(field())
        play((0, 260), (START, 240), (0, 600))
    if len(data) != frames*3:
        raise ValueError('unexpected Jeopardy match length')
    return bytes(data)

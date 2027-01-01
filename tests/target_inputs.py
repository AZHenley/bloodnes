"""Record Zapper games from OAM and replay the resulting inputs from power-on."""
from record_duck import Bloodnes, aim, append_inputs


def balloon(sprites):
    # Top-right tile of a balloon. Favor the one closest to the curtain.
    targets = [s for s in sprites if s['tile'] == 3 and 12 < s['y'] < 137 and 20 < s['x'] < 236]
    if targets:
        top = min(targets, key=lambda s: s['y'])
        return top['x'], top['y']+4


def gangster(sprites):
    # Each gang member has a distinct center tile in the top row.
    for sprite in sprites:
        if sprite['y'] == 80 and sprite['tile'] in (1, 24, 49):
            return sprite['x']+4, 112


def pinwheel(sprites):
    tiles = [s for s in sprites if s['tile'] in (228, 229)]
    if len(tiles) >= 4 and tiles[0]['x'] < 248 and tiles[0]['y'] < 232:
        return tiles[0]['x']+8, tiles[0]['y']+8


def bottle(sprites):
    for sprite in sprites:
        if sprite['tile'] == 8 and sprite['x'] < 246:
            return sprite['x']+4, sprite['y']+15


# Intro, target locator, idle interval, frames to hold aim after release, end.
GALLERIES = {
    'match120': ([aim(380), aim(4, 60, 110, True, 'Start'), aim(96),
                  aim(2, 60, 110, True, 'Start'), aim(120, 128, 120)],
                 balloon, 12, 12, 250645),
    'match121': ([aim(15), aim(5, 128, 120, True, 'Start')],
                 gangster, 5, 22, 389536),
    'match123': ([aim(380)] + [aim(4, 120, 120, p1='Start'), aim(116)]*2
                 + [aim(4, 120, 120, p1='A'), aim(126)]*6
                 + [aim(4, 108, 120, True), aim(120, 108, 120)]*2,
                 pinwheel, 6, 12, 39320),
}


def gallery_stream(name, rom, env):
    intro, locate, interval, release, stop = GALLERIES[name]
    data = bytearray()
    with Bloodnes(rom, env=env) as nes:
        def advance(steps):
            append_inputs(data, steps)
            return nes.run(steps)['frame']

        frame = advance(intro)

        def stage(end, target, wait, hold, pad=''):
            nonlocal frame
            while frame < end:
                point = target(nes.sprites())
                if point:
                    frame = advance([aim(5, *point, True, pad), aim(hold, *point, False, pad)])
                else:
                    frame = advance([aim(wait, 128, 120, False, pad)])
            if frame != end:
                raise ValueError('unexpected frame count for target practice')

        if name == 'match123':
            # Shooting Range. Scroll with the first pad and aim with the second.
            confirm = [aim(5, 128, 100, True, 'A'), aim(105, 128, 100)]
            stage(8006, locate, interval, release)
            frame = advance(confirm*10)
            stage(18502, pinwheel, 3, 6, 'Right')
            frame = advance([aim(954, 128, 120)] + confirm*10)
            stage(27204, bottle, 6, 15)
            frame = advance(confirm*11)
            stage(39100, pinwheel, 3, 8, 'Right')
            advance(confirm*2)
        else:
            stage(stop, locate, interval, release)
    return bytes(data)

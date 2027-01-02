"""Persistent Bloodnes process for scripts, agents and evaluation."""
import base64
import json
from pathlib import Path
import subprocess

EXE = Path(__file__).resolve().parents[1] / 'bin' / 'bloodnes'
BUTTONS = dict(A=1, B=2, SELECT=4, START=8, UP=16, DOWN=32, LEFT=64, RIGHT=128)


def mask(text):
    value = 0
    if text:
        for label in text.upper().split('+'):
            if label not in BUTTONS:
                raise ValueError(f'Unknown button {label}')
            value |= BUTTONS[label]
    return value


def moves(steps):
    if not isinstance(steps, list):
        raise ValueError('Expected a list of steps')
    report = []
    for step in steps:
        if not isinstance(step, dict) or set(step) - {'frames','p1','p2','p3','p4','zapper','mat','paddle','unplugged'}:
            raise ValueError('Expected frames, pad inputs and optional port-two device')
        row = [step['frames'],mask(step.get('p1','')),mask(step.get('p2',''))]
        gun = step.get('zapper')
        mat = step.get('mat')
        paddle = step.get('paddle')
        unplugged = step.get('unplugged', False)
        if type(unplugged) is not bool:
            raise ValueError('unplugged must be a boolean')
        if unplugged:
            if row[2] or any(step.get(k) is not None for k in ('p3','p4','zapper','mat','paddle')):
                raise ValueError('Port two cannot be both unplugged and occupied')
            row[2] = 'unplugged'
        elif step.get('p3') is not None or step.get('p4') is not None:
            if mat is not None or gun is not None or paddle is not None:
                raise ValueError('Four Score occupies both controller ports')
            row.extend([mask(step.get('p3')),mask(step.get('p4'))])
        elif paddle is not None:
            if mat is not None or gun is not None or row[2]:
                raise ValueError('Use only one device on port two')
            if not isinstance(paddle,dict) or set(paddle)-{'position','fire'}:
                raise ValueError('Paddle takes position and optional fire')
            position=paddle.get('position')
            fire=paddle.get('fire',False)
            if type(position) is not int or not 0<=position<=160 or type(fire) is not bool:
                raise ValueError('Expected position from 0 to 160 and a boolean fire button')
            row[2:]=['paddle',position,int(fire)]
        elif mat is not None:
            if gun is not None or row[2] or not isinstance(mat, list):
                raise ValueError('Use only one device on port two')
            if len(mat)>12 or any(type(x) is not int or not 1<=x<=12 for x in mat):
                raise ValueError('Expected sensor numbers from 1 to 12')
            row.append(sum(1 << (x-1) for x in set(mat)))
        if gun is not None:
            if not isinstance(gun, dict) or set(gun) - {'x','y','trigger'}:
                raise ValueError('Zapper takes x, y and optional trigger')
            trigger = gun.get('trigger', False)
            if type(trigger) is not bool or row[2] or 'x' not in gun or 'y' not in gun:
                raise ValueError('Specify x, y and a boolean trigger with no player-two buttons')
            row.extend([gun['x'], gun['y'], int(trigger)])
        report.append(row)
    return report


class Bloodnes:
    """Owns one isolated emulator. Use as a context manager."""

    def __init__(self, rom, *, executable=EXE, env=None):
        self.proc = subprocess.Popen([executable,'serve',rom], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True, env=env)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass  # It already exited. Collect its exit code below.
        try:
            code = self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
            raise
        finally:
            self.proc.stdout.close()
        if code and not exc[0]:
            raise RuntimeError(f'Bloodnes exited with code {code}')

    def request(self, op, **args):
        message = json.dumps(dict(op=op,**args),allow_nan=False)+'\n'
        try:
            self.proc.stdin.write(message)
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
        except BrokenPipeError:
            line = ''
        if not line:
            raise RuntimeError('No reply from Bloodnes')
        result = json.loads(line)
        if isinstance(result,dict) and 'error' in result:
            raise ValueError(result['error'])
        return result

    def run(self, steps, **params):
        return self.request('run',moves=moves(steps),**params)

    def sample(self, steps, watch, **params):
        """Advance like run(). Return the final report and frame-major watch bytes."""
        response = self.request('sample',moves=moves(steps),watch=watch,**params)
        return response['end'],base64.b64decode(response['samples'],validate=True)

    def predict(self, paths, **params):
        return self.request('predict',paths=[moves(path) for path in paths],**params)

    def pcm(self, frames=1):
        """Preview 1–30 frames of signed 48 kHz mono samples with inputs held."""
        return self.request('pcm',frames=frames)

    def export_state(self):
        """Return a portable binary snapshot. No cartridge image is included."""
        return base64.b64decode(self.request('export'), validate=True)

    def import_state(self, data):
        """Restore a cartridge snapshot with its saved CPU model unless explicitly pinned."""
        return self.request('import', state=base64.b64encode(data).decode('ascii'))

    def image(self, *, display=False):
        """PNG of the raw raster, or the displayed picture with PAL blanking."""
        return base64.b64decode(self.request('display' if display else 'image'),validate=True)

    def ram(self):
        return bytes(self.request('read',address=0,size=2048))

    def sprites(self):
        data = self.request('oam')
        return [dict(slot=i//4,x=data[i+3],y=data[i]+1,tile=data[i+1],attributes=data[i+2])
                for i in range(0,256,4) if data[i]<239]

"""Record a fresh two-pad session or turn an existing input movie into MP4."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

PLAYER = Path(__file__).resolve().parents[1] / 'bin' / 'bloodnes'
# FFmpeg turns RGB into BT.601 by default. Chrome, Firefox, mpv and VLC read an
# unlabeled picture this tall as BT.709, and ffplay reads it as BT.601. Convert
# to BT.709 and label the stream so that no player has to guess.
PICTURE = ('scale=768:720:flags=neighbor:out_color_matrix=bt709,'
           'setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709')


def exact(stream, n):
    data = stream.read(n)
    if len(data) != n:
        raise RuntimeError("Truncated frame from Bloodnes")
    return data


def encode(player, rom, inputs, folder, ffmpeg):
    # A single emulation pass produces video and PCM. Stage compressed
    # video and raw audio on disk so long runs don't store raw frame buffers.
    frames, odd = divmod(inputs.stat().st_size, 2)
    if not frames or odd or frames > 10_000_000:
        raise ValueError("Expected 1 to 10,000,000 pairs of pad bytes")
    region = json.loads(subprocess.check_output([player, 'info', rom]))['region']
    rate = '50.00698' if region == 'pal' else '60.09881'
    video, audio, clip = folder/'picture.mp4', folder/'sound.pcm', folder/'clip.mp4'
    command = [ffmpeg, '-nostdin', '-loglevel', 'error', '-f', 'rawvideo',
               '-pixel_format', 'bgr0', '-video_size', '256x240', '-framerate', rate,
               '-i', 'pipe:0', '-vf', PICTURE, '-c:v', 'libx264',
               '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', video]
    with audio.open('xb') as sound, subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        with subprocess.Popen([player, 'frames', rom, inputs], stdout=subprocess.PIPE) as source:
            for _ in range(frames):
                samples = int.from_bytes(exact(source.stdout, 4), 'little')
                if not 1 <= samples <= 1024:
                    raise ValueError("Invalid sample count")
                encoder.stdin.write(exact(source.stdout, 256*240*4))
                sound.write(exact(source.stdout, samples*2))
            if source.stdout.read(1) or source.wait():
                raise RuntimeError("Unexpected encoder input")
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    subprocess.run([ffmpeg, '-nostdin', '-loglevel', 'error', '-i', video,
                    '-f', 's16le', '-ar', '48000', '-ac', '1', '-i', audio,
                    '-c:v', 'copy', '-c:a', 'aac', '-movflags', '+faststart', clip], check=True)
    return clip


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--inputs', type=Path, help='export an existing two-pad recording')
    parser.add_argument('--player', type=Path, default=PLAYER)
    parser.add_argument('--ffmpeg', default=shutil.which('ffmpeg'))
    args = parser.parse_args()
    if not args.ffmpeg:
        parser.error('install FFmpeg with brew install ffmpeg')
    if args.output.suffix.lower() != '.mp4' or os.path.lexists(args.output):
        parser.error('choose a new .mp4 filename')
    # A missing or read-only folder must not cost a session or a long encode.
    try:
        args.output.open('xb').close()
        args.output.unlink()
    except OSError as error:
        parser.error(f'choose a new .mp4 filename: {error}')
    # Keep the tiny input movie beside the destination until the MP4 is
    # complete. A missing codec, interrupted export or full disk is retryable.
    inputs = args.inputs
    if not inputs:
        inputs = Path(str(args.output) + '.bin')
        if os.path.lexists(inputs):
            parser.error(f'{inputs} exists. Pick a new filename or export it with --inputs')
        subprocess.run([args.player, 'record', args.rom, inputs], check=True)
        recorded = inputs.stat()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        encoded = encode(args.player, args.rom, inputs, folder, args.ffmpeg)
        with encoded.open('rb') as src, args.output.open('xb') as dst:
            try:
                shutil.copyfileobj(src, dst)
                dst.flush()
            except BaseException:
                # A cut file still plays and would block the next attempt.
                args.output.unlink()
                raise
    if not args.inputs and inputs.exists():
        current = inputs.stat()
        if os.path.samestat(recorded, current) and recorded.st_mtime_ns == current.st_mtime_ns:
            inputs.unlink()


if __name__ == '__main__':
    main()

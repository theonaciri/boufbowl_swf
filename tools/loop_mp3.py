"""Encode a music loop as an MP3 that repeats without a gap in Flash, AIR and Ruffle.

An ordinary MP3 carries encoder delay, padding and an information frame: the players that ignore
them add 50 to 90 ms of silence at each turn. Here the loop is encoded three times in a row and
only the whole frames of the middle turn are kept, without bit reservoir, so the last frame runs
straight into the first. The length is rounded to whole frames (at most 13 ms, under one cent).

    python3 -m tools.loop_mp3 loop.wav assets/sounds/music/name.mp3
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

RATE, FRAME, DELAY = 44100, 1152, 1105  # samples; DELAY = encoder (576) + decoder (529)
BITRATES = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]


def frames(data):
    """Split an MPEG-1 layer III stream at 44.1 kHz into its frames."""
    found, at = [], 0
    while at + 4 <= len(data):
        head = int.from_bytes(data[at:at + 4], 'big')
        if head >> 21 != 0x7FF or (head >> 17) & 15 != 0b1101 or (head >> 10) & 3 != 0:
            raise ValueError(f'not an MPEG-1 layer III frame at byte {at}')
        size = 144 * BITRATES[(head >> 12) & 15] * 1000 // RATE + ((head >> 9) & 1)
        found.append(data[at:at + size])
        at += size
    return found


def encode(source, target):
    import numpy as np
    import soundfile
    from scipy.signal import resample
    audio, rate = soundfile.read(source, always_2d=True)
    middle = audio.mean(axis=1, keepdims=True)
    if np.std(audio - middle) < .02 * np.std(middle):  # a mono capture stored as stereo
        audio = middle
    count = round(len(audio) * RATE / rate / FRAME)
    # An FFT resampling treats the signal as periodic, which is exactly what a loop is.
    loop = resample(audio, count * FRAME, axis=0) if len(audio) != count * FRAME or rate != RATE else audio
    turns = np.tile(np.roll(loop, -DELAY, axis=0), (3, 1))
    with tempfile.TemporaryDirectory() as folder:
        wav, mp3 = Path(folder) / 'turns.wav', Path(folder) / 'turns.mp3'
        soundfile.write(wav, turns, RATE, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-c:a', 'libmp3lame', '-b:a', '192k' if loop.shape[1] == 2 else '112k',
                        '-reservoir', '0', '-write_xing', '0', '-id3v2_version', '0', '-map_metadata', '-1', '-bitexact', mp3], check=True)
        Path(target).write_bytes(b''.join(frames(mp3.read_bytes())[count:2 * count]))
    return loop


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('source')
    parser.add_argument('target')
    args = parser.parse_args()
    loop = encode(args.source, args.target)
    print(f'{args.target}: {len(loop) / RATE:.3f} s, {loop.shape[1]} channel(s), {Path(args.target).stat().st_size} bytes')


if __name__ == '__main__':
    main()

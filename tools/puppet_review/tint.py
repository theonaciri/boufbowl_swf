"""Link the tones of a head to the colours chosen by the player.

The engine multiplies grey 128 by the hair, eye or skin colour. A tone is
stored relative to the main tone of its channel, so the default palette gives
back the colours of the reference. The eyes of the legends stay fixed.
"""

import numpy as np

from .trace import lab

HAIR, EYES, SKIN, SHIRT, SHORTS = range(1, 6)

# Main tone first, then the other tones of the same material.
TONES = {
    62: {HAIR: "fd7202 bc3703", SKIN: "fabea3 cd7f51"},
    72: {HAIR: "fcfcee c8b897", SKIN: "606e79"},
    71: {HAIR: "213d49", SKIN: "60859b"},
    102: {HAIR: "ffffff cdcccc", SKIN: "f9bda1"},
    101: {HAIR: "ffffff cdcccc d1cfcd", SKIN: "f2d6b8 f7ddc1"},
    112: {HAIR: "b9cb0c 747e0c b1c11b 616c09", EYES: "5e0607", SKIN: "9a6034 6d3d17"},
    111: {HAIR: "b8cb10 747e07 5f6706 606503", SKIN: "bf7747"},
    82: {HAIR: "584e29 242212"},
    81: {HAIR: "584e29 242212 262212 4b4628"},
    31: {HAIR: "4f4131 2f251c", SKIN: "bf7747 935428 804c27"},
    22: {HAIR: "bc986c fdd095 846030 fcdd9d e6b678", EYES: "d48a56", SKIN: "734d31 503220 624732"},
    21: {EYES: "d88649", SKIN: "734d31 4f3221 654733 362314"},
    122: {HAIR: "fffff1 a09c83 85826c 8a8779", EYES: "6497a3", SKIN: "e6d8af"},
    121: {HAIR: "8daea5 536563"},
    52: {HAIR: "76f0dc 43baa6 7cd7c3", SKIN: "f3deac"},
    51: {HAIR: "85b0a4 417b80 406966 67877f", EYES: "5edcc9", SKIN: "f9edd1"},
    132: {HAIR: "a1abc4 606676", SKIN: "e0e2d9 959287 777671 c6cac5 a9a99d"},
    131: {HAIR: "a1abc4 606676", SKIN: "e0e2d9 959287 777671 c6cac5 a9a99d"},
    41: {HAIR: "fdfed6 d5d3a4 aaa798", SKIN: "f3aa63 dda266 b28d61"},
    501: {HAIR: "f7da9c cdae75", SKIN: "93713e 6b4f29"},
    505: {HAIR: "ff9b00 d66a00", SKIN: "f5c678 c08a43"},
    506: {HAIR: "b9c455 6c7a2b 9aa83c", SKIN: "9a6034 6d3d17"},
    509: {HAIR: "fdfcdc e0dab2 b8b48c", SKIN: "f3aa63 c37a3c"},
    511: {HAIR: "fff9e3 dcd2b4", SKIN: "60859b 46687c"},
    516: {HAIR: "f7f8fd cfd2dc f3f3f0 a9a89d"},
    92: {HAIR: "352e21 231d12 2f291d 1c170e", SKIN: "d4a77a"},
    91: {HAIR: "352e21 231d12 2f291d 1c170e", SKIN: "c99957"},
    141: {HAIR: "e72739 b71b2d", SKIN: "b7ab8d 93876f"},
}  # fmt: skip


def rgb(color):
    return np.array([int(color[i : i + 2], 16) for i in (0, 2, 4)], float)


def code(value):
    return "".join(f"{int(np.clip(round(v), 0, 255)):02x}" for v in value)


class Tint:
    """Give the channel and the stored grey of a colour of one character."""

    def __init__(self, id):
        self.main = {}
        self.known = []
        for channel, tones in TONES.get(id, {}).items():
            tones = tones.split()
            self.main[channel] = rgb(tones[0])
            for tone in tones:
                self.known.append((lab(np.uint8([[rgb(tone)]]))[0, 0], channel))
        self.seen = {}

    def __call__(self, color):
        if color not in self.seen:
            self.seen[color] = self.find(color)
        return self.seen[color]

    def find(self, color):
        if not self.known:
            return 0, color
        tone = lab(np.uint8([[rgb(color)]]))[0, 0]
        far, channel = min((np.linalg.norm(tone - t), c) for t, c in self.known)
        if far > 5.5:
            return 0, color
        main = np.maximum(self.main[channel], 6)
        return channel, code(rgb(color) * 128 / main)

    def palette(self):
        names = {HAIR: "hair", EYES: "eyes", SKIN: "skin"}
        return {names[c]: code(v) for c, v in self.main.items()}

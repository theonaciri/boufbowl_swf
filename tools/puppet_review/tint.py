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
    91: {HAIR: "352e21 1e1810 0b0906", SKIN: "c99957 926639 b67850"},
    # The mask of a Zobal has the colour chosen for his eyes, white by default.
    141: {HAIR: "94061c 4a030e", EYES: "ffffff e5e0d2 a4977c", SKIN: "b69674"},
    151: {HAIR: "94061c 4a030e", EYES: "ffffff e5e0d2 a4977c", SKIN: "b69674"},
    142: {HAIR: "e6263a b01c2c", EYES: "ffffff e5e0d2 a4977c", SKIN: "b6aa8e 7c745f", SHIRT: "3578cf 23508a"},
    152: {HAIR: "e6263a b01c2c", EYES: "ffffff e5e0d2 a4977c", SKIN: "b6aa8e 7c745f", SHIRT: "3578cf 23508a"},
    161: {HAIR: "94061c 4a030e", EYES: "ffffff e5e0d2 a4977c", SKIN: "b69674 7a6047"},
    162: {HAIR: "e6263a b01c2c", EYES: "ffffff e5e0d2 a4977c", SKIN: "b6aa8e 7c745f", SHIRT: "3578cf 23508a"},
    503: {HAIR: "2b3535 1c2424", EYES: "a60e0e 7a0a0a", SKIN: "ca9656 9a7040", SHIRT: "3578cf 3e92f6 2a62a6 23508a"},
    507: {HAIR: "62563a 4a3e2e 382e20 8d7d5b", EYES: "b4552a", SKIN: "8b5a30 5f3c1e 6b4223", SHIRT: "3578cf 23508a"},
    508: {HAIR: "f2df86 c4b36b", EYES: "6fa31e", SKIN: "fcc987 c9975c"},
    510: {HAIR: "fe8f69 c8684a", EYES: "3d2008", SKIN: "d99a50 a87038", SHIRT: "3578cf 23508a"},
    # The palette of Brumen has a grey for his eyes. His wings are darker.
    512: {HAIR: "9e5602 6a3a04", EYES: "65655c 262222", SKIN: "dedeca a9a998"},
    513: {HAIR: "4fa1a2 3a7a7b 28575a", EYES: "e8c98a b8975a", SKIN: "fef2ee cebeba"},
    515: {HAIR: "a80503 780403", EYES: "74c7dc", SKIN: "cfa007", SHIRT: "3578cf 23508a"},
    518: {HAIR: "ee7e2a be6622 8f4a14", EYES: "9a78c8", SKIN: "f6d2b2 c2a68e"},
    502: {HAIR: "192747 101a33", EYES: "7b3a94 5a2a6e 9b56b3", SKIN: "e7b98c"},
    504: {HAIR: "fffbe6 a9a491", EYES: "d4080d", SKIN: "37291b"},
    514: {HAIR: "fffff6 a39d8a", EYES: "e8a21c", SKIN: "f6f1e2 c3bda9"},
    517: {HAIR: "95a31b 7c8714", EYES: "413526", SKIN: "8a5532", SHIRT: "3578cf 23508a"},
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
        if color.startswith("="):  # Close to a tone of the player, but never his.
            return 0, color[1:]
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
        return {names[c]: code(v) for c, v in self.main.items() if c in names}

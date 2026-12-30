"""Solids of every head, fitted on the field sheets and the match captures."""

import numpy as np

from .volume import ball, hoop, lock, turn, twin


def above(points):
    """Keep what is over a line of (azimuth, elevation), the same on both sides."""
    a, e = np.float64(points).T
    return lambda az, el: el > np.interp(np.abs(az), a, e)


def sided(points):
    """Like `above`, with a line of its own on each side."""
    a, e = np.float64(points).T
    return lambda az, el: el > np.interp(az, a, e)


def band(low, high):
    up, down = above(low), above(high)
    return lambda az, el: up(az, el) & ~down(az, el)


def cap(colors, line, grow=1.05, **more):
    """Hair or hat lying on the skull, down to a line."""
    r = np.array([42, 42, 36]) * grow
    return ball(
        (0, 0, 0), r, colors, keep=line if callable(line) else above(line), **more
    )


def iop_f():
    hair, red = ("fd7202", "bc3703"), ("fd021b", "a71424")
    g = {"group": "hair"}
    tie = ball((-41, 14, 0), (8, 18, 16), ("c30e1f", "741113"), rotate=turn("N", 18))
    return [
        cap(
            hair,
            [
                (0, 34),
                (25, 30),
                (45, 16),
                (62, 2),
                (80, -14),
                (100, -24),
                (130, -42),
                (180, -48),
            ],
            **g,
        ),
        cap(
            red,
            band(
                [(0, 26), (30, 22), (60, 12), (95, -4), (100, 20)],
                [(0, 66), (40, 62), (70, 48), (92, 24), (100, 18)],
            ),
            1.10,
        ),
        lock(
            [(6, 24, 38), (-14, 30, 42), (-34, 38, 40)],
            [15, 9, 0.5],
            red,
            0.3,
            group="star",
        ),
        lock(
            [(6, 8, 38), (-8, 2, 42), (-22, -8, 40)],
            [10, 7, 0.5],
            red,
            0.3,
            group="star",
        ),
        twin(
            lock(
                [(6, 24, 38), (-14, 30, 42), (-34, 38, 40)],
                [15, 9, 0.5],
                red,
                0.3,
                group="star2",
            )
        ),
        lock(
            [(24, 14, 30), (24, -4, 33), (18, -24, 31)],
            [7, 6, 0.5],
            hair,
            0.4,
            wide=(1, 0, 0),
            **g,
        ),
        twin(
            lock(
                [(24, 14, 30), (24, -4, 33), (18, -24, 31)],
                [7, 6, 0.5],
                hair,
                0.4,
                wide=(1, 0, 0),
                **g,
            )
        ),
        lock(
            [(-30, -22, 0), (-42, -34, 0), (-54, -34, 0)], [16, 11, 0.5], hair, 1.2, **g
        ),
        tie,
        lock(
            [(-46, 16, 0), (-64, 34, 0), (-84, 52, 0)],
            [12, 18, 0.5],
            hair,
            0.9,
            group="tail",
        ),
        lock(
            [(-46, 14, 0), (-72, 14, 0), (-98, 14, 0)],
            [12, 20, 0.5],
            hair,
            0.9,
            group="tail",
        ),
        lock(
            [(-46, 8, 0), (-66, -8, 0), (-84, -28, 0)],
            [12, 17, 0.5],
            hair,
            0.9,
            group="tail",
        ),
    ]


def osamodas_f():
    hair, horn = ("fcfcee", "c8b897"), ("fcfbe3", "a3855a")
    g = {"group": "hair", "ink": "8a8672"}
    side = [
        ball((-6, 22, 34), (12, 13, 7), ("e1caa5", "a3855a")),
        lock([(-6, 22, 34), (-16, 28, 48), (-26, 40, 56)], [10, 8, 0.6], horn, 1.0),
        lock(
            [(22, 26, 30), (20, 0, 36), (28, -34, 27)],
            [12, 11, 0.5],
            hair,
            0.4,
            wide=(1, 0, 0),
            **g,
        ),
    ]
    return [
        cap(
            hair,
            [
                (0, 30),
                (14, 22),
                (22, 36),
                (34, 18),
                (50, 30),
                (64, 0),
                (84, -14),
                (110, -20),
                (180, -36),
            ],
            1.07,
            **g,
        ),
        *side,
        *map(twin, side),
        lock(
            [(26, 30, 0), (44, 26, 0), (50, 2, 0)],
            [22, 17, 0.5],
            hair,
            1.3,
            wide=(0, 0, 1),
            **g,
        ),
        lock([(-22, 22, 0), (-46, 36, 0), (-58, 62, 0)], [28, 20, 0.5], hair, 0.9, **g),
        lock([(-30, -2, 0), (-52, -2, 0), (-78, 6, 0)], [26, 18, 0.5], hair, 1.0, **g),
        lock(
            [(-26, -20, 0), (-42, -34, 0), (-62, -36, 0)], [18, 12, 0.5], hair, 1.3, **g
        ),
    ]


def osamodas_m():
    horn = ("fcfbe3", "a0855e")
    side = [
        ball((-14, 24, 31), (12, 13, 7), ("e3caa6", "a0855e")),
        lock([(-14, 24, 31), (-24, 30, 44), (-36, 42, 50)], [10, 8, 0.6], horn, 1.0),
        lock(
            [(-2, -6, 34), (-20, -4, 44), (-44, 4, 48)],
            [8, 6, 0.5],
            ("61869b", "45677a"),
            0.35,
            ink="253d4b",
        ),
    ]
    spots = [
        ball(
            (33, 26, 0),
            (4, 9, 6),
            "213d49",
            rotate=turn("N", 40),
            ink="213d49",
            front=True,
        ),
        ball((22, 37, 5), (3, 2, 2.5), "213d49", ink="213d49", front=True),
        ball((22, 37, -5), (3, 2, 2.5), "213d49", ink="213d49", front=True),
    ]
    return [*side, *map(twin, side), *spots]


def spikes(points, widths, colors, spread=16, **more):
    """A spike in the middle and a smaller one on each side."""
    (a, b, c) = (np.float64(q) for q in points)
    low = c * [0.86, 0.80, 1] + [0, 0, spread * 1.5]
    side = [a + [0, -4, spread * 0.7], b * [0.95, 0.88, 1] + [0, 0, spread], low]
    small = [w * 0.72 for w in widths[:-1]] + [widths[-1]]
    middle = lock([a, b, c], widths, colors, 0.55, **more)
    return [middle, *pair(lock(side, small, colors, 0.6, **more))]


def pair(*solids):
    return [*solids, *map(twin, solids)]


def bandana():
    cloth = ("b4a148", "604c14")
    line = [(0, -14), (45, -27), (90, -46), (180, -52)]
    r = np.array([42, 42, 36]) * 1.05
    patch = (lambda az, el: (np.abs(az) < 13) & (el > -6) & (el < 38), "fab304")
    return ball((0, 0, 0), r, cloth, keep=above(line), decals=[patch], shade=0.05)


def sacrieur_f():
    hair, dark = ("ffffff", "cdcccc"), ("7d661f", "604c14")
    g = {"ink": "8c8c8c", "group": "tail"}
    return [
        bandana(),
        ball((-50, 26, 0), (19, 19, 19), hair, ink="8c8c8c", shade=0.45),
        ball((-65, 34, 0), (8, 17, 15), dark, rotate=turn("N", 28)),
        lock([(-74, 39, 0), (-92, 56, 0), (-86, 84, 0)], [8, 20, 0.5], hair, 0.6, **g),
        lock([(-74, 39, 0), (-96, 44, 0), (-120, 60, 0)], [8, 20, 0.5], hair, 0.6, **g),
        lock([(-76, 35, 0), (-98, 28, 0), (-127, 22, 0)], [7, 18, 0.5], hair, 0.6, **g),
        *pair(
            lock(
                [(16, -24, 32), (22, -38, 31), (35, -53, 20)],
                [13, 9, 0.5],
                hair,
                0.4,
                ink="8c8c8c",
                wide=(1, 0, 0),
            ),
            lock(
                [(-14, -28, 18), (-28, -31, 15), (-42, -30, 10)],
                [8, 6, 0.5],
                hair,
                0.6,
                ink="8c8c8c",
                front=True,
            ),
        ),
    ]


def sacrieur_m():
    cloth, hair = ("7d661f", "604c14"), ("ffffff", "cdcccc")
    return [
        bandana(),
        ball((-38, -26, 0), (8, 8, 9), cloth, group="knot"),
        lock(
            [(-40, -24, 2), (-58, -18, 5), (-80, -8, 8)],
            [4, 8, 11],
            cloth,
            0.3,
            group="knot",
        ),
        lock(
            [(-40, -28, -2), (-52, -36, -5), (-64, -41, -8)],
            [4, 8, 9],
            cloth,
            0.3,
            group="knot",
        ),
        *pair(
            lock(
                [(6, -26, 32), (10, -36, 31), (14, -48, 23)],
                [11, 8, 0.5],
                hair,
                0.4,
                ink="8c8c8c",
                wide=(1, 0, 0),
            )
        ),
    ]


def flower(center):
    f, y, n = center
    ink = {"ink": "a8a263"}
    out = []
    for df, dy in ((-20, -1), (15, 17), (12, -16)):
        out.append(
            ball((f + df, y + dy, n - 1), (15.5, 15, 5), ("f3f0c1", "e6e0a6"), **ink)
        )
        out.append(
            ball(
                (f + df * 0.95, y + dy, n + 1.6),
                (10, 9.6, 4),
                ("feffed", "f6f4d6"),
                group="petal",
                ink="f3f0c1",
            )
        )
    out.append(ball((f, y, n + 4), (8.6, 8.6, 5), ("fcc12a", "e7a824"), ink="8c5c11"))
    return out


def sadida_f():
    hair = ("b9cb0c", "747e0c")
    g = {"group": "hair", "ink": "55600a"}
    line = above([(0, 2), (20, 4), (38, 16), (44, 4), (58, 8), (63, -66), (180, -66)])
    return [
        ball((-5, 5, 0), (53, 44, 43), hair, keep=line, **g),
        *pair(
            lock(
                [(12, 4, 39), (13, -28, 39), (22, -60, 30)],
                [12, 11, 0.5],
                hair,
                0.4,
                wide=(1, 0, 0),
                **g,
            ),
            lock(
                [(-14, -10, 22), (-36, -40, 22), (-50, -88, 13)],
                [24, 22, 0.5],
                hair,
                0.8,
                wide=(1, 0, 0),
                rear=True,
                **g,
            ),
            # Shorter in front views, where the head is drawn over the body.
            lock(
                [(-14, -10, 22), (-36, -30, 25), (-46, -62, 22)],
                [22, 16, 0.5],
                hair,
                0.8,
                wide=(1, 0, 0),
                front=True,
                **g,
            ),
        ),
        lock(
            [(-16, 0, 0), (-46, -34, 0), (-80, -62, 0)], [34, 24, 0.5], hair, 1.2, **g
        ),
        lock(
            [(-16, -6, 0), (-46, -26, 0), (-80, -38, 0)], [30, 18, 0.5], hair, 1.2, **g
        ),
        *flower((2, -5, 42)),
    ]


def sadida_m():
    hair, dark = ("b8cb10", "747e07"), ("747e07", "5f6706")
    g = {"group": "hair", "ink": "55600a"}
    leaf = {"group": "leaf", "ink": "55600a"}
    return [
        ball(
            (0, 0, 0),
            (43.5, 43.5, 37.5),
            hair,
            inner=hair[0],
            keep=lambda az, el: (np.abs(az) > 84) & (el > -50),
            **g,
        ),
        ball((-37, 22, 0), (9, 17, 14), ("b42420", "781413"), rotate=turn("N", 32)),
        lock(
            [(-44, 28, 0), (-60, 50, 3), (-60, 72, 4)], [9, 14, 11], hair, 0.55, **leaf
        ),
        lock(
            [(-44, 28, 0), (-66, 36, -4), (-92, 48, -6)],
            [9, 14, 11],
            hair,
            0.55,
            **leaf,
        ),
        lock(
            [(-44, 24, 0), (-62, 20, 2), (-82, 14, 4)], [9, 12, 9], dark, 0.55, **leaf
        ),
        *pair(
            lock(
                [(6, -14, 34), (-14, -16, 35), (-30, -14, 28)],
                [10, 8, 0.5],
                dark,
                0.5,
                **g,
            ),
            lock(
                [(6, -26, 30), (-12, -32, 31), (-31, -27, 26)],
                [10, 8, 0.5],
                dark,
                0.5,
                **g,
            ),
            lock(
                [(8, -34, 25), (-6, -43, 24), (-14, -43, 18)],
                [8, 6, 0.5],
                dark,
                0.5,
                **g,
            ),
        ),
        lock(
            [(28, -38, 0), (32, -50, 0), (36, -60, 0)],
            [13, 9, 0.5],
            hair,
            0.7,
            wide=(0, 0, 1),
            **g,
        ),
        lock([(30, 16, 0), (44, 20, 0), (52, 30, 0)], [11, 7, 0.5], hair, 0.9, **g),
        lock([(36, 6, 0), (46, 8, 0), (54, 13, 0)], [8, 5, 0.5], hair, 0.9, **g),
    ]


def pandawa(female):
    ear, white = ("584e29", "242212"), ("fefefe", "faebc9")
    w = {"ink": "9d9a94", "group": "fur"}
    side = [ball((-13, 25, 24), (15, 15, 13), ear)]
    if female:
        side = [
            ball((-6, 23, 23), (16, 17, 10), ("ca2325", "791413")),
            *side,
            lock(
                [(-16, 28, 26), (-34, 32, 33), (-50, 40, 36)],
                [7, 6, 0.5],
                ("aebf20", "73800d"),
                0.5,
            ),
            lock(
                [(-16, 18, 28), (-34, 14, 36), (-52, 10, 40)],
                [8, 6, 0.5],
                ("e0f334", "b9c91f"),
                0.5,
            ),
        ]
    return [
        *pair(*side),
        lock([(28, 20, 0), (44, 20, 0), (54, 32, 0)], [12, 7, 0.5], white, 0.9, **w),
        lock([(36, 8, 0), (46, 8, 0), (55, 14, 0)], [8, 5, 0.5], white, 0.9, **w),
        ball((40, -36, 0), (3.4, 3, 3.4), "040302", ink="040302", front=True),
    ]


def eniripsa_m():
    hair = ("4f4131", "2f251c")
    g = {"group": "hair", "ink": "1e1912"}
    line = sided(
        [
            (-180, -44),
            (-130, -30),
            (-100, -6),
            (-70, -12),
            (-48, 12),
            (-20, 24),
            (0, 16),
            (25, 4),
            (50, -20),
            (75, -30),
            (90, -10),
            (104, -8),
            (130, -30),
            (180, -44),
        ]
    )
    return [
        ball((0, 0, 0), (45, 44, 39), hair, keep=line, **g),
        lock(
            [(20, 20, 26), (20, -12, 36), (26, -47, 21)],
            [24, 22, 0.5],
            hair,
            0.35,
            wide=(1, 0, 0),
            **g,
        ),
        *spikes([(0, 20, 0), (-38, 30, 0), (-74, 58, 0)], [34, 24, 0.5], hair, 18, **g),
        lock([(-2, 32, 0), (-20, 40, 0), (-34, 57, 0)], [18, 10, 0.5], hair, 0.9, **g),
        *spikes([(-14, 2, 0), (-46, 0, 0), (-76, 7, 0)], [30, 18, 0.5], hair, 18, **g),
        lock(
            [(-14, -14, 0), (-34, -28, 0), (-53, -25, 0)], [20, 11, 0.5], hair, 1.3, **g
        ),
    ]


def ponytail(tones, tips, tie, ink):
    out = [ball(tie, (8, 16, 14), ("d42e2f", "781512"), rotate=turn("N", 30))]
    for tip in tips:
        f, y, _n = tie
        mid = ((f + tip[0]) / 2 - 6, (y + tip[1]) / 2 + 4, 0)
        out.append(
            lock(
                [(f - 6, y + 4, 0), mid, (*tip, 0)],
                [12, 20, 0.5],
                tones,
                0.9,
                ink=ink,
                group="tail",
            )
        )
    return out


def ecaflip_f():
    hair = ("bc986c", "846030")
    g = {"group": "hair", "ink": "6d4f28"}
    line = above([(0, -30), (54, -30), (62, -44), (100, -50), (180, -52)])
    top = (lambda az, el: el > 17, ("fdd095", "e6b678"))
    return [
        ball((0, 6, 0), (54, 42, 42), hair, keep=line, decals=[top], shade=-0.05, **g),
        *pair(
            lock(
                [(20, 4, 38), (21, -26, 39), (33, -54, 22)],
                [14, 13, 3],
                hair,
                0.35,
                wide=(1, 0, 0),
                **g,
            ),
            lock(
                [(0, 0, 41), (-2, -26, 40), (0, -44, 32)],
                [12, 10, 0.5],
                hair,
                0.35,
                wide=(1, 0, 0),
                **g,
            ),
            lock(
                [(3, 12, 36), (3, 36, 38), (0, 55, 35)],
                [17, 15, 0.5],
                ("714e33", "503220"),
                0.35,
                wide=(1, 0, 0),
            ),
            lock(
                [(3, 16, 42), (3, 34, 43), (1, 46, 39)],
                [9, 8, 0.5],
                "503220",
                0.2,
                wide=(1, 0, 0),
                ink="503220",
            ),
        ),
        *ponytail(
            ("fdd095", "846030"),
            [(-72, 82), (-106, 58), (-117, 20)],
            (-52, 32, 0),
            "6d4f28",
        ),
        ball((41, -37, 0), (3, 2.6, 3), "1b1008", ink="1b1008", front=True),
    ]


def ecaflip_m():
    fur = ("734d31", "4f3221")
    g = {"group": "fur"}
    return [
        *pair(
            lock([(-2, 14, 28), (-14, 34, 36), (-30, 46, 40)], [18, 15, 0.5], fur, 0.4),
            lock(
                [(-4, 19, 35), (-14, 32, 41), (-25, 40, 42.5)],
                [9, 8, 0.5],
                "4f3221",
                0.2,
                ink="4f3221",
            ),
        ),
        lock([(28, 20, 0), (43, 22, 0), (52, 31, 0)], [12, 7, 0.5], fur, 0.9, **g),
        lock([(36, 8, 0), (46, 8, 0), (55, 14, 0)], [8, 5, 0.5], fur, 0.9, **g),
        ball((41, -36, 0), (3.4, 3, 3.4), "130b06", ink="130b06", front=True),
    ]


def sram_f():
    hair, grey, bone = ("fffff1", "a09c83"), ("a09c83", "85826c"), ("6ea1ae", "577d8a")
    g = {"group": "hair", "ink": "8a8779"}
    socket = (
        lambda az, el: (
            ((np.abs(np.abs(az) - 27) / 15) ** 2 + ((el - 37) / 13) ** 2) < 1
        ),
        "010102",
    )
    shine = (
        lambda az, el: ((np.abs(np.abs(az) - 42) / 12) ** 2 + ((el - 60) / 7) ** 2) < 1,
        "bad6db",
    )
    hat = above([(0, -2), (14, 6), (30, 14), (44, 24), (58, 48), (75, 72), (180, 86)])
    return [
        cap(
            hair,
            [(0, 14), (30, 14), (50, 4), (64, -8), (92, -8), (120, -24), (180, -40)],
            1.05,
            **g,
        ),
        ball((0, 1, 0), (47, 47, 41), bone, keep=hat, decals=[socket, shine]),
        *pair(
            lock(
                [(18, 8, 36), (20, -16, 36), (30, -42, 22)],
                [13, 10, 0.5],
                hair,
                0.4,
                wide=(1, 0, 0),
                **g,
            )
        ),
        lock([(-14, -4, 0), (-46, -2, 0), (-75, -8, 0)], [26, 16, 0.5], grey, 1.2, **g),
        lock(
            [(-14, -20, 0), (-34, -34, 0), (-50, -32, 0)], [18, 11, 0.5], grey, 1.3, **g
        ),
        lock(
            [(-30, 36, 0), (-34, 118, 0), (-146, 80, 0)],
            [6, 30, 0.5],
            hair,
            0.6,
            ink="8a8779",
            group="plume",
        ),
        lock(
            [(-30, 34, 0), (-62, 66, 0), (-110, 61, 0)],
            [5, 13, 0.5],
            grey,
            0.6,
            ink="8a8779",
            group="plume",
        ),
        ball((-29, 38, 6), (8, 8, 8), bone),
        ball((-25, 46, -7), (7, 7, 7), bone),
    ]


def sram_m():
    return [
        ball(
            (0, 0, 0),
            (43, 43, 37),
            ("8daea5", "536563"),
            keep=lambda az, el: (np.abs(az) > 55) & (el < 88),
            shade=0.02,
        )
    ]


def feca_f():
    hair = ("76f0dc", "43baa6")
    g = {"group": "hair", "ink": "33776d"}
    line = sided(
        [
            (-180, -56),
            (-75, -56),
            (-62, -30),
            (-30, -22),
            (-8, -14),
            (14, 2),
            (26, 8),
            (40, -8),
            (52, -30),
            (66, -56),
            (180, -56),
        ]
    )
    return [
        ball((-7, 7, 0), (53, 45, 42), hair, keep=line, **g),
        lock(
            [(16, 12, 38), (20, -20, 38), (29, -46, 27)],
            [14, 12, 0.5],
            hair,
            0.35,
            wide=(1, 0, 0),
            ink="33776d",
        ),
        lock(
            [(6, 12, 41), (8, -20, 41), (19, -49, 30)],
            [14, 12, 0.5],
            hair,
            0.35,
            wide=(1, 0, 0),
            ink="33776d",
        ),
        lock(
            [(14, 12, -39), (16, -20, -38), (26, -46, -27)],
            [14, 12, 0.5],
            hair,
            0.35,
            wide=(1, 0, 0),
            ink="33776d",
        ),
        lock([(-34, 40, 0), (-84, 52, 0), (-52, 94, 0)], [11, 19, 0.5], hair, 0.7, **g),
        lock([(-30, 42, 0), (-42, 58, 0), (-38, 80, 0)], [11, 8, 0.5], hair, 0.8, **g),
    ]


def feca_m():
    hair = ("85b0a4", "417b80")
    g = {"group": "hair", "ink": "33565a"}
    line = above(
        [
            (0, 10),
            (18, 24),
            (36, 8),
            (50, 16),
            (62, -4),
            (76, -26),
            (92, -14),
            (110, -14),
            (140, -32),
            (180, -42),
        ]
    )
    return [
        ball((-3, 8, 0), (49, 45, 41), hair, keep=line, **g),
        *spikes([(12, 32, 0), (32, 58, 0), (38, 93, 0)], [28, 18, 0.5], hair, 17, **g),
        *spikes(
            [(-8, 32, 0), (-32, 54, 0), (-46, 85, 0)], [28, 18, 0.5], hair, 17, **g
        ),
        *spikes(
            [(-16, 18, 0), (-50, 36, 0), (-79, 54, 0)], [30, 17, 0.5], hair, 17, **g
        ),
        lock([(34, 22, 0), (50, 34, 0), (62, 46, 0)], [17, 10, 0.5], hair, 0.9, **g),
        lock([(38, 8, 0), (56, 10, 0), (70, 20, 0)], [14, 8, 0.5], hair, 0.9, **g),
        lock(
            [(38, 14, -8), (50, -2, -10), (56, -25, -8)],
            [15, 10, 0.5],
            hair,
            0.5,
            wide=(0, 0, 1),
            **g,
        ),
        lock(
            [(34, 18, 14), (36, 2, 21), (31, -19, 24)],
            [13, 9, 0.5],
            hair,
            0.4,
            wide=(0, 0, 1),
            **g,
        ),
        *pair(
            lock(
                [(4, 8, 39), (6, -16, 38), (16, -43, 25)],
                [16, 12, 0.5],
                hair,
                0.4,
                wide=(1, 0, 0),
                **g,
            ),
            lock(
                [(-6, -14, 26), (-26, -26, 26), (-42, -22, 20)],
                [11, 7, 0.5],
                hair,
                0.6,
                **g,
            ),
        ),
    ]


def wraps(az, el):
    lines = np.zeros(az.shape, bool)
    for base, lean in ((-24, 8), (-4, -9), (16, 10), (38, -8)):
        lines |= np.abs(el - base - lean * np.sin(np.radians(az * 2))) < 1.3
    return lines


def unit(az, el):
    a, e = np.radians(az), np.radians(el)
    return np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)


def cloth():
    return ball(
        (0, 0, 0),
        (42.4, 42.4, 36.4),
        ("e0e2d9", "a9a99d"),
        decals=[(wraps, "959287")],
        ink="85857a",
        shade=0.0,
    )


def xelor_f():
    metal, black = ("a1abc4", "606676"), "3d3d3c"

    def shell(az, el):
        f, y, _n = unit(az, el)
        return (f > 0.40) | ((y > 0.36) & (f > -0.72))

    def strip(az, el):
        f, y, n = unit(az, el)
        side = np.abs(n) > 0.36
        return side & (
            ((np.abs(f - 0.56) < 0.055) & (y < 0.55))
            | ((np.abs(y - 0.53) < 0.05) & (f < 0.58) & (f > -0.55))
        )

    k = {"group": "key"}
    return [
        cloth(),
        ball(
            (0, 0, 0),
            (44.5, 44.5, 38.5),
            metal,
            keep=shell,
            decals=[(strip, black)],
            shade=0.35,
        ),
        lock(
            [(-32, 20, 0), (-46, 10, 0), (-54, -15, 0)],
            [7, 10, 3],
            ("e0e2d9", "a9a99d"),
            0.6,
            ink="85857a",
        ),
        lock(
            [(-34, 24, 0), (-44, 28, 0), (-56, 30, 0)],
            [4, 4, 4],
            ("959287", "777671"),
            1.0,
        ),
        hoop((-69, 33, 0), 11.5, 4.2, metal, **k),
        lock([(-72, 42, 0), (-76, 50, 0), (-79, 58, 0)], [4, 4, 4], metal, 0.8, **k),
        lock([(-79, 37, 0), (-88, 41, 0), (-97, 44, 0)], [4, 4, 4], metal, 0.8, **k),
        lock([(-79, 28, 0), (-88, 26, 0), (-97, 25, 0)], [4, 4, 4], metal, 0.8, **k),
    ]


def xelor_m():
    metal, black = ("a1abc4", "606676"), "3d3d3c"

    def shell(az, el):
        a = np.abs(az)
        return (a < 56) | ((a < 92) & (np.abs(el + 21) < 11))

    def strip(az, el):
        a = np.abs(az)
        return ((a > 40) & (a < 84) & (np.abs(el + 21) < 4.5)) | (
            (np.abs(a - 33) < 4) & (el > -8) & (el < 26)
        )

    return [
        cloth(),
        ball(
            (0, 0, 0),
            (44.5, 44.5, 38.5),
            metal,
            keep=shell,
            decals=[(strip, black)],
            shade=0.35,
        ),
    ]


def enutrof_m():
    hair = ("fdfed6", "d5d3a4")
    g = {"group": "hair", "ink": "9d9a80"}
    b = {"group": "beard", "ink": "9d9a80", "front": True}
    w = {"wide": (0, 1, 0)}
    return [
        *pair(
            lock(
                [(8, 6, 33), (-14, 30, 40), (-30, 46, 32)],
                [16, 15, 0.5],
                hair,
                0.45,
                **g,
            ),
            lock(
                [(6, 2, 35), (-18, 18, 42), (-37, 27, 36)],
                [16, 14, 0.5],
                hair,
                0.45,
                **g,
            ),
            lock(
                [(6, -2, 36), (-18, 2, 42), (-37, 10, 38)],
                [16, 13, 0.5],
                hair,
                0.45,
                **g,
            ),
            lock(
                [(8, -8, 36), (-16, -8, 41), (-43, -14, 36)],
                [17, 14, 0.5],
                hair,
                0.45,
                **g,
            ),
            lock(
                [(-2, -14, 34), (-10, -28, 29), (-10, -41, 18)],
                [14, 9, 0.5],
                hair,
                0.5,
                **g,
            ),
            lock(
                [(36, -14, 20), (42, -2, 17), (41, 14, 13)],
                [6, 5, 0.5],
                hair,
                0.5,
                **b,
            ),
            lock(
                [(38, -14, 16), (34, -10, 24), (30, -4, 29)],
                [6, 5, 0.5],
                hair,
                0.5,
                **b,
                **w,
            ),
            lock(
                [(36, -42, 7), (42, -49, 12), (48, -60, 14)],
                [9, 8, 0.5],
                hair,
                0.6,
                **b,
            ),
            lock(
                [(36, -43, 8), (34, -53, 14), (33, -66, 14)],
                [9, 7, 0.5],
                hair,
                0.6,
                **b,
            ),
            ball((25, -43, 19), (7, 7, 6), "100c0a", ink="100c0a", front=True),
            ball((25, -56, 20), (8.4, 9, 7), hair, **b),
        ),
        lock(
            [(40, -41, 0), (50, -48, 0), (50, -58, 0)],
            [11, 9, 0.5],
            hair,
            0.8,
            wide=(0, 0, 1),
            **b,
        ),
    ]


def kriss():
    hair = ("f7da9c", "cdae75")
    g = {"group": "hair", "ink": "8d7a4d"}
    strap = band(
        [(0, -10), (45, -16), (90, -30), (180, -36)],
        [(0, 20), (45, 14), (90, -8), (180, -14)],
    )
    return [
        cap(hair, [(0, 10), (90, -20), (180, -30)], 1.04, **g),
        cap(("9b0d0b", "5c0605"), strap, 1.09),
        *spikes([(4, 22, 0), (-24, 66, 0), (-59, 82, 0)], [38, 28, 0.5], hair, 18, **g),
        *spikes(
            [(-4, 12, 0), (-50, 36, 0), (-94, 40, 0)], [36, 22, 0.5], hair, 18, **g
        ),
        *spikes(
            [(-12, 0, 0), (-62, 10, 0), (-82, -31, 0)], [30, 22, 0.5], hair, 18, **g
        ),
        lock([(34, 22, 3), (42, 30, 4), (50, 47, 4)], [7, 5, 0.5], hair, 0.8, **g),
        lock([(28, 24, -4), (34, 34, -6), (38, 44, -8)], [7, 5, 0.5], hair, 0.8, **g),
        lock(
            [(30, -42, 0), (34, -54, 0), (41, -68, 0)],
            [6, 4.5, 0.5],
            ("51462d", "3b3320"),
            0.8,
            ink="1d180d",
            front=True,
        ),
        *pair(
            lock(
                [(20, -8, 33), (16, -22, 34), (12, -34, 31)],
                [6, 4, 0.5],
                hair,
                0.4,
                wide=(1, 0, 0),
                **g,
            )
        ),
    ]


def goultard():
    hair = ("ff9b00", "d66a00")
    ink = {"ink": "8a4a06"}
    tail = {**ink, "group": "tail"}
    return [
        ball((-24, 38, 0), (57, 47, 43), hair, group="hair", **ink),
        ball(
            (0, 6, 0),
            (46, 44, 39),
            hair,
            keep=above([(0, 10), (50, 6), (62, -10), (120, -30), (180, -34)]),
            group="hair",
            **ink,
        ),
        lock([(34, 0, 0), (62, 40, 0), (27, 93, 0)], [20, 24, 0.5], hair, 0.55, **ink),
        *pair(
            lock(
                [(20, 22, 33), (20, -14, 35), (22, -48, 29)],
                [9, 10, 10],
                hair,
                0.45,
                wide=(1, 0, 0),
                group="side",
                **ink,
            ),
            lock(
                [(34, -45, 6), (38, -54, 9), (38, -66, 11)],
                [8, 8, 7],
                hair,
                0.7,
                wide=(0, 0, 1),
                group="beard",
                front=True,
                **ink,
            ),
            lock(
                [(30, -46, 17), (31, -54, 19), (32, -63, 19)],
                [8, 8, 7],
                hair,
                0.7,
                wide=(0, 0, 1),
                group="beard",
                front=True,
                **ink,
            ),
        ),
        # Gather the hair into the tie even when seen from behind.
        lock(
            [(-37, 16, 0), (-55, -8, 0), (-76, -12, 0)],
            [26, 19, 8],
            hair,
            1.0,
            group="hair",
            **ink,
        ),
        ball((-76, -12, 0), (13, 11, 12), "0b0705", ink="0b0705"),
        lock(
            [(-80, -12, 0), (-106, -2, 0), (-132, -14, 0)],
            [8, 15, 11],
            hair,
            0.7,
            **tail,
        ),
        lock(
            [(-80, -16, 0), (-112, -32, 0), (-116, -70, 0)],
            [8, 16, 11],
            hair,
            0.7,
            **tail,
        ),
        lock(
            [(-80, -18, 0), (-78, -44, 0), (-62, -66, 0)],
            [8, 14, 11],
            hair,
            0.7,
            **tail,
        ),
    ]


def amalia():
    hair = ("b9c455", "6c7a2b")
    g = {"group": "hair", "ink": "4f5a1f"}
    line = above([(0, 8), (30, 14), (50, 2), (60, -20), (64, -60), (180, -60)])
    return [
        ball((-3, 5, 0), (49, 44, 41), hair, keep=line, **g),
        lock([(-10, -4, 0), (-46, -8, 0), (-73, 1, 0)], [40, 24, 0.5], hair, 1.1, **g),
        *pair(
            lock(
                [(18, 6, 37), (20, -22, 36), (32, -49, 22)],
                [12, 11, 0.5],
                hair,
                0.4,
                wide=(1, 0, 0),
                **g,
            )
        ),
        *flower((-10, 21, 39)),
    ]


def ruel():
    hair = ("fdfcdc", "e0dab2")
    b = {"ink": "8f8b66", "group": "beard", "front": True}
    return [
        ball((-52, 9, 0), (11, 14, 13), ("7a0f0e", "560807")),
        lock(
            [(-60, 8, 0), (-88, -2, 0), (-99, 34, 0)],
            [9, 21, 0.5],
            hair,
            0.9,
            ink="8f8b66",
        ),
        *pair(
            lock(
                [(32, -14, 26), (44, 0, 20), (44, 8, 8)],
                [5, 11, 5],
                hair,
                0.4,
                **b,
            ),
            lock(
                [(42, -41, 3), (40, -49, 17), (46, -65, 21)],
                [8, 11, 0.5],
                hair,
                0.5,
                **b,
            ),
            lock(
                [(40, -43, 8), (32, -52, 19), (30, -65, 20)],
                [8, 9, 0.5],
                hair,
                0.5,
                **b,
            ),
            ball((26, -56, 20), (8, 8, 6), hair, ink="8f8b66", front=True),
        ),
    ]


def kabrok():
    fur = ("fff9e3", "dcd2b4")
    f = {"ink": "9a9067", "group": "fur"}
    return [
        *pair(
            lock(
                [(4, 0, 34), (-26, 4, 42), (-61, -27, 42)], [22, 20, 0.5], fur, 0.4, **f
            ),
            lock(
                [(2, -14, 34), (-16, -32, 40), (-28, -47, 36)],
                [18, 15, 0.5],
                fur,
                0.4,
                **f,
            ),
        ),
        ball(
            (39, 12, 12),
            (6, 11, 9),
            ("ecdca4", "d6c27f"),
            rotate=turn("Y", 17),
            ink="7b6a3b",
            front=True,
        ),
    ]


def jack():
    red = ("8c0f0c", "5f0706")
    g = {"group": "scarf", "ink": "3f0504"}
    return [
        ball(
            (0, 0, 0),
            (43, 43, 37),
            ("f7f8fd", "cfd2dc"),
            keep=lambda az, el: (np.abs(az) > 55) & (el < 88),
            ink="8d8e94",
            shade=0.02,
        ),
        ball((-26, -12, 0), (23, 30, 32), red, **g),
        lock([(-10, -10, 0), (-50, 22, 0), (-80, 16, 0)], [30, 22, 9], red, 1.1, **g),
        lock(
            [(-10, -22, 0), (-54, -18, 0), (-91, -28, 0)], [26, 20, 0.5], red, 1.2, **g
        ),
        lock([(-30, 0, 0), (-46, 14, 0), (-54, 26, 0)], [16, 10, 0.5], red, 1.0, **g),
    ]


def roublarde():
    cloth_, gold = ("352e21", "231d12"), ("f7d70f", "c9a80a")
    g = {"group": "tail", "ink": "120f09"}
    return [
        ball((-45, 31, 0), (9, 14, 13), gold, rotate=turn("N", 38), ink="8c7408"),
        lock(
            [(-52, 36, 0), (-84, 76, 0), (-122, 20, 0)], [9, 24, 0.5], cloth_, 0.8, **g
        ),
        lock(
            [(-54, 30, 0), (-66, 22, 0), (-80, 4, 0)], [14, 10, 0.5], cloth_, 0.8, **g
        ),
        *pair(
            ball((6, -35, 27), (5.4, 5.4, 5.4), gold, ink="8c7408", front=True),
            ball((10, -33, 21), (5.4, 5.4, 5.4), gold, ink="8c7408", rear=True),
        ),
    ]


BUILT = {
    62: iop_f, 72: osamodas_f, 71: osamodas_m, 102: sacrieur_f, 101: sacrieur_m,
    112: sadida_f, 111: sadida_m, 82: lambda: pandawa(True), 81: lambda: pandawa(False),
    31: eniripsa_m, 22: ecaflip_f, 21: ecaflip_m, 122: sram_f, 121: sram_m,
    52: feca_f, 51: feca_m, 132: xelor_f, 131: xelor_m, 41: enutrof_m,
    501: kriss, 505: goultard, 506: amalia, 509: ruel, 511: kabrok, 516: jack, 92: roublarde,
}  # fmt: skip

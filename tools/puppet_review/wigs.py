"""Hair, hats, horns and beards of every head, placed once on the skull.

Everything is read on the profile of the character: `S(x, y)` is the point of the
skull seen there, `Q(x, y, n)` a point in space `n` pixels to the side, and a
`Puff` takes the outline itself. `F(x, y)` reads the front of the original faces,
for brows. The rest of a line is an azimuth and a height, where the profile does
not show it. The illustrations of the website give the far side of the fringes.
"""

import numpy as np

from .legends import BEAD
from .rig import (
    NAPE,
    VIEWS,
    Ball,
    Drawn,
    F,
    Line,
    Lock,
    P,
    Patch,
    Plate,
    Puff,
    Q,
    S,
    Veil,
    cap,
    ears,
    project,
    spline,
    spot,
    twin,
)

SKIN, SHADOW = "s808080", "s54514a"
EARED = "s746476"  # Ear of the Roublard, redder than his skin.
BLACK = "0b0705"
BONE, BONE_DARK = "e5e0d2", "a4977c"  # Mask of the Zobal.
WHITE = "=ffffff"  # Teeth which keep their colour.


def mane(points, tones, thick=8.4, soft=6.5, **more):
    """Hair behind the face, joined to what lies on the skull."""
    return Puff(points, *tones, **{"thick": thick, "soft": soft, "group": "hair", "crease": None, "behind": True, "dusk": 0.0, **more})  # fmt: skip


def nape(points, tones, thick=11.0, soft=5.0):
    """Hair which falls behind the head: in the shade, then shared from behind."""
    more = {"thick": thick, "soft": soft, "crease": None, "waist": [(6, 0.8), (10, 1), (13, 0.95), (17, 0.68), (22, 0.3)]}  # fmt: skip
    return [
        Puff(points, tones[1], None, group="nape", only=("3", "2", "2b", "f"), **more),
        Puff(
            points,
            *tones,
            group="hair",
            behind=True,
            dusk=0.0,
            only=("4", "4b", "d"),
            **more,
        ),
    ]


def sidelock(spine, widths, tones, **more):
    """Lock which hangs in front of an ear."""
    return Lock(spine, widths, *tones, **{"group": "hair", "wide": (1, 0, 0), "side": (-1, 0, 0), "flat": 0.45, "cut": 0.45, "crease": 0.25, "plain": True, **more})  # fmt: skip


def replace_only(piece, views):
    piece.only = views
    return piece


def around(az, y, r, corner=0):
    """Point of an edge, at a distance from the axis of the head."""
    a = np.radians(az)
    return az, np.array([r * np.cos(a), y, r * np.sin(a)]), corner


def near(az, y, out=0.0, corner=0):
    """Point of an edge on the skull, or `out` pixels above it."""
    return az, P(az, y, out), corner


def round_edge(half):
    """Edge of both sides, from one given from the ear in sight to the back."""
    other = [(360 - az, q * [1, 1, -1], c) for az, q, c in half[::-1] if az < 180]
    return [*half, *other]


def snout(tone):
    """Nose of the cats and pandas: between the eyes, just above the mouth."""
    places = {"3": (1.4, 18.9), "2": (3.0, 20.0), "2b": (8.5, 21.0), "f": (11.15, 20.2)}
    ring = [np.pi * k / 4 for k in range(8)]
    oval = lambda x, y: [(x + 0.85 * np.cos(t), y + 0.62 * np.sin(t)) for t in ring]
    return Drawn({v: oval(*q) for v, q in places.items()}, tone, line=False)


def flank(q, view):
    """The same points on the other side of a head seen from the front or behind."""
    middle = VIEWS[view][1]
    return [(2 * middle - x, *rest) for x, *rest in q][::-1]


def cat_ears(near, far, inside, tones, *, behind=(), closed=()):
    """Ears of the cats, drawn on each angle from the profile and the portraits.

    An outline goes from the front of the root to its back, over a rounded tip.
    The root stays open, so that the fur of the head and of the ear are one. In
    `closed` it has a line, over hair. `behind` lists what the head hides.
    """
    near, far, inside = (dict(k) for k in (near, far, inside))
    for view in ("f", "d"):
        far[view] = flank(near[view], view)
        if ("near", view) in inside:
            inside["far", view] = flank(inside["near", view], view)
    out = []
    for name, ears_ in (("far", far), ("near", near)):
        for view, q in ears_.items():
            core = inside.get((name, view))
            hidden = (name, view) in behind
            ring_ = (name, view) in closed
            out.append(Drawn({view: q}, *tones, darks={view: [core]} if core else {}, seams={} if ring_ else {view: [q]}, line=ring_, level=-3 if hidden else 3, only=(view,)))  # fmt: skip
    return out


def startail(dx, dy, tones, group="tail"):
    """Tied tail which opens like a star, as on the illustrations."""
    at = lambda *q: [(x + dx, y + dy, *c) for x, y, *c in q]
    r = Q(24.5 + dx, 0.5 + dy)
    more = {"group": group, "flat": 0.5, "crease": 0.3, "cut": 0.3}
    return [
        Puff(
            at((23.6, -1.6), (24.2, -5.6), (26.4, -9.4), (28.5, -11.4, 1), (30.4, -9), (31.5, -6.6, 1), (34, -6.4), (36, -5.8, 1), (35.8, -2.6), (35, -0.8, 1), (36.6, 1.6), (37.8, 4.2, 1), (33.6, 5.4), (28, 4.4), (25.4, 1.6)),
            *tones, thick=2.8, soft=2.4, bulge=0.4, group=group, dark_low=0.8,
            dark_in=at((26, 1, 1), (30, 0.8), (34, -1.6), (36.4, -5, 1), (39, 5, 1), (32, 7), (25, 5, 1)),
            seams=[at((27.4, -5.8), (29.4, -6.6), (31.5, -6.6)), at((32.8, 2.4), (35, -0.8))],
        ),
        *twin(
            Lock([r, r + [-3.6, -2.6, 4.4], r + [-6.4, -6.4, 8.4]], [2.0, 3.4, 2.4, 0], *tones, **more),
            Lock([r, r + [-3.0, 1.0, 3.8], r + [-5.6, 3.8, 7.0]], [2.0, 3.0, 2.0, 0], *tones, **more),
        ),
    ]  # fmt: skip


def tuft(tones, dx=0.0, dy=0.0):
    """Two spikes above the forehead, then their lines when they point at us."""
    at = lambda *q: [(x + dx, y + dy, *c) for x, y, *c in q]
    return [
        Puff(at((4.2, 4.2), (1.8, 4.0), (-0.8, 2.4, 1), (-0.9, 4.8), (0.3, 6.6, 1), (-1.1, 6.6, 1), (-0.2, 8.0), (1.4, 8.6), (3.6, 7.2)), tones[0], None, thick=1.5, soft=1.6, bulge=0.2, group="tuft", open=1.5, only=("3", "2", "4", "4b")),
        *[Line(k, only=("f", "2b")) for k in ([(-15, 6.4), (-10, 4.2), (-9, 2.6, 1), (-3, 4.4), (0, 6.2, 1), (4, 3.4), (3, 1.4, 1), (9, 3.2), (14, 6.0)],)],
    ]  # fmt: skip


def flower(x, y, n, size=1.0):
    """Three petals held against the side of the head, turned a little forward."""
    u, v = (-0.96, 0.0, 0.28), (0.0, 1.0, 0.0)
    c = Q(x, y, n)
    round_ = lambda a, b, r, s=1.0: [
        (a + r * s * p, b + r * q)
        for p, q in (
            (1, 0),
            (0.7, 0.7),
            (0, 1),
            (-0.7, 0.7),
            (-1, 0),
            (-0.7, -0.7),
            (0, -1),
            (0.7, -0.7),
        )
    ]
    out = []
    for k, (a, b) in enumerate(((-3.0, -3.7), (-2.6, 4.0), (4.3, 0.2))):
        a, b = a * size, b * size
        out.append(Plate(round_(a, b, 3.7 * size), c, u, v, "f3f0c1", None, thick=1.3, group=f"petal{k}", lift=2 + k * 0.1, ink="7d7a4aa0"))  # fmt: skip
        out.append(Plate(round_(a * 0.95, b * 0.95, 2.5 * size), c + [0.3, 0, 0.5], u, v, "feffed", None, group=f"petal{k}in", lift=2.05 + k * 0.1, line=False))  # fmt: skip
    heart = 2.1 * size, "fcc12a", "e7a824"
    out.append(Ball(c + [0.5, 0, 0.8], *heart, lift=3, only=("3", "2", "2b", "f", "4")))
    out.append(Ball(c + [0.5, 0, 0.8], *heart, lift=-2, only=("4b", "d")))
    return out


def ring(center, tip, tones=("e1caa5", "a3855a"), horn=("fcfbe3", "a3855a")):
    """Horn which grows from a thick ring."""
    c = Q(*center)
    end = Q(*tip)
    return twin(
        Ball(c, (3.3, 4.1, 1.7), *tones, cut=0.2, group="ring*"),
        Lock([c + [0, 0, 0.6], (c + end) / 2 + [0.4, 0.6, 1.2], end], [2.7, 2.0, 0.9, 0], *horn, flat=1.0, group="horn*", lift=2.0, cut=0.0),
    )  # fmt: skip


# ------------------------------------------------------------------ classes


def iop_f():
    hair, red = ("fd7202", "bc3703"), ("fd021b", "a71424")
    # From back to front: hair, ears, side locks, ribbon.
    ear = 0.4
    more = {"group": "side*", "level": dict.fromkeys(("3", "2", "2b", "f"), 0.5) | {"4": 0.2, "4b": 0.2}}  # fmt: skip
    lock = [Q(11.8, 11.6, 7.4), Q(12.4, 15.6, 8.4), Q(9.6, 20.6, 7.2)], [1.9, 2.2, 1.5, 0]  # fmt: skip
    knot = Lock([Q(12.8, 11.2, 7.6), Q(14.4, 7.0, 9.2), Q(19.2, 2.4, 8.8)], [2.4, 3.0, 1.8, 0], *red, group="ribbon", crease=None, flat=0.35, wide=(1, 0.4, 0))  # fmt: skip
    far = replace_only(knot.mirrored(), ("3", "2", "2b"))
    far.spine[0] = Q(13.4, 9.6, -7.6)
    return [
        *ears(SKIN, over=ear / 3),
        cap([(0, 9.2, 1), (9, 7.6), (18, 7.6), S(7.2, 11.2), S(10.6, 13.3), S(13, 14.1), *NAPE], *hair, group="hair", dusk=2),
        mane([(9, 1), (12, -1.6), (17, -2.5), (22.3, -2.4), (24.4, 0), (25.6, 6), (25.4, 12), (23.5, 15.6), (20, 18.6), (16, 19.4), (12, 15), (8, 8)], hair, 8.6, 7.0, dusk=2),
        Drawn({"2b": [(23.6, 13.6, 1), (21.6, 16.2), (18.2, 17.8, 1), (17.2, 15.6), (18.8, 13.8), (21, 13.2)]}, SKIN, level=ear, only=("2b",)),
        # The knot is the end of the ribbon: one outline, without a line between them.
        Patch(
            [(-92, 11.6, 1), (-60, 9.4), (-28, 6.9), (0, 6.2), (28, 6.9), (60, 9.4), (92, 11.6, 1), (106, 8.2), (92, 5.0, 1), (72, 2.8), (62, 1.0), (50, 0, 1), (-50, 0, 1), (-62, 1.0), (-72, 2.8), (-92, 5.0, 1), (-106, 8.2)],
            *red, out=0.35, group="ribbon", lift=9, shades=[[(-92, 11.8), (-60, 9.6), (-28, 7.1), (0, 6.4), (28, 7.1), (60, 9.6), (92, 11.8), (108, 8.2), (84, 7.6), (56, 6.8), (28, 5.0), (0, 4.5), (-28, 5.0), (-56, 6.8), (-84, 7.6), (-108, 8.2)]],
        ),
        knot,
        replace_only(knot.mirrored(), ("f", "d")),
        far,
        # The far one hides behind the face as soon as the head turns.
        sidelock(*lock, hair, **more),
        replace_only(sidelock(*lock, hair, **more).mirrored(), ("f", "d")),
        Ball(Q(27.2, 6.8), (3.0, 7.8, 6.6), "c8262a", "741113", group="tie", cut=0.1),
        *startail(2.6, 5.4, hair),
    ]  # fmt: skip


def osamodas_f():
    hair = "fcfcee", "c8b897"
    return [
        *ears(SKIN, over=True),
        cap(
            [(0, 9.6), S(2.6, 11), S(7.2, 7.7, 1), S(7.9, 10, 1), S(10.1, 9.3, 1), S(10, 13), (82, 14), *NAPE], *hair,
            far=[(0, 9.6), (20, 10.8), (44, 13.2, 1), (54, 10.6, 1), (64, 12), (82, 14), *NAPE], out=(1.3, 1.6, 1.2), group="hair", dusk=3,
        ),
        mane([(4, 3), (8, -0.6), (13, -1.3), (18.5, -2.8), (24, -5.6, 1), (25.2, 0), (25.3, 6.5, 1), (28.2, 9.2, 1), (26, 13), (21.6, 16.4, 1), (23.4, 18), (19.8, 19.6), (15, 18.6), (11, 13)], hair, 9.4, 8.0, bulge=0.7, dusk=3),
        *twin(sidelock([Q(11.6, 9.4, 7.4), Q(12.4, 15, 9.0), Q(8.2, 20.6, 7.4)], [2.2, 2.6, 1.9, 0], hair)),
        *ring((14.6, 6.8, 8.0), (20.4, 2.8, 12.6)),
    ]  # fmt: skip


def osamodas_m():
    spots = [
        spot(0, 5.4, 2.7, 2.4),
        spot(-26, 4.0, 1.0, 1.3),
        spot(-10, 2.7, 0.9, 1.2),
        spot(10, 2.7, 0.9, 1.2),
        spot(26, 4.0, 1.0, 1.3),
    ]
    return [
        *twin(Lock([P(94, 12.6) + [0, 0, -0.8], Q(17, 13.4, 10), Q(22, 13.4, 11.6)], [2.6, 1.9, 1.0, 0], SKIN, SHADOW, flat=0.35, group="ear*", cut=0.2, only=("3", "2", "2b", "f", "d"))),
        *[replace_only(k, ("4", "4b")) for k in ears(SKIN)],
        *[Patch(k, "213d49", None, line=False) for k in spots],
        *ring((13.8, 6.0, 7.6), (20.0, 2.0, 12.4)),
    ]  # fmt: skip


def bandana():
    low = [(0, 10.2), S(4, 13.6), S(7.6, 15.7), S(14, 18), (128, 16.0), (180, 15.2)]
    edge = [(a, *r) for a, *r in low]
    band = [
        (180, 8.2),
        (140, 8.8),
        (100, 10.6),
        (60, 11.0),
        (30, 9.8),
        (0, 8.8),
        (-30, 9.8),
        (-60, 11.0),
        (-100, 10.6),
        (-140, 8.8),
        (-180, 8.2),
        (-180, 22),
        (180, 22),
    ]
    return cap(edge, "b4a148", "604c14", dusk=None, shades=[[(*k[:2], 1) if abs(k[0]) == 180 else k for k in band]], decor=[("fab304", spot(0, 4.9, 4.2, 3.9))], out=0.25)  # fmt: skip


def sacrieur_f():
    hair = "ffffff", "cdcccc"
    lock = lambda *behind: sidelock([Q(11, 16.0, 7.0), Q(9.8, 19, 8.6), Q(6.0, 23.4, 7.4)], [2.4, 2.4, 1.4, 0], hair, group="side*", under=True, cut=0.2, level=dict.fromkeys(behind, -1))  # fmt: skip
    return [
        bandana(),
        # The face hides the root of a lock which does not hang on the near side.
        lock("f"),
        lock("f", "2b", "2").mirrored(),
        *twin(
            Lock([Q(12.8, 17.2, 5.4), Q(16, 18.6, 6.4), Q(19.4, 17.8, 6.8)], [1.6, 1.3, 0.8, 0], *hair, group="wisp*", under=True, cut=0.1),
        ),
        Ball(Q(20.6, 2.8), 4.7, *hair, cut=0.1),
        Ball(Q(24.4, 1.2), (1.9, 3.7, 3.4), "7d661f", "604c14", cut=0.0),
        *startail(0, 0, hair),
    ]  # fmt: skip


def sacrieur_m():
    hair, cloth = ("ffffff", "cdcccc"), ("7d661f", "604c14")
    lock = lambda *behind: sidelock([Q(12.4, 16.2, 7.0), Q(12, 19, 8.2), Q(10.6, 21.9, 7.4)], [2.2, 1.8, 1.0, 0], hair, group="side*", under=True, cut=0.2, level=dict.fromkeys(behind, -1))  # fmt: skip
    return [
        bandana(),
        lock("f"),
        lock("f", "2b", "2").mirrored(),
        Lock([Q(18.6, 16.2, 0.6), Q(22, 13.4, 2.4), Q(26.8, 11.8, 4.2)], [0.8, 1.6, 2.2, 2.3], *cloth, flat=0.25, group="knotA", cut=0.3),
        Lock([Q(18.6, 17, -0.4), Q(21, 18.6, -2.0), Q(23.6, 21.2, -3.4)], [0.8, 1.4, 1.8, 1.9], *cloth, flat=0.25, group="knotB", cut=0.3),
        Ball(Q(18.6, 16.6), 1.8, *cloth, lift=1.5),
    ]  # fmt: skip


def sadida_f():
    hair = "b9cb0c", "747e0c"
    return [
        cap(
            [(0, 10.6), S(3, 9.8), S(6.9, 7.2, 1), S(7.2, 9.4, 1), S(9, 8.3, 1), S(9.2, 13), (80, 15.4), (100, 17.8), (120, 18.8), (150, 20), (180, 20.4)], *hair,
            far=[(0, 10.6), (17, 12.2, 1), (32, 8.6, 1), (50, 9.4), (62, 12), (80, 15.4), (100, 17.8), (120, 18.8), (150, 20), (180, 20.4)], out=(1.6, 2.6, 2.6), group="hair", dusk=1,
        ),
        mane([(6, 1), (10, -2.4), (15, -2.9), (20, -1), (23.4, 3), (24.3, 9), (23.8, 15), (20, 20), (14, 20), (10, 14)], hair, 9.6, 7.5, dusk=1),
        Puff([(13, 13), (22, 10), (24, 14), (23.8, 19), (22.4, 23.4), (18, 24.4), (14.8, 22)], hair[1], None, thick=7.6, soft=4.0, bulge=1.0, group="long", rear="hair", crease=None, behind=True),
        *twin(
            Lock([Q(17.4, 18, 4.6), Q(18.4, 24, 6.6), Q(20.6, 30.4, 5.4)], [3.6, 3.4, 2.4, 0], hair[1], None, group="long", rear="hair", flat=0.6, wide=(0.6, 0, 0.8), crease=0.35),
            Lock([Q(20, 17, 3.4), Q(23, 20.4, 5.0), Q(27.2, 20.2, 5.4)], [2.4, 2.0, 1.2, 0], hair[1], None, group="long", rear="hair", flat=0.6, crease=0.45),
        ),
        Lock([Q(20, 19), Q(22, 24), Q(26.6, 26.4)], [3.0, 2.6, 1.5, 0], hair[1], None, group="long", rear="hair", flat=0.7, crease=0.4),
        *twin(sidelock([Q(11.2, 9.6, 8.0), Q(11.6, 17, 9.6), Q(7.0, 22.6, 7.0)], [2.6, 3.0, 2.2, 0], hair)),
        *flower(16.0, 11.0, 9.8),
    ]  # fmt: skip


def whiskers(side):
    """Tips of the hair behind the jaw: the shade itself goes past the skull."""
    more = {"group": f"whisker{side}", "flat": 0.5, "crease": None, "open": 0.0, "night": True}  # fmt: skip
    tips = (
        ([P(122, 11.6), Q(18.8, 13.0, 9.6), Q(21.4, 13.0, 10.6)], [2.4, 1.9, 1.0, 0]),
        ([P(116, 15.0), Q(17.4, 16.6, 9.4), Q(21.2, 16.8, 10.9)], [3.6, 3.0, 1.4, 0]),
        ([P(104, 18.4), Q(13.0, 20.4, 8.4), Q(16.6, 21.8, 10.2)], [2.8, 2.5, 1.3, 0]),
    )
    ahead = ("f", "4b", "d") if side < 0 else ("3", "2", "2b", "f", "4", "4b", "d")
    behind = tuple(v for v in ("3", "2", "2b", "4") if side < 0)
    out = []
    for only, lift in ((ahead, 20), (behind, -20)):
        for k, (spine, widths) in enumerate(tips if only else ()):
            if k == 2 and side > 0:
                # From behind, the lowest one is a mere bump on the jaw.
                only = tuple(v for v in only if v != "4b")
            spine = [np.array(q) * [1, 1, side] for q in spine]
            out.append(Lock(spine, widths, SHADOW, None, lift=lift, only=only, **more))
    return out


def sadida_m():
    hair = SKIN, SHADOW
    return [
        *whiskers(-1),
        *whiskers(1),
        *tuft(hair, -0.2, 0.4),
        *(Lock([P(0, 20.4) + [-1.4, 0, 0], Q(3.4, 22.4), Q(3.0, 25.2)], [2.2, 1.6, 0.9, 0], *hair, wide=(0, 0, 1), flat=0.6, cut=0.4, **more) for more in ({"lift": 30, "open": 0.0, "night": True, "only": ("3", "2", "2b", "f")}, {"lift": -30, "only": ("4", "4b", "d")})),
        Ball(Q(18.6, 4.2), (3.0, 4.2, 4.0), "c8262a", "741113", glint="d95050", cut=0.0),
        Puff([(18.2, 0.6), (18.6, -4), (22, -8.5), (24.8, -7.8), (26, -6), (24.2, -3, 1), (28.6, -4.9), (30.5, -3.4), (30.4, -0.8), (27.2, 1.4, 1), (29.4, 2.6), (32, 6.6), (30.4, 9.1), (26, 7.8), (21.4, 6)], *("b8cb10", "747e07"), thick=2.6, soft=2.2, bulge=0.5, group="tail", dark_low=0.5,
             dark_in=[(19, 0.4), (21, -2), (24.8, -7), (26.6, -6, 1), (24.2, -3, 1), (22.6, -0.6), (30, -2.4), (31, -1), (27.2, 1.4, 1), (33, 5), (31, 10), (21, 7)], seams=[[(20, 1.6), (22, -0.8), (24.2, -3)], [(22, 4.2), (27.2, 1.4)]]),
        *twin(
            Lock([Q(20, 2.4), Q(23, -0.4, 2.8), Q(27, -3.2, 5.4)], [1.6, 2.2, 2.4, 2.2], "b8cb10", "747e07", group="tail", flat=0.5, crease=0.3),
        ),
    ]  # fmt: skip


def pandawa(female):
    ear, fur = ("584e29", "242212"), (SKIN, SHADOW)
    out = [*tuft(fur, -0.2, -0.4)]
    if not female:
        return [*out, *twin(Ball(Q(16.2, 4.4, 7.4), (3.9, 3.9, 2.7), *ear, cut=0.2)), snout("040302")]  # fmt: skip
    c = Q(15.6, 4.8, 7.6)
    leaf = Lock([c + [-1.6, 1.4, 0], Q(21.4, 7, 9), Q(25.4, 7.6, 10)], [1.0, 1.6, 0.9, 0], "e0f334", "aebf20", lift=-0.6, flat=0.5, group="leaf*", cut=0.1)  # fmt: skip
    # From behind, the far leaf hangs from the outer side of its ear.
    hung = {
        "4": [(19.2, 1.8), (21.4, 1.9), (23.6, 3.5), (25.2, 6.2, 1), (22.2, 5.6), (19.8, 4.0)],
        "4b": [(21.5, 2.4), (23.4, 2.5), (25.2, 4.6), (26.0, 8.1, 1), (23.6, 6.7), (21.7, 4.5)],
    }  # fmt: skip
    dark = {
        "4": [[(19.0, 2.6), (22.2, 3.8), (25.6, 6.4, 1), (22, 7), (19, 5)]],
        "4b": [[(21.2, 3.0), (23.6, 4.9), (26.4, 8.3, 1), (23, 8), (20.8, 5)]],
    }
    return [
        *out,
        leaf,
        replace_only(leaf.mirrored(), ("3", "2", "2b", "f", "d")),
        Drawn(hung, "e0f334", "aebf20", darks=dark, level={"4": -0.01, "4b": 12}),
        *twin(
            Ball(c + [0.9, 0.5, -1.0], (3.9, 4.2, 2.6), "ca2325", "791413", cut=0.2, group="cuff*"),
            Ball(c + [-0.4, -0.2, 0.9], (3.8, 3.9, 2.8), *ear, lift=0.4, cut=0.2, group="pad*"),
        ),
        snout("040302"),
    ]  # fmt: skip


def eniripsa_m():
    hair = "4f4131", "2f251c"
    return [
        *ears(SKIN, over=True),
        cap([(0, 6.0, 1), S(2.4, 9.6), S(5, 13.8), S(7, 18), S(8.4, 21, 1), S(11.4, 18.4), S(13.6, 14.6), *NAPE], *hair, out=(0.5, 1.0, 1.0), group="hair"),
        Line([(0, 6.0, 1), (6, 4.9, 1), (-5, 4.1, 1), (8, 3.0, 1), (-6, 2.2, 1), (0, 1.0, 1)], out=0.8),
        mane([(6, 1), (12, -1, 1), (14.6, -3.2), (17.3, -4.5, 1), (16, -1.2, 1), (20, -2.6), (26.3, -4.8, 1), (25.6, 2), (23.7, 7.5, 1), (26.4, 8.4, 1), (24, 13), (19.8, 15.4, 1), (21, 16.2, 1), (18, 17.8), (14.5, 17.9), (10, 10)], hair, 8.0, 7.0, bulge=0.5, dusk=1),
        *twin(
            Line([S(13, 5.4), S(14, 8), S(14.1, 10.8)], out=0.9),
            Lock([Q(15, 3, 5), Q(19, -0.6, 8.4), Q(22.4, -3.4, 9)], [4.0, 3.0, 1.4, 0], *hair, group="hair", crease=0.3, flat=0.5, cut=0.3),
            Lock([Q(16, 9, 6), Q(20, 9.2, 9), Q(24.4, 9.6, 9.4)], [3.4, 2.8, 1.4, 0], hair[1], None, group="hair", crease=0.3, flat=0.5),
        ),
    ]  # fmt: skip


# Ears of the Ecaflip F: the near one, the far one, then their inside.
CAT_EARS = (
    {
        "3": [(10.4, 5.8), (11, 1.6), (12.6, -0.8), (13.4, -2.6), (15, -2.6), (16.6, -0.8), (17.8, 2.4), (17.8, 5.2), (16.4, 7), (13.4, 7.2)],
        "2": [(13.4, 6.0), (13.7, 1.8), (15.6, -1.8), (18.0, -4.4), (19.5, -4.6), (20.6, -2.0), (21.0, 2.0), (20.2, 5.8), (18, 7.4), (15.2, 7.4)],
        "2b": [(16.4, 5.2), (16.7, 0.8), (18.5, -3.0), (20.9, -5.8), (22.3, -5.9), (23.2, -3.2), (23.3, 0.8), (22.4, 5.0), (20.3, 6.7), (17.8, 6.6)],
        "f": [(15.4, 0.8), (16.9, -3.2), (19.6, -6.0), (21.6, -7.2), (22.8, -6.6), (23.3, -3.0), (22.9, 1.4), (21.4, 5.4)],
        "4": [(5.0, 6.0), (5.3, 1.8), (7.0, -1.8), (9.2, -4.2), (10.6, -4.3), (11.9, -1.8), (12.7, 2.2), (12.1, 5.8), (9.8, 7.3), (6.8, 7.2)],
        "4b": [(1.5, 5.6), (1.5, 1.4), (3.0, -2.2), (5.0, -4.6), (6.5, -4.7), (7.9, -2.2), (8.9, 1.8), (8.3, 5.4), (6.0, 6.9), (3.2, 6.8)],
        "d": [(15.6, 4.4), (16.2, 0), (18.2, -3.4), (20.4, -5.4), (21.8, -5.4), (22.9, -2.8), (23, 1.2), (22, 5.0), (19.8, 6.4), (17.2, 6.2)],
    },
    {
        "3": [(11.6, -1.6), (12.6, -4.8), (13.8, -6.5), (15, -6.4), (16, -4.6), (16.6, -1.6)],
        "2": [(2.4, 2.0), (2.9, -2.4), (4.8, -5.7), (6.6, -7.4), (7.8, -7.1), (9.3, -4.6), (10.6, -1.0)],
        "2b": [(0.4, 4.4), (0.1, -0.6), (1.3, -4.7), (3.1, -7.1), (4.4, -7.1), (6.0, -4.6), (7.8, -0.4)],
        "4": [(14.4, -0.6), (16.1, -4.0), (18.6, -6.3), (20.2, -7.1), (21.3, -6.4), (21.5, -3), (20.4, 1.4)],
        "4b": [(16.4, 0.4), (18.1, -3.2), (20.6, -5.5), (22.4, -6.3), (23.5, -5.5), (23.7, -2), (22.4, 3.4)],
    },
    {
        ("near", "3"): [(12.4, 6.0), (13.0, 2.6), (14.8, 0), (16.2, 1.0), (17.2, 3.4), (16.2, 5.9), (14.2, 6.5)],
        ("near", "2"): [(15.2, 5.8), (15.5, 2.4), (17.0, -0.8), (18.9, -3.0), (19.7, -0.8), (19.9, 2.4), (19.1, 5.0), (17.4, 6.2)],
        ("near", "2b"): [(18.0, 5.0), (18.3, 1.4), (19.7, -1.8), (21.5, -4.2), (22.2, -2.2), (22.2, 1.0), (21.3, 4.2), (19.8, 5.4)],
        ("near", "f"): [(17.2, 1.4), (18.4, -2.4), (20.3, -4.7), (21.7, -5.7), (22.1, -2.8), (21.7, 1.0), (20.4, 4.6)],
        ("far", "3"): [(10, 0), (12.6, -5), (13.8, -7), (15, -7), (16.4, -5), (17, 0)],
        ("far", "2"): [(3.8, 2.0), (4.1, -2.0), (5.6, -4.7), (7.1, -6.0), (8.3, -4.0), (9.4, -0.6), (6.6, 1.6)],
        ("far", "2b"): [(1.5, 3.6), (1.3, -0.6), (2.4, -3.9), (3.8, -5.7), (5.0, -3.8), (6.4, -0.2), (4, 2.6)],
    },
)  # fmt: skip


def ecaflip_f():
    hair, light, ear = ("bc986c", "846030"), ("fdd095", "846030"), ("734d31", "503220")
    return [
        cap([(0, 11.6), (18, 11.4), S(5.9, 13.9, 1), S(6.2, 11.6, 1), S(7, 14, 1), (62, 14), (84, 16.4), (112, 17.4), (124, 16.4), (150, 16), (180, 16)], *hair, out=(2.2, 2.2, 2.6), group="hair", dusk=2,
            decor=[("fdd095", [(-180, 0, 1), (-180, 2.2, 1), (-90, 2.6), (-50, 3.0), (0, 3.6), (50, 3.0), (90, 2.6), (180, 2.2, 1), (180, 0, 1)])]),
        mane([(6, 4), (9, 2), (18, 2), (22.6, 5), (23, 9), (22.4, 14.6, 1), (17.4, 17.6), (14, 16), (8, 12)], hair, 9.6, 7.0, dusk=2),
        *twin(
            Line([S(11.5, 7), S(14.4, 12), S(17, 16.6)], out=2.2, only=("3", "2", "2b")),
            sidelock([Q(9.6, 10, 7.8), Q(10.6, 18, 9.2), Q(7.0, 23.8, 6.8)], [3.0, 3.2, 2.6, 0], hair, crease=0.4),
            sidelock([Q(13.4, 10, 8.4), Q(15, 16, 9.4), Q(14.4, 20.6, 8.2)], [2.4, 2.2, 1.6, 0], hair, crease=0.4),
        ),
        *cat_ears(*CAT_EARS,
            ear, closed=[("near", v) for v in ("3", "2", "2b", "4", "4b", "d")] + [("far", "d")], behind=[("far", v) for v in ("3", "2", "2b", "f", "4", "4b")] + [("near", "f")],
        ),
        snout("1b1008"),
        Ball(Q(21.4, 1.8), (2.4, 4.0, 3.6), "c8262a", "741113", glint="d95050", cut=0.0),
        *startail(-2.8, 0.4, light),
    ]  # fmt: skip


def ecaflip_m():
    fur = SKIN, SHADOW
    return [
        *tuft(fur, -0.2, 0.2),
        *cat_ears(
            {
                "3": [(12.4, 3.6), (15.4, 1.7), (18.8, 0.8), (21.5, 0.6), (22.2, 1.6), (21.5, 4.2), (19.8, 7.2)],
                "2": [(13.2, 5.0), (14.8, 1.5), (17.9, -0.8), (21.4, -2.6), (22.1, -2.4), (22.3, 0.8), (21.4, 4.4), (19.8, 8.0)],
                "2b": [(14.8, 3.2), (16.3, -0.4), (19.0, -2.9), (21.9, -4.7), (22.6, -4.5), (22.9, -1.2), (22.0, 3.2), (19.9, 7.8)],
                "f": [(14.2, 2.6), (15.6, -1.2), (18.1, -3.7), (20.4, -5.4), (21.0, -5.2), (21.4, -1.8), (21.0, 2.6), (19.8, 7.2)],
                "4": [(5.0, 5.4), (5.7, 2.2), (7.6, -0.3), (10.0, -2.0), (10.6, -1.9), (11.8, 0.8), (12.4, 4.2)],
                "4b": [(1.7, 6.4), (1.7, 2.4), (3.4, -0.6), (5.7, -2.3), (6.3, -2.2), (7.9, 0.4), (9.0, 4.0)],
                "d": [(14.8, 3.8), (16.0, 0.6), (18.5, -1.7), (20.9, -3.0), (21.5, -2.8), (21.8, 0.6), (20.6, 6.0)],
            },
            {
                "3": [(11.4, 0.6), (14.8, -2.6), (17.7, -4.7), (19.1, -4.7), (19.6, -2.6), (19.5, 1)],
                "2": [(5.0, 3.6), (5.9, -0.8), (7.8, -3.8), (9.9, -5.5), (10.5, -5.4), (11.8, -2.6), (13.2, 1.2)],
                "2b": [(2.5, 6.4), (2.3, 1.2), (3.3, -2.6), (5.3, -5.3), (5.9, -5.3), (7.7, -2.8), (9.8, 1.6)],
                "4": [(15.0, 2.0), (17.0, -1.4), (19.5, -3.6), (21.7, -4.7), (22.3, -4.5), (22.1, -1.0), (20.2, 4.4)],
                "4b": [(16.4, 3.4), (17.8, -0.2), (20.3, -2.5), (22.5, -3.8), (23.2, -3.6), (23.1, 0.0), (21.4, 5.8)],
            },
            {
                ("near", "3"): [(12.8, 6), (14.6, 4.4), (17.2, 3.5), (19.5, 2.8), (19.7, 5), (19.2, 7.4), (17.6, 8.5), (15, 8)],
                ("near", "2"): [(14.6, 6.6), (15.4, 3.4), (17.8, 0.9), (20.8, -0.8), (20.9, 2.0), (19.9, 4.9), (18.4, 7.5), (16.2, 7.9)],
                ("near", "2b"): [(16.3, 5.2), (17.0, 1.2), (19.1, -1.6), (21.4, -3.3), (21.8, -0.6), (20.9, 3.0), (19.2, 6.4), (17.6, 6.8)],
                ("near", "f"): [(15.8, 4.2), (16.6, 0.1), (18.4, -2.6), (20.2, -3.7), (20.4, -1.2), (20.0, 2.6), (18.7, 5.8), (17, 6)],
                ("far", "3"): [(10, 2), (14.4, -3), (17.6, -5.4), (19.4, -5.4), (20.4, -2.6), (20, 2)],
                ("far", "2"): [(6.5, 3.2), (6.9, -0.7), (8.4, -3.4), (9.9, -4.8), (11.0, -2.3), (12.0, 1.2), (9, 3)],
                ("far", "2b"): [(3.6, 5.2), (3.3, 1.0), (4.3, -2.3), (5.6, -4.3), (6.9, -2.2), (8.2, 1.6), (6, 4)],
            },
            fur, behind=[("far", v) for v in ("3", "2", "2b", "4")],
        ),
        snout("130b06"),
    ]  # fmt: skip


def brows(tones, light):
    """Ridges over the sockets of a skull: they rise from its outline.

    Each one starts with a step on the side of the nose, given from its top, then
    melts into the bone. A small light shines on it.
    """
    step = {
        "2": [[(4.8, -0.9, 1), (5.0, 0.4), (4.5, 1.6), (3.7, 2.7, 1)], [(7.0, -1.5, 1), (6.2, 0.0), (5.9, 1.8), (6.2, 3.7, 1)]],
        "2b": [[(6.9, -1.2, 1), (7.3, 0.4), (7.0, 2.0), (6.4, 3.2, 1)], [(10.6, -1.5, 1), (10.0, 0.0), (9.9, 1.8), (10.3, 3.7, 1)]],
        "f": [[(9.2, -1.4, 1), (9.7, 0.2), (9.5, 2.0), (8.9, 3.4, 1)]],
        "4": [[(6.6, -1.4, 1), (6.4, -0.4), (6.6, 0.4, 1)], [(2.8, 0.0, 1), (2.4, 1.2), (2.5, 2.2, 1)]],
        "4b": [[(7.8, -1.5, 1), (7.6, -0.6), (7.8, 0.2, 1)], [(2.9, 0.6, 1), (2.4, 1.9), (2.5, 3.1, 1)]],
    }  # fmt: skip
    rest = {
        "2": [[(2.6, 2.4), (1.5, 2.8), (1.6, 1.4), (2.8, -0.5)], [(9.0, 3.5), (12.4, 4.0), (13.7, 2.6), (13.1, 0.4), (11.4, -1.2), (9.0, -1.8)]],
        "2b": [[(4.4, 2.9), (2.8, 3.4), (3.1, 1.2), (4.3, -0.6)], [(13.0, 3.5), (16.0, 4.0), (16.9, 2.6), (16.2, 0.6), (14.6, -1.0), (12.4, -1.7)]],
        "f": [[(6.6, 3.2), (4.2, 3.9), (4.0, 1.8), (4.7, 0.1), (6.4, -1.2)]],
        "4": [[(9.0, 0.2), (11.2, -0.8), (10.0, -1.7), (8.2, -1.9)], [(5.0, 2.4), (7.4, 1.2), (8.2, 0.0), (6.6, -0.8), (4.6, -0.8)]],
        "4b": [[(9.6, 0.0), (11.6, -0.8), (10.8, -1.7), (9.2, -1.9)], [(4.6, 2.0), (7.2, 0.6), (8.2, -0.4), (6.8, -0.9), (4.8, -0.6)]],
    }  # fmt: skip
    spots = {"2": [(2.9, 0.6), (9.6, 0.4)], "2b": [(4.6, 0.6), (13.2, 0.4)], "f": [(6.4, 0.8), (15.9, 0.8)], "4": [(5.2, 0.5)], "4b": [(5.2, 0.5)]}  # fmt: skip
    more = {"group": "bone", "crease": None}
    turn = [np.pi * k / 4 for k in range(8)]
    out = []
    for view, places in step.items():
        ridges = list(zip(places, rest[view], strict=True))
        if view == "f":
            ridges.append(tuple(flank(q, view)[::-1] for q in ridges[0]))
        for front, back in ridges:
            middle = np.mean([k[0] for k in back])
            inner = [(x + 0.22 * (middle - x), y) for x, y, *_ in front[1:-1]]
            out.append(Drawn({view: [*front, *back]}, *tones, darks={view: [[*front, *inner[::-1]]]}, seams={view: [front]}, level=0.5, only=(view,), **more))  # fmt: skip
        for x, y in spots[view]:
            oval = [(x + 1.05 * np.cos(t), y + 0.7 * np.sin(t)) for t in turn]
            out.append(Drawn({view: oval}, light, level=0.6, only=(view,), **more))
    return out


def sram_f():
    hair, bone = ("fffff1", "a09c83"), ("6ea1ae", "577d8a")
    return [
        *ears(SKIN, over=True),
        *nape([(14, 8), (20.6, 7.4), (21.4, 9.8), (23.8, 11), (26.4, 12.4, 1), (23, 15.4), (18.9, 16.4, 1), (21, 17.9, 1), (17.6, 18.3), (14.6, 17.6), (12, 13)], hair),
        cap([(0, 7.6), S(4, 9), S(7.4, 10.6), S(8.8, 12.6), (80, 13.4), *NAPE], *hair, out=0.4, group="hair"),
        *twin(sidelock([Q(11, 9.4, 7.4), Q(11.6, 15, 8.6), Q(7.5, 20.6, 7.2)], [2.4, 2.6, 1.8, 0], hair)),
        Patch(
            [(-13, 9.2, 1), (0, 9.6), (13, 9.2, 1), (17, 7.0), (30, 5.0), (44, 5.4), (60, 7.0, 1), (78, 4.8), (92, 2.4), (100, 0, 1), (-100, 0, 1), (-92, 2.4), (-78, 4.8), (-60, 7.0, 1), (-44, 5.4), (-30, 5.0), (-17, 7.0)],
            *bone, out=0.9, decor=[("010102", spot(38, 3.4, 2.4, 1.7, 14)), ("010102", spot(-38, 3.4, 2.4, 1.7, -14))], group="bone",
            shades=[[(-14, 9.6), (0, 10), (14, 9.6), (18, 7.2), (12, 6.6), (0, 6.8), (-12, 6.6), (-18, 7.2)]],
        ),
        *brows(bone, "bad6db"),
        Line([(-5, 7.4), (-5, 9.3)], out=0.95), Line([(5, 7.4), (5, 9.3)], out=0.95),
        *twin(Ball(Q(16.0, -0.6, 1.6), 1.9, *bone, glint="bad6db", group="bead*")),
        Puff([(17.4, 0), (16.8, -4), (17.4, -8), (20, -12.2), (24, -14), (30, -14.2), (35, -13.4), (40.6, -11.4, 1), (35, -9.4), (30.6, -6.8, 1), (33.4, -5.9, 1), (27, -3), (21.8, 0.2), (19.6, 1.8)], *hair, thick=2.6, soft=2.4, bulge=0.4, dark_low=0.62,
             dark_in=[(17, -2.6), (20, -2.6), (23.6, -7.2), (28, -9), (41, -11.6, 1), (36, -4), (20, 4), (16, 1)], seams=[[(24.6, -5), (30.6, -6.8)]]),
    ]  # fmt: skip


def skullcap(edge, tones, low=((112, 17.8), (150, 18.6)), **more):
    """Back of a skull, behind the line which runs over its top."""
    half = [*(S(*q) for q in edge), *low]
    back = [(360 - a, y, *c) for a, y, *c in half[::-1]]
    return Patch([*half, *back, (270, 0, 1), (90, 0, 1)], *tones, **{"dusk": 1.0, "out": 0.1, **more})  # fmt: skip


def teeth():
    """Rounded teeth which hang below the jaw, from the furthest to the nearest."""
    hung = {
        "3": [(0.9, 18.2, 1.1, 2.6), (3.4, 19.4, 1.1, 2.6)],
        "2": [(1.6, 19.6, 1.0, 2.6), (3.9, 21.1, 1.3, 2.9), (6.9, 21.5, 1.4, 2.8), (10.0, 20.6, 1.3, 2.6)],
        "2b": [(4.4, 20.0, 1.2, 2.8), (7.2, 21.9, 1.4, 2.9), (10.6, 22.1, 1.4, 2.9), (13.8, 20.9, 1.3, 2.7)],
        "f": [(5.8, 19.6, 1.3, 2.7), (9.3, 21.2, 1.4, 3.0), (13.0, 21.2, 1.4, 3.0), (16.5, 19.6, 1.3, 2.7)],
        "4": [(1.4, 18.6, 1.2, 3.0), (3.4, 20.8, 1.3, 3.0)],
        "4b": [(2.6, 19.4, 1.2, 3.0), (5.2, 21.2, 1.3, 2.7)],
    }  # fmt: skip
    out = []
    for view, places in hung.items():
        # The jaw hides their root from behind.
        level = -3 if view in ("4", "4b") else 0.5
        for x, y, w, h in places:
            q = [(x - w * 0.92, y), (x - w, y + h * 0.55), (x - w * 0.62, y + h * 0.93), (x, y + h), (x + w * 0.62, y + h * 0.93), (x + w, y + h * 0.55), (x + w * 0.92, y)]  # fmt: skip
            out.append(Drawn({view: q}, SKIN, line=False, seams={view: [q]}, level=level, only=(view,)))  # fmt: skip
    return out


def sram_m():
    return [
        Patch([(-84, 0, 1), (-80, 3), (-62, 4.4), (-30, 6.2), (0, 8.4), (30, 6.2), (62, 4.4), (80, 3), (84, 0, 1)], "f6f1dc", None, line=False, out=0.02),
        skullcap([(9.2, 0.6), (10.4, 4), (10.1, 8), (8.9, 13), (9.5, 15.8), (11.6, 18.6), (12, 20)], ("8daea5", "536563")),
        *teeth(),
    ]  # fmt: skip


def feca_f():
    hair = "76f0dc", "43baa6"
    return [
        cap(
            [(0, 10.8, 1), (10, 8.6), S(3.4, 8.0, 1), S(5.4, 10.6), S(8.8, 14.2, 1), (76, 14.4), (98, 17.0), (120, 18.0), (150, 18.4), (180, 18.4)], *hair,
            far=[(0, 10.8, 1), (14, 9.0), (34, 8.0), (56, 11.0, 1), (76, 14.4), (98, 17.0), (120, 18.0), (150, 18.4), (180, 18.4)], out=(1.5, 2.8, 3.2), group="hair", dusk=2,
        ),
        mane([(4, 1), (7, -2.4), (12, -4), (17.6, -3.4), (21, 0), (24, 4), (24.6, 9), (24, 12.4), (18.6, 16.6, 1), (17, 19.2), (12, 21), (9.6, 21.4, 1), (9, 12)], hair, 10.2, 8.0, dusk=2),
        *twin(sidelock([Q(11, 9, 8.2), Q(12, 15, 9.6), Q(8.0, 21, 7.6)], [2.6, 3.0, 2.2, 0], hair, crease=0.15)),
        *twin(Line([S(13.8, 6), S(12.8, 13), S(10.4, 19.6)], out=2.2), Line([S(17.6, 5.4), S(18.4, 10), S(18, 14.6)], out=2.6)),
        Puff([(17.8, -2.4), (18.4, -6), (18.9, -9.2, 1), (19.5, -7.4), (20.3, -6.4, 1), (21.2, -9), (21.8, -13.4, 1), (24.4, -9.6), (26.4, -4.8), (25, -2.2), (22, 0), (19.4, 0.4)], *hair, thick=2.9, soft=2.4, bulge=0.4, dark_low=0.72, dark_in=[(19.6, -0.6), (22, -3.4), (23.4, -7), (22.6, -12, 1), (28, -5), (23, 2)]),
    ]  # fmt: skip


def feca_m():
    hair = "85b0a4", "417b80"
    spike = lambda *q, widths, **more: Lock([Q(*k) for k in q], widths, *hair, **{"group": "hair", "wide": (1, 0, 0), "crease": 0.3, "flat": 0.7, **more})  # fmt: skip
    return [
        *ears(SKIN, over=True),
        cap(
            [(0, 10.6), S(2, 11.2), S(4.8, 8.8, 1), S(5.8, 11.4), S(7.1, 14.2, 1), S(8.2, 11.6), S(9.9, 10.5, 1), S(10.6, 13), *NAPE], *hair,
            far=[(0, 10.6), (11, 12.8, 1), (24, 8.6, 1), (38, 10.4), (46, 12.6, 1), (56, 9.0, 1), (70, 12), *NAPE], out=(1.6, 1.8, 1.8), group="hair",
        ),
        Line([(20, 8.4), (24, 5.8), (34, 4.0)], out=2.0, only=("2", "2b", "f")),
        Line([(-24, 8.0), (-21, 5.8), (-12, 4.2)], out=2.0, only=("2", "2b", "f")),
        # The mass stays close to the skull: only the spikes rise, and they fan out.
        mane(
            [(3, 9), (-1, 11), (-2, 15.8, 1), (-3.3, 11), (-2.8, 6.4), (-0.8, 2.4), (3, -0.8), (9, -2.8), (16, -2.4), (21.4, 1), (24, 5), (23.8, 10.8, 1), (20, 13.2), (17.6, 14.6, 1), (21.4, 15.2, 1), (19, 17.2), (15, 17.4), (10, 13)],
            hair, 10.4, 8.0, bulge=0.8, dusk=-1),
        spike((6, 4, -5), (2.4, 0.4, -6.4), (-1.6, -2.4, -7.4), widths=[4.4, 3.4, 1.5, 0], wide=(0, 0, 1)),
        spike((8, 3, 0), (4.4, -2.6, 0.6), (3.4, -9.0, 2.0), widths=[7.4, 5.8, 2.6, 0], wide=(0, 0, 1), flat=0.8),
        *twin(
            sidelock([Q(12, 9, 7.4), Q(12.8, 15, 8.8), Q(10, 20.4, 7.4)], [2.0, 2.4, 1.7, 0], hair),
            spike((15, 3, 5), (18, -3.0, 7.6), (22.6, -6.4, 11.4), widths=[6.6, 5.2, 2.4, 0]),
            spike((18, 7, 7), (22, 3.8, 11), (27, 2.6, 14.4), widths=[5.8, 4.4, 2.0, 0]),
        ),
    ]  # fmt: skip


def wraps():
    """Edges of the bandages, laid out as the panels of a volleyball.

    A cube around the skull has three bands on each face, across those of the next
    face. All have one width, and none of their edges cross. One corner of the cube
    is the joint seen on the profile, behind the mask.
    """
    a = np.radians(57.8)
    side, back = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)])  # fmt: skip
    up, t = np.array([0, 1, 0]), np.linspace(-1, 1, 25)[:, None]
    faces = [(side, back, up), (-side, back, up), (back, up, side), (-back, up, side), (up, side, back)]  # fmt: skip
    lines = [middle + t * along + k * across for middle, along, across in faces for k in (-0.3, 0.3)]  # fmt: skip
    for one, two, along in ((side, back, up), (side, up, back), (back, up, side)):
        lines += [i * one + j * two + t * along for i in (-1, 1) for j in (-1, 1)]
    out = []
    for q in lines:
        f, high, n = (q / np.linalg.norm(q, axis=1)[:, None]).T
        az = np.unwrap(np.degrees(np.arctan2(n, f)) % 360, period=360)
        # The mask covers the front, and the chin has none.
        bare = np.cos(np.radians(az - 187)) > np.cos(np.radians(140))
        if bare.sum() > 2:
            line = np.c_[az, 11.3 * (1 - high)][bare]
            out.append(Line([tuple(k) for k in line], "85857ac0", width=8, out=0.0))
    return out


BANDAGE = "e0e2d9", "a9a99d"
METAL = "a1abc4", "606676"


def xelor_f():
    edge = [
        (0, 18.8),
        S(4, 20.2),
        S(8, 20.4),
        S(10.4, 18.8, 1),
        S(8.4, 15.6),
        S(8.0, 11),
        S(9.6, 7.2),
        S(13, 5.0),
        S(17.8, 6.2, 1),
        (180, 3.8),
    ]
    dark = [
        (0, 9.0),
        S(3.6, 9.2),
        S(4.6, 6.6),
        S(7, 4.6),
        S(12, 3.4),
        S(17.6, 4.8),
        (180, 3.0),
    ]
    both = lambda q: [*[(-a, *r) for a, *r in q[::-1] if a > 0], *q]
    side = [(18.0, 3.4, 1), (18.2, 10), (18.2, 19.2, 1), (20.0, 15.8), (20.9, 10.4), (20.6, 6.4), (19.2, 3.4, 1)]  # fmt: skip
    face = [(18.4, 3.6, 1), (19.0, 9), (19.6, 18.6, 1), (20.6, 13.6), (20.5, 8.2), (19.4, 4.2, 1)]  # fmt: skip
    # Seen from the front, it stays straight: no point near the top of the skull.
    stripe = [(22, 8.0), (26, 4.8), (33, 3.2), (48, 2.0), (70, 1.45), (92, 1.6), (108, 2.3), (120, 3.4)]  # fmt: skip
    return [
        cap([(0, 22.6, 1), (180, 22.6, 1)], *BANDAGE, dusk=1.0, out=0.05),
        *wraps(),
        # Two loose ends on each side, held under the mask. The wide one hangs to
        # the jaw, the other one opens behind it. Both are cut to a point.
        *twin(
            Lock([Q(18.4, 6.0, 3.4), Q(23.0, 7.4, 5.2), Q(21.4, 13.6, 5.6)], [0.9, 1.9, 1.5, 0], *BANDAGE, flat=0.25, wide=(1, 0, 0), group="end*", cut=0.3),
            Veil(
                [near(86, 2.6, 0.6), near(104, 3.2, 0.6), near(126, 3.8, 0.6)],
                [(86, Q(13.6, 19.8, 8.8), 1), (104, Q(16.8, 17.2, 8.6), 0), (126, Q(19.8, 13.8, 7.0), 1)],
                *BANDAGE, group="strip*", bow=0.9, level=0.4, only=("3", "2", "4", "4b", "d")),
        ),
        # Seen almost from its edge, the wide one is a mere blade on the side.
        *(Drawn({view: q}, BANDAGE[0], level=0.4, only=(view,)) for view, q in (("2b", side), ("f", face), ("f", flank(face, "f")))),
        cap(edge, *METAL, dusk=None, out=0.3, lift=0.2, shades=[[(-180, 23, 1), *both(dark), (180, 23, 1)]]),
        *twin(Line(stripe, "3d3d3cff", width=26, out=0.35, lift=0.3)),
        Lock([Q(17.8, 4.2), Q(20.6, 3.6), Q(23, 2.4)], [0.9, 1.1, 1.0], "959287", "777671", flat=0.7),
        Puff([(21.4, 1.2), (22.2, -1.4), (24, -2.6), (25.6, -2.7), (26.4, -4.6), (28, -4.7), (28, -3.4), (27.2, -1.7), (28.6, -0.8), (30.2, -2.1), (31.4, -1.2), (30.6, 0.2), (29, 0.9), (29, 2.0), (30.8, 2.6), (30.8, 3.8), (28.6, 3.5), (27, 4.8), (24.4, 5), (22.2, 3.8)], *METAL, hole=(25.2, 1.2, 2.2), thick=0.8, soft=0.6, spread=0.62, group="key", fall=(0, 0.3), lift=1),
    ]  # fmt: skip


def xelor_m():
    edge = [
        (0, 18.8),
        S(4, 20.2),
        S(7.6, 21.2),
        S(11.6, 18.8, 1),
        S(9.4, 16.4),
        S(9.4, 15.6, 1),
        S(15, 14.4, 1),
        S(14.8, 11.8, 1),
        S(8.6, 12.8, 1),
        S(9.2, 9),
        S(10.7, 6.6, 1),
        S(10.8, 4.2),
        S(9.8, 0.8),
    ]
    far = [(-a, *r) for a, *r in edge[::-1] if a > 0]
    dark = [S(9.8, 4.6), S(6.8, 5.4), S(4.4, 6.6), S(3.4, 9.2), (0, 9.0)]
    low = [*[(a, *r) for a, *r in dark], *[(-a, *r) for a, *r in dark[::-1] if a > 0]]
    return [
        cap([(0, 22.6, 1), (180, 22.6, 1)], *BANDAGE, dusk=1.0, out=0.05),
        *wraps(),
        Patch([*far, *edge, (76, 0, 1), (-76, 0, 1)], *METAL, out=0.3, shades=[[*low, (-130, 6, 1), (-130, 23, 1), (130, 23, 1), (130, 6, 1)]]),
        *twin(Line([S(4.6, 9.6), S(5.4, 7), S(6.4, 5.2)], "3d3d3cff", width=30, out=0.35), Line([S(7.4, 14.9), S(10, 14.5), S(13, 13.8)], "3d3d3cff", width=26, out=0.35)),
    ]  # fmt: skip


def beads(tone, y=20.4):
    c = Q(7.4, y + 0.6, 6.6)
    return twin(Ball(c, 1.75, tone, None, glint="8d8d8d", group="bead*", lift=0.8))


def enutrof_m():
    hair = "fdfed6", "d5d3a4"
    more = {"group": "hair*", "flat": 0.4, "crease": 0.35, "cut": 0.45}
    beard = {"group": "beard", "crease": 0.2}
    return [
        *ears(SKIN, over=5),
        *twin(
            Lock([P(96, 9) + [0.4, 0, -1], Q(17, 4.6, 9.6), Q(21.8, 0.4, 12)], [3.4, 3.4, 2.0, 0], *hair, **more),
            Lock([P(100, 11) + [0.4, 0, -1], Q(19, 8, 10), Q(24, 5.4, 12.4)], [3.6, 3.2, 1.8, 0], *hair, **more),
            Lock([P(104, 13) + [0.4, 0, -1], Q(19, 12.4, 9.4), Q(24.6, 13.2, 11.4)], [3.4, 2.8, 1.6, 0], *hair, **more),
            Lock([P(106, 14) + [0.4, 0, -1], Q(18, 16, 8.4), Q(15, 19.6, 8.0)], [3.0, 2.8, 1.6, 0], *hair, **more),
            Patch([F(12.0, 15.8), F(15, 15.0), F(18.6, 13.6, 1), F(17.4, 12.2), F(17.6, 8.6, 1), F(15.4, 11.6), F(13.8, 6.8, 1), F(12.7, 11.4), F(11.6, 13.4)], *hair, out=0.25, group="brow*"),
        ),
        Puff([(2.0, 18.8), (0.8, 21), (-0.2, 24.4, 1), (3.0, 23.6, 1), (4.0, 26.2, 1), (6.4, 24, 1), (8.6, 25.2, 1), (8.6, 21.4), (6, 19.6)], *hair, thick=5.0, soft=2.4, bulge=0.5, fall=(0, 0.2), **beard),
        *twin(
            Lock([P(2, 18.9, 0.8), P(26, 19.0, 1.2), P(52, 19.9, 0.9)], [1.2, 1.7, 1.2], *hair, flat=0.6, lift=2, **beard),
            Lock([Q(7.6, 21.6, 6.8), Q(9.8, 23.4, 8.6), Q(8.4, 27, 8.4)], [1.2, 1.9, 1.2, 0], *hair, group="end*", wide=(1, 0, 0.6), cut=0.3),
        ),
        *beads(BLACK),
    ]  # fmt: skip


def kriss():
    hair, band = ("f7da9c", "cdae75"), ("9b0d0b", "5c0605")
    low = [(0, 9.0), (20, 9.6), S(7, 13.0), S(12, 13.7), (120, 13.0), (180, 13.0, 1)]
    top = [(0, 4.0), (20, 4.4), S(8, 6.9), S(12, 8.4), (120, 8.0), (180, 8.6, 1)]
    mid = [(0, 7.6), (20, 8.2), S(7, 11.6), S(12, 12.3), (120, 11.6), (180, 11.8, 1)]

    def round_(q):
        return [*[(-a, *r) for a, *r in q[::-1] if a > 0], *q]

    strip = lambda a, b: [*round_(a), *[(x, *r) for x, *r in round_(b)[::-1]]]
    # Three tall spikes on the profile. The two lower ones exist on both sides.
    crest = {
        "3": [(1, 6), (3, 0), (8, -6.6), (15, -10.4), (22.9, -10.9, 1), (20, -6.2), (17.3, -1.7, 1), (22.4, -2.6), (27.4, -2.1), (30.5, -0.5, 1), (26, 3), (21.1, 5.9, 1), (21, 10), (12, 9)],
        "2": [(1.2, 6), (2.4, 1), (6.6, -6.2), (13, -10.8), (20.6, -12.2, 1), (18.2, -7.2), (16.0, -2.8, 1), (20.6, -4.2), (25, -3.9), (28.8, -1.8, 1), (24.4, 1.8), (20.2, 4.6, 1), (20.6, 9), (10, 9), (2, 7)],
        "2b": [(2.8, 7), (1.6, 2.4), (-0.8, -3.0, 1), (2.8, -3.0), (5.6, -3.4, 1), (8.2, -8.0), (12.4, -11.6), (18.2, -13.8, 1), (17.2, -8.8), (15.8, -4.2, 1), (19.8, -5.4), (23.4, -5.2), (27.2, -3.6, 1), (23.4, 0.6), (20.4, 3.6, 1), (20.4, 9), (10, 9)],
        "f": [(2.8, 8), (2.2, 5.4, 1), (-0.2, 2.0), (-2.2, -3.4, 1), (2.0, -3.6), (5.6, -4.8, 1), (6.8, -9.4), (12.2, -14.2, 1), (15.0, -9.8), (16.8, -5.0, 1), (20.4, -4.4), (24.6, -3.8, 1), (22.4, 1.6), (20.1, 5.2, 1), (19.6, 8), (11, 8.6)],
        "4": [(1.2, 8), (1.6, 3.6), (3.8, -2), (8.2, -6.6), (13.4, -8.8), (20.6, -10, 1), (19.2, -5.6), (17.8, -1.8, 1), (22.4, -1.8), (26.4, 0), (30, 4.2, 1), (25, 5.8), (22, 7.8, 1), (25.4, 11), (26.8, 15.2), (26.4, 21, 1), (22.2, 18), (18.6, 17.6, 1), (17.6, 20), (14.6, 22.4, 1), (13.4, 17.6), (11.4, 13.2), (7.6, 9.4)],
        "4b": [(2, 8), (2.4, 3.6), (4.4, -1.6), (8, -6.2), (11.8, -8.6), (17.2, -10.6, 1), (17.4, -6), (17.4, -2, 1), (21.8, -2), (25.4, 0), (28.8, 3.8, 1), (24.8, 6), (22.6, 8, 1), (25.2, 11.6), (26.2, 15.4), (25.8, 20.2, 1), (21.8, 17.6), (18.8, 17.6, 1), (17.2, 20.4), (14.2, 22.6, 1), (12.2, 19), (10.6, 16.4, 1), (9, 18), (5.8, 19.2, 1), (6.2, 14.4), (4.8, 10.4)],
        "d": [(0.8, 8.6), (-0.4, 5.8), (-2.8, 2.2, 1), (2, -1), (5.8, -1.8, 1), (7, -5.8), (11.8, -9.8, 1), (15.6, -5.8), (17, -1.8, 1), (20.8, -1), (25.4, 2.2, 1), (23.0, 5.8), (21.9, 8.6, 1), (23.2, 12), (23.2, 18.6, 1), (19.4, 16.6), (16.2, 16.6, 1), (14.6, 19.6), (11.2, 22.6, 1), (8.2, 19.6), (6.6, 16.6, 1), (3.4, 16.6), (-0.4, 18.6, 1), (-0.4, 12)],
    }  # fmt: skip
    night = {
        "3": [[(10.4, 0.8), (15, -6), (22.6, -10.2, 1), (20, -5), (17.3, -1.7)], [(12.6, 8), (18, 2.6), (30, 0, 1), (26, 3.4), (21, 7)]],
        "2": [[(9.8, 0.6), (13.6, -5.6), (20.8, -12, 1), (19.4, -6), (15.8, -2.4)], [(11, 9), (16, 2.6), (22, -0.6), (28.8, -1.6, 1), (25, 3), (21, 9.4)]],
        "2b": [[(10.8, -1.6), (13, -8), (18.2, -13.8, 1), (18.4, -8), (15.6, -3.8)], [(12.6, 8.6), (16.6, 1.6), (21.6, -1.8), (27.2, -3.4, 1), (24, 2), (20.6, 9.4)], [(4, 3), (2, -0.6), (-0.8, -3, 1), (-1, 1), (2.6, 6)]],
        "f": [[(12.4, -4), (13.4, -9.4), (12.2, -14.2, 1), (16.6, -9.6), (16.8, -4.6)], [(16.4, 8), (18.6, 0.6), (24.6, -3.6, 1), (23.6, 2), (20.2, 8)], [(4.8, 4.6), (2.2, 0), (-2.2, -3.4, 1), (-1.8, 1.6), (2.2, 8)]],
        "4": [[(9.6, 0.2), (14.6, -4), (20.6, -9.8, 1), (20, -4), (17.6, -1.4)], [(13.8, 7.6), (20, 2.6), (30, 4.4, 1), (25.4, 7), (21.6, 8)], [(9, 11), (16, 10.6), (22.4, 13), (26.4, 21, 1), (22, 20), (14.6, 24, 1), (11, 17)]],
        "4b": [[(9.6, -0.6), (13.6, -4.6), (17.2, -10.4, 1), (18.6, -4.8), (17, -1.6)], [(14.2, 7), (20, 2.4), (28.8, 4, 1), (25, 7), (22.2, 8.2)], [(5, 13), (12, 12), (20, 12.4), (25.8, 20.2, 1), (22, 20), (14.2, 24, 1), (10, 19), (5.8, 20, 1)]],
        "d": [[(12, -2.4), (13.2, -6), (11.8, -9.6, 1), (17, -6), (17.2, -1.4)], [(16, 6), (20, 2.4), (25.4, 2.4, 1), (23, 7), (20, 8.4)], [(6.8, 6), (2.6, 2.6), (-2.8, 2.4, 1), (-0.4, 7), (2.4, 8.4)], [(1, 13.4), (7, 12.4), (11.2, 14), (15.6, 12.4), (21.8, 13.4), (23.4, 19, 1), (18, 19), (11.2, 24, 1), (4, 19), (-0.6, 19, 1)]],
    }  # fmt: skip
    folds = {
        "2": [[(8.8, 1.2), (12.4, -2), (16.0, -2.8)], [(15, 6.6), (17.8, 5), (20.2, 4.6)], [(3.2, 5), (4.2, 1.8), (6.6, 0.4)]],
        "2b": [[(5.6, -3.4), (5.4, -1.2), (6.2, 0.8)], [(11, -0.6), (13.2, -3), (15.8, -4.2)], [(16.2, 5.8), (18.2, 4.2), (20.4, 3.6)]],
        "f": [[(5.6, -4.8), (5.4, -2), (6.4, 0.2)], [(16.8, -5), (16.6, -2), (15.4, 0)]],
        "4": [[(11, 0.8), (14.6, -1.4), (17.8, -1.8)], [(15.6, 9.4), (19, 8), (22, 7.8)], [(16.8, 13), (18, 15), (18.6, 17.6)]],
        "4b": [[(11.2, 0.2), (14.6, -1.8), (17.4, -2)], [(16.6, 9.8), (19.6, 8.2), (22.6, 8)], [(17.6, 13), (18.4, 15.2), (18.8, 17.6)], [(9.6, 12.8), (10, 14.6), (10.6, 16.4)]],
        "d": [[(5.8, -1.8), (6, 0.6), (7.4, 2.6)], [(17, -1.8), (16.8, 0.6), (15.4, 2.6)], [(16.8, 13), (16.4, 14.8), (16.2, 16.6)], [(6, 13), (6.4, 14.8), (6.6, 16.6)]],
    }  # fmt: skip
    low_spikes = {
        "3": [(16, 7), (21, 5.8), (25.4, 7.8), (28, 12.4), (28, 17.4, 1), (24, 15.2), (19.6, 13.2)],
        "2": [(17, 6), (21, 5), (24.6, 7.4), (26.8, 11.4), (26.8, 17.4, 1), (23, 14.6), (18.4, 12.6)],
        "2b": [(17, 6), (21, 4), (24, 6.6), (25.6, 10.4), (25.8, 16.4, 1), (22, 14), (17.6, 13)],
        "f": [(15, 6), (20.2, 5), (22.6, 8.6), (23.6, 14.4, 1), (20, 13.6), (15, 13), (7, 13), (2.4, 13.6), (-1.2, 14.4, 1), (-0.2, 8.6), (2.2, 5), (7, 6)],
    }  # fmt: skip
    rim = {
        "3": [[(16, 8), (21, 6.8), (25, 9), (27.2, 13), (27.6, 18, 1), (22, 16), (18, 14)]],
        "2": [[(16, 9), (22, 8.6), (25, 12), (26.6, 18, 1), (22, 16), (16, 14)]],
        "2b": [[(16, 8), (21.4, 7.6), (24, 11), (25.6, 17, 1), (21, 15), (16, 14)]],
        "f": [[(16, 7), (20.4, 8), (22.2, 11), (23.6, 14.8, 1), (18, 15), (14, 13)], [(6.4, 7), (2, 8), (0.2, 11), (-1.2, 14.8, 1), (4.4, 15), (8.4, 13)]],
    }  # fmt: skip
    front, back = ("2", "2b", "f"), ("4", "4b", "d")
    tufts = {
        "3": [(0.4, 5.6), (-0.6, 1.2), (-0.6, -2, 1), (0.8, 0), (1.5, 1.2, 1), (2, 0.4), (2.3, -1.2, 1), (2.9, 2), (2.8, 6)],
        "2": [(0.8, 5.2), (0.4, 1), (0.8, -2.6, 1), (2.2, 0), (2.9, 2.4, 1), (3.4, 0.6), (4.6, -1.6, 1), (5, 2), (5.2, 6), (3, 6)],
        "2b": [(4.4, 6), (4.6, 2), (5.6, -1.6, 1), (7, 1), (7.8, 3, 1), (8.6, 0.8), (10.2, -1.2, 1), (10.5, 2.4), (10.2, 6)],
        "f": [(7.0, 6), (7.2, 2), (8.4, -1.4, 1), (9.7, 1.2), (10.5, 3, 1), (11.5, 0.8), (13.2, -1.6, 1), (13.5, 2.2), (13.0, 6)],
    }  # fmt: skip
    return [
        *ears(SKIN),
        Drawn(low_spikes, *hair, darks=rim, level=-3),
        Drawn(crest, *hair, darks=night, seams=folds, level=dict.fromkeys(("3", *front), 0.2) | dict.fromkeys(back, 0.6)),
        Drawn(tufts, hair[0], level=0.25),
        *twin(sidelock([Q(13.2, 13.0, 7.6), Q(13.5, 16.4, 8.6), Q(12.4, 19.6, 7.8)], [1.3, 1.4, 0.9, 0], hair, group="side*", under=True, cut=None)),
        Patch(strip(low, top), *band, out=0.7, lift=0.1, shades=[strip([(a, y + 0.8, *c) for a, y, *c in low], mid)]),
    ]  # fmt: skip


def goultard():
    hair = "ff9b00", "d66a00"
    return [
        *ears(SKIN),
        cap([(0, 3.2), S(6, 4.0), S(8, 4.2), S(10, 6), S(12, 10), S(13.2, 14.2, 1), (110, 12.6), (140, 12.0), (180, 12.0)], *hair, out=(0.4, 1.0, 1.0), group="hair", dusk=-3),
        mane([(6.8, 5), (6.6, -4), (6.8, -9.2), (11, -12), (17, -12.6), (23, -11.4), (28.5, -7.8), (31.4, -2), (31.8, 3), (30.6, 8), (28.6, 10.6), (24, 13.6), (19, 14.6), (13.7, 14.4), (9, 10)], hair, 11.0, 10.0, dusk=-3),
        *twin(Lock([Q(10.4, 5.6, 7.2), Q(10.6, 13, 9.0), Q(12.6, 21.6, 8.0)], [2.0, 2.5, 2.6, 2.4], *hair, wide=(1, 0, 0), side=(-1, 0, 0), flat=0.4, cut=0.25, group="plank*", lift=0.5)),
        Puff([(5.2, -14.2, 1), (6.5, -9), (7, -2), (6.6, 4), (5, 7.6), (2.6, 8.8), (0, 7.8), (-1.9, 3), (-1.8, -2), (0, -8), (2.6, -11.8)], *hair, thick=3.6, soft=3.4, bulge=0.6, group="lock", dark_low=0.74, dark_in=[(-3, 2.4), (1, 4.2), (7.4, 3.4), (7, 10), (-2, 10)], seams=[[(6.0, -9.6), (6.4, -4), (6.2, 2)]]),
        Veil(
            [around(a, y, r) for a, y, r in ((-88, 17.0, 6.6), (-50, 19.4, 6.8), (0, 20.6, 7.2), (50, 19.4, 6.8), (88, 17.0, 6.6))],
            [around(a, y, r, 1) for a, y, r in ((-88, 23.0, 7.4), (-70, 24.6, 8.0), (-60, 22.8, 7.8), (-52, 25.8, 8.4), (-22, 26.8, 9.6), (-14, 24.0, 9.2), (-6, 27.2, 10.2), (22, 26.8, 9.6), (30, 23.8, 9.0), (38, 26.2, 9.0), (62, 25.0, 8.2), (70, 22.8, 7.6), (88, 23.4, 7.4))],
            *hair, group="beard", behind=True, level=-2, low=0.66, bow=0.4),
        Ball(Q(27, 12.6), (3.4, 2.7, 2.8), BLACK, None),
        Puff([(24, 14.4), (21.4, 19), (20.8, 24.2, 1), (24, 27.2, 1), (28, 25, 1), (29.4, 28.6, 1), (34, 28.6), (38, 25.4, 1), (36.4, 19.4, 1), (39.4, 17.6, 1), (39.4, 14.8), (38.2, 12, 1), (32.4, 10.3), (29, 10.6)], *hair, thick=4.0, soft=3.2, bulge=0.5, group="tail", fall=(0.0, 0.2), seams=[[(27, 16), (28.4, 20), (28, 25)]]),
    ]  # fmt: skip


def amalia():
    hair = "b9c455", "6c7a2b"
    back = [(80, 14.6), (98, 17.0), (120, 18.0), (150, 18.6), (180, 18.8)]
    return [
        cap(
            [(0, 11.4), S(2, 10.2), S(6, 7.2), S(9.4, 5.7, 1), S(11, 8.6, 1), S(10.8, 12), *back], *hair,
            far=[(0, 11.4), (14, 12.8, 1), (30, 9.0, 1), (50, 9.0), (64, 11.4), *back], out=(1.0, 1.6, 2.4), group="hair", dusk=0,
        ),
        mane([(6, -1), (9, -2.9), (14, -2), (20, 1.5), (23.6, 8), (26.3, 10, 1), (23.6, 14.5), (18.5, 19.4), (12.6, 21.2, 1), (9, 16)], hair, 9.0, 7.0, bulge=0.8, dusk=0),
        Line([S(2.4, 6.6), S(4.6, 2.4), S(8.4, -1)], "6c7a2bb0", out=1.6),
        *twin(sidelock([Q(12, 9, 8.0), Q(12.4, 16, 9.0), Q(7.8, 22, 6.8)], [2.0, 2.4, 1.7, 0], hair)),
        *flower(18.0, 4.4, 8.8),
    ]  # fmt: skip


def ruel():
    hair = "fdfcdc", "e0dab2"
    return [
        *ears(SKIN),
        *twin(
            Patch([F(12.2, 15.8), F(15.4, 14.8), F(18.9, 13.4, 1), F(18.4, 11.2, 1), F(15.4, 8.2, 1), F(12.6, 10.6, 1)], *hair, out=0.25, group="brow*"),
            Line([F(14.2, 11), F(14.6, 13.6)], "8f8b66ff", out=0.3), Line([F(16.2, 11), F(17, 13)], "8f8b66ff", out=0.3),
            Lock([P(2, 18.8, 0.8), P(26, 18.8, 1.2), P(52, 19.9, 0.9)], [1.3, 1.9, 1.3], *hair, flat=0.6, lift=2, group="beard", crease=0.2),
            Lock([Q(8, 21.8, 6.8), Q(11, 23.6, 8.8), Q(9.8, 26.8, 9.0)], [1.4, 2.3, 1.6, 0], *hair, group="end*", wide=(1, 0, 0.6), cut=0.3),
        ),
        Puff([(2.0, 18.8), (0.4, 21), (-1.6, 23.2, 1), (1.0, 23.6, 1), (0.6, 26, 1), (3.4, 24.8, 1), (5.4, 25.4, 1), (7.6, 23.4), (6, 19.6)], *hair, thick=4.6, soft=2.4, bulge=0.5, fall=(0, 0.2), group="beard", crease=0.2),
        *beads("2b0a08"),
        Ball(Q(22.8, 7.0), (3.4, 4.0, 3.8), "7a0f0e", "560807", glint="b22020", cut=0.1),
        Puff([(23, 3), (25.6, 1.1), (28.6, 1), (31, 2.4), (32, 1, 1), (32.4, 4), (30.6, 8), (25.6, 10.2), (23, 9.6)], *hair, thick=3.6, soft=3.2, bulge=0.8, fall=(0, 0.3), group="tail", dark_low=0.6),
    ]  # fmt: skip


def kabrok():
    fur, steel = ("fff9e3", "dcd2b4"), ("d0cbbb", "aea893")
    # Hair of the nape, from one ear to the other, cut in wide points.
    root = [near(98, 14.6, 0.25), near(106, 11.4, 0.25), near(126, 9.2, 0.25), near(150, 8.0, 0.25), near(180, 7.6, 0.25)]  # fmt: skip
    tips = [around(98, 17.4, 10.6, 1), around(110, 21.6, 14.8, 1), around(126, 17.4, 13.6, 1), around(146, 16.6, 19.0, 1), around(160, 17.6, 13.4, 1), around(180, 21.0, 14.6, 1)]  # fmt: skip
    # The beard starts under the jaw and spreads downwards in straight strands.
    jaw = [around(a, y, r) for a, y, r in ((-84, 16.6, 7.6), (-60, 18.6, 7.4), (-30, 20.4, 7.4), (0, 21.0, 7.8), (30, 20.4, 7.4), (60, 18.6, 7.4), (84, 16.6, 7.6))]  # fmt: skip
    hem = [around(a, y, r, 1) for a, y, r in ((-84, 22.4, 8.8), (-66, 24.4, 9.6), (-58, 22.6, 9.2), (-52, 25.8, 10.4), (-22, 27.0, 12.2), (-14, 24.6, 11.6), (-8, 27.2, 12.8), (24, 26.8, 12.2), (32, 24.2, 11), (38, 26.4, 11.2), (62, 24.8, 9.8), (84, 22.4, 8.8))]  # fmt: skip
    folds = [(a, 0.15, 0.94) for a in (-37, 8, 50)]
    flap = [P(98, 11.0) + [0.6, 0, -1.2], Q(16.6, 14.0, 9.8), Q(17.8, 18.8, 11.4)]
    return [
        *(Veil(round_edge(root), round_edge(tips), *fur, group="mane", low=0.62, bow=1.0, folds=[(a, 0.45, 0.97) for a in (126, 160, 200, 234)], **more) for more in ({"behind": True, "level": -5, "lit": 0.0, "rim": False, "only": ("3", "2", "2b", "f")}, {"only": ("4", "4b", "d")})),
        Veil(jaw, hem, *steel, behind=True, level=-2, low=0.68, bow=0.6, folds=folds),
        *twin(
            Lock(flap, [2.6, 2.9, 1.8, 0], SKIN, None, wide=(1, 0, 0.2), flat=0.4, group="flap*", open=0.0, only=("3", "2", "2b", "f")),
            Lock(flap, [2.4, 2.8, 1.8, 0], SKIN, None, wide=(1, 0, 0.2), flat=0.4, group="flap*", lift=6, only=("4b", "d")),
            Ball(P(30, 6.0, 0.0), (1.7, 2.2, 1.8), "ecdca4", "d6c27f", group="bud*", lift=2),
            Line([S(13.6, 12.1), S(14.6, 11.4), S(15.7, 11.8)], only=("3", "2")),
        ),
        Lock(flap, [2.4, 2.8, 1.8, 0], SKIN, None, wide=(1, 0, 0.2), flat=0.4, lift=6, only=("4",)),
    ]  # fmt: skip


def jack():
    red = "8c0f0c", "5f0706"
    # Raised collar of the cape, open in front. Each side ends in three points.
    neck = [around(a, y, r) for a, y, r in ((58, 20.2, 3.0), (90, 20.6, 3.4), (120, 21.2, 4.6), (150, 21.4, 5.8), (180, 21.4, 6.4))]  # fmt: skip
    edge = [
        around(58, 19.6, 4.0), around(84, 19.0, 9.0), around(104, 18.0, 16.0), around(112, 17.4, 20.4, 1), around(115, 15.6, 17.4, 1),
        around(120, 11.0, 18.2), around(125, 6.8, 18.6, 1), around(132, 8.8, 14.2, 1), around(140, 4.0, 13.4, 1), around(156, 9.0, 13.2), around(180, 12.8, 13.0, 1),
    ]  # fmt: skip
    return [
        Patch([(-84, 0, 1), (-80, 3), (-62, 4.0), (-30, 5.8), (0, 8.0), (30, 5.8), (62, 4.0), (80, 3), (84, 0, 1)], "f3f3f0", None, line=False, out=0.02),
        skullcap([(8.9, 0.4), (10.2, 4.2), (10, 9), (9.0, 13), (9.4, 16), (11.4, 18.8), (12, 20)], ("f7f8fd", "cfd2dc")),
        *teeth(),
        *(Veil(round_edge(neck), round_edge(edge), *red, group="collar", lit=0.72, **more) for more in ({"behind": True, "level": -5, "low": 0.0, "rim": False, "only": ("3", "2", "2b", "f")}, {"dusk": 6, "folds": [(180, 0.1, 0.92)], "only": ("4", "4b", "d")})),
    ]  # fmt: skip


def roublard():
    cloth = "352e21", "1e1810"
    edge = [(0, 17.4), S(5, 19.8), S(9, 20.0), (100, 18.9), (140, 19.6), (180, 19.8)]
    # The hood is plain but around the ears, which it leaves in sight.
    hollow = [S(18.4, 10.8), S(16.3, 10.5), S(13.9, 12.2), S(12.4, 14.4), S(12.0, 18.7), S(14.0, 18.3), S(17.8, 16.4)]  # fmt: skip
    other = [(-az, *rest) for az, *rest in hollow[::-1]]
    front, back = ("3", "2", "2b", "f"), ("4", "4b", "d")
    return [
        cap(edge, *cloth, dusk=None, shades=[hollow, other], only=front),
        cap(edge, *cloth, out=0.4, only=back),
        *ears(EARED, over=True),
        *earrings(13.6, 18.9),
        # The tail comes straight out of the hood: a blade over a hollow lobe.
        Puff([(25.3, 1.2), (26.0, 4.1), (25.3, 7.1, 1), (22.6, 5.3), (18.9, 4.5), (17.2, 2.6)], "0b0906", None, thick=2.0, soft=1.8, bulge=0.3, group="tail", lift=-1.5),
        Puff([(15.8, 2.2), (18.6, -2.2), (21.7, -6.0), (25.4, -4.9), (29.1, -2.4), (32.9, 1.2, 1), (28.8, 1.2), (25.3, 1.5), (21.5, 2.7), (18.2, 4.0)], *cloth, thick=3.0, soft=2.6, bulge=0.4, group="tail", crease=0.0, waist=[(-6, 0.75), (4, 1.0)], dark_low=0.6, dark_in=[(15.8, 2.0, 1), (19.4, 0.8), (23.2, -1.7, 1), (22.6, 0.7), (21.2, 2.7), (18.2, 4.4, 1)]),
    ]  # fmt: skip


def roublarde():
    cloth, gold = ("352e21", "231d12"), ("f7d70f", "c9a80a")
    return [
        cap([(0, 17.4), S(5, 19.6), S(9, 20.3), (100, 18.6), (140, 18.8), (180, 19.0)], *cloth),
        *ears(SKIN, over=True),
        *twin(Ball(Q(13.6, 18.9, 7.6), 1.6, *gold, glint="fff3a0", group="earring*")),
        Ball(Q(20.2, 2.4), (2.6, 3.4, 3.2), *gold, glint="fff3a0", cut=0.1),
        Puff([(21, 0.4), (23.5, -3.6), (27.2, -6, 1), (31.6, -3), (34.6, 0.4), (36.6, 4.6, 1), (33, 3.8), (29.2, 3.5, 1), (29, 6), (27.4, 8.6, 1), (25.4, 6.4), (22.6, 4.6)], *cloth, thick=2.8, soft=2.6, bulge=0.4, group="tail", dark_low=0.55, dark_in=[(21, 1.6), (29, 3.4), (37, 4.8, 1), (30, 10), (22, 7)]),
    ]  # fmt: skip


def earrings(x, y):
    """Gold balls of the Roublard and of the Zobal, from their place on the profile."""
    gold, dark, light = BEAD
    return twin(Ball(Q(x, y, 7.6), 1.5, gold, dark, glint=light, group="earring*"))


def lobe(view, wide, high=2.9):
    """Ear moulded in a mask: only its back has an outline."""
    x, y, _ = project(P(96, 13.3), view)
    turn = lambda *degrees: [(x + wide * np.cos(np.radians(a)), y + high * np.sin(np.radians(a))) for a in degrees]  # fmt: skip
    back = turn(88, 60, 30, 0, -30, -60, -88)
    return Drawn({view: turn(*range(0, 360, 45))}, BONE, line=False, seams={view: [back]}, level=9.0 if view[0] == "4" else 3.0, only=(view,))  # fmt: skip


# Eye of the Zobal on his profile: the socket, what lies below its lid, the pupil. On
# the other angles it takes the place of the eyes of the Iop M, given by its left, top,
# width and height. A negative width is an eye seen from its other side.
SOCKET = [(3.4, 9.1), (1.5, 10.6), (1.0, 13.0), (1.5, 16.0), (3.2, 18.9), (5.9, 20.5), (7.7, 19.0), (7.9, 16.2), (7.2, 13.2), (5.7, 10.6)]  # fmt: skip
OPEN = [(9, 12.55, 1), (0, 16.4, 1), (0, 22, 1), (9, 22, 1)]
PUPIL = [(6.6, 13.55, 1), (2.0, 15.55, 1), (3.0, 17.8), (4.6, 19.1), (6.2, 18.0), (6.7, 15.8)]  # fmt: skip
# The masked player has a slit without pupil.
SLIT = [(7.4, 11.4, 1), (4.6, 12.8), (2.6, 15.4, 1), (3.4, 17.4), (5.2, 18.2), (7.0, 15.4)]  # fmt: skip
SIGHT = {
    "2": [(2.3, 11.9, -1.8, 7.9), (3.9, 15.3, 5.8, 5.9)],
    "2b": [(7.1, 14.3, -4.1, 6.5), (9.2, 15.2, 6.0, 6.2)],
    "f": [(10.0, 14.2, -5.4, 6.0), (12.3, 14.2, 5.4, 6.0)],
}


def sight(points, view, eye):
    """Points of the eye on the profile, brought to one eye of another angle."""
    left, top, wide, high = SIGHT[view][eye]
    return [(left + (x - 1.5) / 6.2 * wide, top + (y - 12.4) / 7.8 * high, *c) for x, y, *c in points]  # fmt: skip


def eyeholes(points, tone, shade=None, below=(), **more):
    """The same eye on both sides of a mask."""
    more = {"line": False, "level": 1.0, **more}
    return [Drawn({v: sight(points, v, eye) for v in SIGHT}, tone, shade, darks={v: [sight(below, v, eye)] for v in SIGHT} if below else {}, **more) for eye in (0, 1)]  # fmt: skip


# Holes and grin of the psychopath: the centre and the half sizes of both eyes, then the
# outer and the inner edge of the teeth, from one cheek to the other.
HOLES = {
    "2": [(1.7, 14.4, 0.85, 2.9), (6.6, 16.1, 2.2, 3.0)],
    "2b": [(5.5, 16.0, 1.6, 2.9), (11.6, 16.3, 2.1, 2.9)],
    "f": [(8.0, 15.0, 1.95, 2.9), (14.3, 15.0, 1.95, 2.9)],
}
GRIN = {
    "2": ([(0.5, 17.8), (1.4, 20.4), (3.6, 21.9), (6.6, 22.0), (9.8, 20.8), (12.4, 18.2), (13.6, 15.0), (13.0, 11.6)],
          [(0.9, 17.9), (2.6, 19.4), (5.4, 20.3), (8.2, 19.8), (10.4, 17.8), (11.7, 14.8), (11.6, 11.8)]),
    "2b": ([(3.0, 15.0), (3.6, 18.6), (5.4, 21.4), (8.2, 22.9), (11.4, 22.8), (14.6, 21.0), (16.9, 18.0), (17.7, 14.8), (17.3, 11.8)],
           [(3.9, 14.9), (4.4, 17.6), (6.0, 19.9), (8.6, 21.0), (11.4, 20.8), (13.8, 19.0), (15.4, 16.4), (16.0, 14.0), (15.9, 12.0)]),
    "f": ([(3.6, 11.8), (3.8, 15.4), (5.3, 19.0), (8.0, 21.4), (11.15, 22.1), (14.3, 21.4), (17.0, 19.0), (18.5, 15.4), (18.7, 11.8)],
          [(4.9, 12.0), (5.3, 15.2), (6.8, 18.2), (8.9, 19.5), (11.15, 19.9), (13.4, 19.5), (15.5, 18.2), (17.0, 15.2), (17.4, 12.0)]),
}  # fmt: skip


def grin(view):
    """Row of teeth which goes up both cheeks, below the eyes."""
    outer, inner = GRIN[view]
    a, b = np.array(spline(outer)), np.array(spline(inner))
    at = lambda q, t: tuple(q[round(t * (len(q) - 1))])
    teeth = [[at(a, t), at(b, t)] for t in (0.14, 0.28, 0.42, 0.56, 0.7, 0.85)]
    return Drawn({view: [*outer, *inner[::-1]]}, WHITE, None, seams={view: teeth}, level=0.6, only=(view,))  # fmt: skip


def on_sheet(*points):
    """Places of the profile, from pixels of the class sheets as in `legends.py`."""
    return [(11.151 - 0.2595 * x, 65.92 + 0.2596 * y, *c) for x, y, *c in points]


def horns(tones, tip):
    """Horns of a forehead, which come forward before they rise."""
    root, tip = P(24, 5.2, -0.8), Q(*tip)
    out = [root + (tip - root) * [0.7, 0.12, 0.6], root + (tip - root) * [1.12, 0.45, 1.3]]  # fmt: skip
    return twin(Lock([root, *out, tip], [2.2, 2.4, 2.1, 1.3, 0], *tones, wide=(0, 1, 0.3), side=(0.5, 1, 0), flat=0.9, cut=0.2, group="horn*", lift=2.0))  # fmt: skip


# Eyes of the coward: the centre and the half sizes of both discs.
TARGETS = {
    "2": [(1.5, 13.8, 1.2, 4.5), (8.0, 15.2, 4.0, 4.9)],
    "2b": [(5.2, 14.8, 2.7, 4.6), (13.0, 15.2, 3.8, 4.8)],
    "f": [(7.0, 14.0, 3.6, 4.6), (15.3, 14.0, 3.6, 4.6)],
}  # fmt: skip


def oval(x, y, wide, high):
    return [(x + wide * np.cos(t), y + high * np.sin(t)) for t in np.arange(8) * np.pi / 4]  # fmt: skip


def targets(red):
    """Rings around a dot, on a white disc."""
    rings = ((1.0, WHITE), (0.84, red), (0.67, WHITE), (0.49, red), (0.32, WHITE), (0.16, red))  # fmt: skip
    return [Drawn({view: oval(x, y, w * k, h * k)}, tone, line=k == 1.0, level=1.4, only=(view,)) for view, eyes in TARGETS.items() for x, y, w, h in eyes for k, tone in rings]  # fmt: skip


def place(x, y, n=0.0):
    """Point in space, from pixels of the class sheets."""
    return Q(*on_sheet((x, y))[0], n)


def mask_of_class(female):
    """Oval eyes below their lid, in the colour of the skin. Hers are torn."""
    socket = SOCKET
    if female:
        socket = on_sheet((30.6, -219), (38.2, -212), (38.4, -196), (31, -181.4), (20, -174.6, 1), (15, -178.6, 1), (9, -174.6, 1), (11, -183, 1), (5.6, -186, 1), (12.4, -190.4, 1), (7.6, -198, 1), (14.6, -200, 1), (20, -213))  # fmt: skip
    skin, paint = ("b6aa8e", "7c1420") if female else ("b69674", "800c14")
    return [
        *eyeholes(socket, skin, paint, OPEN),
        *eyeholes(PUPIL, "070209"),
        *twin(Ball(P(95, 13.3), (2.9, 2.9, 1.7), BONE, BONE_DARK, group="ear*", only=("f", "d"))),
        *(lobe(view, wide) for view, wide in (("2", 2.6), ("2b", 2.0), ("4", 2.6), ("4b", 2.3))),
        *([Patch(spot(0, 21.7, 1.5, 0.95), "9a1c2a", None, out=0.2)] if female else []),
    ]  # fmt: skip


def mask_of_psycho():
    """Horns, round holes above a row of teeth, and a red tuft below the chin."""
    return [
        *(grin(view) for view in GRIN),
        *(Drawn({view: oval(*hole)}, "070209", line=False, level=1.0, only=(view,)) for view, holes in HOLES.items() for hole in holes),
        *horns(("7d0812", "4c040b"), (-1.9, -6.3, 4.6)),
        *ears(BONE, over=True),
        Lock([P(0, 21.8, -1.0), place(20, -157)], [1.35, 0], "7c0a1a", None, wide=(0, 0, 1), flat=0.7, behind=True, lift=-3, only=("3", "2", "2b", "f")),
    ]  # fmt: skip


def mask_of_coward(female):
    """Rings for eyes, a round mouth, and a pin on each cheek. The ears stay bare."""
    red = "9a1c2a"
    pin = red if female else WHITE
    edge = [S(*q[:2]) for q in on_sheet((20, -168.4), (8, -175), (-2, -188), (-12, -198), (-16, -211))]  # fmt: skip
    edge += [(112, 7.0, 0), (116, 3.0, 0), (104, 0.8, 0)]  # Below the hair.
    mask = [*[(-az, y, c) for az, y, c in edge[::-1]], (0, 22.6, 1), *edge, (100, 0, 1), (-100, 0, 1)]  # fmt: skip
    low = [S(*q[:2]) for q in on_sheet((20, -168.4), (8, -175), (-2, -188), (-12, -198), (-16, -211), (-6, -200), (8, -190), (22, -180))]  # fmt: skip
    mouth = place(31, -176)
    if female:
        lips = [
            *(Ball(mouth + [0.4, -0.9, n], (1.5, 1.7, 1.35), red, None, group="lips", crease=None, lift=2) for n in (-1.0, 1.0)),
            Ball(mouth + [0.3, 0.9, 0], (1.5, 1.9, 1.6), red, None, group="lips", crease=None, lift=2),
        ]  # fmt: skip
        # Lashes around the outer side of each disc.
        cheeks = []
        for view, eyes in TARGETS.items():
            for (x, y, w, h), out in zip(eyes, (-1, 1), strict=True):
                for turn in np.radians((8, 48, 86)):
                    c, s = out * np.cos(turn), -np.sin(turn)
                    cheeks.append(Drawn({view: oval(x + c * (w + 0.75), y + s * (h + 0.75), 0.62 + 0.5 * abs(c), 0.62 + 0.5 * abs(s))}, WHITE, level=1.35, only=(view,)))  # fmt: skip
    else:
        lips = [Ball(mouth, (1.6, 2.8, 1.7), WHITE, None, group="lips", lift=2)]
        cheeks = twin(*(Line([S(*q[:2]) for q in on_sheet(*ends)], red + "ff", width=15, out=0.1, only=("3", "2", "2b", "f")) for ends in (((14, -184), (24, -181)), ((7, -178), (17, -178)), ((15, -170.6), (25, -175)))))  # fmt: skip
    return [
        Patch(mask, BONE, BONE_DARK, out=0.12, lift=-0.05, shades=[low, [(-az, y, c) for az, y, c in low[::-1]]], only=("3", "2", "2b", "f", "4", "4b")),
        *targets(red),
        *cheeks,
        *lips,
        Ball(mouth + [1.7, 0.1, 0], (0.35, 1.5, 0.95), "070209", None, line=False, lift=3.4, only=("3", "2", "2b", "f")),
        *twin(
            Lock([place(9, -197.6, 6.6), place(-10, -182, 8.6)], [0.42, 0.42], pin, None, flat=1.0, group="pin*", lift=3),
            Ball(place(-12, -180, 8.8), 1.15, pin, None, group="pin*", crease=None, lift=3),
        ),
        *ears(SKIN, over=True),
    ]  # fmt: skip


def bun():
    """Hair of the female Zobal: a long bun, its tie, then a tuft which opens like a star."""
    red, band = ("e6263a", "b01c2c"), ("3578cf", "23508a")
    root = place(-70, -240)
    # Six petals around the axis of the bun.
    axis = root - place(-40, -234)
    axis /= np.linalg.norm(axis)
    up = np.cross((0, 0, 1), axis)
    petals = []
    for k in range(6):
        way = np.cos(np.pi * k / 3) * up + np.sin(np.pi * k / 3) * np.array([0, 0, 1])
        petals.append(Lock([root, root + 2.8 * axis + 4.6 * way, root + 6.4 * axis + 10.4 * way], [2.2, 3.7, 0], *red, wide=tuple(np.cross(axis, way)), side=(0, 1, 0), group="star", flat=0.3, crease=0.25, cut=0.4))  # fmt: skip
    return [
        mane(on_sheet((6, -253.4), (-14, -260.6), (-40, -262), (-56, -259), (-62, -245), (-60, -228), (-50, -211), (-34, -198), (-24, -186), (-14, -179), (-2, -192), (-4, -230)), red, 8.8, 9.0, group="hair", dusk=-3),
        Puff(on_sheet((-50, -262), (-60, -266), (-72, -261), (-78, -246), (-76, -229), (-68, -220.6), (-56, -221), (-62, -240)), *band, thick=5.6, soft=4.6, bulge=1.0, group="tie", dark_low=0.6),
        *petals,
    ]  # fmt: skip


def zobal(mask="class", female=False):
    """One of the three masks, in front of the hair of a man or of a woman."""
    red = ("e6263a", "b01c2c") if female else ("94061c", "4a030e")
    shine = [(10.6, 1.7), (7.0, 2.3), (3.8, 4.6), (2.5, 7.4), (3.3, 8.3), (5.6, 8.0), (9.0, 6.2), (10.6, 3.6)]  # fmt: skip
    if mask != "class":  # Only what the horns and the discs leave.
        shine = [(10.8, 1.5), (8.4, 1.7), (6.4, 2.6), (6.0, 4.6), (7.8, 5.6), (10.4, 3.8)]  # fmt: skip
    # The light keeps its place on the screen, on the front of the mask.
    lit = {v: [(a + (x - 0.15) / 20.7 * (b - a), y) for x, y in shine] for v, a, b in (("2", 0.2, 19.9), ("2b", 2.2, 20.4), ("f", 2.9, 19.6))}  # fmt: skip
    face = {"class": lambda: mask_of_class(female), "psycho": mask_of_psycho, "coward": lambda: mask_of_coward(female)}[mask]()  # fmt: skip
    if mask != "coward":
        face += [
            Lock([P(0, 18.9, -0.4), Q(-2.2, 21.4)], [1.35, 0], "9a1c2a" if female and mask == "class" else "7c0a1a", None, flat=0.8, level={"2": 2, "2b": 2, "f": 2}, only=("3", "2", "2b", "f")),
            *earrings(15.7, 17.9),
        ]  # fmt: skip
    crest = bun() if female else [
        # Hair behind the mask, then a crest in one plane: a low spike, the highest at the
        # back, the points of the nape. A shorter spike stands on each side of it.
        mane([(11.0, 0.4), (13.4, -1.4), (18, -1.6), (22.0, 0.8), (23.4, 6), (22.6, 12), (19.8, 16), (16.4, 18.2), (13.5, 14)], red, 7.6, 7.0, waist=[(-2, 0.7), (1, 0.85), (5, 1.0), (9, 1.0)]),
        mane([(11.7, 0.8), (14.6, -2.3), (18.1, -3.7, 1), (17.2, -1.8), (16.4, -0.1, 1), (21.5, -2.2), (26.6, -4.2, 1), (26.5, 0), (25.6, 4.2), (23.9, 8.3, 1), (26.8, 8.7, 1), (24.1, 13), (19.8, 16.2, 1), (21.7, 16.6, 1), (17.2, 18.4), (14, 14)], red, 4.2, 3.2, bulge=0.0),
        *twin(mane([(14, 2), (18, -0.6), (23.4, -2.6, 1), (23.2, 2), (22, 7), (18, 12), (14, 10)], red, 3.0, 2.6, bulge=0.0, aside=4.2, only=("f", "4b", "d"))),
    ]  # fmt: skip
    return [
        skullcap([(11.7, 0.8), (13.5, 2.8), (14.8, 6.2), (15.5, 10.6), (15.4, 14.0), (14.6, 17.0)], red, ((112, 19.8), (150, 21.0), (180, 21.4)), group="hair", crease=None),
        *face[: 1 if mask == "coward" else 0],
        Drawn(lit, "=ffffff", line=False),
        *face[1 if mask == "coward" else 0 :],
        *crest,
    ]  # fmt: skip


def lock(points, widths, tones, **more):
    """Lock in front of an ear, given on the profile with its distance to the side."""
    return sidelock([place(*q) for q in points], widths, tones, **{"group": "hair", "crease": 0.2, **more})  # fmt: skip


def maude():
    hair, band, blue = ("2b3535", "1c2424"), ("a60e0e", "7a0a0a"), ("3e92f6", "2a62a6")
    front = ("3", "2", "2b", "f")
    tail = on_sheet((-14, -262), (-26, -280), (-48, -288), (-76, -284), (-92, -262), (-96, -234), (-90, -208), (-82, -188), (-83, -172), (-100, -160, 1), (-90, -149), (-72, -146), (-48, -147), (-32, -166), (-26, -200), (-30, -240))  # fmt: skip
    half = [(0, 8.2), (8, 8.0), (13, 6.9, 1), (30, 7.4), (44, 8.7, 1), (60, 7.0), (80, 4.4), (86, 2.2), (70, 0.8)]  # fmt: skip
    hole = [(8, 3.7), (22, 2.3), (42, 2.6), (62, 3.6), (46, 5.2), (24, 5.0)]
    return [
        cap([(0, 9.2), (24, 9.0), (46, 8.6), (60, 9.8, 1), (82, 13), (100, 16.6), (140, 18.2), (180, 18.8)], *hair, out=(1.1, 0.7, 0.4), group="front", lift=0.2),
        *(Line([(az, 8.0), (az, 9.2)], "0d1212ff", out=1.2, only=front) for az in (-34, -18, 0, 18, 34)),
        # Skull of the team colour, on the forehead.
        Patch([*[(-az, *q) for az, *q in half[::-1]], *half[1:]], *blue, out=1.3, lift=12, shades=[[(-84, 3.4), (-60, 5.6), (0, 5.2), (60, 5.6), (84, 3.4), (84, 9, 1), (-84, 9, 1)]]),
        *twin(Patch(hole, "070707", None, out=1.35, lift=12.1, line=False)),
        # Paint below the eyes and on the nose.
        *twin(Patch([(62, 17.4, 1), (74, 15.6, 1), (87, 16.6), (86, 18.8, 1), (74, 20.0), (64, 19.6)], "a60e0e", None, out=0.03, line=False, only=front)),
        Patch([(-7, 18.6, 1), (8, 18.2, 1), (9, 19.3, 1), (-6, 19.6, 1)], "a60e0e", None, out=0.05, line=False, only=front),
        *ears(SKIN, over=True),
        *twin(lock([(-6, -236, 6.6), (-8, -190, 9.6), (8.4, -155.6, 6.8)], [2.6, 3.2, 2.0, 0], hair, lift=1.0, group="lock*")),
        # Red band around the back of the head, from which the long hair comes.
        Puff(on_sheet((0, -253, 1), (-9, -255.4), (-14.6, -268, 1), (-22, -264.6), (-28, -259), (-37, -242), (-39.4, -222), (-35, -200), (-20, -180), (-8, -188), (-10, -226)), *band, thick=8.9, soft=7.5, bulge=1.0, group="band", behind=True, dusk=0.0, crease=None, lift=0.4),
        skullcap([S(*q[:2]) for q in on_sheet((-11, -246), (-17, -234), (-21, -222), (-22, -206), (-20, -190))], band, ((140, 19.4), (160, 20.2), (180, 20.6)), group="band", crease=None),
        Puff(tail, *hair, thick=8.4, soft=8.0, bulge=1.0, group="tail", dark_low=0.5, dark_in=on_sheet((-20, -250), (-52, -238), (-58, -208), (-60, -172), (-76, -140, 1), (-20, -140, 1))),
    ]  # fmt: skip


def shifted(views, dx, dy, big=1.0):
    """The same drawings a little further, for ears of another size."""
    return {v: [(VIEWS[v[1] if isinstance(v, tuple) else v][1] + (x - VIEWS[v[1] if isinstance(v, tuple) else v][1]) * big + dx, dy + y * big, *c) for x, y, *c in q] for v, q in views.items()}  # fmt: skip


def miranda():
    hair, light, ear, team = ("62563a", "4a3e2e"), "8d7d5b", ("8b5a30", "5f3c1e"), ("3578cf", "23508a")  # fmt: skip
    strip = lambda y, end: [(-end, y - 0.8, 1), (-60, y + 0.3), (0, y + 0.8), (60, y + 0.3), (end, y - 0.8, 1)]  # fmt: skip
    tail = on_sheet((-30, -256), (-38, -280), (-60, -290), (-86, -284), (-99, -260), (-101, -226), (-95, -196), (-85, -178, 1), (-104, -165, 1), (-86, -160), (-82, -143, 1), (-66, -157), (-50, -150, 1), (-56, -176), (-48, -204), (-42, -234))  # fmt: skip
    return [
        cap([(0, 11.8), (20, 11.6), (40, 11.8), (44, 8.0, 1), (50, 12.4, 1), (62, 14), (84, 16.4), (112, 17.4), (150, 17.6), (180, 17.8)], *hair, out=(2.0, 1.8, 1.4), group="hair", dusk=2, far=[(0, 11.8), (20, 11.6), (46, 12.0), (62, 14), (84, 16.4), (112, 17.4), (150, 17.6), (180, 17.8)],
            decor=[(light, [*strip(4.4, 100), *strip(6.2, 104)[::-1]])]),
        mane(on_sheet((-10, -254), (-28, -248), (-38, -232), (-40, -214), (-34, -198), (-22, -184), (-10, -178), (2, -200)), hair, 9.6, 7.0, dusk=2),
        *(Line([(az, 8.8), (az + 2, 11.6)], out=2.0, only=("3", "2", "2b", "f")) for az in (-20, 14)),
        *twin(
            lock([(-2, -212, 7.6), (-4, -184, 9.6), (0, -160, 8.4)], [2.6, 3.2, 2.7], hair),
            # Tied end of the lock.
            Lock([place(0, -160, 8.4), place(3, -143, 8.0)], [1.7, 2.1, 0], hair[1], None, wide=(1, 0, 0), flat=0.6, group="end*", lift=1.0),
            Ball(place(-0.6, -158.6, 8.5), (2.7, 1.15, 2.2), *team, group="ring*", lift=2.0),
        ),
        *cat_ears(*(shifted(k, 0.2, 0.0, 0.94) for k in CAT_EARS), ear, closed=[("near", v) for v in ("3", "2", "2b", "4", "4b", "d")] + [("far", "d")], behind=[("far", v) for v in ("3", "2", "2b", "f", "4", "4b")] + [("near", "f")]),
        snout("0b0705"),
        # High tail, which falls behind the back and ends like a leaf.
        Ball(place(-37, -250), (3.0, 3.4, 3.8), *team, glint="8fc3ff", cut=0.0),
        Puff(tail, hair[1], "382e20", thick=6.6, soft=6.4, bulge=1.0, group="tail", dark_low=0.6, dark_in=on_sheet((-26, -230), (-60, -222), (-64, -180), (-90, -170), (-90, -130, 1), (-20, -130, 1))),
        *twin(Lock([place(-74, -178), place(-78, -164, 3.6), place(-82, -152, 7.4)], [2.4, 2.6, 0], hair[1], "382e20", group="tail", flat=0.4, crease=0.3)),
    ]  # fmt: skip


def evangelyne():
    hair = "f2df86", "c4b36b"
    root = [near(94, 13.4, 0.3), near(106, 11.4, 0.3), near(126, 10.4, 0.3), near(150, 9.8, 0.3), near(180, 9.6, 0.3)]  # fmt: skip
    tips = [around(94, 19.6, 9.4, 1), around(106, 18.6, 10.4), around(114, 21.4, 11.2, 1), around(124, 19.0, 10.6, 1), around(136, 22.0, 11.2, 1), around(150, 19.4, 10.6, 1), around(166, 22.0, 11.0, 1), around(180, 19.8, 10.6, 1)]  # fmt: skip
    # One sweep from the parting to the brow, then short points towards the ear.
    near_side = [(0, 9.6), (10, 11.0, 1), (22, 6.6), (30, 6.0, 1), (40, 10.6, 1), (46, 8.6, 1), (54, 11.4, 1), (62, 10.0), (80, 13), (100, 14.4), (140, 15), (180, 15)]  # fmt: skip
    far_side = [(0, 9.6), (16, 7.8), (34, 6.4), (50, 7.6), (66, 10.6), (82, 13), (100, 14.4), (140, 15), (180, 15)]  # fmt: skip
    return [
        # From behind, only the points of the nape are in the shade.
        cap(near_side, *hair, far=far_side, out=(1.9, 1.0, 0.7), group="hair", only=("3", "2", "2b", "f")),
        cap(near_side, hair[0], far=far_side, out=(1.9, 1.0, 0.7), group="hair", only=("4", "4b", "d")),
        *(Line([S(*q[:2]) for q in on_sheet(*ends)], "6b5c22ff", out=1.6, only=("3", "2", "2b", "f")) for ends in (((22, -236), (27, -226)), ((13, -231), (16.4, -214)), ((3.4, -224), (2.4, -209)))),
        *ears(SKIN, over=True),
        *twin(lock([(-4, -216, 7.4), (-4, -186, 8.8), (4.4, -160, 7.2)], [2.2, 2.6, 1.7, 0], hair)),
        *(Veil(round_edge(root), round_edge(tips), *hair, low=0.5, bow=0.7, folds=[(a, 0.5, 0.95) for a in (124, 150, 210, 236)], **more) for more in ({"group": "bob", "behind": True, "level": -5, "lit": 0.0, "rim": False, "only": ("3", "2", "2b", "f")}, {"group": "hair", "crease": None, "only": ("4", "4b", "d")})),
    ]  # fmt: skip


def chauchane():
    hair, team = ("fe8f69", "c8684a"), ("3578cf", "23508a")
    # The parting is on the far side: the hair falls from it to both temples.
    near_side = [(0, 6.4), (24, 8.2), (46, 9.6), (62, 10.0), (84, 13.6), (110, 16.4), (150, 18), (180, 18.4)]  # fmt: skip
    far_side = [(0, 6.4), (16, 5.0, 1), (36, 7.0), (58, 9.6), (84, 13.6), (110, 16.4), (150, 18), (180, 18.4)]  # fmt: skip
    puff = {"group": "pom*", "crease": 0.0, "cut": 0.3}
    c = place(-17, -249, 8.8)
    knot = place(-4, -157, 8.4)
    end = on_sheet((7, -165), (12, -157), (17, -151, 1), (7, -149, 1), (-4, -141.6, 1), (-10, -148.6, 1), (-26, -152.6, 1), (-18, -158), (-14, -165))  # fmt: skip
    return [
        cap(near_side, *hair, far=far_side, out=(0.7, 0.7, 0.5), group="hair", dusk=0),
        Line([(-16, 5.0, 1), (-4, 3.8, 1), (-18, 2.9, 1), (0, 2.0, 1), (-24, 1.2, 1), (0, 0.6)], "6e2c1aff", out=0.8),
        mane(on_sheet((-10, -252), (-28, -246), (-38, -230), (-39, -212), (-34, -196), (-22, -185), (-8, -181), (0, -204)), hair, 8.8, 7.0),
        *ears(SKIN, over=True),
        *twin(
            lock([(-4, -222, 7.0), (-4, -190, 9.0), (-3, -163, 8.4)], [2.5, 2.9, 2.7, 2.7], hair, blunt=True, crease=None),
            Puff(end, *hair, thick=1.7, soft=1.5, bulge=0.3, aside=8.4, group="bow*", lift=1.0, seams=[on_sheet((5, -157), (2, -148)), on_sheet((-15, -157), (-12, -149))], dark_low=0.6),
            *(Lock([knot, knot + [0, 0.6, n / 2], knot + [0, 1.6, n]], [1.7, 1.5, 0], *hair, group="bow*", flat=0.8, crease=0.3, lift=1.0, only=("2", "2b", "f", "4b", "d")) for n in (-3.6, 3.6)),
            # Pompoms: a flared collar on the skull, then four lobes.
            Lock([P(96, 4.6, -0.4), c + [0, -0.6, -0.2]], [3.0, 2.0, 2.0], *team, wide=(1, 0, 0), flat=1.0, blunt=True, group="stem*", lift=0.5),
            Ball(c + [-2.8, -0.4, 0.6], (3.5, 3.3, 3.5), *team, **puff),
            Ball(c + [2.6, -2.2, 0.2], (3.4, 3.2, 3.4), *team, **puff),
            Ball(c + [-0.6, -3.6, 1.6], (3.3, 3.0, 3.3), *team, **puff),
            Ball(c + [0.4, 0.4, 2.8], (3.3, 3.3, 3.2), *team, **puff),
        ),
    ]  # fmt: skip


def brumen():
    hair = "9e5602", "6a3a04"
    # The parting is above the near eye. The hair sweeps to the far temple.
    near_side = [(0, 8.4), (14, 7.0), (30, 5.0, 1), (38, 10.6, 1), (48, 7.6), (62, 9.4), (84, 12.6), (110, 14.6), (150, 16), (180, 16.4)]  # fmt: skip
    far_side = [(0, 8.4), (16, 9.4), (34, 10.6, 1), (44, 9.0), (62, 10.0), (84, 12.6), (110, 14.6), (150, 16), (180, 16.4)]  # fmt: skip
    return [
        cap(near_side, *hair, far=far_side, out=(2.4, 1.6, 1.6), group="hair", dusk=0),
        Line([(-34, 6.4), (-10, 3.6), (18, 3.0), (34, 3.8)], "2e1700ff", out=2.4, only=("3", "2", "2b", "f")),
        mane(on_sheet((16, -262), (0, -263), (-22, -260), (-36, -250), (-43, -230), (-41, -210), (-32, -192), (-18, -183), (-4, -180), (2, -210)), hair, 9.4, 8.0),
        # Horn of hair on the top, a point at the back, the end of the sweep.
        Lock([place(-4, -254), place(-4, -270), place(17, -274)], [3.0, 2.2, 0], *hair, group="hair", flat=0.7, crease=0.3, dusk=None),
        Lock([place(-14, -252), place(-26, -261), place(-39, -253)], [3.0, 2.0, 0], *hair, group="hair", flat=0.7, crease=0.3, dusk=None),
        Lock([P(-40, 8.4, 1.4), P(-58, 10.6, 3.2), P(-72, 7.0, 5.6)], [1.8, 1.8, 0], *hair, group="flick", flat=0.6, lift=0.6),
        *ears(SKIN, over=True),
        *twin(lock([(-3, -214, 7.4), (-6, -190, 8.8), (1.4, -170, 7.0)], [1.9, 2.6, 1.6, 0], hair)),
    ]  # fmt: skip


def harebourg():
    hat, gold = ("4fa1a2", "3a7a7b"), ("e8c98a", "b8975a")
    ringed = lambda q: [around(a, y, r) for a, y, r in q]
    # The rope rests on the skull. The brim hangs from it, open above the near eye.
    top = ringed([(0, 5.2, 11.4), (60, 4.8, 11.0), (120, 4.4, 10.8), (180, 4.2, 10.8)])
    low = ringed([(0, 7.0, 12.2), (60, 6.6, 11.8), (120, 6.2, 11.6), (180, 6.0, 11.6)])
    hung = [(48, 26, 7.0, 11.6), (70, 60, 6.8, 11.4), (110, 104, 6.4, 11.2), (150, 146, 6.2, 11.2), (180, 180, 6.0, 11.2), (225, 230, 6.2, 11.2), (270, 270, 6.4, 11.2), (315, 310, 6.8, 11.4), (374, 384, 7.0, 11.6)]  # fmt: skip
    hem = [(48, 17.8, 14.4, 1), (70, 17.8, 15.2), (110, 17.6, 15.8), (150, 17.4, 16.0), (180, 17.2, 16.0), (225, 17.4, 16.0), (270, 17.6, 15.8), (315, 17.8, 15.4), (340, 18.0, 15.0), (374, 18.2, 14.6, 1)]  # fmt: skip
    first = [(label, around(az, y, r)[1], 0) for label, az, y, r in hung]
    second = [around(*q) for q in hem]
    dial = place(39, -258, 0.6)
    # Round glass, cut by the brow.
    glass = on_sheet((24, -213), (15, -207), (13, -195), (16, -185), (24, -181.6), (32, -186), (35.6, -198), (32, -209))  # fmt: skip
    light = on_sheet((17.4, -204.6, 1), (32, -193.2, 1), (29, -187), (23.6, -185.6), (18.4, -189), (16.6, -196))  # fmt: skip
    front = ("3", "2", "2b", "f")
    return [
        # The face stays in sight up to the rope.
        Patch([(12, 5.4, 1), (56, 5.4, 1), (62, 15), (8, 15)], SKIN, None, line=False, lift=9, only=front),
        *eyeholes(glass, "241c18", level=10),
        *eyeholes(light, WHITE, level=10.1),
        *(Line(q, "a39590ff", out=0.05, only=front) for q in ([(-70, 17.2), (0, 20.6), (70, 18.4)], [(-60, 19.4), (10, 21.4), (80, 20.0)])),
        Puff(on_sheet((-26, -238), (-24, -256), (-10, -294.4, 1), (-19.6, -311.6, 1), (-15, -323, 1), (16, -315), (39.6, -293.4, 1), (43, -262), (47, -236), (43, -220), (12, -214), (-23, -220)), *hat, thick=10.6, soft=8.0, bulge=1.0, group="crown", lift=4, only=(*front, "4", "4b"), waist=[(-18, 0.4), (-10, 0.56), (0, 0.82), (6, 1.0)], dark_low=2.0, dark_in=on_sheet((-15, -326, 1), (18, -318), (42, -293, 1), (11, -303, 1), (2, -270), (-1, -200, 1), (-40, -200, 1), (-30, -300, 1)), seams=[on_sheet((-10, -294.4), (-6.6, -302))]),
        # Seen from the back, the bent tip hides nothing: a plain cone.
        Drawn({"d": [(0.6, 7), (1.6, 0), (3.8, -8), (6.4, -14.4), (9.0, -17.6), (13.2, -17.6), (15.8, -14.4), (18.4, -8), (20.6, 0), (21.6, 7)]}, *hat, darks={"d": [[(3.4, 9), (4.8, 0), (7.4, -9), (10.2, -15), (13.6, -19), (18, -15), (24, 0), (24, 9)]]}, level=13, only=("d",)),
        Ball(dial, (0.7, 2.9, 2.5), *gold, group="dial", lift=20, only=front),
        Ball(dial + [0.4, 0, 0], (0.5, 1.9, 1.6), hat[0], None, group="dialin", lift=20.2, only=front),
        *(Ball(dial + [0, y, n], (0.5, 0.75, 0.65), *gold, group=f"knob{k}", lift=19.8, only=front) for k, (y, n) in enumerate(((-3.2, 1.4), (-3.2, -1.4), (-0.4, 3.0)))),
        *(Veil(round_edge(top), round_edge(low), *gold, group="rope", low=0.55, bow=0.0, folds=[(a, 0.05, 0.95) for a in range(10, 360, 26)], level=16, only=views) for views in (front, ("4", "4b", "d"))),
        *(Veil(first, second, *hat, group="brim", low=0.0, bow=0.0, lit=0.0, level=15, only=views) for views in (front, ("4", "4b", "d"))),
    ]  # fmt: skip


def ironman():
    team, plate = ("3578cf", "23508a"), "780403"
    edge = [S(*q[:2]) for q in on_sheet((-8.6, -246), (-3, -222), (2, -200), (-3, -188), (-7.6, -180), (-3, -174.6))]  # fmt: skip
    seam = {"out": 0.35}
    glass = on_sheet((15.6, -211, 1), (37, -191, 1), (35.4, -186, 1), (30, -187.6), (26, -181), (19, -182), (11, -190), (11, -199))  # fmt: skip
    light = on_sheet((16.4, -203.6, 1), (29, -191.4, 1), (24, -186), (18.8, -186.8), (14, -191), (14, -198))  # fmt: skip
    strip = [
        (16, 5.6, 1),
        (20, 3.4),
        (28, 1.8),
        (46, 0.8),
        (90, 0.4),
        (125, 0.7),
        (150, 1.4, 1),
    ]
    ink = "132b4aff"
    return [
        # Bandages of the team behind the plate of the face.
        skullcap([(q[0], q[1]) for q in on_sheet((-8.6, -246), (-3, -222), (2, -200), (-3, -188), (-7.6, -180))], team, ((141, 20.3), (160, 21.2), (180, 21.6)), out=0.3, dusk=-2),
        *twin(
            *(Line([(a, b), (c, d), (180, e)], ink, **seam) for a, b, c, d, e in ((88, 2.6, 130, 3.6, 3.0), (75, 7.2, 126, 7.6, 7.8), (74, 11.8, 124, 13.0, 12.0), (92, 15.8, 136, 17.0, 16.4))),
            Line([(112, 3.2), (122, 5.4), (118, 7.6)], ink, **seam),
            Line([(150, 7.8), (158, 10), (152, 12.6)], ink, **seam),
            # Shaded cheek of the plate.
            Patch([*edge[1:], (150, 21.4), (110, 21.8), (70, 21.0), (58, 18.6), (62, 15.0), (52, 11.4), (60, 7.4)], plate, None, line=False, out=0.05, only=("3", "2", "2b", "f")),
        ),
        # Strip over the top, down to the forehead.
        Patch([*[(-a, *q) for a, *q in strip[::-1]], *strip, (150, 0, 1), (-150, 0, 1)], team[0], None, out=0.4, only=("3", "2", "2b", "f")),
        *eyeholes(glass, "1c1512"),
        *eyeholes(light, WHITE),
        Line([(-44, 20.4), (-22, 19.0), (0, 18.6), (22, 19.0), (44, 20.4)], "1c0202ff", width=17, out=0.1, only=("3", "2", "2b", "f")),
    ]  # fmt: skip


def skunk():
    hair = "ee7e2a", "be6622"
    near_side = [(0, 8.4), (10, 9.4, 1), (18, 7.8, 1), (28, 9.6, 1), (38, 8.0), (54, 8.2), (80, 12), (110, 15), (150, 16.4), (180, 16.8)]  # fmt: skip
    far_side = [(0, 8.4), (12, 7.4), (30, 7.8), (54, 8.6), (80, 12), (110, 15), (150, 16.4), (180, 16.8)]  # fmt: skip
    # Rolled quiff: the same spiral on both of its ends.
    quiff = on_sheet((33, -226), (28, -238), (28.6, -252), (36, -261), (48, -263), (64, -258), (74.4, -245), (77, -234), (73, -224), (62, -218.4), (50, -218), (40, -221))  # fmt: skip
    curl = on_sheet((34, -227), (42, -228), (46.6, -238), (46, -250), (41, -255), (36.4, -250), (35.8, -243), (39.4, -238))  # fmt: skip
    tail = on_sheet((-28, -240), (-39.6, -251, 1), (-43.6, -244.6, 1), (-56.6, -249, 1), (-57.4, -242.6, 1), (-70, -245, 1), (-68, -235), (-78, -226, 1), (-66, -224, 1), (-74, -210, 1), (-58, -212, 1), (-60, -199, 1), (-46, -204), (-32, -198), (-24, -216))  # fmt: skip
    lash = [on_sheet((15, -190, 1), (8, -191.6, 1), (14, -185.6, 1)), on_sheet((17, -181, 1), (15, -174.6, 1), (22, -178.6, 1))]  # fmt: skip
    return [
        cap(near_side, *hair, far=far_side, out=(0.8, 1.0, 0.9), group="hair", dusk=0),
        *(k for q in lash for k in eyeholes(q, "0b0907")),
        mane(on_sheet((-8, -253), (-26, -248), (-38, -234), (-40, -214), (-34, -198), (-22, -186), (-10, -181), (0, -206)), hair, 9.0, 7.6),
        Puff(tail, hair[1], None, thick=4.0, soft=3.4, bulge=0.6, group="tail", behind=True),
        *twin(*(Lock([place(-30, -228, 0.6), place(x / 2 - 22, y / 2 - 112, n * 0.6), place(x, y, n)], [2.4, 2.6, 0], hair[1], "8f4a14", group="tail", flat=0.5, crease=0.35, cut=0.5, behind=True) for x, y, n in ((-58, -250, 5.4), (-74, -232, 8.4), (-66, -208, 6.4)))),
        *ears(SKIN, over=True),
        *twin(lock([(-2, -226, 7.2), (-6, -196, 9.0), (-10.6, -173, 7.4)], [2.4, 2.9, 1.9, 0], hair)),
        Puff(quiff, *hair, thick=6.4, soft=4.6, bulge=0.7, group="quiff", lift=2.0, fall=(0.0, 0.24), seams=[curl]),
    ]  # fmt: skip


def pita():
    hood, hair, pink = ("7b3a94", "5a2a6e"), ("192747", "101a33"), "efa0cf"
    tail = on_sheet((-26, -244), (-37, -262), (-56, -270.8), (-76, -262), (-83, -243), (-81, -224), (-73.4, -209.6), (-66, -197), (-68, -186.6), (-74.6, -188.6), (-74.4, -202.4, 1), (-86, -196), (-88, -183), (-80, -172), (-62, -167.4), (-42, -167), (-26, -171.6, 1), (-30, -190), (-36, -214))  # fmt: skip
    return [
        cap([(0, 17.4), S(5, 19.6), S(9, 20.3), (100, 18.6), (140, 19.4), (180, 19.6)], *hood),
        # Broken heart in the middle of the forehead.
        Patch([(3, 4.8, 1), (9, 3.6), (19, 3.6), (27, 5.6), (24, 8.4), (13, 10.6), (2, 12.4, 1), (4.5, 9.0, 1), (-1.5, 7.8, 1), (4, 6.6, 1)], pink, None, line=False, out=0.14),
        Patch([(0, 5.0, 1), (-9, 3.6), (-19, 3.6), (-27, 5.6), (-24, 8.4), (-13, 10.4), (-1.5, 11.7, 1), (1, 9.4, 1), (-5, 7.9, 1), (0.5, 6.7, 1)], pink, None, line=False, out=0.14),
        Ball(Q(*on_sheet((-33.4, -243))[0]), (2.7, 2.6, 2.9), *hood, glint="9b56b3", cut=0.1),
        # Short ends of hair which come out of the hood.
        *twin(Lock([P(80, 18.0), Q(12.4, 21.6, 6.8), Q(11.6, 25.0, 5.8)], [1.5, 1.4, 0.8, 0], hair[1], None, wide=(1, 0, 0), flat=0.5, group="lock*", behind=True, lift=-3, only=("3", "2", "2b", "f"))),
        Puff(tail, *hair, thick=7.0, soft=8.0, bulge=1.0, group="tail", dark_low=0.55, dark_in=on_sheet((-24, -244), (-46, -238), (-50.6, -214), (-52, -188), (-62, -165, 1), (-20, -165, 1))),
    ]  # fmt: skip


def masked():
    hair, red, horn = ("fffbe6", "a9a491"), "f5382a", ("0f0d0b", None)
    top = on_sheet((-88.6, -236.6, 1), (-77, -255), (-58, -266), (-30, -271.4, 1), (-44, -283.4, 1), (-20, -283), (2, -277.6), (16.4, -270.4, 1), (17.4, -282, 1), (29, -273), (34, -260), (24, -240), (-6, -224), (-20, -214), (-36, -210.4), (-52, -210.6), (-68, -217), (-80, -231, 1), (-71, -238.4, 1))  # fmt: skip
    low = on_sheet((-80, -234), (-86, -212), (-86, -190), (-82, -172), (-72, -156.6, 1), (-65.6, -170, 1), (-58, -157), (-46.6, -141.6, 1), (-42, -155, 1), (-35, -145, 1), (-25, -162), (-18, -186), (-12, -216), (-44, -226))  # fmt: skip
    # Fringe in points, the same on both sides.
    fringe = [(0, 11.4, 1), (9, 7.4, 1), (20, 11.0, 1), (32, 7.2, 1), (46, 11.6, 1), (55, 7.4, 1), (66, 7.4), (80, 11), (100, 14), (130, 16), (180, 17)]  # fmt: skip
    front = ("3", "2", "2b", "f")
    return [
        cap(fringe, *hair, out=(1.0, 1.2, 1.4), group="hair"),
        *eyeholes(SLIT, red, line=True, ink="0b0705"),
        *twin(Patch([(30, 17.8, 1), (46, 16.8), (63, 14.4, 1), (62, 17.2), (52, 18.8), (42, 19.0)], red, None, line=False, out=0.04, only=front)),
        Patch([(-22, 22.3, 1), (0, 19.6, 1), (22, 22.3, 1)], red, None, line=False, out=0.04, only=front),
        *twin(sidelock([Q(13.4, 8.0, 7.6), Q(14.0, 16.0, 9.2), Q(10.6, 25.8, 7.6)], [2.2, 3.0, 2.2, 0], hair, group="hair", lift=3.0)),
        *horns(horn, (-3.4, -8.4, 5.0)),
        # Lower half of the mane, in the shade but from behind.
        Puff(low, hair[1], None, thick=9.0, soft=5.0, bulge=0.6, group="nape", behind=True, only=front),
        mane(low, hair, 9.0, 5.0, bulge=0.6, only=("4", "4b", "d")),
        mane(top, hair, 8.6, 6.0, bulge=0.7),
        *twin(
            mane(on_sheet((-20, -262), (-46, -272, 1), (-44, -258), (-52, -240), (-30, -226), (-10, -236)), hair, 3.0, 2.6, bulge=0.0, aside=6.4),
            Lock([Q(15, 5, 7.4), Q(18, 2, 11.4), Q(21, -2, 16.0)], [3.0, 3.6, 2.0, 0], *hair, group="hair", behind=True, dusk=0.0, crease=0.0),
            Lock([Q(17, 10, 7.4), Q(20, 9, 12.0), Q(23, 9, 16.6)], [3.4, 3.8, 2.0, 0], *hair, group="hair", behind=True, dusk=0.0, crease=0.0),
            Lock([Q(18, 15, 7.0), Q(20, 17, 11.0), Q(22, 21, 14.4)], [3.4, 3.6, 2.0, 0], *hair, group="hair", behind=True, dusk=0.0, crease=0.0),
        ),
    ]  # fmt: skip


def pan_diego():
    fur, ear = (SKIN, SHADOW), ("fffff6", "a39d8a")
    # Tabs of his collar, all along the jaw.
    jaw = {0: 21.8, 28: 21.3, 56: 20.2, 84: 18.6, 112: 16.8}
    tabs = [Lock([P(az, y, -0.4), P(az, y) + [0, 1.9, 0]], [0.42, 0.5], SHADOW, None, wide=(-np.sin(np.radians(az)), 0, np.cos(np.radians(az))), flat=0.4, behind=True, group=f"tab{az}", lift=-3, only=("3", "2", "2b", "f")) for a, y in jaw.items() for az in {a, -a}]  # fmt: skip
    pad = Q(*on_sheet((-3, -251))[0], 6.4)
    return [
        *tuft(fur, -0.2, -0.4),
        # The light of an ear is on its front.
        *twin(Ball(pad, (3.7, 4.4, 2.9), ear[1], None, group="ear*"), Ball(pad + [1.2, 0.8, 0.3], (2.4, 2.9, 1.9), ear[0], None, group="ear*", crease=None, only=("3", "2", "2b", "f"))),
        snout("0b0907"),
        *tabs,
    ]  # fmt: skip


def armand():
    hair, band = ("95a31b", "7c8714"), ("3578cf", "23508a")
    more = {"group": "tail", "flat": 0.8, "crease": 0.0, "cut": 0.2}
    hung = {"group": "hair", "flat": 0.6, "crease": 0.0, "behind": True, "dusk": 0.0, "wide": (0, 0, 1)}  # fmt: skip
    tube = [2.1, 2.5, 2.5, 2.3, 1.2]
    root = Q(*on_sheet((-34, -248))[0])
    return [
        # Plates of hair on the skull.
        *twin(Line([(6, 1.4), (22, 4.0), (30, 7.6, 1), (17, 10.4, 1), (2, 8.0)], "4d560dff"), Line([(30, 7.6), (50, 6.0), (70, 6.8)], "4d560dff")),
        Line([(0, 1.0), (0, 4.4)], "4d560dff"),
        # Beard below the chin.
        *(Lock([P(0, 20.8) + [-1.2, 0, 0], Q(3.6, 22.4), Q(3.4, 25.0)], [2.0, 2.6, 2.4, 1.0], *hair, wide=(0, 0, 1), flat=0.8, cut=0.4, **k) for k in ({"lift": 30, "open": 0.0, "only": ("3", "2", "2b", "f")}, {"lift": -30, "only": ("4", "4b", "d")})),
        # Band, then the dreadlocks which leave it: one up, one which bends down.
        Puff(on_sheet((-31, -267), (-19, -259), (-22, -247), (-32, -234), (-41, -230.6), (-49, -238), (-46, -252), (-40, -261)), *band, thick=4.6, soft=3.0, bulge=0.9, dark_low=0.7, lift=0.5),
        Lock([root, Q(23.4, -4.6), Q(25.8, -11.4)], tube, *hair, **more),
        Lock([root, Q(27.0, -4.4), Q(32.6, -3.0), Q(28.4, 7.0)], tube, *hair, **more),
        *twin(
            Lock([root, Q(22, -4.4, 3.4), Q(25, -5.0, 8.4)], tube, *hair, **more, only=("2b", "f", "4b", "d")),
            # In front of the ear, then around the nape.
            Lock([Q(16.0, 6, 7.4), Q(17.6, 16, 9.4), Q(16.0, 25.6, 8.2)], tube, *hair, **{**hung, "wide": (1, 0, 0)}),
            Lock([P(134, 6), P(134, 14, 2.4), P(134, 20.4, 3.0)], tube, *hair, **hung),
            Lock([P(160, 6), P(160, 14, 2.8), P(160, 22.4, 4.4)], tube, *hair, **hung),
        ),
        Lock([P(180, 6), P(180, 14, 2.4), P(180, 21.0, 3.2)], tube, *hair, **hung),
    ]  # fmt: skip


BUILT = {
    62: iop_f, 72: osamodas_f, 71: osamodas_m, 102: sacrieur_f, 101: sacrieur_m, 112: sadida_f, 111: sadida_m,
    82: lambda: pandawa(True), 81: lambda: pandawa(False), 31: eniripsa_m, 22: ecaflip_f, 21: ecaflip_m,
    122: sram_f, 121: sram_m, 52: feca_f, 51: feca_m, 132: xelor_f, 131: xelor_m, 41: enutrof_m,
    501: kriss, 505: goultard, 506: amalia, 509: ruel, 511: kabrok, 516: jack, 92: roublarde, 91: roublard, 141: zobal, 142: lambda: zobal(female=True),
    151: lambda: zobal("psycho"), 152: lambda: zobal("psycho", True), 161: lambda: zobal("coward"), 162: lambda: zobal("coward", True),
    502: pita, 503: maude, 504: masked, 507: miranda, 508: evangelyne, 510: chauchane, 512: brumen, 513: harebourg, 514: pan_diego,
    515: ironman, 517: armand, 518: skunk,
}  # fmt: skip

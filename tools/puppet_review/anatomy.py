"""Share the measured drawing between the symbols of the game skeleton.

All bodies of a field sheet use one pose per gender. Coordinates below are
sheet pixels from the foot anchor of the player. Areas are snapped to their
own contour: a polygon only says which limb owns most of an area.
"""

import cv2
import numpy as np

from .trace import PAPER, Z, nearest

# Visible zones, from the furthest to the closest limb.
FEMALE = {
    "far_arm": [
        [(-14, -134), (-4, -132), (-3, -106), (-12, -106)],
        [(20, -112), (40, -112), (40, -80), (22, -80)],
    ],
    "boot_far": [[(9, -62), (24, -62), (34, -22), (24, -10), (12, -10), (9.5, -30)]],
    "boot": [
        [
            (-32, -74),
            (-10, -74),
            (9, -60),
            (9, -30),
            (12, -10),
            (18, 2),
            (12, 16),
            (-32, 16),
        ]
    ],
    "shorts": [[(-8, -101), (24, -102), (25, -84), (20, -81), (2, -84)]],
    "belt": [
        [(-13, -118), (-4, -118), (-4, -109), (20, -109), (20, -100), (-10, -100)]
    ],
    "thigh": [[(-15, -70), (9, -62), (9, -50), (-4, -46), (-15, -56)]],
    "belly": [
        [(-11, -134), (17, -142), (18, -118), (14, -109), (-6, -109), (-10, -118)]
    ],
    "buckle": [
        [
            (5, -111),
            (9, -114),
            (14, -121),
            (22, -121),
            (25, -111),
            (22, -100),
            (15, -99),
            (6, -103),
        ]
    ],
    "torso": [
        [
            (-14, -170),
            (16, -170),
            (24, -150),
            (18, -138),
            (8, -132),
            (-9.5, -132),
            (-9, -139),
            (-3, -147),
            (-7, -158),
        ]
    ],
    "neck": [
        [(-15, -192), (12, -192), (12, -168), (6, -169), (-3, -166.5), (-14, -169)]
    ],
    "arm": [
        [
            (-14, -169),
            (-6, -158),
            (-3, -148),
            (-9.5, -139),
            (-10, -131),
            (-12, -113),
            (3, -86),
            (15, -87),
            (24, -80),
            (25, -56),
            (0, -52),
            (-18, -66),
            (-32, -102),
            (-24, -145),
        ]
    ],
}
MALE = {
    "far_arm": [[(19, -114), (38, -114), (38, -68), (20, -68)]],
    "boot_far": FEMALE["boot_far"],
    "boot": FEMALE["boot"],
    "shorts": [[(-2, -101), (22, -101), (22, -81), (6, -84)]],
    "belt": [[(-8, -110), (20, -110), (20, -100), (-2, -100)]],
    "thigh": [[(-18, -64), (6, -56), (6, -50), (-6, -46), (-18, -56)]],
    "belly": [[(-10, -127), (20, -127), (18, -110), (-8, -108)]],
    "buckle": FEMALE["buckle"],
    "torso": [
        [
            (-16, -171),
            (4, -178),
            (12, -174),
            (22, -154),
            (20, -127),
            (-9, -127),
            (-4, -142),
            (-3, -156),
            (-18, -160),
        ]
    ],
    "neck": [[(-16, -192), (6, -192), (3, -170), (-3, -166), (-16, -168)]],
    "arm": [
        [
            (-22, -160),
            (-10, -160),
            (-2, -154),
            (-1, -146),
            (-5, -138),
            (-9, -125),
            (-9, -113),
            (3, -98),
            (6, -85),
            (20, -85),
            (22, -70),
            (24, -52),
            (4, -52),
            (-6, -47),
            (-22, -66),
            (-32, -105),
            (-26, -142),
        ]
    ],
}
ORDER = list(FEMALE)

# Areas which overlap the zone of another limb on one player only.
LOCKS = [(-15, -200), (18, -200), (18, -164), (4, -167), (-6, -181), (-15, -184)]
TAIL = [(-60, -100), (-24, -100), (-24, -70), (-60, -70)]
WINGS = [(-80, -189), (-57, -190), (-28, -181), (-16, -160), (-19, -140), (-80, -140)]
EXTRA = {
    101: [("head", [(-10, -200), (4, -200), (3, -171), (0, -170), (-9, -184)])],
    102: [("head", [(-14, -200), (14, -200), (14, -165), (10, -165), (-13, -183)])],
    112: [("head", LOCKS)],
    22: [("head", LOCKS), ("belt", TAIL)],
    52: [("head", LOCKS)],
    132: [
        (
            "head",
            [(-16, -200), (18, -200), (18, -168), (2, -172), (-3, -178), (-16, -178)],
        )
    ],
    31: [("head", [(-10, -200), (14, -200), (14, -164), (6, -164), (-9, -182)])],
    41: [("head", [(4, -200), (40, -200), (40, -145), (4, -145)])],
    111: [("head", [(2, -200), (30, -200), (30, -155), (8, -166)])],
    71: [("belt", TAIL)],
    72: [("belt", TAIL)],
    21: [("belt", TAIL)],
}


class Frame:
    """Sheet pixels from the foot anchor, on the samples of a drawing."""

    def __init__(self, shape, female, origin, scale=1.0):
        self.shape = shape
        self.female = female
        self.origin = origin
        self.scale = scale

    def polygon(self, points):
        """Sheet pixels from the anchor to a mask of samples."""
        p = (np.float64(points) * self.scale + self.origin) * Z
        m = np.zeros(self.shape, "uint8")
        cv2.fillPoly(m, [np.round(p * 16).astype("int32")], 1, shift=4)
        return m > 0


class Body(Frame):
    """Zones of one player, in the samples of its measured drawing."""

    def __init__(
        self,
        drawing,
        female,
        origin,
        scale=1.0,
        zones=None,
        extra=(),
        gaps=(),
    ):
        super().__init__(drawing.area.shape, female, origin, scale)
        self.drawing = drawing
        zones = zones or (FEMALE if female else MALE)
        rough = np.zeros(self.shape, "int32")
        for i, name in enumerate(ORDER, 1):
            for poly in zones[name]:
                rough[self.polygon(poly)] = i
        for poly in gaps:
            # A gap between two limbs shows the pitch, not a white patch.
            m = self.polygon(poly)
            for k in np.unique(drawing.area[m & drawing.inside]):
                whole = drawing.area == k
                if (
                    drawing.color[k][0] > 96
                    and np.abs(drawing.color[k][1:]).sum() < 4
                    and (m & whole).sum() > 0.7 * whole.sum()
                ):
                    drawing.inside &= ~whole | drawing.lines
        owner = np.full(self.shape, -1, "int32")
        for k in range(len(drawing.color)):
            m = drawing.area == k
            if not m.any():
                continue
            count = np.bincount(rough[m], minlength=len(ORDER) + 1)
            # Only bare skin, gloves and shirts run from one limb to the next.
            keep = [
                i
                for i in np.flatnonzero(count > 0.04 * count.sum())
                if i and ORDER[i - 1] in ("arm", "torso", "belly", "far_arm")
            ]
            if count.argmax() not in keep:
                keep = [count.argmax()]
            local = m & np.isin(rough, keep)
            if len(keep) == 1:
                owner[m] = keep[0]
            else:
                owner[m] = _closest(rough, local, m)[m]
        for name, poly in extra:
            m = self.polygon(poly)
            for k in np.unique(drawing.area[m]):
                whole = drawing.area == k
                if k >= 0 and (m & whole).sum() > 0.6 * whole.sum():
                    owner[whole] = 0 if name == "head" else ORDER.index(name) + 1
        # A line belongs to the closest limb, the one in front on a border.
        ranks = np.unique(owner[drawing.inside & ~drawing.lines])
        ranks = sorted(ranks, key=lambda k: len(ORDER) + 1 if k == 0 else k)
        gap = [
            cv2.distanceTransform(
                (~((owner == k) & drawing.inside & ~drawing.lines)).astype("uint8"),
                cv2.DIST_L2,
                5,
            )
            for k in ranks
        ]
        closest = np.min(gap, axis=0)
        for k, far in zip(ranks, gap):
            front = (far <= 1.6 * Z) & (far <= closest + 1.5 * Z)
            owner[drawing.lines & ((far <= closest) | front)] = k
        owner[~drawing.inside] = PAPER
        self.owner = owner

    def zone(self, name):
        return self.owner == (0 if name == "head" else ORDER.index(name) + 1)


def _closest(rough, valid, m):

    return nearest(np.where(valid, rough, 0), valid) if valid.any() else rough

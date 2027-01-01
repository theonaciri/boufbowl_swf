"""Give every measured head its own set of expressions.

The match timelines ask for a neutral face and eight others. All of them keep
the measured head. The eye is lifted off the face, then the pose of the
eyelids seen on the native heads is drawn at the same place.
"""

from copy import copy

import cv2
import numpy as np

from .light import pieces, sight
from .tint import code
from .tint import rgb as tone
from .trace import Piece, Z, curves, disc, hexa, rgb

EYES = {
    2: [
        (16, -190),
        (18, -203),
        (24, -214),
        (30, -215),
        (35.5, -207),
        (35.5, -190),
        (32, -179.5),
        (28, -175),
        (20, -177),
    ],
    1: [
        (10.5, -205),
        (20, -209),
        (39, -198),
        (37, -186),
        (31, -177),
        (24, -174),
        (16, -177),
        (12, -188),
    ],
    82: [
        (17, -190),
        (19, -203),
        (25, -212.5),
        (30, -213),
        (33.5, -206),
        (33.5, -190),
        (31, -180),
        (27, -176.5),
        (21, -178),
    ],
    101: [
        (5, -183),
        (12, -190),
        (14, -204),
        (22, -208),
        (39, -197),
        (37, -186),
        (31, -177),
        (18, -172),
        (12, -172),
    ],
    92: [(12, -199), (18, -207), (31, -207), (33, -190), (25, -178), (14, -182)],
}
MASKS = (
    121,
    131,
    132,
    141,
    142,
    151,
    152,
    161,
    162,
    504,
    513,
    515,
    516,
)  # Skulls and goggles: no eyelid to close.
BEARDS = (41, 505, 509)
SETS = ("neutre",) + tuple(f"expression0{i}" for i in range(1, 10))


def arc(points, w0, w1):
    """Tapered brush stroke along a polyline."""
    p = np.float64(points)
    t = np.linspace(0, 1, 25)
    n = len(p) - 1
    q = sum(
        _choose(n, i) * t[:, None] ** i * (1 - t[:, None]) ** (n - i) * p[i]
        for i in range(n + 1)
    )
    d = np.gradient(q, axis=0)
    d = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    w = (w0 + (w1 - w0) * np.sin(np.pi * t))[:, None] / 2
    return np.vstack([q + d * w, (q - d * w)[::-1]])


def _choose(n, k):
    from math import comb

    return comb(n, k)


class Face:
    def __init__(self, id, drawing, body, head, skin):
        self.id = id
        self.d = drawing
        self.body = body
        self.head = head
        self.female = body.female
        if id in MASKS:
            return
        eye = (
            body.polygon(EYES.get(id) or EYES[2 if body.female else 1]) & drawing.inside
        )
        area = drawing.area
        parts = [
            k
            for k in np.unique(area[eye & (area >= 0)])
            if (eye & (area == k)).sum() > 0.62 * (area == k).sum()
        ]
        patch = [k for k in parts if id == 81 and 24 < drawing.color[k][0] < 46]
        parts = [k for k in parts if k not in patch]
        socket = np.isin(area, parts) & drawing.inside
        if not socket.any():
            raise ValueError(f"No eye found on {id}")
        blank = copy(drawing)
        # The skin or mask around the eye makes the eyelids.
        ring = (
            (cv2.dilate(socket.astype("uint8"), disc(3 * Z)) > 0)
            & ~socket
            & (area >= 0)
        )
        ring &= self.head
        ids, count = np.unique(
            area[ring & eye] if (ring & eye).any() else area[ring], return_counts=True
        )
        lid = ids[count.argmax()]
        # Prefer bare skin to a fringe or a hat next to the eye.
        near = [k for k in ids if np.linalg.norm(drawing.color[k] - skin) < 12]
        if near and id not in (91, 92, 502):
            lid = max(near, key=lambda k: count[list(ids).index(k)])
        if patch:
            lid = max(patch, key=lambda k: (area == k).sum())
        self.skin = drawing.color[lid]
        blank.area = np.where(socket, lid, area)
        near = cv2.dilate(socket.astype("uint8"), disc(1.6 * Z)) > 0
        other = (
            drawing.inside & ~socket & (np.abs(self._tones() - self.skin).sum(2) > 6)
        )
        other = cv2.dilate((other & ~drawing.lines).astype("uint8"), disc(1.5 * Z)) > 0
        gone = (
            drawing.lines
            & near
            & (~other | (cv2.erode(eye.astype("uint8"), disc(2 * Z)) > 0))
        )
        blank.lines = drawing.lines & ~gone
        self.blank = blank
        self.lifted = (socket | gone) & head
        # Eyelids slide under the fringe and the hat.
        same = np.abs(self._tones(blank) - self.skin).sum(2) < 6
        self.room = (same | (self.lifted & eye)) & head & ~blank.lines
        ys, xs = np.nonzero(socket)
        o = np.float64(body.origin) * Z
        k = body.scale * Z
        self.box = (
            (np.percentile(xs, 1) - o[0]) / k,
            (np.percentile(ys, 1) - o[1]) / k,
            (np.percentile(xs, 99) - o[0]) / k,
            (np.percentile(ys, 99) - o[1]) / k,
        )

    def _tones(self, d=None):
        d = d or self.d
        return np.float32(d.color)[np.maximum(d.area, 0)]

    def paint(self, points, color):
        m = self.body.polygon(points) & self.room
        c = color
        if not isinstance(color, str):
            c = hexa(rgb(np.float32(color)[None])[0])
            self.fleshy.add(c)
        return Piece(curves(m, turd=4, smooth=0.6), c)

    def layers(self, name, tint):
        """Keys and pieces of one expression. The head itself is shared."""
        if self.id in MASKS or name not in SETS:
            return [("head", lambda: pieces(self.d, self.head, tint))]
        lifted = cv2.dilate(self.lifted.astype("uint8"), disc(1)) > 0
        base = ("blank", lambda: pieces(self.blank, self.head, tint))
        eye = ("eye", lambda: sight(self.d, lifted, self.skin, tint))
        if name in ("neutre", "expression01"):
            return [base, eye]
        channel, _ = tint(hexa(rgb(self.skin[None])[0]))

        def tinted(piece):
            # Eyelids and creases follow the skin, whatever their shade.
            if channel and piece.color in self.fleshy:
                main = np.maximum(tint.main[channel], 6)
                grey = code(tone(piece.color) * 128 / main)
                return Piece(piece.path, grey, channel)
            return piece

        self.fleshy = set()
        lids = (name, lambda: [tinted(p) for p in self.lids(name) if p.path])
        if name in ("expression02", "expression03", "expression09"):
            return [base, eye, lids]
        return [base, lids]

    def lids(self, name):
        x0, y0, x1, y1 = self.box
        w, h = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        dark = self.skin[0] < 28
        ink = "f4f1ea" if dark else "15100f"
        crease = self.skin * np.float32([0.55, 1, 1])
        lean = 0.16 if self.female else 0.1

        def at(u, v):
            # Eye coordinates from -1 to 1, leaning with the profile.
            return cx + u * w / 2 - v * h / 2 * lean, cy + v * h / 2

        if name in ("expression02", "expression03", "expression09"):
            left, right = {
                "expression02": (-0.62, 0.08),
                "expression03": (-0.42, -0.42),
                "expression09": (-0.7, -0.05),
            }[name]
            if not self.female:
                left, right = left + 0.12, right + 0.22
            yield self.paint(
                [at(-1.25, left), at(1.2, right), at(1.25, -1.35), at(-1.25, -1.35)],
                self.skin,
            )
            yield self.paint(
                arc(
                    [at(-1.2, left), at(0, (left + right) / 2 - 0.02), at(1.12, right)],
                    1.2,
                    2.4,
                ),
                ink,
            )
        if name == "expression09" and self.id not in BEARDS:
            front = 34 if self.female else 33
            mouth = [
                (front - 14, -177),
                (front - 1, -178.5),
                (front - 1.5, -171),
                (front - 7, -167.5),
                (front - 13, -170),
            ]
            m = self.body.polygon(mouth) & self.head
            yield Piece(curves(m), "8d2b26")
            m = (
                self.body.polygon(
                    [mouth[0], mouth[1], (front - 1.5, -175), (front - 13.6, -174)]
                )
                & self.head
            )
            yield Piece(curves(m, turd=4), "ffffff")
        if name == "expression04":
            yield self.paint(
                arc(
                    [at(-1.0, 0.55), at(-0.5, -0.65), at(0.9, -0.25), at(0.8, 0.5)],
                    1.6,
                    4.4,
                ),
                ink,
            )
            yield self.paint(
                arc([at(-0.9, -0.75), at(0, -0.55), at(0.9, -0.95)], 0.8, 1.5), crease
            )
        if name == "expression06":
            yield self.paint(
                arc(
                    [at(-1.0, 0.45), at(-0.7, -0.55), at(0.7, -0.6), at(0.95, 0.4)],
                    1.4,
                    4.2,
                ),
                ink,
            )
            yield self.paint(
                arc([at(-0.8, -0.9), at(0, -1.2), at(0.8, -0.85)], 0.8, 1.5), crease
            )
        if name == "expression05":
            for k, c in ((1.04, ink), (0.76, "ffffff" if not dark else "2a231b")):
                yield self.paint(
                    [
                        at(k * np.cos(t), (k - 0.02) * np.sin(t))
                        for t in np.linspace(0, 6.28, 40)
                    ],
                    c,
                )
        if name == "expression07":
            lid = self.skin * np.float32([0.86, 1, 1])
            yield self.paint(
                [at(np.cos(t), 0.95 * np.sin(t)) for t in np.linspace(0, 6.28, 40)], lid
            )
            yield self.paint(
                arc(
                    [at(-1.0, 0.15), at(-0.7, 1.25), at(0.6, 1.25), at(0.95, 0.2)],
                    1.2,
                    3.6,
                ),
                ink,
            )
        if name == "expression08":
            for k, c in ((1.04, ink), (0.8, "ffffff" if not dark else "2a231b")):
                yield self.paint(
                    [
                        at(k * np.cos(t), k * np.sin(t))
                        for t in np.linspace(0, 6.28, 40)
                    ],
                    c,
                )
            t = np.linspace(0.4, 10.6, 60)
            r = t / 10.6 * 0.8
            line = np.array([at(a * np.cos(b), a * np.sin(b)) for a, b in zip(r, t)])
            d = np.gradient(line, axis=0)
            d = (
                np.stack([-d[:, 1], d[:, 0]], 1)
                / np.linalg.norm(d, axis=1)[:, None]
                * 0.95
            )
            for i in range(0, 59, 6):
                j = min(i + 7, 60)
                yield self.paint(
                    np.vstack([(line + d)[i:j], (line - d)[i:j][::-1]]), ink
                )

"""Rotating head: exact vector shapes on a skull measured on the native heads.

The five original players share one skull. Its front and its profile give the
half width, the half depth and the middle of every horizontal section. Turned to
the other angles, that solid follows the native outlines within 0.4 pixel at 2
and 4, and 0.8 pixel at 2b and 4b, which the originals draw more freely. The
turns and the pitch were fitted on marks seen in several angles (tips of locks,
corners of a fringe, buns), found again within a pixel on average.
Hair, hats and horns are placed on it once, then
projected, hidden by the skull and drawn with the flat tones and the hairline of
the originals.

The camera of the match looks slightly down: from the front, a hair line comes
lower and a bun rises; from behind it is the reverse. `PITCH` is that angle.

Units are pixels of the native head symbols. A point on the skull is an azimuth
(0 on the nose, 90 on the ear in sight, 180 behind) and a height from the top.
A point in space is F (front), Y (down) and N (towards the ear in sight).
"""

from itertools import pairwise

import numpy as np
from shapely.affinity import translate
from shapely.geometry import (
    GeometryCollection,
    LineString,
    MultiLineString,
    MultiPoint,
    Polygon,
)
from shapely.ops import linemerge, unary_union

# Height, half width, half depth and middle of the skull, every second pixel.
EGG = np.array([
    (0.0, 0.0, 0.0, -1.1), (0.25, 2.15, 2.4, -1.1), (0.75, 3.85, 4.0, -1.0), (1.25, 5.0, 5.0, -1.0),
    (2.25, 6.35, 6.5, -0.9), (3.25, 7.3, 7.6, -0.8), (4.25, 7.98, 8.5, -0.7), (6.25, 8.75, 9.7, -0.5),
    (8.25, 8.8, 10.4, -0.4), (10.25, 8.5, 10.65, -0.1), (12.25, 8.12, 10.5, 0.3), (14.25, 7.75, 9.75, 0.9),
    (16.25, 7.4, 8.3, 1.6), (18.25, 6.95, 6.4, 2.5), (20.25, 5.38, 4.8, 3.7), (21.25, 3.6, 3.6, 4.5),
    (22.25, 1.4, 2.0, 5.1), (22.6, 0.0, 0.0, 5.2),
])  # fmt: skip
CHIN = 22.6
# Turn of the head, middle on the canvas, width of the skull, then how far the
# originals let what hangs behind the head reach, over its true projection.
VIEWS = {
    "f": (0, 11.15, 1.0, 1.0),
    "2b": (20, 10.95, 1.0, 1.35),
    "2": (43, 9.8, 1.03, 1.12),
    "3": (64, 10.45, 1.0, 1.0),
    "4": (128, 10.35, 1.05, 0.82),
    "4b": (152, 11.3, 1.1, 0.72),
    "d": (180, 11.35, 1.0, 1.0),
}
PITCH = np.radians(12)
MIDDLE = 9.6  # Height of the centre of the skull.
LINE = "00000073"
LEVEL = 0.3  # Depth of what lies on the skull.
WIDTH = 6  # Twips. The game never draws a line thinner than one screen pixel.


def _smooth():
    """Sections evenly spaced along the outline, without the corners of the table."""
    n, pad = 400, 60
    t = np.linspace(0, np.pi, n)
    k = np.arccos(1 - 2 * EGG[:, 0] / CHIN)
    w = np.exp(-0.5 * (np.arange(-pad, pad + 1) / 9) ** 2)
    w /= w.sum()
    out = [t]
    for i, sign in ((1, -1), (2, -1), (3, 1)):
        v = np.interp(t, k, EGG[:, i])
        ends = (2 * v[0] - v[pad:0:-1], 2 * v[-1] - v[-2 : -pad - 2 : -1]) if sign > 0 else (-v[pad:0:-1], -v[-2 : -pad - 2 : -1])  # fmt: skip
        out.append(np.convolve(np.r_[ends[0], v, ends[1]], w, "valid"))
    return out


SECTIONS = _smooth()


def section(y):
    """Half width, half depth and middle at a height."""
    y = np.clip(np.asarray(y, float), 0, CHIN)
    t = np.arccos(1 - 2 * y / CHIN)
    return [np.interp(t, SECTIONS[0], SECTIONS[i]) for i in (1, 2, 3)]


def angles(view):
    """Turn of the round skull, a little wider than long, and its sine and cosine."""
    turn = np.radians(VIEWS[view][0])
    return np.arctan2(1.18 * np.sin(turn), np.cos(turn)), np.sin(turn), np.cos(turn)


def polar(y):
    return np.arccos(np.clip(1 - 2 * np.asarray(y, float) / CHIN, -1, 1))


def thickness(out, az):
    """Height of a layer above the skull: one value, or front, back and top."""
    if np.isscalar(out):
        return out, out
    front, back, top = out
    return front + (back - front) * (1 - np.cos(np.radians(az))) / 2, top


def on_canvas(az, y, view, out=0.0):
    """Place points of the skull on a view. The last value is positive in sight."""
    out, top = thickness(out, az)
    e, s, c = angles(view)
    _turn, cx, wide, _ = VIEWS[view]
    t, a = polar(y), np.radians(np.asarray(az, float)) - e
    right, up, near = np.sin(t) * np.sin(a), np.cos(t), np.sin(t) * np.cos(a)
    up, near = up * np.cos(PITCH) - near * np.sin(PITCH), near * np.cos(PITCH) + up * np.sin(PITCH)  # fmt: skip
    v = CHIN * (1 - np.clip(up, -1, 1)) / 2
    b, a, m = section(v)
    # On the outline, whatever the section, when the depth is zero.
    sine = right / (np.sqrt(np.maximum(1 - up * up, 1e-9)))
    half = np.hypot(a * s, b * c) + out
    lift = np.clip(up, 0, 1) * top
    return np.stack([cx + wide * (half * sine - m * s), v - lift, near], -1)


def from_canvas(x, y, view="3"):
    """Azimuth and height of the point of the skull seen at a place of the profile."""
    e, s, c = angles(view)
    _turn, cx, wide, _ = VIEWS[view]
    b, a, m = section(y)
    up = 1 - 2 * np.clip(y, 0, CHIN) / CHIN
    ring = np.sqrt(max(1 - up * up, 0))
    sine = np.clip(((x - cx) / wide + m * s) / np.hypot(a * s, b * c), -1, 1)
    right, near = ring * sine, ring * np.sqrt(1 - sine**2)
    top = up * np.cos(PITCH) + near * np.sin(PITCH)
    near = near * np.cos(PITCH) - up * np.sin(PITCH)
    return float(np.degrees(np.arctan2(right, near) + e)), float(CHIN * (1 - top) / 2)


def S(x, y, corner=0):
    """Point of the skull seen at a place of the profile."""
    return (*from_canvas(x, y), corner)


def F(x, y, corner=0):
    """Point of the skull seen at a place of the front view."""
    return (*from_canvas(x, y, "f"), corner)


def P(az, y, out=0.0):
    """Point in space on the skull, or `out` pixels above it."""
    az = np.radians(float(az))
    b, a, m = section(y)
    lift = max(0.0, np.cos(polar(y))) * out
    return np.array([m + (a + out) * np.cos(az), y - lift, (b + out) * np.sin(az)])


def Q(x, y, n=0.0):
    """Point in space seen at a place of the profile, `n` pixels to the side."""
    turn, cx, *_ = VIEWS["3"]
    s, c = np.sin(np.radians(turn)), np.cos(np.radians(turn))
    f = (cx - x + n * c) / s
    near = f * c + n * s
    return np.array(
        [f, MIDDLE + (y - MIDDLE - near * np.sin(PITCH)) / np.cos(PITCH), n]
    )


def project(p, view):
    """Place points in space on the canvas of a view. The last value is depth."""
    turn, cx, _wide, reach = VIEWS[view]
    s, c = np.sin(np.radians(turn)), np.cos(np.radians(turn))
    f, y, n = np.moveaxis(np.asarray(p, float), -1, 0)
    near = f * c + n * s
    return np.stack([cx + n * c - np.where(f < 0, f * reach, f) * s, MIDDLE + (y - MIDDLE) * np.cos(PITCH) + near * np.sin(PITCH), near], -1)  # fmt: skip


def spline(points, closed=False, step=14):
    """Smooth line through points. A third value of 1 marks a corner."""
    p = np.array([q[:2] for q in points], float)
    sharp = [len(q) > 2 and q[2] for q in points]
    n = len(p)
    if closed:
        p = np.vstack([p, p[:1]])
        sharp = [*sharp, sharp[0]]
    out = [p[0]]
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        long = np.hypot(*(b - a))

        def slope(j, long=long):
            if sharp[j]:
                return None
            before = p[j - 1] if j > 0 else (p[n - 1] if closed else None)
            after = p[j + 1] if j + 1 < len(p) else (p[1] if closed else None)
            if before is None or after is None:
                return None
            u, v = p[j] - before, after - p[j]
            lu, lv = np.hypot(*u) + 1e-9, np.hypot(*v) + 1e-9
            d = (u / lu * lv + v / lv * lu) / (lu + lv)
            return d * long

        m0, m1 = slope(i), slope(i + 1)
        chord = b - a
        if m0 is None and m1 is None:
            m0 = m1 = chord
        elif m0 is None:
            m0 = 1.5 * chord - 0.5 * m1
        elif m1 is None:
            m1 = 1.5 * chord - 0.5 * m0
        t = np.linspace(0, 1, step + 1)[1:, None]
        h = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2  # fmt: skip
        out += list(h[0] * a + h[1] * m0 + h[2] * b + h[3] * m1)
    return np.array(out)


def solid(p):
    """Valid polygon, without slivers."""
    p = p if hasattr(p, "geom_type") else Polygon(p)
    p = p.buffer(0)
    return p.buffer(-0.01).buffer(0.01)


def shapes(g):
    if g.is_empty:
        return []
    if hasattr(g, "geoms"):
        return [q for k in g.geoms for q in shapes(k)]
    return [g]


def areas(g):
    return [k for k in shapes(g) if k.geom_type == "Polygon" and k.area > 0.03]


def strands(g):
    lines = [k for k in shapes(g) if k.geom_type in ("LineString", "LinearRing")]
    if not lines:
        return []
    merged = linemerge([LineString(k.coords) for k in lines]) if len(lines) > 1 else lines[0]  # fmt: skip
    return [k for k in shapes(merged) if k.length > 0.35]


# ---------------------------------------------------------------- few points


def _run(p, tolerance, loop=False, calm=9, free=False):
    """Quadratic curves with shared tangents along a smooth run of points."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(3, int(np.ceil(s[-1] / 0.08)) + 1)
    u = np.linspace(0, s[-1], n)
    u_step = u[1]
    q = np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)
    if n > calm + 3:
        w = np.hanning(calm)[1:-1]
        w /= w.sum()
        pad = len(w) // 2
        ends = (q[-pad - 1 : -1], q[1 : pad + 1]) if loop else (2 * q[0] - q[pad:0:-1], 2 * q[-1] - q[-2 : -pad - 2 : -1])  # fmt: skip
        ext = np.vstack([ends[0], q, ends[1]])
        q = np.stack([np.convolve(ext[:, k], w, "valid") for k in (0, 1)], 1)
        if not loop:
            q[0], q[-1] = p[0], p[-1]
    d = np.gradient(q, axis=0)
    if loop:
        d[0] = d[-1] = q[1] - q[-2]
    d /= np.hypot(*d.T)[:, None] + 1e-12
    out = []

    def curve(i, j):
        """Control point of the arc from i to j, if it follows the points."""
        a, b, u, v = q[i], q[j], d[i], d[j]
        chord = b - a
        size = np.hypot(*chord)
        if size < 0.6 * (u_step * (j - i)):
            return None
        line = np.abs((q[i : j + 1] - a) @ np.array([-chord[1], chord[0]])) / (size + 1e-9)  # fmt: skip
        flat = chord / size
        if line.max() < tolerance * 0.5 and (
            not free or min(u @ flat, v @ flat) > 0.985
        ):
            return "L", None
        t = np.linspace(0, 1, 22)[1:-1, None]

        def far(c):
            x = (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b
            return np.hypot(*(x[:, None] - q[None, i : j + 1]).transpose(2, 0, 1)).min(1).max()  # fmt: skip

        cross = u[0] * v[1] - u[1] * v[0]
        if abs(cross) > 1e-4:
            k = (chord[0] * v[1] - chord[1] * v[0]) / cross
            m = (chord[0] * u[1] - chord[1] * u[0]) / cross
            if 0 < k <= 3 * size and -3 * size <= m < 0:
                c = a + k * u
                if far(c) < tolerance:
                    return "Q", c
        if free:
            # The closest curve, whose ends may turn a little from the line.
            w = np.linspace(0, 1, j - i + 1)[:, None]
            g = 2 * w * (1 - w)
            c = (g * (q[i : j + 1] - (1 - w) ** 2 * a - w * w * b)).sum(0) / max((g * g).sum(), 1e-9)  # fmt: skip
            bend = lambda p, d: p @ d / (np.hypot(*p) + 1e-9)
            if bend(c - a, u) > 0.96 and bend(b - c, v) > 0.96 and far(c) < tolerance:
                return "Q", c
        return None

    i = 0
    end = len(q) - 1
    while i < end:
        good, low, high = (min(i + 1, end), ("L", None)), i + 1, end
        r = curve(i, end)
        if r:
            good = end, r
        else:
            while high - low > 1:
                k = (low + high) // 2
                r = curve(i, k)
                if r:
                    good, low = (k, r), k
                else:
                    high = k
        j, (kind, c) = good
        # Never leave a crumb for the last curve.
        if j < end and end - j < 6 and end - i > 12:
            j = (i + end) // 2
            r = curve(i, j)
            if r:
                kind, c = r
        out.append((kind, c, q[j]))
        i = j
    return out


def corners(p, closed, angle=32, reach=0.22):
    """Indices where the line turns sharply."""
    n = len(p) - 1 if closed else len(p)
    q = p[:n]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    total = s[-1]

    def at(x):
        x = x % total if closed else np.clip(x, 0, total)
        return np.stack([np.interp(x, s, p[:, 0]), np.interp(x, s, p[:, 1])], 1)

    r = min(reach, total / 8)
    a, b = q - at(s[:n] - r), at(s[:n] + r) - q
    turn = np.abs(np.degrees(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))))  # fmt: skip
    found = []
    for i in np.argsort(-turn):
        if turn[i] < angle:
            break
        if not closed and i in (0, n - 1):
            continue
        gap = [abs(s[i] - s[j]) for j in found]
        if closed:
            gap = [min(g, total - g) for g in gap]
        if not gap or min(gap) > 1.4 * r:
            found.append(int(i))
    return sorted(found)


def fit(points, closed=True, tolerance=0.055, calm=9, angle=32, reach=0.22, free=False):  # fmt: skip
    """SVG path with as few curves as possible, sharp corners kept."""
    p = np.asarray(points, float)
    keep = np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-4]
    p = p[keep]
    if len(p) < 3:
        return "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in p)
    if closed:
        if np.hypot(*(p[0] - p[-1])) > 1e-6:
            p = np.vstack([p, p[:1]])
        c = corners(p, True, angle, reach)
        k = c[0] if c else int(np.argmin(p[:-1, 1]))
        p = np.vstack([p[k:-1], p[: k + 1]])
    cuts = corners(p, False, angle, reach)
    marks = [0, *cuts, len(p) - 1]
    loop = closed and not cuts and not corners(p, True, angle, reach)
    runs = [r for a, b in pairwise(marks) if b > a for r in _run(p[a : b + 1], tolerance, loop, calm, free)]  # fmt: skip
    d = f"M{p[0, 0]:.3f} {p[0, 1]:.3f}"
    for kind, c, e in runs:
        d += f"L{e[0]:.3f} {e[1]:.3f}" if kind == "L" else f"Q{c[0]:.3f} {c[1]:.3f} {e[0]:.3f} {e[1]:.3f}"  # fmt: skip
    return d + ("Z" if closed else "")


def redraw(loops, tolerance=0.075):
    """Traced outlines, in pixels of the head, with few curves and no wobble."""
    d = ""
    for q in loops:
        if len(q) < 3 or abs(Polygon(q).area) < 0.15:
            continue
        d += fit(
            np.vstack([q, q[:1]]),
            True,
            tolerance,
            calm=15,
            angle=38,
            reach=0.3,
            free=True,
        )
    return d


LOOSE = 0.15  # Pixels a curve may leave its border: less than the line which hides it.


def outline(g, tolerance=LOOSE):
    """Path of an area, holes included."""
    d = ""
    for k in areas(g):
        for ring in (k.exterior, *k.interiors):
            if abs(Polygon(ring).area) > 0.1:
                d += fit(np.array(ring.coords), True, tolerance, angle=36, free=True)
    return d


def stroke(lines, tolerance=LOOSE):
    return "".join(fit(np.array(k.coords), False, tolerance, angle=36, free=True) for k in strands(lines) if k.length > 0.4)  # fmt: skip


# ------------------------------------------------------------------- pieces


class Piece:
    """Something drawn once in space. `group` joins neighbours in one outline."""

    group = None
    rear = None  # Its group from behind, when it is another one.
    lift = 0.0  # Added to the depth which sorts the pieces.
    only = None  # Views where it is drawn.
    ink = LINE
    line = True
    dusk = None  # Height given to the common shade of the hair, if it has it.
    plain = False  # Without inner line from behind.
    open = None  # Reach of its line inside the head, when it grows from the skin.
    behind = False  # Always hidden by the face, always over the back.
    under = False  # Below what lies on the skull, as an ear below the hair.
    crease = 0.35  # Part of a lock without a line inside its group.
    night = False  # Grows from the shade of the head: nothing of it lies elsewhere.

    def __init_subclass__(cls):
        # The outline of a piece serves its shade, its line and its neighbours.
        if draw := cls.__dict__.get("body"):

            def body(self, view):
                if view not in self.known:
                    self.known[view] = draw(self, view)
                return self.known[view]

            cls.body = body

    def __init__(self, tone, shade=None, **more):
        self.known = {}
        self.tone = tone
        self.dark = shade
        for k, v in more.items():
            if not hasattr(type(self), k):
                raise TypeError(k)
            setattr(self, k, v)

    def mirrored(self):
        from copy import copy

        out = copy(self)
        out.known = {}
        out.flip()
        for k in ("group", "rear"):
            if (getattr(self, k) or "").endswith("*"):
                setattr(out, k, getattr(self, k) + "'")
        return out


def night(view, body, lower=0.0):
    """Part of a body in the common shade, which may start lower."""
    q = SHADE[view]
    if not q or body.is_empty:
        return Polygon()
    area = Polygon(spline([(x, y + lower, abs(x) > 24 or y > 39) for x, y in q], True))
    return area.buffer(0).intersection(body)


def twin(*pieces):
    """The same pieces on both sides of the head."""
    return [q for p in pieces for q in (p.mirrored(), p)]


class Patch(Piece):
    """Area lying on the skull: hair line, mask, spots, bands, shades."""

    out = 0.12
    shades = ()  # Darker areas: (points) for all views, or (points, views).
    decor = ()  # Areas of another tone: (tone, points), with a line if a third value.
    closed = True

    def __init__(self, points, tone, shade=None, **more):
        super().__init__(tone, shade, **more)
        self.points = list(points)

    def flip(self):
        self.points = [(-q[0], *q[1:]) for q in self.points][::-1]
        turn = lambda pts: [(-q[0], *q[1:]) for q in pts][::-1]
        self.decor = [(k[0], turn(k[1]), *k[2:]) for k in self.decor]
        self.shades = [
            (turn(s[0]), s[1]) if isinstance(s[1], (str, tuple)) and isinstance(s[0], list) else turn(s)
            for s in self.shades
        ]  # fmt: skip

    def area(self, view, points=None):
        return on_skull(spline(points or self.points, True), view, self.out)

    def body(self, view):
        # Nothing thinner than a line on the edge of the skull.
        return unary_union([k for k in areas(self.area(view)) if not k.buffer(-0.16).is_empty])  # fmt: skip

    def shadow(self, view):
        out = [] if self.dusk is None else [night(view, self.body(view), self.dusk)]
        for s in self.shades:
            views = None
            if isinstance(s, tuple):
                s, views = s
            if views is None or view in views:
                out.append(self.area(view, s))
        return unary_union(out) if out else Polygon()

    def depth(self, view):
        return LEVEL


def horizon(view, az):
    """Lowest visible height for each azimuth."""
    a = np.radians(az) - angles(view)[0]
    return CHIN * (1 - np.cos(np.arctan2(np.tan(PITCH), -np.cos(a)))) / 2


def on_skull(q, view, out):
    """Visible part of an area given by azimuth and height, on the canvas."""
    region = solid(Polygon(q))
    if region.is_empty:
        return region
    e = np.degrees(angles(view)[0])
    # Two halves, so that no outline goes twice through the top.
    parts = []
    for low, high in ((e - 180, e), (e, e + 180)):
        az = np.linspace(low, high, 121)
        seen = Polygon(np.vstack([np.c_[az, horizon(view, az)], [(high, 0), (low, 0)]]))
        for shift in (-720, -360, 0, 360, 720):
            part = translate(region, shift).intersection(seen)
            for k in areas(part):
                k = k.segmentize(1.0)
                flat = lambda r: on_canvas(*np.array(r.coords).T, view, out)[:, :2]
                parts.append(solid(Polygon(flat(k.exterior), [flat(h) for h in k.interiors])).buffer(0.02))  # fmt: skip
    return unary_union(parts).buffer(-0.02) if parts else Polygon()


def across(q, view, out=0.0):
    """Visible part of a line drawn on the skull."""
    q = np.array(LineString(q).segmentize(1.0).coords)
    p = on_canvas(q[:, 0], q[:, 1], view, out)
    ok = p[:, 2] > 0.03
    for r in np.split(np.arange(len(q)), np.nonzero(np.diff(ok.astype(int)))[0] + 1):
        if ok[r[0]] and len(r) > 2:
            yield LineString(p[r, :2])


# Where the originals put the shade of the hair, on the canvas of each view. It
# goes on over whatever stands out of the skull.
SHADE = {
    "3": [(14, 40), (14.4, 11.6), (17, 10), (20.4, 7.3), (24, 4), (30, -1), (45, -8), (45, 40)],
    "2": [(15.8, 40), (16.4, 13), (17.4, 9), (18.1, 5), (19.4, 0), (22, -8), (45, -20), (45, 40)],
    "2b": [(18.2, 40), (18.8, 13), (19.4, 8), (20, 3), (21.6, -3), (25, -12), (45, -20), (45, 40)],
    "f": [],
    "4": [(5.7, 40), (6, 8.9), (9.5, 9.8), (13.5, 9.9), (17, 9.2), (20, 7.4), (24, 3.6), (45, -10), (45, 40)],
    "4b": [(4.8, 40), (5.4, 8.6), (10, 9.9), (15, 10.3), (18.5, 9.3), (21, 6.8), (25, 2), (45, -12), (45, 40)],
    "d": [(-25, 40), (-25, 0), (-3, 4.5), (2.2, 8), (6.2, 11.2), (11.4, 12.5), (16.6, 11.2), (20.6, 8), (26, 4.5), (45, 0), (45, 40)],
}  # fmt: skip
# Ears of the originals. A tip and a root are corners.
EAR = {
    "3": [[(19.2, 12.4, 1), (17.7, 15.9), (15.2, 17.4, 1), (13.8, 15.4), (14.7, 13.6), (16.7, 12.3)]],
    "2": [[(18.55, 15.7, 1), (16.5, 17.7), (13.65, 18.2, 1), (12.9, 16.4), (14.45, 14.8), (16.6, 14.7)]],
    "2b": [[(22.75, 13.45, 1), (20.4, 16), (17.65, 17.35, 1), (17, 15.4), (18.4, 13.6, 1)], [(-0.9, 13.2, 1), (2.6, 13.5), (2.6, 17.6), (0.8, 16.6)]],
    "f": [[(22.25, 11.35, 1), (21, 14.4), (18.45, 16.3, 1), (16.9, 14.7), (17.55, 12.95), (19.8, 11.6)], [(0.05, 11.35, 1), (1.3, 14.4), (3.85, 16.3, 1), (5.4, 14.7), (4.75, 12.95), (2.5, 11.6)]],
    "4": [[(1.9, 15, 1), (5.4, 15), (6, 16.9), (5.2, 18.8, 1), (3.1, 17.7)]],
    "4b": [[(0.1, 15.1, 1), (3.7, 14.9), (5.7, 16.6), (4.8, 18.9, 1), (2, 17.7)]],
    "d": [[(22.6, 12.05, 1), (21.4, 15), (18.85, 17, 1), (17.3, 15.4), (17.95, 13.65), (20.1, 12.2)], [(0.15, 12.05, 1), (1.4, 15), (3.95, 17, 1), (5.5, 15.4), (4.85, 13.65), (2.7, 12.2)]],
}  # fmt: skip
# Lower edge of the hair behind a head, the same on every original.
NAPE = [(95, 13.0), (101, 15.0), (116, 16.8), (131, 18.6), (155, 19.8), (180, 20.0)]


def spot(az, y, wide, high, turn=0.0):
    """Points of an oval on the skull, in pixels around a place."""
    t0, a0, r = float(polar(y)), np.radians(az), np.radians(turn)
    middle = np.array([np.sin(t0) * np.cos(a0), -np.cos(t0), np.sin(t0) * np.sin(a0)])
    east = np.array([-np.sin(a0), 0, np.cos(a0)])
    south = np.array([np.cos(t0) * np.cos(a0), np.sin(t0), np.cos(t0) * np.sin(a0)])
    out = []
    for t in np.linspace(0, 2 * np.pi, 21)[:-1]:
        p, q = wide * np.cos(t) / 9.4, high * np.sin(t) / 9.4
        p, q = p * np.cos(r) - q * np.sin(r), p * np.sin(r) + q * np.cos(r)
        f, down, n = middle + p * east + q * south
        size = np.sqrt(f * f + down * down + n * n)
        out.append((float(np.degrees(np.arctan2(n, f))), CHIN * (1 + down / size) / 2))
    # Keep the turn continuous behind the head.
    return [(a - 360 if a - az > 180 else a + 360 if a - az < -180 else a, y) for a, y in out]  # fmt: skip


def cap(edge, tone, shade=None, far=None, **more):
    """Everything above a line around the head, given from the face to the back.

    `far` is the line of the other side, when a fringe is not the same.
    """
    more = {"dusk": 0.0 if shade else None, **more}
    half = lambda q: [(*k[:2], 1) if k[0] == 180 else k for k in q if k[0] > -1e-6]
    left = [(-a, *rest) for a, *rest in half(far or edge)[::-1] if a > 0]
    points = [(-180, 0, 1), *left, *half(edge), (180, 0, 1)]
    return Patch(points, tone, shade, **more)


class Line(Piece):
    """Ink on the skull: seams, partings, wrinkles, mouths."""

    out = 0.15
    width = WIDTH
    group = None

    def __init__(self, points, ink=LINE, **more):
        super().__init__(None, None, **more)
        self.points = list(points)
        self.ink = ink

    def flip(self):
        self.points = [(-q[0], *q[1:]) for q in self.points]

    def lines(self, view):
        return MultiLineString(list(across(spline(self.points), view, self.out)))

    def depth(self, view):
        return LEVEL


class Lock(Piece):
    """Tapered lock along a smooth spine in space.

    `flat` is its thickness over its width, `wide` the direction of the width.
    """

    flat = 0.45
    wide = (0, 1, 0)
    side = (-0.55, 1.0, 0.0)  # Where its shade falls.
    cut = 0.15  # Middle of the shade: 0 on the spine, 1 on the edge.
    blunt = False
    core = None  # Tone of the inside of an ear, and its distance from the edge.
    level = None  # Depth which sorts it, for some views: {view: depth}.

    def __init__(self, spine, widths, tone, shade=None, **more):
        super().__init__(tone, shade, **more)
        self.spine = np.array(spine, float)
        self.widths = widths

    def flip(self):
        self.spine = self.spine * [1, 1, -1]
        self.wide = tuple(np.array(self.wide) * [1, 1, -1])
        self.side = tuple(np.array(self.side) * [1, 1, -1])

    def sections(self, view, n=36):
        from math import comb

        q = self.spine
        k = len(q) - 1
        t = np.linspace(0, 1, n)
        c = sum(comb(k, i) * (t**i * (1 - t) ** (k - i))[:, None] * q[i] for i in range(k + 1))  # fmt: skip
        ks = np.linspace(0, 1, len(self.widths))
        w = spline(np.c_[ks, self.widths], step=20)
        w = np.maximum(np.interp(t, w[:, 0], w[:, 1]), 0)
        if self.widths[-1] == 0:
            w = np.minimum(w, max(self.widths) * 2.2 * (1 - t))
        d = np.gradient(c, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        a = np.float64(self.wide)
        side = a - (d @ a)[:, None] * d
        side /= np.linalg.norm(side, axis=1)[:, None] + 1e-9
        deep = np.cross(d, side)
        flat = lambda v: project(c + v, view)[:, :2] - project(c, view)[:, :2]
        return t, project(c, view), flat(side * w[:, None]), flat(deep * w[:, None] * self.flat)  # fmt: skip

    def body(self, view):
        _t, c, u, v = self.sections(view)
        if self.group == "hair" and self.crease and c[:, 2].mean() > 3:
            # A spike which points at us would be a mere bump on the hair.
            seen = np.hypot(*(c[-1, :2] - c[0, :2]))
            if seen < 0.62 * np.linalg.norm(self.spine[-1] - self.spine[0]):
                return Polygon()
        a = np.linspace(0, 2 * np.pi, 25)[:-1]
        ring = c[:, None, :2] + np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]  # fmt: skip
        if self.blunt:
            # A cut end, not a round one.
            ring[-1] = c[-1, :2] + (ring[-1] - c[-1, :2]) * 1.0
        hulls = [MultiPoint(np.vstack([ring[i], ring[i + 1]])).convex_hull for i in range(len(c) - 1)]  # fmt: skip
        return solid(unary_union([h for h in hulls if h.area > 1e-6]))

    def half(self, view):
        """Middle line on the canvas, its normal and half width."""
        t, c, u, v = self.sections(view)
        c = c[:, :2]
        d = np.gradient(c, axis=0)
        d /= np.hypot(*d.T)[:, None] + 1e-9
        n = np.stack([-d[:, 1], d[:, 0]], 1)
        h = np.sqrt((u * n).sum(1) ** 2 + (v * n).sum(1) ** 2)
        return t, c, n, h

    def shadow(self, view):
        if not self.dark or self.cut is None:
            return Polygon()
        t, c, n, h = self.half(view)
        turn, _cx, wide, _ = VIEWS[view]
        s, k = np.sin(np.radians(turn)), np.cos(np.radians(turn))
        fall = np.array([-wide * (self.side[0] * s - self.side[2] * k), self.side[1]])
        fall /= np.hypot(*fall) + 1e-9
        m = (n[len(n) // 3 :] @ fall).mean()
        n = n * (1 if m >= 0 else -1)
        cut = self.cut + (1.25 - self.cut) * np.clip(1 - t / 0.3, 0, 1) ** 2
        inner = c + n * (h * cut)[:, None]
        outer = c + n * (h * 1.3 + 0.3)[:, None]
        return solid(Polygon(np.vstack([inner, outer[::-1]]))).intersection(self.body(view))  # fmt: skip

    def depth(self, view):
        if self.level and view in self.level:
            return self.level[view]
        return float(self.sections(view)[1][:, 2].mean())


class Puff(Piece):
    """Volume with the outline drawn on the profile, inflated to both sides.

    Its points are places of the profile canvas. `thick` is the half thickness,
    reached `soft` pixels inside the outline, and `aside` the shift to one side.
    """

    thick = 3.0
    soft = 3.0
    aside = 0.0
    bulge = 1.0  # 1 for a round volume, 0 for a blade.
    waist = ()  # Heights on the profile, and the share of the thickness there.
    fall = (0.10, 0.20)  # Shift of the shade, over the size: back, then down.
    hole = None  # Place and radius of an opening.
    spread = 0.0  # Least share of its length which shows from its end.
    seams = ()  # Lines on the near side, as places of the profile.
    dark_low = 0.0  # From the front, share of the height without shade.
    dark_in = None  # Shade drawn on the profile instead of the shift.

    def __init__(self, points, tone, shade=None, **more):
        super().__init__(tone, shade, **more)
        self.points = list(points)
        self.sign = 1

    def flip(self):
        self.sign = -self.sign

    def _solid(self, q, view, inset=0.0):
        """Projection of the inflated outline."""
        flat = Polygon(spline(q, True)).buffer(0)
        if self.hole:
            t = np.linspace(0, 2 * np.pi, 40)
            x, y, r = self.hole
            flat = flat.difference(Polygon(np.c_[x + r * np.cos(t), y + r * np.sin(t)]))
        parts = []
        turn = np.cos(np.radians(VIEWS[view][0]))
        steps = max(9, int(abs(turn) * self.thick * 12)) | 1
        for k in np.linspace(-1, 1, steps):
            cut = inset + self.soft * (self.bulge * (1 - np.sqrt(1 - k * k)) + (1 - self.bulge) * abs(k))  # fmt: skip
            for g in shapes(flat.buffer(-cut, join_style="mitre") if cut else flat):
                if g.geom_type != "Polygon" or g.area < 0.02:
                    continue
                g = g.segmentize(0.8)
                r = np.array(g.exterior.coords)
                share = (
                    np.interp(r[:, 1], *np.array(self.waist, float).T)
                    if self.waist
                    else 1.0
                )
                n = self.sign * self.aside + k * self.thick * share
                holes = [self._put(np.array(h.coords), self.sign * self.aside, view)[:, :2] for h in g.interiors]  # fmt: skip
                parts.append(solid(Polygon(self._put(r, n, view)[:, :2], holes)))
        # Slices touch: a small closing fills the steps between them.
        return solid(unary_union(parts).buffer(0.35).buffer(-0.35))

    def _put(self, r, n, view):
        # Drawn in the plane of the piece, wherever it stands.
        turn, cx, *_ = VIEWS["3"]
        s, c = np.sin(np.radians(turn)), np.cos(np.radians(turn))
        a = self.aside
        f = (cx - r[:, 0] + a * c) / s
        near = f * c + a * s
        y = MIDDLE + (r[:, 1] - MIDDLE - near * np.sin(PITCH)) / np.cos(PITCH)
        p = project(np.stack([f, y, np.zeros(len(r)) + n], 1), view)
        seen = np.sin(np.radians(VIEWS[view][0]))
        if seen < max(0.05, self.spread):
            # Seen from its edge, a slice still needs some width.
            way = -1 if VIEWS[view][0] > 90 else 1
            p[:, 0] += way * (max(0.05, self.spread) - seen) * (r[:, 0] - np.mean([q[0] for q in self.points]))  # fmt: skip
        return p

    def body(self, view):
        return self._solid(self.points, view)

    def shadow(self, view):
        if not self.dark:
            return Polygon()
        body = self.body(view)
        if self.dusk is not None:
            return night(view, body, self.dusk)
        if self.dark_low and abs(np.sin(np.radians(VIEWS[view][0]))) < 0.2:
            x0, y0, x1, y1 = body.bounds
            y = y0 + (y1 - y0) * self.dark_low
            t = np.linspace(-1, 1, 15)
            low = np.c_[
                (x0 + x1) / 2 + t * (x1 - x0) * 0.6, y - (x1 - x0) * 0.35 * t * t
            ]
            return Polygon([*low, (x1 + 1, y1 + 1), (x0 - 1, y1 + 1)]).buffer(0).intersection(body)  # fmt: skip
        if self.dark_in:
            return self._solid(self.dark_in, view, 0.05).intersection(body)
        x0, y0, x1, y1 = body.bounds
        turn = np.radians(VIEWS[view][0])
        size = min(x1 - x0, y1 - y0)
        dx, dy = self.fall[0] * size * max(np.sin(turn), 0.0), self.fall[1] * size
        if turn > np.pi / 2:
            dy *= 1.5
        return body.difference(translate(body, -dx, -dy).buffer(0.2))

    def marks(self, view):
        """Inner lines, on the side turned to the viewer."""
        turn = np.radians(VIEWS[view][0])
        if self.sign * self.aside < 0 or np.sin(turn) < 0.3:
            return GeometryCollection()
        n = self.sign * self.aside + self.thick * 0.8
        return unary_union([LineString(self._put(spline(q), n, view)[:, :2]) for q in self.seams])  # fmt: skip

    def depth(self, view):
        q = np.array([k[:2] for k in self.points], float)
        return float(self._put(q, self.sign * self.aside, view)[:, 2].mean())


class Ball(Piece):
    """Bead, bun, eye or pad."""

    glint = None  # Colour of a small light.
    cut = 0.35
    tilt = 0.0

    def __init__(self, center, radii, tone, shade=None, **more):
        super().__init__(tone, shade, **more)
        self.center = np.array(center, float)
        self.radii = np.array([radii] * 3 if np.isscalar(radii) else radii, float)

    def flip(self):
        self.center = self.center * [1, 1, -1]
        self.tilt = -self.tilt

    def _size(self, view):
        turn, _cx, wide, _ = VIEWS[view]
        s, k = np.sin(np.radians(turn)), np.cos(np.radians(turn))
        return wide * np.hypot(self.radii[0] * s, self.radii[2] * k), self.radii[1]

    def oval(self, view, scale=1.0, dx=0.0, dy=0.0):
        x, y, _ = project(self.center, view)
        a, b = self._size(view)
        t = np.linspace(0, 2 * np.pi, 65)
        u, v = a * scale * np.cos(t) + dx * a, b * scale * np.sin(t) + dy * b
        r = np.radians(self.tilt)
        return Polygon(np.c_[x + u * np.cos(r) - v * np.sin(r), y + u * np.sin(r) + v * np.cos(r)])  # fmt: skip

    def body(self, view):
        return self.oval(view)

    def shadow(self, view):
        if not self.dark:
            return Polygon()
        body = self.oval(view)
        return body.difference(self.oval(view, 1.12, -0.2, -self.cut - 0.12))

    def light(self, view):
        return self.oval(view, 0.24, -0.3, -0.42)

    def depth(self, view):
        return float(project(self.center, view)[2])


class Plate(Piece):
    """Flat drawing held in space: ear, petal, ribbon, bone, glass.

    Its points are given along two directions from an origin. `thick` keeps it
    visible when it turns its edge.
    """

    thick = 0.5
    shades = ()

    def __init__(self, points, origin, u, v, tone, shade=None, **more):
        super().__init__(tone, shade, **more)
        self.points = list(points)
        self.origin, self.u, self.v = (np.array(k, float) for k in (origin, u, v))

    def flip(self):
        for k in ("origin", "u", "v"):
            setattr(self, k, getattr(self, k) * [1, 1, -1])

    def area(self, view, points=None):
        q = spline(points or self.points, True)
        n = np.cross(self.u, self.v)
        n = n / (np.linalg.norm(n) + 1e-9) * self.thick / 2
        base = self.origin + q[:, :1] * self.u + q[:, 1:] * self.v
        a, b = (project(base + k * n, view)[:, :2] for k in (-1, 1))
        parts = [solid(Polygon(a)), solid(Polygon(b))]
        parts += [MultiPoint([a[i], a[i + 1], b[i], b[i + 1]]).convex_hull for i in range(len(a) - 1)]  # fmt: skip
        return solid(unary_union([k for k in parts if k.geom_type == "Polygon" and k.area > 1e-6]))  # fmt: skip

    def body(self, view):
        return self.area(view)

    def shadow(self, view):
        if not self.dark:
            return Polygon()
        parts = [self.area(view, list(s)) for s in self.shades]
        return unary_union(parts).intersection(self.body(view)) if parts else Polygon()

    def depth(self, view):
        q = np.array([k[:2] for k in self.points], float).mean(0)
        return float(project(self.origin + q[0] * self.u + q[1] * self.v, view)[2])


class Veil(Piece):
    """Cloth or hair held between two edges around the head: collar, nape, beard.

    An edge is a list of (azimuth, point in space, corner), from one side to the
    other. The surface is seen from outside, in its own tone, or from inside, in
    its shade. The skull hides what stands behind it.
    """

    level = 0.6  # Its depth: over the skull, since the hidden part is cut out.
    bow = 0.0  # Swell between the edges.
    lit = None  # Share from the second edge which is light inside as well.
    low = None  # Share from the first edge where the shade of the outside starts.
    folds = ()  # (azimuth, start, end): lines from one edge to the other.
    rim = True  # Line between the outside and the inside.
    head = None  # Outline of the bare head, given when it is drawn.

    def __init__(self, first, second, tone, shade=None, **more):
        super().__init__(tone, shade, **more)
        self.edges = first, second

    def flip(self):
        turn = lambda e: [(-az, np.array(q) * [1, 1, -1], c) for az, q, c in e][::-1]
        self.edges = tuple(turn(e) for e in self.edges)

    def _edge(self, k, az):
        """Points of an edge at some azimuths, straight between two corners."""
        e = self.edges[k]
        a = np.array([q[0] for q in e], float)
        p = np.array([q[1] for q in e], float)
        sharp = [i in (0, len(e) - 1) or bool(q[2]) for i, q in enumerate(e)]
        slope = np.gradient(p, a, axis=0)
        i = np.clip(np.searchsorted(a, az, "right") - 1, 0, len(a) - 2)
        h = (a[i + 1] - a[i])[:, None]
        t = np.clip((az - a[i])[:, None] / h, 0, 1)
        chord = (p[i + 1] - p[i]) / h
        ends = []
        for j in (i, i + 1):
            ends.append(np.where(np.array(sharp)[j][:, None], chord, slope[j]))
        b = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2  # fmt: skip
        return b[0] * p[i] + b[1] * h * ends[0] + b[2] * p[i + 1] + b[3] * h * ends[1]

    def _grid(self, az, share):
        """Points of the surface, one row for each share of the way."""
        a, b = self._edge(0, az), self._edge(1, az)
        s = np.asarray(share, float)[:, None, None]
        out = np.stack([np.cos(np.radians(az)), 0 * az, np.sin(np.radians(az))], 1)
        return a * (1 - s) + b * s + np.sin(np.pi * s) * self.bow * out

    def _faces(self, view):
        """Visible quads: outline, share, true from outside, true behind."""
        marks = {q[0] for e in self.edges for q in e}
        low, high = min(marks), max(marks)
        az = np.array(sorted(marks | set(np.arange(low, high, 3.0))))
        cuts = {k for k in (self.lit, self.low) if k is not None}
        share = np.array(sorted({*np.linspace(0, 1, 7), *cuts}))
        g = self._grid(az, share)
        p = project(g, view)
        turn = np.radians(VIEWS[view][0])
        eye = np.array([np.cos(turn) * np.cos(PITCH), -np.sin(PITCH), np.sin(turn) * np.cos(PITCH)])  # fmt: skip
        for i in range(len(share) - 1):
            for j in range(len(az) - 1):
                q = g[[i, i, i + 1, i + 1], [j, j + 1, j + 1, j]]
                normal = np.cross(q[2] - q[0], q[1] - q[3])
                way = np.radians((az[j] + az[j + 1]) / 2)
                out = normal @ [np.cos(way), -0.2, np.sin(way)]
                flat = p[[i, i, i + 1, i + 1], [j, j + 1, j + 1, j]]
                x, y, near = flat.mean(0)
                deep = 1.5
                if 0 < y < CHIN:
                    a, h = from_canvas(x, y, view)
                    if on_canvas(a, h, view)[2] > 0.05:
                        deep = project(P(a, h), view)[2] - 0.45
                outside = (normal @ eye) * out > 0
                # From behind, all that turns its back to the head is over it.
                back = near < deep if turn < np.pi / 2 else not outside
                yield Polygon(flat[:, :2]).buffer(0.02), (share[i] + share[i + 1]) / 2, outside, back  # fmt: skip

    def _seen(self, view):
        """Outside and inside in sight, then the light part of the inside."""
        head = self.head if self.head is not None else skull(view)
        # Same margin as the hair which rises from behind the skull.
        head = head.buffer(-0.12)
        parts = {k: [] for k in ("out", "dark", "in", "lit")}
        for q, share, outside, back in self._faces(view):
            if q.area < 1e-4:
                continue
            q = q.difference(head) if back or self.behind else q
            if q.is_empty:
                continue
            parts["out" if outside else "in"].append(q)
            if outside and self.low is not None and share > self.low:
                parts["dark"].append(q)
            if not outside and self.lit is not None and share > self.lit:
                parts["lit"].append(q)
        close = lambda k: unary_union(parts[k]).buffer(0.12).buffer(-0.12) if parts[k] else Polygon()  # fmt: skip
        out = close("out")
        return out, close("dark") & out, close("in") - out, close("lit") - out

    def _parts(self, view):
        if ("seen", view) not in self.known:
            self.known["seen", view] = self._seen(view)
        return self.known["seen", view]

    def body(self, view):
        out, _dark, inside, _lit = self._parts(view)
        whole = (out | inside).buffer(0.1).buffer(-0.1)
        # The skull does not show through a pinhole.
        return solid(unary_union([Polygon(k.exterior, [h for h in k.interiors if Polygon(h).area > 2]) for k in areas(whole)]))  # fmt: skip

    def shadow(self, view):
        if not self.dark:
            return Polygon()
        out, dark, inside, lit = self._parts(view)
        shade = night(view, out, self.dusk) if self.dusk is not None else dark
        return shade | (inside - lit)

    def marks(self, view):
        """Rim between the outside and the inside, then the folds in sight."""
        out, _dark, inside, _lit = self._parts(view)
        lines = []
        if self.rim and not out.is_empty and not inside.is_empty:
            lines.append(out.boundary & inside.buffer(0.15) & self.body(view).buffer(-0.15))  # fmt: skip
        for az, start, end in self.folds:
            q = self._grid(np.array([az, az + 0.5]), np.linspace(start, end, 12))
            p = project(q[:, 0], view)
            line = LineString(p[:, :2])
            turn = np.radians(az - VIEWS[view][0])
            lines.append(line & (out if np.cos(turn) > 0 else inside))
        return unary_union(lines) if lines else GeometryCollection()

    def depth(self, view):
        return self.level


class Drawn(Piece):
    """Shape drawn by hand for each view, for what no solid can follow."""

    level = 0.5  # Its depth, or one for each view.
    darks = {}  # Darker areas of each view.  # noqa: RUF012
    seams = {}  # Inner lines of each view.  # noqa: RUF012

    def __init__(self, views, tone, shade=None, **more):
        super().__init__(tone, shade, **more)
        self.views = views

    def flip(self):
        raise TypeError("Drawn pieces have no twin")

    def marks(self, view):
        return unary_union([LineString(spline(q)) for q in self.seams.get(view, ())])

    def body(self, view):
        q = self.views.get(view)
        return solid(Polygon(spline(q, True))) if q else Polygon()

    def shadow(self, view):
        parts = [solid(Polygon(spline(q, True))) for q in self.darks.get(view, ())]
        return unary_union(parts) & self.body(view) if parts else Polygon()

    def depth(self, view):
        return self.level.get(view, 0.5) if isinstance(self.level, dict) else self.level


def ears(tone, over=False, **more):
    """Ears of the originals, below the hair except from behind."""
    near = float(over) * 3 if over else 0.1
    level = {
        "3": near,
        "2": near,
        "2b": -0.5,
        "f": -0.5,
        "4": 9.0,
        "4b": 9.0,
        "d": -0.5,
    }
    return [Drawn({v: s[k] for v, s in EAR.items() if len(s) > k}, tone, level=level, **more) for k in (1, 0)]  # fmt: skip


# ------------------------------------------------------------------ drawing


def skull(view, out=0.0):
    """Outline of the bare solid."""
    _turn, cx, wide, _ = VIEWS[view]
    _e, s, c = angles(view)
    y = CHIN * (1 - np.cos(np.linspace(0, np.pi, 90))) / 2
    b, a, m = section(y)
    half, up = np.hypot(a * s, b * c) + out, np.clip(1 - 2 * y / CHIN, 0, 1) * out
    left, right = cx + wide * (-half - m * s), cx + wide * (half - m * s)
    return solid(Polygon(np.vstack([np.c_[left, y - up], np.c_[right, y - up][::-1]])))


class Group:
    """Pieces of one matter, joined in one outline with inner creases."""

    def __init__(self, pieces, view, head, shade):
        self.first = pieces[0]
        self.z = float(np.mean([p.depth(view) + p.lift for p in pieces]))
        on = [p for p in pieces if isinstance(p, Patch)]
        self.surface = bool(on)
        self.fills = []  # (tone, area), darker tones after.
        self.inks = []
        self.lined = ""  # Ink of the border, when it goes with the area.
        if isinstance(self.first, Line):
            self.inks = [(self.first.ink, self.first.width, p.lines(view)) for p in pieces]  # fmt: skip
            return
        back = VIEWS[view][0] > 90
        rank = {id(p): (0.2 if back else -9.0) if p.behind else p.depth(view) + p.lift for p in pieces}  # fmt: skip
        ranked = sorted(pieces, key=lambda p: rank[id(p)])
        joined = len(pieces) > 1
        items = []
        for p in ranked:
            if isinstance(p, Veil):
                p.head = head
            body = p.body(view)
            if body.is_empty:
                continue
            shaded = p.shadow(view)
            if p.night:
                body = solid(body - (head.buffer(-0.25) - shade.buffer(0.06)))
                if body.is_empty:
                    continue
            if on and not isinstance(p, Patch) and rank[id(p)] < 0:
                # Rises from behind: the skull hides its root.
                body = body.difference(head.buffer(-0.12))
                shaded = shaded.intersection(body)
            items.append((p, body, shaded))
        if not items:
            return
        self.z = LEVEL + self.first.lift if on else self.z
        if self.first.under and self.z > 0:
            self.z = LEVEL / 2
        whole = unary_union([b for _, b, _ in items])
        if joined:
            # No pinhole between two locks, nor between them and the head.
            gap = 0.6 if self.first.night else 0.22
            whole = whole.buffer(gap).buffer(-gap)
            whole = unary_union([Polygon(k.exterior, [h for h in k.interiors if Polygon(h).area > 1.5]) for k in areas(whole)])  # fmt: skip
        whole = solid(whole)
        tones = {}
        order = []
        for k, (p, body, dark) in enumerate(items):
            above = [b for _, b, _ in items[k + 1 :]]
            free = lambda g, above=above: (
                g.difference(unary_union(above)) if above else g
            )
            lit = body.difference(dark) if p.dark and not dark.is_empty else body
            for tone, g in ((p.tone, lit), (p.dark, dark)):
                if tone and not g.is_empty:
                    if tone not in tones:
                        tones[tone] = []
                        order.append(tone)
                    tones[tone].append(free(g))
        base = order[0]
        self.fills = [(base, whole)]
        for tone in order[1:]:
            g = unary_union(tones[tone])
            # A shade above another light piece must not show through.
            g = solid(g.buffer(0.03).intersection(whole))
            self.fills.append((tone, g))
        if self.first.line:
            edge = MultiLineString([LineString(r.coords) for k in areas(whole) for r in (k.exterior, *k.interiors)])  # fmt: skip
            if on and any(rank[id(p)] < 0 for p, _, _ in items):
                # The skull already has a line where it hides the hair.
                lying = unary_union([b for p, b, _ in items if isinstance(p, Patch)]).buffer(0.25)  # fmt: skip
                edge = edge.difference(head.boundary.difference(lying).buffer(0.14))
            if isinstance(self.first, Veil):
                # The head has its own line, where it hides the surface.
                edge = edge.difference(head.boundary.buffer(0.2))
            if self.first.open is not None:
                edge = edge.difference(head.buffer(-self.first.open))
            if edge.length > 0.999 * whole.boundary.length:
                # The same curves serve the area and its border. The shades stop
                # below the line, which stays in sight.
                inside = whole.buffer(-0.05)
                self.fills[1:] = [(tone, solid(g & inside)) for tone, g in self.fills[1:]]  # fmt: skip
                self.lined = self.first.ink
            else:
                self.inks.append((self.first.ink, WIDTH, edge))
        if joined:
            inner = whole.buffer(-0.12)
            lines = []
            for k, (p, body, _) in enumerate(items):
                if (
                    p.crease is None
                    or isinstance(p, Patch)
                    and p.crease
                    or p.plain
                    and back
                ):
                    continue
                under = [b for _, b, _ in items[:k]]
                if not under:
                    continue
                edge = body.boundary
                if isinstance(p, Lock):
                    t, c, _n, _h = p.half(view)
                    edge = _away(edge, c, t, p.crease)
                seen = edge.intersection(unary_union(under)).intersection(inner)
                above = [b for _, b, _ in items[k + 1 :]]
                if above:
                    seen = seen.difference(unary_union(above))
                lines.append(seen)
            if lines and self.first.line:
                self.inks.append((self.first.ink, WIDTH, unary_union(lines)))
        for k, (p, _body, _) in enumerate(items):
            for tone, points, *line in getattr(p, "decor", ()):
                area = p.area(view, points).intersection(whole)
                over = [b for _, b, _ in items[k + 1 :]]
                area = solid(area.difference(unary_union(over)) if over else area)
                self.fills.append((tone, area))
                if line and not area.is_empty:
                    self.inks.append((p.ink, WIDTH, area.boundary.intersection(whole.buffer(-0.1))))  # fmt: skip
            if isinstance(p, Ball) and p.glint:
                self.fills.append((p.glint, p.light(view)))
            if isinstance(p, Lock) and p.core:
                tone, inset = p.core
                # The skull hides the root of an ear which stands behind it.
                hidden = head.buffer(-0.1) if self.z < 0 else Polygon()
                area = solid(p.body(view).buffer(-inset, join_style="mitre") - hidden)
                self.fills.append((tone, area))
            if isinstance(p, Veil | Drawn) or isinstance(p, Puff) and p.seams:
                over = [b for _, b, _ in items[k + 1 :]]
                # A line drawn by hand may follow the border itself.
                room = whole.buffer(0.3) if isinstance(p, Drawn) else whole
                marks = p.marks(view).intersection(room)
                self.inks.append((p.ink, WIDTH, marks.difference(unary_union(over)) if over else marks))  # fmt: skip


def _away(edge, c, t, start):
    """Part of an outline beyond a share of the spine."""
    parts = []
    for g in shapes(edge):
        q = np.array(LineString(g.coords).segmentize(0.1).coords)
        near = t[np.hypot(*(q[:, None] - c[None]).transpose(2, 0, 1)).argmin(1)]
        ok = near >= start
        for r in np.split(np.arange(len(q)), np.nonzero(np.diff(ok.astype(int)))[0] + 1):  # fmt: skip
            if ok[r[0]] and len(r) > 2:
                parts.append(LineString(q[r]))
    return unary_union(parts) if parts else GeometryCollection()


def uncover(groups, head):
    """Forget what never shows: areas and lines wholly below the next pieces.

    `groups` go from back to front, and the skull comes where the depth is zero.
    """
    over = Polygon()
    for g in reversed(groups):
        if g.z < 0:
            over = over | head
        # A line still shows half its width beyond the border which covers it.
        roof = over.buffer(-WIDTH / 40)
        shown = lambda k, roof=roof: (k - roof).length > 0.3
        g.inks = [(ink, width, unary_union([k for k in strands(lines) if shown(k)])) for ink, width, lines in g.inks]  # fmt: skip
        fills = []
        for n, (tone, area) in reversed(list(enumerate(g.fills))):
            # The first area carries the outline: its own shades do not hide it.
            if (area - (over if n else roof)).area > 0.05:
                fills.append((tone, area))
            if len(tone) == 6:
                over = over | area
        g.fills = fills[::-1]


def render(pieces, view, head=None, shade=None):
    """Paths of a head, sorted from back to front.

    Returns the paths behind the skull, then those in front of it. A path is
    (d, fill, line, width).
    """
    head, shade = head or skull(view), shade or Polygon()
    groups = {}
    for n, p in enumerate(pieces):
        if p.only and view not in p.only:
            continue
        group = p.rear if p.rear and VIEWS[view][0] > 90 else p.group
        groups.setdefault(group or n, []).append(p)
    back, front = [], []
    drawn = sorted((Group(ps, view, head, shade) for ps in groups.values()), key=lambda g: g.z)  # fmt: skip
    uncover(drawn, head)
    for g in drawn:
        paths = []
        for tone, area in g.fills:
            d = outline(area)
            if d:
                line = g.lined if not paths else ""
                paths.append((d, tone, line, WIDTH if line else 0))
        for ink, width, lines in g.inks:
            d = stroke(lines)
            if d:
                paths.append((d, "", ink, width))
        if paths:
            (front if g.z >= 0 else back).append((g.z, paths))
    order = lambda items: [
        q for _, paths in sorted(items, key=lambda k: k[0]) for q in paths
    ]
    return order(back), order(front)


__all__ = ["NAPE", "VIEWS", "Ball", "Drawn", "F", "Line", "Lock", "P", "Patch", "Plate", "Puff", "Q", "S", "Veil", "cap", "ears", "fit", "night", "redraw", "render", "skull", "spline", "spot", "twin"]  # fmt: skip

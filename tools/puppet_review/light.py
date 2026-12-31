"""Few curves for a measured drawing: plain areas, then ink as strokes.

A traced line of ink is a long thin area with two borders, cut at every change of
tone. The game draws a hairline instead. Here ink becomes its middle line, small
specks join their neighbour, and each area goes on below the ones which cover it,
so that no hidden border has to be drawn with care.
"""

from collections import namedtuple
from itertools import pairwise

import cv2
import numpy as np

from .trace import Piece, Z, components, curves, disc, flatten, hexa, nearest, rgb

SPECK = 100  # Samples. Below, an area is a blend between two others.
THICK = 1.2 * Z  # Half width from which ink is a shape, as a lash.
TONES = {"40": 0.0, "73": 0.2, "99": 0.52}  # Black over the area, by its strength.
Part = namedtuple("Part", "area lines inside lab color")


def thin(mask):
    """Middle line of a mask, one sample wide (Zhang and Suen)."""
    m = np.pad(mask, 1).astype("uint8")
    while True:
        gone = 0
        for step in (0, 1):
            p = [np.roll(m, s, (0, 1)) for s in ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]  # fmt: skip
            count = sum(p)
            turns = sum(((a == 0) & (b == 1)).astype("uint8") for a, b in pairwise([*p, p[0]]))  # fmt: skip
            n, e, s, w = p[0], p[2], p[4], p[6]
            side = (n * e * s == 0) & (e * s * w == 0) if step == 0 else (n * e * w == 0) & (n * s * w == 0)  # fmt: skip
            drop = (m == 1) & (count >= 2) & (count <= 6) & (turns == 1) & side
            m[drop] = 0
            gone += drop.sum()
        if not gone:
            return m[1:-1, 1:-1] > 0


def strands(line, spur):
    """Paths along a thin line. Two of them go on together through a fork."""
    ys, xs = np.nonzero(line)
    dots = set(zip(xs.tolist(), ys.tolist()))

    def around(q):
        x, y = q
        near = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        out = [p for p in near if p in dots]
        # A diagonal step only counts when no straight one gives the same way.
        for i, j in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            p = (x + i, y + j)
            if p in dots and (x + i, y) not in dots and (x, y + j) not in dots:
                out.append(p)
        return out

    links = {q: around(q) for q in dots}
    knots = {q for q, n in links.items() if len(n) != 2}
    seen, paths = set(), []

    def walk(a, b):
        path = [a, b]
        while path[-1] not in knots and path[-1] != a:
            path.append(next(p for p in links[path[-1]] if p != path[-2]))
        return path

    for a in knots:
        for b in links[a]:
            if (a, b) not in seen:
                path = walk(a, b)
                seen |= {(a, b), (path[-1], path[-2])}
                paths.append(path)
    done = {q for p in paths for q in p}
    for q in dots:
        if q not in done and q not in knots:
            path = walk(q, links[q][0])
            done |= set(path)
            paths.append(path)
    size = lambda p: sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in pairwise(p))
    free = lambda q: len(links[q]) == 1
    paths = [p for p in paths if len(p) > 1 and not ((free(p[0]) != free(p[-1])) and size(p) < spur)]  # fmt: skip

    def heading(p, end):
        """Direction of a path which arrives at one of its ends."""
        q = np.float64(p if end else p[::-1])
        d = q[-1] - q[max(-len(q), -12)]
        return d / (np.hypot(*d) + 1e-9)

    # Join the ends which face each other, the straightest first.
    paths = [np.float64(p) for p in paths]
    while True:
        best = None
        ends = [(tuple(p[-1] if e else p[0]), i, e, heading(p, e)) for i, p in enumerate(paths) if len(p) > 3 and np.hypot(*(p[0] - p[-1])) > 0 for e in (0, 1)]  # fmt: skip
        for k, (q, i, e, u) in enumerate(ends):
            for r, j, f, v in ends[k + 1 :]:
                if i != j and np.hypot(q[0] - r[0], q[1] - r[1]) <= 2.9:
                    fit = -u @ v
                    if fit > 0.6 and (best is None or fit > best[0]):
                        best = fit, i, e, j, f
        if not best:
            return [p for p in paths if size(p) >= spur]
        _, i, e, j, f = best
        a, b = paths[i] if e else paths[i][::-1], paths[j][::-1] if f else paths[j]
        paths = [p for k, p in enumerate(paths) if k not in (i, j)] + [np.vstack([a, b])]  # fmt: skip


def areas(d, visible):
    """Areas of a drawing without specks, and one tone for close colours.

    Where lines meet, their blur makes a dark spot: a small area mostly held by
    ink joins its neighbours too.
    """
    area = np.where(visible, d.area, -1)
    # A nose may come in several blacks, each too small to stay alone.
    ids, count = np.unique(area[area >= 0], return_counts=True)
    black = [k for k, n in zip(ids, count) if n < SPECK and d.color[k][0] < 14]
    if black:
        area[np.isin(area, black)] = min(black, key=lambda k: d.color[k][0])
    keep = area >= 0
    for k in np.unique(area[keep]):
        m = area == k
        body = cv2.morphologyEx(m.astype("uint8"), cv2.MORPH_OPEN, disc(0.6 * Z)) > 0
        for size, box, part in components(body, 4):
            held = 0
            if size < 6 * SPECK:
                full = np.pad(part, 5).astype("uint8")
                ring = (cv2.dilate(full, disc(4)) > 0) & (full == 0)
                y, x = np.nonzero(ring)
                y, x = y + box[0].start - 5, x + box[1].start - 5
                ok = (y >= 0) & (x >= 0) & (y < area.shape[0]) & (x < area.shape[1])
                y, x = y[ok], x[ok]
                y, x = y[d.inside[y, x]], x[d.inside[y, x]]
                held = d.lines[y, x].mean() if len(y) else 0
            if size < SPECK or held > 0.45:
                body[box] &= ~part
        keep &= ~m | body
    if not keep.any():
        return area, {}
    area = np.where(visible, nearest(area, keep), -1)
    ids, count = np.unique(area[area >= 0], return_counts=True)
    tones = {}
    for k, _n in sorted(zip(ids.tolist(), count.tolist()), key=lambda q: -q[1]):
        c = d.color[k]
        near = [t for t in tones.values() if np.linalg.norm(t - c) < 3.5]
        tones[k] = min(near, key=lambda t: np.linalg.norm(t - c)) if near else c
    return area, tones


def pieces(d, visible, tint=None):
    """Areas from the lowest to the highest, then the ink."""
    visible = visible & d.inside
    if not visible.any():
        return []
    # Only the part which shows, with room for the borders.
    ys, xs = np.nonzero(visible)
    y0, x0 = max(ys.min() - 8, 0), max(xs.min() - 8, 0)
    box = np.s_[y0 : ys.max() + 9, x0 : xs.max() + 9]
    d = Part(*(getattr(d, k)[box] for k in Part._fields[:-1]), d.color)
    visible = visible[box]
    draw = lambda m, **more: curves(m, at=(x0, y0), **more)
    area, tones = areas(d, visible)
    tint = tint or (lambda color: (0, color))
    names = {k: hexa(rgb(t[None])[0]) for k, t in tones.items()}
    regions = []
    for name in dict.fromkeys(names.values()):
        same = np.isin(area, [k for k, n in names.items() if n == name])
        for size, box, m in components(same, 4):
            full = np.zeros(area.shape, bool)
            full[box] = m
            regions.append((size, full, tint(name)))
    regions.sort(key=lambda r: (r[2][0], -r[0]))
    from .rig import LOOSE, redraw

    def count(path):
        d = redraw([q / 3.6 for q in flatten(path)], LOOSE)
        return d.count("Q") + d.count("L")

    later = np.zeros(area.shape, bool)
    stack = []
    for _, full, (channel, color) in reversed(regions):
        # Below what comes after, any border will do: keep the simplest one.
        ways = [full]
        wide = np.pad(full.astype("uint8"), 60)
        shut = cv2.morphologyEx(wide, cv2.MORPH_CLOSE, disc(24))[60:-60, 60:-60] > 0
        ways.append(full | (shut & later))
        _, zone = cv2.connectedComponents((full | later).astype("uint8"), connectivity=4)  # fmt: skip
        ways.append(np.isin(zone, np.unique(zone[full])))
        under = (cv2.dilate(full.astype("uint8"), disc(1.6 * Z)) > 0) & later
        path = min((draw(w | under, smooth=1.5) for w in ways), key=count)
        stack.append(Piece(path, color, channel))
        later |= full
    out = stack[::-1]
    ink = d.lines & visible
    half = cv2.distanceTransform(np.pad(ink, 1).astype("uint8"), cv2.DIST_L2, 5)[1:-1, 1:-1]  # fmt: skip
    core = half > THICK
    solid = (cv2.dilate(core.astype("uint8"), disc(THICK)) > 0) & ink
    paint = np.zeros((*area.shape, 3), "float32") + np.float32([100, 0, 0])
    for k, t in tones.items():
        paint[area == k] = t
    for size, box, m in components(solid, 8):
        axis = m & (half[box] > 0.6 * half[box][m].max())
        tone = np.median(d.lab[box][axis], axis=0)
        # Two lines which meet are no shape. A nose is as small, but black.
        if size < (SPECK if tone[0] < 20 else 8 * SPECK):
            solid[box] &= ~m
            continue
        full = np.zeros(area.shape, bool)
        full[box] = m
        out.append(Piece(draw(full), hexa(rgb(tone[None])[0])))
    bare = ink & ~cv2.erode(solid.astype("uint8"), disc(2)).astype(bool)
    width = int(np.clip(round(1.95 * np.median(half[thin(bare)])), 5, 9)) if bare.any() else 6  # fmt: skip
    dark = {}
    for p in strands(thin(bare), 0.55 * 14.4):
        x, y = np.int32(p).T
        base = rgb(np.median(paint[y, x], axis=0)[None])[0].mean()
        seen = rgb(np.percentile(d.lab[y, x], 40, axis=0)[None])[0].mean()
        strength = 1 - seen / max(base, 1)
        if strength < 0.08:
            continue
        level = [k for k, least in TONES.items() if strength >= least][-1]
        dark.setdefault(level, []).append((p + 0.5 + [x0, y0]) / Z)
    for level, runs in dark.items():
        path = "".join("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in q) for q in runs)
        out.append(Piece(path, "000000" + level, 0, width))
    return [p for p in out if p.path]


def sight(d, socket, skin, tint=None):
    """An eye in a few shapes: its ring, the white, the iris, then the lash."""
    ys, xs = np.nonzero(socket)
    if not len(ys):
        return []
    y0, x0 = max(ys.min() - 8, 0), max(xs.min() - 8, 0)
    box = np.s_[y0 : ys.max() + 9, x0 : xs.max() + 9]
    socket, lines, area, tones = (k[box] for k in (socket, d.lines, d.area, d.lab))
    tint = tint or (lambda color: (0, color))
    out = []

    def add(mask, tone, least=1.5):
        mask = cv2.morphologyEx(mask.astype("uint8"), cv2.MORPH_OPEN, disc(1.5))
        for size, spot, part in components(mask, 4):
            if size < least * SPECK:
                mask[spot][part] = 0
        if mask.any():
            channel, color = tint(hexa(rgb(np.float32(tone)[None])[0]))
            path = curves(mask > 0, smooth=1.5, at=(x0, y0))
            out.append(Piece(path, color, channel))

    far = lambda a, b: np.linalg.norm(np.float32(a) - np.float32(b))
    inner = socket & (cv2.erode(socket.astype("uint8"), disc(2)) > 0)
    dark = lines & inner
    ring = np.median(tones[dark], axis=0) if dark.sum() > SPECK else None
    plain = []
    for k in np.unique(area[socket & ~lines & (area >= 0)]):
        m = (area == k) & socket & ~lines
        tone = d.color[k]
        lash = tone[0] < 14 and m.sum() > 0.5 * SPECK
        if m.sum() < 1.5 * SPECK and not lash or far(tone, skin) < 8:
            continue
        if ring is not None and not lash:
            # A blur between the skin and the ring is no colour of the eye.
            way = np.float32(ring) - np.float32(skin)
            share = np.clip((np.float32(tone) - skin) @ way / max(way @ way, 1), 0, 1)
            if far(tone, ring) < 14 or far(tone, skin + share * way) < 6:
                continue
        plain.append((int(m.sum()), m, tone))
    if ring is None:
        ring = min((t for _, _, t in plain), key=lambda t: t[0], default=skin)
    bare = np.linalg.norm(tones - np.float32(skin), axis=2) < 8
    whole = socket & ~(bare & ~lines)
    add(cv2.morphologyEx(whole.astype("uint8"), cv2.MORPH_CLOSE, disc(4)) > 0, ring, 3)
    # Ink is a little wide once enlarged: the plain areas take back its border.
    for _, m, tone in sorted(plain, key=lambda q: -q[0]):
        add((cv2.dilate(m.astype("uint8"), disc(1.4)) > 0) & socket, tone, 0.5)
    if ring[0] > 30:
        add(dark & (tones[..., 0] < 0.55 * ring[0]), np.median(tones[dark & (tones[..., 0] < 0.55 * ring[0])], axis=0) if (dark & (tones[..., 0] < 0.55 * ring[0])).any() else ring, 2)  # fmt: skip
    return [p for p in out if p.path]

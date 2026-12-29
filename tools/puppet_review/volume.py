"""Hair, hats and horns as solid shapes, drawn from every angle of the engine.

The field sheets only show one angle. The others come from simple solids fitted
on that profile: caps on the skull, tapered locks, rings and pads. A view is an
orthographic projection with two flat tones and an ink line, like the original
drawings. Coordinates are sheet pixels from the centre of the skull: F towards
the face, Y up, N towards the side visible in profile.
"""

import cv2
import numpy as np

from .trace import Z, components, lab, nearest

# Turn of the head in each native drawing, from the front, in degrees.
ANGLES = {"f": 0, "2b": 15, "2": 42, "3": 56, "4": 122, "4b": 158, "d": 180}
SKULL = (42.0, 42.0, 36.0)
LIGHT = np.array([0.42, 0.82, 0.38]) / np.linalg.norm([0.42, 0.82, 0.38])
SIZE = 260, 240  # Canvas in sheet pixels.
CENTER = 130, 130


class Solid:
    """Sampled surface: points, normals and a paint index for each sample."""

    def __init__(
        self,
        points,
        normals,
        colors,
        paint=None,
        ink=None,
        group=None,
        shade=0.12,
        front=False,
        rear=False,
        inner=None,
    ):
        self.p = np.float32(points)
        self.n = np.float32(normals)
        self.colors = colors if isinstance(colors, tuple) else (colors, colors)
        self.paint = paint
        self.ink = ink
        self.group = group
        self.shade = shade
        self.front = front  # On the face: not drawn from behind.
        self.rear = rear  # Only drawn from behind.
        self.inner = inner  # Tone of the inside, when the solid is a cap.


def turn(axis, degrees):
    """Rotation around F, Y or N."""
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    i = "FYN".index(axis)
    j, k = [(1, 2), (2, 0), (0, 1)][i]
    m = np.eye(3)
    m[j, j] = m[k, k] = c
    m[j, k], m[k, j] = -s, s
    return m


def ball(center, radii, colors, rotate=None, keep=None, decals=(), **more):
    """Ellipsoid. `keep` and the decals are tests on azimuth and elevation.

    Azimuth is 0 on the face, 90 on the visible side, 180 behind.
    """
    v, u = np.mgrid[-1:1:560j, 0:1:1100j]
    el = np.arcsin(v)
    az = u * 2 * np.pi - np.pi
    unit = np.stack([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)], -1)
    p = unit * radii
    n = unit / radii
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if rotate is not None:
        p, n = p @ rotate.T, n @ rotate.T
    az, el = np.degrees(az), np.degrees(el)
    m = np.ones(az.shape, bool) if keep is None else keep(az, el)
    paint = np.zeros(az.shape, "int32")
    palette = [colors if isinstance(colors, tuple) else (colors, colors)]
    for test, tones in decals:
        palette.append(tones if isinstance(tones, tuple) else (tones, tones))
        paint[test(az, el)] = len(palette) - 1
    solid = Solid((p + center)[m], n[m], palette[0], paint[m], **more)
    solid.palette = palette
    solid.open = keep is not None
    return solid


def lock(points, widths, colors, flat=0.5, wide=(0, 1, 0), **more):
    """Tapered lock along a smooth spine. `flat` is thickness over width."""
    from math import comb

    q = np.float64(points)
    k = len(q) - 1
    t = np.linspace(0, 1, 420)[:, None]
    spine = sum(comb(k, i) * t**i * (1 - t) ** (k - i) * q[i] for i in range(k + 1))
    w = np.interp(t[:, 0], np.linspace(0, 1, len(widths)), widths)
    w = cv2.GaussianBlur(w[None], (0, 0), 9, borderType=cv2.BORDER_REFLECT_101)[0]
    w[-1] = widths[-1]
    # Round off both ends.
    start = np.clip(t[:, 0] / 0.07, 0, 1)
    w *= np.sqrt(1 - (1 - start) ** 2)
    if widths[-1] > 1:
        end = np.clip((1 - t[:, 0]) / 0.05, 0, 1)
        w *= np.sqrt(1 - (1 - end) ** 2) * 0.35 + 0.65 * (end > 0)
    d = np.gradient(spine, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    side = np.float64(wide) - (d @ np.float64(wide))[:, None] * d
    side /= np.linalg.norm(side, axis=1)[:, None] + 1e-9
    deep = np.cross(d, side)
    a = np.linspace(0, 2 * np.pi, 220)[None, :, None]
    ring = np.cos(a) * side[:, None] + flat * np.sin(a) * deep[:, None]
    p = spine[:, None] + ring * w[:, None, None]
    n = np.cos(a) * side[:, None] * flat + np.sin(a) * deep[:, None]
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # Round caps close both ends.
    return Solid(p.reshape(-1, 3), n.reshape(-1, 3), colors, **more)


def hoop(center, radius, thick, colors, **more):
    """Ring standing in the profile plane."""
    a, b = np.mgrid[0 : 2 * np.pi : 420j, 0 : 2 * np.pi : 120j]
    n = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1)
    rim = np.stack([np.cos(a), np.sin(a), 0 * a], -1) * radius
    p = rim + n * thick + np.float64(center)
    return Solid(p.reshape(-1, 3), n.reshape(-1, 3), colors, **more)


def twin(solid):
    """The same solid on the other side of the head."""
    out = Solid(solid.p * [1, 1, -1], solid.n * [1, 1, -1], solid.colors, solid.paint, solid.ink, solid.group, solid.shade, solid.front, solid.rear, solid.inner)  # fmt: skip
    if hasattr(solid, "palette"):
        out.palette = solid.palette
        out.open = solid.open
    return out


def head(id=None):
    """Bare head. It hides what is behind it, and is never drawn."""
    a = ball((0, 0, 0), SKULL, "000000")
    b = ball((15, -26, 0), (25, 20, 19), "000000")
    a.group = b.group = "head"
    return [a, b]


def project(solid, turned):
    a = np.radians(turned)
    s, c = np.sin(a), np.cos(a)
    f, y, n = solid.p.T
    return f * s - n * c, -y, f * c + n * s


def lit(solid, turned):
    # The light follows the viewer a little, as on the native heads.
    a = np.radians(turned)
    eye = np.array([np.cos(a), 0, np.sin(a)])
    light = np.array([0.30, 0.86, 0.0]) + 0.42 * eye
    return solid.n @ (light / np.linalg.norm(light))


def view(solids, turned, skull=None, size=SIZE, center=CENTER):
    """Fill index, tones, ink mask and ink tones of one angle.

    `skull` is the drawn head: solids behind it are hidden there, not elsewhere.
    """
    h, w = size[1] * Z, size[0] * Z
    depth = np.full((h, w), -np.inf, "float32")
    label = np.zeros((h, w), "int32")
    tones = [None]
    owner = [None]
    hidden = "front" if turned > 100 else "rear"
    solids = [*head(), *(s for s in solids if not getattr(s, hidden))]
    # The inside of a cap shows where the drawn head leaves a gap.
    inside = [k for k, s in enumerate(solids) if getattr(s, "open", False)]
    passes = [(k, False) for k in range(len(solids))]
    passes += [(k, True) for k in inside if skull is not None]
    for n, (k, back) in enumerate(passes):
        solid = solids[k]
        if n == 2 and skull is not None:
            depth = np.where(skull, np.maximum(depth, 0), -np.inf).astype("float32")
        x, y, d = project(solid, turned)
        ix = np.round((x + center[0]) * Z).astype(int)
        iy = np.round((y + center[1]) * Z).astype(int)
        # Only the side turned to the viewer: never see through a gap.
        a = np.radians(turned)
        facing = solid.n @ np.array([np.cos(a), 0, np.sin(a)]) > -0.03
        if back:
            facing = ~facing
        ok = (ix >= 0) & (iy >= 0) & (ix < w) & (iy < h) & facing
        order = np.argsort(d[ok], kind="stable")
        ix, iy, dd = ix[ok][order], iy[ok][order], d[ok][order]
        if not len(dd):
            continue
        x0, y0 = max(ix.min() - 6, 0), max(iy.min() - 6, 0)
        x1, y1 = min(ix.max() + 7, w), min(iy.max() + 7, h)
        box = np.s_[y0:y1, x0:x1]
        ix, iy = ix - x0, iy - y0
        shape = y1 - y0, x1 - x0
        far = np.full(shape, -np.inf, "float32")
        far[iy, ix] = dd
        dark = (lit(solid, turned) < solid.shade)[ok][order].astype(int)
        paint = (
            np.zeros(len(dd), int) if solid.paint is None else solid.paint[ok][order]
        )
        part = np.zeros(shape, "int32")
        part[iy, ix] = 1 + paint * 2 + dark
        seen = part > 0
        full = (
            cv2.morphologyEx(
                seen.astype("uint8"), cv2.MORPH_CLOSE, np.ones((5, 5), "uint8")
            )
            > 0
        )
        far = nearest(far, seen)
        part = nearest(part, seen)
        # A clean border between the two tones, without stray samples.
        part = cv2.medianBlur(part.astype("uint8"), 11).astype("int32")
        win = full & (far > depth[box]) & (part > 0)
        if back:
            win &= ~skull[box] & (label[box] == 0)
        depth[box][win] = far[win]
        palette = getattr(solid, "palette", [solid.colors])
        if back:
            tone = solid.inner or solid.colors[1]
            palette = [(tone, tone)] * len(palette)
        base = len(tones)
        for light, shadow in palette:
            tones += [light, shadow]
            owner += [k, k]
        label[box][win] = 0 if solid.group == "head" else base + part[win] - 1
    # One index per colour and solid, so equal tones of a group are one area.
    seen = {}
    merge = np.arange(len(tones))
    for k, tone in enumerate(tones):
        if tone is not None:
            merge[k] = seen.setdefault((tone, solids[owner[k]].group or owner[k]), k)
    flat = merge[label]
    flat = cv2.medianBlur(flat.astype("uint8"), 7).astype("int32")
    return label, flat, tones, owner, solids, depth


def outline(label, owner, solids, depth, width=1.1):
    """Ink where a solid ends, or passes in front of another one."""
    own = np.array([-1 if k is None else k for k in owner])[label]
    lines = np.zeros(label.shape, bool)
    kin = np.zeros(label.shape, bool)  # Between two locks of one group.
    who = np.full(label.shape, -1, "int32")
    deep = np.where(np.isfinite(depth), depth, -999)
    for axis in (0, 1):
        a = [slice(None)] * 2
        b = [slice(None)] * 2
        a[axis], b[axis] = slice(1, None), slice(None, -1)
        a, b = tuple(a), tuple(b)
        diff = own[a] != own[b]
        ga = np.array(
            [hash(s.group) if s.group else -10 - i for i, s in enumerate(solids)] + [-1]
        )
        mates = ga[own[a]] == ga[own[b]]
        edge = diff & ~(mates & (np.abs(deep[a] - deep[b]) < 7))
        front = np.where(deep[a] >= deep[b], own[a], own[b])
        front = np.where(front < 0, np.maximum(own[a], own[b]), front)
        for s in (a, b):
            lines[s] |= edge
            kin[s] |= edge & mates
            who[s] = np.where(edge, front, who[s])
    # Locks which cross each other flicker along the crossing. Keep real edges.
    _n, comp, stats, _ = cv2.connectedComponentsWithStats(
        lines.astype("uint8"), connectivity=8
    )
    lines &= stats[comp, cv2.CC_STAT_AREA] > 14 * Z
    _n, comp, stats, _ = cv2.connectedComponentsWithStats(
        kin.astype("uint8"), connectivity=8
    )
    lines &= ~kin | (stats[comp, cv2.CC_STAT_AREA] > 60 * Z)
    r = max(1, round(width * Z / 2))
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    pen = (x * x + y * y <= r * r + 0.5).astype("uint8")
    wide = cv2.dilate(lines.astype("uint8"), pen) > 0
    who = nearest(who, lines) if lines.any() else who
    return wide, who


def dim(color, factor=0.5):
    return tuple(round(int(color[i : i + 2], 16) * factor) for i in (0, 2, 4))


def layers(solids, turned, width=1.1, skull=None):
    """Fills and ink of one angle, as colour maps."""
    label, flat, tones, owner, all_, depth = view(solids, turned, skull)
    lines, who = outline(label, owner, all_, depth, width)
    table = np.uint8([[(0, 0, 0) if c is None else dim(c, 1) for c in tones]])
    ink = np.uint8(
        [
            [dim(s.ink, 1) if s.ink else dim(s.colors[1], 0.55) for s in all_]
            + [(0, 0, 0)]
        ]
    )
    return flat, lab(table)[0], lines, lab(ink)[0][who]


def drawing(solids, turned, width=1.1, skull=None):
    """Same result as a measured drawing, ready to be turned into curves."""
    from .trace import Drawing

    label, table, lines, ink = layers(solids, turned, width, skull)
    d = Drawing.__new__(Drawing)
    d.lines = lines
    d.inside = lines | (label > 0)
    d.area = np.full(label.shape, -1, "int32")
    d.color = []
    for k in np.unique(label[label > 0]):
        for area, box, m in components((label == k) & ~lines, 4):
            if area >= 0.5 * Z * Z:
                d.area[box][m] = len(d.color)
                d.color.append(table[k].copy())
    if not d.color:
        return None
    d.area = nearest(d.area, d.area >= 0)
    d.area[~d.inside] = -1
    d.lab = np.float32(d.color)[np.maximum(d.area, 0)]
    d.lab[lines] = ink[lines]
    return d

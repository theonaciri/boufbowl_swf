"""Measure the drawing on a reference image and return vector contours.

The field sheets are flat vector drawings flattened to pixels. Every blurred
edge of an enlarged copy is first contracted to a step at its midpoint, which
gives back plain fills and continuous ink lines. The areas of each colour are
then fitted with Bezier curves, with sub-pixel accuracy.
"""

from collections import namedtuple

import cv2
import numpy as np
import potrace

Z = 4  # Working enlargement, in samples per reference pixel.
PAPER = 1000
# Line weight and blur which reproduce the references most closely.
Piece = namedtuple("Piece", "path color tint", defaults=(0,))


def enlarge(a):
    return cv2.resize(a, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)


def lab(a):
    return cv2.cvtColor(np.float32(a) / 255, cv2.COLOR_RGB2LAB)


def rgb(a):
    return cv2.cvtColor(np.float32(a)[None], cv2.COLOR_LAB2RGB)[0] * 255


def disc(r):
    n = round(r)
    y, x = np.mgrid[-n : n + 1, -n : n + 1]
    return (x * x + y * y <= r * r + 0.5).astype("uint8")


def sharpen(c, steps=10):
    """Contract edges. Each sample on a slope moves to its closest side.

    Extremes across an edge, such as the axis of an ink line, stay in place.
    Averaging runs along the edge only, and removes the pixel staircase.
    """
    h, w = c.shape[:2]
    y, x = np.mgrid[:h, :w].astype("float32")
    for _ in range(steps):
        gx = cv2.Sobel(cv2.GaussianBlur(c, (0, 0), 0.8), cv2.CV_32F, 1, 0)
        gy = cv2.Sobel(cv2.GaussianBlur(c, (0, 0), 0.8), cv2.CV_32F, 0, 1)
        # Direction of the strongest colour change, averaged over the edge.
        a, b, d = (
            cv2.GaussianBlur(m.sum(2), (0, 0), 1.3) for m in (gx * gx, gx * gy, gy * gy)
        )
        angle = 0.5 * np.arctan2(2 * b, a - d)
        u, v = np.cos(angle), np.sin(angle)
        p = cv2.remap(
            c, x + u, y + v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        q = cv2.remap(
            c, x - u, y - v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        dp = np.linalg.norm(c - p, axis=2)
        dq = np.linalg.norm(c - q, axis=2)
        slope = np.linalg.norm(p - q, axis=2) > 0.8 * (dp + dq)
        move = slope & (dp + dq > 0.8)
        c = np.where(move[..., None], np.where((dp < dq)[..., None], p, q), c)
        r = cv2.remap(
            c, x - 2 * v, y + 2 * u, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        s = cv2.remap(
            c, x + 2 * v, y - 2 * u, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        # Corners and line ends have different colours on both sides: leave them.
        same = np.linalg.norm(r - s, axis=2) < 14
        c = np.where(same[..., None], (r + s + c) / 3, c)
    return c


def palette(colors, tolerance, least):
    """Dense colour modes, most frequent first."""
    left = colors.copy()
    found = []
    while len(left) > least and len(found) < 40:
        quant = np.round(left / 2.5).astype(int)
        keys, count = np.unique(quant, axis=0, return_counts=True)
        mode = keys[count.argmax()] * 2.5
        for _ in range(4):
            near = np.linalg.norm(left - mode, axis=1) < tolerance
            if not near.any():
                break
            mode = np.median(left[near], axis=0)
        near = np.linalg.norm(left - mode, axis=1) < tolerance
        if near.sum() >= least:
            found.append(mode)
        if not near.any():
            near = np.linalg.norm(left - keys[count.argmax()] * 2.5, axis=1) < 3
        left = left[~near]
    return np.float32(found)


def curves(mask, turd=6, smooth=0.8, tolerance=0.3, at=(0, 0)):
    """Contours of a mask in reference pixels, holes included."""
    if not mask.any():
        return ""
    # A margin closes the contours on the border of the image.
    mask = np.pad(mask, 2)
    if smooth:
        soft = cv2.GaussianBlur(mask.astype("float32"), (0, 0), smooth)
        mask = soft > 0.5
    out = []

    def pt(p):
        return f"{(p.x - 2 + at[0]) / Z:.3f} {(p.y - 2 + at[1]) / Z:.3f}"

    # Bitmap treats dark samples as the drawing.
    for c in potrace.Bitmap(~mask).trace(
        turdsize=turd, alphamax=1.0, opticurve=True, opttolerance=tolerance
    ):
        d = "M" + pt(c.start_point)
        for s in c.segments:
            if s.is_corner:
                d += "L" + pt(s.c) + "L" + pt(s.end_point)
            else:
                d += "C" + pt(s.c1) + " " + pt(s.c2) + " " + pt(s.end_point)
        out.append(d + "Z")
    return "".join(out)


def components(m, connectivity=4):
    n, comp, stats, _ = cv2.connectedComponentsWithStats(
        m.astype("uint8"), connectivity=connectivity
    )
    for j in range(1, n):
        x, y, w, h, area = stats[j]
        box = np.s_[y : y + h, x : x + w]
        yield area, box, comp[box] == j


def nearest(labels, valid):
    """Continue labels over invalid samples from the closest valid one."""
    _, idx = cv2.distanceTransformWithLabels(
        (~valid).astype("uint8"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    table = np.zeros(idx.max() + 1, labels.dtype)
    table[idx[valid]] = labels[valid]
    return table[idx]


def hexa(c):
    return "".join(f"{int(np.clip(round(float(v)), 0, 255)):02x}" for v in c)


def segment(image, mask, tolerance=7.0, least=0.9):
    """Label map of the drawing and the colour of every label."""
    c = sharpen(lab(cv2.GaussianBlur(enlarge(image), (0, 0), 0.25 * Z)))
    white = lab(np.uint8([[[255, 255, 255]]]))[0, 0]
    wide = enlarge(mask.astype("float32")) > 0.5
    # White connected to the outside is paper, enclosed white is a fill.
    pale = (np.linalg.norm(c - white, axis=2) < 7) | ~wide
    _, zones = cv2.connectedComponents(pale.astype("uint8"), connectivity=4)
    inside = ~np.isin(zones, np.unique(zones[~wide])) | (zones == 0)
    # A pale outline may leak. The halo itself is never this deep.
    inside |= cv2.erode(wide.astype("uint8"), disc(1.7 * Z)) > 0
    tones = palette(c[inside], tolerance, Z * Z)
    d = np.stack([np.linalg.norm(c - t, axis=2) for t in tones], 2)
    labels = d.argmin(2).astype("int32")
    labels[~inside] = PAPER
    # Blends left at a junction go to the surrounding areas.
    for k in range(len(tones)):
        for area, box, m in components(labels == k, 8):
            if area < least * Z * Z:
                labels[box][m] = -1
    labels = nearest(labels, inside & (labels >= 0))
    labels[~inside] = PAPER
    return labels, c


def padded(box, pad, shape):
    return tuple(
        slice(max(b.start - pad, 0), min(b.stop + pad, n)) for b, n in zip(box, shape)
    )


def split_lines(labels, c):
    """Mark the narrow parts darker than their surroundings as ink."""
    lines = np.zeros(labels.shape, bool)
    for k in np.unique(labels[labels != PAPER]):
        m = labels == k
        # Lashes and pupils are black shapes, whatever their thickness.
        if (
            np.median(c[m][:, 0]) < 14
            and cv2.erode(m.astype("uint8"), disc(1.05 * Z)).any()
        ):
            continue
        body = cv2.morphologyEx(m.astype("uint8"), cv2.MORPH_OPEN, disc(1.05 * Z)) > 0
        rest = m & ~body
        for area, box, part in components(rest, 8):
            if area < 2.2 * Z * Z:
                continue
            wide = padded(box, 6, labels.shape)
            own = np.zeros(labels.shape, bool)[wide]
            y, x = box[0].start - wide[0].start, box[1].start - wide[1].start
            own[y : y + part.shape[0], x : x + part.shape[1]] = part
            ring = (cv2.dilate(own.astype("uint8"), disc(1.2 * Z)) > 0) & ~m[wide]
            if not ring.any():
                continue
            local = c[wide][:, :, 0]
            if np.median(local[own]) < np.median(local[ring]) - 5:
                lines[wide] |= own
    return lines


def ink(lines, fills, c, count=5, trim=0.34):
    """Lines at their drawn weight.

    Blur makes a line wide and pale. Trimming both sides while raising its
    contrast by the same factor keeps the look at the size of the reference.
    """
    if not lines.any():
        return
    half = cv2.distanceTransform(lines.astype("uint8"), cv2.DIST_L2, 5)
    top = cv2.dilate(half, disc(1.2 * Z))
    cut = np.minimum(trim * Z, 0.4 * top)
    thin = lines & (half > cut)
    gain = np.clip(top / np.maximum(top - cut, 1), 1, 1.12)

    def spread(values, where, sigma):
        w = cv2.GaussianBlur(where.astype("float32"), (0, 0), sigma)[..., None]
        v = cv2.GaussianBlur(np.float32(values * where[..., None]), (0, 0), sigma)
        return v / np.maximum(w, 1e-5)

    axis = lines & (half > 0.7 * top)
    tone = spread(c, axis, 1.2 * Z)
    ground = spread(fills, ~lines, 1.5 * Z)
    tone = ground + (tone - ground) * gain[..., None]
    tone[:, :, 0] = np.maximum(tone[:, :, 0], 2)
    data = np.float32(tone[thin])
    cv2.setRNGSeed(4)
    k = min(count, len(data))
    _, tag, centers = cv2.kmeans(data, k, None, (3, 30, 0.3), 3, cv2.KMEANS_PP_CENTERS)
    ids = np.full(lines.shape, -1, "int32")
    ids[thin] = tag[:, 0]
    # Short runs of another tone would show as spots along a line.
    for j in range(k):
        for area, box, m in components(ids == j, 8):
            if area < 3 * Z * Z:
                ids[box][m] = -1
    ids = nearest(ids, ids >= 0) if (ids >= 0).any() else np.where(thin, 0, -1)
    for j in range(k):
        m = thin & (cv2.dilate((ids == j).astype("uint8"), disc(1.5)) > 0)
        if m.any():
            yield Piece(curves(m, turd=4, smooth=0.6), hexa(rgb(centers[j : j + 1])[0]))


class Drawing:
    """A measured reference: areas of one colour, and ink on top of them."""

    def __init__(self, image, mask, **options):
        labels, self.lab = segment(image, mask, **options)
        self.inside = labels != PAPER
        self.lines = split_lines(labels, self.lab)
        # An ink line separates two areas, even when they share one colour.
        self.area = np.full(labels.shape, -1, "int32")
        self.color = []
        for k in np.unique(labels[self.inside]):
            for size, box, m in components((labels == k) & ~self.lines, 4):
                if size < 0.5 * Z * Z:
                    continue
                self.area[box][m] = len(self.color)
                self.color.append(np.median(self.lab[box][m], axis=0))
        self.area = nearest(self.area, self.area >= 0)
        self.area[~self.inside] = -1

    def pieces(self, visible=None, under=(), tint=None):
        """Vector pieces for the visible samples of one part.

        `under` continues the part where another one hides it, as pairs of a
        mask and a colour. Its left and right borders receive an ink line.
        """
        visible = self.inside if visible is None else visible & self.inside
        area = np.full(self.area.shape, -1, "int32")
        lines = self.lines & visible
        c = self.lab
        color = list(self.color)
        if under:
            c = c.copy()
            for m, tone in under:
                area[m] = len(color)
                color.append(np.float32(tone))
            shape = area >= 0
            edge = shape & ~(
                cv2.erode((shape | visible).astype("uint8"), np.ones((1, 7), "uint8"))
                > 0
            )
            edge &= ~(cv2.dilate(visible.astype("uint8"), disc(0.5 * Z)) > 0)
            tones = np.float32(color)[area[edge]] * [0.52, 0.8, 0.8]
            c[edge] = tones
            lines |= edge
        area[visible] = self.area[visible]
        if under:
            # Close the pinholes between the visible and the hidden part.
            solid = (area >= 0).astype("uint8")
            pin = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, disc(1.2 * Z)) > solid
            area = np.where(pin, nearest(area, area >= 0), area)
        painted = np.zeros_like(c) + np.float32([100, 0, 0])
        table = np.float32(color)
        painted[area >= 0] = table[area[area >= 0]]
        regions = []
        for k in np.unique(area[area >= 0]):
            for size, box, m in components(area == k, 4):
                if size >= 0.5 * Z * Z:
                    regions.append((size, box, m, table[k]))
        # Areas of one colour channel stay together, to be tinted as a group.
        tint = tint or (lambda color: (0, color))
        regions = [(*r, tint(hexa(rgb(r[3][None])[0]))) for r in regions]
        regions.sort(key=lambda r: (r[4][0], -r[0]))
        later = np.zeros(area.shape, bool)
        stack = []
        for _, box, m, _tone, (channel, color) in reversed(regions):
            wide = padded(box, 2 * Z, area.shape)
            full = np.zeros(later[wide].shape, bool)
            y, x = box[0].start - wide[0].start, box[1].start - wide[1].start
            full[y : y + m.shape[0], x : x + m.shape[1]] = m
            # Continue under the areas drawn afterwards, leaving no seam.
            grown = full | (
                (cv2.dilate(full.astype("uint8"), disc(1.2 * Z)) > 0) & later[wide]
            )
            path = curves(grown, at=(wide[1].start, wide[0].start))
            stack.append(Piece(path, color, channel))
            later[wide] |= full
        out = [*reversed(stack), *ink(lines, painted, c)]
        return [p for p in out if p.path]


def painted(paths, size, origin, width=1.7):
    """Drawing made from vector paths, in sheet pixels, without a reference."""
    d = Drawing.__new__(Drawing)
    shape = size[1] * Z, size[0] * Z
    fills = np.full(shape, -1, "int32")
    strokes = np.full(shape, -1, "int32")
    for i, (path, fill, line, *own) in enumerate(paths):
        loops = [
            np.round((q + origin) * Z * 16).astype("int32") for q in flatten(path, 24)
        ]
        if fill:
            m = np.zeros(shape, "uint8")
            cv2.fillPoly(m, loops, 1, shift=4)
            fills[m > 0], strokes[m > 0] = i, -1
        if line:
            m = np.zeros(shape, "uint8")
            closed = path.rstrip().endswith("Z")
            cv2.polylines(
                m, loops, closed, 1, round((own[0] if own else width) * Z), shift=4
            )
            strokes[m > 0] = i
    d.lines = strokes >= 0
    d.inside = d.lines | (fills >= 0)
    d.area = np.full(shape, -1, "int32")
    d.color = []

    def tones(column):
        return np.concatenate(
            [
                lab(
                    np.uint8(
                        [
                            [
                                [
                                    int((p[column] or "0" * 6)[i : i + 2], 16)
                                    for i in (0, 2, 4)
                                ]
                            ]
                        ]
                    )
                )[0]
                for p in paths
            ]
        )

    fill, line = tones(1), tones(2)
    for k in np.unique(fills[fills >= 0]):
        for area, box, m in components((fills == k) & ~d.lines, 4):
            if area >= 0.5 * Z * Z:
                d.area[box][m] = len(d.color)
                d.color.append(fill[k].copy())
    d.area = nearest(d.area, d.area >= 0)
    d.area[~d.inside] = -1
    d.lab = np.float32(d.color)[np.maximum(d.area, 0)]
    d.lab[d.lines] = line[strokes[d.lines]]
    return d


def flatten(d, steps=10):
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.svgLib.path import parse_path

    pen = RecordingPen()
    parse_path(d, pen)
    loops = []
    t = np.linspace(0, 1, steps + 1)[1:, None]
    for op, pts in pen.value:
        p = np.float64(pts) if pts else None
        if op == "moveTo":
            loops.append([p[0]])
        elif op == "lineTo":
            loops[-1].append(p[0])
        elif op == "curveTo":
            a = loops[-1][-1]
            loops[-1].extend(
                (1 - t) ** 3 * a
                + 3 * t * (1 - t) ** 2 * p[0]
                + 3 * t * t * (1 - t) * p[1]
                + t**3 * p[2]
            )
        elif op == "qCurveTo":
            a = loops[-1][-1]
            loops[-1].extend((1 - t) ** 2 * a + 2 * t * (1 - t) * p[0] + t * t * p[1])
    return [np.array(q) for q in loops]


def raster(pieces, w, h, scale=1.0, over=4, paper=(255, 255, 255)):
    """Preview without Flash."""
    k = scale * over
    a = np.zeros((round(h * k), round(w * k), 3), "uint8")
    a[:] = paper
    for p in pieces:
        c = tuple(int(p.color[i : i + 2], 16) for i in (0, 2, 4))
        loops = [np.round(q * k * 16 - 8).astype("int32") for q in flatten(p.path)]
        cv2.fillPoly(a, loops, c, shift=4)
    return cv2.resize(
        a, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA
    )

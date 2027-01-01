"""Profile head of a player, measured on its reference."""

import hashlib
import pickle
from functools import cached_property
from pathlib import Path

import cv2
import numpy as np

from . import anatomy, portraits
from . import shapes as sw
from .legends import HEADS, topping
from .native import grouped
from .rig import LOOSE, WIDTH, fit, redraw
from .trace import Drawing, Piece, Z, curves, disc, flatten, hexa, lab, painted, rgb

HERE = Path(__file__).parent
CACHE = HERE.parents[1] / ".local/cast/measured"
# Foot anchor on the reference image, and its pixels per Flash pixel.
ANCHORS = {
    61: (533, 330, 3.6),
    131: (524, 663, 3.6),
    62: (412, 330, 3.6),
    72: (681, 330, 3.6),
    71: (786, 330, 3.6),
    102: (404, 662, 3.6),
    101: (524, 662, 3.6),
    112: (678, 662, 3.6),
    111: (787, 662, 3.6),
    82: (408, 329, 3.6),
    81: (510, 329, 3.6),
    31: (527, 665, 3.6),
    22: (663, 665, 3.6),
    21: (757, 661, 3.6),
    122: (422, 330, 3.6),
    121: (513, 330, 3.6),
    52: (639, 331, 3.6),
    51: (751, 331, 3.6),
    132: (431, 663, 3.6),
    41: (760, 659, 3.6),
}
HEAD = (-11.2, -68.95)
GLASSES = [(33, -206), (56, -206), (56, -168), (33, -168)]
# Places where the paper shows between two limbs.
GAPS = [
    [(-15, -118), (-7, -118), (-7, -102), (-15, -102)],
    [(12, -80), (26, -80), (26, -58), (12, -58)],
]


# Slivers of the red uniform and white paper along the profile cut.
# Follow the underside of each jaw (or beard) in field-sheet coordinates.
COLLARS = {
    21: [(13.3, -171.2), (7.9, -173.3), (3.2, -176.4), (0.7, -175.5), (0.7, -163.6), (13.3, -163.6)],
    31: [(17.6, -170.3), (11.3, -172.1), (7.4, -173.7), (2.3, -176.9), (0.7, -174.2), (1.3, -162.9), (17.6, -162.9)],
    41: [(24.3, -152.6), (18, -151.6), (14.8, -150), (9.9, -154), (7.5, -159), (6.5, -162), (7.0, -166.1), (9.7, -168.5), (9.3, -173.9), (2.3, -177), (1.1, -170.8), (0.5, -143.8), (24.3, -142.0)],
    51: [(10.6, -173.0), (7.2, -176.8), (2.5, -178.2), (1.3, -172.3), (10.6, -168.7)],
    52: [(20.5, -168.8), (2.9, -168.3), (3.2, -161.8), (20.5, -161.8)],
    71: [(14.6, -171.0), (9.7, -172.4), (1.6, -176.2), (-0.2, -171.7), (14.6, -161.8)],
    81: [(12.1, -171.2), (3.6, -175.7), (1.4, -172.3), (12.1, -165.8)],
    101: [(10.6, -171.4), (4.9, -174.2), (4.1, -171.7), (3.4, -167.4), (10.8, -166.3)],
    111: [(30.4, -157.5), (23.9, -163.8), (22.5, -167.8), (20.5, -168.8), (12.8, -171.4), (7.2, -174.1), (1.8, -177.5), (-0.4, -176.0), (-1.1, -150.1), (29.7, -150.1)],
    131: [(14.6, -172.6), (7.7, -175.0), (1.4, -178.4), (-22.7, -171.5), (-26.6, -158.2), (13.5, -154.6)],
}  # fmt: skip


def lower_lock(image, mask, origin):
    """Finish the lock of the Sadida M which the Sadida F hides on the sheet."""
    image, m = image.copy(), mask.astype("uint8")
    tip = (
        np.float64([(-54, -242), (-72, -241), (-81, -230), (-75, -219), (-44, -229)])
        + origin
    )
    full = cv2.fillPoly(
        np.zeros_like(m), [np.round(tip * 16).astype("int32")], 1, shift=4
    )
    new = (full > 0) & ~mask
    image[new] = (112, 124, 8)
    edge = new & (cv2.erode(full | m, np.ones((3, 3), "uint8")) == 0)
    image[edge] = (62, 68, 8)
    # The old cut edge is now inside the lock.
    seam = (
        mask
        & (full > 0)
        & (cv2.dilate(new.astype("uint8"), np.ones((3, 3), "uint8")) > 0)
    )
    image[seam] = (112, 124, 8)
    return image, mask | new


class Player:
    """Profile of one player, measured on the field sheet of its class."""

    def __init__(self, id, folder=CACHE):
        from .sources import frames, source

        self.id = id
        x0, y0, density = ANCHORS[id]
        _, left, top, _, _ = frames[id]
        self.female = id % 10 == 2
        self.origin = origin = (x0 - left, y0 - top)
        self.scale = density / 3.6
        image, mask = source(id)
        if id == 111:
            image, mask = lower_lock(image, mask, origin)
        self.drawing = _cached(id, image, mask, folder)
        frame = anatomy.Frame(self.drawing.area.shape, self.female, origin, self.scale)
        # The glasses of the Fecas reach out of the face.
        tidy(self.drawing, frame.polygon(GLASSES) if id in (51, 52) else None)
        self.body = anatomy.Body(
            self.drawing,
            self.female,
            origin,
            self.scale,
            extra=anatomy.EXTRA.get(id, ()),
            gaps=GAPS,
        )
        # Stray ink beside the boots belongs to no limb, and not to the head.
        head = self.body.zone("head")
        head[round((origin[1] - 135 * self.scale) * Z) :] = False
        if id in COLLARS:
            head &= ~self.body.polygon(COLLARS[id])
        if id == 31:
            wings = head & self.body.polygon(anatomy.WINGS)
            head = head & ~wings
            m = wings & self.body.polygon(LOWER_WING)
            self.feathers = [Piece(curves(m), "23211d")]
        # Ink of the collar comes close to the chin. It stays on the body.
        areas = (head & ~self.drawing.lines).astype("uint8")
        self.head = head & (cv2.dilate(areas, disc(1.3 * Z)) > 0)

    @cached_property
    def face(self):
        tone = lab(np.uint8([[_bytes(self.skin())]]))[0, 0]
        return portraits.Face(self.id, self.drawing, self.body, self.head, tone)

    def skin(self):
        area = [(-26, -134), (-9, -134), (-10, -116), (-30, -116)]
        d = self.drawing
        m = self.body.polygon(area) & d.inside & ~d.lines
        ids, count = np.unique(d.area[m], return_counts=True)
        return hexa(rgb(d.color[ids[count.argmax()]][None])[0])

    def place(self, x, y):
        """Reference pixels to twips in the profile head."""
        k = 1 / (self.scale * 3.6)
        u, v = (self.origin[0] - x) * k, (y - self.origin[1]) * k
        return (u - HEAD[0]) * 20, (v - HEAD[1]) * 20

    def draw(self, name, cache, tint):
        """Layers of one expression of the profile head."""
        out = []
        for key, make in self.face.layers(name.split("_")[1], tint):
            if key not in cache:
                cache[key] = encode(make(), self.place, 3.6 * self.scale)
            out += cache[key]
        return out

    def wing(self):
        return encode(self.feathers, wing(self.origin, self.scale), 3.6 * self.scale)


SKINS = {
    91: "c99957",
    141: "b69674",
    142: "b6aa8e",
    151: "b69674",
    152: "b6aa8e",
    161: "b69674",
    162: "b6aa8e",
    503: "ca9656",
    507: "8b5a30",
    508: "fcc987",
    510: "d99a50",
    512: "dedeca",
    513: "fef2ee",
    515: "cfa007",
    518: "f6d2b2",
    502: "e7b98c",
    504: "37291b",
    514: "f6f1e2",
    517: "8a5532",
    92: "d4a77a",
    501: "93713e",
    505: "f5c678",
    506: "9a6034",
    509: "f3aa63",
    511: "60859b",
    516: "870c09",
}


FEMALE = (92, 142, 152, 162, 502, 503, 506, 507, 508, 510)
EXACT = (141, 142, 151, 152, 161, 162, 504, 513, 515)  # Masks without eyelids.


class Legend(Player):
    """Head drawn in plain curves, for the players without a field sheet."""

    def __init__(self, id):
        self.id = id
        self.female = id in FEMALE
        self.origin = (125, 325)
        self.scale = 1.0
        paths = [(d, fill.lstrip("="), *more) for d, fill, *more in HEADS[id]]
        # The quiff of Skunk reaches further forward than any other head.
        size = (212 if id == 518 else 190, 185)
        self.drawing = painted(paths, size, self.origin, width=1.4)
        shape = self.drawing.area.shape
        self.body = anatomy.Frame(shape, self.female, self.origin)
        self.head = self.drawing.inside

    def skin(self):
        return SKINS[self.id]

    def draw(self, name, cache, tint):
        # Tracing would lose parts as thin as the goatee: they keep their exact outline.
        flat = lambda x, y: (x * 20, y * 20)
        top = topping(self.id, name)
        top = grouped([(0, sw.shape(top, flat))]) if top else []
        if self.id not in EXACT:
            return [*super().draw(name, cache, tint), *top]
        # No eyelid moves on this mask: nothing needs to be traced.
        if "head" not in cache:
            place = lambda x, y: self.place(self.origin[0] + x, self.origin[1] + y)
            entries = []
            for d, fill, line, *_ in HEADS[self.id]:
                channel, fill = tint(fill) if fill else (0, "")
                entries.append((channel, sw.shape([(d, fill, line, WIDTH)], place)))
            cache["head"] = grouped(entries)
        return [*cache["head"], *top]


def player(id, folder=CACHE):
    return Legend(id) if id in HEADS else Player(id, folder)


def tidy(d, keep=None, least=45, passes=3):
    """Drop the specks of paper caught in the corners of the silhouette."""
    pale = [k for k, c in enumerate(d.color) if c[0] > 82 and abs(c[1:]).sum() < 16]
    for _ in range(passes):
        edge = cv2.dilate((~d.inside).astype("uint8"), disc(2)) > 0
        for k in pale:
            m = (d.area == k) & d.inside & ~d.lines
            if keep is not None and (m & keep).any():
                continue
            if 0 < m.sum() < least * Z * Z and (m & edge).any():
                d.inside &= ~m
    d.area[~d.inside] = -1


LOWER_WING = [
    (-80, -168),
    (-37, -168),
    (-33, -158),
    (-20, -153),
    (-20, -140),
    (-80, -140),
]


def wing(origin, scale):
    """The skeleton holds two copies of one wing. Fit the lower one."""
    m = np.array([[1.081757, -0.162354, 3.85], [0.162354, 1.081757, -50.0], [0, 0, 1]])
    back = np.linalg.inv(m)

    def local(x, y):
        u, v = (origin[0] - x) / scale / 3.6, (y - origin[1]) / scale / 3.6
        p = back @ [u, v, 1]
        return p[0] * 20, p[1] * 20

    return local


def encode(pieces, place, density=3.6):
    """Traced areas with few curves. `density` is in reference pixels per pixel."""
    out = []
    for p in pieces:
        loops = [q / density for q in flatten(p.path)]
        if p.width:
            d = "".join(fit(q, False, LOOSE, calm=15, angle=60, reach=0.35, free=True) for q in loops)  # fmt: skip
            paths = [(d, "", p.color, p.width)]
        else:
            d = redraw(loops, LOOSE)
            paths = [(d, p.color, "", 0)]
        if d:
            out.append((p.tint, sw.shape(paths, lambda x, y: place(x * density, y * density))))  # fmt: skip
    return grouped(out)


def cached(folder, name, make):
    """Reuse existing drawings even when the caller disables cache writes."""
    path = (folder or CACHE) / name
    if path.exists():
        return pickle.loads(path.read_bytes())
    value = make()
    if folder is not None:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(pickle.dumps(value))
    return value


def _cached(id, image, mask, folder):
    code = (HERE / "trace.py").read_bytes()
    key = hashlib.md5(code + image.tobytes() + mask.tobytes()).hexdigest()[:12]
    return cached(folder, f"{id}-{key}.pkl", lambda: Drawing(image, mask))


def _bytes(color):
    return [int(color[i : i + 2], 16) for i in (0, 2, 4)]

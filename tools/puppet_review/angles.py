"""Heads seen from the angles which no reference shows.

The native face, with its eyes and expressions, is placed under the solids of
`hair.py`. Everything goes in the head symbols, in the coordinates of the
native heads, so the timelines of the game animate them unchanged.
"""

import hashlib
from pathlib import Path

import cv2
import numpy as np

from . import shapes as sw
from .hair import BUILT
from .measured import cached
from .native import SHAPES, dim, grouped, placed
from .tint import EYES, HAIR, SKIN, TONES
from .trace import Z, curves, disc, flatten
from .volume import ANGLES, CENTER, SIZE, drawing

VIEWS = ("2", "2b", "f", "4", "4b", "d")
BACK = ("4", "4b", "d")
# Middle of the skull in each native head, in Flash pixels.
MIDDLE = {"2": 10.0, "2b": 10.4, "4": 10.5, "4b": 11.0, "f": 11.3, "d": 11.2}
# The native heads are a little wider than the solids in these views.
STRETCH = {"2b": 1.04, "4b": 1.07}
# From the head to the hair symbol, which the game draws over the neck.
HAIR_AT = {"4": (-0.06, -0.16), "4b": (0.7, -0.04), "d": (0.16, -0.4)}
CHIN = 22.65
GROW = 1.07
SKULL_Y = 8.1

# Donor of the face, then what differs from a plain tinted skin.
FACES = {
    62: {"lib": 12, "ears": True}, 72: {"lib": 12, "white": "f1d29b", "iris": "0a0708"},
    71: {"lib": 11, "white": "efd198", "iris": "102f2f"}, 102: {"lib": 12}, 101: {"lib": 61, "ring": 2.0},
    112: {"lib": 12, "iris": "5e0607"},
    111: {"lib": 11, "iris": "050401", "channel": HAIR, "ink": "6d7208"},
    82: {"lib": 12, "iris": "040302", "base": ("fefefe", "faebc9"), "patch": "584e29"},
    81: {"lib": 11, "iris": "040302", "base": ("fefefe", "faebc9"), "patch": "584e29"},
    31: {"lib": 11, "iris": "030102", "ears": True}, 22: {"lib": 12, "iris": "d48a56"},
    21: {"lib": 11, "iris": "d88649"}, 122: {"lib": 12, "iris": "6497a3", "ears": True},
    121: {"lib": 61, "base": ("f0e2af", "cdbd86"), "white": "020101", "ink": "897a49", "fixed": True},
    516: {"lib": 61, "base": ("d9d8d0", "a9a89d"), "white": "060505", "ink": "6f6d63", "fixed": True},
    52: {"lib": 12, "iris": "5cc9b4"}, 51: {"lib": 11, "iris": "5edcc9", "ink": "8a7a66", "ears": True},
    132: {"lib": 11, "base": ("e0e2d9", "a9a99d"), "round": True, "ink": "3d3d3c", "over": True, "fixed": True},
    131: {"lib": 11, "base": ("e0e2d9", "a9a99d"), "round": True, "ink": "3d3d3c", "over": True, "fixed": True},
    41: {"lib": 11, "iris": "112829", "ears": True, "ink": "7a4a30"},
    501: {"lib": 61, "ink": "2a1026"}, 505: {"lib": 61}, 506: {"lib": 12, "iris": "5e0607"},
    509: {"lib": 11, "iris": "c9281d", "ears": True}, 511: {"lib": 11, "iris": "cd3120", "ink": "101b22"},
    92: {"lib": 12, "round": True, "ink": "352e21", "hood": 19.6},
}  # fmt: skip


def middle(lib, view):
    # The Iop heads sit one pixel aside in the front and back views.
    return MIDDLE[view] + (1.0 if lib == 61 and view == "f" else 0.0)


def fitted(item, lib, view):
    def place(x, y):
        u, v = placed(item, x, y)
        u = MIDDLE[view] + (u - middle(lib, view)) * GROW
        return u * 20, (CHIN + (v - CHIN) * GROW) * 20

    return place


def symbol(lib, name):
    heads = SHAPES["heads"][str(lib)]
    return heads.get(name) or heads["tete_neutre_" + name.rsplit("_", 1)[1]]


def without_ears(items, limit=None):
    """Contour of the skull alone, for heads whose hair hides the ears.

    `limit` cuts it at a height, for a hood which leaves the chin free.
    """
    main = max(
        (i for i in items if i["fill"] == "808080"),
        key=lambda i: np.ptp(points(i)[:, 0]) * np.ptp(points(i)[:, 1]),
    )
    fine = 12
    m = np.zeros((30 * fine, 30 * fine), "uint8")
    # Some heads have their jaw apart. Ears are the pieces on the sides.
    jaw = [
        i
        for i in items
        if i["fill"] == "808080" and np.ptp(points(i)[:, 0]) > 8 and i is not main
    ]
    for i in (main, *jaw):
        p = (points(i) + 3) * fine
        cv2.fillPoly(m, [np.round(p).astype("int32")], 1)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, disc(3.4 * fine)) > 0
    if limit:
        m[round((limit + 3) * fine) :] = False
    path = curves(m, turd=20, smooth=1.5)
    scale = Z / fine
    return path, lambda x, y: (x * scale - 3, y * scale - 3)


def points(item):
    q = max(flatten(item["d"]), key=len)
    return np.stack(placed(item, q[:, 0], q[:, 1]), 1)


def silhouette(id, view):
    """Drawn head on the canvas of the solids."""
    lib = FACES[id]["lib"]
    items = [i for i in symbol(lib, "tete_neutre_" + view) if i["tint"] == SKIN]
    path, back = without_ears(items)
    m = np.zeros((SIZE[1] * Z, SIZE[0] * Z), "uint8")
    for q in flatten(path):
        x, y = back(q[:, 0], q[:, 1])
        wide = GROW * 3.6 / STRETCH.get(view, 1)
        x = CENTER[0] - (x - middle(lib, view)) * wide
        y = CENTER[1] + (CHIN + (y - CHIN) * GROW - SKULL_Y) * 3.6
        cv2.fillPoly(m, [np.round(np.stack([x, y], 1) * Z).astype("int32")], 1)
    return m > 0


def skull(id, name, view):
    """Bare head: skin, shade and ears."""
    face = FACES[id]
    lib = face["lib"]
    items = [i for i in symbol(lib, name) if i["tint"] == SKIN]
    channel = face.get("channel", SKIN)
    base = face.get("base")
    if base:
        channel = 0

    def tone(grey):
        if not base:
            return grey
        return base[1] if grey == "54514a" else base[0]

    out = []
    if not face.get("ears"):
        path, back = without_ears(items)

        def place(x, y):
            u, v = back(x, y)
            u = MIDDLE[view] + (u - middle(lib, view)) * GROW
            return u * 20, (CHIN + (v - CHIN) * GROW) * 20

        out += sw.shape([(path, tone("808080"), "00000073", 1)], place)
        items = [i for i in items if i["fill"] == "54514a"]
    for i in items:
        fill = tone(i["fill"]) if i["fill"] else ""
        out += sw.shape([(i["d"], fill, i["line"], 1)], fitted(i, lib, view))
    if limit := face.get("hood"):
        return [(channel, out), *hood(id, view, limit)]
    return [(channel, out)]


def hood(id, view, limit):
    """Tight cloth on the skull, down to a height."""
    lib = FACES[id]["lib"]
    items = [i for i in symbol(lib, "tete_neutre_" + view) if i["tint"] == SKIN]
    path, back = without_ears(items, None if view in BACK else limit)

    def place(x, y):
        u, v = back(x, y)
        u = MIDDLE[view] + (u - middle(lib, view)) * GROW
        return u * 20, (CHIN + (v - CHIN) * GROW) * 20

    shades = [i for i in items if i["fill"] == "54514a" and view in BACK]
    out = [(HAIR, sw.shape([(path, "808080", "120f09ff", 6)], place))]
    for i in shades:
        out.append((HAIR, sw.shape([(i["d"], "54514a", "", 0)], fitted(i, lib, view))))
    return out


def glasses(view):
    """Thin metal rims, with enough transparency to see every expression."""
    frames = {"f": (159, 293, 42), "2b": (96, 235, 39), "2": (12, 111, 32)}
    left, right, rx = frames[view]
    y = 337
    rim = "67797e"
    bridge = f"M{left + rx} {y} Q{(left + right) // 2} {y - 24} {right - rx} {y}"
    paths = [(bridge, "", rim, 5)]
    for x in (left, right):
        paths.append((sw.ellipse(x, y, rx, 50), "c7f5ff24", rim, 5))
        glint = f"M{x - rx + 10} {y - 10} Q{x - rx + 12} {y - 28} {x - 9} {y - 38}"
        paths.append((glint, "", "ffffffce", 6))
    return sw.shape(paths, lambda x, y: (x, y))


def chin_guard(view):
    """Kabrok's angular collar sits behind his jaw, as in the profile."""
    corners = {"f": (56, 226, 396), "2b": (28, 152, 370), "2": (-28, 57, 326)}
    left, tip, right = corners[view]
    return sw.shape(
        [
            (
                f"M{left} 429 L{left + 38} 358 L{right - 32} 358 L{right} 427 L{tip} 505Z",
                "d0cbbb",
                "87826e",
                8,
            ),
            (
                f"M{left + 5} 428 L{tip} 484 L{right - 4} 414 L{right - 4} 426 L{tip} 500Z",
                "aea893",
                "",
                0,
            ),
        ],
        lambda x, y: (x, y),
    )


def eyes(id, name, view):
    face = FACES[id]
    lib = face["lib"]
    if face.get("fixed") or face.get("round"):
        name = "tete_neutre_" + view
    if face.get("round"):
        name = "tete_expression05_" + view
    entries = []
    # A few expressions repeat the jaw or an ear without its tint.
    items = [
        i
        for i in symbol(lib, name)
        if i["tint"] != SKIN and i["fill"] not in ("808080", "54514a")
    ]
    # The Cra F keeps an untinted copy of her iris under the tinted one.
    if any(i["fill"] == "cccccc" and i["tint"] != EYES for i in items):
        items = [
            i
            for i in items
            if i["tint"] == EYES
            or i["fill"] != "cccccc"
            and (i["fill"], i["line"]) != ("", "0000004d")
        ]
    if limit := face.get("hood"):
        # Under the hood: the eyes, and the mouth below its edge.
        items = [
            i
            for i in items
            if i["fill"] in ("ffffff", "000000") or points(i)[:, 1].min() > limit
        ]
    dark = [i for i in items if i["fill"] == "000000"]
    if face.get("patch"):
        # Dark fur around the eyes, wider than their outline.
        for i in (i for i in items if i["fill"].startswith("000000")):
            entries.append(
                (
                    HAIR,
                    sw.shape([(i["d"], "808080", "808080", 62)], fitted(i, lib, view)),
                )
            )
    if face.get("ring"):
        for i in dark:
            entries.append(
                (
                    0,
                    sw.shape(
                        [(i["d"], "000000", "000000", round(10 * face["ring"]))],
                        fitted(i, lib, view),
                    ),
                )
            )
    # The donor's open mouth comes with a longer jaw. Fit its teeth, fill
    # and outline (which share one matrix) to our neutral skull in twips.
    mouth = next((i["m"] for i in items if i["fill"] == "993333"), None)

    def shout(x, y):
        if view == "2":
            return 39 + 12 * x - y, 412 + 6 * y
        if view == "2b":
            return 149 + 12 * x - 4 * y, 423 - 3 * x + 10 * y
        return 208 + 13 * x - 6 * y, 408 - 3 * x + 10 * y

    for i in items:
        fill, channel = i["fill"], 0
        if i["tint"] == EYES:
            if "iris" not in face:
                continue
            # The iris follows the eye colour when the profile does.
            fill = face["iris"]
            if TONES[id].get(EYES) == fill:
                fill, channel = "808080", EYES
        elif fill == "ffffff":
            fill = face.get("white", "ffffff")
        elif fill == "000000":
            fill = face.get("ink", "0b0706")
        place = shout if i["m"] == mouth else fitted(i, lib, view)
        entries.append((channel, sw.shape([(i["d"], fill, i["line"], 1)], place)))
    if id in (51, 52):
        entries.append((0, glasses(view)))
    return entries


def beard(solid):
    """What hangs from the face stays with the head, behind the neck."""
    return solid.p[:, 0].mean() > 12


def hair(id, view, tint, folder, part):
    """Solids of the character, projected once and kept on disk."""
    code = b"".join(
        Path(__file__).with_name(f"{f}.py").read_bytes()
        for f in ("angles", "hair", "volume", "trace", "tint")
    )
    name = f"hair-{id}-{view}{part}-{hashlib.md5(code).hexdigest()[:10]}.pkl"

    def make():
        solids = BUILT[id]()
        if part:
            solids = [s for s in solids if beard(s) == (part == "beard")]
        d = drawing(solids, ANGLES[view], skull=silhouette(id, view))
        return [tuple(p) for p in d.pieces(tint=tint)] if d else []

    return cached(folder, name, make)


def solids(id, view, tint, folder, part="", at=(0, 0)):
    def place(x, y):
        u = MIDDLE[view] - (x - CENTER[0]) / 3.6 * STRETCH.get(view, 1) - at[0]
        return u * 20, (SKULL_Y + (y - CENTER[1]) / 3.6 - at[1]) * 20

    return [
        (channel, sw.shape([(path, color, "", 0)], place))
        for path, color, channel in hair(id, view, tint, folder, part)
    ]


def draw(id, name, tint, cache, folder):
    """Layers of one head symbol, or of the hair seen from behind."""
    if name.startswith("cheveux"):
        view = name.split("_")[1]
        if view not in BACK:
            return []
        return grouped(solids(id, view, tint, folder, "hair", HAIR_AT[view]))
    _, expression, view = name.split("_")
    fixed = FACES[id].get("fixed") or FACES[id].get("round")
    same = "neutre" if fixed or view in BACK else expression

    def once(key, make):
        if key not in cache:
            cache[key] = grouped(make())
        return cache[key]

    base = once(("skull", view), lambda: skull(id, "tete_neutre_" + view, view))
    part = "beard" if view in BACK else ""
    over = once(("hair", view), lambda: solids(id, view, tint, folder, part))
    if view in BACK:
        return [*base, *over]
    if id == 511:
        base = [*chin_guard(view), *base]
    look = once(("eyes", view, same), lambda: eyes(id, name, view))
    return [*base, *over, *look] if FACES[id].get("over") else [*base, *look, *over]


__all__ = ["FACES", "VIEWS", "dim", "draw"]

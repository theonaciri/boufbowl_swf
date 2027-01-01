"""Heads seen from the angles which no reference shows.

Every piece of a head is measured on its profile and placed once on the skull of
`rig.py` by `wigs.py`. This file adds the bare head and the eyes of the original
players, which keep their expressions, and puts each piece in the symbol which
the timelines of the game expect.
"""

from functools import lru_cache
from itertools import pairwise

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from . import rig
from . import shapes as sw
from .legends import topping
from .native import SHAPES, dim, grouped, placed
from .portraits import BEARDS
from .tint import EYES, HAIR, SKIN, TONES, Tint
from .trace import flatten
from .wigs import BUILT

VIEWS = ("2", "2b", "f", "4", "4b", "d")
BACK = ("4", "4b", "d")
# From the head to the hair symbol, which the game draws over the neck.
HAIR_AT = {"4": (-0.06, -0.16), "4b": (0.7, -0.04), "d": (0.16, -0.4)}
# The class sheets draw the heads a little larger than the native ones.
GROW = 1.07
LINE = rig.WIDTH
FACE = 0.07  # A bare chin shows the least angle.

# Donor of the face, then what differs from a plain tinted skin.
FACES = {
    62: {"lib": 12, "ears": True}, 72: {"lib": 12, "white": "f1d29b", "iris": "0a0708"},
    71: {"bald": True, "lib": 11, "white": "efd198", "iris": "102f2f"}, 102: {"lib": 12}, 101: {"lib": 61, "ring": 2.0},
    112: {"lib": 12, "iris": "5e0607"},
    111: {"bald": True, "lib": 11, "iris": "050401", "channel": HAIR, "ink": "6d7208"},
    82: {"bald": True, "lib": 12, "iris": "040302", "base": ("fefefe", "faebc9"), "patch": "584e29"},
    81: {"bald": True, "lib": 11, "iris": "040302", "base": ("fefefe", "faebc9"), "patch": "584e29"},
    31: {"lib": 11, "iris": "030102", "ears": True}, 22: {"lib": 12, "iris": "d48a56"},
    21: {"bald": True, "lib": 11, "iris": "d88649"}, 122: {"lib": 12, "iris": "6497a3", "ears": True},
    121: {"nape": True, "lib": 61, "base": ("f0e2af", "cdbd86"), "white": "020101", "ink": "897a49", "fixed": True, "over": True},
    516: {"nape": True, "lib": 61, "base": ("d9d8d0", "a9a89d"), "white": "060505", "ink": "6f6d63", "fixed": True, "over": True},
    52: {"lib": 12, "iris": "5cc9b4"}, 51: {"lib": 11, "iris": "5edcc9", "ink": "8a7a66", "ears": True},
    132: {"lib": 11, "base": ("e0e2d9", "a9a99d"), "round": True, "ink": "3d3d3c", "over": True, "fixed": True},
    131: {"lib": 11, "base": ("e0e2d9", "a9a99d"), "round": True, "ink": "3d3d3c", "over": True, "fixed": True},
    41: {"bald": True, "lib": 11, "iris": "112829", "ears": True, "ink": "7a4a30"},
    501: {"nape": True, "lib": 61, "ink": "2a1026"}, 505: {"nape": True, "lib": 61}, 506: {"lib": 12, "iris": "5e0607"},
    509: {"bald": True, "lib": 11, "iris": "c9281d", "ears": True}, 511: {"nape": True, "lib": 11, "iris": "cd3120", "ink": "101b22"},
    92: {"lib": 12, "round": True, "ink": "352e21", "hood": 19.6, "pale": True, "over": True},
    91: {"lib": 61, "ink": "0b0906", "hood": 19.6, "pale": True, "over": True, "chin": ("5d5554", "4a4443")},
    # Without a donor, the eyes come from `wigs.py`.
    141: {"nape": True, "channel": EYES, "chin": ("737069", "524c3e"), "fixed": True, "over": True},
    151: {"nape": True, "channel": EYES, "chin": ("737069", "524c3e"), "fixed": True, "over": True},
    142: {"nape": True, "channel": EYES, "chin": ("737069", "524c3e"), "fixed": True, "over": True},
    152: {"nape": True, "channel": EYES, "chin": ("737069", "524c3e"), "fixed": True, "over": True},
    161: {"nape": True, "fixed": True, "over": True}, 162: {"nape": True, "fixed": True, "over": True},
    503: {"lib": 12, "iris": "1f5a50"}, 507: {"lib": 12, "iris": "b4552a"}, 508: {"lib": 12, "iris": "6fa31e"}, 510: {"lib": 12, "iris": "3d2008"},
    512: {"nape": True, "lib": 61}, 513: {"nape": True, "fixed": True, "over": True},
    515: {"nape": True, "channel": HAIR, "fixed": True, "over": True}, 518: {"nape": True, "lib": 11, "iris": "9a78c8"},
    502: {"lib": 12, "iris": "1d7289", "hood": 19.6, "over": True}, 504: {"nape": True, "fixed": True, "over": True},
    514: {"bald": True, "lib": 11, "iris": "e8a21c", "patch": "a39d8a"}, 517: {"bald": True, "lib": 11, "iris": "413526", "channel": HAIR, "ink": "0b0907"},
}  # fmt: skip


def fitted(item, view, tall=1.0, aside=0.0):
    """Native drawing to twips of the generated head."""

    def place(x, y):
        u, v = placed(item, x, y)
        u -= aside
        v = 20.3 + (v - 20.3) * tall if tall != 1 else v
        return grown(u, v, view)

    return place


def grown(u, v, view, at=(0, 0)):
    cx = rig.VIEWS[view][1]
    return (cx + (u - cx) * GROW - at[0]) * 20, (rig.CHIN + (v - rig.CHIN) * GROW - at[1]) * 20  # fmt: skip


def symbol(lib, name):
    heads = SHAPES["heads"][str(lib)]
    items = heads.get(name) or heads["tete_neutre_" + name.rsplit("_", 1)[1]]
    # One symbol of the Cra F has several frames, stored one after the other.
    again = [k for k, i in enumerate(items) if k and (i["d"], i["m"]) == (items[0]["d"], items[0]["m"])]  # fmt: skip
    return items[: again[0]] if len(again) > 2 else items


def points(item):
    q = max(flatten(item["d"]), key=len)
    return np.stack(placed(item, q[:, 0], q[:, 1]), 1)


@lru_cache(None)
def bare(view):
    """Outline and shade of the head which the original players share."""
    items = [i for i in symbol(12, "tete_neutre_" + view) if i["tint"] == SKIN and i["fill"] in ("808080", "54514a")]  # fmt: skip
    wide = [i for i in items if np.ptp(points(i)[:, 0]) > 8]
    whole = unary_union([rig.solid(points(i)) for i in wide]).buffer(0.1).buffer(-0.1)
    # Below the hair line the native outline, above it the solid which turns.
    top = box(-9, -9, 40, 12.5 if view not in ("2b", "4b") else 18.4)
    head = (whole & rig.skull(view, 0.05) & top) | (whole - top)
    shade = [i for i in wide if i["fill"] == "54514a"]
    dark = unary_union([rig.solid(points(i)) for i in shade]) if shade else Polygon()
    return rig.solid(head.buffer(0.3).buffer(-0.3)), dark


# Lower half of the mask of the Zobal, rounder than a face: middle, then half sizes.
MASK = {"2b": (10.8, 15.0, 8.6, 8.6), "f": (11.15, 14.6, 8.5, 8.3)}


# Edge of the shade behind the jaw, where the originals draw nothing: their hair
# hides the back of the skull from this angle.
JAW = [(20.6, 8.2), (18.8, 11.0), (17.3, 13.2, 1), (16.5, 16.5), (15.3, 20.0), (14.2, 22.0), (30, 24, 1), (30, 6, 1)]  # fmt: skip


def eased(head, reach=0.9):
    """Outline without the dents left where two shapes meet."""
    ring = np.array(head.exterior.segmentize(0.1).coords)[:-1]
    n = len(ring)
    away = np.minimum(np.arange(n), n - np.arange(n)) * head.length / n
    w = np.exp(-0.5 * (away / reach) ** 2)
    soft = np.fft.ifft(np.fft.fft(ring, axis=0) * np.fft.fft(w / w.sum())[:, None], axis=0)  # fmt: skip
    return Polygon(soft.real).buffer(0.06)


@lru_cache(None)
def naked(id, view):
    """Outline and shade of a head, with its whole skull when no hair covers it."""
    head, dark = bare(view)
    face = FACES[id]
    if not (face.get("bald") or face.get("nape")):
        return head, dark
    if view in ("2", "2b", "4", "4b"):
        middle = rig.VIEWS[view][1] + (1.5 if view == "2b" else 0)
        part = box(middle, -9, 40, 40) | box(-9, 18 if view == "4b" else 40, 40, 41)
        full = head | rig.skull(view, 0.05) & part
        full = eased(full)
        # The face keeps the outline of the originals.
        face_side = box(-9, 12 if view in ("2", "2b") else 40, middle - 1, 40)
        dark = dark | full - head.buffer(0.2) if view == "2" else dark
        head = full - face_side | head & face_side
    if id in (141, 142, 151, 152) and view in MASK:
        x, y, wide, high = MASK[view]
        a = np.linspace(0, np.pi, 40)
        low = Polygon(np.c_[x + wide * np.cos(a), y + high * np.sin(a)])
        head = eased(head | low)
    if view == "2b":
        dark = rig.solid(rig.spline(JAW, True))
    if face.get("bald") and view in BACK:
        dark = rig.night(view, head, 4.0)
    return rig.solid(head), rig.solid(dark.buffer(0.15).buffer(-0.15) & head)


def skin(id, view):
    """Bare head: skin and its shade."""
    face = FACES[id]
    head, dark = naked(id, view)
    # `chin` gives the greys of a mask, or of a face in the shade of its hood.
    light, shadow = face.get("base") or face.get("chin") or ("808080", "54514a")
    channel = 0 if face.get("base") else face.get("channel", SKIN)
    paths = [(rig.outline(head, FACE), light, "", 0)]
    edge = (rig.stroke(head.boundary, FACE), "", rig.LINE, LINE)
    put = lambda paths: sw.shape(paths, lambda x, y: grown(x, y, view))
    if dark.is_empty:
        paths = [(paths[0][0], light, rig.LINE, LINE)]
    else:
        paths.append((rig.outline(dark & head, FACE), shadow, "", 0))
        paths.append(edge)
    return [(channel, put(paths))]


def eyeballs(items, aside):
    """Outline of both eyes, with their lashes, the far one first."""
    whole = unary_union([
        rig.solid(np.stack(placed(i, q[:, 0], q[:, 1]), 1) - [aside, 0])
        for i in items
        if i["tint"] != SKIN and i["fill"].startswith(("000000", "ffffff"))
        for q in flatten(i["d"])
        if len(q) > 3 and np.ptp(q[:, 1]) > 3
    ])  # fmt: skip
    return sorted(rig.areas(whole.buffer(0.05)), key=lambda k: k.centroid.x)


def eyes(id, name, view):
    face = FACES[id]
    if "lib" not in face:
        return []
    lib = face["lib"]
    if face.get("fixed") or face.get("round"):
        name = "tete_neutre_" + view
    if face.get("round"):
        name = "tete_expression05_" + view
    tall = face.get("tall", 1.0)
    # The Iop M stands one pixel aside from the front.
    aside = 1.15 if lib == 61 and view == "f" else 0.0
    entries = []
    # A few expressions repeat the jaw or an ear without its tint.
    items = [
        i
        for i in symbol(lib, name)
        if i["tint"] != SKIN and i["fill"] not in ("808080", "54514a")
    ]
    # Her neutral face at 2b still has the angry eyes of the Cra M below her own.
    if lib == 12 and view == "2b" and name.split("_")[1] in ("neutre", "expression01"):
        items = items[4:]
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
            if i["fill"] in ("ffffff", "000000")
            or points(i)[:, 1].min() > limit
            or i["tint"] == EYES
            and "iris" in face
        ]
    if id in BEARDS and id != 505:
        # The moustache hides the mouth, as in the profile. The beard of Goultard
        # hangs below it on the illustrations.
        items = [i for i in items if points(i)[:, 1].min() < 20.4]
    if face.get("fixed") and not face.get("round"):
        # A skull has teeth in place of the mouth.
        items = [i for i in items if i["fill"] or points(i)[:, 1].max() < 19]
    dark = [i for i in items if i["fill"] == "000000"]
    # Tears are white too, but small.
    shut = face.get("pale") and not any(
        i["fill"] == "ffffff" and np.ptp(points(i)[:, 1]) > 3 for i in items
    )
    if face.get("patch"):
        # Dark fur around the eyes. It keeps its shape when they close.
        fur = [
            *eyeballs(symbol(lib, "tete_neutre_" + view), aside),
            *eyeballs(items, aside),
        ]
        middle = np.mean([k.centroid.x for k in fur[:2]])
        far, near = (
            unary_union([k for k in fur if (k.centroid.x < middle) == left])
            .buffer(1.35)
            .buffer(-0.3)
            for left in (True, False)
        )
        inside = bare(view)[0].buffer(-0.12)
        around = (far - near.buffer(0.18)) | (near - far.buffer(0.18))
        entries.append((HAIR, sw.shape([(rig.outline(around & inside), "808080", "", 0)], lambda x, y: grown(x, y, view))))  # fmt: skip
    if face.get("ring"):
        for i in dark:
            entries.append(
                (
                    0,
                    sw.shape(
                        [
                            (
                                i["d"],
                                "000000",
                                "000000",
                                round(10 * face["ring"]),
                            )
                        ],
                        fitted(i, view, tall, aside),
                    ),
                )
            )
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
            # Closed eyes would not show on a black hood.
            fill = "f4f1ea" if shut else face.get("ink", "0b0706")
        entries.append(
            (
                channel,
                sw.shape(
                    [(i["d"], fill, i["line"], LINE)],
                    fitted(i, view, tall, aside),
                ),
            )
        )
    if id in (51, 52):
        entries.append((0, glasses(view)))
    return entries


def glasses(view):
    """Round glasses in front of the native eyes. The far one turns away."""
    rims = {
        "f": [(15.1, 17.4, 3.7), (7.2, 17.4, 3.7)],
        "2b": [(12.0, 18.6, 3.6), (5.1, 18.0, 2.9)],
        "2": [(6.9, 18.5, 3.7), (1.5, 17.2, 1.7)],
    }[view]
    (x0, y0, r0), (x1, y1, r1) = rims
    paths = [(f"M{x0 - r0} {y0 - 0.5}Q{(x0 - r0 + x1 + r1) / 2} {min(y0, y1) - 1.6} {x1 + r1} {y1 - 0.5}", "", "67797e", 7)]  # fmt: skip
    for x, y, r in rims:
        paths.append((round_path(x, y, r, 3.8), "e6fbff38", "67797e", 7))
        paths.append((f"M{x - r * 0.62} {y - 1.2}Q{x - r * 0.45} {y - 2.5} {x - r * 0.05} {y - 2.9}", "", "ffffffd8", 8))  # fmt: skip
    return sw.shape(paths, lambda x, y: grown(x, y, view))


def round_path(x, y, rx, ry):
    """Oval in eight curves."""
    a = np.arange(9) * np.pi / 4
    k = 1 / np.cos(np.pi / 8)
    d = f"M{x + rx:.2f} {y:.2f}"
    for b, c in pairwise(a):
        m = (b + c) / 2
        d += f"Q{x + rx * k * np.cos(m):.2f} {y + ry * k * np.sin(m):.2f} {x + rx * np.cos(c):.2f} {y + ry * np.sin(c):.2f}"  # fmt: skip
    return d + "Z"


def pieces(id, view, paths, at=(0, 0)):
    """Paths of the rig in the colour channels of the player.

    A tone is a colour of the reference, or `s` and a grey for the bare skin.
    """
    known = Tint(id)
    face = FACES[id]
    base = face.get("base")

    def tint(tone):
        if tone[0] == "s":
            if base:
                return 0, base[tone[1:] == "54514a"]
            return face.get("channel", SKIN), tone[1:]
        return known(tone)

    out = []
    channel = 0
    for d, fill, line, width in paths:
        if fill:
            channel, fill = tint(fill)
        # Black ink darkens any colour. Another ink keeps its own.
        own = 0 if line and not line.startswith("000000") else channel
        out.append((own, sw.shape([(d, fill, line, width)], lambda x, y: grown(x, y, view, at))))  # fmt: skip
    return out


@lru_cache(None)
def built(id, view):
    return rig.render(BUILT[id](), view, *naked(id, view))


def draw(id, name, cache):
    """Layers of one head symbol, or of the hair seen from behind."""
    if name.startswith("cheveux"):
        view = name.split("_")[1]
        if view not in BACK:
            return []
        return grouped(pieces(id, view, built(id, view)[1], HAIR_AT[view]))
    _, expression, view = name.split("_")
    fixed = FACES[id].get("fixed") or FACES[id].get("round")
    same = "neutre" if fixed or view in BACK else expression

    def once(key, make):
        if key not in cache:
            cache[key] = grouped(make())
        return cache[key]

    behind, front = built(id, view)
    top = grouped(pieces(id, view, topping(id, name)))
    base = once(("skull", view), lambda: [*pieces(id, view, behind), *skin(id, view)])
    if view in BACK:
        return [*top, *base]
    over = once(("hair", view), lambda: pieces(id, view, front))
    look = once(("eyes", view, same), lambda: eyes(id, name, view))
    hair = [*over, *look] if FACES[id].get("over") else [*look, *over]
    return [*base, *hair, *top]


__all__ = ["FACES", "VIEWS", "dim", "draw"]

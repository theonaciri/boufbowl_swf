"""Native limbs of the game, with the details which belong to each class.

All players share the body of the match. Its shirt, shorts and skin keep the
colour channels of the engine, so teams and custom colours work. Gloves, robes,
bandages, tails and wings are drawn or recoloured on those native shapes.
"""

import json
import re
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

from . import rig
from . import shapes as sw
from .tint import EYES, HAIR, SHIRT, SKIN, Tint
from .trace import flatten

SHAPES = json.loads(Path(__file__).with_name("native_shapes.json").read_text())
MALE = SHAPES["male"]
FEMALE = MALE | SHAPES["female"]
# Flash pixels from the anchor of the player to the symbol.
ORIGIN = {
    "torse_3": (-5.9, -48.6),
    "brasG_3": (0.35, -42.25),
    "avantBrasG_3": (1.25, -34.75),
}
CUFF = 5.4  # Height of the cuff of the Roublard, below his elbow.
GOLD = {"cccccc": "e0a40c", "ece0c8": "ffd21c"}


def dim(color, factor):
    return "".join(
        f"{min(255, round(int(color[i : i + 2], 16) * factor)):02x}" for i in (0, 2, 4)
    )


def cloth(light, dark=None):
    """Replace the tinted greys of a limb by a light and a dark colour."""
    dark = dark or dim(light, 0.66)
    return {g: light for g in ("b7b7b7", "aaaaaa", "808080")} | {
        g: dark for g in ("636363", "54514a", "525252", "363636")
    }


def placed(item, x, y):
    a, b, c, d, e, f = item["m"]
    return a * x + c * y + e, b * x + d * y + f


def outline(item):
    """Main contour of an item, in the pixels of its symbol."""
    q = max(flatten(item["d"]), key=len)
    return np.stack(placed(item, q[:, 0], q[:, 1]), 1)


def below(d, limit):
    """Keep the part of a closed outline above a height, in Flash pixels."""
    points = max(flatten(d), key=len)
    out = []
    for a, b in zip(points, np.roll(points, -1, 0)):
        if a[1] <= limit:
            out.append(a)
        if (a[1] <= limit) != (b[1] <= limit):
            out.append(a + (b - a) * (limit - a[1]) / (b[1] - a[1]))
    return "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in out) + "Z"


def grouped(entries):
    """Join neighbours of one channel. An entry is a channel and its layers."""
    out = []
    for channel, ids in entries:
        if out and out[-1][0] == channel:
            out[-1][1].extend(ids)
        else:
            out.append((channel, list(ids)))
    layers = []
    for channel, ids in out:
        layers += [("tint", channel, tuple(ids))] if channel else ids
    return layers


def part(items, colors=None, extra=(), hem=None, seams=True, tints=None, under=()):
    """Encode one symbol. Recoloured fills are fixed, the others stay tinted.

    `tints` limits the new colours to some channels of the original. `extra` is
    drawn over the limb, `under` below it.
    """
    entries = []
    for item in items:
        if not seams and item["line"]:
            continue
        mine = not tints or item["tint"] in tints
        new = (colors or {}).get(item["fill"]) if mine else None
        channel = 0 if new or (mine and colors and item["line"]) else item["tint"]
        paths = [
            (item["d"], new or item["fill"], item["line"], max(1, round(item["width"])))
        ]
        if hem and item["fill"] in ("525252", "363636"):
            heights = [y for loop in flatten(item["d"]) for _, y in loop]
            limit = min(heights) + 0.49 * (max(heights) - min(heights))
            entries.append(
                (channel, sw.shape(paths, lambda x, y, i=item: scaled(i, x, y)))
            )
            paths = [(below(item["d"], limit), hem[0], "", 0)]
            channel = hem[1]
        entries.append((channel, sw.shape(paths, lambda x, y, i=item: scaled(i, x, y))))
    flat = lambda x, y: (x * 20, y * 20)
    if extra:
        entries.append((0, sw.shape(list(extra), flat)))
    if under:
        entries.insert(0, (0, sw.shape(list(under), flat)))
    return grouped(entries)


def scaled(item, x, y):
    u, v = placed(item, x, y)
    return u * 20, v * 20


def greys(items, tint):
    return {i["fill"] for i in items if i["tint"] == tint and i["fill"]}


# Limbs of each costume, in every angle of the body.
ARMS = ("bras", "avantBras", "main")
ARMED = (502, 503, 507, 508, 512, 513, 514, 515)
WINGS = {31: "23211d", 512: "262222", 518: "fe9ece"}
SKINNED = ("torse", "ventre", "epaule", "bras", "avantBras", "main", "cou_", "jambe")
WORN = {
    501: ("torse", "ventre", "epaule", "bras", "avantBras", "main", "jambe"),
    505: ("torse", "ventre", "epaule", "bras"),
    509: ("boucleCeinture",),
    516: (*SKINNED, "bassin", "chaussette"),
    101: ("main", "avantBras"),
    102: ("main", "avantBras"),
    91: ("avantBras", "main"),
    502: ("bras", "avantBras", "main", "jambe", "chaussette"),
    503: ("bras", "avantBras", "main", "jambe", "chaussette"),
    507: ("bras", "avantBras", "main"),
    508: ("bras", "avantBras", "jambe", "chaussette"),
    510: ("jambe",),
    512: ("bras", "avantBras", "aile_"),
    513: ("bras", "avantBras", "chaussette"),
    515: ("torse", "epaule", "bras", "avantBras", "main", "cou_", "jambe", "chaussette"),
    518: ("torse", "aile_"),
    504: ("avantBras", "ceinture", "chaussette"),
    514: ("bras", "avantBras", "main", "ceinture"),
    517: ("torse", "ventre", "epaule", "bras", "jambe", "chaussette"),
    81: SKINNED,
    82: SKINNED,
    121: ("avantBrasG_3", "brasG_3"),
    131: ("bras", "avantBras"),
    132: ("bras", "avantBras"),
    21: ("bassin_",),
    22: ("bassin_",),
    71: ("bassin_",),
    72: ("bassin_",),
    31: ("aile_",),
}  # fmt: skip


def library(id):
    female = id in (502, 503, 506, 507, 508, 510) or (id < 500 and id % 10 == 2)
    return FEMALE if female else MALE


def dressed(id, name, items):
    if not name.startswith(WORN.get(id, ("-",))):
        return False
    # Only the near arm shows the shadow of a sleeve.
    if id in (501, 505) and name.startswith("bras"):
        return len(greys(items, SKIN)) == 2
    if id in (81, 82, 91, 131, 132) or id in ARMED and name.startswith(ARMS):
        return bool(greys(items, SKIN))
    return True


def names(id):
    if id == 31:
        return tuple(SHAPES["wings"])
    wings = tuple(SHAPES["wings"]) if id in WINGS else ()
    return (*wings, *(n for n, items in library(id).items() if dressed(id, n, items)))


def costume(id, name):
    """Layers of one limb of a class or of a legend."""
    if name.startswith("aile_"):
        return wing(id, name)
    items = library(id)[name]
    if id == 509:
        return part(items, GOLD)
    if id == 516:
        return robe(name, items)
    if id in (81, 82):
        return part(items, cloth("413a1f", "2a2614"), tints=(SKIN,))
    if id == 91:
        return gauntlet(name, items)
    if id in OUTFITS:
        return OUTFITS[id](name, items)
    if id in (101, 102, 501) and name.startswith("avantBras"):
        return part(items, extra=flames(id, name, items))
    if id in (101, 102):
        return part(items, cloth("3c3122", "2a2217"), tints=(SKIN,))
    if id == 121:
        return part(items, extra=stitches(name, "f5edbd"))
    if id in (131, 132):
        return part(items, extra=wraps(items))
    if name.startswith("bassin_"):
        view = name.split("_")[1]
        where = "extra" if view in ("4", "d") else "under"
        return part(items, **{where: tail(id, view, corner(items))})
    skin = {501: ("808080", "54514a"), 505: ("808080", "54514a")}[id]
    if name.startswith("epaule"):
        # Bare skin has no sleeve. Only the line of the back remains.
        back = [("M4.3 0.1L5.8 3.9", "", "00000073", 1)] if name == "epauleG_3" else []
        return bare(items, skin, back, seams=False)
    if name.startswith("bras"):
        return bare(items, (skin[0], skin[0]))
    if name.startswith("main"):
        # Gloves in every pose, shaded like the native skin.
        glove = "3a2b1f"
        return part(
            items, {g: dim(glove, int(g[:2], 16) / 128) for g in greys(items, SKIN)}
        )
    if name.startswith("jambe"):
        far = "D" in name
        return bare(
            items,
            (skin[1],) * 2 if far else (skin[0],) * 2,
            hem=("363636" if far else "525252", 5),
        )
    return bare(items, skin, heart(name) if id == 501 else ())


def dyed(items, channel, swap=None):
    """Items which take a colour of the player in place of their own."""
    if swap is None:
        return [{**i, "tint": channel if i["tint"] == SKIN else i["tint"]} for i in items]  # fmt: skip
    return [{**i, "fill": swap[i["fill"]], "tint": channel} if i["fill"] in swap else i for i in items]  # fmt: skip


BOOTS = {"a88c66": "808080", "6e5b43": "54514a", "5e4d39": "484540"}


def sleeve(items, channel, share=0.34):
    """Upper arm covered from a share of its height, in a colour of the player."""
    out = []
    for i in items:
        out.append(i)
        if i["tint"] == SKIN and i["fill"] == max(greys(items, SKIN)):
            out.append({**i, "d": lower(i["d"], share), "tint": channel})
    return out


def pita(name, items):
    """Gloves up to the arm and boots in the colour of the hood, black garters."""
    if name.startswith("chaussette"):
        return part(dyed(items, EYES, BOOTS))
    if name.startswith("jambe"):
        # The garter covers the lower half of the bare thigh.
        out = []
        for i in items:
            out.append(i)
            if i["tint"] == SKIN and i["fill"]:
                out.append({**i, "d": lower(i["d"], 0.56), "fill": "000000", "tint": 0})
        return part(out)
    if name.startswith("bras"):
        return part(sleeve(items, EYES))
    return part(dyed(items, EYES))


def miranda(name, items):
    """Long gloves of the team."""
    if name.startswith("bras"):
        return part(sleeve(items, SHIRT))
    return part(dyed(items, SHIRT))


def evangelyne(name, items):
    """Sleeves of the team below a brown cuff, and brown boots up to the thigh."""
    brown = {"808080": "734a10", "54514a": "4e3009"}
    if name.startswith("chaussette"):
        return part(dyed(items, 0, {"a88c66": "734a10", "6e5b43": "52340e", "5e4d39": "452b0a"}))  # fmt: skip
    if name.startswith("jambe"):
        out = []
        for i in items:
            out.append(i)
            if i["tint"] == SKIN and i["fill"]:
                out.append({**i, "d": lower(i["d"], 0.5), "fill": brown[i["fill"]], "tint": 0})  # fmt: skip
        return part(out)
    if name.startswith("bras"):
        cuff = [{**i, "fill": "5a3a12", "tint": 0} if k and i["tint"] == SHIRT else i for k, i in enumerate(sleeve(items, SHIRT, 0.3))]  # fmt: skip
        light = max(greys(items, SKIN))
        for i in items:
            if i["tint"] == SKIN and i["fill"] == light:
                cuff.append({**i, "d": lower(i["d"], 0.52), "tint": SHIRT})
        return part(cuff)
    return part(dyed(items, SHIRT))


def chauchane(name, items):
    """Black frill below the short."""
    out = []
    for i in items:
        out.append(i)
        if i["tint"] and i["tint"] != SKIN and i["fill"]:
            out.append({**i, "d": lower(i["d"], 0.74), "fill": "0b0a0a", "tint": 0})
    return part(out)


def spots(items):
    """Darker spots on a bare arm."""
    out = []
    for item in items:
        if item["tint"] != SKIN or not item["fill"]:
            continue
        x0, y0, x1, y1 = (*outline(item).min(0), *outline(item).max(0))
        arm = rig.solid(Polygon(outline(item))).buffer(-0.25)
        for u, v, r in ((0.36, 0.3, 1.0), (0.66, 0.62, 0.8)):
            spot = Polygon(rig.spline([(x0 + u * (x1 - x0) + r * np.cos(t), y0 + v * (y1 - y0) + 1.25 * r * np.sin(t)) for t in np.arange(8) * np.pi / 4], True)) & arm  # fmt: skip
            if spot.area > 0.6:
                out.append((rig.outline(rig.solid(spot), 0.06), dim(item["fill"], 0.77)))  # fmt: skip
    return out


def brumen(name, items):
    layers = part(items)
    flat = lambda x, y: (x * 20, y * 20)
    ink = [(SKIN, sw.shape([(d, tone, "", 0)], flat)) for d, tone in spots(items)]
    return [*layers, *grouped(ink)]


def harebourg(name, items):
    """Bandaged arms, and boots of the colour of the hat."""
    if name.startswith("chaussette"):
        return part(dyed(items, HAIR, BOOTS))
    return part(items, extra=wraps(items))


# Light on the chest of Ironman: its place and its width on each torso.
REACTOR = {"torse_f": (5.9, 6.4, 1.9), "torse_2b": (4.6, 6.4, 1.8), "torse_2": (3.2, 6.5, 1.6), "torse_3": (0.9, 6.6, 0.8), "torse02_3": (0.9, 6.6, 0.8)}  # fmt: skip


def pauldron(items):
    """Round shoulder of an armour, larger than the sleeve which it covers."""
    flat = lambda x, y: (x * 20, y * 20)
    sleeves = [rig.solid(Polygon(outline(i))) for i in items if i["tint"] and i["fill"]]
    out = []
    for arm in sleeves:
        x, y = arm.centroid.coords[0]
        wide = arm.convex_hull.buffer(0.95)
        light = Polygon(rig.spline([(x - 0.4 + 1.5 * np.cos(t), y - 1.0 + 1.3 * np.sin(t)) for t in np.arange(8) * np.pi / 4], True)) & wide  # fmt: skip
        d = rig.outline(wide, 0.08)
        out.append((HAIR, sw.shape([(d, "7a7a7a", "", 0)], flat)))
        out.append((HAIR, sw.shape([(rig.outline(rig.solid(light), 0.06), "a0a0a0", "", 0)], flat)))  # fmt: skip
        out.append((0, sw.shape([(d, "", "00000073", 1)], flat)))
    return grouped(out)


def ironman(name, items):
    """Red armour on the chest and the shoulders, bandages of the team on the arms."""
    if name.startswith("chaussette"):
        return part(dyed(items, HAIR, BOOTS))
    if name.startswith("cou_"):
        return part(items)
    if name.startswith("jambe"):
        # Knee plate, above the boot.
        out = []
        for i in items:
            out.append(i)
            if i["tint"] and i["fill"]:
                out.append({**i, "d": lower(i["d"], 0.7), "fill": "808080" if i["fill"] == "525252" else "54514a", "tint": HAIR})  # fmt: skip
        return part(out)
    if name.startswith(ARMS):
        lines = () if name.startswith("main") else wraps(items, "132b4a90")
        return part(dyed(items, SHIRT), extra=lines)
    if name.startswith("epaule"):
        return pauldron(items)
    # The chest, down to the lower edge of the armour.
    swap = {"b7b7b7": "8c8c8c", "aaaaaa": "8c8c8c", "636363": "5f5f5f"}
    out = [{**i, "fill": swap.get(i["fill"], i["fill"]), "tint": HAIR} if i["tint"] else i for i in items]  # fmt: skip
    layers = part(out)
    if name in REACTOR:
        x, y, r = REACTOR[name]
        flat = lambda u, v: (u * 20, v * 20)
        light = Polygon(rig.spline([(x + r * np.cos(t), y + 2.0 * np.sin(t)) for t in np.arange(8) * np.pi / 4], True))  # fmt: skip
        layers += grouped([
            (0, sw.shape([(rig.outline(light.buffer(0.45), 0.05), "240404", "", 0)], flat)),
            (EYES, sw.shape([(rig.outline(light, 0.05), "808080", "", 0)], flat)),
        ])  # fmt: skip
    return layers


# Necklace of Skunk: the way of its beads, then the heart, on each torso.
NECKLACE = {
    "torse_f": [(5.9, 1.2), (5.9, 3.0), (5.9, 4.8), (5.9, 6.6)], "torse_2b": [(4.9, 1.2), (4.7, 3.0), (4.6, 4.8), (4.6, 6.6)],
    "torse_2": [(3.6, 1.2), (3.2, 3.0), (3.0, 4.8), (3.0, 6.6)], "torse_3": [(2.4, 1.4), (1.7, 3.1), (1.2, 4.8), (1.0, 6.6)],
    "torse02_3": [(2.4, 1.4), (1.7, 3.1), (1.2, 4.8), (1.0, 6.6)],
}  # fmt: skip


def skunk(name, items):
    """Black beads and a pink heart on the chest."""
    if name not in NECKLACE:
        return part(items)
    way = NECKLACE[name]
    line = "M" + "L".join(f"{x} {y}" for x, y in way)
    x, y = way[-1]
    thin = 0.62 if name.endswith("_3") else 1.0
    heart = f"M{x} {y + 0.6}Q{x - 1.1 * thin:.2f} {y - 0.9} {x - 2.1 * thin:.2f} {y + 0.5}Q{x - 2.4 * thin:.2f} {y + 2.4} {x} {y + 4.4}Q{x + 2.4 * thin:.2f} {y + 2.4} {x + 2.1 * thin:.2f} {y + 0.5}Q{x + 1.1 * thin:.2f} {y - 0.9} {x} {y + 0.6}Z"  # fmt: skip
    beads = [(sw.ellipse(u, v, 0.78, 0.78), "0b0a0a", "", 0) for u, v in way[:-1]]
    return part(items, extra=[(line, "", "0b0a0aff", 8), *beads, (heart, "fe9ece", "a83a62ff", 5)])  # fmt: skip


def masked(name, items):
    """Bracelet, belt and boots of one colour."""
    if name.startswith("chaussette"):
        return part(dyed(items, EYES, BOOTS))
    if name.startswith("ceinture"):
        return part(dyed(items, EYES, {"000000": "808080"}))
    return part(dyed(items, EYES, {"ffffff": "808080"}))


def pan_diego(name, items):
    """Arms of the colour of his ears, and a gourd on the hip."""
    if not name.startswith("ceinture"):
        return part(dyed(items, HAIR))
    view = name.split("_")[1]
    x, y = GOURD[view]
    left, top = corner(items)
    drops = [Polygon(rig.spline([(left + x + r * np.cos(t), top + dy + y + r * np.sin(t)) for t in np.arange(8) * np.pi / 4], True)) for dy, r in ((0, 1.7), (3.0, 2.3))]  # fmt: skip
    entries = [(i["tint"], sw.shape([(i["d"], i["fill"], i["line"], max(1, round(i["width"])))], lambda u, v, i=i: scaled(i, u, v))) for i in items]  # fmt: skip
    flat = lambda u, v: (u * 20, v * 20)
    for drop in drops:
        entries.append((EYES, sw.shape([(rig.outline(drop, 0.05), "808080", "", 0)], flat)))  # fmt: skip
        entries.append((0, sw.shape([(rig.outline(drop, 0.05), "", "00000073", 1)], flat)))  # fmt: skip
    return grouped(entries)


# Gourd of Pan Diego on the belt, from its corner.
GOURD = {"3": (6.6, 3.0), "2": (8.4, 3.2), "2b": (9.6, 3.0), "f": (9.4, 2.6), "4": (7.4, 3.0), "d": (1.6, 2.8)}  # fmt: skip


def armand(name, items):
    """Bare chest above a cloth of the team, bare legs, then boots of leaves."""
    if name.startswith("chaussette"):
        return part(dyed(items, HAIR, BOOTS))
    if name.startswith("epaule"):
        back = [("M4.3 0.1L5.8 3.9", "", "00000073", 1)] if name == "epauleG_3" else []
        return bare(items, ("808080", "54514a"), back, seams=False)
    if name.startswith("bras"):
        return part(items) if len(greys(items, SKIN)) < 2 else bare(items, ("808080", "808080"))  # fmt: skip
    if name.startswith("jambe"):
        far = "D" in name
        tone = "54514a" if far else "808080"
        return bare(items, (tone, tone), hem=("363636" if far else "525252", 5))
    # Only the waist keeps a band of the shirt, above the belt.
    out = []
    low = max(outline(i)[:, 1].max() for i in items if i["fill"])
    for i in items:
        swap = cloth("808080", "54514a")
        out.append({**i, "fill": swap.get(i["fill"], i["fill"]), "tint": SKIN} if i["tint"] else i)  # fmt: skip
        if i["tint"] and i["fill"] and name.startswith("ventre"):
            band = lower(i["d"], None, (low - 4.4 - i["m"][5]) / i["m"][3])
            if band:
                out.append({**i, "d": band, "fill": "b7b7b7", "line": ""})
    return part(out)


OUTFITS = {
    502: pita, 503: pita, 504: masked, 507: miranda, 508: evangelyne, 510: chauchane, 512: brumen,
    513: harebourg, 514: pan_diego, 515: ironman, 517: armand, 518: skunk,
}  # fmt: skip


def lower(d, share, limit=None):
    """Part of a closed outline below a share of its height, or a height."""
    points = max(flatten(d), key=len)
    if limit is None:
        limit = points[:, 1].min() + share * np.ptp(points[:, 1])
    turned = points * [1, -1]
    if turned[:, 1].min() > -limit:
        return ""
    path = "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in turned) + "Z"
    low = below(path, -limit)
    return re.sub(r"(-?[\d.]+) (-?[\d.]+)", lambda m: f"{m[1]} {-float(m[2]):.3f}", low)  # fmt: skip


def gauntlet(name, items):
    """Glove of the Roublard, from the elbow: the cloth of his hood, then a cuff."""
    cloth_, cuff = [{**i, "tint": HAIR if i["tint"] == SKIN else i["tint"]} for i in items], []  # fmt: skip
    if not name.startswith("avantBras"):
        return part(cloth_)
    for k, i in enumerate(items):
        if i["tint"] == SKIN and i["fill"]:
            # His own skin through a thin cloth, over the top of the forearm.
            tone = "40444a" if i["fill"] == "808080" else "2a2d31"
            top = min(y for loop in flatten(i["d"]) for _, y in loop)
            limit = top + CUFF / abs(i["m"][3])
            cuff.append((k, {**i, "d": below(i["d"], limit), "fill": tone, "line": ""}))
    for k, i in reversed(cuff):
        cloth_.insert(k + 1, i)
    return part(cloth_)


def bare(items, skin, extra=(), **options):
    """Turn cloth into skin, still tinted with the colour of the player."""
    light, dark = skin
    swap = cloth(light, dark)
    moved = [
        {**i, "fill": swap.get(i["fill"], i["fill"]), "tint": SKIN} if i["tint"] else i
        for i in items
    ]
    hem = options.pop("hem", None)
    if not hem:
        return part(moved, None, extra, **options)
    entries = []
    for i in moved:
        entries.append(
            (
                i["tint"],
                sw.shape(
                    [(i["d"], i["fill"], i["line"], 1)],
                    lambda x, y, i=i: scaled(i, x, y),
                ),
            )
        )
        if i["fill"] and i["tint"]:
            heights = [y for loop in flatten(i["d"]) for _, y in loop]
            limit = min(heights) + 0.49 * (max(heights) - min(heights))
            entries.append(
                (
                    hem[1],
                    sw.shape(
                        [(below(i["d"], limit), hem[0], "", 0)],
                        lambda x, y, i=i: scaled(i, x, y),
                    ),
                )
            )
    return grouped(entries)


def stitches(name, color):
    ox, oy = ORIGIN[name]
    out = []
    for x in (3.9, 6.1):
        corners = ((x, -33.4), (x + 0.95, -33.6), (x + 1.1, -29.4), (x + 0.1, -29.3))
        path = "M" + "L".join(f"{u - ox} {v - oy}" for u, v in corners) + "Z"
        if name == "brasG_3":
            path = below(path, 10.7)
        out.append((path, color, "", 0))
    return out


# Broken heart of Kriss, on the left of the chest: its place on each torso, its width
# where the chest turns away, and its lean. A bolt of bare skin splits it from the top.
HEARTS = {
    "torse_f": (8.4, 5.0, 1.0, 10), "torse_2b": (7.3, 5.3, 1.0, 10), "torse_2": (5.7, 5.6, 0.95, 12),
    "torse_3": (3.2, 5.6, 0.8, 14), "torse02_3": (3.2, 5.6, 0.8, 14),
}  # fmt: skip
HEART = (
    "M-0.05 -1.0Q-0.5 -1.75 -1.15 -1.7Q-2.0 -1.6 -1.95 -0.5Q-1.8 0.75 0 2.1Q1.8 0.75 1.95 -0.5"
    "Q2.0 -1.6 1.15 -1.7Q0.6 -1.75 0.3 -1.15L-0.1 -0.2L0.5 -0.1L-0.15 1.15L0.05 0.25L-0.55 0.15Z"
)  # fmt: skip


def heart(name):
    """Tattoo on the chest, seen from the front only."""
    if name not in HEARTS:
        return []
    x, y, wide, lean = HEARTS[name]
    c, s = np.cos(np.radians(lean)), np.sin(np.radians(lean))

    def put(m):
        u, v = float(m[1]) * wide, float(m[2])
        return f"{x + u * c - v * s:.2f} {y + u * s + v * c:.2f}"

    return [(re.sub(r"(-?[\d.]+) (-?[\d.]+)", put, HEART), "1c211b", "", 0)]


def flames(id, name, items):
    """Tattoo of a forearm: it burns from the wrist towards the elbow.

    On the Sacrieurs, it takes the whole forearm but a cut on the outer side. On
    Kriss, only the flames reach above the wrist.
    """
    skin = next(i for i in items if i["tint"] == SKIN and i["fill"])
    arm = rig.solid(Polygon(outline(skin)))
    near = arm.bounds[3] < 9  # The bands of the near glove hide its wrist.
    kriss = id == 501
    tone = "3a2b1f" if kriss else "3c3122"
    if skin["fill"] == "54514a":
        tone = dim(tone, 0.66)
    foot = {(True, True): 5.0, (True, False): 7.6, (False, True): 2.8, (False, False): 3.4}[kriss, near]  # fmt: skip
    # Three tips, given across the arm, then from the foot of the flames.
    edge = [(0, 0.2), (0.22, -2.0), (0.4, 0.5), (0.62, -1.4), (0.76, 0.6), (1, -1.6)]
    left, _, right, low = arm.bounds
    across = lambda q: [(left + u * (right - left), foot + v) for u, v in q]
    ink = arm & Polygon([*across(edge), (right + 1, low + 1), (left - 1, low + 1)])
    if not kriss:
        cut = [(1.1, 2.2), (0.5, 3.0 if near else 3.6), (1.1, 3.8 if near else 5.4)]
        if name[-1] in "4d":
            cut = [(1 - u, v) for u, v in cut]
        ink -= Polygon(across(cut))
    return [(rig.outline(ink, 0.08), tone, "", 0)]


def wraps(items, ink="8a877cb0"):
    """Edges of the bandages, across the limb."""
    skin = [i for i in items if i["tint"] == SKIN and i["fill"]]
    out = []
    for item in skin:
        p = outline(item)
        mid = p.mean(0)
        axis = np.linalg.svd(p - mid)[2][0]
        side = np.array([-axis[1], axis[0]])
        t, s = (p - mid) @ axis, (p - mid) @ side
        if t.max() - t.min() < 3:
            continue
        for k in (0.22, 0.44, 0.66, 0.86):
            at = t.min() + k * (t.max() - t.min())
            near = np.abs(t - at) < 0.09 * (t.max() - t.min())
            if near.sum() < 2:
                continue
            a, b = (
                mid + axis * at + side * v
                for v in (s[near].min() + 0.15, s[near].max() - 0.15)
            )
            c = (a + b) / 2 + axis * 0.7
            out.append(
                (
                    f"M{a[0]:.2f} {a[1]:.2f}Q{c[0]:.2f} {c[1]:.2f} {b[0]:.2f} {b[1]:.2f}",
                    "",
                    ink,
                    3,
                )
            )
    return out


# Middle line of a tail, from the corner of the hips to its tip. The
# game draws them below the near thigh, and the belt over the legs: the tail
# grows from below the hips from the front, and lies on them from behind. A few
# poses draw both legs below the hips: seen from the front, the tail rises.
TAILS = {
    "3": [(6.6, 4.4), (9.6, 9.6), (14.0, 14.4), (18.6, 12.4)],
    "2": [(7.2, 4.0), (10.2, 9.2), (14.0, 13.8), (17.6, 11.0)],
    "2b": [(7.0, 3.0), (12.0, 4.4), (16.4, 3.2), (16.2, -2.4)],
    "f": [(7.0, 2.8), (12.0, 4.2), (15.8, 3.0), (15.2, -2.4)],
    "4": [(7.6, 2.4), (10.6, 8.2), (14.4, 13.2), (18.4, 10.4)],
    "d": [(5.4, 2.0), (6.6, 9.0), (10.2, 13.4), (13.6, 9.4)],
}


def corner(items):
    """Upper left corner of a symbol: the drawings of the game do not start at 0."""
    return np.min([outline(i).min(0) for i in items if i["fill"]], axis=0)


def tail(id, view, at=(0, 0)):
    """Rounded tail of an Ecaflip, or tail of an Osamodas with its arrow."""
    cat = id in (21, 22)
    fill, line = ("4f3221", "23150c") if cat else ("2b4552", "14242c")
    a, b, c, d = np.array(TAILS[view], float) + at
    t = np.linspace(0, 1, 13)[:, None]
    middle = (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t**3 * d  # fmt: skip
    way = np.gradient(middle, axis=0)
    way /= np.hypot(*way.T)[:, None]
    side = np.stack([-way[:, 1], way[:, 0]], 1)
    half = np.interp(t[:, 0], [0, 0.6, 1], [1.35, 1.15, 0.95] if cat else [1.0, 0.7, 0.55])  # fmt: skip
    left, right = middle + side * half[:, None], middle - side * half[:, None]
    end, ahead, out = middle[-1], way[-1], side[-1]
    if cat:
        tip = [end + 0.8 * half[-1] * out + 0.7 * ahead, end + 1.1 * ahead, end - 0.8 * half[-1] * out + 0.7 * ahead]  # fmt: skip
    else:
        tip = [end + 2.1 * out - 0.9 * ahead, end + 3.8 * ahead, end - 2.1 * out - 0.9 * ahead]  # fmt: skip
    ends = [*left[::3], *tip, *right[::-3]]
    sharp = lambda k: not cat and 4 < k < 4 + len(tip) + 2
    q = rig.spline([(*p, sharp(k)) for k, p in enumerate(ends)], True)
    return [(rig.fit(q, True, 0.05), fill, line, 5)]


def wing(id, name):
    """Wing of an Eniripsa: black, black and tinted for Brumen, or pink for Skunk."""
    channel, fill = Tint(id)(WINGS[id]) if id == 512 else (0, WINGS[id])
    ink = "a83a62ff" if id == 518 else "0a0908ff"
    items = [
        {**i, "line": ink if i["line"] else "", "fill": fill if i["fill"] else ""}
        | ({"tint": channel} if i["fill"] else {})
        for i in SHAPES["wings"][name]
    ]
    return part(items)


def robe(name, items):
    """Red robe of Jack Chaferton, with a white collar and stitched sleeves."""
    red = cloth("870c09", "560605")
    if name.startswith("cou_"):
        return part(items, cloth("f1f1ee", "f1f1ee"))
    if name == "torse_3":
        collar = "M9.4 0.5L0.3 6.8L0 5.5Q1.3 2.2 4.1 0.6Q6.9 -0.8 8.6 0.9Z"
        return part(items, red, [(collar, "f1f1ee", "00000073", 1)])
    if name in ("brasG_3", "avantBrasG_3"):
        return part(items, red, stitches(name, "f3ecea"))
    if name.startswith("chaussette"):
        boots = {"a88c66": "840a07", "6e5b43": "640705", "5e4d39": "500504"}
        return part(items, boots | {"b7b7b7": "d01c20", "aaaaaa": "d01c20"})
    if name.startswith(("bassin", "jambe")):
        return part(items, {"525252": "560605", "363636": "3a0403", "8a6a4a": "560605"})
    return part(items, red)

"""Contact sheets to judge a generated player while drawing it.

Nothing is written in the libraries: the heads come straight from `wigs.py` and
`angles.py`. The method and the order of these commands are in METHODE.md.
"""

import argparse
import json
import pickle
import re
import subprocess
import zlib
from functools import partial
from multiprocessing import Pool
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import resvg_py

from . import angles, cast, faces, native, originals, rig, wigs
from . import shapes as sw
from .face_svg import paint, read
from .measured import player
from .swf import tags
from .tint import Tint

OUT = cast.ROOT / ".local/cast/look"
SITE = cast.ROOT / "assets/site/restoration"
BONES = cast.ROOT / "assets/sprites/bones"
TIMELINES = cast.ROOT / ".local/cast/timelines.pkl"
CLASSES = ("cra", "ecaflip", "eniripsa", "enutrof", "feca", "iop", "osamodas", "pandawa", "roublard", "sacrieur", "sadida", "sram", "xelor", "zobal")  # fmt: skip
VIEWS = tuple(faces.VIEWS)
PAPER = "#dce3e5"
SHIRT, SHORTS = "2b6fd0", "2b56a8"
# Animation and frame: the three directions of a match, throws, then stances.
POSES = (("AnimStatique_3", 0), ("AnimStatique_2", 0), ("AnimStatique_4", 0), ("AnimStatiqueFeuV2_2", 5), ("AnimStatiqueFeuV2_4", 5), ("AnimLancerGauche_3", 8), ("AnimLancerGauche_0", 8))  # fmt: skip


# ---------------------------------------------------------------- pictures


def canvas(box, scale, paper=PAPER):
    """Empty drawing. The box is left, top, width and height in game pixels."""
    x, y, w, h = box
    svg = ET.Element("{http://www.w3.org/2000/svg}svg", {
        "width": str(round(w * scale)), "height": str(round(h * scale)),
        "viewBox": f"{x * 20} {y * 20} {w * 20} {h * 20}",
        "fill-rule": "evenodd", "stroke-linecap": "round", "stroke-linejoin": "round",
    })  # fmt: skip
    ET.SubElement(svg, "{http://www.w3.org/2000/svg}rect", {"x": str(x * 20), "y": str(y * 20), "width": str(w * 20), "height": str(h * 20), "fill": paper})  # fmt: skip
    return svg


def add(svg, items, palette, matrix=(1, 0, 0, 1, 0, 0)):
    """One symbol of the game, in twips, with the colours of a player."""
    a, b, c, d, x, y = matrix
    g = ET.SubElement(svg, "{http://www.w3.org/2000/svg}g", {"transform": f"matrix({a} {b} {c} {d} {x * 20} {y * 20})"})  # fmt: skip
    for item in items or ():
        fixed = isinstance(item, sw.Layer)
        channel, layers = (0, [item]) if fixed else (item[1], item[2])
        for layer in layers:
            paint(g, layer, palette[channel] if channel else None, "p")


def shot(svg, label=""):
    data = resvg_py.svg_to_bytes(svg_string=ET.tostring(svg, encoding="unicode"))
    image = cv2.imdecode(np.frombuffer(bytes(data), np.uint8), cv2.IMREAD_COLOR)
    cv2.putText(image, label, (6, 18), 0, 0.5, (90, 40, 20), 1, cv2.LINE_AA)
    return image


def colours(id):
    """Colours of the channels: none, hair, eyes, skin, shirt and shorts."""
    names = {"hair": "808080", "eyes": "808080", "skin": "808080"} | Tint(id).palette()
    return [None, *(bytes.fromhex(c) for c in (names["hair"], names["eyes"], names["skin"], SHIRT, SHORTS))]  # fmt: skip


def head(id, parts, view, label="", expression="neutre", scale=9, box=(-12, -21, 45, 46)):  # fmt: skip
    svg = canvas(box, scale)
    for name, dx, dy in faces.symbols(view, expression):
        add(svg, parts.get(name), colours(id), (1, 0, 0, 1, dx / 20, dy / 20))
    return shot(svg, label)


def measured(id):
    """Neutral profile, drawn from the reference."""
    return player(id).draw("tete_neutre_3", {}, Tint(id))


def turned(id):
    """Neutral head in the six other angles, from the current code."""
    cache, parts = {}, {}
    for view in angles.VIEWS:
        for name, _, _ in faces.symbols(view, "neutre"):
            parts[name] = angles.draw(id, name, cache)
    return parts


def computed(id):
    """The pieces of `wigs.py` on a bare skull at the angle of the profile."""
    behind, front = rig.render(wigs.BUILT[id](), "3", rig.skull("3"))
    skull = rig.outline(rig.skull("3"))
    bare = sw.shape([(skull, "c8b0a0", rig.LINE, rig.WIDTH)], lambda x, y: angles.grown(x, y, "3"))  # fmt: skip
    return native.grouped([*angles.pieces(id, "3", behind), (0, bare), *angles.pieces(id, "3", front)])  # fmt: skip


def illustration(id, kind, size):
    """Head of a site illustration, turned like the puppets."""
    name = f"hero-{id}" if id > 500 else f"{CLASSES[id // 10 - 1]}-{id % 10}"
    path = SITE / f"{name}-{kind}.webp"
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED) if path.exists() else None
    if image is None:
        return np.full((size, size, 3), 235, np.uint8)
    if image.shape[2] == 3:
        image = np.dstack([image, np.full(image.shape[:2], 255, np.uint8)])
    ys, xs = np.nonzero(image[..., 3] > 20)
    image = image[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    side = round(0.4 * len(image))
    image = cv2.resize(image[:side, :side], (size, size), interpolation=cv2.INTER_AREA)
    alpha = image[..., 3:] / 255
    return np.uint8(image[..., :3] * alpha + 235 * (1 - alpha))[:, ::-1].copy()


# ---------------------------------------------------------------- commands


def heads(id, scale=9):
    """Illustrations, true profile, profile given back by the rig, other angles."""
    new = partial(head, id, scale=scale)
    profile = new({"tete_neutre_3": measured(id)}, "3", f"{id} profil")
    size = len(profile)
    parts = turned(id)
    row = [illustration(id, k, size) for k in ("default", "draw")]
    row += [profile, new({"tete_neutre_3": computed(id)}, "3", "profil recalcule")]
    return np.hstack([*row, *(new(parts, v, v) for v in angles.VIEWS)])


def grid(id, scale=24):
    """Profile with the places read by `S`, `Q` and `Puff`, then the skull."""
    box = (-9, -18, 48, 46)
    cx = rig.VIEWS["3"][1]
    svg = canvas(box, scale)
    add(svg, measured(id), colours(id))
    image = shot(svg)
    # The heads are drawn a little larger than the canvas of the rig.
    u = lambda x: round((cx + (x - cx) * angles.GROW - box[0]) * scale)
    v = lambda y: round((rig.CHIN + (y - rig.CHIN) * angles.GROW - box[1]) * scale)
    for x in range(-6, 38, 2):
        cv2.line(image, (u(x), 0), (u(x), len(image)), (150, 150, 150), 2 if x % 10 == 0 else 1)  # fmt: skip
        cv2.putText(image, str(x), (u(x) + 2, 12), 0, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
    for y in range(-16, 26, 2):
        cv2.line(image, (0, v(y)), (image.shape[1], v(y)), (150, 150, 150), 2 if y % 10 == 0 else 1)  # fmt: skip
        cv2.putText(image, str(y), (2, v(y) - 2), 0, 0.42, (0, 0, 0), 1, cv2.LINE_AA)

    def curve(az, y, colour, label):
        q = rig.on_canvas(az, y, "3")
        q = q[q[:, 2] > 0.02]
        if len(q) < 4:
            return
        run = np.int32([(u(a), v(b)) for a, b, _ in q])
        cv2.polylines(image, [run], False, colour, 1, cv2.LINE_AA)
        x, y = run[len(run) * 3 // 4]
        cv2.putText(image, label, (int(x), int(y)), 0, 0.42, colour, 1, cv2.LINE_AA)

    for az in range(-20, 160, 20):
        curve(np.full(80, float(az)), np.linspace(0.2, 22.4, 80), (200, 60, 0), str(az))
    for y in range(4, 22, 4):
        curve(np.linspace(-60, 180, 121), np.full(121, float(y)), (170, 0, 170), f"y{y}")  # fmt: skip
    return image


def expressions(id, scale=7):
    """Every expression in the three front angles."""
    cache, rows = {}, []
    names = [e for e, v in faces.CELLS if v == "f"]
    for view in ("2", "2b", "f"):
        row = []
        for e in names:
            name = f"tete_{e}_{view}"
            draw = e != "triste" or view == "f"
            parts = {name: angles.draw(id, name, cache)} if draw else {}
            row.append(head(id, parts, view, f"{id} {view} {e[-2:]}", e, scale, (-3, -4, 30, 30)))  # fmt: skip
        rows.append(np.hstack(row))
    return np.vstack(rows)


def bits(data):
    value, size, at = int.from_bytes(data, "big"), len(data) * 8, 0

    def take(n, signed=False):
        nonlocal at
        at += n
        k = (value >> (size - at)) & ((1 << n) - 1)
        return k - (1 << n) if signed and n and k >> (n - 1) else k

    return take, lambda: (at + 7) // 8


def matrix(data):
    """MATRIX record of a SWF, then its length."""
    take, used = bits(data[:32])
    a = d = 1.0
    b = c = 0.0
    if take(1):
        n = take(5)
        a, d = take(n, True) / 65536, take(n, True) / 65536
    if take(1):
        n = take(5)
        b, c = take(n, True) / 65536, take(n, True) / 65536
    n = take(5)
    return (a, b, c, d, take(n, True) / 20, take(n, True) / 20), used()


def frames(data):
    """Display list of every frame of a timeline: symbol and matrix."""
    shown, out = {}, []
    for _, kind, d in tags(data, sprite=True):
        if kind == 1:
            out.append([shown[k] for k in sorted(shown)])
        elif kind in (26, 70):  # PlaceObject2 and 3
            flags, k = d[0], 1 if kind == 26 else 2
            depth = int.from_bytes(d[k : k + 2], "little")
            k += 2
            if kind == 70 and d[1] & 8:
                k = d.index(0, k) + 1
            symbol, place = shown.get(depth, (None, (1, 0, 0, 1, 0, 0)))
            if flags & 2:
                symbol = int.from_bytes(d[k : k + 2], "little")
                k += 2
            if flags & 4:
                place = matrix(d[k:])[0]
            shown[depth] = symbol, place
        elif kind in (5, 28):  # RemoveObject and RemoveObject2
            k = 0 if kind == 28 else 2
            shown.pop(int.from_bytes(d[k : k + 2], "little"), None)
    return out


def timelines():
    """Every pose of the animations of the game."""
    if TIMELINES.exists():
        return pickle.loads(TIMELINES.read_bytes())
    out = {}
    for path in sorted(BONES.glob("0-*.swl")):
        raw = path.read_bytes()
        raw = raw[re.search(rb"[CF]WS", raw).start() :]
        raw = zlib.decompress(raw[8:]) if raw[:1] == b"C" else raw[8:]
        names, sprites = {}, {}
        for _, kind, d in tags(raw):
            if kind == 39:
                sprites[int.from_bytes(d[:2], "little")] = d[4:]
            elif kind == 76:  # SymbolClass
                k = 2
                for _ in range(int.from_bytes(d[:2], "little")):
                    end = d.index(0, k + 2)
                    names[int.from_bytes(d[k : k + 2], "little")] = d[k + 2 : end].decode()  # fmt: skip
                    k = end + 1
        for symbol, data in sprites.items():
            if names.get(symbol, "").startswith("Anim"):
                out[names[symbol]] = [[(names.get(s, ""), m) for s, m in f] for f in frames(data)]  # fmt: skip
    TIMELINES.parent.mkdir(parents=True, exist_ok=True)
    TIMELINES.write_bytes(pickle.dumps(out))
    return out


def bodies(id, scale=6):
    """The heads on their body, placed by the animations of the game."""
    moves, dressed = timelines(), native.names(id)
    items = native.FEMALE if player(id).female else native.MALE
    parts = {name: native.part(shapes) for name, shapes in items.items()}
    parts |= {
        name: native.costume(id, name)
        for name in dressed
        if id != 31 or name != "aile_3"
    }
    parts["tete_neutre_3"] = measured(id)
    cache, row = {}, []
    for name, frame in POSES:
        shown = moves[name][min(frame, len(moves[name]) - 1)]
        svg = canvas((-28, -92, 64, 104), scale, "#9fbf7a")
        for symbol, place in shown:
            if symbol.startswith(("tete_", "cheveux")) and symbol not in parts:
                if symbol.endswith("_3"):
                    parts[symbol] = player(id).draw(symbol, {}, Tint(id)) if symbol.startswith("tete_") else []  # fmt: skip
                else:
                    parts[symbol] = angles.draw(id, symbol, cache)
            add(svg, parts.get(symbol), colours(id), place)
        row.append(shot(svg, f"{id} {name[4:]}"))
    return np.hstack(row)


def original(id, scale=9, box=(-12, -21, 46, 46)):
    """An original player rebuilt from its profile, under its true outline."""
    outlines = json.loads((cast.HERE / "originals.json").read_text())[str(id)]
    row = []
    for view in VIEWS:
        skull = rig.skull("3") if view == "3" else angles.bare(view)[0]
        behind, front = rig.render(originals.BUILT[id](), view, skull)
        bare = (rig.outline(skull), originals.SKIN[0], rig.LINE, rig.WIDTH)
        svg = canvas(box, scale)
        paths = [*behind, bare, *front]
        flat = lambda x, y: (x * 20, y * 20)
        add(svg, native.grouped([(0, sw.shape([p], flat)) for p in paths]), colours(12))
        image = shot(svg, f"{id} {view}")
        for q in outlines[view]:
            q = np.int32((np.array(q)[:, :2] - box[:2]) * scale)
            cv2.polylines(image, [q], True, (40, 40, 220), 2, cv2.LINE_AA)
        row.append(image)
    return np.hstack(row)


def before(id, since="HEAD", scale=6):
    """Sheets of a Git revision above the current code."""
    path = (faces.SHEETS / f"{id}.svg").relative_to(cast.ROOT)
    data = subprocess.run(["git", "show", f"{since}:{path}"], cwd=cast.ROOT, check=True, capture_output=True).stdout  # fmt: skip
    names = {n.decode() for n in re.findall(rb'data-symbol="(\w+)"', data)}
    old = read(data, id, names)[0]
    new = {"tete_neutre_3": measured(id), **turned(id)}
    rows = [[head(id, p, v, f"{id} {v} {when}", scale=scale) for v in VIEWS] for p, when in ((old, "avant"), (new, "apres"))]  # fmt: skip
    return np.vstack([np.hstack(r) for r in rows])


COMMANDS = {
    "grid": grid,
    "heads": heads,
    "expressions": expressions,
    "bodies": bodies,
    "originals": original,
    "before": before,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("ids", type=int, nargs="*", help="All players by default")
    parser.add_argument("--since", default="HEAD", help="Git revision for `before`")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    draw = COMMANDS[args.command]
    if args.command == "before":
        draw = partial(before, since=args.since)
    known = originals.BUILT if args.command == "originals" else wigs.BUILT
    # The grid serves before the pieces of a new player exist.
    if args.command != "grid" and (unknown := set(args.ids).difference(known)):
        parser.error(f"unknown players: {sorted(unknown)}")
    ids = args.ids or list(known)
    if args.command == "bodies":
        timelines()  # Read once, before the workers.
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(min(args.jobs, len(ids))) as pool:
        images = pool.map(draw, ids, 1)
    # Six players a sheet stay readable; a grid needs its own.
    many = 1 if args.command == "grid" else 6
    for k in range(0, len(ids), many):
        path = OUT / f"{args.command}-{ids[k]}.png"
        cv2.imwrite(str(path), np.vstack(images[k : k + many]))
        print(path.relative_to(cast.ROOT))


if __name__ == "__main__":
    main()

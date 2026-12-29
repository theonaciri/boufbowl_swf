"""Encode the Xélor artwork as native DefineShape3 and DefineSprite tags."""

import math
import struct
import zlib
from itertools import groupby
from typing import NamedTuple

import numpy as np
from fontTools.cu2qu.cu2qu import curve_to_quadratic
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path

from tools.puppet_review.swf import tags


def ui(n):
    return struct.pack("<H", n)


def tag(t, b=b""):
    return (
        ui(t * 64 + min(len(b), 63))
        + (struct.pack("<I", len(b)) if len(b) >= 63 else b"")
        + b
    )


def bits(n, k):
    return format(n % 2**k, f"0{k}b")


def buf(s):
    return int(s + "0" * (-len(s) % 8), 2).to_bytes((len(s) + 7) // 8, "big")


def nums(a, k):
    n = max(2, max(abs(x).bit_length() + 1 for x in a))
    return bits(n - (2 if k == 4 else 0), k) + "".join(bits(x, n) for x in a)


def rgb(c):
    c = c.strip("#")
    if len(c) == 8:
        return bytes.fromhex(c)
    return bytes.fromhex(c if len(c) == 6 else "".join(i + i for i in c)) + b"\xff"


class Layer(NamedTuple):
    """One path with its own styles, in twips."""

    styles: bytes
    fill: bool
    line: bool
    edges: str
    bounds: tuple


# DefineShape3 coordinates and line widths are in twips.
defs = []
counter = 0


def new():
    global counter
    counter += 1
    return counter


def shape(paths, transform):
    """Encode Flash shape records, one independent fill/stroke per layer."""
    layers = []
    for d, fill, line, width in paths:
        pen = RecordingPen()
        parse_path(d, pen)
        edges = ""
        points = []

        def edge(*p, points=points):
            nonlocal cur, edges
            ds = []
            for pt in p:
                xy = tuple(map(round, transform(*pt)))
                points.append(xy)
                ds.extend(x - y for x, y in zip(xy, cur))
                cur = xy
            if any(ds):
                s = nums(ds, 4)
                edges += ("11" + s[:4] + "1" + s[4:]) if len(p) == 1 else "10" + s

        for op, pts in pen.value:
            if op == "moveTo":
                pos = start = pts[0]
                cur = tuple(map(round, transform(*pos)))
                points.append(cur)
                edges += "000001" + nums(cur, 5)
            elif op == "lineTo":
                edge(*pts)
                pos = pts[0]
            elif op == "qCurveTo":
                edge(*pts)
                pos = pts[-1]
            elif op == "curveTo":
                q = curve_to_quadratic([pos, *pts], 0.35)
                for i, c in enumerate(q[1:-1], 1):
                    edge(
                        c,
                        q[-1]
                        if i == len(q) - 2
                        else tuple((x + y) / 2 for x, y in zip(c, q[i + 1])),
                    )
                pos = pts[-1]
            elif op == "closePath":
                edge(start)
                pos = start
        styles = b"\0" if not fill else b"\1\0" + rgb(fill)
        styles += b"\0" if not line else b"\1" + ui(width) + rgb(line)
        xx, yy = zip(*points)
        bounds = min(xx) - width, max(xx) + width, min(yy) - width, max(yy) + width
        layers.append(Layer(styles, bool(fill), bool(line), edges, bounds))
    return layers


def drawing(layers):
    """One DefineShape3 for a stack of layers, which the renderer draws at once.

    Each layer starts with new styles, so it covers the previous ones.
    """
    boxes = np.array([layer.bounds for layer in layers])
    rect = [
        *boxes.min(0)[[0]],
        *boxes.max(0)[[1]],
        *boxes.min(0)[[2]],
        *boxes.max(0)[[3]],
    ]
    records = ""
    for n, layer in enumerate(layers):
        used = str(int(layer.fill)) + str(int(layer.line))
        # Fill style 1 and line style, after new style arrays from the second layer.
        records += ("011100" if n else "001100") + used
        if n:
            records += "0" * (-len(records) % 8)
            records += "".join(f"{b:08b}" for b in layer.styles + b"\x11")
        records += layer.edges
    sid = new()
    head = ui(sid) + buf(nums([int(v) for v in rect], 5)) + layers[0].styles + b"\x11"
    defs.append(tag(32, head + buf(records + "000000")))
    return sid


def ellipse(cx, cy, rx, ry, r=0):
    def pt(t):
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        return f"{cx + x * math.cos(r) - y * math.sin(r):.3f} {cy + y * math.cos(r) + x * math.sin(r):.3f}"

    return "M" + pt(0) + "".join("L" + pt(i * math.pi / 24) for i in range(1, 48)) + "Z"


def sprite(layers):
    """One frame which stacks shapes or other sprites."""
    sid = new()
    body = b"".join(
        tag(26, b"\x06" + ui(j) + ui(k) + b"\x02\x00") for j, k in enumerate(layers, 1)
    )
    defs.append(tag(39, ui(sid) + ui(1) + body + tag(1) + tag(0)))
    return sid


def package(classes, artwork, link):
    """Library of equipment symbols.

    `artwork` gives the layers of a symbol, from `shape`, or a tuple
    ("tint", channel, layers) for a group in a colour channel of the engine.
    `link` compiles the classes, once the names of these groups are known.
    """
    global counter
    counter = 0
    defs.clear()
    syms = []
    cache = {}
    groups = {}
    drawings = {}

    def drawn(layers):
        if layers not in drawings:
            drawings[layers] = drawing(layers)
        return drawings[layers]

    for name in classes:
        stack = []
        for fixed, layers in groupby(
            artwork(name, cache), lambda i: isinstance(i, Layer)
        ):
            if fixed:
                stack.append(drawn(tuple(layers)))
                continue
            for layer in layers:
                if layer not in groups:
                    label = f"colorGray_{layer[1]}_part{len(groups)}"
                    groups[layer] = sprite([drawn(layer[2])]), label
                stack.append(groups[layer][0])
        syms.append((sprite(stack), name))
    syms += groups.values()
    base = link(tuple(label for _, label in groups.values()))
    classes = [name for _, name in syms]
    syms = [ui(sid) + name.encode() + b"\0" for sid, name in syms]
    base = base[8:]
    abc = next(d for i, t, d in tags(base) if t == 82)
    # AIR 51 emits ABC 47.16. Empty linkage constructors have no float constants.
    # For the SWF 9 client use ABC 46.16 and remove its extra empty float pool.
    start = abc.index(b"\0", 4) + 1
    if abc[start : start + 8] != bytes([16, 0, 47, 0, 0, 0, 0, 0]):
        raise ValueError("Unexpected AIR linkage constant pools")
    abc = abc[:start] + bytes([16, 0, 46, 0]) + abc[start + 5 :]
    raw = (
        base[: next(tags(base))[0]]
        + tag(69, b"\x08\0\0\0")
        + tag(82, abc)
        + b"".join(defs)
        + tag(76, ui(len(syms)) + b"".join(syms))
        + tag(1)
        + tag(0)
    )
    swf = b"CWS\x09" + struct.pack("<I", len(raw) + 8) + zlib.compress(raw, 9)
    out = (
        b"L\0"
        + struct.pack(">II", 25, len(classes))
        + b"".join(struct.pack(">H", len(k)) + k.encode() for k in classes)
        + swf
    )
    return out

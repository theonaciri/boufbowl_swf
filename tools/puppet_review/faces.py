"""Planches Inkscape des visages des pantins générés."""

import argparse
import hashlib
import json
import tempfile
import warnings
from itertools import groupby
from pathlib import Path
from xml.etree import ElementTree as ET

from . import cast
from . import shapes as sw
from .angles import HAIR_AT
from .face_svg import INK, LABEL, LINK, SODI, SVG, paint, read

WORK = cast.ROOT / ".local/retouche"
VIEWS = {
    "3": "Profil",
    "2": "Trois quarts",
    "2b": "Trois quarts B",
    "f": "Face",
    "4": "Arrière",
    "4b": "Arrière B",
    "d": "Dos",
}
EXPRESSIONS = ["neutre", *(f"expression{i:02}" for i in range(1, 10))]
CELLS = [(e, v) for e in EXPRESSIONS for v in ("3", "2", "2b", "f")]
CELLS += [("triste", "f"), *(("neutre", v) for v in HAIR_AT)]
CHANNELS = ("", "Cheveux", "Iris", "Peau")


def heads(parts):
    return {
        k: v
        for k, v in parts.items()
        if v and k.startswith(("tete_", "cheveux", "natte"))
    }


def source(parts):
    return hashlib.sha256(repr(heads(parts)).encode()).hexdigest()


def detail(layer, view, first):
    """Split neighbouring fixed inks into editable runs, keeping painter order."""
    x0, x1, y0, y1 = layer.bounds
    if view in HAIR_AT:
        return "Coiffe et contours"
    if (
        y0 >= 385
        and y1 >= 410
        and x1 - x0 > 25
        and ((view in ("2", "3") and x0 < 85) or (view not in ("2", "3") and y0 > 400))
    ):
        return "Bouche"
    if view == "3" and first:
        return "Coiffe et détails"
    if y0 >= 170 and y1 < 445 and x1 < 420 and (view != "3" or x1 < 190):
        return "Yeux et sourcils"
    return "Coiffe et contours"


def pieces(items, view):
    for index, (fixed, run) in enumerate(
        groupby(items, lambda item: isinstance(item, sw.Layer))
    ):
        if fixed:
            for label, layers in groupby(
                run, lambda item, i=index: detail(item, view, i == 0)
            ):
                yield label, 0, tuple(layers)
        else:
            for _, channel, layers in run:
                yield CHANNELS[channel], channel, layers


def group(parent, label, **attrs):
    return ET.SubElement(
        parent, SVG + "g", {INK + "groupmode": "layer", LABEL: label, **attrs}
    )


def symbols(view, expression):
    yield f"tete_{expression}_{view}", 0, 0
    if view in HAIR_AT:
        x, y = HAIR_AT[view]
        yield f"cheveux_{view}", x * 20, y * 20


def bounds(versions, view):
    boxes = []
    for parts in versions:
        for e, v in CELLS:
            if v == view:
                for name, dx, dy in symbols(v, e):
                    for _, _, layers in pieces(parts.get(name, []), v):
                        for layer in layers:
                            l, r, t, b = layer.bounds
                            boxes.append((l + dx, r + dx, t + dy, b + dy))
    left, right, top, bottom = zip(*boxes)
    return min(left), max(right), min(top), max(bottom)


def sheet(actor, info, parts, after=None):
    """A four-column sheet. The comparison shares framing across both versions."""
    versions = [parts] if after is None else [parts, after]
    boxes = {v: bounds(versions, v) for v in VIEWS}
    w = max(900, max(r - l for l, r, _, _ in boxes.values()) + 120)
    h = max(b - t for _, _, t, b in boxes.values()) + 180
    cols = 4 * len(versions)
    width, height = w * cols, h * 11 + 240
    scale = 300 / w
    colors = [info[k] for k in ("hair", "eyes", "skin")]
    palette = [None, *map(bytes.fromhex, colors)]
    root = ET.Element(
        SVG + "svg",
        {
            "width": str(round(width * scale)),
            "height": str(round(height * scale)),
            "viewBox": f"0 0 {width} {height}",
            "data-actor": str(actor),
            "data-source": source(parts),
            "data-palette": " ".join(colors),
            "fill-rule": "evenodd",
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
        },
    )
    guides = group(root, "Repères • verrouillés", id="reperes")
    guides.set(SODI + "insensitive", "true")

    def rect(x, y, width, height, fill):
        ET.SubElement(
            guides,
            SVG + "rect",
            x=str(x),
            y=str(y),
            width=str(width),
            height=str(height),
            fill=fill,
        )

    def text(x, y, value, size, color, weight="normal"):
        ET.SubElement(
            guides,
            SVG + "text",
            {
                "x": str(x),
                "y": str(y),
                "fill": color,
                "font-size": str(size),
                "font-family": "DejaVu Sans, sans-serif",
                "font-weight": weight,
            },
        ).text = value

    rect(0, 0, width, height, "#dce3e5")
    rect(0, 0, width, 240, "#173444")
    text(55, 107, f"{info['name']}   /   {actor}", 80, "#ffffff", "bold")
    note = (
        "Modifiez les originaux • Les clones suivent automatiquement"
        if after is None
        else "Avant et après retouche • Même cadrage pour chaque paire"
    )
    text(55, 190, note, 46, "#a2ead6")
    originals = {}
    seen = set()
    for i, (expression, view) in enumerate(CELLS):
        l, r, t, b = boxes[view]
        title = (
            VIEWS[view]
            + "   /   "
            + expression.replace("expression", "expression ").capitalize()
        )
        for j, current in enumerate(versions):
            x = (i % 4 * len(versions) + j) * w
            y = 240 + i // 4 * h
            rect(x + 3, y + 3, w - 6, h - 6, "#e5f5f1" if i < 4 else "#faf9f5")
            prefix = "" if after is None else ("Après  ·  " if j else "Avant  ·  ")
            text(
                x + 32, y + 65, prefix + title, 36 if prefix else 43, "#204354", "bold"
            )
            for name, dx, dy in symbols(view, expression):
                if not current.get(name):
                    continue
                seen.add(name)
                ox = x + (w - l - r) / 2 + dx
                oy = y + (h + 85 - t - b) / 2 + dy
                label = (
                    title if name.startswith("tete") else VIEWS[view] + " • Chevelure"
                )
                face = group(root, label, transform=f"translate({ox} {oy})")
                face.set("data-symbol", name)
                face.set("data-origin", f"{ox} {oy}")
                for label, channel, layers in pieces(current[name], view):
                    key = j, channel, layers
                    if key in originals:
                        ET.SubElement(
                            face,
                            SVG + "use",
                            {LINK: "#" + originals[key], LABEL: label + " • clone"},
                        )
                        continue
                    uid = originals[key] = f"piece{len(originals) + 1}"
                    g = group(face, label + (" • teinte" if channel else ""), id=uid)
                    g.set("data-channel", str(channel))
                    for k, item in enumerate(layers):
                        paint(g, item, palette[channel], f"{uid}-{k}")
    if seen != set(heads(parts)):
        raise ValueError(f"Symboles non représentés « {seen ^ set(heads(parts))} »")
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def apply(path, data, actor, parts):
    try:
        edited, original = read(data, actor, set(heads(parts)))
        if source(parts) != original:
            warnings.warn(
                f"{path} — le générateur a changé. La planche remplace les visages générés."
            )
        parts.update(edited)
    except (ValueError, KeyError, ET.ParseError) as error:
        raise ValueError(f"{path} — planche invalide · {error}") from error


def png(data):
    import resvg_py

    return resvg_py.svg_to_bytes(svg_string=data.decode())


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        temp = Path(tmp) / path.name
        temp.write_bytes(data)
        temp.replace(path)


def baseline(actor):
    parts, _ = cast.artwork(actor)
    return parts, json.loads(cast.MANIFEST.read_text())[str(actor)]


def export(actor, folder):
    path = folder / f"{actor}.svg"
    if path.exists():
        raise ValueError(f"{path} existe déjà, choisissez un autre dossier")
    parts, info = baseline(actor)
    stored = cast.RETOUCHES / path.name
    if stored.exists():
        data = stored.read_bytes()
        apply(stored, data, actor, parts)
        preview = sheet(actor, info, parts)
    else:
        data = preview = sheet(actor, info, parts)
    replace(path.with_suffix(".png"), png(preview))
    replace(path, data)
    print(path)


def restore(path, folder):
    if path.stem not in {str(i) for i in cast.ACTORS}:
        raise ValueError(f"{path} — personnage inconnu")
    actor = int(path.stem)
    data = path.read_bytes()
    before, info = baseline(actor)
    after = before.copy()
    apply(path, data, actor, after)
    stored = cast.RETOUCHES / path.name
    if stored.exists():
        apply(stored, stored.read_bytes(), actor, before)
    raw = cast.encode(after)
    preview = folder / f"{actor}-avant-apres.png"
    replace(preview, png(sheet(actor, info, before, after)))
    replace(stored, data)
    replace(cast.SKINS / f"{actor}.swl", raw)
    print(preview)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    out = commands.add_parser("export")
    out.add_argument("ids", type=int, nargs="+", choices=cast.ACTORS)
    out.add_argument("--out", type=Path, default=WORK / "planches")
    load = commands.add_parser("import")
    load.add_argument("folder", type=Path, nargs="?", default=WORK / "planches")
    load.add_argument("--out", type=Path, default=WORK / "comparaisons")
    args = parser.parse_args()
    try:
        if args.action == "export":
            for actor in args.ids:
                export(actor, args.out)
        else:
            files = sorted(args.folder.glob("*.svg"))
            if not files:
                raise ValueError(f"{args.folder} — aucune planche SVG")
            for path in files:
                restore(path, args.out)
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()

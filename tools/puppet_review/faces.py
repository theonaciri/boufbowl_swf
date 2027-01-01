"""Planches Inkscape des visages des pantins générés."""

import argparse
import hashlib
import json
import tempfile
import warnings
from collections import defaultdict
from difflib import SequenceMatcher
from itertools import groupby, zip_longest
from pathlib import Path
from xml.etree import ElementTree as ET

from defusedxml.ElementTree import fromstring

from . import cast
from . import shapes as sw
from .angles import HAIR_AT
from .face_svg import INK, LABEL, LINK, SODI, SVG, paint, read
from .tint import SHIRT

WORK = cast.ROOT / ".local/retouche"
SHEETS = cast.HERE / "planches"
VIEWS = {
    "3": "Profil · 3",
    "2": "¾ avant · 2",
    "2b": "¾ avant · 2b",
    "f": "Face · f",
    "4": "¾ arrière · 4",
    "4b": "¾ arrière · 4b",
    "d": "Dos · d",
}
FRONT = ("3", "2", "2b", "f")
CELLS = [("neutre", v) for v in VIEWS]
CELLS += [(f"expression{i:02}", v) for v in FRONT for i in range(1, 10)]
CELLS.append(("triste", "f"))
CHANNELS = ("", "Cheveux", "Iris", "Peau", "Maillot")
TEAM = "3578cf"  # Shirt of the illustrations.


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


def title(expression, view):
    return (
        VIEWS[view]
        + "  /  "
        + expression.replace("expression", "expression ").capitalize()
    )


def sheet(actor, info, parts, after=None, *, cells=None, stored=None):
    """Keep the original SVG paths and clones when reframing a stored retouch."""
    versions = [parts] if after is None else [parts, after]
    cells = CELLS if cells is None else cells
    boxes = {v: bounds(versions, v) for v in {v for _, v in cells}}
    w = max(900, max(r - l for l, r, _, _ in boxes.values()) + 120)
    h = max(b - t for _, _, t, b in boxes.values()) + 200
    if after is None:
        n = len(VIEWS)
        rows = [cells[:n], *[[c for c in cells[n:] if c[1] == v] for v in FRONT]]
        cols, scale = 10, 260 / w
    else:
        size = min(2, len(cells))
        rows = [cells[i : i + size] for i in range(0, len(cells), size)]
        cols, scale = 2 * size, 500 / w
    width = w * cols
    height = 220 + h * len(rows) + (220 if after is None else 0)
    colors = [info[k] for k in ("hair", "eyes", "skin")]
    drawn = (item for version in versions for items in version.values() for item in items or ())  # fmt: skip
    if any(not isinstance(item, sw.Layer) and item[1] == SHIRT for item in drawn):
        colors.append(TEAM)
    palette = [None, *map(bytes.fromhex, colors)]
    root = ET.Element(
        SVG + "svg",
        {
            "width": str(round(width * scale)),
            "height": str(round(height * scale)),
            "viewBox": f"0 0 {width} {height}",
            "data-layout": "angles",
            "data-actor": str(actor),
            "data-source": source(parts),
            "data-palette": " ".join(colors),
            "fill-rule": "evenodd",
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
        },
    )
    saved = {}
    if stored is not None:
        saved = {g.get("data-symbol"): g for g in stored if "data-symbol" in g.attrib}
        for key in ("data-source", "data-palette"):
            root.set(key, stored.attrib[key])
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
    rect(0, 0, width, 220, "#173444")
    text(50, 100, f"{info['name']}   /   {actor}", 76, "#ffffff", "bold")
    note = (
        "Le jeu reflète le profil (3 → 0) et les diagonales (2 → 1 et 4 → 5) quand le côté opposé manque. Une seule retouche suffit."
        if after is None
        else "Avant et après retouche  •  Même cadrage"
    )
    text(50, 178, note, 54 if after is None else 44, "#a2ead6")
    originals = {}

    def draw(face, items, view, version):
        for label, channel, layers in pieces(items, view):
            key = version, channel, layers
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

    seen = set()
    y = 220
    for row, entries in enumerate(rows):
        if after is None and row < 2:
            rect(0, y, width, 110, "#275566")
            text(
                50,
                y + 75,
                "Neutre  /  Les sept angles" if not row else "Expressions par angle",
                55,
                "#ffffff",
                "bold",
            )
            y += 110
        step = width / len(entries) if after is None else w * 2
        cell = round(step / len(versions))
        neutral = after is None and not row
        size = 0.065 if neutral else 0.05
        if after is not None:
            size = 0.038
        for index, (expression, view) in enumerate(entries):
            l, r, t, b = boxes[view]
            for j, current in enumerate(versions):
                x = round(index * step + j * w)
                rect(x + 4, y + 4, cell - 8, h - 8, "#e5f5f1" if neutral else "#faf9f5")
                caption = VIEWS[view] if neutral else title(expression, view)
                if after is not None:
                    caption = ("Après  ·  " if j else "Avant  ·  ") + caption
                text(x + 32, y + 72, caption, round(w * size), "#204354", "bold")
                for name, dx, dy in symbols(view, expression):
                    if not current.get(name):
                        continue
                    seen.add(name)
                    ox = round(x + (cell - l - r) / 2 + dx)
                    oy = round(y + (h + 90 - t - b) / 2 + dy)
                    label = (
                        title(expression, view)
                        if name.startswith("tete")
                        else VIEWS[view] + " • Chevelure"
                    )
                    face = group(root, label, transform=f"translate({ox} {oy})")
                    face.set("data-symbol", name)
                    face.set("data-origin", f"{ox} {oy}")
                    if saved:
                        face.extend(saved[name])
                        continue
                    draw(face, current[name], view, j)
        y += h
    if after is None and seen != set(heads(parts)):
        raise ValueError(f"Symboles non représentés « {seen ^ set(heads(parts))} »")
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def apply(path, data, actor, parts, traces=None):
    try:
        edited, original = read(data, actor, set(heads(parts)), traces)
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


def baseline(actor, *, dry_run=False):
    parts, _ = cast.artwork(actor, folder=None if dry_run else cast.CACHE)
    return parts, json.loads(cast.MANIFEST.read_text())[str(actor)]


def export(actor, folder):
    path = folder / f"{actor}.svg"
    if path.exists():
        raise ValueError(f"{path} existe déjà, choisissez un autre dossier")
    parts, info = baseline(actor)
    stored = cast.RETOUCHES / path.name
    saved = None
    if stored.exists():
        original = stored.read_bytes()
        apply(stored, original, actor, parts)
        saved = fromstring(original, forbid_dtd=True)
    if saved is not None and saved.get("data-layout") == "angles":
        data = original
    else:
        data = sheet(actor, info, parts, stored=saved)
    replace(WORK / "apercus" / f"{actor}.png", png(data))
    replace(path, data)
    print(path)


def differences(old, new):
    """Match unchanged geometry even when unlinking a clone changes its IDs."""
    common = {p.key for p in old} & {p.key for p in new}

    def keys(paths):
        return [p.key if p.key in common else p.ink for p in paths]

    match = SequenceMatcher(None, keys(old), keys(new), autojunk=False)
    for op, i, j, k, l in match.get_opcodes():
        for a, b in zip_longest(old[i:j], new[k:l]):
            if op == "equal" or (a and b and a.clone != b.clone):
                if a.ink != b.ink:
                    yield "modifié", b
            else:
                if a and a.key not in common:
                    yield "supprimé", a
                if b:
                    yield ("déplacé" if b.key in common else "ajouté"), b


def report(before, after, old, new):
    cells = {}
    changes = defaultdict(list)
    originals, stationary = set(), set()
    for expression, view in CELLS:
        for name, _, _ in symbols(view, expression):
            if name not in old:
                continue
            previous = {p.key: p.ink for p in old[name] if p.clone}
            stationary.update(
                p.key for p in new[name] if p.clone and previous.get(p.key) == p.ink
            )
            if before[name] == after[name]:
                continue
            cells[expression, view] = None
            for action, path in differences(old[name], new[name]):
                changes[view, action, path.layer, path.key].append(expression)
                if action == "modifié" and not path.clone:
                    originals.add(path.key)
    groups = defaultdict(list)
    for (view, action, layer, key), expressions in changes.items():
        groups[view, action, layer, tuple(expressions)].append(key)
    for (view, action, layer, expressions), keys in groups.items():
        names = ", ".join(e.replace("expression", "expression ") for e in expressions)
        if len(expressions) > 1:
            names = f"{len(expressions)} expressions ({names})"
        print(f"  {VIEWS[view]} / {names} / {layer} — {action} · {', '.join(keys)}")
        if originals.intersection(stationary, keys):
            print(
                "  Attention, des clones sont restés en place. Vérifiez le réglage de déplacement des clones dans Inkscape."
            )
    return list(cells)


def restore(path, folder, *, dry_run=False, full=False):
    if path.stem not in {str(i) for i in cast.ACTORS}:
        raise ValueError(f"{path} — personnage inconnu")
    actor = int(path.stem)
    data = path.read_bytes()
    base, info = baseline(actor, dry_run=dry_run)
    before, after = base.copy(), base.copy()
    old, new = {}, {}
    apply(path, data, actor, after, new)
    stored = cast.RETOUCHES / path.name
    if stored.exists():
        apply(stored, stored.read_bytes(), actor, before, old)
    if before == after:
        return False

    if not old:
        read(sheet(actor, info, base), actor, set(heads(base)), old)
    print(f"{actor} · {info['name']}")
    cells = report(before, after, old, new)
    if not dry_run:
        raw = cast.encode(after)
        preview = folder / f"{actor}-avant-apres.png"
        replace(
            preview,
            png(sheet(actor, info, before, after, cells=None if full else cells)),
        )
        if after == base:
            stored.unlink()
        else:
            replace(stored, data)
        replace(cast.SKINS / f"{actor}.swl", raw)
        print(preview)
    return True


def process(folder, out, *, dry_run=False, full=False):
    files = sorted(folder.glob("*.svg"))
    if not files:
        raise ValueError(f"{folder} — aucune planche SVG")
    failed = []
    changed = 0
    for path in files:
        try:
            changed += restore(path, out, dry_run=dry_run, full=full)
        except Exception as error:  # noqa: BLE001 — isolate each file, including encoder failures
            failed.append(f"{path.name} — {error}")
    skipped = len(files) - changed - len(failed)
    print(
        f"Planches {'modifiées' if dry_run else 'importées'} · {changed}  /  inchangées · {skipped}  /  échecs · {len(failed)}"
    )
    for failure in failed:
        print(f"  Échec · {failure}")
    return int(bool(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    out = commands.add_parser("export")
    out.add_argument("ids", type=int, nargs="*")
    out.add_argument("--out", type=Path, default=SHEETS)
    check = commands.add_parser("status", help="Lister les retouches sans rien écrire")
    load = commands.add_parser("import", help="Reconstruire les pantins modifiés")
    for command in (check, load):
        command.add_argument("folder", type=Path, nargs="?", default=SHEETS)
    load.add_argument("--out", type=Path, default=WORK / "comparaisons")
    load.add_argument("--full", action="store_true", help="Comparer toutes les vues")
    try:
        args = parser.parse_args()
        if args.action == "export":
            if unknown := set(args.ids).difference(cast.ACTORS):
                parser.error(f"Personnages inconnus · {sorted(unknown)}")
            for actor in args.ids or cast.ACTORS:
                export(actor, args.out)
        elif args.action == "status":
            return process(args.folder, None, dry_run=True)
        else:
            return process(args.folder, args.out, full=args.full)
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())

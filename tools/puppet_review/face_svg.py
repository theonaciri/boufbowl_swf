"""Translate between the generator's twip layers and editable Inkscape artwork."""

import math
import re
from typing import NamedTuple
from xml.etree import ElementTree as ET

from defusedxml.ElementTree import fromstring
from fontTools.misc.transform import Transform
from fontTools.svgLib.path.shapes import PathBuilder
from PIL import ImageColor

from . import shapes as sw

SVG = "{http://www.w3.org/2000/svg}"
INK = "{http://www.inkscape.org/namespaces/inkscape}"
SODI = "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}"
LINK = "{http://www.w3.org/1999/xlink}href"
LABEL = INK + "label"
for prefix, uri in [
    ("", SVG),
    ("inkscape", INK),
    ("sodipodi", SODI),
    ("xlink", LINK[:-4]),
]:
    ET.register_namespace(prefix, uri[1:-1])


def path(edges):
    """Inverse of shapes.shape for its absolute moves and relative L/Q records."""
    pos = 0

    def read(n, signed=False):
        nonlocal pos
        value = int(edges[pos : pos + n], 2)
        pos += n
        return value - (1 << n) if signed and value >> (n - 1) else value

    commands = []
    left = math.inf
    while pos < len(edges):
        kind = read(2)
        if kind == 0:
            if read(4) != 1:
                raise ValueError("Déplacement Flash inconnu")
            n = read(5)
            x, y = 0, 0
        else:
            n = read(4) + 2
            if kind == 3 and not read(1):
                raise ValueError("Segment Flash inconnu")
        points = []
        for _ in range(2 if kind == 2 else 1):
            x += read(n, True)
            y += read(n, True)
            left = min(left, x)
            points += [str(x), str(y)]
        commands.append("M QL"[kind] + " ".join(points))
    return "".join(commands), left


def tone(rgb, palette, inverse=False):
    """The three components of a colorGray sample can differ."""
    if not palette:
        return rgb
    return bytes(
        min(255, round(v * 128 / max(1, c) if inverse else v * c / 128))
        for v, c in zip(rgb, palette)
    )


def paint(parent, item, palette, key):
    d, left = path(item.edges)
    a = {"id": key, "d": d, "fill": "none", "stroke": "none"}
    # A few paths reserve a twip of padding even without a stroke.
    if left != item.bounds[0]:
        a["data-pad"] = str(left - item.bounds[0])
    for prop, rgba in (
        ("fill", item.styles[2:6] if item.fill else None),
        ("stroke", item.styles[-4:] if item.line else None),
    ):
        if rgba:
            a[prop] = "#" + tone(rgba[:3], palette).hex()
            if palette:
                a["data-" + prop] = rgba[:3].hex()
            if rgba[3] < 255:
                a[prop + "-opacity"] = f"{rgba[3] / 255:.6f}"
    if item.line:
        a["stroke-width"] = str(int.from_bytes(item.styles[-6:-4], "little"))
    ET.SubElement(parent, SVG + "path", a)


def matrix(value):
    m = Transform()
    while value.strip():
        match = re.match(r"[\s,]*(\w+)\s*\(([^()]*)\)", value)
        if not match:
            raise ValueError("transformation invalide")
        name, args = match.groups()
        values = [float(v) for v in re.split(r"[,\s]+", args.strip())]
        if name == "translate":
            m = m.translate(*values)
        elif name == "scale":
            m = m.scale(*values)
        elif name == "rotate":
            angle, *center = values
            x, y = center or (0, 0)
            m = m.translate(x, y).rotate(math.radians(angle)).translate(-x, -y)
        elif name in ("skewX", "skewY"):
            a = math.radians(*values)
            m = m.skew(a, 0) if name == "skewX" else m.skew(0, a)
        elif name == "matrix" and len(values) == 6:
            m = m.transform(values)
        else:
            raise ValueError(f"transformation inconnue « {name} »")
        value = value[match.end() :]
    return m


def opacity(value):
    return float(value[:-1]) / 100 if value.endswith("%") else float(value)


def style(node, parent):
    attrs = dict(node.attrib)
    for rule in node.get("style", "").split(";"):
        if rule.strip():
            key, value = rule.split(":", 1)
            attrs[key.strip()] = value.strip()
    for key in (
        "filter",
        "clip-path",
        "mask",
        "stroke-dasharray",
        "marker-start",
        "marker-mid",
        "marker-end",
        "vector-effect",
        "display",
        "visibility",
    ):
        if key in attrs:
            if key in ("display", "visibility"):
                if attrs[key] not in ("none", "hidden", "collapse"):
                    continue
            elif attrs[key] == "none":
                continue
            raise ValueError(f"propriété non prise en charge « {key} »")
    result = dict(parent)
    for prop in ("fill", "fill-opacity", "stroke", "stroke-opacity", "stroke-width"):
        if prop in attrs and attrs[prop] != "inherit":
            result[prop] = attrs[prop]
    result["opacity"] = parent.get("opacity", 1) * opacity(attrs.get("opacity", "1"))
    return result, attrs.get("transform", "")


def decode(node, m, attrs, palette):
    def color(prop, default):
        value = attrs.get(prop, default)
        if value == "none":
            return ""
        if "url(" in value:
            raise ValueError(f"dégradé ou motif non pris en charge « {value} »")
        *rgb, alpha = ImageColor.getcolor(value, "RGBA")
        rgb = bytes(rgb)
        raw = bytes.fromhex(node.get("data-" + prop, ""))
        if palette:
            # Even partially saturated colours must survive a node edit.
            displayed = tone(raw, palette)
            adjusted = tone(rgb, palette, True)
            rgb = bytes(
                raw[i] if i < len(displayed) and displayed[i] == v else adjusted[i]
                for i, v in enumerate(rgb)
            )
        alpha *= attrs["opacity"] * opacity(attrs.get(prop + "-opacity", "1"))
        return rgb.hex() + f"{min(255, max(0, round(alpha))):02x}"

    fill, line = color("fill", "black"), color("stroke", "none")
    width = int(node.get("data-pad", 0))
    if line:
        width = float(attrs.get("stroke-width", "1").removesuffix("px"))
        width *= math.sqrt(abs(m.xx * m.yy - m.xy * m.yx))
        if not width:
            line = ""
        elif width > 0:
            width = max(1, round(width))
    if not fill and not line:
        return []
    if not 0 <= width <= 65535:
        raise ValueError("épaisseur hors limites")
    builder = PathBuilder()
    # Transforms are already accumulated, including those on parent layers.
    shape = ET.Element(node.tag, {k: v for k, v in node.items() if k != "transform"})
    if not builder.add_path_from_element(shape) or not builder.paths:
        raise ValueError(f"élément non pris en charge « {node.tag.removeprefix(SVG)} »")
    d = builder.paths[0]
    if re.search(r"[^\s,0-9eE.+MmLlCcQqSsTtHhVvAaZz-]", d):
        raise ValueError("chemin invalide")
    layers = sw.shape([(d, fill, line, width)], lambda x, y: m.transformPoint((x, y)))
    if any(abs(v) > 32000 for v in layers[0].bounds):
        raise ValueError("dessin trop grand pour Flash")
    return layers


class Trace(NamedTuple):
    """One rendered path, with its Inkscape origin for the change report."""

    ink: tuple
    layer: str
    key: str
    clone: bool


def read(data, actor, expected, traces=None):
    root = fromstring(data, forbid_dtd=True)
    if root.tag != SVG + "svg" or root.get("data-actor") != str(actor):
        raise ValueError(f"planche attendue pour le personnage {actor}")
    palette = [None, *map(bytes.fromhex, root.attrib["data-palette"].split())]
    # The colour of the team comes last, for the few heads which wear it.
    if len(palette) not in (4, 5) or any(len(c) != 3 for c in palette[1:]):
        raise ValueError("palette de référence invalide")
    ids = {}
    for node in root.iter():
        key = node.get("id")
        if node.tag in (SVG + "style", SVG + "script"):
            raise ValueError(f"élément non pris en charge « {key or node.tag} »")
        if key:
            if key in ids:
                raise ValueError(f"identifiant en double « {key} »")
            ids[key] = node

    parts = {}
    active = set()
    budget = 100000

    decoded = {}

    def visit(node, m, attrs, stack=None, channel=0, log=None, layer="", clone=False):
        nonlocal budget
        kind = node.tag.removeprefix(SVG)
        if kind in ("title", "desc", "metadata", "defs", SODI + "namedview"):
            return
        if node.tag == SVG + "g" and node.get("id") == "reperes" and stack is None:
            return
        label = node.get(LABEL) or node.get("id") or kind
        if node in active or len(active) > 64 or budget <= 0:
            raise ValueError(f"clone circulaire ou planche trop complexe « {label} »")
        active.add(node)
        budget -= 1
        try:
            attrs, transform = style(node, attrs)
            if transform:
                m = m.transform(matrix(transform))
            if "data-symbol" in node.attrib:
                name = node.get("data-symbol")
                if stack is not None or name not in expected or name in parts:
                    raise ValueError(f"symbole inattendu « {name} »")
                x, y = map(float, node.attrib["data-origin"].split())
                m = Transform().translate(-x, -y).transform(m)
                stack = parts[name] = []
                if traces is not None:
                    log = traces[name] = []
                    layer = label
            if kind == "use":
                ref = node.get("href") or node.get(LINK, "")
                if not ref.startswith("#") or ref[1:] not in ids:
                    raise ValueError(f"clone sans original « {ref} »")
                m = m.translate(float(node.get("x", 0)), float(node.get("y", 0)))
                visit(ids[ref[1:]], m, attrs, stack, channel, log, layer, True)
            elif kind in ("g", "svg"):
                inner = stack
                if "data-channel" in node.attrib:
                    if stack is None or channel:
                        raise ValueError("calque de teinte mal placé")
                    channel = int(node.get("data-channel"))
                    if channel not in range(len(palette)):
                        raise ValueError("teinte inconnue")
                    if channel:
                        inner = []
                if node.get(LABEL) and kind == "g":
                    layer = label
                for child in node:
                    visit(child, m, attrs, inner, channel, log, layer, clone)
                if inner is not stack and inner:
                    stack.append(("tint", channel, tuple(inner)))
            else:
                if kind not in (
                    "path",
                    "circle",
                    "ellipse",
                    "rect",
                    "polygon",
                    "polyline",
                    "line",
                ):
                    raise ValueError(f"élément non pris en charge « {kind} »")
                if stack is None:
                    raise ValueError("objet hors du calque d’un visage")
                if not channel and (
                    "data-fill" in node.attrib or "data-stroke" in node.attrib
                ):
                    raise ValueError("objet teinté hors de son calque de couleur")
                # Clones often repeat an entire head in identical local coordinates.
                key = node, m, tuple(attrs.items()), channel
                if key not in decoded:
                    decoded[key] = decode(node, m, attrs, palette[channel])
                stack.extend(decoded[key])
                if log is not None:
                    for item in decoded[key]:
                        log.append(
                            Trace((channel, item), layer, node.get("id", label), clone)
                        )
        except (
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            ArithmeticError,
            AssertionError,
        ) as e:
            raise ValueError(f"{label} → {e}") from e
        finally:
            active.remove(node)

    visit(root, Transform(), {})
    if missing := expected - parts.keys():
        raise ValueError(f"calques manquants « {', '.join(sorted(missing))} »")
    return parts, root.attrib["data-source"]

"""Round trips and edits on real generator layers, without touching live skins."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from . import cast, faces
from .face_svg import LABEL, LINK, SVG, paint, read, tone


class FaceSheets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts, cls.info = faces.baseline(62)
        cls.data = faces.sheet(62, cls.info, cls.parts)

    def test_lossless(self):
        parts = self.parts.copy()
        faces.apply("62.svg", self.data, 62, parts)
        self.assertEqual(parts, self.parts)
        self.assertEqual(len(faces.heads(parts)), 47)

    def test_saturated_channels(self):
        item = faces.sw.shape(
            [("M0 0L10 15", "ffcc7f73", "edbdaa80", 1)], lambda x, y: (x, y)
        )[0]
        root = ET.Element(
            SVG + "svg",
            {
                "data-actor": "62",
                "data-source": "old",
                "data-palette": "fd7202 ffffff fabea3",
            },
        )
        face = ET.SubElement(
            root, SVG + "g", {"data-symbol": "a", "data-origin": "0 0"}
        )
        g = ET.SubElement(face, SVG + "g", {"data-channel": "1"})
        paint(g, item, bytes.fromhex("fd7202"), "test")
        g[0].set("d", "m 0,0 l 11,15")
        parts, _ = read(ET.tostring(root), 62, {"a"})
        changed = parts["a"][0][2][0]
        self.assertEqual(changed.styles, item.styles)
        self.assertNotEqual(changed.edges, item.edges)

    def test_inkscape(self):
        root = ET.fromstring(self.data)
        face = root.find(".//*[@data-symbol='tete_neutre_f']")
        hair = face.find("./*[@data-channel='1']")
        sub = ET.SubElement(hair, SVG + "g", transform="translate(40,100) scale(2)")
        ET.SubElement(
            sub,
            SVG + "path",
            transform="translate(3 5)",
            style="fill:#fd7202;fill-opacity:50%;stroke:#000;stroke-width:2px;stroke-opacity:0.25",
            d="m 0,0 h 20 a 10,10 0 0 1 -20,0 z",
        )
        # Inkscape replaces a use with an independent group on unlink.
        other = root.find(".//*[@data-symbol='tete_expression01_f']")
        use = next(g for g in other if g.get(LABEL).startswith("Yeux"))
        original = root.find(f".//*[@id='{use.get(LINK)[1:]}']")
        local = ET.fromstring(ET.tostring(original))
        for node in local.iter():
            node.set("id", "bis-" + node.get("id"))
        other.insert(list(other).index(use), local)
        other.remove(use)
        del local[0]
        local.insert(0, local[-1])
        del local[-1]
        local[1].set("d", "m0 0c1 1 4 5 6 7l10 11z")
        ET.SubElement(
            local, SVG + "rect", x="11", y="12", width="30", height="40", rx="2"
        )
        ET.SubElement(local, SVG + "circle", cx="150", cy="300", r="10")
        ET.SubElement(local, SVG + "ellipse", cx="300", cy="300", rx="10", ry="20")
        parts = self.parts.copy()
        faces.apply("62.svg", ET.tostring(root), 62, parts)
        for name, old in self.parts.items():
            current = parts[name]
            if not (name.startswith("tete_") and name.endswith("_f")):
                self.assertEqual(current, old)
                continue
            idx = next(i for i, p in enumerate(current) if p[:2] == ("tint", 1))
            _, _, layers = current[idx]
            self.assertEqual(layers[-1].bounds, (42, 90, 106, 134))
            self.assertEqual(layers[-1].styles.hex(), "01008080808001040000000040")
            self.assertEqual(
                tone(layers[-1].styles[2:5], b"\x31\x9c\xdf"), b"\x31\x9c\xdf"
            )
            current[idx] = ("tint", 1, layers[:-1])
            if name == "tete_expression01_f":
                self.assertEqual(len(current), len(old) + 2)
                self.assertEqual(current[2], old[9])
                self.assertNotEqual(current[3], old[2])
            else:
                self.assertEqual(current, old)

    def test_bad_input_never_replaces_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "62.svg"
            skin = folder / "62.swl"
            skin.write_bytes(b"intact")
            with (
                patch.object(cast, "SKINS", folder),
                patch.object(cast, "RETOUCHES", folder / "stored"),
                patch.object(faces, "baseline", return_value=(self.parts, self.info)),
            ):
                for value in (
                    "<text/>",
                    "<image/>",
                    '<path fill="url(#couleur)"/>',
                    '<g style="filter:url(#flou)"/>',
                    '<g clip-path="url(#c)"/>',
                    '<use href="#interdit"/>',
                ):
                    with self.subTest(value):
                        obj = value.replace("/>", ' id="interdit"/>').encode()
                        path.write_bytes(
                            self.data.replace(b"<path ", obj + b"<path ", 1)
                        )
                        with self.assertRaisesRegex(ValueError, "62.svg.*interdit"):
                            faces.restore(path, folder)
                self.assertEqual(skin.read_bytes(), b"intact")
                self.assertFalse((folder / "stored").exists())

    def test_source_change_and_xml(self):
        with self.assertRaisesRegex(ValueError, "62.svg"):
            faces.apply("62.svg", b'<!DOCTYPE svg [<!ENTITY x "test">]><svg/>', 62, {})
        changed = self.parts.copy()
        changed["tete_neutre_f"] = changed["tete_neutre_3"]
        with self.assertWarnsRegex(UserWarning, "générateur"):
            faces.apply("62.svg", self.data, 62, changed)
        self.assertEqual(changed, self.parts)

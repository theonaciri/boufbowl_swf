"""Round trips and edits on real generator layers, without touching live skins."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import cv2

from . import angles, cast, face_svg, faces, measured
from .face_svg import LABEL, LINK, SVG, paint, read, tone
from .test_cast import contents, tags, unpack
from .trace import flatten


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

    def test_open_mouth_fits_the_neutral_jaw(self):
        # The three donor libraries normally extend the jaw for this pose.
        for actor in (21, 22, 101):
            for view in ("2", "2b", "f"):
                with self.subTest(actor=actor, view=view):
                    skull = angles.skull(actor, "tete_neutre_" + view, view)
                    jaw = skull[0][1][0]
                    contour = max(flatten(face_svg.path(jaw.edges)[0]), key=len).astype(
                        "float32"
                    )
                    look = angles.eyes(actor, "tete_expression09_" + view, view)
                    (mouth,) = [
                        item
                        for _, layers in look
                        for item in layers
                        if item.fill and item.styles[2:5] == bytes.fromhex("993333")
                    ]
                    for loop in flatten(face_svg.path(mouth.edges)[0]):
                        for point in loop:
                            self.assertGreater(
                                cv2.pointPolygonTest(contour, tuple(point), False), 0
                            )

    def test_glasses_keep_both_eyes_visible(self):
        for view in ("2", "2b", "f"):
            lenses = [item for item in angles.glasses(view) if item.fill]
            self.assertEqual(len(lenses), 2)
            for lens in lenses:
                self.assertTrue(lens.line)
                self.assertLess(lens.styles[5], 128)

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

    def test_sheets_cover_the_libraries(self):
        sheets = {int(p.stem): p for p in faces.SHEETS.glob("*.svg")}
        self.assertEqual(set(sheets), set(cast.ACTORS))
        for actor, path in sheets.items():
            with self.subTest(actor=actor):
                names, clips, _ = contents(unpack(cast.SKINS / f"{actor}.swl")[1])
                expected = {
                    name
                    for name, sid in names.items()
                    if name.startswith(("tete_", "cheveux", "natte"))
                    and any(code == 26 for _, code, _ in tags(clips[sid], sprite=True))
                }
                root = ET.parse(path).getroot()
                actual = [
                    n.get("data-symbol") for n in root if "data-symbol" in n.attrib
                ]
                self.assertCountEqual(actual, expected)
                heads = [name for name in actual if name.startswith("tete_")]
                self.assertEqual(heads, [f"tete_{e}_{v}" for e, v in faces.CELLS])

    def test_reframe_preserves_inkscape_paths(self):
        path = cast.RETOUCHES / "62.svg"
        original = ET.parse(path).getroot()
        parts = self.parts.copy()
        faces.apply(path, path.read_bytes(), 62, parts)
        data = faces.sheet(62, self.info, parts, stored=original)
        before = {p.get("id"): p.attrib for p in original.iter(SVG + "path")}
        after = {p.get("id"): p.attrib for p in ET.fromstring(data).iter(SVG + "path")}
        self.assertEqual(before, after)
        result = self.parts.copy()
        faces.apply(path, data, 62, result)
        self.assertEqual(parts, result)

    def test_cold_cache_read_only(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(measured, "CACHE", Path(tmp)),
        ):
            self.assertEqual(measured.cached(None, "cold.pkl", lambda: 23), 23)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_changes_and_compensated_clones(self):
        root = ET.fromstring(self.data)
        face = root.find("./*[@data-symbol='tete_neutre_f']")
        hair = face.find("./*[@data-channel='1']")
        old, new = {}, {}
        read(self.data, 62, set(faces.heads(self.parts)), old)

        def inspect():
            after = self.parts.copy()
            faces.apply("62.svg", ET.tostring(root), 62, after, new)
            with redirect_stdout(io.StringIO()) as log:
                cells = faces.report(self.parts, after, old, new)
            return cells, log.getvalue()

        hair.set("transform", "translate(12 0)")
        cells, report = inspect()
        self.assertEqual(len(cells), 11)
        self.assertIn("11 expressions", report)
        self.assertNotIn("Attention", report)
        for clone in root.findall(f".//*[@{LINK}='#{hair.get('id')}']"):
            clone.set("transform", "translate(-12.000001 0)")
        cells, report = inspect()
        self.assertEqual(cells, [("neutre", "f")])
        self.assertIn("Face · f / neutre / Cheveux", report)
        self.assertIn("clones sont restés", report)

    def test_import_only_changes_once_then_restores(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "62.svg"
            skin = folder / "62.swl"
            stored = folder / "stored"
            root = ET.fromstring(self.data)
            g = root.find("./*[@data-symbol='cheveux_d']")[0]
            g[0].set("transform", "translate(.00001 0)")
            path.write_bytes(ET.tostring(root))
            with (
                patch.object(cast, "SKINS", folder),
                patch.object(cast, "RETOUCHES", stored),
                patch.object(faces, "baseline", return_value=(self.parts, self.info)),
                patch.object(cast, "encode", return_value=b"skin") as encode,
                patch.object(faces, "png", return_value=b"png") as render,
                redirect_stdout(io.StringIO()) as log,
            ):
                self.assertFalse(faces.restore(path, folder))
                removed = g[1].get("id")
                g[0].set("fill", "#153648")
                del g[1]
                ET.SubElement(g, SVG + "circle", id="pastille", cx="10", cy="20", r="5")
                path.write_bytes(ET.tostring(root))
                self.assertTrue(faces.restore(path, None, dry_run=True))
                self.assertIn("Dos · d / neutre", log.getvalue())
                self.assertIn("supprimé · " + removed, log.getvalue())
                self.assertIn("ajouté · pastille", log.getvalue())
                self.assertIn("modifié · " + g[0].get("id"), log.getvalue())
                encode.assert_not_called()
                render.assert_not_called()
                self.assertEqual(list(folder.iterdir()), [path])
                (folder / "00.svg").write_bytes(b"bad")
                self.assertEqual(faces.process(folder, folder), 1)
                self.assertIn("Échec · 00.svg", log.getvalue())
                self.assertEqual(skin.read_bytes(), b"skin")
                preview = ET.fromstring(render.call_args.args[0])
                self.assertEqual(preview.get("width"), "1000")
                self.assertEqual(len(preview.findall("./*[@data-symbol]")), 4)
                self.assertFalse(faces.restore(path, folder))
                encode.assert_called_once()
                path.write_bytes(self.data)
                self.assertTrue(faces.restore(path, folder))
                self.assertFalse((stored / path.name).exists())
                self.assertEqual(encode.call_args.args[0], self.parts)

"""Check the generated libraries without the client or the AIR compiler."""

import json
import re
import struct
import unittest
import zlib
from pathlib import Path

import numpy as np
from shapely.geometry import MultiPoint, Point, Polygon
from shapely.ops import unary_union

from tools.puppet_review.look import bits, matrix
from tools.puppet_review.native import (
    HEARTS,
    SHAPES,
    TAILS,
    corner,
    costume,
    heart,
    library,
    names,
    outline,
)
from tools.puppet_review.shapes import Layer
from tools.puppet_review.swf import tags
from tools.puppet_review.trace import flatten

ROOT = Path(__file__).resolve().parents[2]
SKINS = ROOT / "assets/sprites/skins"
ORIGINALS = {11, 12, 32, 42, 61}


def unpack(file):
    b = file.read_bytes()
    signature, fps, count = struct.unpack_from(">2sII", b)
    if signature != b"L\0" or fps != 25:
        raise ValueError("Unexpected Tiphon library header")
    i = 10
    symbols = []
    for _ in range(count):
        size = int.from_bytes(b[i : i + 2], "big")
        symbols.append(b[i + 2 : i + 2 + size].decode())
        i += 2 + size
    if b[i : i + 4] != b"CWS\x09":
        raise ValueError("Expected compressed SWF 9")
    raw = zlib.decompress(b[i + 8 :])
    if len(raw) + 8 != int.from_bytes(b[i + 4 : i + 8], "little"):
        raise ValueError("Truncated SWF")
    return symbols, raw


def contents(raw):
    """Symbol numbers by name, sprite timelines and shapes."""
    mapping, sprites, shapes = {}, {}, set()
    for _, kind, data in tags(raw):
        if kind in (6, 20, 21, 35, 36, 90):
            raise ValueError("The libraries only contain vector drawings")
        if kind == 32:
            shapes.add(int.from_bytes(data[:2], "little"))
        if kind == 39:
            sid, frames = struct.unpack_from("<HH", data)
            if frames != 1:
                raise ValueError("Equipment symbols have one frame")
            sprites[sid] = data[4:]
        if kind == 76:
            i = 2
            for _ in range(int.from_bytes(data[:2], "little")):
                end = data.index(b"\0", i + 2)
                mapping[data[i + 2 : end].decode()] = int.from_bytes(
                    data[i : i + 2], "little"
                )
                i = end + 1
    return mapping, sprites, shapes


def middles(id):
    """Middle of what each symbol of a library draws, in pixels."""
    mapping, sprites, _ = contents(unpack(SKINS / f"{id}.swl")[1])
    boxes = {}
    for _, kind, data in tags(unpack(SKINS / f"{id}.swl")[1]):
        if kind in (2, 22, 32, 83):  # DefineShape, with its bounds
            take, _ = bits(data[2:22])
            n = take(5)
            x0, x1, y0, y1 = (take(n, True) / 20 for _ in range(4))
            boxes[int.from_bytes(data[:2], "little")] = np.array([(x0, y0), (x1, y0), (x0, y1), (x1, y1)])  # fmt: skip

    def corners(symbol):
        if symbol in boxes:
            return boxes[symbol]
        out = []
        for _, kind, data in tags(sprites.get(symbol, b""), sprite=True):
            if kind == 26 and data[0] & 2:
                q = corners(int.from_bytes(data[3:5], "little"))
                a, b, c, d, x, y = matrix(data[5:])[0] if data[0] & 4 else (1, 0, 0, 1, 0, 0)  # fmt: skip
                if len(q):
                    out.append(q @ [[a, b], [c, d]] + (x, y))
        return np.vstack(out) if out else np.zeros((0, 2))

    found = {name: corners(symbol) for name, symbol in mapping.items()}
    return {n: (q.min(0) + q.max(0)) / 2 for n, q in found.items() if len(q)}


class GeneratedPuppets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = json.loads((ROOT / "resources/fan_puppets.json").read_text())
        cls.actors = {int(k): v for k, v in rows.items()}

    def test_roster_matches_the_client(self):
        self.assertFalse(ORIGINALS & set(self.actors))
        source = (ROOT / "patches/BoufbowlerSprite.as").read_text()
        listed = re.search(r"PUPPETS:Array = \[([\d,]+)\]", source)[1]
        self.assertEqual(
            sorted(ORIGINALS | set(self.actors)), [int(i) for i in listed.split(",")]
        )
        on_disk = {int(p.stem) for p in SKINS.glob("*.swl")} - {0, 1, 2}
        self.assertEqual(ORIGINALS | set(self.actors), on_disk)
        for id, info in self.actors.items():
            female = id in (502, 503, 506, 507, 508, 510) or (id < 500 and id % 10 == 2)
            self.assertEqual(info["gender"], 2 if female else 1, id)

    def test_symbols(self):
        standard, _ = unpack(SKINS / "11.swl")
        heads = {n for n in standard if n.startswith(("tete_", "cheveux", "natte"))}
        portraits = set()
        for id in self.actors:
            with self.subTest(id=id):
                listed, raw = unpack(SKINS / f"{id}.swl")
                mapping, sprites, shapes = contents(raw)
                self.assertCountEqual(listed, mapping)
                self.assertCountEqual(mapping.values(), sprites)
                tinted = {n for n in listed if n.startswith("colorGray_")}
                self.assertEqual(heads | set(names(id)), set(listed) - tinted)
                for name in tinted:
                    self.assertRegex(name, r"^colorGray_[1-5]_part\d+$")
                drawn = {}
                for name, sid in mapping.items():
                    drawn[name] = [
                        int.from_bytes(data[3:5], "little")
                        for _, code, data in tags(sprites[sid], sprite=True)
                        if code == 26
                    ]
                    self.assertLessEqual(set(drawn[name]), shapes | set(sprites))
                # Every angle and expression has a head of its own.
                for name in heads:
                    if name.startswith("tete_"):
                        self.assertTrue(drawn[name], name)
                    if name.startswith("natte"):
                        self.assertFalse(drawn[name], name)
                # Without a costume, the shirt is the one of the game, which
                # follows the colours of the team.
                if id not in (501, 505, 506, 515, 516, 517, 518):
                    self.assertFalse(
                        any(n.startswith("torse") for n in listed)
                        and id not in (81, 82)
                    )
                portraits.add(raw)
        self.assertEqual(len(portraits), len(self.actors))

    def test_limbs_stand_where_the_game_draws_them(self):
        # The upper arm of a run once floated 33 pixels away from the shoulder.
        wings = {n: q for n, q in middles(32).items() if n.startswith("aile")}
        common = middles(0) | wings
        game = {1: common | middles(1), 2: common | middles(2)}
        # What a costume adds moves the middle of its limb.
        added = {"torse_3", "aile_3"}
        for id, info in self.actors.items():
            own = middles(id)
            for name in set(names(id)) - added:
                if name.startswith("bassin") and id in (21, 22, 71, 72):
                    continue  # Its tail.
                if name.startswith("ceinture") and id == 514:
                    continue  # Its gourd.
                with self.subTest(id=id, name=name):
                    self.assertLess(np.hypot(*(own[name] - game[info["gender"]][name])), 1)  # fmt: skip

    def test_every_character_of_the_game_has_a_puppet(self):
        # Fourteen classes, the two other masks of the Zobal, then the legends.
        known = {n * 10 + gender for n in range(1, 17) for gender in (1, 2)} | set(range(501, 519))  # fmt: skip
        self.assertEqual(ORIGINALS | set(self.actors), known)

    def test_tails_grow_from_the_hips(self):
        # The belt is over the legs: a tail drawn there crosses the near thigh.
        for id in (21, 22, 71, 72):
            self.assertFalse([n for n in names(id) if n.startswith("ceinture")])
            for view in TAILS:
                with self.subTest(id=id, view=view):
                    name = "bassin_" + view
                    hips = Polygon(max((outline(i) for i in library(id)[name] if i["fill"]), key=len)).buffer(0)  # fmt: skip
                    hips = hips.union(Polygon(outline(max(library(id)[name], key=lambda i: np.ptp(outline(i)))))).buffer(0)  # fmt: skip
                    self.assertTrue(
                        hips.buffer(0.5).contains(
                            Point(TAILS[view][0] + corner(library(id)[name]))
                        )
                    )
                    # Below the hips from the front, over them from behind.
                    fixed = [isinstance(k, Layer) for k in costume(id, name)]
                    self.assertTrue(fixed[-1 if view in ("4", "d") else 0])

    def test_forearms_keep_their_tattoos(self):
        # Flames of a fixed ink, over a skin which follows the player.
        for id in (101, 102, 501):
            arms = [n for n in names(id) if n.startswith("avantBras")]
            self.assertGreater(len(arms), 10)
            for name in arms:
                with self.subTest(id=id, name=name):
                    layers = costume(id, name)
                    self.assertTrue(any(not isinstance(k, Layer) for k in layers))
                    self.assertIsInstance(layers[-1], Layer)
                    self.assertTrue(layers[-1].fill)

    def test_broken_heart_stays_on_the_chest(self):
        torsos = {n for n in names(501) if n.startswith("torse")}
        self.assertEqual({n for n in torsos if heart(n)}, {"torse_f", "torse_2b", "torse_2", "torse_3", "torse02_3"})  # fmt: skip
        for name in HEARTS:
            with self.subTest(name=name):
                fills = [MultiPoint(outline(i)).convex_hull for i in library(501)[name] if i["fill"]]  # fmt: skip
                chest = unary_union(fills)
                ink = Polygon(max(flatten(heart(name)[0][0]), key=len))
                self.assertTrue(chest.contains(ink))

    def test_eyelids_stay_translucent(self):
        # An opaque eyelid shows two black holes when the player closes the eyes.
        for lib in SHAPES["heads"].values():
            fills = [i["fill"] for i in lib["tete_expression07_f"]]
            self.assertTrue(any(re.fullmatch("0{6}[0-9a-f]{2}", f) for f in fills))


if __name__ == "__main__":
    unittest.main()

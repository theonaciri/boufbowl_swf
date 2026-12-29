"""Check the generated libraries without the client or the AIR compiler."""

import json
import re
import struct
import unittest
import zlib
from pathlib import Path

from tools.puppet_review.native import SHAPES, names
from tools.puppet_review.swf import tags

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
            female = id == 506 or (id < 500 and id % 10 == 2)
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
                if id not in (501, 505, 506, 516):
                    self.assertFalse(
                        any(n.startswith("torse") for n in listed)
                        and id not in (81, 82)
                    )
                portraits.add(raw)
        self.assertEqual(len(portraits), len(self.actors))

    def test_eyelids_stay_translucent(self):
        # An opaque eyelid shows two black holes when the player closes the eyes.
        for lib in SHAPES["heads"].values():
            fills = [i["fill"] for i in lib["tete_expression07_f"]]
            self.assertTrue(any(re.fullmatch("0{6}[0-9a-f]{2}", f) for f in fills))


if __name__ == "__main__":
    unittest.main()

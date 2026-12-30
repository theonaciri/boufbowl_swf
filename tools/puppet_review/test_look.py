"""The contact sheets of METHODE.md must keep working for the next player."""

import re
import unittest
from multiprocessing import Pool

import numpy as np

from . import angles, cast, look

GUIDE = (cast.HERE / "METHODE.md").read_text()


def tones(name):
    image = look.COMMANDS[name](61 if name == "originals" else 51)
    return name, len(np.unique(image.reshape(-1, 3), axis=0))


class ContactSheets(unittest.TestCase):
    def test_poses_come_from_the_game(self):
        moves = look.timelines()
        for name, _ in look.POSES:
            symbols = {s for frame in moves[name] for s, _ in frame}
            self.assertTrue(any(s.startswith("tete_") for s in symbols), name)

    def test_every_sheet_draws_something(self):
        look.timelines()  # Read once, before the workers.
        with Pool(3) as pool:
            for name, count in pool.imap_unordered(tones, look.COMMANDS, 1):
                self.assertGreater(count, 20, name)

    def test_guide_follows_the_code(self):
        self.assertEqual(
            set(re.findall(r"^\| `(\w+)[^`]*` \| ", GUIDE, re.MULTILINE))
            & set(look.COMMANDS),
            set(look.COMMANDS),
        )
        missing = set(map(int, re.findall(r"\| (5\d\d) \|", GUIDE)))
        self.assertFalse(missing & set(cast.ACTORS))
        self.assertEqual(set(angles.FACES), set(cast.ACTORS))


if __name__ == "__main__":
    unittest.main()

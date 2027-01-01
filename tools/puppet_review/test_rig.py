"""The rotating head must give back the angles which the game has."""

import json
import re
import unittest
from itertools import combinations, product
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from . import angles, legends, look, originals, rig, wigs
from .cast import ACTORS
from .face_svg import path
from .tint import EYES, Tint

OUTLINES = json.loads(Path(__file__).with_name("originals.json").read_text())
SEEN = ("2", "2b", "f", "4", "4b", "d")


def silhouette(pieces, view):
    """Everything which a head covers on the canvas."""
    head = rig.skull(view) if view == "3" else angles.bare(view)[0]
    bodies = [p.body(view) for p in pieces if not isinstance(p, rig.Line) and (not p.only or view in p.only)]  # fmt: skip
    return unary_union([head, *bodies])


def shared(a, b):
    return (a & b).area / (a | b).area


def drawn(place):
    behind, front = angles.built(*place)
    return *place, [d for d, *_ in (*behind, *front)]


class RotatingHead(unittest.TestCase):
    def test_original_players_from_their_profile(self):
        scores = {}
        for id, views in OUTLINES.items():
            pieces = originals.BUILT[int(id)]()
            for view in SEEN:
                drawn = unary_union([Polygon(q).buffer(0) for q in views[view]])
                scores[id, view] = shared(silhouette(pieces, view), drawn)
        for key, score in scores.items():
            self.assertGreater(score, 0.72, key)
        self.assertGreater(np.mean(list(scores.values())), 0.83)

    def test_skull_follows_the_native_heads(self):
        for view in ("2", "2b", "f"):
            self.assertGreater(shared(rig.skull(view), angles.bare(view)[0]), 0.9, view)

    def test_bare_heads_keep_the_back_of_their_skull(self):
        # The hair of the originals hides it at 2b, where they draw nothing.
        full = rig.skull("2b") & box(12.5, 0, 40, 21)
        for id, face in angles.FACES.items():
            if face.get("bald") or face.get("nape"):
                with self.subTest(id=id):
                    head, shade = angles.naked(id, "2b")
                    self.assertLess((full - head).area, 0.5)
                    self.assertGreater(shade.area, 8)

    def test_noses_stand_between_the_eyes_and_the_mouth(self):
        for id in (21, 22, 81, 82):
            nose = next(p for p in wigs.BUILT[id]() if isinstance(p, rig.Drawn) and not p.line and not p.seams)  # fmt: skip
            for view in ("2", "2b", "f"):
                with self.subTest(id=id, view=view):
                    items = angles.symbol(angles.FACES[id]["lib"], "tete_neutre_" + view)  # fmt: skip
                    far, near = angles.eyeballs(items, 0)[:2]
                    x, y = nose.body(view).centroid.coords[0]
                    self.assertTrue(far.bounds[2] - 0.6 < x < near.bounds[0] + 0.6, (x, far.bounds, near.bounds))  # fmt: skip
                    self.assertGreater(y, (far | near).centroid.y + 1.5)

    def test_goatee_of_kriss_hangs_from_the_chin(self):
        for view in SEEN:
            with self.subTest(view=view):
                head = angles.naked(501, view)[0]
                (tube, tip, tuft), _ = legends.goatee(view)
                self.assertLess(head.boundary.distance(Point(legends.CHIN[view][0])), 0.8)  # fmt: skip
                self.assertTrue(Polygon(tuft[2]).intersects(head))
                for part in (tube, tip):
                    self.assertFalse(Polygon(part[2]).intersects(head))

    def test_eyes_of_the_zobal_stay_on_his_mask(self):
        for view in wigs.SIGHT:
            with self.subTest(view=view):
                mask = angles.naked(141, view)[0].buffer(0.3)
                far, near = (Polygon(rig.spline(wigs.sight(wigs.SOCKET, view, eye), True)) for eye in (0, 1))  # fmt: skip
                self.assertTrue(mask.contains(near))
                self.assertGreater((mask & far).area, 0.97 * far.area)
                self.assertFalse(far.intersects(near))
                nose = next(p for p in wigs.zobal() if isinstance(p, rig.Lock)).body(view)  # fmt: skip
                self.assertLess(nose.centroid.x, near.centroid.x)
                self.assertFalse(nose.covers(near) or nose.covers(far))

    def test_mask_of_the_zobal_covers_his_chin(self):
        # Nothing of the head follows the colour of the skin but the eyelids.
        for view in SEEN:
            self.assertEqual([channel for channel, _ in angles.skin(141, view)], [EYES], view)  # fmt: skip

    def test_the_teeth_of_the_psychopath_stay_white(self):
        # His mask takes the colour chosen for the eyes, like the one of the class.
        tint = Tint(151)
        self.assertEqual(tint(wigs.WHITE), (0, "ffffff"))
        self.assertEqual(tint("ffffff"), (EYES, "808080"))
        for view in wigs.GRIN:
            with self.subTest(view=view):
                teeth = wigs.grin(view)
                mask = angles.naked(151, view)[0].buffer(0.35)
                self.assertGreater((mask & teeth.body(view)).area, 0.97 * teeth.body(view).area)  # fmt: skip
                for x, y, w, h in wigs.HOLES[view]:
                    self.assertTrue(mask.contains(Point(x, y).buffer(min(w, h))))

    def test_the_rings_of_the_coward_stay_on_his_mask(self):
        for view, discs in wigs.TARGETS.items():
            mask = angles.naked(161, view)[0].buffer(0.6)
            far, near = (Polygon(wigs.oval(*disc)) for disc in discs)
            with self.subTest(view=view):
                self.assertFalse(far.intersects(near))
                for disc in (far, near):
                    self.assertGreater((mask & disc).area, 0.95 * disc.area)

    def test_closed_eyes_show_on_a_black_hood(self):
        light = bytes.fromhex("f4f1ea")
        for name, shut in (("neutre", False), ("expression05", False), ("expression04", True), ("expression06", True), ("expression07", True)):  # fmt: skip
            for view in ("2", "2b", "f"):
                with self.subTest(name=name, view=view):
                    fills = [k.styles[2:5] for _, q in angles.eyes(91, f"tete_{name}_{view}", view) for k in q if k.fill]  # fmt: skip
                    self.assertEqual(light in fills, shut)

    def test_bandages_meet_without_crossing(self):
        # As the panels of a volleyball: a band stops at the edge of the next one.
        for view in SEEN:
            edges = [g for p in wigs.wraps() for g in p.lines(view).geoms]
            self.assertGreater(len(edges), 3)
            for a, b in combinations(edges, 2):
                for spot in rig.shapes(a & b):
                    with self.subTest(view=view):
                        ends = [q.boundary.distance(spot) for q in (a, b)]
                        self.assertLess(min(ends), 0.4)

    def test_places_of_the_profile_come_back(self):
        for x, y in ((2, 9), (8, 12), (14, 16), (18, 6)):
            az, down, _ = rig.S(x, y)
            np.testing.assert_allclose(
                rig.on_canvas(az, down, "3")[:2], (x, y), atol=1e-6
            )
            for n in (-6, 0, 7):
                np.testing.assert_allclose(
                    rig.project(rig.Q(x, y, n), "3")[:2], (x, y), atol=1e-6
                )

    def test_curves_have_few_points(self):
        t = np.linspace(0, 2 * np.pi, 400)
        round_ = rig.fit(np.c_[9 * np.cos(t), 11 * np.sin(t)])
        self.assertLessEqual(round_.count("Q"), 12)
        square = rig.fit(np.array([(0, 0), (9, 0), (9, 9), (0, 9), (0, 0)], float))
        self.assertEqual((square.count("L"), square.count("Q")), (4, 0))

    def test_every_player_in_every_angle(self):
        self.assertEqual(set(wigs.BUILT), set(ACTORS))
        with Pool(4) as pool:
            for id, view, paths in pool.imap_unordered(drawn, product(ACTORS, SEEN), 6):
                with self.subTest(id=id, view=view):
                    self.assertTrue(paths)
                    self.assertNotIn("nan", "".join(paths))
                    # A hand can edit it: a head of the game has about a hundred.
                    self.assertLess(
                        sum(d.count("Q") + d.count("L") for d in paths), 300
                    )

    def test_profiles_stay_light(self):
        # Ink traced as an area had two borders, and 900 curves on this head.
        for id, most in ((51, 260), (505, 260)):
            layers = [k for g in look.measured(id) for k in ([g] if hasattr(g, "edges") else g[2])]  # fmt: skip
            curves = sum(len(re.findall("[LQ]", path(k.edges)[0])) for k in layers)
            self.assertLess(curves, most, id)
            self.assertTrue(any(k.line for k in layers))


if __name__ == "__main__":
    unittest.main()

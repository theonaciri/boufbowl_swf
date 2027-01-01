"""Caméras des images d'époque et projection de leurs éléments sur le décor 3D.

Une `Vue` relie un pixel d'une image d'époque à un point du stade. Les textures sont posées
par projection : sous la caméra d'origine, le rendu retombe donc exactement sur l'image.
"""
import json
from pathlib import Path

import numpy as np

from tools.stadium_review import rendu

ICI = Path(__file__).resolve().parent
# Captures et éléments redessinés : hors du dépôt, comme les vidéos dont ils viennent.
ATELIER = ICI.parents[1] / '.local/stades'

# azimut, élévation, zoom, cx, cz, dx, dy[, distance] : pixels de l'image entière. Écart médian à droite.
CAMERAS = {
    ('6-plage', 'match-centre'): (269.377, 30.163, 20.439, -67.285, -8.964, 636, 368),     # 1,1 px
    ('6-plage', 'match-avant'): (269.5, 30.181, 20.388, -727.653, -2.738, 636, 368),       # 1,1 px
    ('6-plage', 'match-gauche'): (270.214, 30.454, 20.223, -3027.294, 4.889, 636, 368),    # 0,8 px
    ('6-plage', 'match-gauche-2'): (270.058, 30.363, 20.232, -2431.174, 18.584, 636, 368), # 0,9 px
    ('6-plage', 'match-angle'): (210.15, 29.734, 25.571, 1363.06, 17.335, 636, 368),       # 1,0 px
    ('6-plage', 'haut'): (255.504, 39.368, 4.162, 188.806, 229.422, 1055, 429),            # 1,4 px
    ('6-plage', 'face'): (250.12, 3.99, 8.34, 1026.69, 2988.76, 414.42, 323.28),           # 0,5 px
    ('6-plage', 'cote'): (335.0, 7.41, 7.58, 1153.85, 675.29, 1065, 142),                  # 1,5 px
    ('2-brakmar', 'ensemble'): (269.808, 53.075, 11.1, -78.902, 15.381, 512, 300),         # 0,4 px
    ('2-brakmar', 'angle'): (262.551, 30.624, 34.533, -621.9, -421.318, 640, 360),         # 0,7 px
    ('3-kara', 'ensemble'): (270, 10.17, 11.84, -8.64, -949.88, 510.5, 397.64),            # 0,2 px
    ('3-kara', 'intro'): (270.065, 49.623, 13.478, -10.509, 183.872, 640, 360),            # 0,4 px
    ('2-brakmar', 'match-centre'): (270.033, 30.626, 21.187, -87.498, 5.099, 640, 360),       # 0,7 px
    ('2-brakmar', 'match-face'): (270.021, 30.644, 22.63, -1031.444, 5.102, 640, 360),        # 0,6 px
    ('2-brakmar', 'match-gauche'): (270.023, 30.646, 29.422, -2469.173, 5.671, 640, 360),     # 0,5 px
    ('3-kara', 'match-face'): (269.949, 30.474, 16.135, -10.825, -10.26, 640, 360),           # 0,8 px
    ('3-kara', 'match-droite'): (269.882, 30.393, 22.516, 2307.139, -16.479, 640, 360),       # 1,4 px
    ('4-frigost', 'gameplay'): (270.075, 30.116, 7.94, -85.336, 6.444, 243, 166),             # 0,5 px
    ('5-foret', 'gameplay'): (270.018, 30.332, 14.999, 13.766, -9.55, 320.5, 238),             # 0,6 px, sol recalé de 93 cm
    ('1-wabbit-8bit', 'ensemble'): (270.03, 30.525, 17.72, -67.012, 25.68, 512, 301),      # 0,4 px
    ('1-wabbit-8bit', 'angle'): (209.903, 29.775, 30.878, -758.756, 26.271, 512, 301),     # 0,8 px
    # Aperçus de 360 x 220 conservés dans le client d'origine ; le dernier nombre est la distance de la caméra.
    ('7-bonta', 'apercu'): (282.75, 36.27, 3.225, -278.1, 126.0, 171.04, 110.00, 8414),   # 0.2 px sur 360
    ('8-ballotin', 'apercu'): (330.27, 29.67, 9.350, -739.0, 29.8, 180.00, 110.00, 10126),   # 0.6 px sur 360
    ('4-frigost', 'apercu'): (305.64, 32.47, 2.824, 38.5, 140.6, 170.34, 110.00, 7170),   # 0.3 px sur 360
    ('5-foret', 'apercu'): (305.34, 26.44, 3.223, -184.7, 498.4, 180.03, 110.00, 6714),   # 0.2 px sur 360
    ('3-kara', 'apercu'): (303.57, 20.68, 3.154, -1093.0, 1583.4, 233.63, 110.00, 7640),   # 0.2 px sur 360
    ('1-wabbit-8bit', 'apercu'): (231.80, 39.25, 2.844, -35.7, 150.9, 159.92, 110.00, 3311),   # 0.1 px sur 360
}
IMAGES = {('6-plage', 'haut'): 'officiel', ('6-plage', 'face'): 'officiel', ('6-plage', 'cote'): 'officiel'}


# Cadre de chaque élément dans son image : {(stade, élément): (image, (x, y, l, h))}.
BOITES = {(stade, nom): (image, tuple(cadre)) for stade, noms in json.loads((ICI / 'cadres.json').read_text()).items()
          for nom, (image, cadre) in noms.items()}


class Vue:
    def __init__(self, stade, nom):
        self.stade, self.nom = stade, nom
        self.az, self.el, self.zoom, cx, cz, self.dx, self.dy, *loin = CAMERAS[stade, nom]
        self.centre, self.rayon_camera = (cx, 0, cz), loin[0] if loin else 10000
        self.pos, self.rep = rendu.camera(self.az, self.el, self.rayon_camera, self.centre)
        self.image = ATELIER / f'validation/{stade}/sources/{IMAGES.get((stade, nom), nom)}.png'

    def px(self, points):
        """Pixel de l'image pour chaque point du stade."""
        v = (np.asarray(points, float) - self.pos) @ self.rep.T
        f = self.zoom * 100
        return np.stack([self.dx + f * v[..., 0] / v[..., 2], self.dy - f * v[..., 1] / v[..., 2]], -1)

    def rayon(self, u, v):
        f = self.zoom * 100
        return np.array([(u - self.dx) / f, -(v - self.dy) / f, 1.0]) @ self.rep

    def plan(self, u, v, axe, valeur):
        """Point du stade vu au pixel (u, v), sur le plan x, y ou z = valeur."""
        i = 'xyz'.index(axe)
        d = self.rayon(u, v)
        p = self.pos + d * (valeur - self.pos[i]) / d[i]
        return p

    def sol(self, u, v, y=0):
        return self.plan(u, v, 'y', y)

    def uv(self, element, points):
        """Coordonnées dans l'image de l'élément (0 à 1, v vers le haut) des points du stade."""
        _, (x, y, w, h) = BOITES[self.stade, element]
        p = self.px(points)
        return np.stack([(p[..., 0] - x) / w, 1 - (p[..., 1] - y) / h], -1)

    def compare(self, modele, sortie, **options):
        """Image d'époque, rendu, mélange : trois vues au même cadrage."""
        from PIL import Image
        im = Image.open(self.image).convert('RGB')
        w, h = im.size
        r = rendu.rend(modele, self.az, self.el, self.zoom, self.centre, (self.dx - w / 2, self.dy - h / 2),
                       rayon=self.rayon_camera, taille=(w, h), **options)
        boite = options.pop('boite', None) or {'match': {'6': (176, 100, 1096, 636), '3': (128, 60, 1152, 660)}.get(self.stade[0], (0, 0, w, h)),
                                               'gameplay': {'4': (62, 60, 424, 272), '5': (2, 51, 639, 425)}.get(self.stade[0]), 'haut': (850, 287, 1260, 571),
                                               'face': (0, 0, 848, 571), 'cote': (850, 0, 1280, 284)}.get(self.nom.split('-')[0], (0, 0, w, h))
        a, b = im.crop(boite), r.crop(boite)
        k = max(1, round(900 / a.width))
        a, b = (x.resize((a.width * k, a.height * k), 3) for x in (a, b))
        c = Image.new('RGB', (a.width, a.height * 2))
        c.paste(a, (0, 0))
        c.paste(b, (0, a.height))
        c.save(sortie)
        return np.asarray(a), np.asarray(b)

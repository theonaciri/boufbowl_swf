"""Déplie le décor de Kara depuis l'ouverture filmée et les vues de match.

Les caméras viennent de l'appariement avec le sol officiel (écart médian 0,5 pixel). La
géométrie vient d'un nuage de 16 000 points suivis pendant l'ouverture : la toile de fond est
un cylindre à douze pans de 18 250 cm de rayon, les blocs sont triangulés à 3 pixels près.
"""
import json
import sys

import numpy as np
from PIL import Image

from tools.stadium_review.cuisson import grille
from tools.stadium_review.mosaique import Prise, mosaique
from tools.stadium_review.vues import ATELIER

SORTIE = ATELIER / 'crea/3-kara/mosaiques'
R = 18250
SOMMETS = [(R * np.cos(np.radians(a)), R * np.sin(np.radians(a))) for a in (165, 135, 105, 75, 45, 15)]
HAUT, BAS = 6500, -17500
PLATEAU = [(-4000, 20, -2050), (4000, 20, -2050), (4000, 20, 2060), (-4000, 20, 2060)]
CHEMIN = [(-430, 20, -1900), (780, 20, -1900), (780, 20, -3950), (-430, 20, -3950)]
# Falaise avant : penchée vers l'intérieur, mesurée sur le nuage de points.
FALAISE = [(-3260, -3000, -1300), (3180, -3000, -1300), (4030, 0, -2070), (-4030, 0, -2070)]
FLANCS = [[(-4000, 0, -2000), (-4000, 0, 2000), (-3260, -6000, 1500), (-3260, -6000, -1300)],
          [(4000, 0, -2000), (4000, 0, 2000), (3180, -6000, 1500), (3180, -6000, -1300)]]
# Blocs : coins du haut triangulés dans trois images, pieds prolongés sous le bord du plateau.
BG = dict(tl=(-3690, 1375, 3087), ar=(-2703, 1112, 3189), tf=(-2723, 1410, 4653), marche=(-2716, -560, 4420), bout=(-2235, -1115, 4400))
BD = dict(face=(2932, 149, 2713), droite=(3715, 303, 2966), sommet=(3848, -61, 5186), gauche=(3127, -149, 4602))


def sous(p, y, dx=0.0):
    return (p[0] + dx, y, p[2])


def quads():
    """Faces des blocs : bas gauche, bas droite, haut droite, haut gauche."""
    return {
        'bg-face': [sous(BG['tl'], -2600, 270), sous(BG['ar'], -2600, 30), BG['ar'], BG['tl']],
        'bg-cote': [sous(BG['ar'], -2600, 30), sous(BG['tf'], -2600, 20), BG['tf'], BG['ar']],
        'bg-pied': [sous(BG['marche'], -3400), sous(BG['bout'], -3400), BG['bout'], BG['marche']],
        'bg-dessus': [BG['tl'], BG['ar'], BG['tf'], BG['tl']],
        'bd-face': [sous(BD['face'], -2200, -220), sous(BD['droite'], -2200, 10), BD['droite'], BD['face']],
        'bd-cote': [sous(BD['gauche'], -2600, -200), sous(BD['face'], -2200, -220), BD['face'], BD['gauche']],
        'bd-dessus': [BD['face'], BD['droite'], BD['sommet'], BD['gauche']],
    }


def prises(minimum=0, matchs=True):
    caches = [(612, 0, 1024, 130), (0, 36, 52, 94)]
    r = []
    film = ATELIER / 'preuves/kara-film'
    images = sorted(film.glob('f-*.png'))
    for k in range(3):
        for i, (el, zoom, dy, *_) in json.loads((film / f'c{k}.json').read_text()).items():
            if int(i) >= minimum:
                r.append(Prise(images[int(i)], 270, el, zoom, -11.5, 0, None, 300 + dy, caches=caches))
    if matchs:
        vues = set()
        for d in ('mk1', 'mk2', 'mk3', 'mk4'):
            f = ATELIER / f'preuves/{d}/cams.json'
            for nom, q in (json.loads(f.read_text()) if f.is_file() else {}).items():
                cle = (round(q[0] / 15), round(q[1] / 5), round(q[2] / 3), round(q[3] / 400), round(q[4] / 400))
                if q[5] < 1.1 and q[6] > 45 and 25 < q[1] < 36 and cle not in vues:      # sans la vue tactique
                    vue = Prise(ATELIER / f'preuves/{d}/{nom}', q[0], q[1], q[2], q[3], q[4], caches=caches)
                    # Une cinématique laisse des bandes noires en haut et en bas.
                    if vue.image[:8, 100:500].mean() > 25 and vue.image[-8:, 100:900].mean() > 25:
                        vues.add(cle)
                        r.append(vue)
    return r


def pan(k, pas):
    (xa, za), (xb, zb) = SOMMETS[k], SOMMETS[k + 1]
    w, h = int(np.hypot(xb - xa, zb - za) / pas), int((HAUT - BAS) / pas)
    return grille([(xa, BAS, za), (xb, BAS, zb), (xb, HAUT, zb), (xa, HAUT, za)], (w, h))


def garde(nom, image):
    SORTIE.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(image + .5, 0, 255).astype(np.uint8), 'RGBA').save(SORTIE / f'{nom}.png')
    print(nom, image.shape[1::-1], 'couverture', round(float((image[..., 3] > 0).mean()), 2), flush=True)


if __name__ == '__main__':
    quoi = sys.argv[1:] or ['toile', 'sol', 'falaise', 'blocs']
    faces = quads()
    blocs = list(faces.values())
    if 'toile' in quoi:
        p = prises()
        print(len(p), 'vues')
        volumes = [PLATEAU, CHEMIN, FALAISE, [(-3260, -3000, -1300), (3180, -3000, -1300), (2700, -9000, -900), (-2800, -9000, -900)], *FLANCS, *blocs]
        for k in range(5):
            garde(f'toile-{k}', mosaique(p, pan(k, 20), volumes, garde=9)[0])
    if 'sol' in quoi:
        q = [(-4400, 0, -4200), (4400, 0, -4200), (4400, 0, 2300), (-4400, 0, 2300)]
        garde('sol', mosaique(prises(25), grille(q, (1408, 1040)), garde=11)[0])
    if 'falaise' in quoi:
        garde('falaise', mosaique(prises(), grille(FALAISE, (1400, 620)), [CHEMIN], garde=9)[0])
    if 'blocs' in quoi:
        p = prises()
        for nom, q in faces.items():
            devant = [v for n, v in faces.items() if n != nom and n[:2] == nom[:2] and n.endswith('face')] if nom.endswith(('pied',)) else []
            garde(nom, mosaique(p, grille(q, (320, 420)), [PLATEAU, *devant], garde=9)[0])

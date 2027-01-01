"""Retrouve la caméra d'une image d'époque à partir du dessin du terrain.

    python3 -m tools.stadium_review.camera <theme> <image> [x,y,l,h de la fenêtre] [--libre]

Apparie la texture officielle de l'aire de jeu et l'image, puis cherche azimut, élévation,
zoom, centre et cadrage. Sans --libre, azimut et élévation restent ceux du jeu (270, 30).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares

from tools.stadium_review import rendu
from tools.stadium_review.modele import AIRE, RACINE


def points(theme, image, fenetre=None, plan=None):
    """Couples (point 3D du terrain, pixel de l'image)."""
    art = json.loads((RACINE / 'resources/stadium_art.json').read_text())['textures'][theme]
    x, y, w, h = art['region']
    texture = cv2.imread(str(RACINE / art['path']))[y:y + h, x:x + w]
    vue = cv2.imread(str(image)) if not isinstance(image, np.ndarray) else image
    fx, fy = 0, 0
    if fenetre:
        fx, fy, fw, fh = fenetre
        vue = vue[fy:fy + fh, fx:fx + fw]
    # La texture est vue très écrasée : l'aplatir aide l'appariement.
    grande = cv2.resize(texture, (w * 2, int(h * 2 * .62)), interpolation=cv2.INTER_AREA)
    sift = cv2.SIFT_create(6000, contrastThreshold=.01)
    ka, da = sift.detectAndCompute(cv2.cvtColor(grande, cv2.COLOR_BGR2GRAY), None)
    zoom = 2
    kb, db = sift.detectAndCompute(cv2.cvtColor(cv2.resize(vue, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2GRAY), None)
    paires = [m for m, n in cv2.BFMatcher().knnMatch(db, da, k=2) if m.distance < .8 * n.distance]
    a = np.float32([ka[m.trainIdx].pt for m in paires])
    b = np.float32([kb[m.queryIdx].pt for m in paires]) / zoom
    H, bons = cv2.findHomography(a, b, cv2.RANSAC, 3, maxIters=20000, confidence=.999)
    bons = bons.ravel().astype(bool)
    x0, x1, z0, z1 = AIRE
    monde = np.c_[x0 + a[bons, 0] / grande.shape[1] * (x1 - x0), np.zeros(bons.sum()),
                  z1 - a[bons, 1] / grande.shape[0] * (z1 - z0)]
    return monde, b[bons] + [fx, fy], len(paires)


def projette(p, monde, libre):
    az, el, zoom, cx, cz, dx, dy = p if libre else (270, 30, *p)
    position, repere = rendu.camera(az, el, 10000, (cx, 0, cz))
    v = (monde - position) @ repere.T
    return np.c_[dx + zoom * 100 * v[:, 0] / v[:, 2], dy - zoom * 100 * v[:, 1] / v[:, 2]]


def cale(monde, pixels, libre=False, depart=None, taille=None):
    milieu = np.array(taille) / 2 if taille is not None else pixels.mean(0)
    # Le centre de l'image est celui de la fenêtre : dx, dy fixés, cx, cz libres.
    meilleurs = None
    for z0 in (12, 18, 26, 40):
        for az0 in ((270,) if not libre else (225, 250, 270, 290)):
            for el0 in ((30,) if not libre else (15, 30, 55)):
                q0 = [az0, el0, z0, 0, 0] if libre else [z0, 0, 0]
                f = lambda q: (projette([*q, *milieu], monde, libre) - pixels).ravel()
                r = least_squares(f, q0, loss='soft_l1', x_scale=[10, 10, 5, 500, 500] if libre else [5, 500, 500])
                if meilleurs is None or r.cost < meilleurs.cost:
                    meilleurs = r
    erreur = np.linalg.norm(meilleurs.fun.reshape(-1, 2), axis=1)
    noms = ['azimut', 'elevation', 'zoom', 'cx', 'cz'] if libre else ['zoom', 'cx', 'cz']
    return dict(zip(noms, meilleurs.x.round(3).tolist()), milieu=milieu.tolist(), ecart_px=round(float(np.median(erreur)), 2), points=len(monde))


if __name__ == '__main__':
    libre = '--libre' in sys.argv
    a = [x for x in sys.argv[1:] if x != '--libre']
    fenetre = tuple(int(v) for v in a[2].split(',')) if len(a) > 2 else None
    m, p, n = points(a[0], a[1], fenetre)
    im = cv2.imread(a[1])
    if fenetre:
        p = p - fenetre[:2]
    r = cale(m, p, libre, taille=fenetre[2:] if fenetre else im.shape[1::-1])
    print(Path(a[1]).name, n, 'paires', json.dumps(r))

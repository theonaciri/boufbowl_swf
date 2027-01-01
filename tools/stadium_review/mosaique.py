"""Déplie une surface du stade à partir de plusieurs images d'une vidéo.

Chaque image a sa caméra. Pour chaque point de la surface, la couleur est la médiane des
images où il est visible : joueurs, curseur et bruit de compression disparaissent.
"""
import cv2
import numpy as np
from PIL import Image

from tools.stadium_review import rendu


class Prise:
    """Une image calée. `caches` : rectangles (x0, y0, x1, y1) d'interface à ignorer."""

    def __init__(self, chemin, az, el, zoom, cx=0, cz=0, dx=None, dy=None, caches=(), boite=None):
        self.image = np.asarray(Image.open(chemin).convert('RGB'), np.float32)
        h, w = self.image.shape[:2]
        self.dx, self.dy = w / 2 if dx is None else dx, h / 2 if dy is None else dy
        self.f = zoom * 100
        self.pos, self.rep = rendu.camera(az, el, 10000, (cx, 0, cz))
        self.utile = np.ones((h, w), np.uint8)
        if boite:
            self.utile[:] = 0
            self.utile[boite[1]:boite[3], boite[0]:boite[2]] = 1
        for x0, y0, x1, y1 in caches:
            self.utile[y0:y1, x0:x1] = 0
        self.utile = cv2.erode(self.utile, np.ones((3, 3), np.uint8), borderValue=0)

    def px(self, points):
        v = (np.asarray(points, float) - self.pos) @ self.rep.T
        z = np.where(v[..., 2] > 100, v[..., 2], np.nan)
        return np.stack([self.dx + self.f * v[..., 0] / z, self.dy - self.f * v[..., 1] / z], -1), v[..., 2]

    def cache_par(self, volumes):
        """Masque des pixels couverts par des surfaces plus proches : [(points Nx3 d'un polygone), ...]."""
        m = np.zeros(self.utile.shape, np.uint8)
        for poly in volumes:
            q, z = self.px(np.asarray(poly, float))
            if np.isfinite(q).all():
                cv2.fillPoly(m, [np.round(q).astype(np.int32)], 1)
        return m


def mosaique(prises, points, volumes=(), garde=15, marge=3):
    """(H, W, 4) : couleur médiane et couverture. `points` : (H, W, 3) ; `volumes` : polygones 3D qui cachent."""
    h, w = points.shape[:2]
    couleurs, finesse = [], []
    for p in prises:
        q, z = p.px(points)
        x, y = q[..., 0].astype(np.float32), q[..., 1].astype(np.float32)
        libre = p.utile.copy()
        if len(volumes):
            libre[cv2.dilate(p.cache_par(volumes), np.ones((2 * marge + 1,) * 2, np.uint8)) > 0] = 0
        vu = cv2.remap(libre, np.nan_to_num(x, nan=-9), np.nan_to_num(y, nan=-9), cv2.INTER_NEAREST, borderValue=0) > 0
        c = cv2.remap(p.image, np.nan_to_num(x, nan=-9), np.nan_to_num(y, nan=-9), cv2.INTER_CUBIC, borderValue=0)
        c[~vu] = np.nan
        # Surface d'un pixel de la texture dans l'image : plus elle est grande, plus la vue est nette.
        ax, ay = np.gradient(x, axis=1), np.gradient(y, axis=1)
        bx, by = np.gradient(x, axis=0), np.gradient(y, axis=0)
        aire = np.abs(ax * by - ay * bx)
        aire[~vu] = -1
        couleurs.append(c)
        finesse.append(aire)
    couleurs, finesse = np.stack(couleurs), np.stack(finesse)
    if len(prises) > garde:
        ordre = np.argsort(-finesse, axis=0)[:garde]
        couleurs = np.take_along_axis(couleurs, ordre[..., None], 0)
    vues = np.isfinite(couleurs[..., 0]).sum(0)
    with np.errstate(all='ignore'):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            m = np.nanmedian(couleurs, 0)
    r = np.zeros((h, w, 4), np.float32)
    r[..., :3] = np.nan_to_num(m).clip(0, 255)
    r[..., 3] = np.where(vues > 0, 255, 0)
    return r, vues

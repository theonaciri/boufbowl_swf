"""Déplie des surfaces du stade : lit les éléments redessinés à travers la caméra d'époque."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from tools.stadium_review.vues import ATELIER

Image.MAX_IMAGE_PIXELS = None


def lit(chemin):
    return np.asarray(Image.open(chemin).convert('RGBA'), np.float32)


def element(stade, nom, dossier='elements'):
    return lit(ATELIER / f'crea/{stade}/{dossier}/{nom}.png')


def preleve(image, u, v):
    """Lit l'image aux coordonnées 0-1 (v vers le haut) ; hors cadre : transparent."""
    h, w = image.shape[:2]
    x, y = (u * w - .5).astype(np.float32), ((1 - v) * h - .5).astype(np.float32)
    pre = image.copy()
    pre[..., :3] *= pre[..., 3:] / 255
    r = cv2.remap(pre, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = np.maximum(r[..., 3:], 1e-3)
    r[..., :3] = np.where(r[..., 3:] > 0, r[..., :3] * 255 / a, 0)
    return r


def grille(coins, taille):
    """Points 3D d'un quadrilatère (bas gauche, bas droite, haut droite, haut gauche) pour chaque pixel de `taille`."""
    w, h = taille
    a, b = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
    c = np.asarray(coins, float)
    return ((1 - a) * (1 - b))[..., None] * c[0] + (a * (1 - b))[..., None] * c[1] + (a * b)[..., None] * c[2] + ((1 - a) * b)[..., None] * c[3]


def deplie(vue, nom, points, dossier='elements', image=None):
    """Texture d'une surface donnée par ses points, lue dans un élément à travers une vue."""
    uv = vue.uv(nom, points)
    return preleve(element(vue.stade, nom, dossier) if image is None else image, uv[..., 0], uv[..., 1])


def depuis_source(vue, points):
    """Même chose dans l'image d'époque entière : sert de guide, jamais de texture finale."""
    im = lit(vue.image)
    p = vue.px(points)
    return preleve(im, p[..., 0] / im.shape[1], 1 - p[..., 1] / im.shape[0])


def bouche(image, rayon=5):
    """Prolonge les couleurs dans les zones transparentes."""
    masque = (image[..., 3] < 128).astype(np.uint8)
    if not masque.any():
        return image
    # Diffusion par pyramide : douce sur les grands trous.
    pyr = [(image[..., :3] * (1 - masque)[..., None], (1 - masque).astype(np.float32))]
    while min(pyr[-1][1].shape) > 2:
        c, m = pyr[-1]
        pyr.append((cv2.pyrDown(c), cv2.pyrDown(m)))
    c, m = pyr[-1]
    couleur = c / np.maximum(m, 1e-4)[..., None]
    for c, m in reversed(pyr[:-1]):
        haut = cv2.resize(couleur, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)
        k = np.clip(m, 0, 1)[..., None]
        couleur = c / np.maximum(m, 1e-4)[..., None] * k + haut * (1 - k)
    r = image.copy()
    r[..., :3] = np.where(masque[..., None] > 0, couleur, image[..., :3])
    r[..., 3] = 255
    return r


def redessine(image, couleurs=18, taille=None, douceur=2.2, flou=1.0, graine=3):
    """Redessine une image peu définie en aplats aux contours lisses, comme les pantins et les éléments."""
    h, w = image.shape[:2]
    W, H = taille or (w, h)
    rgb = image[..., :3].astype(np.uint8)
    lab = cv2.cvtColor(cv2.bilateralFilter(rgb, 7, 22, 5), cv2.COLOR_RGB2LAB).astype(np.float32)
    cv2.setRNGSeed(graine)
    _, etiquettes, centres = cv2.kmeans(lab.reshape(-1, 3), couleurs, None, (3, 30, .5), 2, cv2.KMEANS_PP_CENTERS)
    etiquettes = etiquettes.reshape(h, w)
    meilleur = np.full((H, W), -1, np.float32)
    choix = np.zeros((H, W), np.int32)
    for k in range(couleurs):
        m = cv2.resize((etiquettes == k).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        m = cv2.GaussianBlur(m, (0, 0), douceur * W / w)
        q = m > meilleur
        meilleur[q], choix[q] = m[q], k
    palette = cv2.cvtColor(centres[None].clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)[0].astype(np.float32)
    r = cv2.GaussianBlur(palette[choix], (0, 0), flou * W / w)
    return np.dstack([r, np.full((H, W), 255, np.float32)])


def melange(dessous, dessus, bord=12):
    """Pose `dessus` avec un bord fondu."""
    a = (dessus[..., 3] > 200).astype(np.uint8)
    a = np.pad(a, 1)
    d = np.clip(cv2.distanceTransform(a, cv2.DIST_L2, 5)[1:-1, 1:-1] / bord, 0, 1)[..., None]
    r = dessous.copy()
    r[..., :3] = dessous[..., :3] * (1 - d) + dessus[..., :3] * d
    r[..., 3] = np.maximum(dessous[..., 3], dessus[..., 3])
    return r


def ecrit(image, chemin, qualite=88):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(np.clip(image + .5, 0, 255).astype(np.uint8), 'RGBA')
    if chemin.suffix == '.jpg':
        im.convert('RGB').save(chemin, quality=qualite, optimize=True, subsampling=1)
    else:
        im.save(chemin, optimize=True)
    return chemin

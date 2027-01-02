"""Construit la Forêt : la clairière suspendue du fond tactique, au-dessus de la canopée.

Le fond tactique d'origine donne en haute définition le sol, la clôture, les pierres et les
feuillages. La vignette d'un match donne les hauteurs, la grosse branche et les feuilles du
premier plan, floues dans le jeu lui-même. L'ouverture ne montre jamais l'horizon.
"""
import cv2
import numpy as np
from PIL import Image

from tools.stadium_review import fonds
from tools.stadium_review.cuisson import ecrit, redessine
from tools.stadium_review.modele import Stade
from tools.stadium_review.vues import ATELIER, Vue

T = ATELIER / 'crea/5-foret/textures'
vue = Vue('5-foret', 'gameplay')
s = Stade()
# Cadre du sol recalé de 12 px sur la vignette, où la caméra vise toujours le milieu du terrain.
fond, monde = s.fond_tactique('meadow', (0, 152.5, 914, 464))
A = np.asarray(fond, np.float32)
H, W = A.shape[:2]


def rgba(x0, y0, x1, y1):
    return np.dstack([A[y0:y1, x0:x1], np.full((y1 - y0, x1 - x0), 255, np.float32)])


def png(nom, im, couleurs=200):
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), 'RGBA').quantize(
        couleurs, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / f'{nom}.png', optimize=True)
    return s.image(nom, T / f'{nom}.png')


def plat(calque, nom, image, x0, y0, x1, y1, y=0.0, miroir=None, coupes=(1, 1)):
    """Pose à plat un rectangle du fond tactique ; `miroir` : abscisse autour de laquelle il est retourné."""
    (xa, za), (xb, zb) = monde(x0, y1), monde(x1, y0)
    q = [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)]
    if miroir is not None:
        q = [(2 * miroir - a, b, c) for a, b, c in q]
    s.quad(calque, nom, image, q, coupes=coupes)


# --- Canopée, loin sous la clairière : cimes de palmiers dans la brume, dessinées pour ce projet -------------
s.image('canopee', ecrit(fonds.sous_bois(), T / 'canopee.jpg', 84), repete=True)
B, px, pz = -3400, 8000, 12000
q = [(-22000, B, -7000), (22000, B, -7000), (22000, B, 27000), (-22000, B, 27000)]
s.quad('environment', 'canopee', 'canopee', q, [(x / px, z / pz) for x, _, z in q], coupes=(12, 12))
# Troncs et grandes palmes derrière la clairière, comme dans l'aperçu du client.
hasard = np.random.default_rng(8)
for nom, l_, h_, teinte, part in (('palmes-claires', 620, 420, (132, 176, 118), .3), ('palmes-sombres', 620, 420, (78, 122, 92), .16)):
    im = fonds.voile(fonds.bouquet(hasard, l_, h_, teinte), (222, 230, 224), part)
    png(nom, im.resize((l_, h_), Image.LANCZOS), 96)
im = fonds.voile(fonds.tronc(hasard, 110, 640, (148, 122, 96)), (222, 228, 224), .22)
png('tronc', im.resize((110, 640), Image.LANCZOS), 64)
for i, (nom, x, z, y, h_) in enumerate((('tronc', -4700, 3600, B, 5600), ('tronc', 4900, 3300, B, 5200), ('tronc', -1300, 5200, B, 4900), ('tronc', 5300, -600, B, 4300), ('tronc', -5300, -900, B, 4500),
                                        ('palmes-sombres', -3300, 3500, -900, 2100), ('palmes-claires', 700, 4300, -1300, 2300), ('palmes-sombres', 3900, 3600, -1000, 2000),
                                        ('palmes-claires', -5300, 1300, -1900, 2100), ('palmes-claires', 5400, 1100, -1900, 2200))):
    s.affiche('environment', f'jungle-{i}', nom, x, z, h_, y=y)

# --- Clairière ----------------------------------------------------------------------------------------------
s.image('aire-de-jeu', ecrit(rgba(0, 163, 912, 627), T / 'aire-de-jeu.jpg', 90))
plat('ground', 'clairiere', 'aire-de-jeu', 0, 163, 912, 627, coupes=(3, 2))


def adoucit(m, bord=1.0):
    n, e, st, _ = cv2.connectedComponentsWithStats(m)
    for i in range(1, n):
        if st[i, 4] < 90:
            m[e == i] = 0
    return cv2.GaussianBlur(m, (0, 0), bord).astype(np.float32)


def matiere(im):
    """Bois, pierres et feuilles vives ; ni les nuages, ni la canopée au loin."""
    lab = cv2.cvtColor(cv2.GaussianBlur(im[..., :3], (0, 0), .8).clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(int)
    m = ((lab[..., 1] > 131) & (lab[..., 0] < 236)) | (lab[..., 2] > 174) | ((lab[..., 0] < 92) & (lab[..., 1] > 118))
    return cv2.morphologyEx(m.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))


def bouche_trous(m, bord):
    """Garde comme vide seulement ce qui touche le bord donné."""
    vide = (m < 128).astype(np.uint8)
    _, e = cv2.connectedComponents(vide, connectivity=4)
    ouverts = np.setdiff1d(np.unique(e[bord]), [0])
    return np.where(np.isin(e, ouverts) & (vide > 0), 0, 255).astype(np.uint8)


# Clôture, pierres et buissons : dans la vignette, cette bande suit le plan du sol, elle y est donc peinte.
f = cv2.resize(rgba(0, 108, 915, 165), (1830, 114), interpolation=cv2.INTER_CUBIC).clip(0, 255)
masque = matiere(f)
masque[100:] = 255
# Les pierres se referment, l'air entre les barreaux reste ouvert.
bas_ = bouche_trous(masque[44:], np.s_[0:1, :])
masque[44:] = np.maximum(masque[44:], bas_)
f[..., 3] = adoucit(masque)
png('cloture', cv2.resize(f, (1373, 86), interpolation=cv2.INTER_AREA))
plat('ground', 'cloture', 'cloture', 0, 108, 915, 165, -2, coupes=(3, 1))
plat('ground', 'cloture-gauche', 'cloture', 0, 108, 915, 165, -4, miroir=monde(0, 0)[0], coupes=(3, 1))


def frange(im):
    """Du bord intérieur jusqu'à la dernière feuille nette de chaque ligne."""
    g = cv2.cvtColor(im[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    net = cv2.GaussianBlur(np.abs(cv2.Laplacian(g, cv2.CV_32F)), (0, 0), 1.2) > 5.5
    fin = np.array([np.flatnonzero(r)[-1] if r.any() else 0 for r in net], np.float32)
    fin = np.minimum(cv2.blur(fin[:, None], (1, 3))[:, 0], 104)
    return np.where(np.arange(im.shape[1])[None] < fin[:, None], 255, 0).astype(np.uint8)


d = cv2.resize(rgba(900, 160, 962, H), (124, 980), interpolation=cv2.INTER_CUBIC).clip(0, 255)
d[..., 3] = adoucit(frange(d))
png('frange', d, 128)
plat('ground', 'frange-droite', 'frange', 900, 160, 962, H, -4, coupes=(1, 2))
plat('ground', 'frange-gauche', 'frange', 900, 160, 962, H, -4, miroir=(monde(912, 0)[0] + monde(0, 0)[0]) / 2, coupes=(1, 2))
b = cv2.resize(rgba(0, 620, 915, H), (1373, 45), interpolation=cv2.INTER_AREA)
b[..., 3] = adoucit(bouche_trous(np.maximum(matiere(b), np.where(np.arange(45)[:, None] < 14, 255, 0).astype(np.uint8)), np.s_[-1:, :]))
png('racines', b, 160)
plat('ground', 'racines', 'racines', 0, 620, 915, H, -6, coupes=(3, 1))
# Sous le bord avant, un tapis de feuilles tombe vers la canopée : celles de la frange, retournées.
xd, zf = monde(912, 636)
xg = monde(0, 636)[0]
for i in range(5):
    a, b_ = xg - 500 + i * (xd - xg + 1000) / 5, xg - 500 + (i + 1) * (xd - xg + 1000) / 5
    for j, (h0, h1, z_) in enumerate([(-1500, -520, zf + 340), (-900, 10, zf + 60)]):
        q = [(a, h0, z_), (b_, h0, z_), (b_, h1, z_ - 60), (a, h1, z_ - 60)]
        # Le bord intérieur de la frange (u = 0) est en haut ; les pointes des feuilles pendent.
        v0, v1 = (i % 2) * .5, (i % 2) * .5 + .5
        s.quad('terrain' if j == 0 else 'ground', f'chute-{j}-{i}', 'frange', q, [(.92, v0), (.92, v1), (.1, v1), (.1, v0)])

# --- Branches et feuilles de la vignette, floues comme dans le jeu ----------------------------------------------
v = np.asarray(Image.open(vue.image).convert('RGBA'), np.float32)


def extrait(nom, boite, contour, z, calque, couleurs=22, trous=(), axes=(), decale=(), fondu=0):
    """Redessine un morceau de la vignette dans son contour et le dresse à la profondeur z."""
    x0, y0, x1, y1 = boite
    im = redessine(v[y0:y1, x0:x1], couleurs, ((x1 - x0) * 3, (y1 - y0) * 3), douceur=.9, flou=.8)
    m = np.zeros(im.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.round((np.array(contour, float) - [x0, y0]) * 3).astype(np.int32)], 255, cv2.LINE_AA)
    for t in trous:
        cv2.fillPoly(m, [np.round((np.array(t, float) - [x0, y0]) * 3).astype(np.int32)], 0, cv2.LINE_AA)
    im[..., 3] = cv2.GaussianBlur(m, (0, 0), 2.4)
    if fondu:
        # Le haut de la vignette coupe la branche : elle s'efface au lieu de finir net.
        im[..., 3] *= np.clip(np.arange(im.shape[0]) / (fondu * 3), 0, 1)[:, None]
    png(nom, im, 128)
    # Hors du cadre de la vignette, le même morceau revient en miroir sur les côtés.
    bords = [(x0, x1, False)] + [(2 * axe - x1, 2 * axe - x0, True) for axe in axes] + [(x0 + d_, x1 + d_, False) for d_ in decale]
    for i, (a, b_, r) in enumerate(bords):
        u = (1, 0) if r else (0, 1)
        s.quad(calque, f'{nom}-{i}', nom, [vue.plan(a, y1, 'z', z), vue.plan(b_, y1, 'z', z), vue.plan(b_, y0, 'z', z), vue.plan(a, y0, 'z', z)],
               [(u[0], 0), (u[1], 0), (u[1], 1), (u[0], 1)])


BRANCHE = [(170, 430), (178, 414), (232, 404), (226, 388), (236, 384), (246, 394), (262, 402), (330, 402), (366, 400), (374, 392), (384, 394), (400, 390),
           (440, 382), (444, 366), (456, 358), (468, 360), (468, 376), (466, 382), (496, 380), (504, 372), (516, 374), (516, 380), (540, 378), (572, 376),
           (590, 366), (622, 352), (640, 352), (640, 430)]
extrait('branche-avant', (168, 350, 638, 428), BRANCHE, -2900, 'scenery', 26, axes=(638,))
FEUILLES = [(0, 430), (0, 346), (20, 338), (46, 330), (40, 352), (72, 350), (100, 352), (140, 352), (196, 350), (214, 352), (206, 366), (190, 380), (178, 392),
            (216, 380), (208, 394), (190, 410), (232, 404), (256, 404), (238, 430)]
extrait('feuilles-avant', (2, 328, 262, 428), FEUILLES, -2900, 'scenery', 20, axes=(2,))
ARRIERE = [(0, 52), (400, 52), (400, 62), (370, 64), (300, 70), (282, 78), (262, 80), (208, 88), (206, 112), (190, 120), (182, 104), (182, 92), (152, 96),
           (144, 102), (134, 100), (134, 94), (108, 90), (82, 96), (60, 100), (40, 88), (22, 82), (0, 74)]
extrait('branche-arriere', (2, 54, 400, 122), ARRIERE, 2900, 'terrain', 26, axes=(320, 2), decale=(636, -636), fondu=22)

if __name__ == '__main__':
    print(s.ecrit('fan_foret'))

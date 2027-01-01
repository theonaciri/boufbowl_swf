"""Construit le stade de Kara : plateau de pierre craquelée au-dessus de l'eau.

Trois sources : le fond tactique d'origine pour le dessus du plateau, les mosaïques tirées de
l'ouverture filmée (`kara_mosaiques.py`) pour la toile de fond, le chemin de dalles et les
blocs, et les éléments redessinés pour le ciel et la falaise.
"""
import cv2
import numpy as np
from PIL import Image

from tools.stadium_review.cuisson import (
    bouche,
    deplie,
    ecrit,
    grille,
    lit,
    melange,
    preleve,
    redessine,
)
from tools.stadium_review.kara_mosaiques import BG, FALAISE, SOMMETS, SORTIE, pan, quads
from tools.stadium_review.modele import Stade
from tools.stadium_review.vues import ATELIER, Vue

ICI = ATELIER / 'crea/3-kara'
T = ICI / 'textures'
vue = Vue('3-kara', 'ensemble')
s = Stade()


def png(nom, im, couleurs=200):
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), 'RGBA').quantize(
        couleurs, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / f'{nom}.png', optimize=True)
    return s.image(nom, T / f'{nom}.png')


# --- Toile de fond : trois pans dépliés de l'ouverture, les deux autres en miroir --------------------------
t = np.concatenate([lit(SORTIE / f'toile-{k}.png') for k in (1, 2, 3)], 1)
# Images prises pendant un fondu au noir : à écarter.
gris = (t[..., :3].max(-1) < 125) & (t[..., 1] >= t[..., 0] - 4)
t[cv2.dilate(gris.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
t[..., 3] = cv2.erode((t[..., 3] > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) * 255
H, W = t.shape[:2]
# Rangées isolées sous la partie couverte.
t[t[..., 3].mean(1) < 1] = 0
plein = t[..., 3] > 0
for y in range(H):
    vus = np.flatnonzero(plein[y])
    if not len(vus):
        continue
    a, b = vus[0], vus[-1]
    # Au-delà des bords vus, les rochers se prolongent en miroir.
    g = np.arange(a)
    t[y, g] = t[y, np.minimum(2 * a - g, b)]
    d = np.arange(b + 1, W)
    t[y, d] = t[y, np.maximum(2 * b - d, a)]
trou = t[..., 3] < 128
bas = np.flatnonzero((~trou).mean(1) > .25)[-1]
# Derrière les deux blocs, invisible d'où qu'on regarde : nuages repris juste à côté.
for y in range(H):
    vides = np.flatnonzero(trou[y])
    if len(vides) and y < bas:
        src = vides + 150
        src = np.where((src < W) & ~trou[y, np.minimum(src, W - 1)], src, np.maximum(vides - 150, 0))
        ok = ~trou[y, src]
        t[y, vides[ok]] = t[y, src[ok]]
t = bouche(t)
# Sous la mosaïque, le ciel s'éclaircit jusqu'au blanc bleuté des nuages.
k = np.clip((np.arange(H) - bas + 60) / 200, 0, 1)[:, None, None]
t[..., :3] = t[..., :3] * (1 - k) + np.array([196, 236, 248]) * k
flou = cv2.GaussianBlur(t[..., :3], (0, 0), 7)
m = cv2.GaussianBlur(trou.astype(np.float32), (0, 0), 5)[..., None]
t[..., :3] = t[..., :3] * (1 - m) + flou * m
peint = redessine(t, couleurs=110, taille=(2124, 1800), douceur=.8, flou=1.3)
# Ciel, tour et canyons : la version redessinée, sans les rayons, là où l'ouverture la montre.
C = ICI / 'couches'
paysage, nuages = lit(C / 'paysage.png'), lit(C / 'nuages.png')
a = nuages[..., 3:] / 255
paysage[..., :3] = paysage[..., :3] * (1 - a) + nuages[..., :3] * a
paysage = cv2.resize(paysage, (2044, 700), interpolation=cv2.INTER_AREA)
P = np.concatenate([pan(k, 20) for k in (1, 2, 3)], 1)
P = cv2.resize(P.astype(np.float32), (2124, 1800), interpolation=cv2.INTER_LINEAR)
p = vue.px(P)
# Le plateau et les blocs cachent le bas de la capture : on ne garde que le haut.
dessus = preleve(paysage, p[..., 0] / 1022, 1 - p[..., 1] / 350)
# Entre les blocs et les orgues, la capture dégage aussi le bas de la tour.
bas_capture = np.where((p[..., 0] > 318) & (p[..., 0] < 730), 334, 246)
dessus[(p[..., 1] > bas_capture) | (p[..., 1] < 2) | (p[..., 0] < 4) | (p[..., 0] > 1018)] = 0
peint = melange(peint, dessus, 46)
# Au-dessus de la capture, le même ciel.
haut = np.flatnonzero((dessus[..., 3] > 200).mean(1) > .3)[0] + 4
ciel = cv2.GaussianBlur(peint[haut:haut + 40, :, :3].mean(0, keepdims=True), (0, 0), 90)
k = np.clip((haut + 26 - np.arange(1800)) / 26, 0, 1)[:, None, None]
peint[..., :3] = peint[..., :3] * (1 - k) + ciel * k
peint = peint[:1500]                                          # de y = 6500 à y = -13500
s.image('toile', ecrit(cv2.resize(peint, (2048, 1446), interpolation=cv2.INTER_AREA), T / 'toile.jpg', 84))
Y1, Y0 = 6500, -13500
tour = [(np.hypot(*SOMMETS[0]) * np.cos(np.radians(g)), np.hypot(*SOMMETS[0]) * np.sin(np.radians(g))) for g in range(195, -16, -30)]
for k in range(7):
    (xa, za), (xb, zb) = tour[k], tour[k + 1]
    # Trois pans vus au milieu ; vers l'extérieur, les mêmes retournés.
    i = {0: 3, 1: 2, 2: 2, 3: 3, 4: 4, 5: 4, 6: 3}[k] - 2
    u0, u1 = (i / 3, (i + 1) / 3) if k in (2, 3, 4) else ((i + 1) / 3, i / 3)
    q = [(xa, Y0, za), (xb, Y0, zb), (xb, Y1, zb), (xa, Y1, za)]
    s.quad('environment', f'toile-{k}', 'toile', q, [(u0, .003), (u1, .003), (u1, .997), (u0, .997)], coupes=(1, 2))
large = np.zeros((32, 8, 4), np.float32)
large[:] = [196, 236, 248, 255]
s.image('large', ecrit(large, T / 'large.png'))
s.quad('environment', 'large', 'large', [(-20000, Y0 + 60, -9000), (20000, Y0 + 60, -9000), (20000, Y0 + 60, 18000), (-20000, Y0 + 60, 18000)],
       [(.1, .1), (.9, .1), (.9, .9), (.1, .9)], coupes=(3, 3))
rayons = cv2.resize(lit(C / 'rayons.png'), (1022, 350), interpolation=cv2.INTER_AREA)
x0, x1 = 150, 740
r = rayons[:250, x0:x1].copy()
r[..., 3] *= np.clip((250 - np.arange(250)) / 60, 0, 1)[:, None]
r[..., 3] *= np.clip((x1 - x0 - np.arange(x1 - x0)) / 40, 0, 1)[None]
png('rayons', r, 64)
zr = 9000
s.quad('environment', 'rayons', 'rayons', [vue.plan(x0, 250, 'z', zr), vue.plan(x1, 250, 'z', zr), vue.plan(x1, 0, 'z', zr), vue.plan(x0, 0, 'z', zr)])

# --- Blocs taillés, aux dimensions triangulées --------------------------------------------------------------------
faces = quads()
for bloc, noms in (('bg', ('bg-cote', 'bg-pied', 'bg-face')), ('bd', ('bd-cote', 'bd-face', 'bd-dessus'))):
    morceaux = []
    for nom in noms:
        im = lit(SORTIE / f'{nom}.png')
        im = cv2.resize(im, (160, 210), interpolation=cv2.INTER_AREA)
        # Seule la pierre compte : ni le ciel qui dépasse, ni la falaise devant.
        c = im[..., :3]
        pierre = (c[..., 0] > c[..., 2] + 45) & (c[..., 0] > 135) & (im[..., 3] > 200)
        pierre = cv2.erode(pierre.astype(np.uint8), np.ones((5, 5), np.uint8))
        limite = {'bg-face': 118, 'bg-cote': 128, 'bg-pied': 92, 'bd-face': 62, 'bd-cote': 110}.get(nom, 210)
        pierre[limite:] = 0
        im[..., 3] = pierre * 255
        morceaux.append(redessine(bouche(im), couleurs=14, taille=(320, 420), douceur=1.4, flou=1.2))
    s.image(bloc, ecrit(np.concatenate(morceaux, 1), T / f'{bloc}.jpg', 90))
    pts, uv, tri = [], [], []
    for i, nom in enumerate(noms):
        n = len(pts)
        pts += faces[nom]
        u0, u1 = i / 3 + .004, (i + 1) / 3 - .004
        uv += [(u0, .004), (u1, .004), (u1, .996), (u0, .996)]
        tri += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    if bloc == 'bg':
        # Le haut penche vers l'avant : une seule facette, dans l'ombre.
        n = len(pts)
        pts += [BG['tl'], BG['ar'], BG['tf']]
        uv += [(2 / 3 + .02, .93), (.99, .90), (.97, .985)]
        tri += [(n, n + 1, n + 2)]
    s.maille('terrain', bloc, bloc, pts, uv, tri)

# --- Falaise ----------------------------------------------------------------------------------------------------------
f = deplie(vue, 'contour--falaise', grille(FALAISE, (1600, 640)))
m = lit(SORTIE / 'falaise.png')
m = cv2.resize(m, (1600, 640), interpolation=cv2.INTER_CUBIC)
vide = f[..., 3] < 40
c = m[..., :3]
roche = (c[..., 0] > c[..., 2] + 25) & (m[..., 3] > 200)
# Le bas de la falaise n'apparaît jamais : la roche se poursuit en s'assombrissant.
fin = np.array([np.flatnonzero(col > 200)[-1] if (col > 200).any() else 0 for col in f[..., 3].T])
lignes = np.arange(640)[:, None]
for x in range(1600):
    if fin[x] > 60:
        n = 640 - fin[x]
        source = np.clip(fin[x] - np.arange(n) - 4, 40, None)
        f[fin[x]:, x] = f[source, x]
k = np.clip((lignes - 300) / 340, 0, 1)[..., None]
f[..., :3] = f[..., :3] * (1 - .6 * k) + np.array([86, 150, 176]) * .6 * k
png('falaise', cv2.resize(f, (1280, 512), interpolation=cv2.INTER_AREA), 255)
s.quad('terrain', 'falaise', 'falaise', FALAISE, coupes=(4, 2))
cote = lit(C / 'falaise-repetable.png')
cote = bouche(cv2.resize(cote, (1024, 270), interpolation=cv2.INTER_AREA))
s.image('falaise-cote', ecrit(cote, T / 'falaise-cote.jpg', 85))
s.quad('terrain', 'falaise-gauche', 'falaise-cote', [(-3000, -3000, 1500), (-3000, -3000, -1200), (-3620, 0, -1900), (-3620, 0, 1900)], coupes=(2, 1), double=False)
s.quad('terrain', 'falaise-droite', 'falaise-cote', [(2920, -3000, -1200), (2920, -3000, 1500), (3620, 0, 1900), (3620, 0, -1900)], coupes=(2, 1), double=False)

sombre_ = np.zeros((8, 8, 4), np.float32)
sombre_[:] = [44, 20, 17, 255]
s.image('dessous', ecrit(sombre_, T / 'dessous.png'))
s.quad('terrain', 'dessous', 'dessous', [(-3700, -45, -2060), (3660, -45, -2060), (3660, -45, -1500), (-3700, -45, -1500)], coupes=(2, 1))

# --- Plateau : fond tactique au centre, contour cassé et chemin de dalles -----------------------------------------------
fond, monde = s.fond_tactique('kara')
A = np.asarray(fond, np.float32)
XA, XB, ZA, ZB = -4400, 4400, -4200, 2300
w, h = 1760, 1300
sol = redessine(lit(SORTIE / 'sol.png'), couleurs=48, taille=(w, h), douceur=.8, flou=.7)
vu = cv2.resize(lit(SORTIE / 'sol.png')[..., 3], (w, h)) > 200
# Pixels du fond tactique correspondant à chaque point.
(xo, zo), (xu, zu) = monde(0, 0), monde(1, 1)
gx, gz = np.meshgrid(XA + (np.arange(w) + .5) / w * (XB - XA), ZB - (np.arange(h) + .5) / h * (ZB - ZA))
tac = preleve(np.dstack([A, np.full(A.shape[:2], 255, np.float32)]), (gx - xo) / (xu - xo) / A.shape[1], 1 - (gz - zo) / (zu - zo) / A.shape[0])
dans = tac[..., 3] > 250
bord = np.clip(cv2.distanceTransform(dans.astype(np.uint8), cv2.DIST_L2, 5) / 8, 0, 1)[..., None]
sol[..., :3] = sol[..., :3] * (1 - bord) + tac[..., :3] * bord


def pierre(im):
    c = im[..., :3]
    return ((c[..., 0] > c[..., 2] + 38) & (c[..., 0] > c[..., 1] + 14)) | (c.max(-1) < 95) | ((c[..., 2] > 150) & (c[..., 0] < 175) & (c[..., 1] < 175))


m = np.zeros((h, w), np.uint8)
utile = (gx > -4080) & (gx < 4060) & (gz > -2110) & (gz < 2175)
m[utile & pierre(sol) & (vu | dans)] = 1
# Devant, le liseré de pierres s'arrête où commence la falaise sombre.
sombre = cv2.GaussianBlur(sol[..., :3].max(-1), (0, 0), 2) < 150
m[sombre & (gz < -1960)] = 0
# Derrière, les blocs touchent le bord : le fond tactique donne la limite.
m[(gz > 1990) & ~dans] = 0
CHEMIN = [(815, 868), (1000, 868), (990, 940), (1000, 1010), (996, 1060), (975, 1100), (966, 1100), (838, 1100), (822, 1090), (834, 1050), (826, 980), (836, 930)]
cv2.fillPoly(m, [np.array(CHEMIN, np.int32)], 1)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n, e, st, _ = cv2.connectedComponentsWithStats(m)
m = np.where(e == 1 + st[1:, 4].argmax(), 1, 0).astype(np.uint8)
inv, e, st, _ = cv2.connectedComponentsWithStats(1 - m)
for i in range(1, inv):
    if st[i, 4] < 3000:
        m[e == i] = 1
# Les interstices refermés prennent la couleur des pierres voisines, pas celle du ciel.
propre = sol.copy()
propre[..., 3] = cv2.erode(pierre(sol).astype(np.uint8), np.ones((3, 3), np.uint8)) * 255
sol[..., :3] = np.where(propre[..., 3:] > 0, sol[..., :3], bouche(propre)[..., :3])
sol[..., 3] = cv2.GaussianBlur(m * 255, (0, 0), .8)
# Centre opaque, en JPEG ; couronne découpée, en PNG.
x0, x1, z0, z1 = -3440, 3420, -1690, 1730
cx0, cx1 = (int(round((v - XA) / (XB - XA) * w)) for v in (x0, x1))
cy0, cy1 = (int(round((ZB - v) / (ZB - ZA) * h)) for v in (z1, z0))
centre = cv2.resize(A[int((z1 - zo) / (zu - zo)):int((z0 - zo) / (zu - zo)) + 1, int((x0 - xo) / (xu - xo)):int((x1 - xo) / (xu - xo)) + 1], (1372, 684), interpolation=cv2.INTER_CUBIC)
s.image('aire-de-jeu', ecrit(np.dstack([centre, np.full(centre.shape[:2], 255, np.float32)]), T / 'aire-de-jeu.jpg', 90))
couronne = sol[:1110].copy()
couronne[cy0 + 3:cy1 - 3, cx0 + 3:cx1 - 3] = 0
png('couronne', couronne, 220)
zc = ZB - 1110 / h * (ZB - ZA)


def bande(nom, a0, b0, a1, b1, coupes):
    """Un côté de la couronne ; les quatre côtés laissent le centre libre, que rien ne recouvre."""
    q = [(XA + a / w * (XB - XA), 0, ZB - b / h * (ZB - ZA)) for a, b in ((a0, b1), (a1, b1), (a1, b0), (a0, b0))]
    s.quad('ground', nom, 'couronne', q, [(a / w, 1 - b / 1110) for a, b in ((a0, b1), (a1, b1), (a1, b0), (a0, b0))], coupes=coupes)


s.quad('ground', 'aire-de-jeu', 'aire-de-jeu', [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], coupes=(3, 2))
bande('bord-fond', 50, 0, 1710, cy0 + 3, (3, 1))
bande('bord-gauche', 50, cy0 + 3, cx0 + 3, cy1 - 3, (1, 2))
bande('bord-droit', cx1 - 3, cy0 + 3, 1710, cy1 - 3, (1, 2))
bande('bord-avant', 50, cy1 - 3, 1710, 868, (3, 1))
bande('chemin', 790, 868, 1010, 1110, (1, 1))

if __name__ == '__main__':
    print(s.ecrit('fan_kara'))

"""Construit Frigost : la banquise du fond tactique, devant la montagne et les flocons géants.

Le fond tactique d'origine donne en haute définition la glace, la neige et les glaçons. La
vignette d'un match (480 x 360) place la montagne, les sapins de glace, la stèle et les
flocons du fond ; ils sont redessinés à la main, car l'image est trop petite pour un relevé.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

from tools.stadium_review.cuisson import ecrit
from tools.stadium_review.modele import Stade
from tools.stadium_review.vues import ATELIER, Vue

T = ATELIER / 'crea/4-frigost/textures'
vue = Vue('4-frigost', 'gameplay')
s = Stade()
fond, monde = s.fond_tactique('frigost')
A = np.asarray(fond, np.float32)
H, W = A.shape[:2]
MER = np.array([98, 160, 226])


def rgba(x0, y0, x1, y1):
    return np.dstack([A[y0:y1, x0:x1], np.full((y1 - y0, x1 - x0), 255, np.float32)])


def png(nom, im, couleurs=128):
    if not isinstance(im, Image.Image):
        im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), 'RGBA')
    im.quantize(couleurs, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / f'{nom}.png', optimize=True)
    return s.image(nom, T / f'{nom}.png')


def pose(calque, nom, image, x0, y0, x1, y1, y=0.0, miroir=None, coupes=(1, 1)):
    (xa, za), (xb, zb) = monde(x0, y1), monde(x1, y0)
    q = [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)]
    if miroir is not None:
        q = [(2 * miroir - a, b, c) for a, b, c in q]
    s.quad(calque, nom, image, q, coupes=coupes)


def sans_mer(im, bord=1.0):
    """La mer unie du fond tactique devient transparente, seulement là où elle touche le bord."""
    loin = np.abs(im[..., :3] - MER).max(-1) > 16
    n, e = cv2.connectedComponents((~loin).astype(np.uint8), connectivity=4)
    b = np.unique(np.r_[e[0], e[-1], e[:, 0], e[:, -1]])
    im = im.copy()
    im[..., 3] = cv2.GaussianBlur(np.where(np.isin(e, b[b > 0]), 0, 255).astype(np.uint8), (0, 0), bord)
    return im


# --- Mer et ciel ------------------------------------------------------------------------------------------
BM = -700
CIEL = np.array([6, 118, 240])
mer = np.zeros((256, 16, 4), np.float32)
# Du bleu du fond tactique, autour de la banquise, au bleu vif que montre la vignette derrière elle.
prof = np.linspace(20000, -9000, 256)[:, None, None]
k = np.clip((prof - 1500) / 1700, 0, 1)
mer[..., :3] = MER * (1 - k) + CIEL * k
mer[..., 3] = 255
s.image('mer', ecrit(mer, T / 'mer.png'))
# Le jeu écarte un triangle qui passe derrière la caméra : la mer est découpée finement devant.
for nom, z0, z1, n in (('mer-avant', -9500, -1500, (8, 4)), ('mer-fond', -1500, 20000, (4, 4))):
    v0, v1 = ((z + 9000) / 29000 * .98 + .01 for z in (max(z0, -9000), z1))
    s.quad('environment', nom, 'mer', [(-22000, BM, z0), (22000, BM, z0), (22000, BM, z1), (-22000, BM, z1)], [(.1, v0), (.9, v0), (.9, v1), (.1, v1)], coupes=n)
ciel = np.zeros((512, 1024, 4), np.float32)
yy, xx = np.mgrid[:512, :1024]
k = np.clip(yy / 420, 0, 1)[..., None]
ciel[..., :3] = np.array([0, 70, 205]) * (1 - k) + np.array([6, 118, 240]) * k
# Bandes claires inclinées, comme derrière les flocons de la vignette.
onde = np.zeros((512, 1024), np.float32)
for a, l, f in ((.34, 90, .10), (.71, 150, .08), (.12, 60, .07), (.9, 70, .09)):
    onde += f * np.exp(-(((xx - 1024 * a) * .92 + (yy - 256) * .5) / l) ** 2)
ciel[..., :3] += (np.array([120, 200, 255]) - ciel[..., :3]) * (onde * 3.2).clip(0, .55)[..., None]
k = np.clip((yy - 400) / 112, 0, 1)[..., None]
ciel[..., :3] = ciel[..., :3] * (1 - k) + CIEL * k
ciel[..., 3] = 255
s.image('ciel', ecrit(ciel, T / 'ciel.jpg', 86))
R, HC = 19500, 11500
ang = np.radians(np.arange(-15, 200, 30))
for i in range(len(ang) - 1):
    a, b = ang[i + 1], ang[i]
    u = (0, 1) if i % 2 else (1, 0)
    s.quad('environment', f'ciel-{i}', 'ciel', [(R * np.cos(a), BM - 30, R * np.sin(a)), (R * np.cos(b), BM - 30, R * np.sin(b)),
                                                (R * np.cos(b), HC, R * np.sin(b)), (R * np.cos(a), HC, R * np.sin(a))],
           [(u[0], .01), (u[1], .01), (u[1], .99), (u[0], .99)])

# --- Banquise : le fond tactique entier, neige et glaçons compris --------------------------------------------
s.image('aire-de-jeu', ecrit(rgba(0, 165, 905, 631), T / 'aire-de-jeu.jpg', 90))
pose('ground', 'glace', 'aire-de-jeu', 0, 165, 905, 631, coupes=(3, 2))
centre = (monde(904, 0)[0] + monde(4, 0)[0]) / 2
png('neige-fond', sans_mer(rgba(0, 95, W, 166)))
pose('ground', 'neige-fond', 'neige-fond', 0, 95, W, 166, -3, coupes=(3, 1))
d = sans_mer(rgba(904, 118, W, H))
png('neige-droite', d)
pose('ground', 'neige-droite', 'neige-droite', 904, 118, W, H, -4, coupes=(1, 2))
pose('ground', 'neige-gauche', 'neige-droite', 904, 118, W, H, -4, miroir=centre, coupes=(1, 2))
neige = np.zeros((64, 64, 4), np.float32)
neige[:] = [255, 255, 255, 255]
k = np.clip((np.arange(64) - 34) / 30, 0, 1)[:, None, None]
neige[..., :3] = np.array([255, 255, 255]) * (1 - k) + np.array([206, 236, 250]) * k
s.image('neige', ecrit(neige, T / 'neige.png'))
# Devant, un bourrelet de neige puis la tranche de glace qui plonge dans l'eau.
xg, xd = monde(-52, 0)[0], monde(955, 0)[0]
za = monde(0, 630)[1]
s.quad('ground', 'neige-avant', 'neige', [(xg, -30, za - 620), (xd, -30, za - 620), (xd, 0, za + 6), (xg, 0, za + 6)],
       [(0, .5), (1, .5), (1, .99), (0, .99)], coupes=(3, 1))
bord = np.zeros((96, 512, 4), np.float32)
yy, xx = np.mgrid[:96, :512]
pas = 9 * np.sin(xx / 21) + 6 * np.sin(xx / 8.5 + 1) + 5 * np.sin(xx / 47)
facette = ((np.floor((xx + yy * .5) / 37) + np.floor((xx - yy * .4) / 58)) % 3)[..., None]
bord[..., :3] = np.array([146, 212, 246]) - facette * np.array([28, 24, 14])
bord[..., :3] = np.where((yy < 26 + pas)[..., None], [252, 254, 255], bord[..., :3])
k = np.clip((yy - 62) / 34, 0, 1)[..., None]
bord[..., :3] = bord[..., :3] * (1 - k) + MER * k
bord[..., 3] = 255
s.image('tranche', ecrit(cv2.GaussianBlur(bord, (0, 0), .8), T / 'tranche.jpg', 88))
zb = monde(0, 110)[1]
s.quad('terrain', 'tranche-avant', 'tranche', [(xg + 160, BM, za - 480), (xd - 160, BM, za - 480), (xd, -28, za - 620), (xg, -28, za - 620)],
       [(0, .01), (1, .01), (1, .99), (0, .99)], coupes=(3, 1))


# --- Glaçons à la dérive : ceux du fond tactique -----------------------------------------------------------------
def glacon(nom, x0, y0, x1, y1):
    im = sans_mer(rgba(x0, y0, x1, y1))
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    n, e, st, _ = cv2.connectedComponentsWithStats((im[..., 3] > 128).astype(np.uint8))
    if n > 1:
        im[..., 3] = np.where(e == 1 + st[1:, 4].argmax(), im[..., 3], 0)
    return png(nom, im, 64)


for nom, b in {'glacon-a': (14, 40, 84, 130), 'glacon-b': (590, 42, 646, 104), 'glacon-c': (692, 30, 728, 74), 'glacon-d': (1000, 510, 1072, 594)}.items():
    glacon(nom, *b)
for i, (nom, x, z, l) in enumerate([('glacon-a', -5400, 3300, 620), ('glacon-b', 1500, 3900, 560), ('glacon-c', 2700, 4300, 380), ('glacon-a', 5600, 5200, 760),
                                    ('glacon-d', 5300, -900, 640), ('glacon-b', -5600, -600, 560), ('glacon-c', -3300, 4700, 380), ('glacon-d', -5200, -2700, 560),
                                    ('glacon-a', 5400, -3000, 560)]):
    w, h = s.taille(nom)
    s.affiche('terrain', f'derive-{i}', nom, x, z, l * h / w, y=BM - l * h / w * .45)

# --- Fond : montagne, sapins, stèle et flocons, à leur place dans la vignette ---------------------------------------
K = 4


def toile(w, h):
    im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0))
    d_ = ImageDraw.Draw(im)
    return im, lambda pts, c: d_.polygon([(x * K, y * K) for x, y in pts], fill=c)


def fini(nom, im, couleurs=96):
    return png(nom, im.resize((im.width // K, im.height // K), Image.LANCZOS), couleurs)


im, p = toile(512, 320)
p([(0, 320), (0, 150), (70, 40), (150, 12), (230, 70), (300, 150), (400, 235), (512, 320)], (14, 82, 128, 255))
p([(150, 12), (230, 70), (300, 150), (400, 235), (512, 320), (330, 320), (250, 230), (210, 130)], (10, 104, 158, 255))
p([(120, 320), (150, 200), (205, 150), (262, 190), (330, 320)], (246, 252, 255, 255))
p([(262, 190), (330, 320), (420, 320), (320, 215)], (120, 178, 226, 255))
p([(70, 40), (150, 12), (190, 40), (150, 70), (132, 120), (100, 80), (60, 110)], (238, 248, 255, 255))
p([(150, 12), (190, 40), (176, 62), (150, 70)], (190, 222, 246, 255))
p([(0, 230), (40, 180), (80, 260), (110, 320), (0, 320)], (226, 242, 252, 255))
fini('montagne', im)
im, p = toile(160, 176)
p([(0, 176), (40, 84), (74, 0), (118, 78), (160, 176)], (34, 120, 208, 255))
p([(74, 0), (118, 78), (92, 96), (74, 74), (52, 98), (40, 84)], (240, 249, 255, 255))
p([(74, 74), (92, 96), (108, 176), (60, 176)], (22, 96, 186, 255))
p([(0, 176), (24, 118), (60, 176)], (76, 152, 226, 255))
fini('pic', im, 64)
im, p = toile(220, 400)
for x, w_, h_, c in ((52, 46, 300, (10, 78, 190)), (112, 62, 392, (16, 104, 214)), (168, 48, 330, (8, 66, 170))):
    for j in range(6):
        y0, l = 400 - h_ + j * h_ / 7.5, w_ * (.32 + j * .15)
        p([(x, y0 - 8), (x + l, y0 + h_ / 3.4), (x + l * .45, y0 + h_ / 4.6), (x + l * .2, y0 + h_ / 2.9), (x - l * .25, y0 + h_ / 4.4), (x - l * .5, y0 + h_ / 2.9), (x - l, y0 + h_ / 3.8)], (*c, 255))
        p([(x, y0 - 8), (x + l * .5, y0 + h_ / 5.4), (x + l * .1, y0 + h_ / 7.5), (x - l * .35, y0 + h_ / 5)], (150 + 12 * j, 214 + 5 * j, 250, 255))
fini('sapins', im)
im, p = toile(200, 420)
p([(26, 420), (14, 210), (34, 70), (84, 8), (140, 20), (176, 110), (186, 260), (174, 420)], (222, 247, 250, 255))
p([(140, 20), (176, 110), (186, 260), (174, 420), (140, 420), (150, 210)], (90, 206, 216, 255))
p([(34, 70), (84, 8), (100, 40), (60, 120)], (250, 255, 255, 255))
p([(66, 60), (88, 52), (86, 112), (72, 122)], (38, 88, 82, 255))
p([(112, 52), (124, 56), (122, 104), (110, 98)], (52, 120, 112, 255))
fini('stele', im)


def flocon(nom, clair, sombre):
    im = Image.new('RGBA', (300 * K, 300 * K), (0, 0, 0, 0))
    d_ = ImageDraw.Draw(im)
    c = np.array([150, 150]) * K
    for couleur, l in ((sombre, 23), (clair, 17)):
        for a in np.radians(np.arange(0, 360, 60) + 30):
            u, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
            d_.line([tuple(c), tuple(c + u * 138 * K)], fill=couleur, width=l * K)
            for r_, b in ((62, 40), (98, 34)):
                for sg in (1, -1):
                    q = c + u * r_ * K
                    d_.line([tuple(q), tuple(q + (u * .62 + n * sg * .78) * b * K)], fill=couleur, width=(l - 4) * K)
        d_.regular_polygon((150 * K, 150 * K, (30 if l == 23 else 25) * K), 6, fill=couleur)
    fini(nom, im, 32)


flocon('flocon', (226, 246, 255, 255), (178, 222, 248, 255))


def carte(nom, image, x0, y0, x1, y1, z, calque='terrain'):
    s.quad(calque, nom, image, [vue.plan(x0, y1, 'z', z), vue.plan(x1, y1, 'z', z), vue.plan(x1, y0, 'z', z), vue.plan(x0, y0, 'z', z)])


# Congère derrière le terrain, à droite de la stèle.
b = np.zeros((96, 512, 4), np.float32)
yy, xx = np.mgrid[:96, :512]
t = xx / 511
crete = 8 + 34 * (1 - np.sin(np.pi * np.clip(t * 1.05, 0, 1)) ** .55) + 3 * np.sin(t * 19)
b[..., :3] = np.array([255, 255, 255]) - np.clip((yy - crete) / 74, 0, 1)[..., None] * np.array([30, 10, 2])
b[..., 3] = np.clip(yy - crete, 0, 1) * 255
png('congere', b, 48)


def dresse(nom, image, x0, y0, x1, y1):
    """Debout sur la neige : la profondeur vient du pied, lu dans la vignette."""
    carte(nom, image, x0, y0, x1, y1, max(1790, vue.sol((x0 + x1) / 2, y1)[2]))


for nom, image, *q in [('flocon-grand', 'flocon', 238, 38, 286, 86), ('flocon-petit', 'flocon', 210, 72, 229, 89), ('congere', 'congere', 188, 75, 345, 93),
                       ('montagne', 'montagne', 34, 36, 124, 94), ('stele', 'stele', 160, 42, 191, 93), ('flocon-stele', 'flocon', 158, 77, 188, 96),
                       ('pic', 'pic', 124, 79, 145, 101), ('sapins', 'sapins', 60, 64, 88, 104)]:
    dresse(nom, image, *q)
# À droite et sur les côtés, l'interface cache tout dans la vignette : l'aperçu du client prend le relais.
im, p = toile(200, 360)
p([(40, 360), (28, 120), (60, 70), (140, 70), (170, 130), (160, 360)], (34, 212, 222, 255))
p([(110, 90), (170, 130), (160, 360), (112, 360)], (36, 122, 128, 255))
p([(28, 130), (22, 60), (60, 14), (120, 6), (168, 34), (182, 120), (150, 104), (128, 132), (104, 104), (78, 134), (56, 108)], (252, 255, 255, 255))
p([(60, 134), (72, 134), (66, 230)], (24, 92, 96, 255))
p([(120, 140), (134, 140), (127, 262)], (22, 74, 80, 255))
fini('pilier', im)
im, p = toile(160, 330)
p([(24, 330), (10, 180), (40, 60), (70, 0), (96, 90), (128, 30), (146, 160), (120, 330)], (228, 252, 252, 255))
p([(24, 330), (10, 180), (40, 60), (52, 180), (48, 330)], (48, 222, 218, 255))
p([(96, 330), (112, 210), (146, 160), (120, 330)], (40, 132, 128, 255))
for x, y in ((62, 60), (84, 120), (108, 80), (130, 110)):
    p([(x - 5, y), (x + 5, y), (x + 1, y + 62)], (28, 74, 76, 255))
fini('main', im)
im, p = toile(80, 360)
p([(20, 360), (12, 150), (40, 0), (64, 160), (58, 360)], (238, 252, 255, 255))
p([(14, 190), (40, 120), (62, 190), (58, 330), (22, 330)], (52, 226, 232, 255))
p([(42, 124), (62, 190), (58, 330), (44, 330)], (36, 176, 190, 255))
fini('aiguille', im, 64)
for i, (nom, x, z, h_, y) in enumerate([('sapins', 2224, 1840, 928, 0), ('main', 1438, 2166, 1025, -20), ('main', 2886, 2300, 1381, -20), ('pilier', 3510, 2688, 900, -60), ('aiguille', 3533, 4742, 1453, BM),
                                        ('aiguille', -4613, 2314, 1353, -60), ('pilier', -4550, 300, 1500, -60), ('pilier', -4380, -1379, 1250, -60), ('aiguille', -4800, -2100, 1000, -60),
                                        ('pilier', 4700, 900, 1100, -60), ('main', 4650, -500, 900, -60), ('aiguille', 4800, 1900, 1200, -60)]):
    s.affiche('terrain' if z > 1700 else 'ground', f'cote-{i}', nom, x, z, h_, y=y)
# Plaine de neige au-delà du bassin.
b = np.zeros((96, 1024, 4), np.float32)
yy, xx = np.mgrid[:96, :1024]
b[..., :3] = np.array([232, 250, 255]) - (np.sin(yy / 5 + 2 * np.sin(xx / 90)) > .72)[..., None] * np.array([34, 10, 0])
b[..., 3] = np.clip(yy - 9 - 5 * np.sin(xx / 1024 * 6 * np.pi), 0, 1) * np.clip(88 - yy + 4 * np.sin(xx / 1024 * 14 * np.pi), 0, 1) * 255
png('plaine', cv2.GaussianBlur(b, (0, 0), .7), 64)
s.quad('terrain', 'plaine', 'plaine', [(-11000, BM + 5, 5600), (11000, BM + 5, 5600), (11000, BM + 5, 9200), (-11000, BM + 5, 9200)], coupes=(2, 1))

if __name__ == '__main__':
    print(s.ecrit('fan_frigost'))

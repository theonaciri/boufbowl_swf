"""Construit Saint-Ballotin : la mare du fond tactique, ses murs de cubes et ses ballotins.

Le sol et les nuages viennent du fond tactique d'origine. L'aperçu de 360 x 220 du client montre
les murs de cubes à visage, les nénuphars, les ballotins et les fleurs géantes : leur place est
mesurée au sol, leur dessin est refait à la main. Le côté droit est celui de gauche, retourné.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

from tools.stadium_review import fonds
from tools.stadium_review.cuisson import ecrit
from tools.stadium_review.modele import Stade
from tools.stadium_review.vues import ATELIER

T = ATELIER / 'crea/8-ballotin/textures'
s = Stade()
fond, monde = s.fond_tactique('clouds')
A = np.asarray(fond, np.float32)
H, W = A.shape[:2]


def rgba(x0, y0, x1, y1):
    return np.dstack([A[y0:y1, x0:x1], np.full((y1 - y0, x1 - x0), 255, np.float32)])


def png(nom, im, couleurs=128):
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), 'RGBA').quantize(
        couleurs, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / f'{nom}.png', optimize=True)
    return s.image(nom, T / f'{nom}.png')


# --- Loin sous la mare : nuages et nénuphars, dessinés pour ce projet ------------------------------------------
s.image('ciel', ecrit(fonds.mer_de_nuages(), T / 'ciel.jpg', 86), repete=True)
B, px, pz = -3600, 9000, 13500
q = [(-24000, B, -7000), (24000, B, -7000), (24000, B, 27000), (-24000, B, 27000)]
s.quad('environment', 'ciel', 'ciel', q, [(x / px, z / pz) for x, _, z in q], coupes=(12, 12))

# --- Terrain et nuages qui le bordent -------------------------------------------------------------------------
s.image('aire-de-jeu', ecrit(rgba(0, 166, 906, 624), T / 'aire-de-jeu.jpg', 90))


def pose(calque, nom, image, x0, y0, x1, y1, y=0.0, miroir=None, coupes=(1, 1), uv=((0, 0), (1, 0), (1, 1), (0, 1)), fond_=0.0):
    (xa, za), (xb, zb) = monde(x0, y1), monde(x1, y0)
    q = [(xa, y, za), (xb, y, za), (xb, y + fond_, zb), (xa, y + fond_, zb)]
    if miroir is not None:
        q = [(2 * miroir - a, b, c) for a, b, c in q]
    s.quad(calque, nom, image, q, uv, coupes=coupes)


pose('ground', 'terrain', 'aire-de-jeu', 0, 166, 906, 624, coupes=(3, 2))


def nuage(im, doux=1.4):
    """Garde le blanc des nuages ; le bleu du ciel devient transparent."""
    c = im[..., :3]
    blanc = np.clip((c[..., 0] - 128) / 90, 0, 1)
    im = im.copy()
    im[..., 3] = cv2.GaussianBlur(blanc, (0, 0), doux) * 255
    im[..., 0] = np.maximum(im[..., 0], 214)
    im[..., 1] = np.maximum(im[..., 1], 236)
    return im


# Banc du fond : ses pieds s'enfoncent dans le terrain, sa crête monte un peu.
f = nuage(cv2.resize(rgba(0, 0, W, 176), (1290, 211), interpolation=cv2.INTER_CUBIC))
k = np.clip((np.arange(211) - 188) / 22, 0, 1)[:, None]
f[..., 3] *= 1 - k
png('banc-fond', f)
xm = monde(0, 0)[0]
pose('ground', 'banc-fond', 'banc-fond', 0, 0, W, 176, 10, fond_=520, coupes=(2, 1))
pose('ground', 'banc-fond-gauche', 'banc-fond', 0, 0, W, 176, 10, miroir=xm, fond_=520, coupes=(2, 1))
# Banc de droite, et son miroir à gauche où le fond tactique s'arrête.
d = nuage(cv2.resize(rgba(884, 90, W, H), (230, 672), interpolation=cv2.INTER_CUBIC))
k = np.clip(np.arange(230) / 34, 0, 1)[None]
d[..., 3] *= k
png('banc-droit', d)
centre = (monde(906, 0)[0] + monde(0, 0)[0]) / 2
pose('ground', 'banc-droit', 'banc-droit', 884, 90, W, H, 14, coupes=(1, 2))
pose('ground', 'banc-gauche', 'banc-droit', 884, 90, W, H, 14, miroir=centre, coupes=(1, 2))
# --- Dessins : cubes de glace, ballotins, nénuphars, fleurs ------------------------------------------------------
K = 3
hasard = np.random.default_rng(11)


def toile(w_, h_, fond_=(0, 0, 0, 0)):
    im = Image.new('RGBA', (w_ * K, h_ * K), fond_)
    return im, ImageDraw.Draw(im)


def petit(im):
    return im.resize((im.width // K, im.height // K), Image.LANCZOS)


def e_(d_, x, y, rx, ry, c):
    d_.ellipse(((x - rx) * K, (y - ry) * K, (x + rx) * K, (y + ry) * K), fill=c)


def visage(d_, x, y, r, c):
    for sg in (-1, 1):
        e_(d_, x + sg * r * .5, y, r * .16, r * .22, c)
    d_.arc(((x - r * .34) * K, (y - r * .1) * K, (x + r * .34) * K, (y + r * .5) * K), 20, 160, fill=c, width=max(1, int(r * .12 * K)))


def ballotin(d_, x, y, r):
    """Petite boule de laine rose et blanche ; (x, y) est son centre."""
    for g in range(7):
        t_ = g * 2 * np.pi / 7
        e_(d_, x + r * .55 * np.cos(t_), y + r * .5 * np.sin(t_), r * .5, r * .48, (255, 246, 248, 255))
    for sg in (-1, 1):
        e_(d_, x + sg * r * .42, y + r * 1.0, r * .16, r * .24, (150, 104, 128, 255))
        e_(d_, x + sg * r * .72, y - r * .72, r * .26, r * .22, (250, 176, 200, 255))
    e_(d_, x, y + r * .14, r * .62, r * .5, (252, 196, 212, 255))
    for sg in (-1, 1):
        e_(d_, x + sg * r * .26, y + r * .08, r * .09, r * .14, (52, 34, 48, 255))
    e_(d_, x, y + r * .32, r * .14, r * .08, (232, 120, 156, 255))


def cube(d_, x0, y0, x1, y1, ton, face=True):
    """Bloc de glace : arêtes claires, coeur plus foncé, reflet en haut."""
    clair = tuple(int(v + (255 - v) * .62) for v in ton)
    d_.rounded_rectangle((x0 * K, y0 * K, x1 * K, y1 * K), 9 * K, fill=(*clair, 255))
    n_ = 14
    for i in range(n_):
        k_ = i / (n_ - 1)
        c = tuple(int(v * (.86 + .14 * k_) + (255 - v) * .42 * (1 - k_)) for v in ton)
        y = y0 + 6 + (y1 - y0 - 12) * k_
        d_.rounded_rectangle(((x0 + 6) * K, y * K, (x1 - 6) * K, (y1 - 6) * K), 7 * K, fill=(*c, 255))
    d_.polygon([(a * K, b_ * K) for a, b_ in ((x0 + 12, y0 + 10), (x0 + 26, y0 + 10), (x0 + 16, y0 + (y1 - y0) * .55), (x0 + 11, y0 + (y1 - y0) * .5))], fill=(*tuple(int(v + (255 - v) * .5) for v in ton), 255))
    if face:
        visage(d_, (x0 + x1) / 2, y0 + (y1 - y0) * .56, min(x1 - x0, y1 - y0) * .3, tuple(int(v * .42) for v in ton) + (255,))


# Dessous du terrain, pris dans la brume.
brume = np.zeros((64, 16, 4), np.float32)
k = (np.arange(64) / 63)[:, None, None]
brume[..., :3] = np.array([150, 220, 250]) * (1 - k) + np.array([222, 244, 255]) * k
brume[..., 3] = 255
s.image('brume', ecrit(brume, T / 'brume.png'))
# Devant, la mare repose sur une rangée de cubes dont le pied se perd dans les nuages.
im, d_ = toile(1024, 128, (226, 244, 255, 255))
x, choix = 0, np.random.default_rng(23)
while x < 1024:
    l_ = int(choix.integers(90, 170))
    l_ = 1024 - x if x + l_ > 960 else l_
    cube(d_, x + 1, 2, x + l_ - 1, 150, [(40, 150, 246), (70, 176, 250), (30, 130, 236), (52, 196, 246)][choix.integers(4)], choix.random() < .6)
    x += l_
a = np.asarray(petit(im), np.float32).copy()
k = np.clip((np.arange(128) - 46) / 82, 0, 1)[:, None, None]
a[..., :3] = a[..., :3] * (1 - k) + np.array([214, 240, 255]) * k
a[..., 3] = 255
s.image('socle', ecrit(a, T / 'socle.jpg', 88))
xg, xd = monde(0, 0)[0], monde(906, 0)[0]
za, zb = monde(0, 624)[1], monde(0, 166)[1]
v = [(0, .02), (1, .02), (1, .98), (0, .98)]
s.quad('terrain', 'dessous-avant', 'socle', [(xg, -720, za + 40), (xd, -720, za + 40), (xd, -2, za), (xg, -2, za)], v, coupes=(6, 1))
s.quad('terrain', 'dessous-gauche', 'brume', [(xg, -720, zb), (xg, -720, za + 40), (xg, -2, za), (xg, -2, zb)], v)
s.quad('terrain', 'dessous-droite', 'brume', [(xd, -720, za + 40), (xd, -720, zb), (xd, -2, zb), (xd, -2, za)], v)

# Mur de 1024 x 256 : deux rangées de cubes inégaux, ballotins et pétales devant.
im, d_ = toile(1024, 256)
TONS = [(24, 128, 255), (60, 170, 255), (16, 108, 244), (40, 200, 255), (84, 160, 255), (10, 160, 255)]
x = 0
while x < 1024:
    l_ = int(hasard.integers(70, 150))
    if x + l_ > 980:
        l_ = 1024 - x
    ton = TONS[hasard.integers(len(TONS))]
    if l_ > 105:
        cube(d_, x + 1, 6 + hasard.integers(16), x + l_ - 1, 254, ton)
    else:
        m_ = int(hasard.integers(104, 150))
        cube(d_, x + 1, 22 + hasard.integers(16), x + l_ - 1, m_, TONS[hasard.integers(len(TONS))], hasard.random() < .6)
        cube(d_, x + 1, m_, x + l_ - 1, 254, ton, hasard.random() < .7)
    x += l_
for i in range(9):
    ballotin(d_, 40 + i * 118 + hasard.integers(-26, 26), 218 + hasard.integers(-6, 10), 17 + hasard.integers(6))
for i in range(60):
    e_(d_, hasard.integers(1024), hasard.integers(90, 252), 3.2, 2, (255, 236, 244, 255))
png('mur', petit(im), 200)
im, d_ = toile(512, 128)
for i in range(15):
    ballotin(d_, 24 + i * 34 + hasard.integers(-6, 6), 42 + (i % 2) * 34 + hasard.integers(-6, 6), 20 + hasard.integers(7))
png('gradin', petit(im), 96)
im, d_ = toile(192, 192)
cube(d_, 2, 2, 190, 190, (34, 128, 242))
png('cube', petit(im), 96)
im, d_ = toile(256, 256)
e_(d_, 128, 128, 126, 126, (38, 240, 236, 255))
e_(d_, 128, 128, 90, 90, (44, 166, 156, 255))
e_(d_, 118, 116, 66, 62, (62, 184, 170, 255))
png('nenuphar', petit(im), 32)
im, d_ = toile(300, 460)
d_.line([(a * K, b_ * K) for a, b_ in ((150, 150), (128, 250), (150, 340), (118, 458))], fill=(74, 108, 74, 255), width=11 * K, joint='curve')
d_.line([(a * K, b_ * K) for a, b_ in ((140, 300), (210, 240), (236, 206))], fill=(74, 108, 74, 255), width=7 * K, joint='curve')


def fleur(x, y, r):
    for g in (-90, 0, 90, 180):
        t_ = np.radians(g + 8)
        e_(d_, x + r * .62 * np.cos(t_), y + r * .52 * np.sin(t_), r * .52, r * .44, (232, 206, 216, 255))
    for g in (-90, 0, 90, 180):
        t_ = np.radians(g + 8)
        e_(d_, x + r * .6 * np.cos(t_), y + r * .46 * np.sin(t_), r * .46, r * .36, (253, 240, 243, 255))
    e_(d_, x, y, r * .3, r * .24, (255, 255, 255, 255))


fleur(140, 100, 128)
fleur(236, 196, 62)
png('fleur', petit(im), 64)
im, d_ = toile(200, 360)
d_.line([(a * K, b_ * K) for a, b_ in ((96, 60), (104, 150), (88, 240), (100, 358))], fill=(82, 112, 86, 255), width=7 * K, joint='curve')
for x, y in ((60, 110), (146, 84), (150, 170), (44, 186), (128, 226)):
    d_.line((98 * K, (y + 34) * K, x * K, y * K), fill=(82, 112, 86, 255), width=4 * K)
for x, y, r in ((92, 40, 44), (56, 108, 26), (148, 82, 30), (152, 168, 22), (42, 184, 20), (130, 224, 18), (84, 140, 16)):
    fleur(x, y, r)
png('brin', petit(im), 64)

# Nuages à visage de ballotin, autour et au-dessous de la mare.
hasard = np.random.default_rng(4)
for nom, l_, h_, v_ in (('nuage-rond', 420, 240, (96, 62, 92)), ('nuage-long', 520, 220, None)):
    im = fonds.nuage(hasard, l_, h_, ((255, 255, 255), (255, 234, 243), (206, 214, 250)), visage=v_)
    png(nom, im.resize((l_, h_), Image.LANCZOS), 64)
for i, (nom, x, z_, y, h_) in enumerate((('nuage-rond', -2500, -2700, -1150, 760), ('nuage-long', 600, -3100, -1500, 640), ('nuage-rond', 3100, -2900, -1250, 820),
                                         ('nuage-long', -4300, 4300, -700, 980), ('nuage-long', 1900, 5200, -300, 1150), ('nuage-rond', 6000, 3000, -700, 1000), ('nuage-rond', -6100, 2400, -700, 1000))):
    s.affiche('terrain', f'nuage-{i}', nom, x, z_, h_, y=y)

# --- Murs et public, aux bords mesurés dans l'aperçu -------------------------------------------------------------------
G, D, FOND = -3420, 3420, 1790
for i, (a, b_, r_) in enumerate(((G - 1500, G + 1300, True), (G + 1300, 680, False), (680, D + 1500, True))):
    u = (1, 0) if r_ else (0, 1)
    s.quad('furniture', f'mur-{i}', 'mur', [(a, -20, FOND), (b_, -20, FOND), (b_, 760, FOND + 40), (a, 760, FOND + 40)], [(u[0], .004), (u[1], .004), (u[1], .996), (u[0], .996)])
for i, (x, z_, r_, y) in enumerate([(-3100, 2050, 420, 860), (-2150, 2150, 380, 930), (-1150, 2050, 440, 880), (-250, 2180, 360, 950), (700, 2060, 430, 870), (1650, 2160, 380, 940),
                                    (2600, 2060, 440, 880), (3500, 2150, 390, 920)]):
    s.quad('furniture', f'nenuphar-{i}', 'nenuphar', [(x - r_, y, z_ - r_ * .8), (x + r_, y, z_ - r_ * .8), (x + r_, y + 60, z_ + r_ * .8), (x - r_, y + 60, z_ + r_ * .8)])
for cote, sg in (('gauche', -1), ('droite', 1)):
    # Le public fait toujours face à la caméra, en rangs serrés le long du bord.
    for j in range(6):
        s.affiche('furniture', f'gradin-{cote}-{j}', 'gradin', sg * (3990 + 60 * (j % 2)), 1500 - 560 * j, 250, y=-10)
    for j, (z_, c, dx) in enumerate(((-300, 900, 560), (1350, 700, 420), (-1650, 620, 380))):
        s.boite('furniture', f'cube-{cote}-{j}', 'cube', (sg * (4420 + dx), c / 2 - 30, z_), (c, c, c), tourne=sg * 24)
# Brins fleuris au pied des murs, fleurs géantes au premier plan : jamais devant le terrain dans la vue de jeu.
for i, (x, z_, h_) in enumerate([(-1050, 1700, 620), (900, 1700, 560), (-2700, 1690, 520), (2650, 1700, 600)]):
    s.affiche('furniture', f'brin-{i}', 'brin', x, z_, h_, y=0)
for i, (x, z_, h_) in enumerate([(-3900, -2350, 1500), (-3000, -2700, 1250), (3950, -2350, 1500), (3050, -2750, 1200)]):
    s.affiche('scenery', f'fleur-{i}', 'fleur', x, z_, h_, y=-760)

if __name__ == '__main__':
    print(s.ecrit('fan_ballotin'))

"""Construit l'arène de Bonta : pelouse ovale, anneau de pierre et tribunes couvertes.

L'aperçu du client donne la forme (ellipse mesurée au sol, mur de 7 m), le fond tactique le sol
et les dalles du mur en haute définition, la bande-annonce la foule, la corniche et le ciel.
La hauteur des tribunes au-dessus du cadre de l'aperçu est supposée.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

from tools.stadium_review import fonds
from tools.stadium_review.cuisson import ecrit, lit, preleve, redessine
from tools.stadium_review.modele import Stade
from tools.stadium_review.vues import ATELIER, Vue

ICI = ATELIER / 'crea/7-bonta'
T = ICI / 'textures'
vue = Vue('7-bonta', 'apercu')
s = Stade()
fond, monde = s.fond_tactique('prairies')
tac = np.dstack([np.asarray(fond, np.float32), np.full((fond.height, fond.width), 255, np.float32)])
(xo, zo), (xu, zu) = monde(0, 0), monde(1, 1)
CX, CZ, A, B, BA = -40, 40, 4650, 3560, 3050          # demi-axes : l'avant est plus court que l'arrière


def sur(theta, k=0.0, y=0.0):
    return (CX + (A + k) * np.cos(theta), y, CZ + ((B if np.sin(theta) > 0 else BA) + k) * np.sin(theta))


def tactique(x, z):
    return preleve(tac, (x - xo) / (xu - xo) / fond.width, 1 - (z - zo) / (zu - zo) / fond.height)


def png(nom, im, couleurs=160, **options):
    if not isinstance(im, Image.Image):
        im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), 'RGBA')
    im.quantize(couleurs, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / f'{nom}.png', optimize=True)
    return s.image(nom, T / f'{nom}.png', **options)


# --- Pelouse : le fond tactique, prolongé en miroir là où son cadre s'arrête ----------------------------------
w, h = 1600, 1240
x, z = np.meshgrid(CX - A + (np.arange(w) + .5) / w * 2 * A, CZ + B - (np.arange(h) + .5) / h * 2 * B)
# L'anneau peint du fond tactique est vu un peu plus petit que le mur : on se replie juste avant lui.
r = np.hypot((x + 78) / 4846, (z - 111) / 3305)
k = np.where(r > .93, np.maximum(1.86 - r, .7) / np.maximum(r, 1e-3), 1.0)
x, z = -78 + (x + 78) * k, 111 + (z - 111) * k
x = np.where(x < xo + 40, 2 * CX - x + 60, x)
# Devant la ligne de touche, l'herbe est celle de derrière le terrain : le fond tactique s'arrête là.
devant_ = z < -1860
z = np.where(devant_, 1930 + (-1860 - z) * .62, z)
sol = tactique(x, z)
s.image('aire-de-jeu', ecrit(sol, T / 'aire-de-jeu.jpg', 86))
N = 32
ang = np.radians(np.arange(N) * 360 / N)
pts = [(CX, 0, CZ)] + [sur(t) for t in ang]
uv = [((p[0] - CX + A) / (2 * A), (p[2] - CZ + B) / (2 * B)) for p in pts]
s.maille('ground', 'pelouse', 'aire-de-jeu', pts, np.clip(uv, .001, .999), [(0, i + 1, (i + 1) % N + 1) for i in range(N)])

# --- Ciel et herbe des alentours -------------------------------------------------------------------------------
t = lit(ATELIER / 'preuves/bonta-tribunes/t-09.png')
c = t[0:250, 0:620]
c = np.concatenate([c, c[:, ::-1]], 1)
c = redessine(c, couleurs=40, taille=(1240, 500), douceur=1.2, flou=1.6)
haut = np.zeros((524, 1240, 4), np.float32)
haut[..., :3] = c[:1, :, :3].mean((0, 1))
c = np.concatenate([haut, c], 0)
g = np.clip((np.arange(1024) - 500) / 60, 0, 1)[:, None, None]
c[..., :3] = c[..., :3] * g + haut[0, 0, :3] * (1 - g)
s.image('ciel', ecrit(cv2.resize(c, (1024, 768), interpolation=cv2.INTER_AREA), T / 'ciel.jpg', 84))
R = 17000
tour = np.radians(np.arange(-30, 211, 40))
for i in range(6):
    a, b = tour[i + 1], tour[i]
    u = (0, 1) if i % 2 else (1, 0)
    s.quad('environment', f'ciel-{i}', 'ciel', [(R * np.cos(a), -300, R * np.sin(a)), (R * np.cos(b), -300, R * np.sin(b)),
                                                (R * np.cos(b), 12500, R * np.sin(b)), (R * np.cos(a), 12500, R * np.sin(a))],
           [(u[0], .004), (u[1], .004), (u[1], .996), (u[0], .996)])
# L'herbe, les rochers et les massifs des alentours sont dessinés pour ce projet, dans le vert de l'aperçu.
s.image('herbe', ecrit(fonds.prairie(), T / 'herbe.jpg', 84), repete=True)
for nom, x0, x1, z0, z1, n in (('alentours', -17000, 17000, -10000, 1200, (10, 6)), ('alentours-gauche', -17000, -3200, 1200, 12000, (6, 5)),
                               ('alentours-droite', 3100, 17000, 1200, 12000, (6, 5))):
    q = [(x0, -20, z0), (x1, -20, z0), (x1, -20, z1), (x0, -20, z1)]
    s.quad('environment', nom, 'herbe', q, [(x / 5600, z / 6600) for x, _, z in q], coupes=n)

# --- Mur : dessus déplié du fond tactique, faces appareillées à la main --------------------------------------------
HM, LM = 690, 470
th, kk = np.meshgrid(np.radians(np.linspace(-20, 96, 1024)), np.linspace(1.225, 1.0, 96))
d = tactique(-78 + 4846 * kk * np.cos(th), 111 + 3305 * kk * np.sin(th))
valide = (d[..., 3] > 200).mean(0) > .97
# Portion d'anneau entièrement visible dans le fond tactique.
deb, meilleur = 0, (0, 0)
for i in range(1025):
    if i == 1024 or not valide[i]:
        if i - deb > meilleur[1] - meilleur[0]:
            meilleur = (deb, i)
        deb = i + 1
d = d[:, meilleur[0]:meilleur[1]]
lignes = d[..., :3].mean(1)
orange = np.flatnonzero((lignes[:, 0] > 170) & (lignes[:, 0] > lignes[:, 2] + 45))
d = d[orange[0]:orange[-1] + 1] if len(orange) > 12 else d
d[..., 3] = 255
d = cv2.resize(d, (768, 96), interpolation=cv2.INTER_CUBIC)
s.image('dalles', ecrit(np.concatenate([d, d[:, ::-1]], 1), T / 'dalles.jpg', 88), repete=True)
hasard = np.random.default_rng(5)
K = 3
im = Image.new('RGB', (1024 * K, 160 * K), (58, 38, 22))
dessin = ImageDraw.Draw(im)
tons = [(196, 160, 104), (178, 140, 88), (208, 176, 122), (160, 122, 76), (186, 156, 112), (172, 150, 118)]
y0 = 0
for rang, hauteur in enumerate((34, 58, 68)):
    x0 = -hasard.integers(0, 40)
    while x0 < 1024:
        l_ = hasard.integers(46, 118)
        ton = np.array(tons[hasard.integers(len(tons))]) * (1.12 - .17 * rang)
        q = [(x0 + 2 + hasard.integers(3), y0 + 2 + hasard.integers(3)), (x0 + l_ - 1 - hasard.integers(3), y0 + 2 + hasard.integers(4)),
             (x0 + l_ - 2, y0 + hauteur - 2 - hasard.integers(3)), (x0 + 1 + hasard.integers(3), y0 + hauteur - 2)]
        dessin.polygon([(a * K, b * K) for a, b in q], fill=tuple(int(v) for v in ton))
        # Arête éclairée en haut, ombre en bas, une fissure de temps en temps.
        dessin.polygon([(a * K, b * K) for a, b in (q[0], q[1], (q[1][0] - 5, q[1][1] + 6), (q[0][0] + 5, q[0][1] + 6))], fill=tuple(int(min(255, v * 1.16)) for v in ton))
        dessin.polygon([(a * K, b * K) for a, b in ((q[3][0] + 4, q[3][1] - 7), (q[2][0] - 3, q[2][1] - 8), q[2], q[3])], fill=tuple(int(v * .78) for v in ton))
        if hasard.random() < .3:
            a = x0 + hasard.integers(12, l_ - 8)
            dessin.line([(a * K, (y0 + 4) * K), ((a + 5) * K, (y0 + hauteur * .5) * K), ((a - 3) * K, (y0 + hauteur - 6) * K)], fill=(88, 62, 38), width=2 * K)
        x0 += l_
    y0 += hauteur
im = im.resize((1024, 160), Image.LANCZOS)
a = np.dstack([np.asarray(im, np.float32), np.full((160, 1024), 255, np.float32)])
# Le pied du mur est dans l'ombre et verdi par l'herbe.
g = np.clip((np.arange(160) - 108) / 52, 0, 1)[:, None, None]
a[..., :3] = a[..., :3] * (1 - .45 * g) + np.array([40, 58, 18]) * .45 * g
s.image('pierre', ecrit(a, T / 'pierre.jpg', 88), repete=True)


class Lot:
    def __init__(self, image):
        self.image, self.p, self.t, self.f = image, [], [], []

    def quad(self, q, uv):
        n = len(self.p)
        self.p += q
        self.t += uv
        self.f += [(n, n + 1, n + 2), (n, n + 2, n + 3)]

    def pose(self, calque, nom, double=True):
        s.maille(calque, nom, self.image, self.p, self.t, self.f, double)


def anneau(lot, t0, t1, n, dedans, dehors, tours, v=(0, 1)):
    """Bande entre deux cercles (décalage, hauteur) vue de l'intérieur : `dedans` en bas de l'image."""
    bords = np.linspace(t0, t1, n + 1)
    for i in range(n):
        a_, b_ = np.radians(bords[i + 1]), np.radians(bords[i])
        ua, ub = tours * (1 - (i + 1) / n), tours * (1 - i / n)
        lot.quad([sur(a_, *dedans), sur(b_, *dedans), sur(b_, *dehors), sur(a_, *dehors)], [(ua, v[0]), (ub, v[0]), (ub, v[1]), (ua, v[1])])


ARRIERE = (-14, 194)
face, dessus = Lot('pierre'), Lot('dalles')
anneau(face, *ARRIERE, 18, (0, 0), (50, HM), 6)
anneau(dessus, *ARRIERE, 18, (50, HM), (50 + LM, HM + 30), 5)
face.pose('terrain', 'mur-fond')
dessus.pose('terrain', 'dessus-fond')
devant, avant = Lot('dalles'), Lot('pierre')
anneau(devant, 194, 346, 14, (50, HM), (50 + LM, HM - 10), 4)
# Face extérieure, seule visible à l'avant.
bords = np.radians(np.linspace(194, 346, 15))
for i in range(14):
    a_, b_ = bords[i], bords[i + 1]
    avant.quad([sur(a_, 620, -20), sur(b_, 620, -20), sur(b_, 50 + LM, HM - 10), sur(a_, 50 + LM, HM - 10)], [(i * .3, 0), (i * .3 + .3, 0), (i * .3 + .3, 1), (i * .3, 1)])
avant.pose('scenery', 'mur-avant')
devant.pose('scenery', 'dessus-avant')


# --- Tribunes : foule, dossiers sombres et corniche dorée de la bande-annonce -----------------------------------------
def redresse(coins, taille):
    """Morceau en perspective de la bande-annonce, remis à plat : haut gauche, haut droite, bas droite, bas gauche."""
    m = cv2.getPerspectiveTransform(np.float32(coins), np.float32([(0, 0), (taille[0], 0), taille, (0, taille[1])]))
    return cv2.warpPerspective(t, m, taille, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 255)


foule = np.concatenate([redresse([(498, 602), (770, 506), (792, 616), (520, 712)], (560, 200)),
                        redresse([(1052, 402), (1262, 326), (1276, 436), (1062, 508)], (464, 200))], 1)
foule = redessine(foule, couleurs=40, taille=(1024, 200), douceur=.6, flou=.5)
# Les rangs du haut se perdent dans l'ombre du toit.
g = np.clip(1 - np.arange(200) / 90, 0, 1)[:, None, None]
foule[..., :3] *= 1 - .4 * g
s.image('foule', ecrit(foule, T / 'foule.jpg', 86), repete=True)
corniche = redresse([(672, 262), (974, 92), (988, 184), (686, 338)], (512, 128))
corniche = redessine(corniche, couleurs=24, taille=(512, 128), douceur=.9, flou=.7)
s.image('corniche', ecrit(corniche, T / 'corniche.jpg', 90), repete=True)
ombre = np.zeros((64, 16, 4), np.float32)
g = (np.arange(64) / 63)[:, None, None]
ombre[..., :3] = np.array([4, 3, 2]) * (1 - g) + np.array([34, 23, 14]) * g
ombre[..., 3] = 255
s.image('ombre', ecrit(ombre, T / 'ombre.png'), repete=True)
rangs, noir, toit = Lot('foule'), Lot('ombre'), Lot('corniche')
anneau(noir, *ARRIERE, 12, (50 + LM, HM - 160), (760, 760), 3)
anneau(rangs, *ARRIERE, 12, (760, 760), (1750, 1420), 6, (0, 2))
anneau(noir, *ARRIERE, 12, (1750, 1420), (1800, 1700), 3)
anneau(rangs, *ARRIERE, 12, (1800, 1700), (2850, 2420), 7, (0, 2))
anneau(noir, *ARRIERE, 12, (2850, 2420), (3000, 3650), 3)
anneau(toit, *ARRIERE, 12, (2700, 3560), (2760, 4080), 26)
noir.pose('environment', 'dossiers')
rangs.pose('terrain', 'foule')
toit.pose('terrain', 'corniche')

# Escaliers de pierre, aux deux angles que montre l'aperçu.
K = 2
im = Image.new('RGBA', (160 * K, 512 * K), (150, 122, 80, 255))
dessin = ImageDraw.Draw(im)
for i in range(16):
    y = i * 32 * K
    dessin.rectangle((26 * K, y, 134 * K, y + 19 * K), fill=(226, 196, 140, 255))
    dessin.rectangle((26 * K, y + 19 * K, 134 * K, y + 32 * K), fill=(122, 94, 58, 255))
for a, b in ((0, 24), (136, 160)):
    dessin.rectangle((a * K, 0, b * K, 512 * K), fill=(204, 172, 116, 255))
    dessin.rectangle(((b - 6) * K, 0, b * K, 512 * K), fill=(158, 126, 80, 255))
png('escalier', im.resize((160, 512), Image.LANCZOS), 48)
for i, g in enumerate((136, 44)):
    a_, b_ = np.radians(g + 5.2), np.radians(g - 5.2)
    s.quad('furniture', f'escalier-{i}', 'escalier', [sur(a_, 540, 740), sur(b_, 540, 740), sur(b_, 2700, 2560), sur(a_, 2700, 2560)], coupes=(1, 2))
# Tête de pierre de la bande-annonce, au milieu de la foule.
tete = redessine(redresse([(738, 374), (1008, 254), (1074, 392), (812, 520)], (300, 200)), couleurs=26, taille=(450, 300), douceur=.7, flou=.6)
s.image('tete', ecrit(tete, T / 'tete.jpg', 88))
for i, g in enumerate((112, 68)):
    a_, b_ = np.radians(g + 5), np.radians(g - 5)
    s.quad('furniture', f'tete-{i}', 'tete', [sur(a_, 1500, 1500), sur(b_, 1500, 1500), sur(b_, 1850, 2350), sur(a_, 1850, 2350)])

# --- Portes, bannières et bancs, aux angles lus dans l'aperçu ------------------------------------------------------------
im = Image.new('RGBA', (512 * K, 128 * K), (0, 0, 0, 0))
dessin = ImageDraw.Draw(im)


def rect(x0, y0, x1, y1, c):
    dessin.rectangle((x0 * K, y0 * K, x1 * K, y1 * K), fill=(*c, 255))


rect(2, 2, 158, 126, (62, 34, 18))                                       # porte
for a in (12, 84):
    rect(a, 12, a + 64, 126, (196, 74, 22))
    for j in range(4):
        rect(a + 4 + j * 15, 14, a + 14 + j * 15, 126, (226, 104, 34) if j % 2 else (178, 56, 18))
    rect(a, 34, a + 64, 44, (96, 40, 18))
    rect(a, 92, a + 64, 102, (96, 40, 18))
for x0, fond_, motif in ((168, (212, 32, 92), (250, 214, 226)), (252, (246, 236, 206), (232, 146, 40))):
    dessin.polygon([(a * K, b * K) for a, b in ((x0, 4), (x0 + 76, 4), (x0 + 76, 100), (x0 + 38, 124), (x0, 100))], fill=(*fond_, 255))
    for r_ in (27, 15):
        dessin.arc(((x0 + 38 - r_) * K, (52 - r_) * K, (x0 + 38 + r_) * K, (52 + r_) * K), 20, 320, fill=(*motif, 255), width=7 * K)
    dessin.ellipse(((x0 + 33) * K, 47 * K, (x0 + 43) * K, 57 * K), fill=(*motif, 255))
rect(344, 40, 508, 74, (214, 116, 38))                                   # banc
rect(344, 74, 508, 84, (128, 62, 22))
for a in (356, 420, 484):
    rect(a, 84, a + 12, 122, (92, 46, 20))
png('accessoires', im.resize((512, 128), Image.LANCZOS), 64)


def angle(u, v):
    p = vue.sol(u, v)
    return np.arctan2((p[2] - CZ) / B, (p[0] - CX) / A)


decor = Lot('accessoires')
for u, v, large, h0, h1, (ua, ub) in [(64, 66, 860, 0, 560, (0, 160)), (332, 100, 860, 0, 560, (0, 160)), (98, 59, 400, 170, 640, (168, 244)), (50, 71, 340, 100, 560, (168, 244)),
                                      (14, 90, 420, 150, 620, (168, 244)), (296, 74, 440, 170, 660, (252, 328)), (345, 108, 360, 100, 560, (252, 328)), (314, 86, 360, 100, 560, (252, 328)),
                                      (170, 51, 940, 0, 300, (344, 508)), (218, 53, 940, 0, 300, (344, 508))]:
    a = angle(u, v)
    d_ = large / 2 / np.hypot(A * np.sin(a), B * np.cos(a))
    decor.quad([sur(a + d_, h0 / HM * 50 - 14, h0), sur(a - d_, h0 / HM * 50 - 14, h0), sur(a - d_, h1 / HM * 50 - 14, h1), sur(a + d_, h1 / HM * 50 - 14, h1)],
               [(ua / 512, .01), (ub / 512, .01), (ub / 512, .99), (ua / 512, .99)])
decor.pose('furniture', 'accessoires')

if __name__ == '__main__':
    print(s.ecrit('fan_bonta'))

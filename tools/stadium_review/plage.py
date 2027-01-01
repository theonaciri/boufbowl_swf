"""Construit le stade de la Plage : textures dépliées, puis modèle COLLADA."""

import cv2
import numpy as np
from PIL import Image

from tools.stadium_review.cuisson import bouche, deplie, ecrit, grille, lit
from tools.stadium_review.modele import Stade
from tools.stadium_review.vues import ATELIER, Vue

ICI = ATELIER / 'crea/6-plage'
T, E = ICI / 'textures', ICI / 'complets'
face, cote, centre, gauche = (Vue('6-plage', n) for n in ('face', 'cote', 'match-centre', 'match-gauche'))
H = -750
G, D, AV, AR = -3810, 3900, -1900, 1960            # bords du plateau
MUR = 1810                                         # créneaux du fond
PG, PD, PAV, PAR = -4250, 4200, -2110, 2150        # pied des flancs
s = Stade()


def reduit(chemin, cible, haut):
    im = Image.open(chemin).convert('RGBA')
    im = im.crop(im.getbbox())
    im = im.resize((round(im.width * haut / im.height), haut), Image.LANCZOS)
    im.quantize(192, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(cible, optimize=True)
    return cible


# --- Mer, plateau, flancs ------------------------------------------------------------------
s.image('mer', T / 'mer.jpg')
# Le large entoure la carte sans passer dessous : le moteur trie les faces par profondeur.
large = np.zeros((128, 8, 4), np.float32)
t = np.clip((np.mgrid[:128, :8][0][::-1] - 8) / 44, 0, 1)[..., None]
large[..., :3] = np.array([0, 128, 156]) * (1 - t) + np.array([132, 224, 224]) * t
large[..., 3] = 255
s.image('large', ecrit(large, T / 'large.png'))
MX, MZ0, MZ1, L, F0, F1 = 7000, -4600, 6200, 26000, -12000, 26000
for nom, x0, x1, z0, z1, n in [('large-avant', -L, L, F0, MZ0, (4, 1)), ('large-gauche', -L, -MX, MZ0, MZ1, (2, 2)),
                               ('large-droite', MX, L, MZ0, MZ1, (2, 2)), ('large-fond', -L, L, MZ1, F1, (6, 3))]:
    # Un triangle dont l'image n'a pas d'épaisseur n'est pas peint par le jeu : v0 et v1 doivent différer.
    v0, v1 = (.02, .98) if nom == 'large-fond' else (.01, .05)
    s.quad('environment', nom, 'large', [(x0, H, z0), (x1, H, z0), (x1, H, z1), (x0, H, z1)], [(.1, v0), (.9, v0), (.9, v1), (.1, v1)], coupes=n)
s.quad('environment', 'mer', 'mer', [(-7000, H, -4600), (7000, H, -4600), (7000, H, 6200), (-7000, H, 6200)], coupes=(4, 4))

avant = [(PG, H, PAV), (PD, H, PAV), (D, 0, AV), (G, 0, AV)]
f = deplie(face, 'contour--flanc-de-sable', grille(avant, (2048, 200)))
vu = np.flatnonzero((f[60:120, :, 3] > 200).all(0))
g0, g1 = vu[0] + 8, vu[-1] - 8
f[:, :g0], f[:, g1:] = f[:, 2 * g0 - 1:g0 - 1:-1], f[:, g1 - 1:2 * g1 - 2049:-1][:, :2048 - g1]
f = bouche(f)
# En match, le haut du flanc prend la couleur du sable.
k = (np.clip(1 - np.mgrid[:200, :2048][0] / 62, 0, 1) ** .8)[..., None] * .85
f[..., :3] = f[..., :3] * (1 - k) + np.array([250, 228, 112]) * k
s.image('flanc-avant', ecrit(f, T / 'flanc-avant.jpg', 85))
s.quad('terrain', 'flanc-avant', 'flanc-avant', avant, coupes=(4, 1), double=False)

droit = [(PD, H, PAV), (PD, H, PAR), (D, 0, AR), (D, 0, AV)]
f = deplie(cote, 'contour--flanc-de-cote', grille(droit, (1024, 200)))
vu = np.flatnonzero((f[60:120, :, 3] > 200).all(0))
g1 = vu[-1] - 8
if g1 < 1016:
    f[:, g1:] = f[:, g1 - 1:2 * g1 - 1025:-1][:, :1024 - g1]
f = bouche(f)
f[:22] = f[22:44][::-1]
s.image('flanc-droit', ecrit(f, T / 'flanc-droit.jpg', 85))
s.quad('terrain', 'flanc-droit', 'flanc-droit', droit, coupes=(2, 1), double=False)
# À gauche, le même flanc retourné, dans le brun mesuré sur les captures de match.
f = f[:, ::-1].copy()
f[..., :3] = f[..., :3] * [.86, 1.2, .82]
s.image('flanc-gauche', ecrit(f, T / 'flanc-gauche.jpg', 85))
s.quad('terrain', 'flanc-gauche', 'flanc-gauche', [(PG, H, PAR), (PG, H, PAV), (G, 0, AV), (G, 0, AR)], coupes=(2, 1), double=False)

# Dessus du plateau : le sable du terrain, prolongé jusqu'aux bords.
sable = np.zeros((256, 512, 4), np.float32)
yy, xx = np.mgrid[:256, :512]
clair, fonce = np.array([255, 247, 160]), np.array([250, 232, 126])
bord = np.minimum.reduce([xx / 512 * 7710, (1 - xx / 512) * 7710, yy / 256 * 3710, (1 - yy / 256) * 3710])
k = np.clip(1 - bord / 90, 0, 1)[..., None] * .8
sable[..., :3] = clair * (1 - k) + fonce * k
sable[..., 3] = 255
s.image('sable', ecrit(sable, T / 'sable.jpg', 90))
s.quad('terrain', 'plateau', 'sable', [(G, 0, AV), (D, 0, AV), (D, 0, AR), (G, 0, AR)], coupes=(2, 2))
# Couleurs mesurées entre la texture officielle et deux captures de match (écart 15,7 -> 2,2).
s.terrain('sand', couleurs=[[.974, .089, -.025, 6.4], [.045, .984, .01, 10.1], [-.046, .078, 1.001, 4.4]], copie=T / 'aire-de-jeu.jpg')

# --- Créneaux : un atlas de sable clair, dessus, face et ombre ------------------------------
bloc = np.zeros((64, 128, 4), np.float32)
yy, xx = np.mgrid[:64, :128]
t = (yy / 63)[..., None]
bloc[:, :64, :3] = (np.array([254, 241, 150]) * (1 - t) + np.array([249, 224, 112]) * t)[:, :64]
bloc[:, 64:96, :3] = [255, 250, 196]
bloc[:, 96:, :3] = (np.array([222, 178, 92]) * (1 - t) + np.array([206, 158, 70]) * t)[:, 96:]
bloc[..., 3] = 255
s.image('bloc', ecrit(bloc, T / 'bloc.png'))
FACE, DESSUS, OMBRE = (.01, .02, .49, .98), (.52, .1, .73, .9), (.77, .02, .99, .98)


class Lot:
    def __init__(self):
        self.p, self.t, self.f = [], [], []

    def quad(self, coins, uv):
        n = len(self.p)
        self.p += [tuple(c) for c in coins]
        u0, v0, u1, v1 = uv
        self.t += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        self.f += [(n, n + 1, n + 2), (n, n + 2, n + 3)]

    def bloc(self, x0, x1, z0, z1, h, biseau=16):
        """Bloc aux arêtes hautes rabattues ; quatre faces vues, jamais celle du fond."""
        b = min(biseau, (x1 - x0) / 5, (z1 - z0) / 5)
        self.quad([(x0, 0, z0), (x1, 0, z0), (x1 - b, h, z0 + b), (x0 + b, h, z0 + b)], FACE)
        self.quad([(x0, 0, z1), (x0, 0, z0), (x0 + b, h, z0 + b), (x0 + b, h, z1 - b)], OMBRE)
        self.quad([(x1, 0, z0), (x1, 0, z1), (x1 - b, h, z1 - b), (x1 - b, h, z0 + b)], OMBRE)
        self.quad([(x0 + b, h, z0 + b), (x1 - b, h, z0 + b), (x1 - b, h, z1 - b), (x0 + b, h, z1 - b)], DESSUS)

    def pose(self, calque, nom):
        s.maille(calque, nom, 'bloc', self.p, self.t, self.f)


def rang(calque, nom, paires, z0, z1):
    lot = Lot()
    for a0, a1, b0, b1 in paires:
        lot.bloc(a1 - 20, b0 + 20, z0 + 25, z1 - 10, 80, 10)      # muret entre deux créneaux
        lot.bloc(a0, a1, z0, z1, 210)
        lot.bloc(b0, b1, z0, z1, 210)
    lot.pose(calque, nom)


def file(nom, paires, x0, x1):
    lot = Lot()
    for a0, a1, b0, b1 in paires:                                 # du fond vers l'avant
        lot.bloc(x0, x1, a0, a1, 200)
        lot.bloc(x0 + 20, x1 - 20, b1 - 20, a0 + 20, 80, 10)
        lot.bloc(x0, x1, b0, b1, 200)
    lot.pose('furniture', nom)


for i, p in enumerate([(-3810, -3583, -3297, -3011), (-1354, -1060, -766, -489), (585, 880, 1190, 1484), (2990, 3290, 3560, 3870)]):
    rang('furniture', f'creneaux-fond-{i}', [p], MUR, MUR + 140)
rang('scenery', 'creneaux-avant-gauche', [(-1475, -1207, -929, -644)], AV + 10, AV + 150)
rang('scenery', 'creneaux-avant-droite', [(575, 854, 1142, 1417)], AV + 10, AV + 150)
file('creneaux-gauche-fond', [(1500, 1690, 830, 1030)], G, G + 130)
file('creneaux-gauche-avant', [(-1090, -880, -1500, -1290)], G, G + 130)
file('creneaux-droite-fond', [(1170, 1370, 580, 780)], D - 130, D)
file('creneaux-droite-avant', [(-1410, -1220, -1880, -1680)], D - 130, D)

# --- Château de sable -----------------------------------------------------------------------
# Dimensions triangulées dans les trois vues officielles ; les côtés descendent sous le plateau.
WB, WT, ZF0, ZF1, ZB0, ZB1, HT = 905, 595, 1955, 2273, 4020, 3560, 1660
PIED = -420
pente = lambda bas, haut: tuple(np.array(bas) + (np.array(haut) - np.array(bas)) * PIED / HT)
AVG, AVD = (-WB, 0, ZF0), (WB, 0, ZF0)
HAG, HAD, HRG, HRD = (-WT, HT, ZF1), (WT, HT, ZF1), (-WT, HT, ZB1), (WT, HT, ZB1)
ARG, ARD = (-WB, 0, ZB0), (WB, 0, ZB0)
devant = deplie(face, 'second-plan--chateau-de-sable-face', grille([AVG, AVD, HAD, HAG], (640, 640)))
porte = deplie(centre, 'second-plan--porte-du-chateau', grille([AVG, AVD, HAD, HAG], (640, 640)))
# L'entrée prend les couleurs vues en match, avec un fondu vers la façade.
k = np.clip((np.mgrid[:640, :640][0] - np.flatnonzero((porte[..., 3] > 200).sum(1) > 60)[0]) / 70, 0, 1)
k = k * cv2.erode((porte[..., 3] > 200).astype(np.uint8), np.ones((15, 15)))
k = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 3)[..., None]
devant[..., :3] = devant[..., :3] * (1 - k) + porte[..., :3] * k
plein = bouche(devant)
BRG, BRD = pente(ARG, HRG), pente(ARD, HRD)      # seul l'arrière descend, hors du plateau
cote_d = bouche(deplie(cote, 'second-plan--chateau-de-sable-cote', grille([AVD, BRD, HRD, HAD], (640, 640))))
# L'échancrure peinte sur le côté ne vaut que sous l'angle d'origine : le mur la rebouche.
trou = np.zeros((640, 640), np.uint8)
trou[8:146, 212:384], trou[:32, 212:640] = 1, 1
cote_d[..., :3] = cv2.inpaint(np.clip(cote_d[..., :3], 0, 255).astype(np.uint8), trou, 7, cv2.INPAINT_TELEA)
atlas = np.zeros((640, 1280, 4), np.float32)
atlas[:, :640], atlas[:, 640:] = plein, cote_d
ecrit(cv2.resize(atlas, (1024, 512), interpolation=cv2.INTER_AREA), T / 'chateau.jpg', 90)
s.image('chateau', T / 'chateau.jpg')
lot = Lot()
m = .002
lot.quad([ARD, ARG, HRG, HRD], (m, .78, .5 - m, 1 - m))
sol = .86
bas = lambda a, b: tuple(np.array(a) * (1 - sol) + np.array(b) * sol)
lot.quad([bas(AVG, HAG), bas(AVD, HAD), bas(ARD, HRD), bas(ARG, HRG)], (.06, .56, .12, .62))
lot.quad([BRG, AVG, HAG, HRG], (1 - m, m, .5 + m, 1 - m))
lot.quad([AVD, BRD, HRD, HAD], (.5 + m, m, 1 - m, 1 - m))
# La façade s'arrête sous l'échancrure du milieu.
coin = lambda u, v: tuple(((np.array(AVG) * (1 - u) + np.array(AVD) * u) * (1 - v) + (np.array(HAG) * (1 - u) + np.array(HAD) * u) * v))
for u0, u1, v0, v1 in [(0, 1, 0, .8), (0, .41, .8, 1), (.41, .575, .8, .955), (.575, 1, .8, 1)]:
    lot.quad([coin(u0, v0), coin(u1, v0), coin(u1, v1), coin(u0, v1)], (max(m, u0 / 2), max(m, v0), min(.5 - m, u1 / 2), min(1 - m, v1)))
# Peint avant le plateau, qui cache le bas des côtés, et avant les créneaux.
s.maille('terrain', 'chateau', 'chateau', lot.p, lot.t, lot.f)

# --- Palmiers et arbres : toujours face à la caméra ------------------------------------------
for nom, fichier, haut in [('coeur-gauche', 'second-plan--arbre-coeur-gauche', 512), ('coeur-centre', 'second-plan--arbre-coeur-centre', 320),
                           ('palmier-gauche', 'second-plan--palmier-gauche', 400), ('palmier-droit', 'second-plan--palmier-droit', 384),
                           ('palmier-avant', 'premier-plan--palmier-avant', 640), ('palmier-vert', 'second-plan--palmier-vert', 256),
                           ('palais', 'fond--chateau-de-la-princesse', 768)]:
    s.image(nom, reduit(E / f'{fichier}.png', T / f'{nom}.png', haut))
# Le palais se perd dans la brume à sa base.
im = Image.open(T / 'palais.png').convert('RGBA')
a = np.asarray(im).copy()
a[..., 3] = a[..., 3] * np.clip((a.shape[0] - np.mgrid[:a.shape[0], :a.shape[1]][0]) / (a.shape[0] * .16), 0, 1)
Image.fromarray(a).quantize(192, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / 'palais.png', optimize=True)
s.affiche('furniture', 'coeur-gauche', 'coeur-gauche', -2925, 2020, 1950)
s.affiche('furniture', 'palmier-gauche', 'palmier-gauche', -1922, 2060, 1560)
s.affiche('furniture', 'coeur-centre', 'coeur-centre', 1898, 2140, 1250)
s.affiche('furniture', 'palmier-droit', 'palmier-droit', 3890, 1960, 1450)
s.affiche('scenery', 'palmier-avant-gauche', 'palmier-avant', -3230, -2400, 1700, y=H + 60)
s.affiche('scenery', 'palmier-avant-droit', 'palmier-avant', 4195, -2420, 1650, y=H)
s.affiche('furniture', 'palmier-vert', 'palmier-vert', 9900, 6000, 1500, y=-300)

# --- Parasols ----------------------------------------------------------------------------------
toile = np.zeros((128, 256, 4), np.float32)
yy, xx = np.mgrid[:128, :256]
raies = (np.floor(xx / 256 * 2) % 2)[..., None]
ombre = (1 - .22 * (yy / 127))[..., None]
toile[..., :3] = (np.array([233, 30, 96]) * (1 - raies) + np.array([247, 244, 242]) * raies) * ombre
toile[..., 3] = 255
s.image('toile', ecrit(toile, T / 'toile.png'))
bois = np.zeros((8, 8, 4), np.float32)
bois[:] = [150, 96, 66, 255]
s.image('bois', ecrit(bois, T / 'bois.png'))


def parasol(nom, x, y, z, rayon=235, creux=95, pente=32):
    """Toile à huit pans inclinée vers l'avant ; (x, y, z) est le milieu de la toile."""
    a = np.arange(9) * np.pi / 4 + .3
    c, q = np.cos(np.radians(pente)), np.sin(np.radians(pente))
    tourne = lambda v: np.array([v[0], v[1] * c + v[2] * q, v[2] * c - v[1] * q]) + [x, y, z]
    bords = [tourne((rayon * np.cos(b), -creux / 2, rayon * np.sin(b))) for b in a]
    sommet = tourne((0, creux / 2, 0))
    p, t, f = [], [], []
    for i in range(8):
        n = len(p)
        u = .02 if i % 2 else .52
        p += [bords[i], bords[i + 1], sommet]
        t += [(u, .02), (u + .46, .02), (u + .23, .98)]
        f.append((n, n + 1, n + 2))
    s.maille('furniture', f'parasol-{nom}', 'toile', p, t, f)
    e, pied = 9, tourne((0, -y / c, 0))
    s.quad('furniture', f'mat-{nom}', 'bois', [pied - [e, 0, 0], pied + [e, 0, 0], np.array([x + e, y, z]), np.array([x - e, y, z])])


parasol('gauche', -3619, 235, 322)
parasol('droite-1', 3830, 270, 279)
parasol('droite-2', 3705, 235, -617)

# --- Lointain : palais, ciel -----------------------------------------------------------------
s.affiche('environment', 'palais', 'palais', 6700, 16000, 12400, y=-420)
ciel = np.zeros((512, 1024, 4), np.float32)
source = lit(ICI / 'elements/fond--ciel-et-mer.png')
ciel[:, :512, :3] = cv2.resize(source[..., :3], (512, 512), interpolation=cv2.INTER_AREA)
ciel[:, 512:] = ciel[:, 511::-1]
yy = np.mgrid[:512, :1024][0]
k = np.clip((yy - 440) / 72, 0, 1)[..., None]
ciel[..., :3] = ciel[..., :3] * (1 - k) + np.array([176, 236, 232]) * k
ciel[..., 3] = 255
s.image('ciel', ecrit(ciel, T / 'ciel.jpg', 86))
R, BAS, HAUT = 25500, H - 40, 13500
angles = np.radians(np.arange(0, 361, 45) + 22.5)
for i in range(8):
    a, b = angles[i + 1], angles[i]
    u0, u1 = (0, .5) if i % 2 else (.5, 1)
    s.quad('environment', f'ciel-{i}', 'ciel', [(R * np.cos(a), BAS, R * np.sin(a)), (R * np.cos(b), BAS, R * np.sin(b)),
                                                (R * np.cos(b), HAUT, R * np.sin(b)), (R * np.cos(a), HAUT, R * np.sin(a))],
           [(u0, .004), (u1, .004), (u1, .996), (u0, .996)])

if __name__ == '__main__':
    print(s.ecrit('fan_plage'))

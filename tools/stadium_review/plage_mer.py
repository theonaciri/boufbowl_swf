"""Peint la mer, l'écume et les bancs de sable autour du plateau, vus du dessus.

Le plan vient de la vue de haut officielle redressée ; les palmiers, le château et les
rayons qui le cachent sont retirés, puis tout est redessiné en aplats aux contours lisses.
Le côté gauche reprend l'élément `fond--mer-et-ecume`.
"""

import cv2
import numpy as np

from tools.stadium_review.cuisson import (
    deplie,
    depuis_source,
    ecrit,
    grille,
    melange,
    redessine,
)
from tools.stadium_review.vues import ATELIER, Vue

ICI = ATELIER / 'crea/6-plage'
H = -750
X0, X1, Z0, Z1 = -7000, 7000, -4600, 6200
T = (1120, 864)
coins = [(X0, H, Z0), (X1, H, Z0), (X1, H, Z1), (X0, H, Z1)]
P = grille(coins, T)
haut = Vue('6-plage', 'haut')
guide = depuis_source(haut, P)
p = haut.px(P)
hors = (p[..., 0] < 852) | (p[..., 0] > 1246) | (p[..., 1] < 290) | (p[..., 1] > 569)

caches = [
    [(440, 0), (712, 0), (690, 250), (440, 250)],                       # château
    [(228, 0), (470, 0), (430, 250), (300, 255), (285, 160), (225, 95)],  # arbre-cœur et palmier de gauche
    [(690, 0), (905, 0), (905, 118), (800, 252), (690, 252)],            # arbre-cœur du centre
    [(930, 0), (1120, 0), (1120, 130), (975, 330), (915, 330), (985, 130), (930, 95)],  # palmier de droite
    [(200, 520), (345, 510), (345, 660), (300, 690), (258, 660), (205, 650)],  # palmier avant gauche
    [(862, 530), (985, 530), (985, 640), (900, 700), (850, 690), (850, 640)],  # palmier avant droit
    [(700, 0), (1010, 0), (1010, 60), (900, 100), (700, 70)],            # rayons de lumière
    [(885, 60), (1000, 60), (985, 170), (900, 172)],                     # suite des rayons
    [(890, 330), (965, 330), (965, 500), (890, 500)],                     # parasols
    [(120, 0), (232, 0), (232, 60), (330, 100), (205, 165), (120, 130)],  # île du palais, posée à part
]
cache = np.zeros(T[::-1], np.uint8)
for poly in caches:
    cv2.fillPoly(cache, [np.array(poly, np.int32)], 1)
# Le plateau cache tout ce qu'il recouvre.
cv2.fillPoly(cache, [np.array([(212, 222), (930, 222), (935, 500), (905, 634), (722, 640), (722, 668), (214, 668)], np.int32)], 1)
fond = np.array([0, 128, 156], np.float32)
g = guide.copy()

# Couleurs de l'image promotionnelle ramenées à celles du jeu, mesurées là où les deux se voient.
jeu = deplie(Vue('6-plage', 'match-gauche'), 'fond--mer-et-ecume', P)
commun = (jeu[..., 3] > 250) & ~hors & (cache == 0)
A = np.c_[g[commun][:, :3], np.ones(commun.sum())]
M, *_ = np.linalg.lstsq(np.r_[A, np.diag([40, 40, 40, 1])], np.r_[jeu[commun][:, :3], np.c_[np.diag([40, 40, 40]), np.zeros(3)].T], rcond=None)
rgb = g[..., :3]
bleu = np.clip((rgb[..., 2] - rgb[..., 0]) / 110, 0, 1)[..., None]
corrige = np.dstack([rgb, np.ones(T[::-1])]) @ M
g[..., :3] = rgb * (1 - bleu) + np.clip(corrige, 0, 255) * bleu

# Base : la mer du jeu et des aplats là où l'image d'époque ne montre rien.
dessus = g.copy()
dessus[(cache > 0) | hors] = 0
g = np.zeros(T[::-1] + (4,), np.float32)
g[:] = [*fond, 255]


def aplat(points, couleur, flou=5, force=1.0):
    m = np.zeros(T[::-1], np.float32)
    courbe = np.array(points, np.float32)
    # Courbe fermée lissée par Chaikin.
    for _ in range(4):
        suivant = np.roll(courbe, -1, 0)
        courbe = np.stack([courbe * .75 + suivant * .25, courbe * .25 + suivant * .75], 1).reshape(-1, 2)
    cv2.fillPoly(m, [np.round(courbe * 16).astype(np.int32)], 1, cv2.LINE_AA, 4)
    m = cv2.GaussianBlur(m, (0, 0), flou)[..., None] * force
    g[..., :3] = g[..., :3] * (1 - m) + np.array(couleur, np.float32) * m
    g[..., 3] = np.maximum(g[..., 3], m[..., 0] * 255)


SABLE, OMBRE, ECUME, CYAN = (246, 214, 98), (226, 176, 62), (236, 253, 252), (22, 226, 232)
# Reflet du plateau dans l'eau, à gauche, et eau claire tout autour.
aplat([(172, 262), (235, 250), (330, 500), (330, 660), (196, 660)], (38, 160, 138), 5)
aplat([(150, 520), (214, 560), (214, 700), (330, 730), (330, 800), (180, 780), (120, 660)], CYAN, 16, .8)
aplat([(560, 668), (760, 668), (760, 770), (980, 770), (930, 830), (700, 800), (560, 740), (330, 760), (300, 700)], CYAN, 12, .85)
aplat([(930, 440), (1000, 420), (1030, 560), (1010, 700), (940, 760), (950, 640), (925, 560)], CYAN, 13, .8)
# Écume derrière le plateau, d'un arbre à l'autre.
aplat([(180, 212), (330, 176), (470, 186), (700, 168), (930, 196), (1010, 260), (1010, 330), (930, 300), (700, 222), (300, 232)], CYAN, 9, .95)
aplat([(300, 192), (420, 172), (470, 196), (420, 214), (330, 214)], ECUME, 4)
aplat([(560, 180), (640, 164), (700, 176), (690, 196), (600, 204)], ECUME, 4)
aplat([(760, 136), (850, 128), (930, 160), (880, 184), (800, 174)], ECUME, 4)
aplat([(178, 208), (230, 200), (262, 214), (222, 226), (182, 222)], ECUME, 3)
# Dunes au pied des arbres, contre le mur arrière.
aplat([(268, 236), (330, 212), (412, 214), (450, 236), (440, 262), (270, 262)], SABLE, 3)
aplat([(340, 226), (400, 220), (440, 240), (400, 250)], OMBRE, 8, .7)
aplat([(655, 236), (690, 186), (740, 172), (800, 186), (850, 216), (880, 246), (860, 262), (660, 262)], SABLE, 3)
aplat([(722, 214), (790, 194), (850, 226), (860, 256), (740, 256)], OMBRE, 9, .75)
# Vagues de l'avant et de la droite.
aplat([(230, 742), (330, 712), (470, 716), (600, 700), (700, 706), (640, 728), (480, 742), (330, 744), (250, 764)], ECUME, 3)
aplat([(560, 690), (650, 676), (716, 690), (700, 712), (600, 712)], ECUME, 3)
aplat([(690, 782), (800, 772), (930, 764), (1000, 730), (990, 770), (900, 796), (760, 802)], ECUME, 3)
aplat([(972, 470), (1000, 480), (1012, 580), (1000, 690), (972, 720), (984, 600)], ECUME, 4)
aplat([(960, 262), (990, 300), (994, 400), (972, 450), (968, 340)], ECUME, 4)
# Bancs de sable de l'avant.
aplat([(196, 640), (320, 638), (460, 662), (590, 660), (560, 690), (430, 700), (330, 694), (240, 716), (190, 700)], SABLE, 3)
aplat([(720, 660), (790, 636), (880, 634), (940, 660), (955, 710), (900, 752), (770, 756), (724, 730)], SABLE, 3)
aplat([(850, 640), (930, 650), (950, 700), (900, 746), (880, 690)], OMBRE, 12, .7)
aplat([(905, 300), (945, 296), (962, 360), (950, 440), (922, 470), (905, 440)], SABLE, 3)

# Le plan d'époque, partout où il se voit.
g = melange(g, dessus, 9)
peint = redessine(g, couleurs=34, taille=(1400, 1080), douceur=1.4, flou=1.3)
grand = grille(coins, (1400, 1080))
gauche = deplie(Vue('6-plage', 'match-gauche'), 'fond--mer-et-ecume', grand)
peint = melange(peint, gauche, 26)
# La mer du large, sans raccord visible avec la nappe lointaine.
h, w = peint.shape[:2]
yy, xx = np.mgrid[:h, :w]
bord = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]) / 70
k = np.clip(bord, 0, 1)[..., None]
peint[..., :3] = peint[..., :3] * k + fond * (1 - k)
ecrit(peint, ICI / 'textures/mer.jpg', 86)
ecrit(np.dstack([g[..., :3], np.full(T[::-1], 255)]), ATELIER / 'travail/rendu/mer-guide2.png')

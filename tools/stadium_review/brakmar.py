"""Construit l'arène de Brâkmar : un ring de métal posé sur la lave, dans une fosse ronde."""
import json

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
)
from tools.stadium_review.modele import AIRE, Stade
from tools.stadium_review.vues import ATELIER, Vue

ICI = ATELIER / 'crea/2-brakmar'
T, C = ICI / 'textures', ICI / 'couches'
vue = Vue('2-brakmar', 'ensemble')
s = Stade()
LAVE = -850
G, D, AV, AR = -3800, 3660, -1935, 1900


def cadre(points, image, x, y, w, h):
    """Lit un calque dessiné dans le cadrage de la capture."""
    p = vue.px(points)
    return preleve(image, (p[..., 0] - x) / w, 1 - (p[..., 1] - y) / h)


# --- Lave -----------------------------------------------------------------------------------------
X0, X1, Z0, Z1 = -8200, 8200, -5200, 5200
P = grille([(X0, LAVE, Z0), (X1, LAVE, Z0), (X1, LAVE, Z1), (X0, LAVE, Z1)], (1400, 888))
tuile = lit(C / 'lave-repetable.png')
pas = 2560
tx = ((P[..., 0] % pas) / pas * 1023).astype(np.float32)
tz = ((-P[..., 2] % pas) / pas * 1023).astype(np.float32)
lave = cv2.remap(cv2.GaussianBlur(tuile, (0, 0), 1.1), tx, tz, cv2.INTER_LINEAR)
# La fosse s'assombrit contre les murs.
r = np.hypot(P[..., 0], P[..., 2] + 2800)
k = (1 - .75 * np.clip((r - 5900) / 1500, 0, 1))[..., None]
lave[..., :3] *= k
vraie = cadre(P, lit(C / 'lave-complete.png'), 0, 0, 1024, 600)
p = vue.px(P)
vraie[(p[..., 0] < 3) | (p[..., 0] > 1021) | (p[..., 1] < 3) | (p[..., 1] > 597)] = 0
lave = melange(lave, vraie, 60)
# Le ring projette son ombre sur la lave, devant lui.
m = ((np.abs(P[..., 0] - 40) < 3950) & (P[..., 2] > -3700) & (P[..., 2] < 0)).astype(np.float32)
m = cv2.GaussianBlur(m, (0, 0), 26)[..., None]
lave[..., :3] *= 1 - .97 * np.clip(m * 1.25, 0, 1)
lave[..., 3] = 255
s.image('lave', ecrit(lave, T / 'lave.jpg', 84))
s.quad('environment', 'lave', 'lave', [(X0, LAVE, Z0), (X1, LAVE, Z0), (X1, LAVE, Z1), (X0, LAVE, Z1)], coupes=(5, 4))

# --- Mur de la fosse : un arc de cercle relevé sur le pied du mur (écart 45 cm) ---------------------
mur = lit(C / 'mur-repetable.png')
mur = cv2.resize(mur, (1024, 278), interpolation=cv2.INTER_AREA)
mur[..., 3] = 255
s.image('mur', ecrit(mur, T / 'mur.jpg', 86))
CX, CZ, R, HM = 0, -2820, 7440, 1950
n = 16
angles = np.radians(np.linspace(-22, 202, n + 1))
for i in range(n):
    a, b = angles[i + 1], angles[i]                      # vu de l'intérieur : de gauche à droite
    j = (n - 1 - i) % 4
    q = [(CX + R * np.cos(t), y, CZ + R * np.sin(t)) for t, y in ((a, LAVE), (b, LAVE), (b, LAVE + HM), (a, LAVE + HM))]
    s.quad('environment', f'mur-{i}', 'mur', q, [(j / 4, .004), ((j + 1) / 4, .004), ((j + 1) / 4, .996), (j / 4, .996)], double=False)

# --- Porte : le passage au sol, puis la grille dressée au fond ------------------------------------------
ZG, SEUIL = 3056, AR - 30
sol = deplie(vue, 'second-plan--porte-et-grille', grille([(-1230, 0, SEUIL), (900, 0, SEUIL), (900, 0, ZG), (-1230, 0, ZG)], (420, 230)))
face = deplie(vue, 'second-plan--porte-et-grille', grille([(-1230, 0, ZG), (900, 0, ZG), (900, 1350, ZG), (-1230, 1350, ZG)], (420, 266)))
sol, face = bouche(sol), bouche(face)
haut = np.flatnonzero(vue.px(grille([(-1230, 0, ZG), (900, 0, ZG), (900, 1350, ZG), (-1230, 1350, ZG)], (420, 266)))[:, 0, 1] > 1)[0]
face[:haut, :, :3] = face[haut:haut + 1, :, :3] * np.linspace(.35, 1, haut)[:, None, None]
atlas = np.concatenate([face, sol], 0)
s.image('porte', ecrit(atlas, T / 'porte.jpg', 88))
m = 230 / 496
s.quad('terrain', 'grille', 'porte', [(-1230, 0, ZG), (900, 0, ZG), (900, 1350, ZG), (-1230, 1350, ZG)], [(0, m + .004), (1, m + .004), (1, 1), (0, 1)])
s.quad('terrain', 'passage', 'porte', [(-1230, 0, SEUIL), (900, 0, SEUIL), (900, 0, ZG), (-1230, 0, ZG)], [(0, 0), (1, 0), (1, m - .004), (0, m - .004)], coupes=(2, 1))
# Joues du passage, au-dessus de la lave.
metal = cv2.resize(lit(C / 'cadre-metal.png'), (512, 96), interpolation=cv2.INTER_AREA)
metal[..., 3] = 255
s.image('metal', ecrit(metal, T / 'metal.jpg', 88))
for nom, x, sens in (('gauche', -1230, 1), ('droite', 900, -1)):
    q = [(x, LAVE, ZG), (x, LAVE, SEUIL), (x, 0, SEUIL), (x, 0, ZG)]
    s.quad('terrain', f'joue-{nom}', 'metal', q if sens > 0 else [q[1], q[0], q[3], q[2]], [(0, .02), (.3, .02), (.3, .55), (0, .55)], double=False)

# --- Cuves rouges, contre le mur ------------------------------------------------------------------------
cuve = lit(C / 'cuve-rouge.png')
im = Image.fromarray(np.clip(cuve, 0, 255).astype(np.uint8), 'RGBA')
im.quantize(160, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / 'cuve.png', optimize=True)
s.image('cuve', T / 'cuve.png')
for nom, signe in (('gauche', -1), ('droite', 1)):
    t = np.radians(90 - signe * 23.5)
    c = np.array([CX + (R - 90) * np.cos(t), 0, CZ + (R - 90) * np.sin(t)])
    d = np.array([np.sin(t), 0, -np.cos(t)]) * 760
    q = [c - d + [0, LAVE + 120, 0], c + d + [0, LAVE + 120, 0], c + d + [0, LAVE + 1230, 0], c - d + [0, LAVE + 1230, 0]]
    s.quad('terrain', f'cuve-{nom}', 'cuve', q, [(0, 0), (1, 0), (1, 1), (0, 1)] if signe < 0 else [(1, 0), (0, 0), (0, 1), (1, 1)])

# --- Ring --------------------------------------------------------------------------------------------------
W, H = 1536, 790
RX0, RX1, RZ0, RZ1 = G - 60, D + 60, AV, AR
bordure = cadre(grille([(RX0, 0, RZ0), (RX1, 0, RZ0), (RX1, 0, RZ1), (RX0, 0, RZ1)], (W, H)), lit(C / 'cadre-complet.png'), 8, 133, 1002, 413)
bordure = bouche(bordure)
s.image('bordure', ecrit(bordure, T / 'bordure.jpg', 88))

x0, x1, z0, z1 = AIRE
uv = lambda q: [((a - RX0) / (RX1 - RX0), (c - RZ0) / (RZ1 - RZ0)) for a, _, c in q]
for nom, a0, a1, c0, c1, n_ in [('avant', G, D, AV, z0 + 6, (4, 1)), ('arriere', G, D, z1 - 6, AR, (4, 1)),
                               ('gauche', G, x0 + 6, z0 + 6, z1 - 6, (1, 2)), ('droite', x1 - 6, D, z0 + 6, z1 - 6, (1, 2))]:
    q = [(a0, 0, c0), (a1, 0, c0), (a1, 0, c1), (a0, 0, c1)]
    s.quad('ground', f'bordure-{nom}', 'bordure', q, uv(q), coupes=n_)
s.terrain('brakmar')
BAS, PG, PD = -760, -4300, 4110
calque = lit(C / 'cadre-complet.png')
avant = [(PG, BAS, AV), (PD, BAS, AV), (D, 0, AV), (G, 0, AV)]
s.image('tranche', ecrit(bouche(cadre(grille(avant, (1536, 160)), calque, 8, 133, 1002, 413)), T / 'tranche.jpg', 88))
s.quad('ground', 'tranche-avant', 'tranche', avant, coupes=(4, 1), double=False)
for nom, q in (('gauche', [(PG, BAS, AR), (PG, BAS, AV), (G, 0, AV), (G, 0, AR)]), ('droite', [(PD, BAS, AV), (PD, BAS, AR), (D, 0, AR), (D, 0, AV)])):
    f_ = bouche(cadre(grille(q, (768, 128)), calque, 8, 133, 1002, 413))
    # Dans les matchs filmés, le bas des côtés disparaît dans l'ombre.
    f_[..., :3] *= 1 - .8 * np.clip((np.arange(128) - 40) / 60, 0, 1)[:, None, None]
    s.image(f'tranche-{nom}', ecrit(f_, T / f'tranche-{nom}.jpg', 88))
    s.quad('ground', f'tranche-{nom}', f'tranche-{nom}', q, coupes=(2, 1), double=False)

# --- Pics : dressés sur la lave, hauteur triangulée entre les deux captures (écart 3 px) ------------------------------------------------
plan = json.loads((ICI / 'plan.json').read_text())
# Inclinaison vers le fond, par mètre de hauteur : pointes triangulées avec les vues d'un match filmé (écart 1 à 3 px).
PENCHE = {'pic-03': -.165, 'pic-06': -.053, 'pic-07': .09, 'pic-08': -.169, 'pic-12': .15, 'pic-13': .16}
for o in plan['objets']:
    if not o['id'].startswith('pic-'):
        continue
    nom = o['id']
    x, y, w, h = o['cadre_px']
    pied = vue.sol(*o['ancre_px'], LAVE)
    # Plan vertical passant par le pied, à peine penché vers le fond, comme les pointes mesurées.
    normale = np.array([0, -PENCHE.get(nom, .11), 1.0])

    def coin(u, v):
        d = vue.rayon(u, v)
        return vue.pos + d * ((pied - vue.pos) @ normale) / (d @ normale)

    q = [coin(x, y + h), coin(x + w, y + h), coin(x + w, y), coin(x, y)]
    im = Image.open(ICI / o['fichier']).convert('RGBA')
    im = im.resize((max(24, im.width // 2), im.height // 2), Image.LANCZOS)
    im.quantize(96, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(T / f'{nom}.png', optimize=True)
    s.image(nom, T / f'{nom}.png')
    num = int(nom[-2:])
    calque = 'terrain' if num <= 5 else 'ground' if num <= 11 else 'scenery'
    s.quad(calque, nom, nom, q)

if __name__ == '__main__':
    print(s.ecrit('fan_brakmar'))

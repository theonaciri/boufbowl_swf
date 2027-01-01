"""Construit le stade Wabbit 8 bits : des décors plats en pixels, dressés autour de la pelouse orange."""
import json

import numpy as np
from PIL import Image

from tools.stadium_review.modele import Stade
from tools.stadium_review.vues import ATELIER, Vue

ICI = ATELIER / 'crea/1-wabbit-8bit'
T, N = ICI / 'textures', ICI / 'natif'
vue = Vue('1-wabbit-8bit', 'ensemble')
s = Stade()
G, D, AV, AR = -3900, 3900, -1712, 1800
MER = -760


def pixels(nom, im, facteur):
    """Agrandit au plus proche voisin : les pixels restent nets quand le jeu lisse l'image."""
    if not isinstance(im, Image.Image):
        im = Image.open(im)
    im = im.convert('RGBA')
    im = im.resize((im.width * facteur, im.height * facteur), Image.NEAREST)
    plein = im.getextrema()[3][0] == 255
    im = im.convert('RGB').quantize(255) if plein else im.quantize(255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    im.save(T / f'{nom}.png', optimize=True)
    return s.image(nom, T / f'{nom}.png')


def carte(calque, nom, image, boite, z):
    """Panneau vertical, à la place exacte qu'il occupe dans la capture ; `boite` : u0, v0, u1, v1."""
    u0, v0, u1, v1 = boite
    s.quad(calque, nom, image, [vue.plan(u0, v1, 'z', z), vue.plan(u1, v1, 'z', z), vue.plan(u1, v0, 'z', z), vue.plan(u0, v0, 'z', z)])


# --- Mer de pixels, tout autour ---------------------------------------------------------------------
vague = Image.open(N / 'contour--bord-avant-et-cascades.png').convert('RGBA').crop((0, 30, 88, 66))
fond = np.asarray(vague).copy()
trou = fond[..., 3] < 200
fond[trou] = [0, 128, 246, 255]
Image.fromarray(fond).resize((704, 288), Image.NEAREST).convert('RGB').quantize(64).save(T / 'mer.png', optimize=True)
s.image('mer', T / 'mer.png', repete=True)
ZF = 2420
pas = 1250
for nom, z0, z1, n in (('mer-avant', -9000, ZF, (5, 3)), ('mer-fond', ZF, 20000, (5, 3))):
    q = [(-21000, MER, z0), (21000, MER, z0), (21000, MER, z1), (-21000, MER, z1)]
    s.quad('environment', nom, 'mer', q, [(x / pas, z / pas * 2.4) for x, _, z in q], coupes=n)

# --- Toile du fond, prolongée en miroir et vers le haut par le ciel -----------------------------------
im = Image.open(N / 'fond--decor-arriere.png').convert('RGB')
ciel = Image.new('RGB', (im.width, 40), im.getpixel((256, 0)))
toile = Image.new('RGB', (im.width, im.height + 40))
toile.paste(ciel, (0, 0))
toile.paste(im, (0, 40))
pixels('toile', toile, 4)
bas, haut = vue.plan(0, 178, 'z', ZF), vue.plan(0, -80, 'z', ZF)
x0, x1 = bas[0], vue.plan(1024, 178, 'z', ZF)[0]
large = x1 - x0
for i in range(-2, 3):
    u = (0, 1) if i % 2 == 0 else (1, 0)
    q = [(x0 + i * large, bas[1], ZF), (x1 + i * large, bas[1], ZF), (x1 + i * large, haut[1], ZF), (x0 + i * large, haut[1], ZF)]
    s.quad('environment', f'toile-{i + 2}', 'toile', q, [(u[0], 0), (u[1], 0), (u[1], 1), (u[0], 1)])

# --- Sol : la pelouse orange se prolonge derrière et sur les côtés ----------------------------------------
sol = np.zeros((32, 32, 4), np.uint8)
sol[:] = [255, 158, 10, 255]
sol[::8], sol[:, ::8] = [244, 143, 6, 255], [244, 143, 6, 255]
pixels('sol', Image.fromarray(sol), 4)
s.images['sol'] = (s.images['sol'][0], True)
x0_, x1_, z0_, z1_ = -3464, 3445, -1708, 1747
for nom, a0, a1, c0, c1 in (('fond', G, D, z1_ - 4, AR), ('estrade', -520, 380, AR - 2, 2260), ('gauche', G, x0_ + 4, z0_ + 4, z1_ - 4), ('droite', x1_ - 4, D, z0_ + 4, z1_ - 4)):
    q = [(a0, -2, c0), (a1, -2, c0), (a1, -2, c1), (a0, -2, c1)]
    s.quad('ground', f'sol-{nom}', 'sol', q, [(x / 800, z / 800) for x, _, z in q], coupes=(3, 1) if a1 - a0 > 2000 else (1, 2) if c1 - c0 > 2000 else (1, 1))
# Couleurs mesurées sur la capture (écart 5,5 -> 2,9).
s.terrain('wabbits', couleurs=[[1.017, -.044, -.062, 8.4], [.091, .838, .052, 2.6], [-.079, .027, .964, 8.7]], copie=T / 'aire-de-jeu.jpg')

# --- Bord avant et cascades ----------------------------------------------------------------------------
face = Image.open(N / 'contour--bord-avant-et-cascades.png').convert('RGBA')
a = np.asarray(face).copy()
trou = a[..., 3] < 200
a[trou] = [0, 128, 246, 255]
# Les dix premières lignes montrent encore la pelouse.
pixels('face', Image.fromarray(a[10:]), 4)
h0, h1 = vue.plan(130, 602, 'z', AV - 10), vue.plan(900, 482, 'z', AV - 10)
lf = h1[0] - h0[0]
haut_face = 14                                     # passe sous la pelouse : sans cela, la mer se voit dans l'interstice
for i in (-1, 0, 1):
    u = (0, 1) if i == 0 else (1, 0)
    a0, a1 = h0[0] + i * lf, h1[0] + i * lf
    b0, b1 = max(a0, G), min(a1, D)
    w0, w1 = (u[0] + (u[1] - u[0]) * (b - a0) / lf for b in (b0, b1))
    s.quad('terrain', f'face-{i + 1}', 'face', [(b0, h0[1], AV - 10), (b1, h0[1], AV - 10), (b1, haut_face, AV - 10), (b0, haut_face, AV - 10)],
           [(w0, 0), (w1, 0), (w1, 1), (w0, 1)], coupes=(2, 1))
for nom, x, q in (('gauche', G, [(G, h0[1], AR), (G, h0[1], AV), (G, 0, AV), (G, 0, AR)]), ('droite', D, [(D, h0[1], AV), (D, h0[1], AR), (D, 0, AR), (D, 0, AV)])):
    s.quad('terrain', f'face-{nom}', 'face', q, [(0, 0), (1, 0), (1, 1), (0, 1)], double=False)

# --- Personnages et accessoires ------------------------------------------------------------------------------
plan = {o['id']: o for o in json.loads((ICI / 'plan.json').read_text())['objets']}
PROFONDEUR = {'citrouille-mecanique': 2150, 'pilote-gauche': 2140, 'pilote-droit': 2140, 'pilier-wabbit-1': 1960, 'pilier-wabbit-2': 1960,
              'carotte-geante': 2250, 'cloture-gauche': 1840, 'cloture-droite': 1840, 'wabbit-casque-fronce': 1800, 'hibou': 2200,
              'butte-1': 1880, 'butte-2': 1880, 'butte-3': 1880, 'spectateur-lunettes': 2300, 'spectateur-roux': 2300, 'spectateur-blond': 2300}
# Centre, pied et taille de pixel, calculés sur la capture là où `plan.json` restait décalé de 5 à 40 pixels.
CALAGE = {'buissons-gauche': (30.7, 682.8, 11.86, 7.81), 'buissons-droite': (995.4, 673.9, 11.18, 8.02), 'pilier-gauche': (349.6, 611.0, 3.16, 2.569),
          'pilier-central': (518.3, 664.1, 4.828, 3.831), 'pilier-droit': (685.6, 631.2, 3.79, 2.958), 'pilier-wabbit-1': (168.5, 195.3, 1.834, 1.755), 'pilier-wabbit-2': (392.4, 193.5, 2.038, 1.928),
          'cloture-gauche': (71.8, 175.5, 1.495, 1.393), 'cloture-droite': (954.4, 175.3, 1.581, 1.35), 'carotte-geante': (242.0, 142.5, 2.943, 1.932),
          'wabbit-orange': (468.9, 169.5, 1.926, 1.615)}
GRILLE = {'butte-1': (3.36, 3.5), 'butte-2': (3.36, 3.6), 'butte-3': (3.4, 3.6), 'hibou': (1.6, 2.3), 'spectateur-lunettes': (1.8, 1.7),
          'spectateur-roux': (1.8, 1.7), 'spectateur-blond': (1.8, 1.7)}
faites = {}
for nom, o in plan.items():
    if nom in ('decor-arriere', 'rangee-arbres', 'bord-avant-et-cascades', 'buisson-du-canal') or 'texture' not in o or '--' in o['texture']:
        continue
    source = ICI / o['texture']
    cle = source.stem
    im = Image.open(source)
    if cle == 'butte-quadrillee' and cle not in faites:
        b = np.asarray(im.convert('RGBA')).copy()
        clair = b[..., 1] > 90
        b[clair, :3] = np.clip(b[clair, :3] * 1.0 + [12, 28, 14], 0, 255)
        im = Image.fromarray(b)
    if cle not in faites:
        faites[cle] = pixels(cle, im, 5 if im.width > 100 else 8)
    u, v, gx, gy = CALAGE.get(nom) or (*o['repere_image_px'], *(GRILLE.get(nom) or o['grille_px']))
    avant = nom in ('pilier-central', 'pilier-gauche', 'pilier-droit', 'buissons-gauche', 'buissons-droite')
    z = {'pilier-central': -2350, 'pilier-gauche': -2250, 'pilier-droit': -2300}.get(nom, -2450) if avant else PROFONDEUR.get(nom, 1765)
    w, h = im.width * gx, im.height * gy
    # Les piliers descendent sous la pelouse : peints avant elle, elle les coupe au bon endroit.
    carte('scenery' if avant else 'terrain' if nom.startswith('pilier-wabbit') else 'furniture', nom, cle, (u - w / 2, v - h, u + w / 2, v), z)
# Les trois bustes plantés dans les buissons de droite, repris à gauche et à droite de la capture.
for i, (cle, x) in enumerate([('buissons-gauche', -3650), ('buissons-droite', 3650)]):
    s.panneau('terrain', f'carotte-coin-{i}', cle, x, 1900, largeur=900, y=-250)

# --- Rail d'arbres suspendu devant la foule -------------------------------------------------------------------
pixels('rail', N / 'seuls/arbre-et-rail.png', 6)
s.images['rail'] = (s.images['rail'][0], True)
zr = 1730
# Origine, période et hauteurs du motif, calculées sur la capture.
gauche, droite = vue.plan(0, 25.5, 'z', zr), vue.plan(1024, 101.2, 'z', zr)
periode = (vue.plan(139.76, 62, 'z', zr) - vue.plan(0, 62, 'z', zr))[0]
origine = vue.plan(113.8, 62, 'z', zr)[0]
q = [(-6900, droite[1], zr), (6900, droite[1], zr), (6900, gauche[1], zr), (-6900, gauche[1], zr)]
s.quad('furniture', 'rail', 'rail', q, [((x - origine) / periode, v_) for (x, _, _), v_ in zip(q, (.004, .004, .996, .996))], coupes=(4, 1))

if __name__ == '__main__':
    print(s.ecrit('fan_wabbit'))

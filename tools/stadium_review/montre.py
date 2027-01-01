"""Compare un modèle à ses images d'époque et montre l'ouverture et la vue de jeu.  montre.py <stade> [vues...]"""
import sys

from PIL import Image

from tools.stadium_review import rendu
from tools.stadium_review.modele import RACINE
from tools.stadium_review.vues import ATELIER, CAMERAS, Vue

MODELES = {'6-plage': 'fan_plage', '1-wabbit-8bit': 'fan_wabbit', '3-kara': 'fan_kara', '2-brakmar': 'fan_brakmar', '4-frigost': 'fan_frigost',
           '5-foret': 'fan_foret', '7-bonta': 'fan_bonta', '8-ballotin': 'fan_ballotin'}

stade, *choix = sys.argv[1:]
m = rendu.charge(RACINE / f'assets/models/stadiums/{MODELES[stade]}/model.dae')
s = ATELIER / f'crea/{stade}/comparaisons'
s.mkdir(exist_ok=True)
for (st, nom) in CAMERAS:
    if st == stade and (not choix or nom in choix):
        Vue(stade, nom).compare(m, s / f'{nom}.png')
JEU = {'jeu': (270, 30, 18, (0, 0, 0)), 'jeu-22': (270, 30, 22, (-1500, 0, 0)), 'biais-g': (210, 30, 25, (1300, 0, 0)), 'biais-d': (330, 30, 25, (-1300, 0, 0))}
OUV = {'6-plage': [(250 + 20 * t, 6 + 34 * t, 13 + 5 * t, (550 * (1 - t), 0, 2000 * (1 - t)), 0) for t in (0, .25, .5, .75, 1)],
       '1-wabbit-8bit': [(90 + 180 * t, 89, 150 - 132 * t, (0, 0, 0), 0) for t in (.3, .6, .8, .95)] + [(270, 60, 18, (0, 0, 0), 0)],
       '3-kara': [(270, 9 + 41 * t, 12 + 3 * t, (0, 0, 0), 80 * (1 - t)) for t in (0, .25, .5, .75, 1)],
       '4-frigost': [(310 - 40 * min(1, t * 1.25), 8 + 32 * max(0, t - .4) / .6, 13 + 5 * t, (0, 0, 1000 * (1 - t)), 50) for t in (0, .25, .5, .75, 1)],
       '5-foret': [(270, 32 - 6 * t, 43 - 26 * t, (-300, 0, 500), 0) for t in (0, .25, .5, .75, 1)],
       '7-bonta': [(270, 16 + 24 * t, 13, (0, 0, 2000 * (1 - t)), 210) for t in (0, .25, .5, .75, 1)],
       '8-ballotin': [(270, 30, 22, (-2800, 0, 0), 0), (330, 30, 22, (-900, 0, 0), 0), (300, 48, 20, (0, 0, 0), 0), (270, 65, 18, (0, 0, 0), 0), (210, 30, 22, (900, 0, 0), 0)],
       '2-brakmar': [(210 + 60 * t, 20 + 45 * t, 18 - 8 * t, (0, 0, 0), 0) for t in (0, .25, .5, .75, 1)]}
if not choix or 'jeu' in choix:
    W, Hh = 640, 375
    p = Image.new('RGB', (W * 3, Hh * 3))
    vues = list(JEU.values()) + OUV[stade]
    for i, v in enumerate(vues):
        az, el, z, c, *d = v
        im = rendu.rend(m, az, el, z, c, (0, d[0] if d else 0)).resize((W, Hh))
        p.paste(im, (W * (i % 3), Hh * (i // 3)))
    p.save(s / 'jeu.png')
print(sum(len(x[1]) for x in m), 'triangles', len({id(x[2]) for x in m}), 'objets')

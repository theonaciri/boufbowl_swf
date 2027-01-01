"""Ressemblance entre un élément refait et sa source.

usage: python3 -m tools.stadium_review.note <stade> [élément]     exemple : 6-plage
Les dossiers sont ceux de .local/stades.
Lit   validation/<stade>/elements/<plan>--<nom>.png            la source, à sa taille d'origine
      crea/<stade>/elements/<plan>--<nom>.png                  l'élément refait, RGBA, N fois plus grand (N entier)
      crea/<stade>/masques/<plan>--<nom>.png                   gris, taille de la source : 255 élément visible, 0 décor visible derrière lui, 128 caché ou douteux
Mesure sur la source, sans les zones à 128 :
  couleur   100 - écart moyen de couleur (adouci d'un pixel, contre le bruit de compression)
  contour   surface commune entre l'élément refait et sa silhouette visible
  detail    SSIM de la luminance, sévère avec une source compressée
  vu        part de l'image source qui sert vraiment à la mesure
  note      50 % couleur, 30 % détail, 20 % contour : c'est elle qui doit approcher 98
            repères : image floutée de 3 pixels 87, décalée d'un pixel 95, réduite à 8 tons par canal 98
"""
import glob
import os
import sys

import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.local/stades')


def mesure(source, rendu, masque):
    h, l = source.shape[:2]; H, L = rendu.shape[:2]
    n = L / l
    if H != round(h * n) or abs(n - round(n)) > 1e-6: raise ValueError(f"taille {L}x{H}, attendu un multiple entier de {l}x{h}")
    if rendu.shape[2] != 4: raise ValueError("RGBA attendu")
    if masque.shape != (h, l): raise ValueError("masque à la taille de la source attendu")
    a = rendu[..., 3:].astype(float) / 255; petit = lambda i: cv2.resize(i, (l, h), interpolation=cv2.INTER_AREA)
    alpha = petit(a[..., 0]); pre = petit(rendu[..., :3] * a); couleur = pre / np.maximum(alpha, 1e-3)[..., None]
    vu, dehors = masque > 200, masque < 60
    # Hors de l'élément, la source montre autre chose : la remplacer par le rendu évite de compter le décor.
    s = np.where(vu[..., None], source, couleur); flou = lambda i: cv2.GaussianBlur(i.astype(float), (0, 0), 1.0)
    dur = cv2.erode(vu.astype("u1"), np.ones((3, 3), "u1")) > 0; zone = dur if dur.sum() > 50 else vu
    c = 100 - 100 * np.abs(flou(s) - flou(couleur))[zone].mean() / 255
    p, juge = alpha > 0.5, vu | dehors
    k = 100 * (p & vu).sum() / max(1, ((p | vu) & juge).sum())
    gris = lambda i: cv2.cvtColor(np.clip(cv2.GaussianBlur(i.astype(float), (0, 0), 0.7), 0, 255).astype("u1"), cv2.COLOR_BGR2GRAY)
    _, carte = ssim(gris(s), gris(couleur), full=True, gaussian_weights=True, sigma=1.5, use_sample_covariance=False)
    d = 100 * carte[zone].mean()
    return dict(couleur=c, contour=k, detail=d, vu=100 * vu.mean(), note=0.5 * c + 0.3 * d + 0.2 * k, n=round(n))


if __name__ == "__main__":
    stade = sys.argv[1]; un = sys.argv[2] if len(sys.argv) > 2 else ""; T = []
    for f in sorted(glob.glob(f"{R}/validation/{stade}/elements/*.png")):
        nom = os.path.basename(f)[:-4]
        if un and un not in nom: continue
        g, m = f"{R}/crea/{stade}/elements/{nom}.png", f"{R}/crea/{stade}/masques/{nom}.png"
        if not (os.path.exists(g) and os.path.exists(m)): print(f"{nom:32} absent"); T.append(None); continue
        try: r = mesure(cv2.imread(f), cv2.imread(g, cv2.IMREAD_UNCHANGED), cv2.imread(m, 0))
        except ValueError as e: print(f"{nom:32} {e}"); T.append(None); continue
        T.append(r); print(f"{nom:32} note {r['note']:5.1f}  couleur {r['couleur']:5.1f}  contour {r['contour']:5.1f}  detail {r['detail']:5.1f}  vu {r['vu']:3.0f}%  x{r['n']}")
    b = [r for r in T if r]
    if b: print(f"{len(b)}/{len(T)} éléments, note moyenne {np.mean([r['note'] for r in b]):.1f}, la plus basse {min(r['note'] for r in b):.1f}, détail moyen {np.mean([r['detail'] for r in b]):.1f}")

"""Rend un stade COLLADA avec la caméra du jeu, sans lancer le jeu.

    python3 -m tools.stadium_review.rendu <model.dae> <sortie.png> \
        [--azimut 270] [--elevation 30] [--zoom 18] [--centre x,y,z] [--decalage dx,dy] \
        [--rayon 10000] [--taille 1024x600] [--calques environment,terrain,...]

Mêmes règles que le client : calques peints dans l'ordre du jeu, faces triées par
profondeur moyenne dans chaque calque, faces arrière cachées sauf `double_sided` (déclaré dans la géométrie),
nœuds `node-bb*` tournés vers la caméra, aucun éclairage.
"""
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

C = '{http://www.collada.org/2005/11/COLLADASchema}'
CALQUES = ['environment', 'terrain', 'ground', 'furniture', 'scenery']
PROCHE = 200.0


def matrice(noeud):
    """Transformation d'un nœud, dans l'ordre où COLLADA la déclare."""
    m = np.eye(4)
    for t in noeud:
        nom = t.tag.replace(C, '')
        if nom not in ('matrix', 'translate', 'rotate', 'scale'):
            continue
        v = np.array(t.text.split(), float)
        n = np.eye(4)
        if nom == 'matrix':
            n = v.reshape(4, 4)
        elif nom == 'translate':
            n[:3, 3] = v
        elif nom == 'scale':
            n[:3, :3] = np.diag(v)
        else:
            axe, angle = v[:3], np.radians(v[3])
            norme = np.linalg.norm(axe)
            if norme:
                x, y, z = axe / norme
                k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
                n[:3, :3] = np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k
        m = m @ n
    return m


def charge(chemin):
    """Triangles du modèle : (calque, points Nx3x3 du jeu, uv Nx3x2, image, deux côtés, répète, panneau)."""
    chemin = Path(chemin)
    racine = ET.parse(chemin).getroot()
    images = {i.get('id'): chemin.parent / i.find(C + 'init_from').text for i in racine.iter(C + 'image')}
    effets = {}
    for e in racine.iter(C + 'effect'):
        source = next((s.find(C + 'init_from').text for s in e.iter(C + 'surface') if s.find(C + 'init_from') is not None), None)
        couleur = next((c.text.split() for d in e.iter(C + 'diffuse') for c in d.iter(C + 'color')), None)
        effets['#' + e.get('id')] = (source, couleur)
    matieres = {m.get('id'): effets[m.find(C + 'instance_effect').get('url')] for m in racine.iter(C + 'material')}
    ouvertes = {}

    def texture(source, couleur):
        cle = source or tuple(couleur or ('0.5',) * 3)
        if cle not in ouvertes:
            if source:
                ouvertes[cle] = np.asarray(Image.open(images[source]).convert('RGBA'), np.float32)
            else:
                rgb = [float(c) * 255 for c in cle[:3]]
                ouvertes[cle] = np.full((1, 1, 4), rgb + [255], np.float32)
        return ouvertes[cle]

    formes = {}
    for g in racine.iter(C + 'geometry'):
        maille = g.find(C + 'mesh')
        sources = {}
        for s in maille.findall(C + 'source'):
            pas = int(s.find('.//' + C + 'accessor').get('stride'))
            sources['#' + s.get('id')] = np.array(s.find(C + 'float_array').text.split(), float).reshape(-1, pas)
        sommets = maille.find(C + 'vertices')
        sources['#' + sommets.get('id')] = sources[next(i.get('source') for i in sommets if i.get('semantic') == 'POSITION')]
        lots = []
        for t in maille.findall(C + 'triangles'):
            entrees = t.findall(C + 'input')
            pas = max(int(i.get('offset')) for i in entrees) + 1
            p = np.array(t.find(C + 'p').text.split(), int).reshape(-1, 3, pas)
            pos = uv = None
            for i in entrees:
                valeurs = sources[i.get('source')][p[:, :, int(i.get('offset'))]]
                if i.get('semantic') == 'VERTEX':
                    pos = valeurs[..., :3]
                elif i.get('semantic') == 'TEXCOORD' and uv is None:
                    uv = valeurs[..., :2]
            lots.append((t.get('material'), pos, uv if uv is not None else np.zeros(pos.shape[:2] + (2,))))
        for autre in ('polygons', 'polylist'):
            if maille.find(C + autre) is not None:
                raise ValueError(f'{g.get("id")} : seuls les <triangles> sont lus par le jeu')
        double = any(d.tag == C + 'double_sided' and d.text.strip() == '1' for d in g.iter())
        formes['#' + g.get('id')] = (lots, double)

    tout = []

    def parcours(noeud, m, calque, panneau):
        m = m @ matrice(noeud)
        nom = noeud.get('id') or ''
        for inst in noeud.findall(C + 'instance_geometry'):
            liens = {i.get('symbol'): i.get('target')[1:] for i in inst.iter(C + 'instance_material')}
            lots, double = formes[inst.get('url')]
            for symbole, pos, uv in lots:
                cible = liens.get(symbole, symbole)
                source, couleur = matieres[cible]
                monde = pos @ m[:3, :3].T + m[:3, 3]
                tout.append((calque, monde[..., [0, 2, 1]], uv, texture(source, couleur), double,
                             cible.startswith('repeat-'), panneau or nom.startswith('node-bb')))
        for enfant in noeud.findall(C + 'node'):
            parcours(enfant, m, calque, panneau or nom.startswith('node-bb'))

    for noeud in racine.find('.//' + C + 'visual_scene').findall(C + 'node'):
        nom = noeud.get('id') or ''
        calque = next((c for c in CALQUES if nom.startswith('node-' + c)), 'furniture')
        parcours(noeud, np.eye(4), calque, False)
    return tout


def camera(azimut, elevation, rayon, centre):
    """Position et repère (droite, haut, avant) de `BoufbowlCamera`."""
    e, a = np.radians(elevation), np.radians(azimut)
    position = np.array(centre, float) + rayon * np.array([np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)])
    avant = np.array(centre, float) - position
    avant /= np.linalg.norm(avant)
    droite = np.cross(np.array([0, 1.0, 0]), avant)
    droite = droite / np.linalg.norm(droite) if np.linalg.norm(droite) > 1e-6 else np.array([1.0, 0, 0])
    return position, np.array([droite, np.cross(avant, droite), avant])


def coupe(vue, uv):
    """Coupe un triangle au plan proche ; rend une liste de triangles."""
    dedans = vue[:, 2] > PROCHE
    if dedans.all():
        return [(vue, uv)]
    if not dedans.any():
        return []
    points = []
    for i in range(3):
        j = (i + 1) % 3
        if dedans[i]:
            points.append((vue[i], uv[i]))
        if dedans[i] != dedans[j]:
            t = (PROCHE - vue[i, 2]) / (vue[j, 2] - vue[i, 2])
            points.append((vue[i] + t * (vue[j] - vue[i]), uv[i] + t * (uv[j] - uv[i])))
    return [(np.array([points[0][0], points[k][0], points[k + 1][0]]),
             np.array([points[0][1], points[k][1], points[k + 1][1]])) for k in range(1, len(points) - 1)]


def peint(toile, ecran, z, uv, image, repete):
    """Peint un triangle, texture corrigée en perspective et lissée."""
    h, w = toile.shape[:2]
    x0, y0 = np.floor(ecran.min(0)).astype(int)
    x1, y1 = np.ceil(ecran.max(0)).astype(int) + 1
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
    if x0 >= x1 or y0 >= y1:
        return
    a, b, c = ecran
    aire = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(aire) < 1e-9:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    l1 = ((xx - a[0]) * (c[1] - a[1]) - (yy - a[1]) * (c[0] - a[0])) / aire
    l2 = ((b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0])) / aire
    l0 = 1 - l1 - l2
    dedans = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
    if not dedans.any():
        return
    poids = np.stack([l0[dedans], l1[dedans], l2[dedans]], 1) / z
    poids /= poids.sum(1, keepdims=True)
    u, v = (poids @ uv).T
    ih, iw = image.shape[:2]
    if repete:
        u, v = u % 1, v % 1
    px = np.clip(u * iw - 0.5, 0, iw - 1)
    py = np.clip((1 - v) * ih - 0.5, 0, ih - 1)
    ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
    jx, jy = np.minimum(ix + 1, iw - 1), np.minimum(iy + 1, ih - 1)
    fx, fy = (px - ix)[:, None], (py - iy)[:, None]
    couleur = ((image[iy, ix] * (1 - fx) + image[iy, jx] * fx) * (1 - fy)
               + (image[jy, ix] * (1 - fx) + image[jy, jx] * fx) * fy)
    alpha = couleur[:, 3:] / 255
    zone = toile[y0:y1, x0:x1]
    zone[dedans] = zone[dedans] * (1 - alpha) + couleur[:, :3] * alpha


def rend(modele, azimut=270, elevation=30, zoom=18, centre=(0, 0, 0), decalage=(0, 0), rayon=10000,
         taille=(1024, 600), calques=None, fond=(0, 0, 0), arriere=False):
    """Image du stade ; `modele` vient de `charge`."""
    w, h = taille
    toile = np.empty((h, w, 3), np.float32)
    toile[:] = fond
    position, repere = camera(azimut, elevation, rayon, centre)
    echelle = zoom * 100
    for calque in calques or CALQUES:
        faces = []
        for nom, points, uv, image, double, repete, panneau in modele:
            if nom != calque:
                continue
            vue = (points - position) @ repere.T
            if panneau:
                # Un nœud node-bb devient une image face à la caméra, centrée sur lui ; sa hauteur est sa profondeur.
                milieu = vue.reshape(-1, 3).mean(0)
                taille_x, taille_y = np.ptp(points[..., 0]), np.ptp(points[..., 2])
                coins = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) / 2 * [taille_x, taille_y]
                p = np.c_[coins, np.zeros(4)] + milieu
                q = np.array([[0, 0], [1, 0], [1, 1], [0, 1.0]])
                vue, uvs = p[[[0, 1, 2], [0, 2, 3]]], q[[[0, 1, 2], [0, 2, 3]]]
            else:
                uvs = uv
            for t, s in zip(vue, uvs):
                for v, q in coupe(t, s):
                    ecran = np.c_[w / 2 + decalage[0] + echelle * v[:, 0] / v[:, 2],
                                  h / 2 + decalage[1] - echelle * v[:, 1] / v[:, 2]]
                    (ax, ay), (bx, by), (cx, cy) = ecran
                    face = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                    if not (double or panneau or arriere) and face >= 0:
                        continue
                    faces.append((v[:, 2].mean(), ecran, v[:, 2], q, image, repete))
        faces.sort(key=lambda f: -f[0])
        for _, ecran, z, q, image, repete in faces:
            peint(toile, ecran, z, q, image, repete)
    return Image.fromarray(np.clip(toile + 0.5, 0, 255).astype(np.uint8))


def nombres(texte):
    return tuple(float(x) for x in texte.replace('x', ',').split(','))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('modele')
    p.add_argument('sortie')
    p.add_argument('--azimut', type=float, default=270)
    p.add_argument('--elevation', type=float, default=30)
    p.add_argument('--zoom', type=float, default=18)
    p.add_argument('--rayon', type=float, default=10000)
    p.add_argument('--centre', type=nombres, default=(0, 0, 0))
    p.add_argument('--decalage', type=nombres, default=(0, 0))
    p.add_argument('--taille', type=nombres, default=(1024, 600))
    p.add_argument('--calques', type=lambda s: s.split(','))
    p.add_argument('--arriere', action='store_true', help='montre aussi les faces arrière')
    a = p.parse_args()
    m = charge(a.modele)
    rend(m, a.azimut, a.elevation, a.zoom, a.centre, a.decalage, a.rayon, tuple(int(x) for x in a.taille),
         a.calques, arriere=a.arriere).save(a.sortie)
    print(a.sortie, sum(len(x[1]) for x in m), 'triangles')

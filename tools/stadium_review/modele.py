"""Écrit un stade au format COLLADA que le jeu sait lire.

    from tools.stadium_review.modele import Stade
    s = Stade()
    s.terrain('sand')                                   # l'aire de jeu officielle, à sa place exacte
    s.image('palmier', 'elements/palmier.png')          # copie l'image et crée sa matière
    s.panneau('furniture', 'palmier-1', 'palmier', x=-2900, z=2100, largeur=900)   # posé au sol, debout
    s.quad('terrain', 'plage', 'sable', [(x,y,z) × 4], uv=[(u,v) × 4])
    s.maille('furniture', 'tribune', 'bois', points Nx3, uv Nx2, faces Mx3)
    s.boite('scenery', 'caisse', 'bois', centre=(x,y,z), taille=(lx,ly,lz), tourne=20)
    s.ecrit('fan_plage')                                # assets/models/stadiums/fan_plage

Repère du jeu : x vers la droite, y vers le haut, z vers le fond, en centimètres.
L'aire de jeu va de x = -3464 à 3446 et de z = -1708 (devant) à 1747 (fond), y = 0.
Calques, peints dans cet ordre : environment, terrain, ground, furniture, puis les
joueurs, puis scenery (premier plan, qui passe donc DEVANT les joueurs).
"""
import json
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
CALQUES = ('environment', 'terrain', 'ground', 'furniture', 'scenery')
# Coins de l'aire de jeu du modèle d'origine.
AIRE = (-3464.46, 3445.77, -1707.95, 1747.09)


class Stade:
    def __init__(self):
        self.images = {}
        self.objets = []

    def image(self, nom, chemin, repete=False):
        """Déclare une image (PNG avec transparence ou JPEG). `repete` : motif qui se répète."""
        self.images[nom] = (Path(chemin), repete)
        return nom

    def taille(self, nom):
        return Image.open(self.images[nom][0]).size

    def maille(self, calque, nom, image, points, uv, faces, double=True):
        assert calque in CALQUES, calque
        assert image in self.images, image
        points, uv = np.asarray(points, float), np.asarray(uv, float)
        assert len(points) == len(uv), 'un couple uv par sommet'
        assert nom not in [o[1] for o in self.objets], f'{nom} existe déjà'
        self.objets.append((calque, nom, image, points, uv, np.asarray(faces, int).reshape(-1, 3), double))

    def quad(self, calque, nom, image, coins, uv=((0, 0), (1, 0), (1, 1), (0, 1)), coupes=(1, 1), double=True):
        """Quatre coins vus de face : bas gauche, bas droite, haut droite, haut gauche (v = 0 en bas de l'image).

        `double=False` cache l'envers : à préférer pour un volume fermé."""
        coins, uv = np.asarray(coins, float), np.asarray(uv, float)
        nx, ny = coupes
        p, t, f = [], [], []
        for j in range(ny + 1):
            for i in range(nx + 1):
                a, b = i / nx, j / ny
                poids = np.array([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
                p.append(poids @ coins)
                t.append(poids @ uv)
        for j in range(ny):
            for i in range(nx):
                k = j * (nx + 1) + i
                f += [(k, k + 1, k + nx + 2), (k, k + nx + 2, k + nx + 1)]
        self.maille(calque, nom, image, p, t, f, double)

    def panneau(self, calque, nom, image, x, z, largeur=None, hauteur=None, y=0, tourne=0, penche=0):
        """Image debout, pied centré en (x, y, z). `tourne` autour de la verticale, `penche` vers l'arrière, en degrés."""
        w, h = self.taille(image)
        largeur = largeur or hauteur * w / h
        hauteur = hauteur or largeur * h / w
        a, b = np.radians(tourne), np.radians(penche)
        droite = np.array([np.cos(a), 0, np.sin(a)]) * largeur / 2
        haut = np.array([-np.sin(a) * np.sin(b), np.cos(b), np.cos(a) * np.sin(b)]) * hauteur
        pied = np.array([x, y, z], float)
        self.quad(calque, nom, image, [pied - droite, pied + droite, pied + droite + haut, pied - droite + haut])

    def affiche(self, calque, nom, image, x, z, hauteur, y=0):
        """Image toujours tournée vers la caméra (palmier, arbre) ; pied centré en (x, y, z)."""
        assert not self.images[image][1], 'une image répétée ne peut pas servir d’affiche'
        w, h = self.taille(image)
        d, r = hauteur * w / h / 2, hauteur / 2
        # Le jeu lit la hauteur dans la profondeur du maillage, couché à plat, et le tourne lui-même.
        c = np.array([x, y + r, z])
        self.quad(calque, f'bb-{nom}', image, [c + [-d, 0, -r], c + [d, 0, -r], c + [d, 0, r], c + [-d, 0, r]])

    def boite(self, calque, nom, image, centre, taille, tourne=0, uv=None, sans=()):
        """Boîte ; `uv` : {face: (u0, v0, u1, v1)} pour devant, derriere, gauche, droite, dessus ; `sans` : faces omises."""
        lx, ly, lz = np.asarray(taille, float) / 2
        a = np.radians(tourne)
        rot = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        cotes = {
            'devant': [(-lx, -ly, -lz), (lx, -ly, -lz), (lx, ly, -lz), (-lx, ly, -lz)],
            'derriere': [(lx, -ly, lz), (-lx, -ly, lz), (-lx, ly, lz), (lx, ly, lz)],
            'gauche': [(-lx, -ly, lz), (-lx, -ly, -lz), (-lx, ly, -lz), (-lx, ly, lz)],
            'droite': [(lx, -ly, -lz), (lx, -ly, lz), (lx, ly, lz), (lx, ly, -lz)],
            'dessus': [(-lx, ly, -lz), (lx, ly, -lz), (lx, ly, lz), (-lx, ly, lz)],
        }
        p, t, f = [], [], []
        for cote, coins in cotes.items():
            if cote in sans:
                continue
            u0, v0, u1, v1 = (uv or {}).get(cote, (0, 0, 1, 1))
            n = len(p)
            p += [rot @ np.array(c) + centre for c in coins]
            t += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            f += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
        self.maille(calque, nom, image, p, t, f)

    def terrain(self, theme, calque='ground', couleurs=None, copie=None):
        """Pose la texture officielle de l'aire de jeu ; ne pas la redessiner ni la déplacer.

        `couleurs` : matrice 3x4 mesurée sur les captures ; la texture corrigée est écrite dans `copie`."""
        art = json.loads((RACINE / 'resources/stadium_art.json').read_text())['textures'][theme]
        chemin = RACINE / art['path']
        w, h = Image.open(chemin).size
        x, y, lw, lh = art['region']
        if couleurs is not None:
            t = np.asarray(Image.open(chemin).convert('RGB'), float)
            t = np.dstack([t, np.ones(t.shape[:2])]) @ np.asarray(couleurs).T
            Image.fromarray(np.clip(t + .5, 0, 255).astype(np.uint8)).save(copie, quality=90, optimize=True, subsampling=0)
            chemin = Path(copie)
        self.image('aire-de-jeu', chemin)
        x0, x1, z0, z1 = AIRE
        u0, u1, v0, v1 = x / w, (x + lw) / w, 1 - (y + lh) / h, 1 - y / h
        self.quad(calque, 'aire-de-jeu', 'aire-de-jeu', [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)],
                  [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], coupes=(2, 1))

    def fond_tactique(self, theme, region=None):
        """Fond tactique d'origine et fonction pixel -> (x, z) : il montre le décor 3D vu du dessus, en haute définition."""
        art = json.loads((RACINE / 'resources/stadium_art.json').read_text())['textures'][theme]
        x, y, w, h = region or art['region']
        x0, x1, z0, z1 = AIRE
        return Image.open(RACINE / art['path']).convert('RGB'), lambda px, py: (x0 + (px - x) / w * (x1 - x0), z1 - (py - y) / h * (z1 - z0))

    def bilan(self):
        poids = sum(Path(c).stat().st_size for c, _ in self.images.values())
        return {'objets': len(self.objets), 'triangles': sum(len(o[5]) for o in self.objets),
                'images': len(self.images), 'poids_ko': round(poids / 1024)}

    def ecrit(self, nom_du_modele):
        """Écrit le modèle à sa place dans le jeu."""
        dossier = RACINE / 'assets/models/stadiums' / nom_du_modele
        (dossier / 'images').mkdir(parents=True, exist_ok=True)
        # Le terrain garde l'identifiant du modèle d'origine, que les contrôles du projet cherchent.
        ident = lambda nom, matiere: 'terrain_jpg' if nom == 'aire-de-jeu' else f'{matiere}-image'
        fichiers = {}
        for nom, (chemin, repete) in self.images.items():
            cible = f'{nom}{chemin.suffix.lower()}'
            shutil.copyfile(chemin, dossier / 'images' / cible)
            fichiers[nom] = (cible, f'repeat-{nom}' if repete else nom)
        # Le dossier images/ appartient à ce modèle : une image qui ne sert plus en sort.
        for reste in (dossier / 'images').iterdir():
            if reste.name not in {cible for cible, _ in fichiers.values()}:
                reste.unlink()
        nb = lambda v: ' '.join(format(float(x) + 0.0, '.7g') for x in np.asarray(v).ravel())
        s = ['<?xml version="1.0" encoding="utf-8"?>',
             '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">',
             '<asset><unit name="centimeter" meter="0.01"/><up_axis>Z_UP</up_axis></asset>', '<library_effects>']
        for nom, (cible, matiere) in fichiers.items():
            m = escape(matiere)
            s.append(f'<effect id="{m}"><profile_COMMON><newparam sid="{m}-surface"><surface type="2D"><init_from>{ident(nom, m)}</init_from>'
                     f'</surface></newparam><newparam sid="{m}-sampler"><sampler2D><source>{m}-surface</source></sampler2D></newparam>'
                     f'<technique sid="common"><blinn><diffuse><texture texture="{m}-sampler" texcoord="CHANNEL1"/></diffuse></blinn>'
                     '</technique></profile_COMMON></effect>')
        s.append('</library_effects><library_materials>')
        for _, matiere in fichiers.values():
            s.append(f'<material id="{matiere}-material" name="{matiere}"><instance_effect url="#{matiere}"/></material>')
        s.append('</library_materials><library_geometries>')
        for calque, nom, image, points, uv, faces, double in self.objets:
            p = points[:, [0, 2, 1]]
            p = p - self.pivot(points)[[0, 2, 1]]
            indices = ' '.join(f'{i} {i}' for i in faces.ravel())
            s.append(
                f'<geometry id="geom-{nom}" name="{nom}"><mesh>'
                f'<source id="geom-{nom}-positions"><float_array id="geom-{nom}-positions-array" count="{p.size}">{nb(p)}</float_array>'
                f'<technique_common><accessor source="#geom-{nom}-positions-array" count="{len(p)}" stride="3">'
                '<param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>'
                f'<source id="geom-{nom}-map1"><float_array id="geom-{nom}-map1-array" count="{uv.size}">{nb(uv)}</float_array>'
                f'<technique_common><accessor source="#geom-{nom}-map1-array" count="{len(uv)}" stride="2">'
                '<param name="S" type="float"/><param name="T" type="float"/></accessor></technique_common></source>'
                f'<vertices id="geom-{nom}-vertices"><input semantic="POSITION" source="#geom-{nom}-positions"/></vertices>'
                f'<triangles material="{image}" count="{len(faces)}"><input semantic="VERTEX" source="#geom-{nom}-vertices" offset="0"/>'
                f'<input semantic="TEXCOORD" source="#geom-{nom}-map1" offset="1" set="1"/><p>{indices}</p></triangles></mesh>'
                + ('<extra><technique profile="MAX3D"><double_sided>1</double_sided></technique></extra>' if double else '') + '</geometry>')
        s.append('</library_geometries><library_images>')
        for nom, (cible, matiere) in fichiers.items():
            s.append(f'<image id="{ident(nom, matiere)}"><init_from>./images/{cible}</init_from></image>')
        s.append('</library_images><library_visual_scenes><visual_scene id="MaxScene">')
        for calque in CALQUES:
            siens = [o for o in self.objets if o[0] == calque]
            if not siens:
                continue
            s.append(f'<node id="node-{calque}" name="{calque}">')
            for _, nom, image, points, *_ in siens:
                x, y, z = self.pivot(points)
                s.append(f'<node id="node-{nom}" name="{nom}"><translate>{nb([x, z, y])}</translate>'
                         f'<instance_geometry url="#geom-{nom}"><bind_material><technique_common>'
                         f'<instance_material symbol="{image}" target="#{fichiers[image][1]}-material">'
                         '<bind_vertex_input semantic="CHANNEL1" input_semantic="TEXCOORD" input_set="1"/>'
                         '</instance_material></technique_common></bind_material></instance_geometry></node>')
            s.append('</node>')
        s.append('</visual_scene></library_visual_scenes><scene><instance_visual_scene url="#MaxScene"/></scene></COLLADA>')
        (dossier / 'model.dae').write_text('\n'.join(s) + '\n')
        return self.bilan()

    @staticmethod
    def pivot(points):
        return points.mean(0)

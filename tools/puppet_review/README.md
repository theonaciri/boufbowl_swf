# Pantins générés

Quarante et un personnages du jeu n'ont plus de pantin d'origine, et le Zobal change de
tête avec ses deux autres masques. Ce dossier génère ces 45 pantins à partir des images
du jeu, sous forme de bibliothèques Flash `.swl` vectorielles. Ce ne sont pas des
originaux : le site et l'inventaire les comptent à part.

**Pour corriger une tête ou ajouter un personnage, suivre [METHODE.md](METHODE.md).**

- Bibliothèques : `assets/sprites/skins/<numéro>.swl`.
- Liste et couleurs de référence : `resources/fan_puppets.json`.
- Choix du pantin dans le client : `PUPPETS` dans `patches/BoufbowlerSprite.as`.

Avec les cinq originaux, tous les personnages ont maintenant un pantin. Les numéros 151 et
152 sont le Zobal et la Zobal sous le masque du psychopathe, 161 et 162 sous celui du
pleutre. Un joueur les met pendant un match.

## Sources

Les trois planches `assets/site/restoration/field-classes-{1,2,3}.webp` montrent
les classes de profil. Les captures `field-references/` montrent les légendes et
la Roublarde en match. Le Roublard et le Zobal viennent d’un extrait de ces planches, fourni
par le propriétaire du projet. Seul le Zobal est vu sous un autre angle que le profil, sur
des captures : pour les autres, les vues de face et de dos sont une interprétation.
La Zobal, le masque du pleutre et huit légendes (503, 507, 508, 510, 512, 513, 515 et 518)
n’ont aucune capture connue : leur profil vient d’une illustration du jeu.
Elles partent du profil, et les illustrations du site (`<classe>-default.webp`,
`-winner.webp`, `-draw.webp`) tranchent ce qu’il cache, comme l’autre côté d’une frange.

## Construction

Le corps est celui du jeu, avec ses canaux de couleur : l'équipe, la peau et les
cheveux suivent les choix du joueur sous tous les angles. Seules les pièces
propres à une classe sont redessinées. La tête est entièrement générée.

| Fichier | Rôle |
| --- | --- |
| `sources.py`, `anatomy.py`, `trace.py` | Détoure un personnage, isole sa tête et mesure ses aplats et ses traits, convertis en courbes |
| `measured.py`, `portraits.py` | Profil (`tete_*_3`) et ses dix expressions |
| `light.py` | Profil mesuré redessiné avec peu de courbes : aplats simples, encre en traits, œil en quelques formes |
| `legends.py` | Profil dessiné des légendes, des Roublards et du Zobal, à partir du pantin de leur classe |
| `rig.py` | Crâne tournant mesuré sur les têtes du jeu, et pièces vectorielles posées dessus |
| `wigs.py` | Coiffures, coiffes, cornes et barbes de chaque pantin, relevées sur leur profil |
| `angles.py` | Autres angles : tête nue, yeux et expressions du jeu, puis les pièces de `wigs.py` |
| `look.py` | Planches de contrôle : règle, angles, expressions, poses, avant et après |
| `originals.py`, `originals.json` | Les cinq pantins d’origine refaits à partir de leur seul profil, pour juger la méthode |
| `native.py`, `native_shapes.json` | Pièces de costume, bandages, queues et ailes sur les formes du jeu |
| `tint.py` | Lien entre les teintes et les couleurs du joueur |
| `shapes.py`, `build.py`, `cast.py` | Encodage SWF, classes de liaison (SDK AIR) et bibliothèques |

### Tourner une tête

Les cinq pantins d’origine partagent un crâne. `rig.py` en garde la demi-largeur,
la demi-profondeur et le milieu à chaque hauteur, l’angle de chaque vue et la
plongée de la caméra (12°). Dans `wigs.py`, chaque pièce est lue sur le profil,
une seule fois :

- `S(x, y)` donne le point du crâne vu à cet endroit du profil, `Q(x, y, n)` un
  point de l’espace, à `n` pixels sur le côté, et `F(x, y)` un point lu de face ;
- `cap` et `Patch` se posent sur le crâne (chevelure, bandeau, masque), `Lock`
  est une mèche, `Puff` un volume au contour du profil, `Ball` une boule ;
- les pièces d’un même `group` partagent un seul contour, comme dans le jeu. Le
  crâne cache ce qui passe derrière lui.

Ombre des cheveux, oreilles et trait fin reprennent ceux des originaux. Chaque
contour devient quelques courbes quadratiques, coins vifs conservés. Quand le trait
suit tout l’aplat, les mêmes courbes servent aux deux.

`test_rig` refait les cinq originaux et compare leur silhouette à celle du jeu
dans les six autres vues. Ce score ne juge ni les ombres ni les mèches : regarder
aussi `look originals`. Les pièces, leurs réglages et les défauts connus sont dans
[METHODE.md](METHODE.md).

Points à respecter :

- Vu de dos, le cou est dessiné au-dessus de la tête. Les cheveux vont donc dans
  `cheveux_4`, `cheveux_4b` et `cheveux_d`. Ailleurs ces symboles sont vides, pour
  cacher ceux du squelette.
- Les paupières du jeu sont un noir transparent. Sans leur opacité, les yeux
  fermés deviennent deux trous noirs.
- Une pile d'aplats forme un seul `DefineShape3`, avec de nouveaux styles à chaque
  couche. Une forme par aplat doublait les appels de dessin du match 3D.
- Les yeux des légendes et la fourrure des Pandawas gardent une couleur fixe.

## Reconstruire et vérifier

Outils : SDK AIR 51, Java, FFDec, Bun, Chromium de Playwright, et un environnement
Python avec `numpy opencv-python-headless pillow fonttools potracer shapely
defusedxml resvg-py`.

```sh
python3 -m tools.puppet_review.cast            # ou les numéros voulus
python3 -m unittest tools.puppet_review.test_cast tools.puppet_review.test_rig tools.puppet_review.test_look
python3 -m tools.puppet_review.probe           # client de contrôle, après bun run build
cd .local/cast && export PYTHONPATH=../..
POSES=AnimStatique_2,AnimStatique_4 bun ../../tools/puppet_review/batch.mjs 62 112
GRID=profile bun ../../tools/puppet_review/batch.mjs   # GRID=all : 157 variantes
python3 -m tools.puppet_review.grid_video      # animations.mp4 et animations.csv
```

`batch.mjs` garde les captures déjà faites : retirer `poses/<numéro>` ou `grid/`
après un changement. Le fichier `directions.json` fixe le cadrage commun.
En match, `python3 -m tools.browser_benchmark --cast mixed` fait courir dix
personnages différents en 3D.

## Retoucher les visages dans Inkscape

Les [45 planches](planches/) sont prêtes à ouvrir. **Git et Inkscape suffisent
pour dessiner.** Depuis la racine du dépôt, récupérer les dernières retouches
avec `git pull --ff-only`. Ouvrir par exemple [62.svg](planches/62.svg), modifier
les tracés puis enregistrer en **SVG Inkscape**, sous le même nom. Vérifier les
fichiers à partager et envoyer uniquement les planches travaillées.

```sh
git status --short
git add tools/puppet_review/planches/62.svg
git commit -m "Retouche du visage de la Iop"
git push
```

Le dépôt est public. Vérifier que le SVG ne contient ni chemin local
d’export ni information personnelle.

### Où trouver chaque angle

La première rangée présente les sept dessins neutres. Les suffixes des symboles
de [l’index des animations](../../assets/sprites/bones/0.xml) distinguent le
profil (`3`), deux trois-quarts avant (`2`, `2b`), la face (`f`), deux trois-quarts
arrière (`4`, `4b`) et le dos (`d`). Les variantes en `b` sont des dessins distincts,
plus proches de la face ou du dos. Viennent ensuite les expressions 01 à 09
pour chaque angle avant et le profil, puis « Triste » de face. Certains dessins
sont identiques. Les trois vues arrière ont chacune un calque de chevelure
séparé et aucune autre expression.

La plupart des animations, dont `AnimStatique`, fournissent les directions
`2`, `3` et `4`, tournées vers la gauche de l’écran. Pour l’autre côté,
`TiphonSprite` retourne l’animation horizontalement selon
`TiphonUtility.getFlipDirection`. Le profil `3` donne `0`, la diagonale avant
`2` donne `1` et la diagonale arrière `4` donne `5`. **Le côté miroir suit
automatiquement.** Si l’animation fournit déjà la direction demandée, le jeu
l’utilise directement, par exemple pour certains lancers et ramassages.

### Pièces et clones

Dans **Calques et objets**, choisir le visage puis la pièce. Modifier l’original
pour corriger ses clones ensemble. Pour une seule expression, sélectionner le
clone et le délier (**Maj+Alt+D**). Pour déplacer une pièce avec ses clones,
régler d’abord **Préférences > Comportement > Clones** sur le déplacement en
parallèle. Par défaut, Inkscape laisse les clones en place quand on déplace
un calque entier. Déplacer les tracés à l’intérieur du calque les entraîne.

Les calques « teinte » suivent les couleurs du joueur. Y reprendre une teinte
existante à la pipette. Garder les calques des visages et les repères. Utiliser
des aplats, sans dégradé, texte, image, filtre, masque ni découpe.

### Contrôler et importer les changements

Sur la machine de construction, ajouter `defusedxml` et `resvg-py` à
l’environnement Python décrit plus haut. Après `git pull --ff-only`, lancer
depuis la racine du dépôt les commandes suivantes.

```sh
python3 -m tools.puppet_review.faces status
python3 -m tools.puppet_review.faces import
```

`status` ne fait qu’afficher les différences. Les deux commandes comparent les
tracés à la dernière version importée ou au dessin généré par défaut, à la
précision de Flash (1/20 de pixel). Elles ignorent les changements de mise en
forme du SVG et signalent les déplacements, changements de forme ou de couleur,
ajouts, suppressions et changements d’ordre. Chaque ligne indique l’angle, les
expressions touchées, le calque et les identifiants des tracés. Un avertissement
signale les clones restés en place quand leur original a bougé.

`import` reconstruit uniquement les pantins modifiés. Il produit dans
`.local/retouche/comparaisons/` un grand avant/après des seules vues modifiées.
Pour comparer toutes les vues, choisir `import --full` dès le premier import.
Une planche invalide figure au bilan avec son erreur et la commande renvoie
un code non nul. Les autres planches sont traitées normalement.

Conserver dans Git les bibliothèques modifiées et les planches importées
de `retouches/`. La prochaine génération par `cast` les réutilisera et préviendra
si le dessin de départ a changé. Réimporter la même planche ne fait rien.
Pour annuler une correction, remettre la pièce dans son état initial dans
`planches/`, puis réimporter. Quand tout le visage retrouve son état généré,
l’import retire la copie devenue inutile dans `retouches/`.

Pour récupérer une planche manquante, lancer par exemple
`python3 -m tools.puppet_review.faces export 62`. L’export reprend la dernière
version importée et refuse d’écraser un SVG existant. Sans numéro, il vise
tous les personnages. Les aperçus PNG restent dans `.local/retouche/apercus/`.

Pour travailler sur des copies, utiliser `export 62 --out .local/essai` puis
`status .local/essai`. La commande `import .local/essai` lit les copies et met
à jour les bibliothèques et les retouches du dépôt.

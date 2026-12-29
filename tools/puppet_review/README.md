# Pantins générés

Vingt-six personnages du jeu n'ont plus de pantin d'origine. Ce dossier les
génère à partir des images du jeu, sous forme de bibliothèques Flash `.swl`
vectorielles. Ce ne sont pas des originaux : le site et l'inventaire les
comptent à part.

- Bibliothèques : `assets/sprites/skins/<numéro>.swl`.
- Liste et couleurs de référence : `resources/fan_puppets.json`.
- Choix du pantin dans le client : `PUPPETS` dans `patches/BoufbowlerSprite.as`.

Restent sans pantin : Roublard M (91), Zobal M et F (141, 142) et douze légendes.
Ils gardent le Crâ de leur sexe.

## Sources

Les trois planches `assets/site/restoration/field-classes-{1,2,3}.webp` montrent
les classes de profil. Les captures `field-references/` montrent les légendes et
la Roublarde en match. Aucune ne montre un autre angle : les vues de face et de
dos sont une interprétation.

## Construction

Le corps est celui du jeu, avec ses canaux de couleur : l'équipe, la peau et les
cheveux suivent les choix du joueur sous tous les angles. Seules les pièces
propres à une classe sont redessinées. La tête est entièrement générée.

| Fichier | Rôle |
| --- | --- |
| `sources.py`, `anatomy.py`, `trace.py` | Détoure un personnage, isole sa tête et mesure ses aplats et ses traits, convertis en courbes |
| `measured.py`, `portraits.py` | Profil (`tete_*_3`) et ses dix expressions |
| `legends.py` | Profil dessiné des légendes et de la Roublarde, à partir du pantin de leur classe |
| `hair.py`, `volume.py` | Coiffures, coiffes, cornes et barbes en solides 3D, projetés sous chaque angle |
| `angles.py` | Autres angles : visage, yeux et expressions du jeu, puis les solides |
| `native.py`, `native_shapes.json` | Pièces de costume, bandages, queues et ailes sur les formes du jeu |
| `tint.py` | Lien entre les teintes et les couleurs du joueur |
| `shapes.py`, `build.py`, `cast.py` | Encodage SWF, classes de liaison (SDK AIR) et bibliothèques |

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
Python avec `numpy opencv-python-headless pillow fonttools potracer`.

```sh
python3 -m tools.puppet_review.cast            # ou les numéros voulus
python3 -m unittest tools.puppet_review.test_cast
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

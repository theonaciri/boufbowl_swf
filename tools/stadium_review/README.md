# Décors 3D des stades

Un seul modèle de stade d'origine a été retrouvé, celui de Cania
(`assets/models/stadiums/006_prairies`). Les huit autres ont été reconstruits pour ce projet
d'après des images d'époque. Ce ne sont pas les modèles d'Ankama. Ils sont dans
`assets/models/stadiums/fan_*` et branchés par `generated_models` dans
`resources/stadium_art.json`.

| Stade | Script | Sources |
| --- | --- | --- |
| La Plage | `plage`, `plage_mer` | trois vues officielles, cinq captures de match |
| Wabbit 8 bits | `wabbit` | un match filmé, deux angles |
| Kara | `kara_mosaiques`, `kara` | l'ouverture filmée d'une finale, quatre matchs |
| Brâkmar | `brakmar` | deux captures, un match filmé |
| Bonta | `bonta` | l'aperçu du client, la bande-annonce |
| Frigost | `frigost` | une vignette de match, l'aperçu du client |
| La Forêt | `foret` | une vignette de match, le fond tactique |
| Saint-Ballotin | `ballotin` | l'aperçu du client, le fond tactique |

Les aperçus sont neuf images de 360 x 220 encore présentes dans le client (caractères 1887 à
1905). Les fonds tactiques de 1075 x 650 montrent le même sol que la 3D, bords compris.

## Méthode

1. **Découper** les images d'époque : chaque élément du décor a son cadre dans `cadres.json`.
2. **Redessiner** chaque élément, quatre fois plus grand, sans agrandir la capture. `note.py`
   compare le dessin à sa source (couleur, détail, contour) sur la partie visible.
3. **Retrouver la caméra** de chaque image. Le dessin du terrain est connu : `camera.py` apparie
   la texture officielle avec l'image et calcule azimut, élévation, zoom et centre. Écart
   médian de 0,2 à 1,5 pixel selon l'image ; les valeurs sont dans `vues.py`.
4. **Placer** : deux vues d'un même point donnent sa position. Les textures sont ensuite
   dépliées à travers la caméra d'origine (`cuisson.py`), donc le rendu retombe sur l'image.
   Avec une vidéo, `mosaique.py` prend la médiane de plusieurs images calées : les joueurs
   disparaissent. À Kara, 16 000 points suivis pendant l'ouverture donnent la forme du décor.
   Les fonds lointains, que l'époque ne montre pas, sont dessinés par `fonds.py` : des carreaux
   qui se raccordent, des nuages, des palmes.
5. **Écrire** le modèle au format COLLADA que le jeu lit (`modele.py`).
6. **Comparer** au même cadrage (`montre.py`), puis dans le vrai client (`jeu.mjs`).

```sh
python3 -m tools.stadium_review.plage_mer        # carte de la mer, avant la plage
python3 -m tools.stadium_review.kara_mosaiques   # avant kara
python3 -m tools.stadium_review.plage            # et les autres scripts du tableau
python3 -m tools.stadium_review.montre 6-plage   # images d'époque et rendu, dessus dessous

python3 -m tools.stadium_review.fixtures         # une fois : un match d'essai par stade
python3 -m tools.browser_benchmark --port 9927 --cast mixed &
node tools/stadium_review/jeu.mjs BEACH - /tmp/plage
```

Il faut `numpy`, `opencv-python`, `pillow`, `scipy` et `scikit-image`. Les captures et les
éléments redessinés restent hors du dépôt, dans `.local/stades` : les modèles sont versionnés,
pas leurs brouillons.

## Ce que le moteur impose

- Les calques `environment`, `terrain`, `ground`, `furniture` sont peints dans cet ordre, puis
  les joueurs, puis `scenery`. Dans un calque, les faces vont de la plus lointaine à la plus
  proche selon leur profondeur **moyenne** : un grand sol ne doit pas passer sous un petit.
- Un triangle dont l'image n'a pas d'épaisseur (mêmes `v` partout) n'est pas peint.
- Un maillage nommé `node-bb*` devient une image tournée vers la caméra. Sa hauteur est lue
  dans la profondeur du maillage, couché à plat. `patches/SceneAdapter.as` la centre sans
  attendre que la caméra bouge.
- Tout est lissé : les images en pixels sont agrandies au plus proche voisin avant l'envoi.
- Un triangle qui passe derrière la caméra disparaît : découper finement un grand sol devant.
- Le nombre d'objets coûte cher dans le navigateur. Cania a 84 objets et 555 triangles ;
  les stades reconstruits en ont 20 à 48 et 104 à 438.

## Ce qui est supposé

- **Plage** : le fond du ciel à droite, la mer derrière les palmiers, le dessus du château.
- **Wabbit 8 bits** : les côtés, et le rail d'arbres visible devant la pelouse dans une vue de
  biais, que la vue de face ne montre pas. Il n'est pas posé.
- **Kara** : les flancs de la falaise, et la toile de fond au-delà du champ de l'ouverture.
- **Brâkmar** : la moitié droite du mur, en miroir de la gauche, et deux pics cachés.
- **Bonta** : la hauteur des tribunes, au-dessus du cadre de l'aperçu, et les rochers et massifs
  de l'herbe autour de l'arène.
- **Frigost** : le côté droit et l'arrière-plan des vues basses ; les objets sont redessinés.
  Les bleus de la mer viennent de l'aperçu, ses plaques de glace sont ajoutées. La bande de neige
  unie devant le terrain est bien celle de la vignette.
- **Forêt** : ce qui pend sous le bord avant, le feuillage hors du cadre de la vignette, et la
  jungle au loin. L'aperçu montre de grandes palmes, un tronc et de la brume, sans plus de détail.
- **Saint-Ballotin** : tout ce que l'aperçu ne montre pas, dont le côté droit et l'avant. Le cube
  posé au milieu de l'aperçu n'est pas repris, il gênerait les joueurs. Les nuages, les nénuphars
  du dessous et la rangée de cubes qui porte la mare sont inventés.

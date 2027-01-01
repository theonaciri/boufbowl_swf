# Dessiner un pantin à partir de son profil

Guide pour reprendre le travail : corriger un des 45 pantins générés ou en
ajouter un. Le [README](README.md) décrit les fichiers, la construction et les
retouches dans Inkscape. Ce guide explique **comment dessiner et juger**.

## La consigne

- Le profil fait foi : c’est la seule vue montrée par le jeu. Les autres angles
  s’en déduisent, sans contredire les illustrations du site.
- Les cinq pantins d’origine donnent le style : Crâ F (12), Éniripsa F (32),
  Crâ M (11), Enutrof F (42) et Iop M (61). Aplats, une seule ombre par teinte,
  trait fin, peu de mèches, courbes faites avec peu de points.
- Une pièce est placée **une seule fois dans l’espace**, puis tournée. Ne jamais
  corriger un angle seul : c’est ainsi que les angles se contredisaient avant.
- Les pantins générés restent signalés comme tels, à part des originaux.

## Installer les outils

SDK AIR 51, Java, FFDec et Bun viennent de la [construction du jeu](../../docs/BUILD.md).
Le dessin et les planches de contrôle demandent seulement Python 3.12, ici avec
[uv](https://docs.astral.sh/uv/) :

```sh
uv venv --python 3.12 .local/retouche/env && . .local/retouche/env/bin/activate
uv pip install numpy opencv-python-headless pillow fonttools potracer shapely \
  defusedxml resvg-py ruff
bun run build:website --output .local/website/essai   # exporte les illustrations
```

Les illustrations manquent dans un dépôt neuf. `look heads` les remplace alors par
un carré vide et tout le reste fonctionne.

| Outil | Usage |
| --- | --- |
| `shapely` | Union, découpe et masquage des pièces, sur des formes exactes |
| `numpy` | Projection, courbes et ajustement des tracés |
| `opencv`, `potracer` | Mesure du profil sur les planches du jeu |
| `fonttools` | Courbes cubiques vers les courbes quadratiques de Flash |
| `resvg-py` | Aperçus PNG sans navigateur, en quelques secondes |
| SDK AIR, FFDec | Classes de liaison des `.swl` et client de contrôle |
| Ruffle dans Chromium | Capture du vrai client, avec `batch.mjs` |

## Les planches de contrôle

`look.py` dessine depuis le code, sans toucher aux bibliothèques. Les images vont
dans `.local/cast/look/`. Sans numéro, tous les personnages sont dessinés.

| Commande `python3 -m tools.puppet_review.look …` | Ce qu’elle montre |
| --- | --- |
| `grid 51` | Le profil sous une règle, avec le crâne en azimuts et hauteurs |
| `heads 51` | Deux illustrations, le vrai profil, le profil recalculé, les six autres angles |
| `expressions 51` | Les expressions dans les trois angles avant |
| `bodies 51` | La tête sur le corps, dans des poses du jeu |
| `before 51 --since <révision>` | Avant et après, face à une révision Git |
| `originals` | Les cinq originaux refaits par la méthode, vrai contour en rouge |

## Le repère

Les cinq originaux partagent un crâne. Ses sections (`EGG`), l’angle et le centre
de chaque vue (`VIEWS`) et la plongée de la caméra (`PITCH`, 12°) ont été mesurés
sur leurs dessins. **Ne pas les régler pour un seul personnage.**

| Vue | `f` | `2b` | `2` | `3` | `4` | `4b` | `d` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rotation | 0° | 20° | 43° | 64° | 128° | 152° | 180° |
| Dessin | face | ¾ avant | ¾ avant | profil | ¾ arrière | ¾ arrière | dos |

- Le « profil » du jeu est donc tourné de 64° et non de 90°.
- Le personnage regarde vers la gauche. L’unité est le pixel des symboles du jeu.
- Sur le crâne, un point est un azimut et une hauteur : 0 sur le nez, 90 sur
  l’oreille visible, 180 derrière, négatif de l’autre côté. La hauteur va de 0 au
  sommet à 22,6 au menton.
- La caméra regarde un peu vers le bas. Vu de face, ce qui est derrière monte et
  ce qui est devant descend. De dos, c’est l’inverse.

| Lecture | Donne |
| --- | --- |
| `S(x, y)` | Point du crâne vu à cet endroit du profil |
| `F(x, y)` | Point du crâne vu à cet endroit de la face |
| `P(az, y, out)` | Point de l’espace, à `out` pixels au-dessus du crâne |
| `Q(x, y, n)` | Point de l’espace vu à cet endroit du profil, à `n` pixels sur le côté |

Dans une liste de points, une troisième valeur à `1` marque un coin vif.

## Les pièces

| Pièce | Pour | Réglages utiles |
| --- | --- | --- |
| `cap` | Chevelure posée sur le crâne, au-dessus d’une ligne | `far` : ligne de l’autre côté ; `out` : épaisseur devant, sur le côté, derrière |
| `Patch` | Bandeau, masque, tache | `decor`, `shades` |
| `Line` | Raie, couture, ride | `out`, `only` |
| `Lock` | Mèche, corne, tresse, le long d’une courbe | largeurs, `wide` : sens de la largeur, `flat` : épaisseur |
| `Puff` | Masse au contour lu sur le profil, gonflée des deux côtés | `thick` : demi-épaisseur, `soft` : arrondi, `bulge` : 1 rond, 0 lame |
| `Ball` | Chignon, perle, pompon | `glint` |
| `Plate` | Dessin plat tenu dans l’espace : pétale, os, ruban | origine et deux directions |
| `Veil` | Surface tendue entre deux bords autour de la tête : col, barbe, cheveux de nuque | bords en `around(azimut, y, rayon, coin)` ou `near(azimut, y, out)` ; `folds` : plis ; `lit` : part claire de l’intérieur ; `behind` : cachée par la tête |
| `Drawn` | Dessin fait à la main vue par vue, en dernier recours | `level`, `darks` : ombres, `seams` : plis |

- `twin(...)` copie une pièce de l’autre côté. `ears(...)` pose les oreilles du jeu.
- Un même `group` réunit des pièces sous un seul contour, avec des plis à
  l’intérieur. Une `*` finale donne un groupe par côté.
- `dusk` décale l’ombre commune des cheveux, `behind` place une masse derrière
  le visage, `under` sous les cheveux et `only` limite les vues.
- `core` donne le dedans d’une oreille : il suit son contour et reste centré.
- `level={vue: profondeur}` fixe l’ordre d’une `Lock` : devant l’oreille, sous un
  ruban, ou derrière le visage avec une valeur négative.
- `night=True` fait partir une mèche de l’ombre du crâne, sans trait entre les deux.
- `NAPE` est le bas des cheveux derrière la tête, commun aux originaux.

### Têtes sans cheveux

Dans `angles.FACES`, `bald` signale un crâne nu et `nape` une nuque visible sous un
bandeau, un col ou une crinière. Leur tête garde alors tout le crâne. Les originaux
ne le dessinent pas en `2b`, car leurs cheveux le cachent : sans ce réglage, la joue
paraît creusée.

### Queues

Le jeu affiche la ceinture par-dessus les jambes et le bassin sous la cuisse proche.
Une queue se dessine donc dans `bassin_*` (`native.TAILS`) : sous les hanches vues de
face, par-dessus vues de dos. Son premier point reste dans le bassin.

### Bandages

`wraps` pose sur le crâne les panneaux d’un ballon de volley : un cube, trois bandes
par face, perpendiculaires à celles de la face voisine. Les bandes ont une seule
largeur et s’arrêtent au bord de la suivante, sans jamais se croiser. Un coin du cube
tombe sur le raccord visible au profil du Xélor M.

### Tatouages

`native.flames` dessine l’encre des Sacrieurs et de Kriss sur chaque `avantBras_*`,
au-dessus de la peau du jeu : celle-ci garde la couleur du joueur. `native.heart` pose
le cœur brisé de Kriss sur les torses vus de face, à sa gauche.

### Barbichette de Kriss

Touffe blanche, tube gainé et embout ivoire : `legends.GOATEE` les décrit une fois, le
long d’un axe, et `CHIN` donne le menton et la pointe de chaque vue. Le profil la reçoit
en tracé exact, car la vectorisation effacerait des pièces aussi fines. Elle descend
avec le menton quand la bouche s’ouvre (`expression09`).

### Roublard et Zobal

Leur profil est calqué sur un extrait de la planche des classes, fourni par le responsable
du projet : 0,8466 pixel par pixel des autres planches, même corps et même pose. Les
bottes et le maillot donnent l’échelle et l’ancre. Leur crâne est celui du jeu, plus bas
que celui de `man()`, qui a l’épaisseur d’une coiffe.

- **Masque du Zobal.** Ivoire, il couvre tout le menton : `angles.MASK` arrondit le bas du
  visage. L’œil est dessiné une fois, sur le profil (`wigs.SOCKET`, `OPEN`, `PUPIL`), puis
  ramené dans la place des yeux du jeu (`SIGHT`). La paupière garde la couleur de peau du
  joueur. Rien ne bouge : le profil est encodé en tracé exact, sans vectorisation. Le
  reflet du front reste du même côté de l’écran sous tous les angles.
- **Capuche des Roublards.** Leur paupière prend la teinte de la capuche. Un œil fermé est
  dessiné en clair, sinon il disparaît sur le noir (`shut` dans `angles.eyes`). Le menton
  du Roublard reste dans l’ombre (`chin` dans `angles.FACES`).
- **Gants du Roublard.** Bras nu, revers brun sous le coude (`native.CUFF`), puis tissu de
  la capuche. Les bandes blanches du poignet viennent du corps commun du match : la
  planche n’en montre sur aucune classe.

### Masques et légendes dessinés sur des captures

Le Zobal psychopathe (151), Pita Smisse (502), le Boufbowler Masqué (504), Pan Diego
(514) et Armand (517) viennent chacun d’une ou deux captures de match, calées sur le crâne
commun par les pieds et le menton. Les illustrations du jeu donnent les détails.

- **Couleurs.** Rendre l’illustration avec des cheveux verts, des yeux bleus et une peau
  rouge montre ce que chaque couleur du joueur commande : la capuche, les gants et les
  bottes de Pita suivent celle des yeux, comme le masque d’un Zobal. Une teinte précédée
  de `=` reste fixe même si elle ressemble à une teinte du joueur (dents du psychopathe).
- **Illustrations cachées.** Les bibliothèques du jeu contiennent aussi les images des
  masques, `cg_151`, `cg_152`, `cg_161` et `cg_162`, que le site n’exporte pas.
- **Tenues.** `native.OUTFITS` donne une fonction par personnage : gants, jarretières,
  bottes, bracelets, gourde ou torse nu, dessinés sur les membres du jeu.
- **Masque en match.** Le client ajoute 1 ou 2 à la classe d’un Zobal qui change de
  masque. `InGameBoufbowlerSpriteFactory` rend son masque à qui revient pendant un match.

### Zobals et légendes tirés des illustrations

La Zobal (142, 152, 162), le pleutre (161) et huit légendes n’ont pas de capture. Leur
profil est calqué sur l’illustration `action-03` du site (« Tacle glissé »), la seule de
profil strict. Tous les personnages y ont la même pose : une similitude calée une fois sur
le casque d’Ironman ramène leur tête sur le crâne commun. Retourner l’image, la tourner de
15°, puis la réduire à 0,35 pixel de planche par pixel d’une image de 1080 de haut.

- Les autres poses (`default`, `draw`, `alternate`) donnent la face et les trois quarts : la
  raie, l’autre côté d’une frange, la place des pompons. Le dos reste une interprétation.
- **Cheveux longs.** Cette pose les couche dans le vent. Au repos, ils tombent dans le dos,
  comme sur `default` : Maude et Miranda.
- **Cornes du psychopathe.** L’illustration les raye de blanc, la capture de match les
  montre rouges. Le pantin suit la capture, pour l’homme et la femme.
- **Vêtements.** `native.WINGS` colore les ailes, `native.pauldron` arrondit l’épaule
  d’Ironman, `native.NECKLACE` et `native.REACTOR` placent le collier et le réacteur.

## Corriger un personnage

1. Lancer `heads` et `bodies`, et nommer le défaut avant de toucher au code.
2. Lancer `grid`, puis corriger la fonction du personnage dans `wigs.py`.
3. Relancer `heads`. Le **profil recalculé** doit ressembler au vrai profil :
   sinon une pièce est mal placée et tous les angles seront faux.
4. Comparer les silhouettes d’un angle au suivant. Hauteur, largeur et nombre de
   pointes changent peu.
5. Contrôler `expressions` et `bodies`, puis livrer.

Si la tête a été retouchée à la main, sa planche dans `retouches/` s’applique
par-dessus le nouveau dessin. `cast` prévient quand le dessin de départ a changé.
Demander avant d’écarter une retouche.

## Ajouter un personnage

Tous les personnages connus du jeu ont un pantin. Ces étapes servent à en refaire un
quand une meilleure image apparaît, ou à en créer un nouveau. Préférer une vraie capture de
match. À défaut, partir des illustrations
`assets/site/restoration/<personnage>-<pose>.webp` et le dire. Une légende garde l’œil et le
corps de sa classe. Ses couleurs sont dans `docs/site/media-sources.json`.

1. **Profil.** Avec une planche du jeu : cadre dans `sources.py` (`frames`), ancre
   des pieds dans `measured.py` (`ANCHORS`) et, si besoin, `COLLARS`. Sans
   planche : tracés dans `legends.py` (`HEADS`) et peau dans `measured.py`
   (`SKINS`). Partir de `man()` et `eye()`, ou d’une légende de même sexe.
2. **Sexe.** Pour une légende féminine, compléter les listes de
   `measured.Legend`, `native.library` et `test_cast.py`.
3. **Couleurs.** `tint.py` (`TONES`) : teinte principale puis nuances des cheveux,
   des yeux et de la peau. Elles suivent alors les choix du joueur. Une couleur
   absente de la liste reste fixe.
4. **Expressions du profil.** `portraits.py` : `EYES` si l’œil n’est pas trouvé,
   `MASKS` sans paupières, `BEARDS` quand la barbe cache la bouche.
5. **Visage des autres angles.** `angles.py` (`FACES`) : pantin d’origine qui prête
   ses yeux (`lib`), iris, encre et peau fixe.
6. **Coiffure.** Lancer `grid`, puis écrire sa fonction dans `wigs.py` et
   l’ajouter à `BUILT`. Partir du personnage le plus proche.
7. **Tenue.** `native.py` (`WORN`, `costume`) pour les pièces propres au
   personnage. Le reste garde le corps du jeu et la couleur de l’équipe.
8. **Déclarer.** `cast.py` (`ACTORS`), `PUPPETS` dans
   `patches/BoufbowlerSprite.as`, puis `ANIMATIONS` dans
   `tools/export_puppet_videos.py` pour la vidéo du site. L’inventaire du site
   suit `resources/fan_puppets.json`, écrit par `cast`.

## Juger le dessin

Regarder à la taille du match autant qu’en grand. Défauts déjà rencontrés :

| Défaut | Cause et remède |
| --- | --- |
| Colonne de cheveux de face (Féca M) | Un `Puff` épais monte d’un bloc. Garder la masse près du crâne, puis poser des `Lock` larges, ouverts en éventail et couchés vers l’arrière |
| Pointe devenue une bosse | Elle vise la caméra. Le rig la retire dans un groupe `hair` : l’écarter avec `n` si elle doit rester |
| Mèche au bon endroit de profil seulement | Son `n` est faux. Le profil ne montre pas cette distance : vérifier `f` et `d` |
| Cheveux visibles à travers le visage | Ajouter `behind=True`, ou les placer dans la nuque |
| Chapeau ou casque qui flotte | `out` trop grand. Le trait doit toucher le crâne en `2b` |
| Petit trait isolé de dos | Limiter la `Line` aux vues avant avec `only` |
| Frange identique des deux côtés | Lire l’autre côté sur les illustrations et le donner dans `far` |
| Joue creusée en `2b` | Crâne nu sans `bald` ni `nape` dans `angles.FACES` |
| Barbe en forme de bol ou de col | Un `Puff` ne pend pas. Prendre un `Veil` : bord haut sous la mâchoire, bord bas en mèches droites |
| Barbe trop haute | Elle couvre la bouche. Partir sous le menton avec `behind`, la bouche reste visible |
| Nez dans un œil en `2b` | Les originaux tournent peu le visage à cet angle : placer le nez entre leurs yeux (`snout`), pas sur l’azimut 0 |
| Grandes pointes brouillonnes (Kriss) | Trop de `Lock` empilées. Dessiner la masse en `Drawn`, avec les pointes placées par `project` d’un angle au suivant |
| Trait au milieu d’un ruban | Deux pièces dans deux groupes. Leur donner le même `group` et `crease=None` : l’ombre continue et le trait disparaît |
| Mèche qui mord sur le visage | Celle du côté éloigné passe derrière : `level` négatif en `2b` et `2` |
| Masque plat vu de face | Le relief doit casser la silhouette : voir `brows`, une marche côté nez puis une arcade |
| Rayure pliée au sommet du crâne | Points trop espacés près de l’azimut 90. Les rapprocher : l’azimut y change vite |
| Queue posée sur la cuisse | Elle est dans la ceinture : voir « Queues » |
| Oreille de chat fine et pointue | Une `Lock` donne une épine. `cat_ears` : base large, bords bombés, pointe arrondie, dedans centré |
| Dents d’un crâne cachées par le menton | Les dessiner vue par vue (`teeth`), pendues sous la mâchoire |
| Bras ou main loin du corps dans une pose | Le dessin du jeu ne commence pas en 0 : garder l’origine de chaque symbole dans `native_shapes.json`. `test_cast` compare la place de chaque membre avec les bibliothèques du jeu |
| Yeux dessinés deux fois | Des symboles d’origine empilent plusieurs images : voir `symbol` et `eyes` |
| Dessin trop lourd | Voir « Garder un dessin léger » |
| Trop de pointes, trop fines | Trois à six pointes larges suffisent, comme sur le Iop M |

`test_rig` refait les cinq originaux à partir de leur profil et compare les
silhouettes : 84 % de surface commune en moyenne, 75 % au moins. Il vérifie aussi
le nombre de courbes. Il ne juge ni les ombres ni les mèches. **Après un
changement de `rig.py`, regarder `look originals` et toutes les têtes.**

## Garder un dessin léger

Une tête du jeu compte une centaine de segments. Les nôtres en ont 100 à 400, yeux
du jeu compris. Ce qui alourdit un tracé, par ordre d’importance :

- **L’encre tracée comme une surface.** Un trait a alors deux bords et se coupe à
  chaque nuance. `light.py` en garde la ligne du milieu, dessinée en trait noir
  transparent comme dans le jeu.
- **Les bords cachés.** Un aplat passe sous ceux qui le recouvrent : son bord
  invisible prend le chemin le plus simple.
- **Une précision inutile.** `rig.LOOSE` laisse une courbe s’écarter de 0,15 pixel,
  la moitié du trait. Le visage nu garde `angles.FACE`, plus serré.
- **Le même contour deux fois**, pour l’aplat puis pour le trait.
- **Ce qui ne se voit jamais.** `rig.uncover` retire les aplats et les traits
  entièrement cachés par ce qui les recouvre.

À l’écran, une tête générée affiche 70 segments en moyenne (32 à 123), contre 280 pour
une tête d’origine. Le corps commun en compte 600, déjà au plus juste. Passer `LOOSE` à 0,22 n’enlève que
4 % et amollit les traits : pour gagner de la vitesse, voir plutôt
[PERFORMANCE.md](../../docs/PERFORMANCE.md#objects-visited-by-ruffle).

Les yeux des vues calculées viennent du jeu et restent intacts. `test_rig` limite le
nombre de courbes : si un personnage dépasse, chercher la pièce en trop avant de
relever la limite.

## Livrer

```sh
python3 -m tools.puppet_review.cast 51                  # bibliothèque du jeu
rm tools/puppet_review/planches/51.svg                  # après `faces status`
python3 -m tools.puppet_review.faces export 51
python3 -m unittest tools.puppet_review.test_cast tools.puppet_review.test_rig \
  tools.puppet_review.test_faces tools.puppet_review.test_look
```

Avant d’effacer une planche, lancer `faces status` (environ trois minutes pour les
45) : une retouche pas encore importée serait perdue. Contrôler ensuite dans le vrai
client, comme décrit dans le [README](README.md#reconstruire-et-vérifier).
Regrouper les personnages, puis :

```sh
bun run version:bump patch                    # le client change
bun run build:players --no-website            # Windows, Linux et Android
python3 -m tools.export_puppet_videos         # vidéos des pantins sur le site
bun tools/website/build.mjs --output .local/website/essai   # copie à relire
bun run build:website:quick                   # publication
```

Les illustrations et les films du site viennent des dessins du jeu : seules les
vidéos des pantins changent. Elles sont toutes refaites dès qu’une bibliothèque
change. La dernière commande met le site en ligne : attendre l’accord du
responsable. Ne pas redémarrer le serveur du jeu, qui ne dépend pas des pantins.

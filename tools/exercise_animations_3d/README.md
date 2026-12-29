# Animations 3D des exercices

Ce dossier contient tout ce qui a servi à fabriquer les boucles animées de l'appli
(`assets/exercises/movements/<id>/tutorial.webp`) : personnage, mouvements, rendu, contrôles.
Il est écrit pour qu'on puisse reprendre le travail à froid, par exemple dans une nouvelle
conversation avec Claude : lui dire de **lire ce fichier en premier**.

État au 29/12/2026 : **77 exercices animés sur 141** (73 mouvements + 4 copies). La liste de ce
qui reste est en bas.

## Le principe

Rien n'est modélisé à la main ni généré par une IA d'images : tout est du code Python.

1. `model.py` sculpte le personnage avec des champs de distance (SDF), les convertit en maillage
   (marching cubes) et calcule les poids du squelette. Résultat : `char.npz`.
2. `poses.py` décrit chaque mouvement par une fonction : position du bassin, inclinaison du tronc,
   position des mains et des pieds. Coudes et genoux sont calculés (cinématique inverse).
3. `render.py` monte la scène dans Blender (module Python `bpy`, moteur Cycles sur CPU), pose le
   squelette et rend les images.
4. `assemble.py` règle le rythme (pauses, vitesse) et écrit le WebP dans les assets de l'appli.

Le même personnage sert partout : changer son design dans `model.py`, ou une couleur dans `PAL`
(`render.py`), puis relancer le rendu suffit à mettre à jour tous les exercices.

## Fichiers

| Fichier | Rôle |
|---|---|
| `models/workin_fit_character.blend` | Personnage complet, squelette, lumières, caméra et les 64 mouvements en actions. À ouvrir dans Blender. |
| `models/workin_fit_character.glb` | Version allégée (62 000 faces) avec les 64 mouvements, pour un moteur 3D ou une visionneuse. |
| `model.py` → `char.npz` | Sculpture du personnage et données générées. |
| `poses.py` | Tous les mouvements. |
| `render.py` | Scène, matières, caméras, accessoires, registre des exercices (`EX` et `EX2`). |
| `assemble.py` | Rythme de chaque exercice (`C`, `SEQ`), copies (`ALIAS`), écriture des WebP. |
| `export_models.py` | Régénère le `.blend` et le `.glb`. |
| `audit.py`, `collide.py`, `continuity.py` | Contrôles : passage sous le sol, membres qui se traversent, à-coups. |
| `preview.sh`, `look.py`, `sheet.py` | Aperçus rapides, vues sous 3 angles, planche d'images. |

Les `.blend` et `.glb` sont des **exports** : la source reste le Python. Une retouche faite dans
Blender ne revient pas dans les scripts. Ils pèsent 24 Mo à eux deux :
ne les régénérer qu'après plusieurs lots, pour ne pas gonfler l'historique git. Les 9 mouvements du
lot du 29/12/2026 (`cardio_011` à `push_016`, en tête de `C`) n'y sont pas encore. Les accessoires (banc, mur, porte, tapis) sont créés par
`render.py` selon l'exercice et ne sont pas dans ces deux fichiers.

## Installation

Python 3.13, `ffmpeg` (seulement pour `--gif`), pas besoin de Blender ni de carte graphique.

```bash
cd tools/exercise_animations_3d
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

Toutes les commandes se lancent depuis ce dossier. Les images vont dans `out/` et `preview/`,
ignorés par git.

## Refaire ou corriger un exercice

```bash
./preview.sh core_016:0,9,18            # aperçu -> preview/planche.png
python3 poses.py                        # écarts de cinématique inverse, en mm
python3 audit.py core_016               # parties du corps sous le sol
python3 collide.py core_016             # membres qui se traversent
python3 continuity.py core_016          # à-coups entre deux images (viser moins de 35 cm et 45 degrés)
python3 look.py core_016 0,9,18         # 3 angles par image -> preview/look/
python3 render.py core_016 mix full     # rendu final (15 à 25 s par image sur 2 cœurs)
python3 render.py core_016 mix =3,4     # ne refaire que les images 3 et 4
python3 assemble.py core_016            # écrit le WebP dans les assets (--gif : aperçu GIF en plus)
python3 export_models.py                # met à jour le .blend et le .glb
```

`mix` est le style validé. `assemble.py` a besoin de toutes les images de l'exercice dans `out/`.
Le rythme se change dans `assemble.py` sans refaire le rendu.

## Ajouter un exercice

1. **Mouvement**, dans `poses.py` : une fonction `f(s)` avec `s` de 0 à 1, qui renvoie un `dict`.
   Partir d'un mouvement proche.
2. **Registre**, dans `EX2` de `render.py` :
   `id=(poses.f, ((caméra x,y,z), (cible x,y,z), focale), N, 'type')`.
3. **Rythme**, dans `C` de `assemble.py` :
   `id=('Nom sans accent', N, 'type', pause début, pause fin, ms par image)`.
4. Accessoire éventuel : bloc `if ex==...` dans `build()` de `render.py`. Le tapis dépend aussi
   d'une liste d'identifiants dans `build()`.
5. Aperçu, contrôles, rendu, assemblage (section précédente).
6. Supprimer l'ancien `tutorial.png` du dossier : l'appli le prend **avant** le `.webp`
   (`lib/core/constants/exercise_assets.dart`). Vérifier que le dossier est listé dans `pubspec.yaml`.

Types de boucle :

| `render.py` | `assemble.py` | Boucle |
|---|---|---|
| `pp` | `pp` | aller-retour, N images |
| `alt` | `alt` | un côté puis l'autre, 2N-1 images |
| `cyc` | `cyc` | cycle continu, N images |
| `half` | `cyc` avec 2N | demi-cycle, l'autre moitié est le miroir |
| `idx` | `seq` | la fonction reçoit le numéro d'image, l'ordre est dans `SEQ` |

### Clés d'une pose

Repère : **X devant, Y gauche, Z haut**, en mètres, sol à Z = 0.

| Clé | Sens |
|---|---|
| `pelvis` | position du bassin |
| `pp`, `pc`, `ph` | inclinaison bassin, poitrine, tête, en degrés vers l'avant |
| `RP`, `RC`, `RH` | matrices de rotation, à la place des trois précédentes |
| `wr`, `elp` | poignet, direction vers laquelle pointe le coude |
| `hd`, `pn`, `curl` | direction de la main, normale de la paume, flexion des doigts |
| `ank`, `knp` | cheville, direction du genou |
| `fd`, `fup`, `toe` | avant du pied, dessus du pied, flexion des orteils |
| `_L`, `_R` | valeurs propres à un côté |

Tout est donné pour le côté gauche et le droit est le miroir. **`_R` s'écrit donc aussi en
coordonnées gauches.** Fonctions utiles : `mir`, `swap`, `merge`, `foot`, `trunk`, `solve`.

## Style validé

- Mi-3D douce, mi-dessin animé, sans faire enfantin. Palette violet et gris, presque monochrome.
- Pas de muscles en surbrillance (`SURBRILLANCE = False`).
- Mouvements humainement réalisables : pas de bras tordus, jumping jack avec les bras pas trop hauts.
- Boucle sans coupure, 960 × 540, WebP qualité 84.

## Pièges déjà rencontrés

- **Juger en grand et sous plusieurs angles.** Des membres qui se traversent ne se voient pas sur
  une vignette. Lancer `audit.py`, `collide.py` et `continuity.py` avant chaque rendu final.
- **Sens de rotation, allongé sur le dos** : `Ry(-90) @ Rz(+a)` fait rouler le bassin vers +Y, la
  gauche. Une erreur de signe sur les essuie-glaces tournait le bassin à l'opposé des jambes.
- **Bras tordus** : la rotation de l'humérus est répartie sur deux os (`uarm`, `uarm2`), pareil pour
  l'avant-bras. Garder ce mécanisme.
- `posefor()` relève les pieds de plus de 12 mm sous le sol. Ce n'est pas une excuse pour une pose fausse.
- `collide.py` approche les membres par des capsules. Des mains jointes ou posées donnent un petit
  chevauchement normal. Restent connus : dips diamant (mains contre le dos, 11 mm) et burpees (bras
  contre cuisse, 23 mm).
- `poses.py` affiche 133 mm d'écart sur `burpee` : pieds en l'air pendant le saut arrière, invisible.

## Copies

Quatre exercices réutilisent un autre mouvement (`ALIAS`) : `cardio_012` ← `legs_002`,
`cardio_013` et `cardio_015` ← `legs_008`, `legs_022` ← `legs_003`.

## Reste à animer

En priorité, ceux cités dans `lib/data/preset_program_catalog.dart` (12, dont 3 activités de repos `rest_`) :

- `pull_011` Isometric Pull Hold
- `pull_014` Towel Row
- `pull_016` Australian Pull-up
- `pull_017` Pull-up Negative
- `pull_018` Reverse Fly
- `pull_019` Wide Grip Inverted Row
- `pull_020` Close Grip Inverted Row
- `push_019` Handstand Push-up
- `push_020` Dive Bomber Push-up
- `rest_001` Meditation & Deep Breathing
- `rest_002` Easy Jog / Brisk Walk
- `rest_003` Full Body Mobility Flow

Les autres (52) :

- `cardio_003` Butt Kicks
- `cardio_007` Tuck Jumps
- `cardio_008` Inchworms
- `cardio_016` Broad Jump
- `cardio_017` Sprawl
- `cardio_018` Power Skips
- `cardio_019` Boxer Shuffle
- `core_021` Heel Taps
- `core_022` Knee Pull-In
- `core_023` Sit-up
- `core_025` Standing Side Crunch
- `core_026` Cross-Body Mountain Climber
- `core_027` Hollow Rock
- `core_028` Tuck Front Lever Hold
- `legs_005` Forward Lunge
- `legs_014` Donkey Kicks
- `legs_015` Fire Hydrants
- `legs_016` Clamshells
- `legs_017` Leg Raises
- `legs_026` Squat Pulse
- `legs_027` Sissy Squat Hold
- `legs_030` Sliding Hamstring Curl
- `legs_031` Nordic Curl Negative
- `legs_033` Frog Pump
- `legs_034` Curtsy Lunge
- `legs_035` Bodyweight Hip Thrust
- `legs_036` Standing Glute Kickback
- `legs_037` Seated Calf Raise
- `legs_038` Shrimp Squat
- `legs_039` Lateral Lunge Pulse
- `pull_002` Superman
- `pull_008` Prone W Raise
- `pull_021` Prone Cobra
- `pull_022` Bodyweight Good Morning
- `pull_024` Chin-Up Negative
- `pull_025` Dead Hang
- `pull_026` Reverse Grip Hang Hold
- `pull_027` Fist Plank Hold
- `pull_028` Scapular Push-up
- `pull_029` Renegade Row
- `pull_030` Archer Inverted Row
- `push_004` Diamond Push-up
- `push_007` Wall Push-up
- `push_015` Wall Sit
- `push_018` One-Arm Push-up
- `push_021` Staggered Push-up
- `push_022` Tempo Push-up
- `push_023` Close-Hand Push-up
- `push_024` Arm Circles
- `push_025` Prone I Raise
- `push_027` Body Saw
- `push_029` Typewriter Push-up

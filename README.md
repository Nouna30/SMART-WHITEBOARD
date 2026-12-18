# Smart Interactive Whiteboard

Application de tableau blanc interactif développée en Python. Le projet combine une interface graphique, un espace de dessin et des outils de traitement d'image et de vision par ordinateur.

## 1. Présentation du projet

L'objectif est de proposer un tableau blanc sur lequel l'utilisateur peut dessiner, ajouter et manipuler des images, et accéder à des fonctionnalités de Vision Lab.

Les principales fonctionnalités abordées dans le projet sont :

- **Tableau blanc (Canvas)** : dessin au stylo, gomme, annulation, effacement, ajout et manipulation d'images.
- **Caméra** : ouverture d'une caméra connectée à l'ordinateur avec OpenCV.
- **Pointeur contrôlé par la main** : détection/suivi de la main et déplacement du pointeur sur l'interface.
- **Calibration par homographie** : correspondance entre les coordonnées de l'image caméra et celles du tableau blanc.
- **Amélioration d'image** : réglage de la luminosité et du contraste, normalisation, égalisation d'histogramme et CLAHE.
- **Histogramme** : visualisation de la distribution des intensités de l'image originale et de l'image traitée.
- **PDF** : affichage de documents PDF et gestion des pages/annotations, selon les fonctionnalités activées dans la version du projet.
- **Commandes clavier/télécommande** : gestion des codes de touches renvoyés par OpenCV, notamment sous Windows.

> Les fonctionnalités effectivement disponibles dépendent de la version du code présente dans le dépôt.

## 2. Organisation des fichiers connus

Les noms ci-dessous sont ceux identifiés dans le projet au cours du développement. Vérifier l'arborescence du dépôt avant de compléter cette section avec d'éventuels nouveaux modules.

| Fichier | Rôle |
|---|---|
| `Demo_design_calibration_integrated.py` | Script principal identifié pour lancer la version intégrée de l'application. Il regroupe l'application de démonstration et les fonctionnalités de calibration/vision intégrées. |
| `test_Camo.py` | Script de test indépendant de la caméra Camo. Il permet de vérifier que la caméra peut être ouverte et que des images sont récupérées avant de lancer l'application complète. |
| `debug_frame_app.png` | Image de diagnostic enregistrée pendant le débogage de l'application. Ce n'est pas un fichier nécessaire au lancement normal. |
| `camo_test.png` | Image produite/utilisée lors du test de la caméra. Ce n'est pas un fichier nécessaire au lancement normal. |

### Rôle des principaux composants

Les composants suivants décrivent les responsabilités fonctionnelles du programme. Ils peuvent être regroupés dans le script principal ou répartis dans plusieurs fichiers selon l'organisation actuelle du dépôt.

- **Interface principale** : crée la fenêtre, les menus, les panneaux et les zones de travail.
- **Canvas** : conserve et affiche les éléments du tableau blanc (traits, images et outils de dessin).
- **Gestion de la caméra** : ouvre la caméra et récupère les frames vidéo.
- **Calibration** : associe des points de l'image caméra à leurs positions correspondantes sur le tableau blanc, puis estime la matrice d'homographie `H`.
- **RANSAC** : lorsqu'il est utilisé avec plusieurs correspondances, aide à identifier les correspondances aberrantes (*outliers*) et à retenir une homographie cohérente avec le plus grand nombre de points (*inliers*).
- **Traitement d'image** : convertit les images entre les formats Qt et NumPy afin de pouvoir appliquer les traitements.
- **Histogramme** : calcule et affiche la distribution des intensités.
- **Visionneuse PDF** : ouvre et affiche les pages d'un document PDF et, si activé, gère les annotations.

## 3. Technologies utilisées

Les technologies identifiées dans le code et les échanges de développement sont :

- **Python** : langage de programmation.
- **PyQt6** : interface graphique.
- **OpenCV (`cv2`)** : accès à la caméra et opérations de vision par ordinateur.
- **NumPy** : représentation et manipulation des tableaux de pixels.

D'autres bibliothèques peuvent être nécessaires selon les modules activés (par exemple pour le suivi de la main ou la lecture des PDF). Il faut vérifier les imports du dépôt avant de figer la liste complète des dépendances.

## 4. Installation

### Prérequis

- Python installé.
- Une caméra accessible depuis l'ordinateur pour tester les fonctionnalités caméra.
- Git pour récupérer le projet.

### Récupérer le projet

```bash
git clone https://github.com/Nouna30/SMART-WHITEBOARD.git
cd SMART-WHITEBOARD
```

### Installer les bibliothèques principales

```bash
python -m pip install --upgrade pip
python -m pip install PyQt6 opencv-python numpy
```

Si le projet contient d'autres imports externes, installer également les bibliothèques correspondantes. Une fois les dépendances stabilisées, il est recommandé de les enregistrer dans un fichier `requirements.txt`.

## 5. Exécution

Ouvrir un terminal dans le dossier du projet.

### Lancer l'application principale

```bash
python Demo_design_calibration_integrated.py
```

### Tester séparément la caméra Camo

```bash
python test_Camo.py
```

Ce deuxième script sert uniquement à vérifier le fonctionnement de la caméra. Il n'est pas nécessaire pour lancer l'application principale.

### Remarque concernant la caméra sous Windows

Le code peut utiliser :

```python
cv2.VideoCapture(1, cv2.CAP_DSHOW)
```

- `1` correspond à l'index de la caméra sélectionnée. Cet index peut être différent selon l'ordinateur et les périphériques connectés.
- `cv2.CAP_DSHOW` demande à OpenCV d'utiliser le backend DirectShow de Windows.
- Si la caméra ne s'ouvre pas, vérifier son index, son branchement et qu'aucune autre application ne l'utilise.

## 6. Principe de fonctionnement

### 6.1 Affichage et manipulation des images

L'interface utilise les objets Qt (`QPixmap` et `QImage`) pour afficher les images. Pour effectuer des traitements avec NumPy ou OpenCV, l'image est convertie en tableau NumPy.

Le chemin général est :

```text
QPixmap -> QImage -> tableau NumPy
```

Après le traitement, le résultat est reconverti pour être affiché :

```text
tableau NumPy -> QImage -> QPixmap -> Canvas
```

Une copie des données (`copy()`) peut être utilisée lors de la création du `QImage` à partir du tableau NumPy afin que l'image Qt possède ses propres données et ne dépende pas de la durée de vie du tableau d'origine.

### 6.2 Calibration par homographie

La calibration utilise des couples de points correspondants :

- les points sélectionnés dans l'image caméra ;
- les positions correspondantes sur le tableau blanc.

La fonction de calcul de l'homographie estime une matrice `H` qui transforme les coordonnées caméra en coordonnées du tableau blanc. Avec exactement quatre points, le code peut utiliser `cv2.getPerspectiveTransform`. Avec davantage de points, il peut utiliser `cv2.findHomography` avec RANSAC pour réduire l'influence des correspondances incorrectes.

### 6.3 Amélioration d'image

Les traitements sont appliqués à une image représentée sous forme de tableau NumPy. L'application peut conserver l'image originale et stocker séparément l'image courante traitée. Cela permet de refaire un réglage depuis l'original et d'éviter d'accumuler les effets des traitements successifs.

Les méthodes disponibles dans le code étudié sont :

- **Luminosité** : ajoute ou retire une valeur aux intensités des pixels.
- **Contraste** : augmente ou réduit l'écart des intensités par rapport à une valeur de référence.
- **Normalisation** : redistribue les intensités sur une plage cible.
- **Égalisation d'histogramme** : améliore le contraste global en redistribuant les intensités.
- **CLAHE** : améliore le contraste localement avec une limitation de l'amplification du bruit.

## 7. Dépannage

- **La fenêtre ne démarre pas** : vérifier que le terminal est ouvert dans le dossier du projet et que le nom du script principal est correct.
- **`ModuleNotFoundError`** : installer la bibliothèque manquante avec `python -m pip install nom_du_module`.
- **Caméra noire ou inaccessible** : vérifier l'index de caméra, le branchement et les applications qui pourraient déjà utiliser la caméra.
- **Mauvaise correspondance du pointeur après calibration** : refaire la calibration en sélectionnant soigneusement les points correspondants et, si plusieurs points sont utilisés, vérifier le nombre d'inliers retourné par RANSAC.

## 8. Dépôt GitHub

Dépôt du projet : https://github.com/Nouna30/SMART-WHITEBOARD

Pour ajouter ce README au dépôt :

```bash
git add README.md
git commit -m "Add project documentation"
git push origin main
```

---

## À compléter avant la version finale

Pour rendre cette documentation parfaitement fidèle au dépôt, vérifier et compléter :

1. L'arborescence réelle avec tous les fichiers `.py` et leurs rôles exacts.
2. La liste complète des dépendances et leurs versions dans `requirements.txt`.
3. Le nom du script principal actuel si le fichier a été renommé.
4. Les éventuelles étapes de configuration de la caméra ou du modèle de détection de la main.

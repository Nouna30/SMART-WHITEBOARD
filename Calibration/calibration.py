"""
Fonctions communes de calibration pour SMART INTERACTIVE WHITEBOARD.

Ce module ne connaît PAS la manière dont les points sont obtenus.
Les scripts Four-Point et Chessboard lui fournissent simplement des
correspondances entre :
    - camera_points : points dans l'image de la caméra ;
    - canvas_points : points correspondants dans le Root Widget.

Il calcule ensuite l'homographie, la sauvegarde et permet de la réutiliser.
"""

import json
from pathlib import Path

import cv2
import numpy as np


def compute_homography(
    camera_points,
    canvas_points,
    method="auto",
    ransac_reproj_threshold=3.0,
    return_mask=False
 ):
    """
    Calcule l'homographie caméra -> Root Widget.

    Paramètres
    ----------
    camera_points : array-like (N, 2)
        Coordonnées des points dans l'image caméra.
    canvas_points : array-like (N, 2)
        Coordonnées correspondantes dans le Root Widget.
    method : str
        "auto" :
            - exactement 4 points -> cv2.getPerspectiveTransform ;
            - plus de 4 points -> cv2.findHomography avec RANSAC.
        "ransac" :
            force cv2.findHomography avec RANSAC.
    ransac_reproj_threshold : float
        Seuil RANSAC en pixels dans le Root Widget.
    return_mask : bool
        Si True, retourne (H, mask). Sinon retourne seulement H.

    Compatibilité :
        L'appel historique compute_homography(points_camera, points_canvas)
        utilisé par 04-calibrate_four_points.py continue donc de fonctionner.
    """

    src = np.asarray(camera_points, dtype=np.float32)
    dst = np.asarray(canvas_points, dtype=np.float32)

    # Les deux tableaux doivent avoir exactement la même forme.
    if src.ndim != 2 or dst.ndim != 2:
        raise ValueError("Les points doivent être des tableaux de forme (N, 2).")

    if src.shape != dst.shape or src.shape[1] != 2:
        raise ValueError(
            "camera_points et canvas_points doivent avoir la même forme (N, 2)."
        )

    if len(src) < 4:
        raise ValueError("Au moins quatre correspondances sont nécessaires.")

    if not np.isfinite(src).all() or not np.isfinite(dst).all():
        raise ValueError("Les coordonnées contiennent des valeurs invalides.")

    # Avec quatre points, on garde exactement la méthode historique.
    if method == "auto" and len(src) == 4:
        # Les quatre points doivent former un quadrilatère non dégénéré.
        area = abs(cv2.contourArea(src.reshape(-1, 1, 2)))
        if area < 1.0:
            raise ValueError(
                "Les quatre points caméra sont dégénérés ou presque alignés."
            )

        H = cv2.getPerspectiveTransform(src, dst)
        mask = np.ones((4, 1), dtype=np.uint8)

    else:
        if method not in ("auto", "ransac"):
            raise ValueError("method doit être 'auto' ou 'ransac'.")

        # Pour le damier, il y a de nombreuses correspondances.
        # RANSAC permet d'écarter d'éventuelles détections aberrantes.
        H, mask = cv2.findHomography(
            src,
            dst,
            cv2.RANSAC,
            float(ransac_reproj_threshold)
        )

    if H is None:
        raise ValueError("OpenCV n'a pas réussi à calculer l'homographie.")

    H = np.asarray(H, dtype=np.float64)

    if H.shape != (3, 3) or not np.isfinite(H).all():
        raise ValueError("La matrice d'homographie obtenue est invalide.")

    if return_mask:
        return H, mask

    return H


def transform_point(H, x, y):
    point = np.array([[[float(x), float(y)]]], dtype=np.float32)

    mapped = cv2.perspectiveTransform(
        point,
        np.asarray(H, dtype=np.float64)
    )

    X, Y = mapped[0, 0]

    if not np.isfinite([X, Y]).all():
        return None

    return float(X), float(Y)


def save_calibration(
    path,
    H,
    camera_size,
    canvas_size,
    camera_points=None,
    extra_data=None
 ):
    """
    Sauvegarde la calibration dans le format JSON commun au projet.

    Les champs supplémentaires (par exemple la méthode utilisée,
    le nombre de coins du damier et les inliers RANSAC) sont facultatifs.
    Les anciens appels de Four-Point restent compatibles.
    """

    H = np.asarray(H, dtype=np.float64)

    if H.shape != (3, 3) or not np.isfinite(H).all():
        raise ValueError("Impossible de sauvegarder une homographie invalide.")

    data = {
        "homography_camera_to_canvas": H.tolist(),
        "camera_width": int(camera_size[0]),
        "camera_height": int(camera_size[1]),
        "canvas_width": int(canvas_size[0]),
        "canvas_height": int(canvas_size[1]),
        "camera_points": (
            np.asarray(camera_points, dtype=np.float32).tolist()
            if camera_points is not None
            else None
        )
    }

    # Ajouter les informations spécifiques à une méthode sans
    # dupliquer toute la logique de sauvegarde dans script.
    if extra_data:
        data.update(extra_data)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def load_calibration(path):
    """
    Charge la calibration JSON et ajoute la matrice numpy sous la clé "H".
    Le format historique est conservé.
    """

    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(
            f"Fichier de calibration introuvable : {path}. "
            "Lance d'abord une calibration."
        )

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if "homography_camera_to_canvas" not in data:
        raise ValueError(
            "Le fichier ne contient pas 'homography_camera_to_canvas'."
        )

    H = np.asarray(
        data["homography_camera_to_canvas"],
        dtype=np.float64
    )

    if H.shape != (3, 3) or not np.isfinite(H).all():
        raise ValueError("La matrice d'homographie du fichier est invalide.")

    required_sizes = (
        "camera_width",
        "camera_height",
        "canvas_width",
        "canvas_height"
    )

    for key in required_sizes:
        if key not in data or int(data[key]) <= 0:
            raise ValueError(f"Dimension absente ou invalide dans le JSON : {key}")

    data["H"] = H
    return data


def camera_to_canvas(x, y, calibration):
    """
    Transforme un point caméra vers les coordonnées du Root Widget.

    calibration doit être le dictionnaire retourné par load_calibration().
    Retourne (X, Y) en entiers si le point est dans la surface,
    sinon None.
    """

    result = transform_point(calibration["H"], x, y)

    if result is None:
        return None

    X, Y = result

    width = int(calibration["canvas_width"])
    height = int(calibration["canvas_height"])

    if not (0 <= X < width and 0 <= Y < height):
        return None

    return int(round(X)), int(round(Y))

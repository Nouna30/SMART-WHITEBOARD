"""
Calibration par damier projeté pour SMART INTERACTIVE WHITEBOARD.

Ce script s'occupe uniquement de :
    1. projeter le damier ;
    2. détecter ses intersections dans l'image caméra ;
    3. associer ces intersections à leurs coordonnées connues dans le Root Widget.

Le calcul de l'homographie et la sauvegarde sont délégués à calibration.py.

Touches :
    F       : activer/désactiver le plein écran du damier
    S       : calculer et sauvegarder la calibration
    Q / ESC : quitter sans sauvegarder
"""

import json
from pathlib import Path

import cv2
import numpy as np

# Import des fonctions communes.
# Ce script se trouve dans le même dossier que calibration.py.
from calibration import compute_homography, save_calibration


# 1. CHEMINS ET CONFIGURATION
PROJECT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_DIR / "Calibration" / "config.json"

with CONFIG_PATH.open("r", encoding="utf-8") as file:
    CONFIG = json.load(file)

CAMERA_INDEX = int(CONFIG["camera_index"])
CAMERA_WIDTH = int(CONFIG["camera_width"])
CAMERA_HEIGHT = int(CONFIG["camera_height"])

# Ces dimensions représentent la surface complète de l'application
# à calibrer : le ROOT WIDGET, et non le BoardCanvas.
ROOT_WIDTH = int(CONFIG["canvas_width"])
ROOT_HEIGHT = int(CONFIG["canvas_height"])

OUTPUT_PATH = Path(CONFIG["calibration_file"])
if not OUTPUT_PATH.is_absolute():
    OUTPUT_PATH = PROJECT_DIR / OUTPUT_PATH


# 2. PARAMÈTRES DU DAMIER
# Nombre de coins internes détectables par OpenCV.
BOARD_COLUMNS = 11
BOARD_ROWS = 6

# Un damier avec 11 x 6 coins internes contient 12 x 7 cases.
SQUARES_X = BOARD_COLUMNS + 1
SQUARES_Y = BOARD_ROWS + 1

PATTERN_WINDOW = "PROJECTED CHESSBOARD - move this window to the projector"
CAMERA_WINDOW = "Camera - detected chessboard corners"


# 3. CONSTRUCTION DU DAMIER ET DES COORDONNÉES ROOT WIDGET
def create_chessboard():
    """
    Crée l'image du damier et calcule les coordonnées théoriques
    de ses intersections dans le Root Widget.

    Important :
        Les points théoriques sont dans le même ordre que celui utilisé
        par cv2.findChessboardCorners : ligne par ligne.
    """

    margin_x = max(20, int(ROOT_WIDTH * 0.07))
    margin_y = max(20, int(ROOT_HEIGHT * 0.07))

    square_size = min(
        (ROOT_WIDTH - 2 * margin_x) // SQUARES_X,
        (ROOT_HEIGHT - 2 * margin_y) // SQUARES_Y
    )

    if square_size < 8:
        raise ValueError(
            "La surface configurée est trop petite pour afficher ce damier."
        )

    board_width = square_size * SQUARES_X
    board_height = square_size * SQUARES_Y

    left = (ROOT_WIDTH - board_width) // 2
    top = (ROOT_HEIGHT - board_height) // 2

    # Fond blanc.
    pattern = np.full(
        (ROOT_HEIGHT, ROOT_WIDTH, 3),
        255,
        dtype=np.uint8
    )

    # Dessiner une case noire sur deux.
    for row in range(SQUARES_Y):
        for col in range(SQUARES_X):
            if (row + col) % 2 == 0:
                x1 = left + col * square_size
                y1 = top + row * square_size

                pattern[
                    y1:y1 + square_size,
                    x1:x1 + square_size
                ] = 0

    # Coordonnées des coins internes dans le Root Widget.
    root_points = []

    for row in range(BOARD_ROWS):
        for col in range(BOARD_COLUMNS):
            x = left + (col + 1) * square_size
            y = top + (row + 1) * square_size
            root_points.append([x, y])

    return pattern, np.asarray(root_points, dtype=np.float32)


# 4. BOUCLE PRINCIPALE
def main():

    pattern, root_points = create_chessboard()
    pattern_size = (BOARD_COLUMNS, BOARD_ROWS)

    # Ouvrir la caméra.
    # Utiliser le backend OpenCV par défaut, comme dans Four-Point.
    # Cela évite de réserver DirectShow pour le damier puis de le rouvrir
    # immédiatement dans Demo_design_integrated.
    camera = cv2.VideoCapture(CAMERA_INDEX)

    if not camera.isOpened():
        raise RuntimeError(
            f"Impossible d'ouvrir la caméra d'index {CAMERA_INDEX}."
        )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

    # Fenêtre contenant le damier à déplacer sur le projecteur.
    cv2.namedWindow(PATTERN_WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(PATTERN_WINDOW, ROOT_WIDTH, ROOT_HEIGHT)
    cv2.imshow(PATTERN_WINDOW, pattern)

    # Fenêtre de visualisation de la détection caméra.
    cv2.namedWindow(CAMERA_WINDOW, cv2.WINDOW_NORMAL)

    fullscreen = False
    last_frame = None
    last_camera_points = None

    print("\n--- CHESSBOARD CALIBRATION ---")
    print(f"Root Widget : {ROOT_WIDTH} x {ROOT_HEIGHT}")
    print(f"Coins internes : {BOARD_COLUMNS} x {BOARD_ROWS}")
    print(f"Nombre total de correspondances : {BOARD_COLUMNS * BOARD_ROWS}")
    print("Déplace la fenêtre du damier sur le projecteur.")
    print("F : plein écran | S : sauvegarder | Q/ESC : annuler")

    try:
        while True:

            success, frame = camera.read()

            if not success or frame is None:
                print("Impossible de lire une image de la caméra.")
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            flags = (
                cv2.CALIB_CB_ADAPTIVE_THRESH
                + cv2.CALIB_CB_NORMALIZE_IMAGE
            )

            found, corners = cv2.findChessboardCorners(
                gray,
                pattern_size,
                flags
            )

            preview = frame.copy()

            if found:
                # Raffiner la position de chaque intersection.
                criteria = (
                    cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
                    30,
                    0.001
                )

                corners = cv2.cornerSubPix(
                    gray,
                    corners,
                    (11, 11),
                    (-1, -1),
                    criteria
                )

                cv2.drawChessboardCorners(
                    preview,
                    pattern_size,
                    corners,
                    found
                )

                last_frame = frame.copy()
                last_camera_points = corners.reshape(-1, 2).astype(np.float32)

                message = (
                    f"Detected {len(corners)}/"
                    f"{BOARD_COLUMNS * BOARD_ROWS} corners - press S to save"
                )
                color = (0, 200, 0)

            else:
                last_frame = None
                last_camera_points = None

                message = "Chessboard not detected - check projection"
                color = (0, 0, 255)

            # Bandeau de statut.
            cv2.rectangle(
                preview,
                (0, 0),
                (preview.shape[1], 42),
                (25, 25, 25),
                -1
            )

            cv2.putText(
                preview,
                message,
                (10, 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.58,
                color,
                2
            )

            cv2.imshow(CAMERA_WINDOW, preview)

            key = cv2.waitKey(20) & 0xFF

            # Quitter sans modifier la calibration existante.
            if key in (ord("q"), 27):
                print("Calibration annulée : aucun fichier n'a été modifié.")
                break

            # Plein écran / fenêtre normale.
            elif key in (ord("f"), ord("F")):
                fullscreen = not fullscreen

                cv2.setWindowProperty(
                    PATTERN_WINDOW,
                    cv2.WND_PROP_FULLSCREEN,
                    cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL
                )

            # Calcul et sauvegarde.
            elif key in (ord("s"), ord("S")):

                if last_camera_points is None:
                    print(
                        "Sauvegarde impossible : les intersections "
                        "du damier ne sont pas toutes détectées."
                    )
                    continue

                try:
                    # Les deux listes sont ordonnées ligne par ligne :
                    # points caméra détectés <-> points connus dans le Root Widget.
                    H, inlier_mask = compute_homography(
                        last_camera_points,
                        root_points,
                        method="ransac",
                        ransac_reproj_threshold=3.0,
                        return_mask=True
                    )

                    inliers = (
                        int(inlier_mask.sum())
                        if inlier_mask is not None
                        else len(last_camera_points)
                    )

                    minimum_inliers = max(
                        8,
                        int(0.70 * len(last_camera_points))
                    )

                    if inliers < minimum_inliers:
                        raise ValueError(
                            f"Pas assez de correspondances fiables : "
                            f"{inliers}/{len(last_camera_points)}."
                        )

                    frame_height, frame_width = last_frame.shape[:2]

                    # On délègue la sauvegarde au module commun.
                    save_calibration(
                        OUTPUT_PATH,
                        H,
                        camera_size=(frame_width, frame_height),
                        canvas_size=(ROOT_WIDTH, ROOT_HEIGHT),
                        camera_points=last_camera_points,
                        extra_data={
                            "calibration_method": "chessboard",
                            "chessboard_inner_corners": [
                                BOARD_COLUMNS,
                                BOARD_ROWS
                            ],
                            "chessboard_total_corners": int(
                                len(last_camera_points)
                            ),
                            "chessboard_inliers": inliers
                        }
                    )

                    print("\nCalibration Chessboard sauvegardée.")
                    print(f"Inliers RANSAC : {inliers}/{len(last_camera_points)}")
                    print(f"Fichier : {OUTPUT_PATH}")
                    break

                except (ValueError, cv2.error) as error:
                    print(f"Échec de la calibration : {error}")
                    print(
                        "Vérifie la projection, la détection et "
                        "l'ordre des coins, puis réessaie."
                    )

    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

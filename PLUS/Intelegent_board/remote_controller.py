from pynput import keyboard
from PyQt6.QtCore import QObject, pyqtSignal
import json
import os


def normalize_code(code):
    """Convertit un code de config en code virtuel (vk) compare par pynput.

    - Code issu de test_remote.py (cv2.waitKeyEx sous Windows), ex. 2424832 :
      le vk est dans les 16 bits de poids fort -> 2424832 >> 16 = 37 (fleche gauche).
    - Petit code (<= 0xFFFF), ex. 34 : deja un vk, utilise tel quel.
    """
    code = int(code)
    if code > 0xFFFF:
        code = (code >> 16) & 0xFF
    return code


def parse_codes(value):
    """Accepte un entier, une liste, ou un texte 'a, b, c' -> ensemble de vk."""
    if isinstance(value, str):
        value = [v for v in value.replace(";", ",").split(",") if v.strip()]
    elif not isinstance(value, (list, tuple, set)):
        value = [value]
    return {normalize_code(v) for v in value}


class RemoteController(QObject):

    next_pressed = pyqtSignal()
    next_released = pyqtSignal()
    previous_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.listener = None
        self.NEXT_CODES = set()
        self.PREVIOUS_CODES = set()

        self.config_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "Calibration",
            "config.json"
        )

        self.reload_config()

    def reload_config(self):
        """Lire les codes de la télécommande depuis config.json.

        Les codes peuvent etre ceux affiches par test_remote.py
        (ex. 2555904) ou des codes vk (ex. 39), un seul ou une liste.
        """

        with open(self.config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.NEXT_CODES = parse_codes(config["remote_next_code"])
        self.PREVIOUS_CODES = parse_codes(config["remote_previous_code"])

        print("[REMOTE] NEXT CODES (vk):", sorted(self.NEXT_CODES))
        print("[REMOTE] PREVIOUS CODES (vk):", sorted(self.PREVIOUS_CODES))

    @staticmethod
    def _get_vk(key):
        # Touches speciales (Key.right, Key.page_up...) : key.value.vk
        # Touches normales (KeyCode) : key.vk
        vk = getattr(getattr(key, "value", None), "vk", None)
        if vk is None:
            vk = getattr(key, "vk", None)
        return vk

    def on_press(self, key):

        code = self._get_vk(key)

        if code in self.NEXT_CODES:
            print("[REMOTE] NEXT PRESSED")
            self.next_pressed.emit()

        elif code in self.PREVIOUS_CODES:
            print("[REMOTE] PREVIOUS PRESSED")
            self.previous_requested.emit()


    def start(self):

        if self.listener is not None:
            return

        self.listener = keyboard.Listener(
            on_press=self.on_press
        )

        self.listener.start()

        print("[REMOTE] Remote Control Started")

    def stop(self):

        if self.listener is not None:
            self.listener.stop()
            self.listener = None

        print("[REMOTE] Remote Control Stopped")
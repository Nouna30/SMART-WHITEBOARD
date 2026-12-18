import ctypes
from ctypes import wintypes

# =====================================================
# CONSTANTES WINDOWS
# =====================================================

WM_INPUT = 0x00FF
WM_DESTROY = 0x0002

RID_INPUT = 0x10000003
RIM_TYPEKEYBOARD = 1

RIDEV_INPUTSINK = 0x00000100

RI_KEY_BREAK = 0x0001
RI_KEY_E0 = 0x0002
RI_KEY_E1 = 0x0004

HWND_MESSAGE = ctypes.c_void_p(-3)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

user32.CreateWindowExW.restype = wintypes.HWND

user32.CreateWindowExW.argtypes = [
    wintypes.DWORD,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.DWORD,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.HWND,
    wintypes.HANDLE,
    wintypes.HINSTANCE,
    ctypes.c_void_p
]
user32.DefWindowProcW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM
]

user32.DefWindowProcW.restype = ctypes.c_ssize_t
# =====================================================
# STRUCTURES RAW INPUT
# =====================================================

class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [
        ("usUsagePage", wintypes.USHORT),
        ("usUsage", wintypes.USHORT),
        ("dwFlags", wintypes.DWORD),
        ("hwndTarget", wintypes.HWND)
    ]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        ("dwType", wintypes.DWORD),
        ("dwSize", wintypes.DWORD),
        ("hDevice", wintypes.HANDLE),
        ("wParam", wintypes.WPARAM)
    ]


class RAWKEYBOARD(ctypes.Structure):
    _fields_ = [
        ("MakeCode", wintypes.USHORT),
        ("Flags", wintypes.USHORT),
        ("Reserved", wintypes.USHORT),
        ("VKey", wintypes.USHORT),
        ("Message", wintypes.UINT),
        ("ExtraInformation", wintypes.ULONG)
    ]


# =====================================================
# CONFIGURATION RAW INPUT
# =====================================================

def register_keyboard(hwnd):

    device = RAWINPUTDEVICE(
        usUsagePage=0x01,
        usUsage=0x06,
        dwFlags=RIDEV_INPUTSINK,
        hwndTarget=hwnd
    )

    result = user32.RegisterRawInputDevices(
        ctypes.byref(device),
        1,
        ctypes.sizeof(RAWINPUTDEVICE)
    )

    if not result:
        raise ctypes.WinError(ctypes.get_last_error())

    print("[RAW INPUT] Clavier enregistré avec succès.")


# =====================================================
# LECTURE DES EVENEMENTS
# =====================================================

def process_raw_input(lparam):

    size = wintypes.UINT(0)

    result = user32.GetRawInputData(
        lparam,
        RID_INPUT,
        None,
        ctypes.byref(size),
        ctypes.sizeof(RAWINPUTHEADER)
    )

    if result == -1:
        return

    buffer = ctypes.create_string_buffer(size.value)

    result = user32.GetRawInputData(
        lparam,
        RID_INPUT,
        buffer,
        ctypes.byref(size),
        ctypes.sizeof(RAWINPUTHEADER)
    )

    if result == -1:
        return

    header = RAWINPUTHEADER.from_buffer_copy(buffer)

    if header.dwType != RIM_TYPEKEYBOARD:
        return

    offset = ctypes.sizeof(RAWINPUTHEADER)

    keyboard = RAWKEYBOARD.from_buffer_copy(
        buffer,
        offset
    )

    is_release = bool(keyboard.Flags & RI_KEY_BREAK)

    if is_release:
        event = "RELEASE"
    else:
        event = "PRESS"

    print(
        f"[{event}] "
        f"VKey={keyboard.VKey} | "
        f"ScanCode={keyboard.MakeCode} | "
        f"Flags={keyboard.Flags} | "
        f"Device={header.hDevice}"
    )


# =====================================================
# FENETRE WINDOWS
# =====================================================

WNDPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM
)


def window_proc(hwnd, message, wparam, lparam):

    if message == WM_INPUT:
        process_raw_input(lparam)
        return user32.DefWindowProcW(
            hwnd, message, wparam, lparam
        )

    if message == WM_DESTROY:
        user32.PostQuitMessage(0)
        return 0

    return user32.DefWindowProcW(
        hwnd, message, wparam, lparam
    )


# =====================================================
# MAIN
# =====================================================

class WNDCLASS(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HANDLE),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR)
    ]


def main():

    print("====================================")
    print("       WINDOWS RAW INPUT TEST")
    print("====================================")
    print("Teste les boutons de ta télécommande.")
    print("Maintiens NEXT pendant 3 secondes.")
    print("Appuie sur CTRL+C pour terminer.")
    print("------------------------------------")

    instance = kernel32.GetModuleHandleW(None)

    # Garder la callback en mémoire
    callback = WNDPROC(window_proc)

    wc = WNDCLASS()
    wc.lpfnWndProc = callback
    wc.hInstance = instance
    wc.lpszClassName = "RawInputTestWindow"

    atom = user32.RegisterClassW(ctypes.byref(wc))

    if not atom:
        raise ctypes.WinError(ctypes.get_last_error())

    hwnd = user32.CreateWindowExW(
        0,
        wc.lpszClassName,
        "Raw Input Test",
        0,
        0, 0, 0, 0,
        HWND_MESSAGE,
        None,
        instance,
        None
    )

    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())

    register_keyboard(hwnd)

    msg = wintypes.MSG()

    while True:

        result = user32.GetMessageW(
            ctypes.byref(msg),
            None,
            0,
            0
        )

        if result <= 0:
            break

        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


if __name__ == "__main__":
    main()
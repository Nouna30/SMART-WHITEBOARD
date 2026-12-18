import ctypes
from ctypes import wintypes
import time

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# =========================================================
# CONSTANTES WINDOWS
# =========================================================

WM_INPUT = 0x00FF
WM_DESTROY = 0x0002

RID_INPUT = 0x10000003
RIDI_DEVICENAME = 0x20000007

RIM_TYPEKEYBOARD = 1

RIDEV_INPUTSINK = 0x00000100

HWND_MESSAGE = ctypes.c_void_p(-3)

# =========================================================
# STRUCTURES WINDOWS RAW INPUT
# =========================================================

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


class RAWINPUTUNION(ctypes.Union):
    _fields_ = [
        ("keyboard", RAWKEYBOARD)
    ]


class RAWINPUT(ctypes.Structure):
    _fields_ = [
        ("header", RAWINPUTHEADER),
        ("data", RAWINPUTUNION)
    ]


# =========================================================
# CONFIGURATION DES FONCTIONS WINDOWS
# =========================================================

kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

user32.RegisterRawInputDevices.argtypes = [
    ctypes.POINTER(RAWINPUTDEVICE),
    wintypes.UINT,
    wintypes.UINT
]
user32.RegisterRawInputDevices.restype = wintypes.BOOL

user32.GetRawInputData.argtypes = [
    wintypes.HANDLE,
    wintypes.UINT,
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.UINT),
    wintypes.UINT
]
user32.GetRawInputData.restype = wintypes.UINT

user32.GetRawInputDeviceInfoW.argtypes = [
    wintypes.HANDLE,
    wintypes.UINT,
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.UINT)
]
user32.GetRawInputDeviceInfoW.restype = wintypes.UINT

user32.DefWindowProcW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM
]
user32.DefWindowProcW.restype = ctypes.c_ssize_t


# =========================================================
# IDENTIFICATION DU PERIPHERIQUE
# =========================================================

def get_device_name(handle):

    size = wintypes.UINT(0)

    user32.GetRawInputDeviceInfoW(
        handle,
        RIDI_DEVICENAME,
        None,
        ctypes.byref(size)
    )

    if size.value == 0:
        return "INCONNU"

    buffer = ctypes.create_unicode_buffer(size.value)

    result = user32.GetRawInputDeviceInfoW(
        handle,
        RIDI_DEVICENAME,
        buffer,
        ctypes.byref(size)
    )

    if result == 0xFFFFFFFF:
        return "ERREUR"

    return buffer.value


# =========================================================
# TRAITEMENT DES EVENEMENTS
# =========================================================

def process_raw_input(lparam):

    size = wintypes.UINT(0)

    result = user32.GetRawInputData(
        wintypes.HANDLE(lparam),
        RID_INPUT,
        None,
        ctypes.byref(size),
        ctypes.sizeof(RAWINPUTHEADER)
    )

    if result == 0xFFFFFFFF or size.value == 0:
        return

    buffer = ctypes.create_string_buffer(size.value)

    result = user32.GetRawInputData(
        wintypes.HANDLE(lparam),
        RID_INPUT,
        buffer,
        ctypes.byref(size),
        ctypes.sizeof(RAWINPUTHEADER)
    )

    if result == 0xFFFFFFFF:
        return

    raw = ctypes.cast(
        buffer,
        ctypes.POINTER(RAWINPUT)
    ).contents

    if raw.header.dwType != RIM_TYPEKEYBOARD:
        return

    key = raw.data.keyboard

    device_name = get_device_name(raw.header.hDevice)

    event = "RELEASE" if key.Flags & 0x01 else "PRESS"

    print("\n" + "=" * 65)
    print(f"[{time.strftime('%H:%M:%S')}.{int(time.time()*1000)%1000:03d}]")
    print("EVENEMENT :", event)
    print("VKey      :", key.VKey)
    print("ScanCode  :", key.MakeCode)
    print("Flags     :", key.Flags)
    print("Message   :", hex(key.Message))
    print("Device    :", device_name)

    if "VID_1EA7&PID_1066" in device_name.upper():
        print(">>> SOURCE : TELECOMMANDE WIRELESS PRESENT")
    else:
        print(">>> SOURCE : AUTRE PERIPHERIQUE")


# =========================================================
# WINDOW PROCEDURE
# =========================================================

WNDPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM
)


@WNDPROC
def window_proc(hwnd, msg, wparam, lparam):

    if msg == WM_INPUT:
        process_raw_input(lparam)
        return user32.DefWindowProcW(
            hwnd, msg, wparam, lparam
        )

    if msg == WM_DESTROY:
        user32.PostQuitMessage(0)
        return 0

    return user32.DefWindowProcW(
        hwnd, msg, wparam, lparam
    )


# =========================================================
# CREATION DE LA FENETRE
# =========================================================

class WNDCLASS(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HANDLE),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HANDLE),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR)
    ]


kernel32.GetModuleHandleW.restype = wintypes.HMODULE

instance = kernel32.GetModuleHandleW(None)

class_name = "RawInputRemoteWindow"

wc = WNDCLASS()
wc.lpfnWndProc = window_proc
wc.hInstance = instance
wc.lpszClassName = class_name

user32.RegisterClassW(ctypes.byref(wc))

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

hwnd = user32.CreateWindowExW(
    0,
    class_name,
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


# =========================================================
# ENREGISTREMENT RAW INPUT
# =========================================================

device = RAWINPUTDEVICE(
    0x01,             # Usage Page Keyboard
    0x06,             # Usage Keyboard
    RIDEV_INPUTSINK,
    hwnd
)

success = user32.RegisterRawInputDevices(
    ctypes.byref(device),
    1,
    ctypes.sizeof(RAWINPUTDEVICE)
)

if not success:
    raise ctypes.WinError(ctypes.get_last_error())


# =========================================================
# DEMARRAGE
# =========================================================

print("=" * 65)
print("       WINDOWS RAW INPUT - TELECOMMANDE")
print("=" * 65)

print("\n[OK] Surveillance active.")
print("Teste maintenant :")
print("1. NEXT : clic simple")
print("2. NEXT : maintien 3 secondes")
print("3. PREVIOUS : clic simple")
print("4. PREVIOUS : maintien 3 secondes")
print("5. Clavier physique : flèche droite maintenue")
print("\nAppuie sur Ctrl+C pour arrêter.\n")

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
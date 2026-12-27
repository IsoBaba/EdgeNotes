"""Windows'ta buzlu cam (Acrylic) efekti. Diğer sistemlerde False döner, uygulama
otomatik olarak renkli yarı saydam karta geri düşer."""
import sys


def _call(widget, state: int, rgb=(0, 0, 0), alpha=0x40) -> bool:
    import ctypes

    class ACCENT_POLICY(ctypes.Structure):
        _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                    ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]

    class WINCOMPATTRDATA(ctypes.Structure):
        _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.c_void_p),
                    ("SizeOfData", ctypes.c_size_t)]

    hwnd = ctypes.c_void_p(int(widget.winId()))
    r, g, b = rgb
    accent = ACCENT_POLICY(state, 0, (alpha << 24) | (b << 16) | (g << 8) | r, 0)
    data = WINCOMPATTRDATA(19, ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p),
                           ctypes.sizeof(accent))
    ok = ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
    if state:  # Windows 11'de yuvarlak köşe (Windows 10'da sessizce yok sayılır)
        pref = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref),
                                                   ctypes.sizeof(pref))
    return bool(ok)


def enable(widget, rgb, alpha=0x40) -> bool:
    if sys.platform != "win32":
        return False
    try:
        return _call(widget, 4, rgb, alpha)  # 4 = ACCENT_ENABLE_ACRYLICBLURBEHIND
    except Exception:
        return False


def disable(widget) -> None:
    if sys.platform != "win32":
        return
    try:
        _call(widget, 0)
    except Exception:
        pass

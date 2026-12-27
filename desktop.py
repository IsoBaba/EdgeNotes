"""Windows'ta pencere durumu yardımcıları: kenarı kaplayan pencere, masaüstü gösterimi, katman.

Not: Yalnızca Windows'ta işlev görür; diğer sistemlerde güvenli varsayılanlar döner.
"""
from __future__ import annotations

import os
import sys

_IGNORED_CLASSES = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
    "NotifyIconOverflowWindow", "TopLevelWindowForOverflowXamlIsland",
    "XamlExplorerHostIslandWindow", "Windows.UI.Core.CoreWindow",
}
_GWL_EXSTYLE = -20
_WS_EX_TOOLWINDOW = 0x00000080
_WS_EX_NOACTIVATE = 0x08000000
_DWMWA_EXTENDED_FRAME_BOUNDS = 9
_DWMWA_CLOAKED = 14
_MIN_SIZE = 50  # bundan küçük pencereler sayılmaz


def app_windows() -> list[tuple[str, tuple[int, int, int, int]]]:
    """Ekranda görünen sıradan uygulama pencereleri: [("sınıf adı", (sol, üst, sağ, alt))].
    Küçültülmüş, başka sanal masaüstündeki, araç/bildirim penceresi olanlar ve kendi
    pencerelerimiz sayılmaz."""
    if sys.platform != "win32":
        return []
    try:
        import ctypes
        from ctypes import wintypes

        user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.IsIconic.argtypes = [wintypes.HWND]
        user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p,
                                              wintypes.DWORD]
        sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        my_pid = os.getpid()
        found: list = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def cb(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return True
            if user32.GetWindowLongW(hwnd, _GWL_EXSTYLE) & (_WS_EX_TOOLWINDOW | _WS_EX_NOACTIVATE):
                return True
            cloaked = wintypes.DWORD(0)
            dwm.DwmGetWindowAttribute(hwnd, _DWMWA_CLOAKED, ctypes.byref(cloaked),
                                      ctypes.sizeof(cloaked))
            if cloaked.value:  # başka sanal masaüstünde / askıya alınmış
                return True
            pid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == my_pid:
                return True
            cls = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, cls, 256)
            if cls.value in _IGNORED_CLASSES:
                return True
            r = wintypes.RECT()
            if dwm.DwmGetWindowAttribute(hwnd, _DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r),
                                         ctypes.sizeof(r)) != 0:
                user32.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right - r.left < _MIN_SIZE or r.bottom - r.top < _MIN_SIZE:
                return True
            if r.right <= 0 or r.left >= sw or r.bottom <= 0 or r.top >= sh:
                return True  # ekran dışında
            found.append((cls.value,  # başlık alınmaz: günlüğe kişisel bilgi yazılmasın
                          (r.left, r.top, r.right, r.bottom)))
            return True

        user32.EnumWindows(cb, 0)
        return found
    except Exception:
        return []


def first_over(wins, x: int, y: int, w: int, h: int) -> str | None:
    """Listedeki pencerelerden (x, y, w, h) dikdörtgenine değen ilkinin açıklaması."""
    for desc, (l, t, r, b) in wins:
        if not (r <= x or l >= x + w or b <= y or t >= y + h):
            return desc
    return None


def window_over(x: int, y: int, w: int, h: int) -> str | None:
    return first_over(app_windows(), x, y, w, h)


def set_topmost(widget, on: bool) -> None:
    """Pencereyi geçici olarak diğerlerinin üstüne al / bırak (yeniden oluşturmadan)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        user32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                                        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        insert_after = ctypes.c_void_p(-1 if on else -2)  # HWND_TOPMOST / HWND_NOTOPMOST
        # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
        user32.SetWindowPos(ctypes.c_void_p(int(widget.winId())), insert_after, 0, 0, 0, 0,
                            0x0001 | 0x0002 | 0x0010)
    except Exception:
        pass

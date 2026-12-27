"""Tam ekran uygulama (oyun, film, F11 tarayıcı, sunum) açık mı? Yalnızca Windows'ta çalışır;
diğer sistemlerde her zaman False döner."""
import sys


def is_fullscreen_app() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        state = ctypes.c_int()
        hr = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
        # 2 = tam ekran uygulama, 3 = tam ekran Direct3D (oyun), 4 = sunum modu
        return hr == 0 and state.value in (2, 3, 4)
    except Exception:
        return False

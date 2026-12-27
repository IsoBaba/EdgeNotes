"""Windows'a uygulamanın adını bildirir: kaynak koddan çalışınca bildirimlerde "Python" yazmasın."""
import sys
from pathlib import Path

from frozen import FROZEN

APP_ID = "IsoBaba.EdgeNotes"


def set_identity() -> None:
    """İlk pencereden önce çağrılmalı. Paketlenmiş sürümün adı zaten EdgeNotes.exe'den gelir."""
    if sys.platform != "win32" or FROZEN:
        return
    try:
        import ctypes
        import winreg
        icon = Path(__file__).resolve().parent / "edgenotes.ico"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\AppUserModelId\{APP_ID}") as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "EdgeNotes")
            winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, str(icon))
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))
    except Exception as e:  # ad görünmese de program çalışsın
        print(f"Uygulama adı bildirilemedi: {e}")

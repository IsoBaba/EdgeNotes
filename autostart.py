"""Oturum açılışında otomatik başlatma (Windows: kayıt defteri Run anahtarı, Linux: autostart)."""
import sys
from pathlib import Path

from frozen import FROZEN

APP_NAME = "EdgeNotes"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _command() -> str:
    exe = Path(sys.executable)
    if FROZEN:
        return f'"{exe}"'
    if sys.platform == "win32":
        pyw = exe.with_name("pythonw.exe")  # konsol penceresi açmadan çalışır
        if pyw.exists():
            exe = pyw
    script = Path(__file__).resolve().parent / "main.py"
    return f'"{exe}" "{script}"'


def _desktop_file() -> Path:
    return Path.home() / ".config" / "autostart" / "edgenotes.desktop"


def is_enabled() -> bool:
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
                winreg.QueryValueEx(k, APP_NAME)
            return True
        except OSError:
            return False
    return _desktop_file().exists()


def set_enabled(on: bool) -> bool:
    """Başarılıysa True döner."""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                if on:
                    winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, _command())
                else:
                    try:
                        winreg.DeleteValue(k, APP_NAME)
                    except FileNotFoundError:
                        pass
            return True
        f = _desktop_file()
        if on:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"[Desktop Entry]\nType=Application\nName={APP_NAME}\nExec={_command()}\n"
                         "X-GNOME-Autostart-enabled=true\n", "utf-8")
        elif f.exists():
            f.unlink()
        return True
    except Exception as e:
        print(f"Otomatik başlatma ayarlanamadı: {e}")
        return False

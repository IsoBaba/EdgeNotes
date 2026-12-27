"""Kurulum dosyasıyla (EdgeNotes-Setup.exe) kurulan, Python gerektirmeyen sürüm için yardımcılar."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QTimer

FROZEN = bool(getattr(sys, "frozen", False))
EXE = Path(sys.executable)


def spawn(args: list[str], cwd: Path) -> None:
    """Programdan bağımsız bir süreç başlat (PyInstaller'ın kendi ortamını devretmeden)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI_", "_MEIPASS"))}
    if FROZEN:
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)
    subprocess.Popen(args, cwd=cwd, env=env, close_fds=True)


class QuitListener(QAbstractNativeEventFilter):
    """Kurulum programı güncellemeden önce EdgeNotes'tan kapanmasını ister (installer/EdgeNotes.iss)."""

    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.message = 0
        if sys.platform == "win32":
            import ctypes
            self.message = ctypes.windll.user32.RegisterWindowMessageW("EdgeNotes.Quit")
            QCoreApplication.instance().installNativeEventFilter(self)

    def nativeEventFilter(self, event_type, message):
        if self.message and bytes(event_type) == b"windows_generic_MSG":
            from ctypes import wintypes
            if wintypes.MSG.from_address(int(message)).message == self.message:
                QTimer.singleShot(0, self.callback)
        return False, 0

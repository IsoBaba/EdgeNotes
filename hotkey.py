"""Genel (global) kısayol: uygulama arkadayken de çalışır. Yalnızca Windows'ta işlev görür
(RegisterHotKey + Qt yerel olay süzgeci); diğer sistemlerde register() False döner."""
from __future__ import annotations

import sys

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QTimer

from i18n import tr

_MODS = {"alt": 0x1, "ctrl": 0x2, "control": 0x2, "shift": 0x4, "win": 0x8}
_KEYS = {"space": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "insert": 0x2D,
         "delete": 0x2E, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22}
_MOD_NOREPEAT = 0x4000
_WM_HOTKEY = 0x0312
_HOTKEY_ID = 0x4E31  # uygulamaya özgü sabit kimlik


def parse(spec: str) -> tuple[int, int] | None:
    """'ctrl+alt+n' -> (değiştirici bayrakları, sanal tuş kodu); geçersizse None."""
    mods, vk = 0, 0
    for part in (p.strip().lower() for p in spec.split("+")):
        if not part:
            return None
        if part in _MODS:
            mods |= _MODS[part]
        elif part in _KEYS:
            vk = _KEYS[part]
        elif len(part) == 1 and part.isascii() and part.isalnum():
            vk = ord(part.upper())
        elif part[0] == "f" and part[1:].isdigit() and 1 <= int(part[1:]) <= 24:
            vk = 0x70 + int(part[1:]) - 1
        else:
            return None
    return (mods, vk) if mods and vk else None  # en az bir değiştirici şart


class GlobalHotkey(QAbstractNativeEventFilter):
    def __init__(self, spec: str, callback):
        super().__init__()
        self.spec, self.callback = spec, callback
        self.error = ""
        self._registered = False

    def register(self) -> bool:
        if sys.platform != "win32":
            self.error = tr("yalnızca Windows'ta desteklenir")
            return False
        parsed = parse(self.spec)
        if parsed is None:
            self.error = tr("'{}' geçerli bir kısayol değil (örn. ctrl+alt+n)", self.spec)
            return False
        try:
            import ctypes
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            ok = user32.RegisterHotKey(None, _HOTKEY_ID, parsed[0] | _MOD_NOREPEAT, parsed[1])
            if not ok:
                code = ctypes.get_last_error()
                self.error = (tr("başka bir uygulama bu kısayolu kullanıyor") if code == 1409
                              else tr("RegisterHotKey hata kodu {}", code))
                return False
        except Exception as e:
            self.error = str(e)
            return False
        QCoreApplication.instance().installNativeEventFilter(self)
        self._registered = True
        return True

    def unregister(self) -> None:
        if not self._registered:
            return
        self._registered = False
        try:
            import ctypes
            ctypes.windll.user32.UnregisterHotKey(None, _HOTKEY_ID)
            QCoreApplication.instance().removeNativeEventFilter(self)
        except Exception:
            pass

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) == b"windows_generic_MSG":
            from ctypes import wintypes
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == _WM_HOTKEY and msg.wParam == _HOTKEY_ID:
                QTimer.singleShot(0, self.callback)  # süzgeçte iş yapma, olay döngüsüne bırak
                return True, 0
        return False, 0

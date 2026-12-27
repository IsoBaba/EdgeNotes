"""Renkler ve açık/koyu tema. Sekiz not rengi; her birinin açık ve koyu tema tonu var."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication

# isim: (açık tema rengi, koyu tema rengi)
COLORS = {
    "yellow": ((255, 218, 90),  (172, 130, 14)),
    "orange": ((255, 176, 100), (184, 96, 24)),
    "pink":   ((255, 158, 188), (184, 60, 112)),
    "purple": ((196, 164, 248), (118, 82, 184)),
    "blue":   ((128, 182, 255), (44, 100, 192)),
    "teal":   ((110, 220, 206), (20, 132, 130)),
    "green":  ((148, 226, 126), (54, 146, 60)),
    "gray":   ((210, 214, 224), (88, 91, 102)),
}
ORDER = list(COLORS)


def is_dark() -> bool:
    try:
        return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return False


def rgb(name: str) -> tuple[int, int, int]:
    light, dark = COLORS.get(name, COLORS["yellow"])
    return dark if is_dark() else light


def tint(name: str, alpha: int) -> QColor:
    r, g, b = rgb(name)
    return QColor(r, g, b, alpha)


def accent(name: str) -> QColor:
    c = QColor(*rgb(name))
    return c.lighter(135) if is_dark() else c.darker(135)


def text_color() -> QColor:
    return QColor(244, 244, 246) if is_dark() else QColor(32, 32, 36)


def muted_color() -> QColor:
    c = text_color()
    c.setAlpha(150)
    return c


def css(c: QColor) -> str:
    return f"rgba({c.red()},{c.green()},{c.blue()},{c.alpha()})"


AUTO_COLORS = [c for c in ORDER if c != "gray"]


def next_auto_color(prev: str) -> str:
    """Yeni not için, bir önceki notun renginden sonraki renk (hep farklı)."""
    i = AUTO_COLORS.index(prev) if prev in AUTO_COLORS else -1
    return AUTO_COLORS[(i + 1) % len(AUTO_COLORS)]


def next_color(name: str) -> str:
    i = ORDER.index(name) if name in ORDER else -1
    return ORDER[(i + 1) % len(ORDER)]

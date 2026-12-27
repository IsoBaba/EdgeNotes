"""Kenar şeridi (DeckWindow) ve not penceresi (NoteWindow)."""
from __future__ import annotations

import time

from PySide6.QtCore import (QDateTime, QEvent, QLocale, QPointF, QRect, QRectF, Qt, QTime, QTimer,
                            Signal)
from PySide6.QtGui import (QColor, QFont, QFontMetrics, QGuiApplication, QIntValidator,
                           QKeySequence, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QRegion,
                           QShortcut, QTextCharFormat)
from PySide6.QtWidgets import (QApplication, QComboBox, QDateTimeEdit, QDialog, QFontComboBox, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QSizeGrip, QTextEdit,
                               QToolButton, QVBoxLayout, QWidget)

import desktop
import glass
import theme
from i18n import tr

# ---- ortak ölçüler ----
VISIBLE_W = 24     # kapalıyken görünen şerit genişliği
EXPANDED_W = 270   # not penceresi açılış genişliği
DECK_W = 180       # kenar şeridinde açılan sekmenin genişliği (EXPANDED_W'nin 2/3'ü)
TAB_H = 102        # kenardaki sekme yüksekliği
GAP_TOP = 8        # sekme yığınının üst/alt boşluğu
OVERLAP = 12       # sekmeler birbirinin üstüne bu kadar biner
PITCH = TAB_H - OVERLAP
BLEED = 14         # sekmenin ekran kenarından taşan (görünmeyen) kısmı
BAND_W = 5         # renk şeridi kalınlığı
SLIDE_EASE = 0.10  # sekme kayma hızı (küçük = daha yavaş)
NOTE_H = 150       # yeni not penceresinin başlangıç yüksekliği (genişlik: EXPANDED_W = 270)
MIN_NOTE_H = 68    # not penceresinin elle küçültülebileceği en düşük yükseklik
BAR_H = 24         # not penceresi üst çubuğu
ROW_H = 24         # hatırlatma satırı
FMT_H = 26         # biçim çubuğu


def ui_font(size: float, bold: bool = False) -> QFont:
    f = QFont()
    f.setFamilies(["Segoe UI Variable Text", "Segoe UI", "Inter", "Noto Sans", "Ubuntu",
                   "Sans Serif"])
    f.setPointSizeF(size)
    f.setBold(bold)
    return f


def wrap_text(text: str, fm: QFontMetrics, width: int, first_width: int | None = None) -> list[str]:
    """Metni sözcük sözcük satırlara böl (ilk satır isteğe bağlı daha dar olabilir);
    tek başına sığmayan uzun sözcük harf harf bölünür."""
    lines: list[str] = []
    cur = ""

    def wmax() -> int:
        return first_width if (first_width is not None and not lines) else width

    for word in text.split():
        cand = f"{cur} {word}" if cur else word
        if fm.horizontalAdvance(cand) <= wmax():
            cur = cand
            continue
        if cur:
            lines.append(cur)
        cur = ""
        while fm.horizontalAdvance(word) > wmax() and len(word) > 1:
            k = len(word)
            while k > 1 and fm.horizontalAdvance(word[:k]) > wmax():
                k -= 1
            lines.append(word[:k])
            word = word[k:]
        cur = word
    if cur:
        lines.append(cur)
    return lines


def fmt_time(ts: float) -> str:
    return QLocale().toString(QDateTime.fromSecsSinceEpoch(int(ts)), "d MMM HH:mm")


# ======================================================================
#  Küçük bileşenler
# ======================================================================
class IconButton(QWidget):
    clicked = Signal()

    def __init__(self, kind: str, tip: str = "", parent=None):
        super().__init__(parent)
        self.kind = kind
        self.next_color = "orange"
        self.active = False
        self._hover = False
        self.setFixedSize(22, 22)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tip)

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = theme.text_color()
        if self._hover or (self.kind == "fmt" and self.active):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c.red(), c.green(), c.blue(), 32 if self._hover else 22))
            p.drawRoundedRect(QRectF(self.rect()), 7, 7)
        pen = QPen(c, 1.5)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        cx, cy = self.width() / 2, self.height() / 2
        if self.kind == "close":
            p.drawLine(QPointF(cx - 4, cy - 4), QPointF(cx + 4, cy + 4))
            p.drawLine(QPointF(cx - 4, cy + 4), QPointF(cx + 4, cy - 4))
        elif self.kind == "color":
            p.setBrush(theme.tint(self.next_color, 255))
            p.drawEllipse(QPointF(cx, cy), 5.5, 5.5)
        elif self.kind == "bell":
            path = QPainterPath()
            path.moveTo(cx - 4.2, cy + 3.5)
            path.cubicTo(cx - 4.2, cy - 6.5, cx + 4.2, cy - 6.5, cx + 4.2, cy + 3.5)
            path.closeSubpath()
            p.drawPath(path)
            p.drawLine(QPointF(cx - 1.4, cy + 6), QPointF(cx + 1.4, cy + 6))
            if self.active:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(235, 70, 70))
                p.drawEllipse(QPointF(cx + 5, cy - 5), 2.6, 2.6)
        elif self.kind == "fmt":
            p.setFont(ui_font(9, True))
            p.drawText(QRectF(self.rect()), Qt.AlignCenter, "Aa")
        elif self.kind == "delete":
            p.drawLine(QPointF(cx - 5, cy - 3.5), QPointF(cx + 5, cy - 3.5))
            p.drawLine(QPointF(cx - 1.8, cy - 5.5), QPointF(cx + 1.8, cy - 5.5))
            p.drawRoundedRect(QRectF(cx - 3.6, cy - 2, 7.2, 8), 1.6, 1.6)


class GripHandle(QWidget):
    """Pencereyi sürüklemek için tutamaç (altı nokta)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(14, BAR_H)
        self.setCursor(Qt.SizeAllCursor)
        self.setToolTip(tr("Sürükle"))

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.window().windowHandle():
            self.window().windowHandle().startSystemMove()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(theme.muted_color())
        cx, cy = self.width() / 2, self.height() / 2
        for dx in (-2.2, 2.2):
            for dy in (-4.5, 0, 4.5):
                p.drawEllipse(QPointF(cx + dx, cy + dy), 1.2, 1.2)


class ResizeGrip(QSizeGrip):
    released = Signal()

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        self.released.emit()


class ReminderDialog(QDialog):
    """Tarih/saat seçme penceresi. result_ts: epoch saniye, 0 = hatırlatmayı kaldır."""

    def __init__(self, parent, current_ts: float):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle(tr("Hatırlatma"))
        self.result_ts = 0.0
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        lay.addWidget(QLabel(tr("Bu not için ne zaman hatırlatayım?")))

        self.edit = QDateTimeEdit()
        self.edit.setCalendarPopup(True)
        self.edit.setDisplayFormat("d MMMM yyyy   HH:mm")
        if current_ts > time.time():
            start = QDateTime.fromSecsSinceEpoch(int(current_ts))
        else:
            start = QDateTime.currentDateTime().addSecs(3600)
            start.setTime(QTime(start.time().hour(), start.time().minute()))
        self.edit.setDateTime(start)
        lay.addWidget(self.edit)

        row = QHBoxLayout()
        if current_ts > 0:
            rm = QPushButton(tr("Kaldır"))
            rm.clicked.connect(self._remove)
            row.addWidget(rm)
        row.addStretch(1)
        cancel = QPushButton(tr("İptal"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(tr("Kaydet"))
        ok.setDefault(True)
        ok.clicked.connect(self._save)
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)

    def _save(self):
        self.result_ts = float(self.edit.dateTime().toSecsSinceEpoch())
        self.accept()

    def _remove(self):
        self.result_ts = 0.0
        self.accept()


# ======================================================================
#  Not penceresi
# ======================================================================
class NoteWindow(QWidget):
    closed = Signal(str)

    def __init__(self, store, note_id: str, glass_on: bool):
        # Üstte kalma (always-on-top) YOK: tıkladığın uygulama öne geçer, notlar arkada kalır.
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMinimumSize(200, MIN_NOTE_H)
        self.store, self.note_id, self.glass_on = store, note_id, glass_on
        self._glass_applied = False
        self._closing = False
        self._dirty = False
        self._popped = False
        self._desktop_top = False
        self._top_applied = False
        self._press = None
        self._auto_size = True
        self._alert_on = False
        self._fmt_on = False
        self._seen = ("", "")
        note = self.note

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 4, 10, 6)
        root.setSpacing(2)

        # ---- üst çubuk: tutamaç, başlık, düğmeler ----
        bar = QWidget()
        bar.setFixedHeight(BAR_H)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(1)
        self.handle = GripHandle()
        self.title_edit = QLineEdit(note.title)
        self.title_edit.setFrame(False)
        self.title_edit.setFont(ui_font(9.5, True))
        self.title_edit.setMaxLength(60)
        self.btn_bell = IconButton("bell")
        self.btn_fmt = IconButton("fmt")
        self.btn_color = IconButton("color")
        self.btn_delete = IconButton("delete")
        self.btn_close = IconButton("close")
        bl.addWidget(self.handle)
        bl.addWidget(self.title_edit, 1)
        for b in (self.btn_bell, self.btn_fmt, self.btn_color, self.btn_delete, self.btn_close):
            bl.addWidget(b)
        self.btn_color.next_color = theme.next_color(note.color)
        self.btn_bell.clicked.connect(self.edit_reminder)
        self.btn_fmt.clicked.connect(self.toggle_fmtbar)
        self.btn_color.clicked.connect(self.cycle_color)
        self.btn_delete.clicked.connect(self.delete_note)
        self.btn_close.clicked.connect(self.close)
        root.addWidget(bar)

        # ---- hatırlatma satırı ----
        self.alert = QWidget()
        self.alert.setFixedHeight(ROW_H)
        al = QHBoxLayout(self.alert)
        al.setContentsMargins(2, 0, 0, 0)
        self.alert_lbl = QLabel()
        self.alert_lbl.setFont(ui_font(9, True))
        self.btn_snooze = QPushButton()
        self.btn_dismiss = QPushButton()
        for b in (self.btn_snooze, self.btn_dismiss):
            b.setCursor(Qt.PointingHandCursor)
            b.setFont(ui_font(8.5))
            b.setFixedHeight(20)
        al.addWidget(self.alert_lbl)
        al.addStretch(1)
        al.addWidget(self.btn_snooze)
        al.addWidget(self.btn_dismiss)
        self.btn_snooze.clicked.connect(
            lambda: self.store.set_reminder(self.note_id, time.time() + 600))
        self.btn_dismiss.clicked.connect(lambda: self.store.set_reminder(self.note_id, 0))
        self.alert.hide()
        root.addWidget(self.alert)

        # ---- biçim çubuğu ----
        self.fmtbar = QWidget()
        self.fmtbar.setFixedHeight(FMT_H)
        fl = QHBoxLayout(self.fmtbar)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(3)

        def tbtn(text, setup):
            b = QToolButton()
            b.setText(text)
            b.setCheckable(True)
            b.setFixedSize(22, 22)
            b.setCursor(Qt.PointingHandCursor)
            f = ui_font(9.5)
            setup(f)
            b.setFont(f)
            return b

        self.fb_bold = tbtn("B", lambda f: f.setBold(True))
        self.fb_italic = tbtn("I", lambda f: f.setItalic(True))
        self.fb_under = tbtn("U", lambda f: f.setUnderline(True))
        self.fb_strike = tbtn("S", lambda f: f.setStrikeOut(True))
        self.fb_font = QFontComboBox()
        self.fb_font.setFontFilters(QFontComboBox.ScalableFonts)
        self.fb_font.setFixedSize(92, 22)
        self.fb_size = QComboBox()
        self.fb_size.setEditable(True)
        self.fb_size.addItems(["8", "9", "10", "11", "12", "14", "16", "18", "20", "24", "28"])
        self.fb_size.setCurrentText("11")
        self.fb_size.lineEdit().setValidator(QIntValidator(6, 96, self))
        self.fb_size.setFixedSize(52, 22)
        for w in (self.fb_bold, self.fb_italic, self.fb_under, self.fb_strike):
            fl.addWidget(w)
        fl.addWidget(self.fb_font)
        fl.addWidget(self.fb_size)
        fl.addStretch(1)
        self.fb_bold.clicked.connect(lambda on: self._fmt(
            lambda f: f.setFontWeight(QFont.Weight.Bold if on else QFont.Weight.Normal)))
        self.fb_italic.clicked.connect(lambda on: self._fmt(lambda f: f.setFontItalic(on)))
        self.fb_under.clicked.connect(lambda on: self._fmt(lambda f: f.setFontUnderline(on)))
        self.fb_strike.clicked.connect(lambda on: self._fmt(lambda f: f.setFontStrikeOut(on)))
        self.fb_font.currentFontChanged.connect(
            lambda font: self._fmt(lambda f: f.setFontFamilies([font.family()])))
        self.fb_size.currentTextChanged.connect(self._size_changed)
        self.fmtbar.hide()
        root.addWidget(self.fmtbar)

        # ---- editör ----
        self.editor = QTextEdit()
        self.editor.setFrameShape(QTextEdit.NoFrame)
        self.editor.setAcceptRichText(False)  # dışarıdan yapıştırılan metin sade gelsin
        self.editor.setFont(ui_font(11))
        self._load_content(note)
        root.addWidget(self.editor, 1)

        self.grip = ResizeGrip(self)
        self.grip.setFixedSize(14, 14)
        self.grip.released.connect(self._manual_resize)

        # ---- zamanlayıcılar ----
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(500)
        self._save_timer.timeout.connect(self._flush)
        self._title_timer = QTimer(self)
        self._title_timer.setSingleShot(True)
        self._title_timer.setInterval(500)
        self._title_timer.timeout.connect(self._flush_title)
        self._grow_timer = QTimer(self)
        self._grow_timer.setSingleShot(True)
        self._grow_timer.setInterval(120)
        self._grow_timer.timeout.connect(self._grow)
        self.title_edit.installEventFilter(self)
        self.editor.viewport().installEventFilter(self)
        self.editor.textChanged.connect(self._text_changed)
        self.editor.currentCharFormatChanged.connect(self._sync_fmt)
        self.title_edit.textEdited.connect(lambda _t: self._title_timer.start())
        self.title_edit.returnPressed.connect(lambda: self.editor.setFocus())

        QShortcut(QKeySequence("Esc"), self, activated=self.close)
        QShortcut(QKeySequence("Ctrl+."), self, activated=self.cycle_color)
        QShortcut(QKeySequence("Ctrl+Backspace"), self, activated=self.delete_note)
        QShortcut(QKeySequence("Ctrl+B"), self, activated=self.fb_bold.click)
        QShortcut(QKeySequence("Ctrl+I"), self, activated=self.fb_italic.click)
        QShortcut(QKeySequence("Ctrl+U"), self, activated=self.fb_under.click)

        self._last_color = note.color
        self.store.changed.connect(self._on_store_changed)
        hints = QGuiApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(lambda *_: self._on_theme())
        self._restyle()
        self._texts()
        self._update_reminder_ui(initial=True)
        self._fit_initial()

    @property
    def note(self):
        return self.store.notes.get(self.note_id)

    # ---------- dil ----------
    def _texts(self):
        for wd, tip in ((self.handle, "Sürükle"), (self.btn_fmt, "Yazı biçimi"),
                        (self.btn_color, "Rengi değiştir (Ctrl+.)"), (self.btn_delete, "Notu sil"),
                        (self.btn_close, "Kapat (Esc)"), (self.fb_bold, "Kalın (Ctrl+B)"),
                        (self.fb_italic, "İtalik (Ctrl+I)"), (self.fb_under, "Altı çizili (Ctrl+U)"),
                        (self.fb_strike, "Üstü çizili"), (self.fb_font, "Yazı tipi"),
                        (self.fb_size, "Yazı boyutu")):
            wd.setToolTip(tr(tip))
        self.title_edit.setPlaceholderText(tr("Başlık"))
        self.editor.setPlaceholderText(tr("Notunu yaz…"))
        self.btn_snooze.setText(tr("10 dk ertele"))
        self.btn_dismiss.setText(tr("Kapat"))

    def retranslate(self):
        self._texts()
        self._update_reminder_ui()

    def save_now(self):
        """Bekleyen yazıları hemen kaydet (program kapanırken)."""
        self._save_timer.stop()
        self._title_timer.stop()
        self._flush()
        self._flush_title()

    # ---------- içerik ----------
    def _load_content(self, n):
        pos = self.editor.textCursor().position()
        self.editor.blockSignals(True)
        if n.html:
            self.editor.setHtml(n.html)
        else:
            self.editor.setPlainText(n.text)
        cur = self.editor.textCursor()
        cur.setPosition(min(pos, max(0, len(self.editor.toPlainText()))))
        self.editor.setTextCursor(cur)
        self.editor.blockSignals(False)
        self._seen = (n.text, n.html)

    def _text_changed(self):
        self._dirty = True
        self._save_timer.start()
        if self._auto_size:
            self._grow_timer.start()

    def _flush(self):
        n = self.note
        if n and not n.deleted and self._dirty:
            text, html = self.editor.toPlainText(), self.editor.toHtml()
            self._seen = (text, html)
            self._dirty = False
            self.store.set_content(self.note_id, text, html)

    def _flush_title(self):
        n = self.note
        if n and not n.deleted:
            self.store.set_title(self.note_id, self.title_edit.text().strip())

    # ---------- biçimlendirme ----------
    def _fmt(self, fn):
        f = QTextCharFormat()
        fn(f)
        self.editor.mergeCurrentCharFormat(f)
        self.editor.setFocus()

    def _size_changed(self, text: str):
        if text.isdigit() and 6 <= int(text) <= 96:
            self._fmt(lambda f: f.setFontPointSize(float(text)))

    def _sync_fmt(self, *_):
        f = self.editor.currentFont()
        for b, v in ((self.fb_bold, f.bold()), (self.fb_italic, f.italic()),
                     (self.fb_under, f.underline()), (self.fb_strike, f.strikeOut())):
            b.blockSignals(True)
            b.setChecked(v)
            b.blockSignals(False)
        self.fb_font.blockSignals(True)
        self.fb_font.setCurrentFont(f)
        self.fb_font.blockSignals(False)
        self.fb_size.blockSignals(True)
        self.fb_size.setCurrentText(str(int(round(f.pointSizeF()))))
        self.fb_size.blockSignals(False)

    def toggle_fmtbar(self):
        self._fmt_on = not self._fmt_on
        self.fmtbar.setVisible(self._fmt_on)
        self.btn_fmt.active = self._fmt_on
        self.btn_fmt.update()
        self._adjust_height((FMT_H + 2) * (1 if self._fmt_on else -1))
        if self._fmt_on:
            self._sync_fmt()
            self.editor.setFocus()

    # ---------- boyut ----------
    def _avail(self) -> QRect:
        return QGuiApplication.primaryScreen().availableGeometry()

    def _chrome(self) -> int:
        h = 4 + 6 + BAR_H + 2
        if self._alert_on:
            h += ROW_H + 2
        if self._fmt_on:
            h += FMT_H + 2
        return h

    def _needed_height(self, width: int) -> int:
        d = self.editor.document().clone()
        d.setTextWidth(max(40, width - 20))
        return int(d.size().height()) + 2 + self._chrome()

    def _fit_initial(self):
        """Açılırken: küçük ('Yeni not' kutusu boyutunda); metin uzunsa tamamını gösterecek kadar büyük."""
        cap = int(self._avail().height() * 0.7)
        w = EXPANDED_W
        h = self._needed_height(w)
        if h > cap:
            w = 400
            h = self._needed_height(w)
        self.resize(w, max(NOTE_H, min(h, cap)))

    def _grow(self):
        if not self._auto_size:
            return
        cap = int(self._avail().height() * 0.7)
        h = min(cap, self._needed_height(self.width()))
        if h > self.height():
            self.resize(self.width(), h)
            self._keep_on_screen()

    def _adjust_height(self, delta: int):
        if not self.isVisible():
            return
        cap = int(self._avail().height() * 0.7)
        self.resize(self.width(), max(MIN_NOTE_H, min(cap, self.height() + delta)))
        self._keep_on_screen()

    def _keep_on_screen(self):
        a = self._avail()
        g = self.frameGeometry()
        if g.bottom() > a.bottom():
            self.move(g.x(), max(a.top(), a.bottom() - g.height()))

    def _manual_resize(self):
        self._auto_size = False  # kullanıcı elle boyutlandırdı; artık dokunma

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.grip.move(self.width() - self.grip.width() - 2, self.height() - self.grip.height() - 2)
        self.grip.raise_()

    # ---------- görünüm ----------
    def _restyle(self):
        t, m = theme.text_color(), theme.muted_color()
        sel = "rgba(255,255,255,70)" if theme.is_dark() else "rgba(0,0,0,45)"
        self.editor.setStyleSheet(
            f"QTextEdit{{background:transparent;border:none;color:{t.name()};"
            f"selection-background-color:{sel};}}"
            "QScrollBar:vertical{width:8px;background:transparent;margin:0;}"
            "QScrollBar::handle:vertical{background:rgba(128,128,128,90);border-radius:4px;"
            "min-height:24px;}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
            "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}")
        pal = self.editor.palette()
        pal.setColor(QPalette.PlaceholderText, m)
        self.editor.setPalette(pal)
        self.title_edit.setStyleSheet(
            f"QLineEdit{{background:transparent;border:none;color:{t.name()};"
            f"selection-background-color:{sel};padding:0 2px;}}")
        tp = self.title_edit.palette()
        tp.setColor(QPalette.PlaceholderText, m)
        self.title_edit.setPalette(tp)
        self.alert_lbl.setStyleSheet(f"color:{theme.css(m)};background:transparent;")
        btn = (f"QPushButton{{background:rgba(128,128,128,45);border:none;border-radius:7px;"
               f"padding:0 9px;color:{t.name()};}}QPushButton:hover{{background:rgba(128,128,128,90);}}")
        self.btn_snooze.setStyleSheet(btn)
        self.btn_dismiss.setStyleSheet(btn)
        tool = (f"QToolButton{{background:transparent;border:none;border-radius:6px;color:{t.name()};}}"
                "QToolButton:hover{background:rgba(128,128,128,45);}"
                "QToolButton:checked{background:rgba(128,128,128,85);}")
        for b in (self.fb_bold, self.fb_italic, self.fb_under, self.fb_strike):
            b.setStyleSheet(tool)
        combo = (f"QComboBox{{background:rgba(128,128,128,40);border:none;border-radius:6px;"
                 f"padding:0 5px;color:{t.name()};}}"
                 "QComboBox::drop-down{width:12px;border:none;}")
        self.fb_font.setStyleSheet(combo)
        self.fb_size.setStyleSheet(combo)
        # açılır listeler: koyu temada siyah-üstüne-siyah olmasın
        bg = QColor(44, 44, 49) if theme.is_dark() else QColor(252, 252, 253)
        popup = (f"QListView{{background:{bg.name()};color:{t.name()};"
                 "border:1px solid rgba(128,128,128,90);outline:0;"
                 "selection-background-color:#2f6fd0;selection-color:#ffffff;}"
                 "QListView::item{padding:3px 6px;}")
        for cb in (self.fb_font, self.fb_size):
            cb.view().setStyleSheet(popup)
        self.fb_font.view().setMinimumWidth(230)

    def _on_theme(self):
        self._restyle()
        self._apply_glass()

    def set_glass(self, on: bool):
        self.glass_on = on
        self._apply_glass()

    def _apply_glass(self):
        n = self.note
        if self.glass_on and n:
            self._glass_applied = glass.enable(self, theme.rgb(n.color))
        else:
            glass.disable(self)
            self._glass_applied = False
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        self._apply_glass()
        self._top_applied = False  # pencere yeniden gösterilince katmanı tekrar uygula
        self._apply_top()

    def paintEvent(self, e):
        n = self.note
        name = n.color if n else "yellow"
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        if self._glass_applied:
            p.fillRect(rect, theme.tint(name, 140))  # köşeleri Windows yuvarlıyor
            p.setPen(QPen(QColor(255, 255, 255, 60), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
        else:
            path = QPainterPath()
            path.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
            p.fillPath(path, theme.tint(name, 240))
            edge = QColor(255, 255, 255, 70) if theme.is_dark() else QColor(0, 0, 0, 35)
            p.setPen(QPen(edge, 1))
            p.drawPath(path)

    # ---------- sürükleme: kutunun herhangi bir yerinden ----------
    def _start_move(self):
        h = self.windowHandle()
        if h:
            h.startSystemMove()

    def mousePressEvent(self, e):
        # kenar boşlukları, etiketler, boş satırlar: doğrudan sürükle
        if e.button() == Qt.LeftButton:
            self._start_move()
            e.accept()
        else:
            super().mousePressEvent(e)

    def _blank_area(self, pos) -> bool:
        """Tıklanan nokta metnin bittiği yerin altında mı (boş alan)?"""
        doc_h = self.editor.document().documentLayout().documentSize().height()
        return pos.y() > doc_h - self.editor.verticalScrollBar().value()

    def eventFilter(self, obj, ev):
        t = ev.type()
        in_title = obj is self.title_edit
        if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
            # Tıklama normal işlenir (odak/imleç); sürüklenirse pencere taşınır
            allowed = in_title or bool(ev.modifiers() & Qt.AltModifier) or self._blank_area(ev.position())
            self._press = (ev.globalPosition(), allowed)
        elif t == QEvent.MouseMove and self._press and (ev.buttons() & Qt.LeftButton):
            start, allowed = self._press
            if allowed and (ev.globalPosition() - start).manhattanLength() > QApplication.startDragDistance():
                self._press = None
                self._start_move()
                return True
        elif t == QEvent.MouseButtonRelease:
            self._press = None
        return super().eventFilter(obj, ev)

    # ---------- katman (z-sırası) ----------
    def _apply_top(self):
        want = self._popped or self._desktop_top
        if want != self._top_applied and self.isVisible():
            self._top_applied = want
            desktop.set_topmost(self, want)

    def set_desktop_top(self, on: bool):
        """Masaüstü gösterilirken (hiçbir uygulama penceresi yokken) notlar masaüstünün üstünde
        kalsın; bir uygulama açılınca normal sıraya dönüp onun altında kalsınlar."""
        if on != self._desktop_top:
            self._desktop_top = on
            self._apply_top()

    # ---------- davranış ----------
    def pop_up(self):
        """Hatırlatma için: kullanıcı fark edene kadar geçici olarak her şeyin üstüne çıkar."""
        self._popped = True
        self.show()
        self._apply_top()
        self.raise_()

    def cycle_color(self):
        n = self.note
        if n:
            self.store.set_color(n.id, theme.next_color(n.color))

    def edit_reminder(self):
        n = self.note
        if not n:
            return
        dlg = ReminderDialog(self, n.remind_at)
        if dlg.exec() == QDialog.Accepted:
            self.store.set_reminder(self.note_id, dlg.result_ts)

    def _update_reminder_ui(self, initial: bool = False):
        n = self.note
        if not n:
            return
        on = n.remind_at > 0
        due = on and n.remind_at <= time.time()
        self.btn_bell.active = on
        self.btn_bell.setToolTip(tr("Hatırlatma: {}", fmt_time(n.remind_at)) if on else tr("Hatırlatma ekle"))
        self.btn_bell.update()
        if on:
            self.alert_lbl.setText(tr("Zamanı geldi") if due else tr("Hatırlatma: {}", fmt_time(n.remind_at)))
        self.btn_snooze.setVisible(due)
        self.btn_dismiss.setVisible(due)
        if on != self._alert_on:
            self._alert_on = on
            self.alert.setVisible(on)
            if not initial:
                self._adjust_height((ROW_H + 2) * (1 if on else -1))
        if self._popped and not due:  # uyarı kapatıldı/ertelendi: normal sıraya dön
            self._popped = False
            self._apply_top()

    def delete_note(self):
        self._closing = True
        self._save_timer.stop()
        self._title_timer.stop()
        self.store.delete(self.note_id)
        self.close()

    def _on_store_changed(self):
        n = self.note
        if n is None or n.deleted:
            if not self._closing:
                self._closing = True
                self.close()
            return
        self.btn_color.next_color = theme.next_color(n.color)
        self.btn_color.update()
        self._update_reminder_ui()
        # Başka bilgisayardan gelen değişiklikleri, ben yazmıyorken uygula
        if ((n.text, n.html) != self._seen and not self.editor.hasFocus()
                and not self._save_timer.isActive() and not self._dirty):
            self._load_content(n)
        if (n.title != self.title_edit.text() and not self.title_edit.hasFocus()
                and not self._title_timer.isActive()):
            self.title_edit.setText(n.title)
        if self._last_color != n.color:
            self._last_color = n.color
            self._apply_glass()
        self.update()

    def closeEvent(self, e):
        if not self._closing:
            self._save_timer.stop()
            self._title_timer.stop()
            self._flush()
            self._flush_title()
            if not self.editor.toPlainText().strip() and not self.title_edit.text().strip():
                self.store.delete(self.note_id)  # boş not birikmesin
        self.closed.emit(self.note_id)
        super().closeEvent(e)


# ======================================================================
#  Kenar şeridi
# ======================================================================
class DeckWindow(QWidget):
    """Ekran kenarındaki sekmeler. Fare hangi sekmenin üzerine gelirse yalnızca o sekme açılır;
    iğnelenmişse (pinned) hepsi açık kalır."""

    open_note = Signal(str)
    new_note = Signal()
    pin_toggled = Signal(bool)

    def __init__(self, store, edge: str = "right", pinned: bool = False):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.store, self.edge, self.pinned = store, edge, pinned
        self._entries: list = []
        self._slide: dict[str, float] = {}
        self._pos: dict[str, float] = {}   # sekmenin (animasyonlu) sıra konumu
        self._press = None                 # (anahtar, basılan nokta, sekme içi y payı)
        self._drag = None                  # sürükleme sürerken: {"key", "dy", "y"}
        self._hover_key: str | None = None
        self._hover = -1
        self._scroll = 0
        self._content_h = 0

        self._tick = QTimer(self)
        self._tick.setInterval(16)
        self._tick.timeout.connect(self._step)
        self._leave_timer = QTimer(self)
        self._leave_timer.setSingleShot(True)
        self._leave_timer.setInterval(350)
        self._leave_timer.timeout.connect(self._on_leave_timeout)

        store.changed.connect(self._refresh)
        hints = QGuiApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(lambda *_: self.update())
        self._refresh()
        for k in list(self._slide):  # açılışta iğneliyse animasyonsuz açık başla
            self._slide[k] = self._target(k)
        self._update_mask()

    # ---------- anahtarlar / hedefler ----------
    @staticmethod
    def _key_of(entry) -> str:
        return "new" if entry is None else entry.id

    def _key(self, i: int) -> str:
        return self._key_of(self._entries[i])

    def _target(self, key: str) -> float:
        return 1.0 if (self.pinned or key == self._hover_key) else 0.0

    def set_pinned(self, on: bool):
        self.pinned = on
        self._kick()
        self.update()

    def _kick(self):
        if not self._tick.isActive():
            self._tick.start()

    def _step(self):
        moving = False
        for i, e in enumerate(self._entries):
            key = self._key_of(e)
            cur, tgt = self._pos.get(key, float(i)), float(self._slot(i))
            d = tgt - cur
            if abs(d) < 0.01:
                cur = tgt
            else:
                cur += d * 0.25
                moving = True
            self._pos[key] = cur
        for key in list(self._slide):
            cur, tgt = self._slide[key], self._target(key)
            d = tgt - cur
            if abs(d) < 0.01:
                cur = tgt
            else:
                cur += d * SLIDE_EASE
                moving = True
            self._slide[key] = cur
        self._update_mask()
        self.update()
        if not moving:
            self._tick.stop()

    # ---------- geometri ----------
    def _avail(self) -> QRect:
        return QGuiApplication.primaryScreen().availableGeometry()

    def _rect(self) -> QRect:
        a, h = self._avail(), self.height()
        x = a.right() + 1 - DECK_W if self.edge == "right" else a.left()
        return QRect(x, a.top() + (a.height() - h) // 2, DECK_W, h)

    def strip_rect(self) -> QRect:
        """Kapalıyken ekranda görünen şeridin dikdörtgeni (mantıksal piksel)."""
        r = self._rect()
        if self.edge == "right":
            return QRect(r.right() + 1 - VISIBLE_W, r.y(), VISIBLE_W, r.height())
        return QRect(r.x(), r.y(), VISIBLE_W, r.height())

    def collapse_now(self):
        self._hover_key = None
        for k in self._slide:
            self._slide[k] = self._target(k)
        self._update_mask()
        self.update()

    def _refresh(self):
        self._entries = [None] + self.store.active_notes()
        keys = {self._key_of(e) for e in self._entries}
        for i, e in enumerate(self._entries):
            k = self._key_of(e)
            self._slide.setdefault(k, 0.0)
            self._pos.setdefault(k, float(i))
        for d in (self._slide, self._pos):
            for k in list(d):
                if k not in keys:
                    del d[k]
        if self._drag and self._drag["key"] not in keys:  # sürüklenen not başka yerden silindi
            self._drag = self._press = None
        self._kick()  # sıra değiştiyse sekmeler yeni yerlerine kaysın
        self._content_h = 2 * GAP_TOP + (len(self._entries) - 1) * PITCH + TAB_H
        h = min(self._content_h, int(self._avail().height() * 0.9))
        self.setFixedHeight(h)
        self._scroll = max(0, min(self._scroll, self._content_h - h))
        self.setGeometry(self._rect())
        self._update_mask()
        self.update()

    # ---------- sürükleyerek sıralama ----------
    def _drag_src(self) -> int:
        key = self._drag["key"]
        for i, e in enumerate(self._entries):
            if self._key_of(e) == key:
                return i
        return -1

    def _drag_target(self) -> int:
        """Sürüklenen sekmenin bırakılırsa gideceği sıra (1 = en üst not; 0 'Yeni not')."""
        n = len(self._entries)
        t = round((self._drag["y"] + self._scroll - GAP_TOP) / PITCH)
        return max(1, min(n - 1, t))

    def _slot(self, i: int) -> int:
        """Sürükleme sırasında diğer sekmeler boşluk açmak için kayar."""
        if not self._drag:
            return i
        s, t = self._drag_src(), self._drag_target()
        if s < 0 or i == s:
            return i
        if s < i <= t:
            return i - 1
        if t <= i < s:
            return i + 1
        return i

    def _tab_rect(self, i: int) -> QRectF:
        key = self._key(i)
        s = self._slide.get(key, 0.0)
        off = (1.0 - s) * (DECK_W - VISIBLE_W)
        if self._drag and key == self._drag["key"]:
            y = self._drag["y"]
        else:
            y = GAP_TOP + self._pos.get(key, float(i)) * PITCH - self._scroll
        w = DECK_W + BLEED
        if self.edge == "right":
            return QRectF(off, y, w, TAB_H)
        return QRectF(-BLEED - off, y, w, TAB_H)

    def _update_mask(self):
        """Pencerenin yalnızca sekmelerin göründüğü kısımları fareyi alır; geri kalanı tıklamaya açık."""
        region = QRegion()
        for i in range(len(self._entries)):
            r = self._tab_rect(i)
            top = int(max(0, r.top() - 6))  # gölge payı
            bottom = int(min(self.height(), r.bottom() + 6))
            if bottom <= top:
                continue
            if self.edge == "right":
                x0 = int(max(0, r.left() - 6))
                region += QRegion(QRect(x0, top, DECK_W - x0, bottom - top))
            else:
                x1 = int(min(DECK_W, r.right() + 6))
                region += QRegion(QRect(0, top, max(0, x1), bottom - top))
        if region.isEmpty():
            region = QRegion(QRect(0, 0, 1, 1))
        self.setMask(region)

    # ---------- etkileşim ----------
    def _content_span(self, r: QRectF) -> tuple[float, float]:
        if self.edge == "right":
            return r.left() + VISIBLE_W + 6, r.left() + DECK_W - 12
        return r.right() - DECK_W + 12, r.right() - VISIBLE_W - 6

    def _pin_rect(self, r: QRectF) -> QRectF:
        x0, x1 = self._content_span(r)
        return QRectF(x1 - 28, r.top() + (TAB_H - 28) / 2, 28, 28)

    def _paint_order(self) -> list[int]:
        """Çizim sırası: alttaki sekmeler üsttekilerin üstüne biner; açılan (ve sürüklenen) sekme en üstte."""
        dragged = self._drag["key"] if self._drag else None

        def key(i):
            k = self._key(i)
            s = self._slide.get(k, 0.0)
            return (k == dragged, s > 0.05, s if s > 0.05 else 0.0, self._slot(i))
        return sorted(range(len(self._entries)), key=key)

    def _index_at(self, pos: QPointF) -> int:
        for i in reversed(self._paint_order()):  # görünürde en üstteki önce
            if self._tab_rect(i).contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self._press and (e.buttons() & Qt.LeftButton):
            key, start, dy = self._press
            if not self._drag and (pos - start).manhattanLength() > QApplication.startDragDistance():
                self._drag = {"key": key, "dy": dy, "y": pos.y() - dy}
                self.setCursor(Qt.ClosedHandCursor)
                self.setToolTip("")
            if self._drag:
                self._drag_to(pos)
                return
        i = self._index_at(pos)
        if i >= 0:
            self._leave_timer.stop()
            key = self._key(i)
            if key != self._hover_key:
                self._hover_key = key
                self._kick()
        if i != self._hover:
            self._hover = i
            self.update()
        on_pin = i == 0 and self._pin_rect(self._tab_rect(0)).contains(pos)
        self.setCursor(Qt.PointingHandCursor if i >= 0 else Qt.ArrowCursor)
        self.setToolTip(tr("İğneyi kaldır" if self.pinned else "Notları sürekli açık tut") if on_pin else "")

    def leaveEvent(self, e):
        self._hover = -1
        self.update()
        self._leave_timer.start()

    def _drag_to(self, pos: QPointF):
        # kenara yaklaşınca liste kayar (sekmeler ekrana sığmıyorsa)
        max_scroll = max(0, self._content_h - self.height())
        if pos.y() < 24:
            self._scroll = max(0, self._scroll - 10)
        elif pos.y() > self.height() - 24:
            self._scroll = min(max_scroll, self._scroll + 10)
        self._drag["y"] = max(0.0, min(float(self.height() - TAB_H), pos.y() - self._drag["dy"]))
        self._kick()
        self._update_mask()
        self.update()

    def _finish_drag(self):
        d = self._drag
        src, tgt = self._drag_src(), self._drag_target()
        self._pos[d["key"]] = (d["y"] + self._scroll - GAP_TOP) / PITCH  # bırakıldığı yerden yerine kaysın
        self._drag = None
        self.setCursor(Qt.PointingHandCursor)
        if src > 0 and src != tgt:
            ids = [e.id for e in self._entries[1:]]
            nid = ids.pop(src - 1)
            ids.insert(tgt - 1, nid)
            self.store.reorder(ids)
        self._kick()
        self.update()

    def _on_leave_timeout(self):
        if self._drag:
            return
        self._hover_key = None
        self._kick()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        pos = e.position()
        i = self._index_at(pos)
        if i == 0:
            r = self._tab_rect(0)
            if self._pin_rect(r).contains(pos) and self._slide.get("new", 0.0) > 0.5:
                self.pinned = not self.pinned
                self.pin_toggled.emit(self.pinned)
                self._kick()
                self.update()
            else:
                self.new_note.emit()
        elif i > 0:  # açma bırakınca olur; basılı tutup sürüklersen sıralama yapılır
            self._press = (self._key(i), pos, pos.y() - self._tab_rect(i).top())

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        press, self._press = self._press, None
        if self._drag:
            self._finish_drag()
            if not self.rect().contains(e.position().toPoint()):
                self._leave_timer.start()
        elif press:
            self.open_note.emit(press[0])

    def wheelEvent(self, e):
        max_scroll = max(0, self._content_h - self.height())
        self._scroll = int(max(0, min(max_scroll, self._scroll - e.angleDelta().y() / 2)))
        self._update_mask()
        self.update()

    # ---------- çizim ----------
    def _draw_pin(self, p: QPainter, box: QRectF):
        p.save()
        c = theme.text_color()
        if self.pinned:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c.red(), c.green(), c.blue(), 40))
            p.drawEllipse(box)
        pen = QPen(c, 1.5)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(c if self.pinned else Qt.NoBrush)
        p.save()
        p.translate(box.center())
        p.rotate(35)
        p.drawRoundedRect(QRectF(-2.5, -8, 5, 7), 1.5, 1.5)
        p.drawLine(QPointF(-5, -1), QPointF(5, -1))
        p.drawLine(QPointF(0, -1), QPointF(0, 7))
        p.restore()
        p.restore()

    @staticmethod
    def _draw_shadow(p: QPainter, r: QRectF, right_dock: bool):
        """Yumuşak, katmanlı gölge: sekmeler birbirinin üstüne dizilmiş gibi görünsün."""
        p.setPen(Qt.NoPen)
        for k in range(1, 6):
            q = r.adjusted(-k if right_dock else 0, -k * 1.2, 0 if right_dock else k, k * 0.9)
            path = QPainterPath()
            path.addRoundedRect(q, 14 + k, 14 + k)
            p.setBrush(QColor(0, 0, 0, 13))
            p.drawPath(path)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        right_dock = self.edge == "right"
        fm_title = QFontMetrics(ui_font(10.5, True))
        fm_prev = QFontMetrics(ui_font(9))
        fm_spine = QFontMetrics(ui_font(8.5, True))
        for i in self._paint_order():
            entry = self._entries[i]
            r = self._tab_rect(i)
            if r.bottom() < 0 or r.top() > self.height():
                continue
            name = "gray" if entry is None else entry.color
            self._draw_shadow(p, r, right_dock)
            path = QPainterPath()
            path.addRoundedRect(r, 14, 14)
            base = theme.tint(name, 238 if i == self._hover else 228)
            grad = QLinearGradient(r.topLeft(), r.bottomLeft())
            grad.setColorAt(0.0, base.lighter(110))
            grad.setColorAt(1.0, base)
            p.fillPath(path, grad)
            edge = QColor(255, 255, 255, 70) if theme.is_dark() else QColor(255, 255, 255, 160)
            p.setPen(QPen(edge, 1))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

            # renk şeridi (ekrana bakan kenarda)
            p.save()
            p.setClipPath(path)
            bx = r.left() if right_dock else r.right() - BAND_W
            p.fillRect(QRectF(bx, r.top(), BAND_W, r.height()), theme.accent(name))
            p.restore()

            # dikey başlık (aşağıdan yukarıya) — kapalıyken görünen şeritte
            label = "+" if entry is None else (entry.title or entry.heading)
            if label:
                sx = (r.left() + BAND_W + (VISIBLE_W - BAND_W) / 2 if right_dock
                      else r.right() - BAND_W - (VISIBLE_W - BAND_W) / 2)
                avail = TAB_H - 18
                p.save()
                p.translate(sx, r.top() + TAB_H / 2)
                p.rotate(-90)
                p.setFont(ui_font(8.5, True))
                p.setPen(theme.text_color())
                p.drawText(QRectF(-avail / 2, -9, avail, 18), Qt.AlignCenter,
                           fm_spine.elidedText(label, Qt.ElideRight, int(avail)))
                p.restore()

            # içerik (açılınca görünen kısım)
            x0, x1 = self._content_span(r)
            tw = x1 - x0
            if entry is None:
                p.setPen(theme.text_color())
                p.setFont(ui_font(10.5, True))
                p.drawText(QRectF(x0, r.top(), tw - 32, r.height()), Qt.AlignVCenter | Qt.AlignLeft,
                           tr("Yeni not"))
                self._draw_pin(p, self._pin_rect(r))
                continue
            lw = 0
            if entry.remind_at > 0:
                txt = fmt_time(entry.remind_at)
                lw = fm_prev.horizontalAdvance(txt) + 8
                overdue = entry.remind_at <= time.time()
                p.setPen(QColor(205, 40, 40) if overdue else theme.muted_color())
                p.setFont(ui_font(9))
                p.drawText(QRectF(x0, r.top() + 10, tw, 19), Qt.AlignVCenter | Qt.AlignRight, txt)
            self._draw_body(p, entry, r, x0, tw, lw, fm_title, fm_prev)

    def _draw_body(self, p: QPainter, entry, r: QRectF, x0: float, tw: float, lw: float,
                   fm_title: QFontMetrics, fm_prev: QFontMetrics):
        """Başlık (ilk satır) kalın, devamı soluk; sığmayan satırlar alt satırlara kayar.
        Sekmenin görünen alanına sığmayan kısım '…' ile kesilir."""
        f_title, f_prev = ui_font(10.5, True), ui_font(9)
        heading = entry.heading or tr("Boş not")
        hcol = theme.text_color() if entry.heading else theme.muted_color()
        # satır: (metin, yazı tipi, ölçü, üst boşluk, yükseklik, renk, genişlik)
        rows = [(ln, f_title, fm_title, 0, 19, hcol, tw - (lw if k == 0 else 0))
                for k, ln in enumerate(wrap_text(heading, fm_title, int(tw), int(tw - lw)))]
        gap = 3  # başlıkla açıklama arasında küçük boşluk
        for line in entry.lines[1:]:
            for ln in wrap_text(line, fm_prev, int(tw)):
                rows.append((ln, f_prev, fm_prev, gap, 15, theme.muted_color(), tw))
                gap = 0
        bottom = r.top() + PITCH - 3  # alttaki sekmenin altına giren kısım görünmez
        y = r.top() + 10
        shown = []
        for row in rows:
            if y + row[3] + row[4] > bottom:
                break
            y += row[3]
            shown.append((y, row))
            y += row[4]
        cut = len(shown) < len(rows)
        for k, (y, (ln, font, fm, _gap, h, col, w)) in enumerate(shown):
            if cut and k == len(shown) - 1:  # devamı var: son görünen satırı '…' ile bitir
                ln = fm.elidedText(ln + " …", Qt.ElideRight, int(w))
            p.setPen(col)
            p.setFont(font)
            p.drawText(QRectF(x0, y, w, h), Qt.AlignVCenter | Qt.AlignLeft, ln)

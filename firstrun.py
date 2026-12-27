"""İlk açılış penceresi: dil ve notlar klasörü. Klasöre ulaşılamadığında da yeniden sorulur."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QVBoxLayout)

import i18n
from frozen import FROZEN
from i18n import tr


def suggested_dir() -> str:
    return str(Path.home() / "Documents" / "EdgeNotes")


def usable(folder: str) -> str:
    """Klasör oluşturulup yazılabiliyorsa "", yoksa hata metni."""
    try:
        d = Path(folder).expanduser()
        if not d.is_absolute():
            return folder
        d.mkdir(parents=True, exist_ok=True)
        probe = d / ".edgenotes_test"
        probe.write_text("", "utf-8")
        probe.unlink()
        return ""
    except OSError as e:
        return str(e)


class FirstRunDialog(QDialog):
    """accept() sonrasında: self.lang, self.folder, self.shortcut"""

    def __init__(self, folder: str = "", problem: str = ""):
        super().__init__(None, Qt.Dialog | Qt.WindowCloseButtonHint | Qt.WindowTitleHint)
        self.setWindowTitle("EdgeNotes")
        self.setMinimumWidth(480)
        self.lang, self.folder, self._problem = i18n.language(), "", problem

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(12)
        top = QHBoxLayout()
        self.lbl_title = QLabel()
        f = self.lbl_title.font()
        f.setPointSizeF(f.pointSizeF() * 1.5)
        f.setBold(True)
        self.lbl_title.setFont(f)
        self.cmb_lang = QComboBox()
        for code, name in i18n.LANGUAGES.items():
            self.cmb_lang.addItem(name, code)
        self.cmb_lang.setCurrentIndex(self.cmb_lang.findData(self.lang))
        top.addWidget(self.lbl_title, 1)
        top.addWidget(self.cmb_lang)
        root.addLayout(top)

        self.lbl_problem = QLabel()
        self.lbl_problem.setWordWrap(True)
        self.lbl_problem.setStyleSheet("color:#c0392b;")
        self.lbl_problem.setVisible(bool(problem))
        root.addWidget(self.lbl_problem)

        self.lbl_dir = QLabel()
        root.addWidget(self.lbl_dir)
        row = QHBoxLayout()
        self.ed_dir = QLineEdit(folder or suggested_dir())
        self.btn_choose = QPushButton()
        row.addWidget(self.ed_dir, 1)
        row.addWidget(self.btn_choose)
        root.addLayout(row)
        self.lbl_tip = QLabel()
        self.lbl_tip.setWordWrap(True)
        root.addWidget(self.lbl_tip)
        self.cb_shortcut = QCheckBox()
        self.cb_shortcut.setChecked(True)
        self.cb_shortcut.setVisible(sys.platform == "win32" and not FROZEN and not problem)
        root.addWidget(self.cb_shortcut)
        self.lbl_later = QLabel()
        self.lbl_later.setStyleSheet("color:gray;")
        root.addWidget(self.lbl_later)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.btn_start = QPushButton()
        self.btn_start.setDefault(True)
        self.btn_choose.setAutoDefault(False)
        bottom.addWidget(self.btn_start)
        root.addLayout(bottom)

        self.cmb_lang.currentIndexChanged.connect(self._language)
        self.btn_choose.clicked.connect(self._choose)
        self.btn_start.clicked.connect(self._start)
        self._texts()

    def _texts(self):
        self.lbl_title.setText(tr("EdgeNotes'a hoş geldin"))
        self.lbl_problem.setText(tr("Notlar klasörüne ulaşılamıyor:\n{}", self._problem))
        self.lbl_dir.setText(tr("Notların nereye kaydedilsin?"))
        self.btn_choose.setText(tr("Seç…"))
        self.lbl_tip.setText(tr(
            "İpucu: Synology Drive, OneDrive veya Google Drive gibi bir bulut klasörü seçersen ve diğer "
            "bilgisayarlarında da aynı klasörü gösterirsen notların bilgisayarların arasında senkronize olur."))
        self.cb_shortcut.setText(tr("Masaüstüne kısayol oluştur"))
        self.lbl_later.setText(tr("Bunları daha sonra Ayarlar'dan değiştirebilirsin."))
        self.btn_start.setText(tr("Başla"))

    def _language(self, _i: int):
        self.lang = self.cmb_lang.currentData()
        i18n.set_language(self.lang)
        self._texts()

    def _choose(self):
        path = QFileDialog.getExistingDirectory(self, tr("Notlar klasörünü seç"), self.ed_dir.text())
        if path:
            self.ed_dir.setText(str(Path(path)))

    def _start(self):
        folder = self.ed_dir.text().strip()
        err = usable(folder) if folder else tr("Notların nereye kaydedilsin?")
        if err:
            QMessageBox.warning(self, "EdgeNotes", tr("Bu klasör kullanılamıyor:\n{}", err))
            return
        self.folder = Path(folder).expanduser().as_posix()
        self.shortcut = self.cb_shortcut.isVisible() and self.cb_shortcut.isChecked()
        self.accept()

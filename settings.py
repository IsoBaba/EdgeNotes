"""Ayarlar penceresi (tepsi menüsü → Ayarlar…).

Pencere yalnızca arayüzdür; değişiklikleri uygulayan işlevler main.py'den `ctl` nesnesiyle gelir:
    ctl.cfg                          -> geçerli ayar sözlüğü
    ctl.set_option(key, value)       -> glass / hide_when_covered / pinned / edge / purge_days / auto_update
    ctl.set_hotkey(spec) -> str      -> hata metni ("" = başarılı)
    ctl.set_notes_dir(path, copy) -> str
    ctl.notes_dir() -> str
    ctl.hotkey_error() -> str
    ctl.set_language(code)           -> pencere yeni dilde yeniden açılır
    ctl.updater, ctl.restart()       -> updater.Updater ve yeniden başlatma
    ctl.open_notes_dir(), ctl.open_log()
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QGroupBox,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox,
                               QVBoxLayout)

import autostart
import hotkey
import i18n
from i18n import tr
from version import __version__


class SettingsDialog(QDialog):
    def __init__(self, ctl, icon=None):
        super().__init__(None, Qt.Dialog | Qt.WindowCloseButtonHint | Qt.WindowTitleHint)
        self.ctl = ctl
        self.setWindowTitle(tr("EdgeNotes – Ayarlar"))
        if icon is not None:
            self.setWindowIcon(icon)
        self.setMinimumWidth(460)
        root = QVBoxLayout(self)
        root.setSpacing(12)

        # ---- Genel ----
        g = QGroupBox(tr("Genel"))
        gl = QVBoxLayout(g)
        self.cb_autostart = QCheckBox(tr("Windows ile başlat"))
        self.cb_glass = QCheckBox(tr("Cam efekti (buzlu cam görünümü)"))
        self.cb_cover = QCheckBox(tr("Bir pencere kenarı kaplayınca kenar şeridini gizle"))
        self.cb_pinned = QCheckBox(tr("Kenardaki notlar sürekli açık (iğneli)"))
        for cb in (self.cb_autostart, self.cb_glass, self.cb_cover, self.cb_pinned):
            gl.addWidget(cb)
        form = QFormLayout()
        self.cmb_lang = QComboBox()
        for code, name in i18n.LANGUAGES.items():
            self.cmb_lang.addItem(name, code)
        form.addRow(tr("Dil:"), self.cmb_lang)
        self.cmb_edge = QComboBox()
        self.cmb_edge.addItem(tr("Sağ"), "right")
        self.cmb_edge.addItem(tr("Sol"), "left")
        form.addRow(tr("Ekran kenarı:"), self.cmb_edge)
        hk_row = QHBoxLayout()
        self.ed_hotkey = QLineEdit()
        self.ed_hotkey.setPlaceholderText(tr("örn. ctrl+alt+n  (boş = kapalı)"))
        self.btn_hotkey = QPushButton(tr("Uygula"))
        hk_row.addWidget(self.ed_hotkey, 1)
        hk_row.addWidget(self.btn_hotkey)
        form.addRow(tr("Yeni not kısayolu:"), hk_row)
        self.lbl_hotkey = QLabel()
        self.lbl_hotkey.setWordWrap(True)
        form.addRow("", self.lbl_hotkey)
        gl.addLayout(form)
        root.addWidget(g)

        # ---- Notlar ----
        n = QGroupBox(tr("Notlar"))
        nl = QVBoxLayout(n)
        nl.addWidget(QLabel(tr("Notlar klasörü (Notların kaydedileceği, sizin seçtiğiniz bir klasör):")))
        dir_row = QHBoxLayout()
        self.ed_dir = QLineEdit()
        self.ed_dir.setReadOnly(True)
        btn_change = QPushButton(tr("Değiştir…"))
        btn_open = QPushButton(tr("Aç"))
        dir_row.addWidget(self.ed_dir, 1)
        dir_row.addWidget(btn_change)
        dir_row.addWidget(btn_open)
        nl.addLayout(dir_row)
        purge_row = QHBoxLayout()
        purge_row.addWidget(QLabel(tr("Silinen notları klasörden kalıcı olarak kaldır:")))
        self.sp_purge = QSpinBox()
        self.sp_purge.setRange(0, 365)
        self.sp_purge.setSuffix(tr(" gün sonra"))
        self.sp_purge.setSpecialValueText(tr("hiçbir zaman"))
        purge_row.addWidget(self.sp_purge)
        purge_row.addStretch(1)
        nl.addLayout(purge_row)
        root.addWidget(n)

        # ---- Güncelleme ----
        u = QGroupBox(tr("Güncelleme"))
        ul = QVBoxLayout(u)
        up_row = QHBoxLayout()
        self.cb_update = QCheckBox(tr("Güncellemeleri otomatik al"))
        self.btn_check = QPushButton(tr("Şimdi denetle"))
        self.btn_restart = QPushButton(tr("Yeniden başlat ve güncelle"))
        up_row.addWidget(self.cb_update)
        up_row.addStretch(1)
        up_row.addWidget(self.btn_check)
        up_row.addWidget(self.btn_restart)
        ul.addLayout(up_row)
        self.lbl_update = QLabel()
        self.lbl_update.setWordWrap(True)
        self.lbl_update.setStyleSheet("color:gray;")
        ul.addWidget(self.lbl_update)
        root.addWidget(u)

        # ---- Sorun giderme ----
        t = QGroupBox(tr("Sorun giderme"))
        tl = QHBoxLayout(t)
        tl.addWidget(QLabel(tr("Başlatma, algılama ve hata kayıtları:")))
        tl.addStretch(1)
        btn_log = QPushButton(tr("Günlük dosyasını aç"))
        tl.addWidget(btn_log)
        root.addWidget(t)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        btn_close = QPushButton(tr("Kapat"))
        btn_close.setDefault(True)
        bottom.addWidget(btn_close)
        root.addLayout(bottom)

        self.load()

        # değişiklikler anında uygulanır
        self.cmb_lang.currentIndexChanged.connect(
            lambda _i: ctl.set_language(self.cmb_lang.currentData()))
        self.cb_update.toggled.connect(lambda on: ctl.set_option("auto_update", on))
        self.btn_check.clicked.connect(ctl.updater.check)
        self.btn_restart.clicked.connect(ctl.restart)
        ctl.updater.changed.connect(self.load_update)
        self.cb_autostart.toggled.connect(self._autostart)
        self.cb_glass.toggled.connect(lambda on: ctl.set_option("glass", on))
        self.cb_cover.toggled.connect(lambda on: ctl.set_option("hide_when_covered", on))
        self.cb_pinned.toggled.connect(lambda on: ctl.set_option("pinned", on))
        self.cmb_edge.currentIndexChanged.connect(
            lambda _i: ctl.set_option("edge", self.cmb_edge.currentData()))
        self.sp_purge.valueChanged.connect(lambda v: ctl.set_option("purge_days", v))
        self.btn_hotkey.clicked.connect(self._hotkey)
        self.ed_hotkey.returnPressed.connect(self._hotkey)
        btn_change.clicked.connect(self._change_dir)
        btn_open.clicked.connect(ctl.open_notes_dir)
        btn_log.clicked.connect(ctl.open_log)
        btn_close.clicked.connect(self.close)

    def load(self):
        """Pencere her açılışta güncel değerleri gösterir (iğne kenardan da değişebilir)."""
        cfg = self.ctl.cfg
        widgets = (self.cb_autostart, self.cb_glass, self.cb_cover, self.cb_pinned,
                   self.cmb_edge, self.sp_purge, self.cmb_lang, self.cb_update)
        for w in widgets:
            w.blockSignals(True)
        self.cb_autostart.setChecked(autostart.is_enabled())
        self.cb_glass.setChecked(bool(cfg.get("glass", True)))
        self.cb_cover.setChecked(bool(cfg.get("hide_when_covered", True)))
        self.cb_pinned.setChecked(bool(cfg.get("pinned", False)))
        self.cmb_edge.setCurrentIndex(0 if cfg.get("edge", "right") == "right" else 1)
        self.sp_purge.setValue(int(cfg.get("purge_days", 30)))
        self.cmb_lang.setCurrentIndex(self.cmb_lang.findData(i18n.language()))
        self.cb_update.setChecked(bool(cfg.get("auto_update", True)))
        for w in widgets:
            w.blockSignals(False)
        self.load_update()
        self.ed_hotkey.setText(cfg.get("hotkey", ""))
        self.ed_dir.setText(self.ctl.notes_dir())
        self.ed_dir.setCursorPosition(0)
        self._hotkey_status(self.ctl.hotkey_error())

    def load_update(self):
        up = self.ctl.updater
        self.lbl_update.setText(f"{tr('Sürüm {}', __version__)}  ·  {up.status}")
        self.btn_check.setVisible(not up.is_ready)
        self.btn_restart.setVisible(up.is_ready)

    def _autostart(self, on: bool):
        if not autostart.set_enabled(on):
            self.cb_autostart.blockSignals(True)
            self.cb_autostart.setChecked(autostart.is_enabled())
            self.cb_autostart.blockSignals(False)
            QMessageBox.warning(self, tr("Ayarlar"), tr("Otomatik başlatma ayarı değiştirilemedi."))

    def _hotkey_status(self, err: str):
        spec = self.ctl.cfg.get("hotkey", "")
        if err:
            self.lbl_hotkey.setText(tr("⚠ Kısayol çalışmıyor: {}", err))
            self.lbl_hotkey.setStyleSheet("color:#c0392b;")
        elif spec:
            self.lbl_hotkey.setText(tr("Etkin: {} her yerden yeni not açar.", spec))
            self.lbl_hotkey.setStyleSheet("color:gray;")
        else:
            self.lbl_hotkey.setText(tr("Kısayol kapalı."))
            self.lbl_hotkey.setStyleSheet("color:gray;")

    def _hotkey(self):
        spec = self.ed_hotkey.text().strip().lower().replace(" ", "")
        if spec and hotkey.parse(spec) is None:
            self._hotkey_status(tr("'{}' geçerli değil. Örnek: ctrl+alt+n, ctrl+shift+f9 "
                                   "(en az bir ctrl/alt/shift/win ve bir tuş)", spec))
            return
        self.ed_hotkey.setText(spec)
        self._hotkey_status(self.ctl.set_hotkey(spec))

    def _change_dir(self):
        cur = self.ctl.notes_dir()
        path = QFileDialog.getExistingDirectory(self, tr("Notlar klasörünü seç"), cur)
        if not path:
            return
        from pathlib import Path
        if Path(path).resolve() == Path(cur).resolve():
            return
        box = QMessageBox(self)
        box.setWindowTitle(tr("Notlar klasörü"))
        box.setIcon(QMessageBox.Question)
        box.setText(tr("Notlar artık şu klasörde tutulacak:\n{}", path))
        box.setInformativeText(tr("Mevcut notlar yeni klasöre kopyalansın mı?\n"
                                  "(Eski klasördeki dosyalar silinmez.)"))
        b_copy = box.addButton(tr("Kopyala"), QMessageBox.AcceptRole)
        b_skip = box.addButton(tr("Kopyalama"), QMessageBox.DestructiveRole)
        box.addButton(tr("İptal"), QMessageBox.RejectRole)
        box.setDefaultButton(b_copy)
        box.exec()
        clicked = box.clickedButton()
        if clicked not in (b_copy, b_skip):
            return
        err = self.ctl.set_notes_dir(path, clicked is b_copy)
        if err:
            QMessageBox.warning(self, tr("Notlar klasörü"), tr("Klasör değiştirilemedi:\n{}", err))
        self.ed_dir.setText(self.ctl.notes_dir())
        self.ed_dir.setCursorPosition(0)

    def show_settings(self):
        self.load()
        self.show()
        self.raise_()
        self.activateWindow()

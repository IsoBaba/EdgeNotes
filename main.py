"""EdgeNotes - ekran kenarında duran, Synology Drive ile senkronize edilebilen notlar."""
import os
import sys
import time
import traceback
from pathlib import Path

from types import SimpleNamespace

from PySide6.QtCore import QLockFile, QPoint, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QMessageBox, QSystemTrayIcon

import autostart
import config
import desktop
import firstrun
import frozen
import fullscreen
import hotkey
import i18n
import identity
import shortcut
import updater
from i18n import tr
from settings import SettingsDialog
from store import NoteStore
from widgets import DeckWindow, NoteWindow


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def wait_for_notes_drive(folder: str, timeout: int = 90) -> None:
    """Otomatik başlatmada sürücü (ör. D:) henüz hazır olmayabilir; hazır olana kadar bekle."""
    root = Path(folder).expanduser().anchor
    if not root or Path(root).exists():
        return
    log(f"{root} sürücüsü hazır değil, bekleniyor...")
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(2)
        if Path(root).exists():
            log(f"{root} hazır")
            return
    log(f"{root} sürücüsü {timeout} sn içinde hazır olmadı; devam ediliyor.")


def make_icon() -> QIcon:
    return QIcon(str(Path(__file__).resolve().parent / "edgenotes.ico"))


def setup_logging() -> None:
    """Konsolsuz çalışırken (otomatik başlatma) çıktıyı bir log dosyasına yönlendir."""
    out = sys.stdout
    if out is None or not out.isatty():
        log = config.config_dir() / "edgenotes.log"
        try:
            if log.exists() and log.stat().st_size > 200_000:
                log.unlink()
            sys.stdout = sys.stderr = open(log, "a", encoding="utf-8", buffering=1)
        except OSError:
            pass


def start_again() -> None:
    """Programın yeni bir kopyasını başlat (kilit bırakıldıktan sonra çağrılmalı)."""
    main_py = Path(__file__).resolve()
    if frozen.FROZEN:
        frozen.spawn([str(frozen.EXE)], frozen.EXE.parent)
    else:
        frozen.spawn([sys.executable, str(main_py)], main_py.parent)


def selftest() -> int:
    """Güncelleme kurulmadan önce yeni sürümün açılabildiğini dener (ekranda bir şey göstermez)."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication(sys.argv)
    i18n.set_language("en")
    store = NoteStore(str(config.config_dir() / "notes"))
    n = store.new_note()
    store.set_text(n.id, "test")
    deck, win = DeckWindow(store), NoteWindow(store, n.id, False)
    up = updater.Updater(False)
    ctl = SimpleNamespace(cfg=config.load(), updater=up, restart=lambda: None, set_language=lambda c: None,
                          set_option=lambda k, v: None, hotkey_error=lambda: "", notes_dir=lambda: "",
                          open_notes_dir=lambda: None, open_log=lambda: None)
    for w in (deck, win, SettingsDialog(ctl), firstrun.FirstRunDialog()):
        w.show()
        app.processEvents()
        w.grab()
    return 0


def ask_folder(cfg: dict) -> bool:
    """Notlar klasörü seçilmemişse (ilk açılış) veya ulaşılamıyorsa sor. Vazgeçilirse False."""
    problem = ""
    if cfg["notes_dir"]:
        wait_for_notes_drive(cfg["notes_dir"])
        problem = firstrun.usable(cfg["notes_dir"])
        if not problem:
            return True
        log(f"UYARI: notlar klasörüne ulaşılamıyor: {problem}")
    dlg = firstrun.FirstRunDialog(cfg["notes_dir"], problem)
    if dlg.exec() != QDialog.Accepted:
        return False
    cfg["notes_dir"], cfg["language"] = dlg.folder, dlg.lang
    config.save(cfg)
    if dlg.shortcut:
        err = shortcut.create()
        if err:
            log(f"UYARI: kısayol oluşturulamadı: {err}")
            QMessageBox.warning(None, "EdgeNotes", tr("Kısayol oluşturulamadı:\n{}", err))
    return True


def main() -> int:
    setup_logging()
    log(f"başlatılıyor: pid={os.getpid()} python={sys.executable} argv={sys.argv}")
    identity.set_identity()
    app = QApplication(sys.argv)
    app.setApplicationName("EdgeNotes")
    app.setQuitOnLastWindowClosed(False)

    # tek kopya çalışsın (otomatik başlatma + elle başlatma çakışmasın)
    lock = QLockFile(str(config.config_dir() / "edgenotes.lock"))
    if not lock.tryLock(100):
        info = lock.getLockInfo()
        log(f"EdgeNotes zaten çalışıyor (kilit bilgisi: {info}); çıkılıyor.")
        return 0

    if updater.apply_pending():  # indirilmiş sürüm yerleştirildi: yeni dosyalarla baştan başla
        lock.unlock()
        if not frozen.FROZEN:  # kurulum programı bitince EdgeNotes'u kendisi açar
            start_again()
        return 0

    icon = make_icon()
    app.setWindowIcon(icon)

    cfg = config.load()
    i18n.set_language(cfg["language"])
    if not ask_folder(cfg):
        lock.unlock()
        return 0
    store = NoteStore(cfg["notes_dir"], int(cfg.get("purge_days", 30)))
    windows: dict[str, NoteWindow] = {}
    state = {"fs": False, "desktop": False, "restart": False}

    # yol değiştiyse kaydı tazele (denemelerde gerçek kayda dokunma)
    if autostart.is_enabled() and not os.environ.get("EDGENOTES_CONFIG_DIR"):
        autostart.set_enabled(True)

    def open_note(nid: str, popup: bool = False):
        w = windows.get(nid)
        if w is None:
            w = NoteWindow(store, nid, cfg["glass"])
            w.set_desktop_top(state["desktop"])
            windows[nid] = w
            w.closed.connect(lambda i: windows.pop(i, None))
            a = QGuiApplication.primaryScreen().availableGeometry()
            off = (len(windows) % 6) * 26
            w.move(a.center() - QPoint(w.width() // 2 - off, w.height() // 2 - off))
        if popup:
            w.pop_up()
        else:
            w.show()
            w.raise_()
        w.activateWindow()
        w.editor.setFocus()

    def save_all():
        for w in list(windows.values()):
            w.save_now()

    app.aboutToQuit.connect(save_all)
    quit_listener = frozen.QuitListener(app.quit)  # noqa: F841 (nesne yaşamalı)

    def new_note():
        open_note(store.new_note().id)

    # ---- genel kısayol (uygulama arkadayken de yeni not açar) ----
    hk_state = {"hk": None, "error": ""}

    def register_hotkey(spec: str) -> str:
        """Kısayolu (yeniden) kaydet; hata metni döner ("" = başarılı veya kapalı)."""
        if hk_state["hk"] is not None:
            hk_state["hk"].unregister()
            hk_state["hk"] = None
        hk_state["error"] = ""
        if spec:
            hk = hotkey.GlobalHotkey(spec, new_note)
            if hk.register():
                hk_state["hk"] = hk
                log(f"genel kısayol hazır: {spec}")
            else:
                hk_state["error"] = hk.error
                log(f"UYARI: genel kısayol ({spec}) kaydedilemedi: {hk.error}")
        return hk_state["error"]

    register_hotkey(cfg.get("hotkey", ""))
    app.aboutToQuit.connect(lambda: register_hotkey(""))

    deck = DeckWindow(store, cfg["edge"], cfg.get("pinned", False))
    deck.open_note.connect(open_note)
    deck.new_note.connect(new_note)

    def on_pin(on: bool):
        cfg["pinned"] = on
        config.save(cfg)
        if settings_dlg["w"] is not None and settings_dlg["w"].isVisible():
            settings_dlg["w"].load()

    deck.pin_toggled.connect(on_pin)
    deck.show()

    # ---- tepsi simgesi ----
    tray = QSystemTrayIcon(icon)
    tray.setToolTip("EdgeNotes")
    menu = QMenu()

    act_new = QAction(menu)
    act_new.triggered.connect(new_note)

    def bring_all():
        for w in windows.values():
            w.show()
            w.raise_()

    act_front = QAction(menu)
    act_front.triggered.connect(bring_all)

    # ---- ayarlar penceresi ----
    def open_log():
        p = config.config_dir() / "edgenotes.log"
        p.touch(exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def open_notes_dir():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(store.dir)))

    def set_option(key: str, value):
        cfg[key] = value
        config.save(cfg)
        if key == "glass":
            for w in windows.values():
                w.set_glass(value)
        elif key == "pinned":
            deck.set_pinned(value)
        elif key == "edge":
            deck.edge = value
            deck.collapse_now()
            deck._refresh()
        elif key == "purge_days":
            store.purge_days = int(value)
        elif key == "auto_update":
            up.set_enabled(value)
        log(f"ayar: {key} = {value}")

    def set_hotkey(spec: str) -> str:
        cfg["hotkey"] = spec
        config.save(cfg)
        return register_hotkey(spec)

    def set_notes_dir(path: str, copy_existing: bool) -> str:
        for w in list(windows.values()):  # açık notlar eski klasöre kaydedilip kapansın
            w.close()
        try:
            n = store.switch_dir(path, copy_existing)
        except OSError as e:
            log(f"UYARI: notlar klasörü değiştirilemedi: {e}")
            return str(e)
        cfg["notes_dir"] = Path(path).as_posix()
        config.save(cfg)
        log(f"Notlar klasörü değişti: {store.dir} ({n} not kopyalandı)")
        return ""

    # ---- güncelleme ve yeniden başlatma ----
    up = updater.Updater(bool(cfg.get("auto_update", True)), app)

    def restart():
        state["restart"] = True
        app.quit()

    act_update = QAction(menu)
    act_update.setVisible(False)
    act_update.triggered.connect(restart)

    def on_update_ready(_version: str):
        act_update.setVisible(True)
        tray.showMessage(tr("Güncelleme hazır"), up.status + "\n" + tr(
            "Tepsi menüsünden \"Yeniden başlat ve güncelle\"yi seç ya da bir sonraki açılışı bekle."),
            icon, 10000)

    up.ready.connect(on_update_ready)

    def set_language(code: str):
        cfg["language"] = code
        config.save(cfg)
        i18n.set_language(code)
        menu_texts()
        for w in windows.values():
            w.retranslate()
        deck.update()
        old, settings_dlg["w"] = settings_dlg["w"], None
        if old is not None:  # pencereyi aynı yerde yeni dilde aç
            pos = old.pos()
            old.hide()
            old.deleteLater()
            show_settings()
            settings_dlg["w"].move(pos)

    ctl = SimpleNamespace(
        updater=up, restart=restart, set_language=set_language,
        cfg=cfg, set_option=set_option, set_hotkey=set_hotkey, set_notes_dir=set_notes_dir,
        hotkey_error=lambda: hk_state["error"], notes_dir=lambda: str(store.dir),
        open_notes_dir=open_notes_dir, open_log=open_log)
    settings_dlg = {"w": None}

    def show_settings():
        if settings_dlg["w"] is None:
            settings_dlg["w"] = SettingsDialog(ctl, icon)
        settings_dlg["w"].show_settings()

    act_settings = QAction(menu)
    act_settings.triggered.connect(show_settings)
    act_folder = QAction(menu)
    act_folder.triggered.connect(open_notes_dir)
    act_quit = QAction(menu)
    act_quit.triggered.connect(app.quit)

    def menu_texts():
        for a, text in ((act_update, "Yeniden başlat ve güncelle"), (act_new, "Yeni not"),
                        (act_front, "Açık notları öne getir"), (act_settings, "Ayarlar…"),
                        (act_folder, "Notlar klasörünü aç"), (act_quit, "Çıkış")):
            a.setText(tr(text))

    menu_texts()
    menu.addAction(act_update)
    for a in (act_new, act_front):
        menu.addAction(a)
    menu.addSeparator()
    for a in (act_settings, act_folder):
        menu.addAction(a)
    menu.addSeparator()
    menu.addAction(act_quit)
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: bring_all() if reason == QSystemTrayIcon.Trigger else None)
    tray.show()

    # ---- görünürlük: tam ekran, kenarı kaplayan pencere, masaüstü gösterimi ----
    hidden_notes: set[str] = set()

    def check_visibility():
        fs = fullscreen.is_fullscreen_app()
        wins = [] if fs else desktop.app_windows()
        cover = None
        if not fs and cfg.get("hide_when_covered", True):
            r = deck.strip_rect()
            dpr = QGuiApplication.primaryScreen().devicePixelRatio()
            cover = desktop.first_over(wins, int(r.x() * dpr), int(r.y() * dpr),
                                       int(r.width() * dpr), int(r.height() * dpr))

        # Masaüstü gösteriliyorsa (ekranda hiçbir uygulama penceresi yok) notlar masaüstünün
        # üstünde kalsın; aksi halde normal sıraya dönüp tıklanan uygulamanın altında kalsınlar.
        desktop_shown = (not fs) and not wins
        if desktop_shown != state["desktop"]:
            log(f"masaüstü gösteriliyor: {desktop_shown}")
        state["desktop"] = desktop_shown
        for w in windows.values():
            if w.isMinimized():  # "Masaüstünü göster" notları küçültmüş olabilir
                w.showNormal()
            w.set_desktop_top(desktop_shown)

        if fs != state["fs"]:  # tam ekranda açık not pencereleri de gizlenir
            state["fs"] = fs
            log(f"tam ekran uygulama: {'algılandı' if fs else 'bitti'}")
            if fs:
                for nid, w in list(windows.items()):
                    if w.isVisible():
                        hidden_notes.add(nid)
                        w.hide()
            else:
                for nid in list(hidden_notes):
                    w = windows.get(nid)
                    if w is not None:
                        w.show()
                hidden_notes.clear()
        want = not fs and cover is None
        if want != deck.isVisible():
            if want:
                log("kenar şeridi yeniden gösterildi")
                deck.collapse_now()
                deck.show()
            else:
                deck.hide()
                if cover:
                    log(f"kenar şeridi gizlendi, kaplayan pencere: {cover}")

    vis_timer = QTimer(app)
    vis_timer.setInterval(350)
    vis_timer.timeout.connect(check_visibility)
    vis_timer.start()

    # ---- hatırlatmalar ----
    def check_reminders():
        if state["fs"]:
            return  # tam ekran bitince tetiklenir
        for n in store.due_notes():
            store.mark_fired(n.id)
            tray.showMessage(tr("Hatırlatma"), n.title or n.heading or tr("Not"),
                             QSystemTrayIcon.Information, 8000)
            QApplication.beep()
            open_note(n.id, popup=True)

    rem_timer = QTimer(app)
    rem_timer.setInterval(15000)
    rem_timer.timeout.connect(check_reminders)
    rem_timer.start()
    QTimer.singleShot(2000, check_reminders)  # kapalıyken kaçırılanlar

    log(f"Notlar klasörü: {store.dir}")
    code = app.exec()
    lock.unlock()
    if state["restart"]:
        log("yeniden başlatılıyor")
        start_again()
    return code


def run() -> int:
    """Beklenmedik hatayı sessizce yutmak yerine günlüğe yaz."""
    try:
        return selftest() if "--selftest" in sys.argv else main()
    except Exception:
        log("BEKLENMEYEN HATA:\n" + traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(run())

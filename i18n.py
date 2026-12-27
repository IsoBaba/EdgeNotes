"""Arayüz dili: Türkçe / İngilizce. Kaynak metinler Türkçedir; tr() İngilizce karşılığını döner."""
from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QTranslator

LANGUAGES = {"tr": "Türkçe", "en": "English"}

_EN = {
    # not penceresi
    "Sürükle": "Drag",
    "Hatırlatma": "Reminder",
    "Bu not için ne zaman hatırlatayım?": "When should I remind you about this note?",
    "Kaldır": "Remove",
    "İptal": "Cancel",
    "Kaydet": "Save",
    "Başlık": "Title",
    "Yazı biçimi": "Text formatting",
    "Rengi değiştir (Ctrl+.)": "Change color (Ctrl+.)",
    "Notu sil": "Delete note",
    "Kapat (Esc)": "Close (Esc)",
    "10 dk ertele": "Snooze 10 min",
    "Kapat": "Close",
    "Kalın (Ctrl+B)": "Bold (Ctrl+B)",
    "İtalik (Ctrl+I)": "Italic (Ctrl+I)",
    "Altı çizili (Ctrl+U)": "Underline (Ctrl+U)",
    "Üstü çizili": "Strikethrough",
    "Yazı tipi": "Font",
    "Yazı boyutu": "Font size",
    "Notunu yaz…": "Write your note…",
    "Hatırlatma: {}": "Reminder: {}",
    "Hatırlatma ekle": "Add reminder",
    "Zamanı geldi": "It's time",
    # kenar şeridi
    "İğneyi kaldır": "Unpin",
    "Notları sürekli açık tut": "Keep notes expanded",
    "Yeni not": "New note",
    "Boş not": "Empty note",
    # tepsi
    "Açık notları öne getir": "Bring open notes to front",
    "Ayarlar…": "Settings…",
    "Notlar klasörünü aç": "Open notes folder",
    "Çıkış": "Quit",
    "Not": "Note",
    "Yeniden başlat ve güncelle": "Restart and update",
    # ayarlar
    "EdgeNotes – Ayarlar": "EdgeNotes – Settings",
    "Ayarlar": "Settings",
    "Genel": "General",
    "Dil:": "Language:",
    "Windows ile başlat": "Start with Windows",
    "Cam efekti (buzlu cam görünümü)": "Glass effect (frosted look)",
    "Bir pencere kenarı kaplayınca kenar şeridini gizle":
        "Hide the edge strip when a window covers it",
    "Kenardaki notlar sürekli açık (iğneli)": "Keep edge notes expanded (pinned)",
    "Sağ": "Right",
    "Sol": "Left",
    "Ekran kenarı:": "Screen edge:",
    "örn. ctrl+alt+n  (boş = kapalı)": "e.g. ctrl+alt+n  (empty = off)",
    "Uygula": "Apply",
    "Yeni not kısayolu:": "New note shortcut:",
    "Notlar": "Notes",
    "Notlar klasörü (Notların kaydedileceği, sizin seçtiğiniz bir klasör):":
        "Notes folder (a folder of your choice where notes are saved):",
    "Değiştir…": "Change…",
    "Aç": "Open",
    "Silinen notları klasörden kalıcı olarak kaldır:":
        "Permanently remove deleted notes from the folder:",
    " gün sonra": " days later",
    "hiçbir zaman": "never",
    "Güncelleme": "Updates",
    "Güncellemeleri otomatik al": "Get updates automatically",
    "Şimdi denetle": "Check now",
    "Sürüm {}": "Version {}",
    "Sorun giderme": "Troubleshooting",
    "Başlatma, algılama ve hata kayıtları:": "Startup, detection and error records:",
    "Günlük dosyasını aç": "Open log file",
    "Otomatik başlatma ayarı değiştirilemedi.": "The startup setting could not be changed.",
    "⚠ Kısayol çalışmıyor: {}": "⚠ Shortcut is not working: {}",
    "Etkin: {} her yerden yeni not açar.": "Active: {} opens a new note from anywhere.",
    "Kısayol kapalı.": "Shortcut is off.",
    "'{}' geçerli değil. Örnek: ctrl+alt+n, ctrl+shift+f9 "
    "(en az bir ctrl/alt/shift/win ve bir tuş)":
        "'{}' is not valid. Examples: ctrl+alt+n, ctrl+shift+f9 "
        "(at least one of ctrl/alt/shift/win plus a key)",
    "Notlar klasörünü seç": "Choose the notes folder",
    "Notlar klasörü": "Notes folder",
    "Notlar artık şu klasörde tutulacak:\n{}": "Notes will now be kept in this folder:\n{}",
    "Mevcut notlar yeni klasöre kopyalansın mı?\n(Eski klasördeki dosyalar silinmez.)":
        "Copy existing notes to the new folder?\n(Files in the old folder are not deleted.)",
    "Kopyala": "Copy",
    "Kopyalama": "Don't copy",
    "Klasör değiştirilemedi:\n{}": "The folder could not be changed:\n{}",
    # kısayol hataları
    "yalnızca Windows'ta desteklenir": "only supported on Windows",
    "'{}' geçerli bir kısayol değil (örn. ctrl+alt+n)": "'{}' is not a valid shortcut (e.g. ctrl+alt+n)",
    "başka bir uygulama bu kısayolu kullanıyor": "another application is using this shortcut",
    "RegisterHotKey hata kodu {}": "RegisterHotKey error code {}",
    # ilk açılış
    "EdgeNotes'a hoş geldin": "Welcome to EdgeNotes",
    "Notların nereye kaydedilsin?": "Where should your notes be saved?",
    "Seç…": "Choose…",
    "İpucu: Synology Drive, OneDrive veya Google Drive gibi bir bulut klasörü seçersen ve diğer "
    "bilgisayarlarında da aynı klasörü gösterirsen notların bilgisayarların arasında senkronize olur.":
        "Tip: if you choose a folder inside a cloud drive such as Synology Drive, OneDrive or Google "
        "Drive, and point your other computers to the same folder, your notes stay in sync between them.",
    "Bunları daha sonra Ayarlar'dan değiştirebilirsin.": "You can change these later in Settings.",
    "Masaüstüne kısayol oluştur": "Create a desktop shortcut",
    "Kısayol oluşturulamadı:\n{}": "The shortcut could not be created:\n{}",
    "Başla": "Start",
    "Notlar klasörüne ulaşılamıyor:\n{}": "The notes folder cannot be reached:\n{}",
    "Bu klasör kullanılamıyor:\n{}": "This folder cannot be used:\n{}",
    # güncelleme
    "Henüz denetlenmedi.": "Not checked yet.",
    "Denetleniyor…": "Checking…",
    "EdgeNotes güncel.": "EdgeNotes is up to date.",
    "Yeni sürüm indiriliyor: {}": "Downloading new version: {}",
    "Yeni sürüm hazır: {}. Yeniden başlatınca kurulur.":
        "New version ready: {}. It is installed on restart.",
    "Denetlenemedi: {}": "Could not check: {}",
    "Sürüm {} açılış denemesini geçemedi; kurulmadı.":
        "Version {} failed its startup test and was not installed.",
    "Sürüm {} ek kurulum gerektiriyor. Sürüm sayfasından elle kurulmalı.":
        "Version {} needs extra packages. Please install it manually from the releases page.",
    "Program dosyaları değişti. Yeniden başlatınca devreye girer.":
        "The program files have changed. Restart to use them.",
    "Geliştirme klasörü: dosyalara dokunulmaz. Yayımlanan son sürüm: {}":
        "Development folder: files are left alone. Latest release: {}",
    "Güncelleme hazır": "Update ready",
    "Tepsi menüsünden \"Yeniden başlat ve güncelle\"yi seç ya da bir sonraki açılışı bekle.":
        "Choose \"Restart and update\" from the tray menu, or wait until the next start.",
    # kısayol oluşturucu
    "Masaüstüne 'EdgeNotes' kısayolu oluşturuldu. Çift tıklayınca konsolsuz başlar.":
        "An 'EdgeNotes' shortcut was created on the desktop. Double-click it to start.",
}

_lang = "tr"
_qt_translator: QTranslator | None = None


def system_language() -> str:
    """İşletim sisteminin arayüz dili Türkçeyse 'tr', değilse 'en'."""
    langs = QLocale.system().uiLanguages()
    return "tr" if langs and langs[0].lower().startswith("tr") else "en"


def language() -> str:
    return _lang


def set_language(code: str) -> None:
    """Dili ayarla; tanınmayan/boş kodda işletim sistemi dili kullanılır."""
    global _lang, _qt_translator
    _lang = code if code in LANGUAGES else system_language()
    QLocale.setDefault(QLocale("tr_TR" if _lang == "tr" else "en_US"))
    app = QCoreApplication.instance()
    if app is None:
        return
    if _qt_translator is not None:
        app.removeTranslator(_qt_translator)
        _qt_translator = None
    if _lang == "tr":  # Qt'nin kendi metinleri (sağ tık menüsü, Tamam/İptal)
        t = QTranslator(app)
        if t.load("qtbase_tr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            app.installTranslator(t)
            _qt_translator = t


def tr(text: str, *args) -> str:
    s = _EN.get(text, text) if _lang == "en" else text
    return s.format(*args) if args else s

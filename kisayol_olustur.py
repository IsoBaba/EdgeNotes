"""Masaüstü kısayolunu elle oluşturmak için:  python kisayol_olustur.py"""
import sys

import i18n
import shortcut

i18n.set_language("")
err = shortcut.create()
print(err or i18n.tr("Masaüstüne 'EdgeNotes' kısayolu oluşturuldu. Çift tıklayınca konsolsuz başlar."))
sys.exit(1 if err else 0)

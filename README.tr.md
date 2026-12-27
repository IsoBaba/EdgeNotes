<p align="center"><img src="docs/logo.png" width="112" alt="EdgeNotes logosu"></p>

# EdgeNotes

[English](README.md) · **Türkçe**

Notların ekranın kenarında durur, fareyi götürünce açılır. Kendi bulut klasörün veya NAS'ın üzerinden tüm bilgisayarlarında aynı notları görürsün. Ücretsiz, açık kaynak, hesap gerektirmez. Arayüz Türkçe ve İngilizce kullanılabilir.

![EdgeNotes tanıtımı](docs/demo-tr.gif)

![EdgeNotes](docs/screenshot-tr.png)

## Özellikler

- Kullandığın bulut klasörü veya NAS üzerinden tüm bilgisayarlarında aynı notlar
- Notlar sağ veya sol kenarda ince sekmeler olarak durur, üzerine gelince açılır
- Başlık, sekiz renk, kalın / italik / altı çizili / üstü çizili, yazı tipi ve boyutu
- Hatırlatma
- Sekmeleri yukarı veya aşağı sürükleyerek sıralama
- `Ctrl+Alt+N` ile her yerden yeni not
- Otomatik güncelleme (kapatılabilir)
- Hesap gerekmez, kullanım verisi toplanmaz. Notlar, seçtiğin klasörde düz JSON dosyalarıdır

## Kurulum (Windows 10 / 11)

1. [Son sürümden](https://github.com/IsoBaba/EdgeNotes/releases/latest) **EdgeNotes-Setup.exe** dosyasını indirip çalıştır. Python veya yönetici izni gerekmez.
2. İlk açılışta dili ve notlarının klasörünü seç.

Kurulum dosyası dijital imzalı olmadığı için Windows "Bilgisayarınızı korudu" uyarısı gösterebilir. Dosyayı bu sayfadan indirdiysen **Ek bilgi → Yine de çalıştır**'a tıkla. Kontrol etmek istersen dosyanın SHA-256 özeti sürüm sayfasında yazar.

<details><summary>Kaynak koddan çalıştırmak (Python 3.10+, kısmi Linux desteği)</summary>

[Son sürümden](https://github.com/IsoBaba/EdgeNotes/releases/latest) **Source code (zip)** dosyasını indir ve kalıcı, yazılabilir bir klasöre çıkar, örneğin `C:\EdgeNotes`. Windows'ta `install.bat` dosyasına çift tıkla. Linux'ta `pip install -r requirements.txt`, ardından `python main.py`; cam efekti, genel kısayol ve pencere arkasında gizlenme yalnızca Windows'ta vardır.

Kurulum dosyasını kendin üretmek için: [installer/build.py](installer/build.py).
</details>

## Kullanım kılavuzu

| Ne yapmak istiyorsun? | Nasıl? |
|---|---|
| Not açmak | Fareyi ekran kenarına götür, sekmeye tıkla |
| Yeni not | Kenardaki **Yeni not** sekmesi, tepsi menüsü veya `Ctrl+Alt+N` |
| Notları sıralamak | Sekmeyi basılı tut, yukarı veya aşağı sürükle, bırak |
| Tüm sekmeleri açık tutmak | **Yeni not** sekmesindeki iğneye tıkla |
| Not penceresini taşımak | Kenar boşluğundan, başlıktan veya boş alandan sürükle; metnin üzerindeyken `Alt` ile sürükle |
| Hatırlatma kurmak | Not penceresindeki zile tıkla |
| Yazıyı biçimlendirmek | `Aa` düğmesi veya `Ctrl+B`, `Ctrl+I`, `Ctrl+U` |
| Renk değiştirmek | Renkli daireye tıkla veya `Ctrl+.` |
| Notu silmek | Çöp kutusuna tıkla veya `Ctrl+Backspace` |
| Notu kapatmak | `Esc`. Not kenarda durmaya devam eder |

Her şey kendiliğinden kaydedilir. Bir pencere kenarı kapladığında veya tam ekran bir uygulama çalışırken şerit gizlenir.

**Ayarlar** tepsi menüsündedir: dil, Windows ile başlatma, cam efekti, ekran kenarı, kısayol, notlar klasörü, güncelleme ve diğerleri.

### Bilgisayarlar arasında senkron

Notlar klasörünü Synology Drive, OneDrive, Google Drive, Dropbox gibi bir hizmetin içinde seç ve diğer bilgisayarlarında da aynı klasörü göster. Her not ayrı bir dosyadır. Aynı not iki yerde düzenlenirse en son değişiklik geçerli olur, bu yüzden bilgisayarların saati doğru olmalı.

Silinen notlar önce silindi olarak işaretlenir ki diğer bilgisayarlar da görsün. Dosyaları 30 gün sonra kaldırılır; süreyi Ayarlar'dan değiştirebilirsin.

### Güncelleme

EdgeNotes açıldıktan yaklaşık üç dakika sonra GitHub'da yeni [sürüm](https://github.com/IsoBaba/EdgeNotes/releases) olup olmadığına bakar. Yeni sürüm arka planda indirilir, bir sonraki açılışta kurulur. Hemen kurmak için tepsi menüsünden **Yeniden başlat ve güncelle**'yi seç. Ayarlar'dan kapatabilirsin.

### Sorun giderme

**Ayarlar → Günlük dosyasını aç**. Ayarlar ve günlük `%APPDATA%\EdgeNotes` klasöründedir.

EdgeNotes'u Windows'ta **Ayarlar → Uygulamalar** bölümünden kaldırabilirsin. Notlar klasörüne dokunulmaz; ayarlar, sen silene kadar `%APPDATA%\EdgeNotes` klasöründe kalır.

## Lisans

[MIT](LICENSE). Kurulum dosyası ayrıca Qt/PySide6 (LGPL v3) ve Python içerir: [THIRD-PARTY.txt](installer/THIRD-PARTY.txt).

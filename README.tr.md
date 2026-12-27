<p align="center"><img src="docs/logo.png" width="112" alt="EdgeNotes logosu"></p>

# EdgeNotes

[English](README.md) · **Türkçe**

Ekranın kenarında duran renkli yapışkan notlar. Fareyi kenara götürünce notların kayarak açılır. Arayüz Türkçe ve İngilizce kullanılabilir.

![EdgeNotes](docs/screenshot-tr.png)

## Özellikler

- Notlar sağ veya sol kenarda ince sekmeler olarak durur, üzerine gelince açılır
- Başlık, sekiz renk, kalın / italik / altı çizili / üstü çizili, yazı tipi ve boyutu
- Hatırlatma
- Sekmeleri yukarı veya aşağı sürükleyerek sıralama
- `Ctrl+Alt+N` ile her yerden yeni not
- Kullandığın herhangi bir bulut klasörüyle bilgisayarlar arasında senkron
- Otomatik güncelleme (kapatılabilir)
- Hesap gerekmez, kullanım verisi toplanmaz. Notlar, seçtiğin klasörde düz JSON dosyalarıdır

## Kurulum (Windows 10 / 11)

1. [Python 3.10 veya daha yenisini](https://www.python.org/downloads/) kur.
2. [Son sürümden](https://github.com/IsoBaba/EdgeNotes/releases/latest) **Source code (zip)** dosyasını indir ve kalıcı, yazılabilir bir klasöre çıkar, örneğin `C:\EdgeNotes`. `Program Files` kullanma, güncellemeler oraya yazılamaz.
3. `install.bat` dosyasına çift tıkla. Gereken tek paketi (PySide6) kurar ve EdgeNotes'u başlatır.
4. İlk açılışta dili, notlarının klasörünü ve masaüstü kısayolu isteyip istemediğini seç.

Linux'ta kısmen çalışır: `pip install -r requirements.txt`, ardından `python main.py`. Cam efekti, genel kısayol ve pencere arkasında gizlenme yalnızca Windows'ta vardır.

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

EdgeNotes açıldıktan yaklaşık üç dakika sonra GitHub'da yeni [sürüm](https://github.com/IsoBaba/EdgeNotes/releases) olup olmadığına bakar. Yeni sürüm arka planda indirilip denenir, bir sonraki açılışta kurulur. Hemen kurmak için tepsi menüsünden **Yeniden başlat ve güncelle**'yi seç. Yeni sürüm açılamazsa önceki sürüme dönülür. Ayarlar'dan kapatabilirsin.

### Sorun giderme

**Ayarlar → Günlük dosyasını aç**. Ayarlar ve günlük `%APPDATA%\EdgeNotes` klasöründedir.

Kaldırmak için **Windows ile başlat**'ı kapat, tepsi menüsünden çık; ardından program klasörünü, kısayolu ve `%APPDATA%\EdgeNotes` klasörünü sil. Notlar klasörüne dokunulmaz.

## Lisans

[MIT](LICENSE)

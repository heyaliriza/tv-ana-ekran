# TV Ana Ekran

Google TV / Android TV için sade, reklamsız bir ana ekran (launcher) ve ekran koruyucu.
Kumandayla gezilir; açılışta saat, tarih, uygulamalar ve HDMI kaynakları tek ekranda görünür.

![Ana ekran](docs/ana-ekran.webp)

## Neler var?

- **Uygulamalar satırı:** sık kullanılan uygulamalar büyük kartlarla. TV'deki diğer uygulamalar
  düzenleme panelinden eklenir, sıralanır ya da gizlenir. Kumandadaki 1–9 tuşları uygulamaları sırasıyla doğrudan açar.
- **Kaynaklar satırı:** Canlı TV, HDMI girişleri ve USB. HDMI girişlerine ad verilebilir (ör. "PlayStation 5"),
  kullanılmayanlar gizlenebilir.
- **Arka planlar:** 24 özgün çizim (12 manzara, 12 oyun temalı) ya da kendi seçtiğin bir görsel.
  İstenirse kendiliğinden değişir. Çizimler `arka-plan-kaynaklari/olustur.py` ile SVG olarak üretilir.
- **Ekran koruyucu:** aynı arka planlarla slayt gösterisi; geçiş süresi, hareket, saat ve karartma ayarlanabilir.
- **Hava durumu (isteğe bağlı):** varsayılan olarak kapalı. Açılırsa yalnızca seçilen şehrin koordinatları
  [open-meteo.com](https://open-meteo.com)'a gider; hesap ya da anahtar gerekmez.
- **Son kullanılan uygulama:** ana ekrana dönüldüğünde seçim kaldığı yerden başlar.

## Nasıl çalışıyor?

Arayüz `ui/` klasöründeki düz HTML, CSS ve JavaScript'tir; Android tarafı (`android/src`) onu bir WebView içinde
gösterir ve `TVBridge` adlı küçük bir köprüyle uygulama açma, kaynak değiştirme, ayarlar ve hava durumu gibi
işleri yapar. Bilgisayarda tarayıcıyla açıldığında köprü olmadığı için sayfa örnek verilerle demo modunda çalışır:

```bash
python3 -m http.server 8765 --directory ui
```

Güvenlik tarafında:

- Tek izin `INTERNET`, yalnızca hava durumu için. Arayüz sayfası ağa çıkamaz, yalnızca uygulamanın içindeki
  dosyaları yükler.
- Yedekleme kapalı; ayarlar yalnızca o TV'de saklanır.
- Dışarıya açık olanlar yalnızca ana etkinlik (launcher için) ve ekran koruyucu servisidir
  (yalnızca sistem bağlanabilir).

## Derleme

Gradle kullanılmaz; APK doğrudan Android SDK araçlarıyla derlenip imzalanır.

Gerekenler: Android SDK (build-tools 35.0.0 ve platform android-35) ve JDK 11 ya da üstü
(Android Studio'nun içindeki JDK yeterli).

```bash
./android/build.sh
```

Çıktı `android/build/AnaEkran.apk` olur. İlk derlemede `android/anaekran.keystore` imza anahtarı ve
`android/keystore.pass` şifresi oluşturulur. Bu iki dosyayı sakla ve **paylaşma**: güncellemeler aynı
anahtarla imzalanmak zorundadır. İkisi de `.gitignore` içindedir.

## Kurulum

TV'de **Ayarlar → Sistem → Hakkında** bölümünde "Android TV OS derlemesi" satırına yedi kez basarak geliştirici
seçeneklerini aç, oradan kablosuz hata ayıklamayı etkinleştir, sonra bilgisayardan:

```bash
adb connect TV_IP:PORT
```

```bash
adb install -r android/build/AnaEkran.apk
```

Uygulama listesinde "Ana Ekran" olarak görünür. Home tuşunun bu ekranı açması için varsayılan ana ekran
yapılması gerekir; Google TV'de bunun için sistemin kendi ana ekranını devre dışı bırakmak gerekebilir.
Bunu yapmadan önce [android/geri-al.md](android/geri-al.md) dosyasını oku: Google TV ana ekranına nasıl
geri döneceğini anlatır.

`AndroidManifest.xml` içindeki `<queries>` listesi ve `ui/app.js` içindeki uygulama paket adları
TCL Google TV (Android 14) üzerinde denendi. Başka bir TV'de paket adları farklıysa bu iki yeri güncelle.

## Notlar

- Uygulama logoları (`ui/logolar/`) ilgili şirketlerin ticari markalarıdır; yalnızca uygulamaları tanıtmak için
  kullanılır.
- Arka plan çizimleri bu projeye özgüdür ve kodla aynı lisansla paylaşılır.

## Lisans

[MIT](LICENSE)

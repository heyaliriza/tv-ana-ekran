# Google TV ana ekranına geri dönmek

Bu ana ekranı varsayılan yapmak için iki Google sistem uygulaması **devre dışı bırakıldı** (silinmedi):

- `com.google.android.apps.tv.launcherx`: Google TV ana ekranı
- `com.google.android.tungsten.setupwraith`: Google TV kurulum asistanı

**Fabrika ayarlarına dönmeden önce** ya da eski ana ekranı geri istediğinizde, TV'de hata ayıklamayı açıp bilgisayardan bağlanın:

```bash
adb connect TV_IP:PORT
```

Sonra ikisini de geri açın:

```bash
adb shell pm enable --user 0 com.google.android.tungsten.setupwraith
```

```bash
adb shell pm enable --user 0 com.google.android.apps.tv.launcherx
```

Bu ana ekranı tamamen kaldırmak isterseniz:

```bash
adb uninstall com.kisisel.anaekran
```

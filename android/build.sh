#!/bin/bash
# Ana Ekran APK'sını Gradle olmadan, yalnızca Android SDK araçlarıyla derler ve imzalar.
# Çıktı: android/build/AnaEkran.apk
set -euo pipefail
cd "$(dirname "$0")"

SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
BT="$SDK/build-tools/35.0.0"
PLATFORM="$SDK/platforms/android-35/android.jar"
export JAVA_HOME="${JAVA_HOME:-/Applications/Android Studio.app/Contents/jbr/Contents/Home}"
export PATH="$JAVA_HOME/bin:$PATH"

OUT=build
rm -rf "$OUT"
mkdir -p "$OUT/assets/web" "$OUT/classes" "$OUT/dex" "$OUT/gen"

# 1) Web arayüzü uygulamanın içine kopyalanır (ui klasörü)
cp -R ../ui/. "$OUT/assets/web/"

# 2) Kaynaklar ve manifest
"$BT/aapt2" compile --dir res -o "$OUT/res.zip"
"$BT/aapt2" link -o "$OUT/unsigned.apk" -I "$PLATFORM" \
  --manifest AndroidManifest.xml -A "$OUT/assets" \
  --min-sdk-version 28 --target-sdk-version 34 \
  --version-code 4 --version-name 1.3 \
  --java "$OUT/gen" "$OUT/res.zip"

# 3) Java kodu -> dex
javac -source 11 -target 11 -Xlint:-options -encoding UTF-8 \
  -cp "$PLATFORM" -d "$OUT/classes" $(find src "$OUT/gen" -name '*.java')
"$BT/d8" --release --min-api 28 --lib "$PLATFORM" --output "$OUT/dex" $(find "$OUT/classes" -name '*.class')
(cd "$OUT/dex" && zip -q ../unsigned.apk classes.dex)

# 4) Hizalama ve imza (anahtar yoksa bir kez oluşturulur; güncellemeler için saklayın)
"$BT/zipalign" -f -p 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
if [ ! -f anaekran.keystore ]; then
  umask 077
  openssl rand -hex 24 > keystore.pass
  keytool -genkeypair -keystore anaekran.keystore -storepass:file keystore.pass \
    -alias anaekran -keyalg RSA -keysize 3072 -validity 10000 \
    -dname "CN=Ana Ekran" >/dev/null 2>&1
fi
"$BT/apksigner" sign --ks anaekran.keystore --ks-pass file:keystore.pass \
  --ks-key-alias anaekran --out "$OUT/AnaEkran.apk" "$OUT/aligned.apk"
"$BT/apksigner" verify "$OUT/AnaEkran.apk"
echo "Hazır: $(pwd)/$OUT/AnaEkran.apk"

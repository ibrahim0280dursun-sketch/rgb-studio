#!/usr/bin/env bash
# Uygulamayı Gradle'sız derler ve imzalar (GitHub Actions: .github/workflows/kumanda.yml).
# Gerekenler: ANDROID_HOME, JDK (Windows'ta Git Bash; ikisi ~/android-araclari içindeyse kendisi bulur), imza anahtarı (KEYSTORE dosyası, KEYSTORE_PASS). Çıktı: $1
# KEYSTORE verilmezse geçici bir anahtarla imzalar: yalnızca deneme içindir, dağıtılmaz (güncellenemez).
set -euo pipefail
cd "$(dirname "$0")"
YEREL=$HOME/android-araclari  # bu bilgisayardaki kurulum: jdk/ ve sdk/
if [ -z "${ANDROID_HOME:-}" ] && [ -d "$YEREL/sdk" ]; then
  export ANDROID_HOME="$YEREL/sdk" JAVA_HOME="$YEREL/jdk" PATH="$YEREL/jdk/bin:$PATH"
fi
CIKTI=$(realpath -m "${1:-rgb-studio.apk}")
ARAC=$(ls -d "$ANDROID_HOME"/build-tools/*/ | grep -v rc | sort -V | tail -1)
[ -f "$ARAC/d8.bat" ] && BAT=.bat || BAT=  # Windows (Git Bash)
JAR=$ANDROID_HOME/platforms/android-34/android.jar
T=$(mktemp -d)
# Android'e bağlı olmayan işlevler önce burada denenir: tutmazsa APK çıkmaz
javac -encoding UTF-8 -d "$T/test" src/com/rgbstudio/kumanda/{Denetim,Nv21}.java test/DenetimTest.java
java -ea -cp "$T/test" com.rgbstudio.kumanda.DenetimTest
if [ -z "${KEYSTORE:-}" ]; then
  export KEYSTORE="$T/deneme.p12" KEYSTORE_PASS=deneme1
  keytool -genkeypair -keystore "$KEYSTORE" -storetype PKCS12 -storepass "$KEYSTORE_PASS" -alias deneme -keyalg RSA -dname CN=deneme
fi
"$ARAC/aapt2" compile --dir res -o "$T/res.zip"
cp -r assets "$T/assets"
cp ../program/dosyalar/arayuz/telefon/{halka.js,ikon.png} ../program/dosyalar/arayuz/hareket.{js,css} "$T/assets/"  # açılış ekranının kumanda sayfasıyla ortak parçaları: halka, simge, açılış / kapanış animasyonu
"$ARAC/aapt2" link -I "$JAR" --manifest AndroidManifest.xml -A "$T/assets" -o "$T/a.apk" "$T/res.zip"
mkdir "$T/cls"
javac -encoding UTF-8 -Xlint:-options -source 11 -target 11 -classpath "$JAR" -d "$T/cls" $(find src -name '*.java')
jar cf "$T/cls.jar" -C "$T/cls" .
"$ARAC/d8$BAT" --release --min-api 26 --lib "$JAR" --output "$T" "$T/cls.jar"
jar ufM "$T/a.apk" -C "$T" classes.dex
"$ARAC/zipalign" -f 4 "$T/a.apk" "$T/b.apk"
"$ARAC/apksigner$BAT" sign --ks "$KEYSTORE" --ks-pass env:KEYSTORE_PASS --out "$CIKTI" "$T/b.apk"
"$ARAC/apksigner$BAT" verify --print-certs "$CIKTI"
rm -rf "$T"

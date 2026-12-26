#!/usr/bin/env bash
# Uygulamayı Gradle'sız derler ve imzalar (GitHub Actions: .github/workflows/kumanda.yml).
# Gerekenler: ANDROID_HOME, JDK, imza anahtarı (KEYSTORE dosyası, KEYSTORE_PASS). Çıktı: $1
# KEYSTORE verilmezse geçici bir anahtarla imzalar: yalnızca deneme içindir, dağıtılmaz (güncellenemez).
set -euo pipefail
cd "$(dirname "$0")"
CIKTI=$(realpath -m "${1:-rgb-studio.apk}")
ARAC=$(ls -d "$ANDROID_HOME"/build-tools/*/ | grep -v rc | sort -V | tail -1)
[ -f "$ARAC/d8.bat" ] && BAT=.bat || BAT=                 # Windows (Git Bash)
JAR=$ANDROID_HOME/platforms/android-34/android.jar
T=$(mktemp -d)
if [ -z "${KEYSTORE:-}" ]; then
  export KEYSTORE="$T/deneme.p12" KEYSTORE_PASS=deneme1
  keytool -genkeypair -keystore "$KEYSTORE" -storetype PKCS12 -storepass "$KEYSTORE_PASS" -alias deneme -keyalg RSA -dname CN=deneme
fi
"$ARAC/aapt2" compile --dir res -o "$T/res.zip"
"$ARAC/aapt2" link -I "$JAR" --manifest AndroidManifest.xml -A assets -o "$T/a.apk" "$T/res.zip"
mkdir "$T/cls"
javac -Xlint:-options -source 11 -target 11 -classpath "$JAR" -d "$T/cls" $(find src -name '*.java')
"$ARAC/d8$BAT" --release --min-api 26 --lib "$JAR" --output "$T" $(find "$T/cls" -name '*.class')
jar uMf "$T/a.apk" -C "$T" classes.dex
"$ARAC/zipalign" -f 4 "$T/a.apk" "$T/b.apk"
"$ARAC/apksigner$BAT" sign --ks "$KEYSTORE" --ks-pass env:KEYSTORE_PASS --out "$CIKTI" "$T/b.apk"
"$ARAC/apksigner$BAT" verify --print-certs "$CIKTI"
rm -rf "$T"

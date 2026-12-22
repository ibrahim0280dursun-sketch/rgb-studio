#!/usr/bin/env bash
# iPhone uygulamasını Xcode projesi olmadan derler (macOS + Xcode; GitHub Actions: .github/workflows/iphone.yml).
#   derle.sh iphoneos <çıktı.ipa>          imzasız IPA: kurarken Sideloadly / AltStore kendi Apple kimliğiyle imzalar
#   derle.sh iphonesimulator <klasör>      benzetici için RGBStudio.app
set -euo pipefail
cd "$(dirname "$0")"
SDK=$1 CIKTI=$2
HEDEF=arm64-apple-ios16.0; [ "$SDK" = iphonesimulator ] && HEDEF=$(uname -m)-apple-ios16.0-simulator   # benzetici Mac'in işlemcisiyle çalışır
T=$(mktemp -d) APP=$T/Payload/RGBStudio.app
mkdir -p "$APP"
xcrun -sdk "$SDK" swiftc -O -swift-version 5 -parse-as-library -target "$HEDEF" Uygulama.swift -o "$APP/RGBStudio"
cp Info.plist ../android/assets/index.html "$APP/"
/usr/libexec/PlistBuddy -c "Add :CFBundleSupportedPlatforms array" -c "Add :CFBundleSupportedPlatforms:0 string $([ "$SDK" = iphoneos ] && echo iPhoneOS || echo iPhoneSimulator)" "$APP/Info.plist"
sips -z 120 120 ../program/dosyalar/arayuz/telefon/ikon.png --out "$APP/ikon60x60@2x.png" >/dev/null
cp ../program/dosyalar/arayuz/telefon/ikon.png "$APP/ikon60x60@3x.png"
codesign -s - --force "$APP"
if [ "$SDK" = iphoneos ]; then
  rm -f "$CIKTI"
  (cd "$T" && zip -qr a.ipa Payload) && mv "$T/a.ipa" "$CIKTI"
else
  mkdir -p "$CIKTI" && cp -R "$APP" "$CIKTI/"
fi
rm -rf "$T"

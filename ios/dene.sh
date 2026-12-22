#!/usr/bin/env bash
# Uygulamayı benzeticide dener (GitHub Actions): ağda sahte bilgisayarı bulur mu, sayfasını açar mı. Görüntüler: $1
set -euo pipefail
cd "$(dirname "$0")"
CIKTI=$1; mkdir -p "$CIKTI"
T=$(mktemp -d)
bash derle.sh iphonesimulator "$T"
cat > "$T/sahte.py" <<'PY'
# telefon.py'nin küçük yerine geçeni: aynı sayfa, /adres ve UDP yanıtı
import http.server, json, os, socket, threading
K = os.path.join(os.environ["KOK"], "program/dosyalar/arayuz")
u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("0.0.0.0", 46771))
def udp():
    while True:
        v, k = u.recvfrom(64); print("UDP", v, k[0], flush=True)
        if v == b"rgbstudio?": u.sendto(b"rgbstudio!Deneme", k)
threading.Thread(target=udp, daemon=True).start()
class S(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        ad = self.path.lstrip("/") or "index.html"
        y = next((p for p in (os.path.join(K, "telefon", ad), os.path.join(K, ad)) if os.path.isfile(p)), None)
        ham = json.dumps({"ad": "Deneme", "mac": ""}).encode() if ad == "adres" else open(y, "rb").read() if y else b""
        self.send_response(200 if ham else 404)
        self.send_header("Content-Type", {"html": "text/html", "css": "text/css", "js": "text/javascript", "png": "image/png"}.get(ad.rsplit(".")[-1], "application/json"))
        self.end_headers(); self.wfile.write(ham)
    def log_message(self, f, *a): print("HTTP", *a, flush=True)
http.server.ThreadingHTTPServer(("0.0.0.0", 46771), S).serve_forever()
PY
KOK=$(cd .. && pwd) python3 "$T/sahte.py" > "$CIKTI/sahte.log" 2>&1 & SAHTE=$!
trap 'kill $SAHTE' EXIT
CIHAZ=$(xcrun simctl list devices available -j | python3 -c 'import json,sys; print(next(d["udid"] for k, l in json.load(sys.stdin)["devices"].items() if "iOS" in k for d in l if "iPhone" in d["name"]))')
xcrun simctl bootstatus "$CIHAZ" -b >/dev/null
xcrun simctl install "$CIHAZ" "$T/RGBStudio.app"
bekle() { for _ in $(seq 120); do grep -q "$1" "$CIKTI/sahte.log" && return; sleep 1; done; echo "Gelmedi: $1"; cat "$CIKTI/sahte.log"; xcrun simctl io "$CIHAZ" screenshot "$CIKTI/hata.png"; exit 1; }
xcrun simctl launch "$CIHAZ" com.rgbstudio.kumanda
bekle "UDP b'rgbstudio?'"; bekle "GET /adres"; sleep 5
xcrun simctl io "$CIHAZ" screenshot "$CIKTI/1-arama.png"
xcrun simctl terminate "$CIHAZ" com.rgbstudio.kumanda
xcrun simctl launch "$CIHAZ" com.rgbstudio.kumanda -pc '{"ad":"Deneme","mac":"","ip":"127.0.0.1"}'      # kayıtlı bilgisayar: dokunmadan bağlanmalı
bekle "GET /telefon.js"; sleep 5
xcrun simctl io "$CIHAZ" screenshot "$CIKTI/2-sayfa.png"
xcrun simctl terminate "$CIHAZ" com.rgbstudio.kumanda
cat "$CIKTI/sahte.log"

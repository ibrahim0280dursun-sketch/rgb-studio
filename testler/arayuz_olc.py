"""Bütün sayfaların ekran görüntüsünü alır, en ağır sayfanın çizim süresini ölçer (geliştirme aracı; Edge gerekir).

    python testler/arayuz_olc.py rgb 8766 <klasör>       (önce: python testler/arayuz_dene.py)
    python testler/arayuz_olc.py finans 8765 <klasör>    (önce: Finans Studio'da python tools/arayuz_dene.py)

Sunucunun önünde küçük bir vekil durur: sayfayı açan ve süreyi geri gönderen betiği index.html'e o ekler."""
import json, os, shutil, statistics, subprocess, sys, tempfile, threading, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

EDGE = next((p for p in (os.path.join(os.environ.get(k, ""), r"Microsoft\Edge\Application\msedge.exe")
                         for k in ("ProgramFiles(x86)", "ProgramFiles")) if os.path.exists(p)), None)
PROGRAM = {   # sayfayı açan işlev, sayfaların listesi (JS), en ağır sayfa, adrese eklenen
    "rgb": ("sayfaAc", "durumu.sayfalar.map(s => s.id)", "sistem", ""),
    "finans": ("git", "D.ekranlar.flatMap(e => e[2].map(s => s[0]))", "buay", "dev&"),
}
BETIK = """<script>addEventListener("load", async () => {
  const q = new URLSearchParams(location.search), bekle = ms => new Promise(r => setTimeout(r, ms));
  const cizildi = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  await bekle(1200);
  if (q.has("s")) return %(ac)s(q.get("s"));
  if (!q.has("olc")) return;
  const sure = [];
  for (let i = 0; i < 6; i++) { const t = performance.now(); await %(ac)s("%(agir)s"); await cizildi(); sure.push(performance.now() - t); await bekle(150); }
  fetch("/olcum", { method: "POST", body: JSON.stringify({ sure: sure.slice(1), sayfalar: %(sayfalar)s }) });
});</script></body>"""


def edge(*secenek, bekle=None):
    profil = tempfile.mkdtemp(prefix="olc_edge_")
    p = subprocess.Popen([EDGE, "--headless=new", "--hide-scrollbars", "--no-first-run", f"--user-data-dir={profil}", *secenek],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if bekle:
            bekle.wait(40)
        else:
            p.wait(20)
    finally:
        p.kill()
        p.wait()
        shutil.rmtree(profil, ignore_errors=True)


def main(program, port, klasor):
    ac, sayfalar, agir, ek = PROGRAM[program]
    betik = (BETIK % {"ac": ac, "sayfalar": sayfalar, "agir": agir}).encode()
    sonuc, geldi = {}, threading.Event()

    class Vekil(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self, veri=None):
            try:
                y = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{self.path}", data=veri))
            except urllib.error.HTTPError as e:      # olmayan simge gibi dosyalar: yanıt olduğu gibi geçer
                y = e
            with y:
                kod, govde, tur = y.status, y.read(), y.headers["Content-Type"]
            if self.path.startswith("/index.html"):
                govde = govde.replace(b"</body>", betik)
            self.send_response(kod)
            self.send_header("Content-Type", tur)
            self.send_header("Content-Length", str(len(govde)))
            self.end_headers()
            self.wfile.write(govde)

        def do_POST(self):
            veri = self.rfile.read(int(self.headers["Content-Length"]))
            if self.path != "/olcum":
                return self.do_GET(veri)
            sonuc.update(json.loads(veri))
            self.send_response(204)
            self.end_headers()
            geldi.set()

    s = ThreadingHTTPServer(("127.0.0.1", 0), Vekil)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    adres = f"http://127.0.0.1:{s.server_port}/index.html?{ek}"
    edge("--remote-debugging-port=0", "--window-size=1320,860", adres + "olc", bekle=geldi)      # uzaktan denetim açıkken headless kapanmaz
    assert sonuc, "sayfa ölçümü göndermedi"
    print(f"{program} / {agir}: ortanca {statistics.median(sonuc['sure']):.0f} ms  {[round(x) for x in sonuc['sure']]}", flush=True)
    os.makedirs(klasor, exist_ok=True)

    def cek(is_):
        sayfa, boy = is_
        png = os.path.join(os.path.abspath(klasor), f"{sayfa}_{boy.split(',')[0]}.png")
        for _ in range(2):          # Edge ara sıra takılır: bir kez daha dene
            try:
                edge(f"--window-size={boy}", "--virtual-time-budget=4000", f"--screenshot={png}", f"{adres}s={sayfa}")
            except subprocess.TimeoutExpired:
                pass
            if os.path.exists(png):
                return True
        return png
    with ThreadPoolExecutor(4) as p:
        eksik = [x for x in p.map(cek, [(k, b) for k in sonuc["sayfalar"] for b in ("1320,860", "1000,640")]) if x is not True]
    print(f"{2 * len(sonuc['sayfalar']) - len(eksik)} görüntü", *eksik)
    return 1 if eksik else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], int(sys.argv[2]), sys.argv[3]))

"""Bütün sayfaların ekran görüntüsünü alır, en ağır sayfanın çizim süresini ölçer (geliştirme aracı; Edge gerekir).

    python testler/arayuz_olc.py rgb 8766 <klasör>       (önce: python testler/arayuz_dene.py)
    python testler/arayuz_olc.py telefon 8766 <klasör>   (yatay tuş ızgarası: her tuş boyu ve widget, dört ekran boyu; taşan yazı ve eşit olmayan tuş varsa düşer)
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

EKRANLAR = ("640x320", "732x360", "915x412", "1280x752")      # küçük telefon, orta, büyük, tablet
# her ızgara sayfası kendi çerçevesinde; ?en=732x360 yalnızca o boy (görüntü için)
CERCEVE = """<!doctype html><meta charset="utf-8"><body style="margin:0;background:#444"><script>(async () => {
  const boylar = new URLSearchParams(location.search).get("en")?.split(",") || %s, bekle = (ms) => new Promise((r) => setTimeout(r, ms));
  const sorun = await Promise.all(boylar.flatMap((boy) => [0, 1, 2, 3, 4, 5].map(async (no) => {
    const f = document.body.appendChild(document.createElement("iframe")), [en, yuk] = boy.split("x");
    Object.assign(f, { width: en, height: yuk, src: "/telefon" }); f.style = "border:0;display:block;margin-bottom:8px";
    const l = [], w = f.contentWindow;
    for (let i = 0; ; i++) {
      await bekle(200);
      if (f.contentDocument?.querySelectorAll(".deste-sayfa").length >= 6) break;
      if (i > 100) return [`${boy}: ızgara açılmadı`];
    }
    w.eval(`desteSayfaya(${no}, "instant")`);
    await bekle(2500);                    // o sayfanın verisi gelsin
    const sayfa = f.contentDocument.querySelectorAll(".deste-sayfa:not([inert])")[no], tasan = (e) => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1;
    const tekler = [...sayfa.querySelectorAll(".deste-tus:not(.deste-widget, .deste-kay)")].map((b) => b.getBoundingClientRect());
    if (tekler.some((k) => Math.abs(k.width - tekler[0].width) > 1 || Math.abs(k.height - tekler[0].height) > 1)) l.push("tuşlar eşit boyda değil");
    for (const b of sayfa.querySelectorAll(".deste-tus")) if (tasan(b)) l.push(`taşıyor: ${b.className} "${b.innerText.replace(/\\s+/g, " ").slice(0, 50)}"`);
    for (const a of sayfa.querySelectorAll(".deste-tus .ad")) {
      const satir = a.clientHeight / parseFloat(w.getComputedStyle(a).lineHeight);
      if (a.clientHeight && Math.abs(satir - Math.round(satir)) > .12) l.push(`yarım satır: "${a.innerText}"`);
    }
    return l.map((x) => `${boy}, ${no + 1}. sayfa: ${x}`);
  })));
  // ayarlar: bütün sekmeler kaydırmadan sığar, düğmeler eşit yükseklikte
  sorun.push(...await Promise.all(boylar.map(async (boy) => {
    const f = document.body.appendChild(document.createElement("iframe")), [en, yuk] = boy.split("x"), l = [];
    Object.assign(f, { width: en, height: yuk, src: "/telefon?kabuk" }); f.style = "border:0;display:block;margin-bottom:8px";
    for (let i = 0; !f.contentDocument?.querySelector(".deste-sayfa"); i++) { if (i > 100) return [`${boy}: ayarlar açılmadı`]; await bekle(200); }
    const d = f.contentDocument, bas = (yazi) => [...d.querySelectorAll("#deste-form button")].find((b) => b.offsetParent && b.textContent.startsWith(yazi))?.click();
    d.getElementById("deste-ayar").click(); await bekle(1500);
    bas("Ekran"); bas("1 dk"); if (!d.querySelector(".sekme[data-k=saat]").offsetParent) bas("Kararınca");
    for (const k of ["sayfa", "kullanim", "ekran", "saat"]) for (const hareket of k === "saat" ? ["Sağa sola", "Sabit"] : [""]) {
      d.querySelector(`.sekme[data-k=${k}]`).click(); if (hareket) bas(hareket);
      const form = d.getElementById("deste-form"), acik = [...form.querySelectorAll(":scope > .deste-sekme")].find((e) => !e.hidden), dugmeler = [...acik.querySelectorAll("button")];
      if (acik.getBoundingClientRect().bottom > form.getBoundingClientRect().bottom + 1) l.push(`${k} ${hareket} sığmıyor: ${Math.round(acik.getBoundingClientRect().bottom)} > ${yuk}`);
      if (!dugmeler.length || new Set(dugmeler.map((b) => b.offsetHeight)).size !== 1) l.push(`${k}: düğmeler eşit yükseklikte değil`);
      for (const b of form.querySelectorAll("button")) if (b.offsetParent && (b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1)) l.push(`${k} taşıyor: "${b.innerText}"`);
    }
    return l.map((x) => `${boy}, ayarlar: ${x}`);
  })));
  fetch("/olcum", { method: "POST", body: JSON.stringify({ sorun: sorun.flat() }) });
})();</script>""" % json.dumps(EKRANLAR)


def edge(*secenek, bekle=None):
    profil = tempfile.mkdtemp(prefix="olc_edge_")
    p = subprocess.Popen([EDGE, "--headless=new", "--inprivate", "--enable-automation", "--disable-extensions", "--hide-scrollbars", "--no-first-run", f"--user-data-dir={profil}", *secenek],
                         env={**os.environ, "TEMP": profil, "TMP": profil}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if bekle:
            bekle.wait(40)
        else:
            p.wait(20)
    finally:
        p.kill()
        p.wait()
        shutil.rmtree(profil, ignore_errors=True)


def izgaralar(adres, klasor, sonuc, geldi):
    edge("--remote-debugging-port=0", "--window-size=1320,860", adres, bekle=geldi)
    assert sonuc, "ızgara ölçümü gelmedi"
    sorun = sonuc["sorun"]                # görüntü alınırken açılan sayfalar da ölçüm yollar, üstüne yazmasın
    os.makedirs(klasor, exist_ok=True)
    def cek(boy):
        en, yuk = map(int, boy.split("x"))
        edge(f"--window-size={en},{6 * (yuk + 8) + 100}", "--virtual-time-budget=9000", f"--screenshot={os.path.join(os.path.abspath(klasor), f'izgara_{boy}.png')}", f"{adres}?en={boy}")
    with ThreadPoolExecutor(len(EKRANLAR)) as havuz:
        list(havuz.map(cek, EKRANLAR))
    print(*sorun or ["ızgara: taşan ya da eşit olmayan tuş yok"], sep="\n")
    return 1 if sorun else 0


def main(program, port, klasor):
    if program != "telefon":
        ac, sayfalar, agir, ek = PROGRAM[program]
        betik = (BETIK % {"ac": ac, "sayfalar": sayfalar, "agir": agir}).encode()
    sonuc, geldi = {}, threading.Event()

    class Vekil(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self, veri=None):
            if self.path.startswith("/izgaralar"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                return self.wfile.write(CERCEVE.encode())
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
    if program == "telefon":
        return izgaralar(f"http://127.0.0.1:{s.server_port}/izgaralar", klasor, sonuc, geldi)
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

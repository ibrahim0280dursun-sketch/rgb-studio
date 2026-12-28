"""Telefon kumandası sunucusu: ağ süzgeci, anahtar, beyaz liste, yol güvenliği, eşleşme kodu."""
import hashlib, json, os as _os, re, socket, sys, urllib.error, urllib.request
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, _os.path.join(_KOK, "program", "dosyalar"))
import rgb_studio as r
import tempfile
r.LOG_DIR = tempfile.mkdtemp(prefix="rgb_telefon_log_")        # sunucu hataları log yazar: gerçek loglara gitmesin

for ip in ("192.168.1.5", "10.0.0.1", "172.16.3.3", "127.0.0.1"):
    assert r.ozel_ag(ip), ip
for ip in ("172.32.0.1", "8.8.8.8", "169.254.1.1", "abc"):
    assert not r.ozel_ag(ip), ip

# --- QR: 13.16'da qrcode kitaplığıyla (sürüm 3-L, maske 0) birebir karşılaştırılmış çıktının özeti
_q = r.qr("http://192.168.1.23:46771/#123456")
assert len(_q) == 29 and all(len(x) == 29 and set(x) <= {"0", "1"} for x in _q)
assert _q[0] == "11111110001000100001101111111" and _q[28] == "11111110101100100110111001011"
assert hashlib.sha256("".join(_q).encode()).hexdigest()[:16] == "370b422e7c26af1b", hashlib.sha256("".join(_q).encode()).hexdigest()[:16]
_q = r.qr("https://satisfied-example-tunnel-words.trycloudflare.com/#Ab-_567890123456")      # sürüm 5-L (tünel adresi): aynı kitaplıkla karşılaştırıldı
assert len(_q) == 37 and hashlib.sha256("".join(_q).encode()).hexdigest()[:16] == "ce053790d06c35af"
try:
    r.qr("a" * 107); assert False
except ValueError:
    pass



import threading
from studio.kopru_telefon import KopruTelefon
_dur_fan = threading.Event()
class K:
    guc = lambda s, a: bool(a)
    durum = lambda s, tel=False: {"guc": True}
    mod_uygula = lambda s, k: 1 / 0
    sistem = lambda s: "gizli"
    girdi = lambda s, o: o
    _cik = lambda s: "gizli"
    tel_yokla, _PARCALAR = KopruTelefon.tel_yokla, KopruTelefon._PARCALAR
    isiklar = lambda s: {"mod": 1}
    ses_durum = lambda s: exec("raise PermissionError('ses kapalı')")
    fan = lambda s: _dur_fan.wait(5) and {}
    calan = lambda s, elde="": {"elde": elde}
    tel_tuslar = lambda s: 1 / 0
    _gorunum = lambda s, telefondan=False: {"tema": {"--zemin": "#123456"}, "font": "</script>", "duvar": {"dosya": "/duvar/gizli"}}


s, olaylar = {}, {"kaydet": 0, "degisti": 0}
def kaydet(): olaylar["kaydet"] += 1
def degisti(): olaylar["degisti"] += 1

# port 0: sistemin verdiği ilk iki TCP numarası UDP'de doluysa üçüncüsüyle açılır (CI'da rastgele kalıyordu)
from studio import telefon as _tm
_bag, _dolu = _tm._Sunucu.server_bind, []
def _udp_dolu(self):
    _bag(self)
    if len(_dolu) < 2:
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(self.server_address); _dolu.append(u)
_tm._Sunucu.server_bind = _udp_dolu
_t0 = r.Telefon(K(), s, kaydet, degisti, host="127.0.0.1", port=0)
assert _t0.baslat() is None and _t0.acik and len(_dolu) == 2
_t0.durdur(); _tm._Sunucu.server_bind = _bag
for u in _dolu: u.close()
t = r.Telefon(K(), s, kaydet, degisti, host="127.0.0.1", port=0, basinda=lambda: olaylar.update(basinda=olaylar.get("basinda", 0) + 1))
assert t.baslat() is None and t.port > 0
URL = f"http://127.0.0.1:{t.port}"


def ist(yol, govde=None, anahtar=None, yontem=None):
    veri = govde if isinstance(govde, bytes) else (None if govde is None else json.dumps(govde).encode())
    if veri is None and yol != "/" and not yol.startswith(("/stil", "/ortak", "/..", "/yok", "/telefon")):
        veri = b""
    q = urllib.request.Request(URL + yol, data=veri, method=yontem or ("GET" if veri is None else "POST"))
    if anahtar:
        q.add_header("X-Anahtar", anahtar)
    try:
        a = urllib.request.urlopen(q)
    except urllib.error.HTTPError as e:
        a = e
    ham = a.read()
    try:
        return a.code, json.loads(ham)
    except ValueError:
        return a.code, None


# --- sayfa ve yol güvenliği
for yol, kod in (("/", 200), ("/stil.css", 200), ("/ortak.css", 200), ("/../kopru.js", 404),
                 ("/..%2f..%2fstudio/telefon.py", 404), ("/yok.js", 404)):
    assert ist(yol)[0] == kod, yol

# --- telefondan indirilen Android uygulaması: bozulmadan, kurulabilir türle gelir
_a = urllib.request.urlopen(URL + "/rgb-studio.apk")
_ham = _a.read()
assert _a.headers["Content-Type"] == "application/vnd.android.package-archive"
assert _ham[:2] == b"PK" and len(_ham) == int(_a.headers["Content-Length"]) > 10000

# --- dosya sistemine dokunmadan 404 (UNC / sürücü / üst klasör / sondaki eğik çizgi)
import time as _zaman
for yol in ("/%5C%5C127.0.0.1%5Cx%5Cy", "/D:/x", "/C:/Windows/win.ini", "/%2e%2e/kopru.js", "/telefon.js/"):
    _b = _zaman.time()
    try:
        _k = ist(yol, yontem="GET")[0]
    except Exception as e:
        _k = repr(e)
    assert _k == 404 and _zaman.time() - _b < 3, (yol, _k, _zaman.time() - _b)

# ızgara, tuşlar ve çalan şarkı PC sayfasını yeniletmez; ışığı / modu değiştirenler yeniletir
assert {"ekran_parlaklik", "ekran_parlaklik_ayar", "deste", "deste_kaydet", "deste_semalar", "deste_sema_kaydet", "deste_sema_sil", "tel_tuslar", "tel_kisayol", "tel_makro", "calan", "sozler", "hava", "girdi", "ses_ayar", "tel_programlar"} <= _tm.IZINLI - _tm.DEGISTIREN
assert {"guc", "tel_kip_ac", "kip_sil"} <= _tm.DEGISTIREN < _tm.IZINLI

# --- sayfa dosyaları
for yol in ("/telefon.js", "/deste.js", "/deste-widget.js", "/deste-form.js", "/halka.js", "/telefon.css", "/cizim.css", "/hareket.css", "/hareket.js", "/gorunum.js", "/gercek-hava.js"):
    assert ist(yol, yontem="GET")[0] == 200, yol
_sd = _os.path.join(_KOK, "program", "dosyalar", "arayuz", "telefon")
_oku = lambda ad: open(_os.path.join(_sd, ad), encoding="utf-8").read()
for parca in ("halka.js", "ortak.css", "stil.css", '<meta name="viewport"'):
    assert parca in _oku("index.html"), parca
# yükleme sırası: deste.js yüklenirken deste-widget.js'in `calanOku` ve `calanGeldi`sini okur
assert re.findall(r'src="/((?:telefon|deste)[\w-]*\.js)"', _oku("index.html")) == ["telefon.js", "deste-widget.js", "deste.js", "deste-form.js"]
assert "innerHTML" not in "".join(map(_oku, ("telefon.js", "deste-widget.js", "deste.js", "deste-form.js")))

# --- PC teması sayfanın içinde gider (eşleşmeden önce de); duvar kağıdının adresi gitmez, dosyası anahtarsız adresle açılmaz
_ana = urllib.request.urlopen(URL + "/").read().decode()
assert '"--zemin": "#123456"' in _ana and "/*GORUNUM*/" not in _ana and '"\\u003c/script>"' in _ana and "/duvar/" not in _ana
from studio import duvar as _dv, telefon as _tf
_dv._son = {"11": {"dosya": __file__, "onizleme": None}}
assert urllib.request.urlopen(URL + _dv.yol("11", "dosya")).read() == open(__file__, "rb").read()
def _dvr(**b):                                         # değişmeyen duvar kağıdı yeniden inmez; değiştiyse eski parçaya eklenmez
    q = urllib.request.Request(URL + _dv.yol("11", "dosya"), headers={k.replace("_", "-"): v for k, v in b.items()})
    try: a = urllib.request.urlopen(q)
    except urllib.error.HTTPError as e: a = e
    return a.status, a.headers["ETag"], len(a.read())
_boy, _et = _os.path.getsize(__file__), _dvr()[1]
assert _dvr(If_None_Match=_et) == (304, _et, 0) and _dvr(If_None_Match='"eski"')[::2] == (200, _boy)
assert _dvr(Range="bytes=0-9")[::2] == _dvr(Range="bytes=0-9", If_Range=_et)[::2] == (206, 10) and _dvr(Range="bytes=0-9", If_Range='"eski"')[::2] == (200, _boy)
for yol in ("/duvar/x/11/dosya", "/duvar/11/dosya", _dv.yol("12", "dosya"), _dv.yol("11", "onizleme"), "/fontlar/yok.ttf"):
    assert ist(yol, yontem="GET")[0] == 404, yol
_fd = tempfile.mkdtemp(prefix="rgb_font_"); _os.makedirs(_os.path.join(_fd, "arayuz", "fontlar"))
open(_os.path.join(_fd, "arayuz", "fontlar", "A b.ttf"), "wb").write(b"yazi")
_eski, _tf.APP_DIR, _tf.eklenenler = (_tf.APP_DIR, _tf.eklenenler), _fd, lambda: {"A b": "fontlar/A%20b.ttf"}
assert urllib.request.urlopen(URL + "/fontlar/A%20b.ttf").read() == b"yazi"
_tf.APP_DIR, _tf.eklenenler = _eski

# --- anahtar
assert ist("/api/guc", [True])[0] == 401
assert ist("/api/guc", [True], "uydurma")[0] == 401

# --- eşleşme kodu
assert ist("/esles", {"kod": "123456"})[0] == 403
kod = t.kod_uret()
assert len(kod) == 6 and kod.isdigit()
yanlis = "000000" if kod != "000000" else "111111"
for _ in range(5):
    assert ist("/esles", {"kod": yanlis})[0] == 403
assert ist("/esles", {"kod": kod})[0] == 403          # 5 yanlıştan sonra iptal

kod = t.kod_uret()
c, j = ist("/esles", {"kod": kod, "ad": "Telefon"})
assert c == 200 and len(j["anahtar"]) >= 40
A = j["anahtar"]
assert s["phone_tokens"] == [{"ad": "Telefon", "ozet": hashlib.sha256(A.encode()).hexdigest()}]
assert A not in json.dumps(s) and olaylar["kaydet"] == 1
assert ist("/esles", {"kod": kod})[0] == 403          # tek kullanımlık

kod = t.kod_uret()
t._kod_bitis = 0
assert ist("/esles", {"kod": kod})[0] == 403          # süre doldu
kod = t.kod_uret()
assert ist("/esles", {"kod": "é"})[0] == 403 and t._kod_deneme == 1      # ASCII dışı kod: sayılan yanlış deneme
t.durdur()
assert t._kod is None                                  # kapatıp açınca eski kod geçmez
assert t.baslat() is None
URL = f"http://127.0.0.1:{t.port}"
assert ist("/esles", {"kod": kod})[0] == 403

# --- api
assert ist("/api/guc", [False], A) == (200, False)
_b = _zaman.time()
while not olaylar["degisti"] and _zaman.time() - _b < 2: _zaman.sleep(0.01)      # sunucu önce yanıtlar, sonra haber verir
assert olaylar["degisti"] == 1
assert ist("/api/durum", None, A)[0] == 200 and olaylar["degisti"] == 1
while "basinda" not in olaylar and _zaman.time() - _b < 4: _zaman.sleep(0.01)
assert olaylar["basinda"] == 1            # ışık komutu "başında" sayılır (yokluk.py), yoklama sayılmaz
assert _tm.ISIK <= _tm.DEGISTIREN
assert ist("/api/sistem", [], A)[0] == 403
assert ist("/api/_cik", [], A)[0] == 403
c, j = ist("/api/mod_uygula", ["x"], A)
assert c == 500 and "hata" in j
assert ist("/api/durum", [], A)[0] == 200
assert ist("/api/guc", {"a": 1}, A)[0] == 400
assert ist("/api/guc", b"x" * 70000, A)[0] == 413
assert ist("/api/guc", [1, 2, 3], A)[0] == 500

_n = olaylar["degisti"]; assert ist("/api/girdi", [[["g", 1, 2]]], A) == (200, [["g", 1, 2]]) and olaylar["degisti"] == _n     # fare: PC sayfası yenilenmez
assert ist("/api/girdi", [[]])[0] == 401

# --- değişmeyen veri yeniden gitmez, yazı sıkışık gider (14.26)
import gzip
def _bas(yol, govde=None, **b):
    q = urllib.request.Request(URL + yol, data=govde, headers={k.replace("_", "-"): v for k, v in b.items()})
    try: a = urllib.request.urlopen(q)
    except urllib.error.HTTPError as e: a = e
    return a.status, a.headers, a.read()
_c, _h, _v = _bas("/api/durum", b"[]", X_Anahtar=A); assert _c == 200 and json.loads(_v) == {"guc": True}
assert _bas("/api/durum", b"[]", X_Anahtar=A, X_Imza=_h["X-Imza"])[::2] == (204, b"") and _bas("/api/durum", b"[]", X_Anahtar=A, X_Imza="eski")[0] == 200
assert _bas("/api/durum", b"[]", X_Imza=_h["X-Imza"])[0] == 401
# --- bir yoklama turu tek istekte: parçalar kendi yöntemlerinden, biri hata verir ya da gecikirse ötekiler yine gelir
assert set(K._PARCALAR) | {"tel_yokla"} <= _tm.IZINLI - _tm.DEGISTIREN
_ty = lambda *a: ist("/api/tel_yokla", list(a), A)
_b = _zaman.time(); _c, _v = _ty(dict.fromkeys(K._PARCALAR, ""), "k7"); assert _c == 200 and _zaman.time() - _b < 3 and list(_v) == list(K._PARCALAR)      # fan 5 sn sürer
assert _v["durum"][1] == {"guc": True} and _v["isiklar"][1] == {"mod": 1} and _v["calan"][1] == {"elde": "k7"} and _v["fan"] == {"gec": True}
assert _v["ses_durum"] == {"hata": "ses kapalı"} and "zero" in _v["tel_tuslar"]["hata"] and "hata" in _v["tel_anahtarlar"]
_dur_fan.set(); _im = {"durum": _v["durum"][0], "isiklar": "eski"}; assert _ty(_im)[1] == {"durum": None, "isiklar": _v["isiklar"]} and _ty({"fan": ""})[1]["fan"][1] == {}
# yalnızca sabit listedekiler: bilinmeyen ad, yanlış tür ve uzun liste atlanır, hiçbir yöntem çağrılmaz
_cagri = []; K.sistem = lambda s: _cagri.append(1)
for _x in ({"sistem": "", "_cik": "", "guc": "", "tel_yokla": "", "__class__": ""}, ["durum"], "durum", None, 5, {str(i): "" for i in range(5000)}): assert _ty(_x) == (200, {}), str(_x)[:50]
assert not _cagri and _ty({"durum": ["x"]}, {"a": 1})[1]["durum"][1] == {"guc": True} and ist("/api/tel_yokla", [{"durum": ""}])[0] == 401
_g = json.dumps([_im]).encode(); _h = _bas("/api/tel_yokla", _g, X_Anahtar=A)[1]; assert _bas("/api/tel_yokla", _g, X_Anahtar=A, X_Imza=_h["X-Imza"])[::2] == (204, b"")
for yol in ("/telefon.js", "/", "/stil.css"):
    _c, _h, _duz = _bas(yol); _c2, _h2, _sik = _bas(yol, Accept_Encoding="gzip")
    assert "Content-Encoding" not in _h and _h2["Content-Encoding"] == "gzip" and gzip.decompress(_sik) == _duz and len(_sik) < len(_duz)
    assert "no-cache" in _h["Cache-Control"] and _bas(yol, If_None_Match="W/" + _h["ETag"])[::2] == (304, b"") and _bas(yol, If_None_Match='"eski"')[0] == 200
assert "Content-Encoding" not in _bas("/rgb-studio.apk", Accept_Encoding="gzip")[1]

# --- evde bağlantı açık kalır: istekler, boş yanıtlar ve duvar kağıdı aynı bağlantıdan gider
import http.client
def _acik_ist(c, yol, govde=None, **b):
    c.request("POST" if govde else "GET", yol, govde, {k.replace("_", "-"): v for k, v in b.items()})
    a = c.getresponse(); return a.status, a.read(), a.headers
_c = http.client.HTTPConnection("127.0.0.1", t.port, timeout=5); _c.connect(); _soket = _c.sock
_im = _acik_ist(_c, "/api/durum", b"[]", X_Anahtar=A)[2]["X-Imza"]
assert _acik_ist(_c, "/api/durum", b"[]", X_Anahtar=A, X_Imza=_im)[:2] == (204, b"")
assert _acik_ist(_c, _dv.yol("11", "dosya"), If_None_Match=_et)[0] == 304 and _acik_ist(_c, "/telefon.js")[0] == 200
assert _acik_ist(_c, "/api/durum", b"[]", X_Anahtar=A)[0] == 200 and _c.sock is _soket
# okunmayan gövde sonraki istek sanılmaz: bağlantı kapanır
for _bas_ in (f"POST /api/guc HTTP/1.1\r\nContent-Length: 32", "GET /telefon.css HTTP/1.1\r\nContent-Length: 32", f"POST /api/durum HTTP/1.1\r\nX-Anahtar: {A}\r\nTransfer-Encoding: chunked"):
    _k = socket.create_connection(("127.0.0.1", t.port), timeout=5)
    _k.sendall(_bas_.encode() + b"\r\n\r\nGET /adres HTTP/1.1\r\nHost: x\r\n\r\n"); _y = b""
    try:
        while _p := _k.recv(65536): _y += _p
    except ConnectionError: pass
    assert _y.count(b"HTTP/1.1 ") == 1, _y[:300]
# kapatılan kumanda açık kalan bağlantıya da yanıt vermez; telefon bağlıyken aynı numarayla yeniden açılır
t.durdur()
try: _acik_ist(_c, "/api/durum", b"[]", X_Anahtar=A); assert False
except (http.client.HTTPException, ConnectionError): pass
_c = http.client.HTTPConnection("127.0.0.1", t.port, timeout=5)
assert t.baslat() is None and _acik_ist(_c, "/adres")[0] == 200
t.durdur(); assert t.baslat() is None and ist("/api/durum", [], A)[0] == 200; _c.close()

# --- fare kanalı (14.23, WebSocket): ilk ileti anahtar, sonrakiler olay listesi; yalnızca hata yanıtlanır
import base64, socket, struct
def cerceve(veri, tur=1):
    v = json.dumps(veri).encode(); n = len(v)
    return bytes([0x80 | tur]) + (bytes([0x80 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n)) + b"abcd" + bytes(b ^ b"abcd"[i % 4] for i, b in enumerate(v))
def kanal(port=None):
    k = socket.create_connection(("127.0.0.1", port or t.port), timeout=5)
    k.sendall(b"GET /girdi HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n\r\n")
    bas = b""
    while b"\r\n\r\n" not in bas: bas += k.recv(1)
    return k, bas
def kapandi(k):
    try: return k.recv(1) == b""
    except ConnectionError: return True
_gelen, _eski_girdi = [], K.girdi
def _girdi(s, o):
    if o == "izin": raise PermissionError("izin yok")
    _gelen.append(o)
K.girdi = _girdi
_k, _b = kanal(); assert _b.startswith(b"HTTP/1.1 101") and b"s3pPLMBiTxaQ9kYGzzhZRbK+xOo=" in _b      # RFC 6455 örneği
_uzun = [["y", "x" * 300]]
_k.sendall(cerceve(A) + cerceve([["g", 1, 2]]) + cerceve(_uzun) + cerceve("izin"))      # izin hatası bağlantıyı koparmaz
_y = _k.recv(2); assert _y[0] == 0x81 and json.loads(_k.recv(_y[1])) == {"hata": "izin yok"} and _gelen == [[["g", 1, 2]], _uzun]
_yedek = s["phone_tokens"]; s["phone_tokens"] = []; _k.sendall(cerceve([["g", 9, 9]])); assert kapandi(_k)      # unutulan telefon açık kanaldan da süremez
s["phone_tokens"] = _yedek
_k, _ = kanal(); _k.sendall(cerceve(A)); t.acik = False; _k.sendall(cerceve([["g", 9, 9]])); assert kapandi(_k); t.acik = True      # kumanda kapatıldı
for _ham in (cerceve("yanlis") + cerceve([["g", 9, 9]]), cerceve(A) + b"\x81\x02[]", cerceve(A) + b"\x81\xff" + b"\xff" * 8, cerceve(A) + cerceve([], 8)):      # yanlış anahtar, maskesiz, aşırı uzun, kapanış
    _k, _ = kanal(); _k.sendall(_ham); assert kapandi(_k)
assert len(_gelen) == 2 and ist("/girdi", yontem="GET")[0] == 404
K.girdi = _eski_girdi

# --- telefon kamerası: kareler çevrilir, tek telefon yayınlar, unutulan / durdurulan telefonun bağlantısı düşer
import io, threading, time as _z
import numpy as np
from PIL import Image
from studio import kamera as km
def _jpeg(im):
    o = io.BytesIO(); im.save(o, "JPEG", quality=95); return o.getvalue()
_im = Image.new("RGB", (1280, 720), "white"); _im.paste("black", (0, 0, 640, 720))      # solu siyah
_h = np.zeros(km.KARE, np.uint8)
def _y(jpeg, donus):
    km.nv12(jpeg, donus, _h); return _h[:1280 * 720].reshape(720, 1280)
assert [int(_y(_jpeg(_im), 0)[360, x]) for x in (5, 1270)] == [16, 235] and [int(_y(_jpeg(_im), 2)[360, x]) for x in (5, 1270)] == [235, 16]
assert [int(_y(_jpeg(_im), 1)[y, 640]) for y in (5, 715)] == [16, 235] and [int(_y(_jpeg(_im), 3)[y, 640]) for y in (5, 715)] == [235, 16]
assert _y(_jpeg(Image.new("RGB", (720, 1280), "white")), 0)[360, [5, 640, 1270]].tolist() == [16, 235, 16]      # dik kare: yanlar siyah
_im = _im.resize((960, 540))                            # dik başlayan yayın (Kamera.java boyut): aynı yere, aynı büyüklükte oturur; sonradan yatırılırsa bütün kareyi doldurur
assert [int(_y(_jpeg(_im), 1)[y, 640]) for y in (5, 715)] == [16, 235] and _y(_jpeg(_im), 1)[715, [430, 445, 835, 850]].tolist() == [16, 235, 235, 16]
assert [int(_y(_jpeg(_im), 0)[y, x]) for y, x in ((5, 5), (715, 1270))] == [16, 235]
km.nv12(_jpeg(Image.new("RGB", (640, 480), (255, 0, 0))), 0, _h)
assert abs(int(_h[360 * 1280 + 640]) - 81) < 4 and np.abs(_h[1280 * 720:].reshape(360, 640, 2)[180, 320].astype(int) - (90, 240)).max() < 4
for bozuk in (b"x", _jpeg(Image.new("RGB", (4000, 10)))):
    try:
        km.nv12(bozuk, 0, _h); assert False
    except (OSError, ValueError):
        pass

class _SahteBellek:
    def __init__(s): s.kareler = []
    izleniyor = lambda s: True
    yaz = lambda s, j, d=0: s.kareler.append((j, d))
    kapat = lambda s: None
_bel = _SahteBellek()
class _Kam(km.Kamera):
    acik = True
_kam = _Kam(lambda: _bel); K._kamera = _kam
_kam._bak(); assert len(_bel.kareler) == 1 and not _kam.yayin; _kam._bak(); assert len(_bel.kareler) == 1      # "Kamera kapalı" bir kez yazılır
def _yayin(anahtar, port=None):
    k = socket.create_connection(("127.0.0.1", port or t.port), 5); f = k.makefile("rb")
    k.sendall(f"POST /kamera HTTP/1.1\r\nHost: x\r\nX-Anahtar: {anahtar}\r\n\r\n".encode())
    kod = int(f.readline().split()[1])
    while f.readline() not in (b"\r\n", b""): pass
    return k, f, kod
def _kare(k, f, j, d=0):
    k.sendall(len(j).to_bytes(4, "big") + bytes([d]) + j); return f.read(1)
def _bekle(ne):
    son = _z.time() + 5
    while not ne():
        assert _z.time() < son; _z.sleep(.01)
assert _yayin("yanlis")[2] == 401
s["phone_tokens"] = [*s["phone_tokens"], {"ad": "İkinci", "ozet": hashlib.sha256(b"ikinci").hexdigest()}]
_k1, _f1, _kod = _yayin(A); assert _kod == 200 and _kam.yayin == "Telefon"
assert _kare(_k1, _f1, b"abc", 3) == b"\1"; _bekle(lambda: _bel.kareler[-1] == (b"abc", 3))
_dur = threading.Event(); _bel.yaz = lambda j, d=0: _dur.wait(5)
assert _kare(_k1, _f1, b"yavas") == b"\1" and not _dur.is_set(); _dur.set(); del _bel.yaz      # onay, karenin çözülmesini beklemez
_k2, _f2, _kod = _yayin("ikinci"); assert _kod == 409 and '"Telefon"' in json.loads(_f2.read())["hata"] and _kam.yayin == "Telefon"
_k3, _f3, _kod = _yayin(A); assert _kod == 200 and _f1.read(1) == b"" and _kare(_k3, _f3, b"d") == b"\1"      # aynı telefon yeniden bağlandı: eskisi düşer
_kam.kes(); assert _f3.read(1) == b""; _bekle(lambda: not _kam.yayin)
_k4, _f4, _kod = _yayin("ikinci"); assert _kod == 200
_k4.sendall((km.KARE * 9).to_bytes(4, "big") + b"\0"); assert _f4.read(1) == b""                               # aşırı kare okunmaz
_bekle(lambda: not _kam.yayin)
_k5, _f5, _kod = _yayin("ikinci"); t.unut("İkinci")
try: _kare(_k5, _f5, b"e"); assert _f5.read(1) == b""         # unutulan telefon en çok bir kare daha yollar
except ConnectionError: pass                           # sunucu ilk kareyi beklemeden kapattı
_bekle(lambda: not _kam.yayin)
for _x in (_k1, _k2, _k3, _k4, _k5): _x.close()

# Windows'taki kamera: açılamazsa yeniden denenir, durunca listede kalır ama son kare "Kamera kapalı" olur; yalnızca kaldırınca silinir
import contextlib
from unittest import mock
_cagri, _bozuk = [], [1]
@contextlib.contextmanager
def _sahte_sanal(): yield "cam"
def _sahte_com(cam, no, *a):
    _cagri.append(no)
    if no == 36 and _bozuk: _bozuk.pop(); raise OSError("geçici")
_b2, _log = _SahteBellek(), []
with mock.patch.multiple(km, _sanal=_sahte_sanal, _com_call=_sahte_com, kurulu=lambda: True, YENIDEN=.05, write_log=lambda *a: _log.append(a)):
    _k6 = km.Kamera(lambda: _b2); _k6.baslat(); _bekle(lambda: _k6.acik and _b2.kareler)
    assert _cagri == [36, 36] and not _k6.hata and len(_log) == 1, (_cagri, _k6.hata, _log)
    _kes = lambda: None
    assert _k6.al("Telefon", _kes) == ""; _k6.kare(_kes, b"yuz", 0); assert _b2.kareler[-1] == (b"yuz", 0)
    _k6.durdur(); assert not _k6.acik and _b2.kareler[-1][0] == km.kapali_resmi() and 38 not in _cagri
    _k6.kare(_kes, b"gec", 0); assert _b2.kareler[-1][0] != b"gec"
    with mock.patch.object(km, "betik_calistir", lambda b, adim: _cagri.append(adim) or ""):
        km.calistir("kur"); km.calistir("kaldir")
    assert _cagri[2:] == ["kur", 38, "kaldir"], _cagri

# --- ek ekran: yayın sürecinin kareleri, tek telefon, geride kalınca atlama, dokunma, kopunca ekran kapanır
from studio import ek_ekran as ek, kopru_telefon as kt
from studio import ekran_yayin as ey, fare as fare_mod
_akis = lambda *k: io.BytesIO(b"".join(len(v).to_bytes(4, "big") + bytes([a]) + v for v, a in k))
_iki = [(b"ab" * 9, True), (b"c", False)]
assert list(ek.kareleri_oku(_akis(*_iki).read)) == _iki and not list(ek.kareleri_oku(io.BytesIO(b"").read))
assert list(ek.kareleri_oku(io.BytesIO(_akis(*_iki, _iki[0]).getvalue()[:-1]).read)) == _iki                 # yarım kare verilmez
_n = lambda *t: b"".join(b"\0\0\1" + bytes([0x60 | x]) + b"xx" for x in t)
assert [ey.bak(_n(*t)) for t in ((9, 7, 8, 5), (9, 5, 7), (6, 1), (7, 8), ())] == [(True, True), (True, False), (False, False), (False, True), (False, False)]
# kare döngüsü sahte saatle: ekran `degisim` anlarında değişir; dönüş: her karenin (zamanı, yeni görüntü mü)
def _yayin(degisim, bitis, ana=(), takil=None):
    an, kalan, giden = [10.0], sorted(10 + x for x in degisim), []
    class Y:
        def nv12(self, yeni): return yeni
        def bekle_oku(self, ms):
            assert ms > 0
            var = bool(kalan) and kalan[0] <= an[0] + ms / 1000
            an[0] = max(an[0], kalan[0]) if var else an[0] + ms / 1000
            while kalan and kalan[0] <= an[0]: kalan.pop(0)
            return var
    class K_:
        no = ana_no = 0
        def ver(self, yeni):
            if an[0] - 10 > bitis: raise OSError("bitti")
            giden.append((an[0] - 10, yeni)); self.no += 1
            if self.no in ana: self.ana_no = self.no
            if self.no == takil: an[0] += .5
    try: ey.surdur(Y(), K_(), 60, lambda: an[0])
    except OSError: pass
    return giden
_ara = lambda g: [b - a for (a, _), (b, _) in zip(g, g[1:])]
assert ey.bekleme(5, 5, True, 64) == 1 / 64 and ey.bekleme(5, 5, False, 50) == ey.DURGUN_SN == .25 and ey.bekleme(5.5, 5, False, 50) < 0
_g = _yayin([], 11); _d = _ara([x for x in _g if x[0] > 1.5])
assert 58 <= sum(x < 1 for x, _ in _g) <= 61 and [y for _, y in _g] == [True] + [False] * (len(_g) - 1)      # açılışta 1 sn tam hız
assert len(_d) > 30 and .24 < min(_d) and max(_d) < .256, (min(_d), max(_d))                                 # sonra saniyede 4
_g = [x for x in _yayin([5.1], 6) if 5.05 < x[0] < 5.9]                                                    # durgunken tek değişiklik: hemen gider, ardından 3 kare
assert abs(_g[0][0] - 5.1) < 1e-6 and [y for _, y in _g[:5]] == [True] + [False] * 4, _g
assert all(.012 < x < .019 for x in _ara(_g[:4])) and _ara(_g)[3] > .24, _ara(_g)
for _hz in (60, 240):                                                                                       # sürekli değişen ekran: 60'ı geçmez, 60'ın altına da düşmez
    _g = _yayin([i / _hz for i in range(1, _hz * 5)], 4.9); assert 285 <= len(_g) <= 296 and min(_ara(_g)) > .012, (_hz, len(_g), min(_ara(_g)))
_g = _yayin([i / 60 for i in range(1, 300)], 4.9, takil=100); _d = _ara(_g)
assert _d[99] >= .5 and all(x > .012 for x in _d[100:]), _d[98:104]                                          # geride kaldı: kareler art arda gitmez
_g = _yayin([], 6, ana=(65,)); assert sum(x > 1.2 for x, _ in _g) > 60                                       # aradaki anahtar kare de 1 sn tam hızla netleşir
if sys.platform == "win32" and not _os.environ.get("CI"):       # gerçek yakalama ve kodlama (GitHub'ın sunucusunda ekran kartı yok): ana ekrandan birkaç kare
    _gr = ek.EkEkran(); _yer, ek.yer = ek.yer, lambda: fare_mod.ekranlar()[0]
    _gk = _gr._yakala(); _kr = [next(_gk) for _ in range(30)]; _gk.close(); ek.yer = _yer
    assert _gr._surec.poll() is not None and [a for _, a in _kr] == [True] + [False] * 29 and ey.bak(_kr[0][0]) == (True, True)
assert ek.boyut(1080, 2400) == ek.boyut(2400, 1080) == (1600, 720) and ek.boyut(1440, 3088)[0] % 8 == 0
for _x in ((0, 0), (5, 9000), (100000, 1080)):
    try:
        ek.boyut(*_x); assert False, _x
    except ValueError: pass

_ekran, _girdi = [], []
ek.kurulu = lambda: True; ek.ekrani_ac = lambda en, boy: _ekran.append((en, boy)) or ""; ek.ekrani_kapat = lambda: _ekran.append("kapat")
ek.yer = lambda: (2560, 0, 4160, 720)
class _Ek(ek.EkEkran):
    tur = 0
    def _yakala(self):
        self.tur += 1
        for i in range(10 ** 6):
            _z.sleep(.001); yield b"%d" % (self.tur * 10 ** 6 + i), not i
_ek = K._ek_ekran = _Ek()
K._fare_izni = lambda s: None; K.girdi = lambda s, o: _girdi.append(o)
K._ek_ekran_girdi = kt.KopruTelefon._ek_ekran_girdi
_bas = []
def _ekrana(anahtar, boyut="en=1080&boy=2400", port=None):
    k = socket.create_connection(("127.0.0.1", port or t.port), 10); f = k.makefile("rb")
    k.sendall(f"POST /ekran?{boyut} HTTP/1.1\r\nHost: x\r\nX-Anahtar: {anahtar}\r\n\r\n".encode())
    kod = int(f.readline().split()[1])
    _bas.clear()
    while (x := f.readline()) not in (b"\r\n", b""): _bas.append(x.decode("ascii"))
    return k, f, kod
def _paket(f):
    b = f.read(5); return b[4], f.read(int.from_bytes(b[:4], "big"))
s["phone_tokens"] = [*s["phone_tokens"], {"ad": "Üçüncü", "ozet": hashlib.sha256(b"ucuncu").hexdigest()}]
assert _ekrana("yanlis")[2] == 401 and _ekrana(A, "en=1080")[2] == _ekrana(A, "en=5&boy=5")[2] == 400 and not _ekran
_k1, _f1, _kod = _ekrana(A); assert _kod == 200 and _ek.yayin == "Telefon" and _ekran == [(1600, 720)]
_yz = json.loads(next(x for x in _bas if x.startswith("X-Tuslar: "))[10:]); assert sum(map(len, _bas)) < 8192      # EkEkran.java başlığın bu kadarını okur
if sys.platform == "win32":
    assert len(_yz) == 48 and _yz["sc:02"][0] == "1" and all(len(v) == 3 and all(len(c) < 2 for c in v) for v in _yz.values()), _yz
    # Klavye.java'da yazısı olmayan her tuşun yazısı bilgisayardan gelir, gönderdiği her kod geçerlidir
    from studio.tuslar import combo_codes
    _jk = re.findall(r'"(sc:[0-9A-F]+)", [\d.]+f, (null|")', open(_os.path.join(_KOK, "android/src/com/rgbstudio/kumanda/Klavye.java"), encoding="utf-8").read())
    assert {c for c, y in _jk if y == "null"} == set(_yz) and all(combo_codes(c) for c, _ in _jk), set(_yz) ^ {c for c, y in _jk if y == "null"}
_no = [int(_paket(_f1)[1]) for _ in range(ek.SINIR + 1)]; assert _no == list(range(10 ** 6, 10 ** 6 + ek.SINIR + 1))
_z.sleep(.2); assert _ek.tur == 1; _k1.sendall(b"\0\0" * len(_no))                      # telefon geride kaldı, sonra yetişti
_sonra = int(_paket(_f1)[1]); assert _sonra == 2 * 10 ** 6, _sonra      # aradaki kareler gitmez, yeni yakalamanın anahtar karesinden sürer
def _dokun(k, o): h = json.dumps(o).encode(); k.sendall(len(h).to_bytes(2, "big") + h)
_dokun(_k1, [["p", 0, 0], ["b", "mouse:left", True], ["p", 65535, 99999]]); _bekle(lambda: _girdi)
assert _girdi == [[["m", 2560, 0], ["b", "mouse:left", True], ["m", 4159, 719]]], _girdi
_yr, ek.yer = ek.yer, lambda: _yc.append(1) or (_yr() if len(_yc) > 1 else None)      # monitörün yeri 1 sn saklanır; bulunamadıysa saklanmaz
_yc = []; _ek._yer = None; assert [_ek.kutu() for _ in range(4)] == [None] + [_yr()] * 3 and len(_yc) == 2
_ek._yer = _ek._yer[0] - 1.1, (0, 0, 1, 1); assert _ek.kutu() == _yr() and len(_yc) == 3; ek.yer = _yr
def _izinsiz(s): raise PermissionError("izin yok")
K._fare_izni = _izinsiz; _dokun(_k1, [["p", 1, 1]]); _dokun(_k1, [["p", 2, 2]]); _k1.sendall(b"\0\0" * 5); _yazi = []
for _ in range(20):
    _tur, _v = _paket(_f1); _yazi += [_v] * _tur; _k1.sendall(b"\0\0")
assert _yazi == [b"izin yok"] and len(_girdi) == 1                    # yazı bir kez gider, dokunuş uygulanmaz
_k2, _f2, _kod = _ekrana("ucuncu"); assert _kod == 409 and '"Telefon"' in json.loads(_f2.read())["hata"]
_k3, _f3, _kod = _ekrana(A); assert _kod == 200 and _ekran == [(1600, 720), "kapat", (1600, 720)]      # aynı telefon: önce eskisi kapanır
_ek.kutu(); assert _ek._yer; _k3.close(); _f3.close(); _bekle(lambda: not _ek.yayin); assert _ekran[-1] == "kapat" and not _ek._yer
_k4, _f4, _kod = _ekrana("ucuncu"); t.unut("Üçüncü"); _bekle(lambda: not _ek.yayin); assert _kod == 200 and _ekran[-1] == "kapat"
_k5, _f5, _kod = _ekrana(A); _ek.durdur(); assert _kod == 200 and not _ek.yayin and _ekran[-1] == "kapat"      # program kapanırken ekran kapanmış olur
ek.ekrani_ac = lambda en, boy: "açılmadı"
_k6, _f6, _kod = _ekrana(A); assert _kod == 409 and json.loads(_f6.read()) == {"hata": "açılmadı"} and not _ek.yayin
for _x in (_k1, _k2, _k4, _k5, _k6): _x.close()
K.girdi = _eski_girdi

# --- bozuk istekler: yanıt gelir, sunucu ayakta kalır
def ham_ist(yol, baslik, govde=b"", anahtar=None):
    k = socket.create_connection(("127.0.0.1", t.port), timeout=15)
    ek = f"X-Anahtar: {anahtar}\r\n" if anahtar else ""
    k.sendall(f"POST {yol} HTTP/1.0\r\n{ek}{baslik}\r\n".encode() + govde)
    ilk = b""
    while b"\r\n" not in ilk:
        p = k.recv(1024)
        if not p:
            break
        ilk += p
    k.close()
    return int(ilk.split()[1])
for yol, ak in (("/api/guc", A), ("/esles", None)):
    assert ham_ist(yol, "Content-Length: abc\r\n", anahtar=ak) == 400, yol
    assert ham_ist(yol, "Content-Length: -1\r\n", anahtar=ak) == 400, yol
    for govde in (b"[" * 60000, b"yok bu json degil"):
        assert ham_ist(yol, f"Content-Length: {len(govde)}\r\n", govde, ak) in (400, 403), yol
assert ham_ist("/api/guc", "Content-Length: 5\r\n", b"[[[[[", A) == 400
assert ham_ist("/api/guc", "Content-Length: 70000\r\n", b"x" * 70000, A) == 413
assert ist("/api/durum", [], A)[0] == 200

# --- ad değiştirme (13.20): anahtar geçerli kalır, aynı ad iki kez olmaz; /adres bilgisayarı tanıtır
s["phone_tokens"].append({"ad": "Tablet", "ozet": "x"})
assert t.ad_degistir("Telefon", "Tablet") and t.ad_degistir("Telefon", "  ") is None and t.telefonlar() == ["Telefon", "Tablet"]
assert t.ad_degistir("Telefon", " Pixel ") is None and t.telefonlar() == ["Pixel", "Tablet"] and ist("/api/durum", [], A)[0] == 200
K.guc = lambda s, a: t.arayan.ad
assert ist("/api/guc", [True], A)[1] == "Pixel"      # köprü hangi telefonun sorduğunu bilir (ızgara telefona göre)
K.guc = lambda s, a: bool(a)
t.ad_degistir("Pixel", "Telefon"); t.unut("Tablet")
from studio import telefon as _tm
import re
_c, _j = ist("/adres", yontem="GET")                   # uygulama bilgisayarı bununla tanır ve uyandırır (13.21)
assert _c == 200 and _j["ad"] == _tm.socket.gethostname() and re.fullmatch(r"(([0-9A-F]{2}:){5}[0-9A-F]{2})?", _j["mac"]), _j
assert all(r.ozel_ag(a) for a in _tm.adresler())       # 13.21: ".local" adı telefonda açılmıyordu, yalnızca IP
# güvenlik duvarı: ev ağı "Genel" işaretliyken de geçer ama yalnızca aynı yerel ağdan
_kom, _run, _plat = [], _tm.subprocess.run, _tm.sys.platform
_tm.subprocess.run = lambda k, **a: _kom.append(k) or _tm.subprocess.CompletedProcess(k, 0)
if _plat == "win32":
    assert _tm.guvenlik_duvari(True) and len(_kom) == 3 and all("profile=any" in x and "remoteip=localsubnet" in x for x in _kom[1:])
_tm.subprocess.run = _run
# sunulan uygulamanın sürümü: sayfa ile APK aynı numarayı taşır
_man = open(_os.path.join(_KOK, "android", "AndroidManifest.xml"), encoding="utf-8").read()
assert re.search(r'versionCode="(\d+)"', _man)[1] == re.search(r"KABUK_SURUM = (\d+)", _oku("telefon.js"))[1]
assert re.search(r'versionName="([\d.]+)"', _man)[1] == (lambda k: f"2.{k - 3}" if k < 24 else f"3.{k - 24:02}")(int(re.search(r'versionCode="(\d+)"', _man)[1]))   # telefon.js surumDenetle adı böyle türetir
# birden fazla bilgisayar (2.5): açılış ekranının kendi kodu, sahte Kabuk ve iki bilgisayarla (Node ile)
_DENE = r"""
const fs = require("fs"), vm = require("vm"), esit = require("assert").deepStrictEqual;
const kod = fs.readFileSync(process.argv[1], "utf8").match(/<script>([\s\S]*)<\/script>/)[1];
const kayit = {}, A = { ad: "A", mac: "M1", ip: "10.0.0.1" }, B = { ad: "B", mac: "M2", ip: "10.0.0.2" };
let gidilen, aranan, og, c, an = 1e6;
const oge = () => ({ dataset: {}, style: { setProperty() {} }, cocuk: [], append() {}, replaceChildren(...c) { this.cocuk = c; } });
let davet = "", yanit = [], bekle, dinle, yavas;
function ac(liste, sec) {              // uygulama açılır, ağda liste bulunur -> düğmeler
  gidilen = aranan = null; og = {};
  if (sec) kayit.sec = "1";
  dinle = {}; yavas = false;
  c = vm.createContext({ setTimeout: (f, ms) => { bekle = ms; }, clearTimeout() {}, Date: { now: () => an }, halkaKur: () => ({ yaz(d) { og.halka = d; }, yavasla(a) { yavas = a; } }), document: { hidden: false, documentElement: oge(), addEventListener(ad, f) { dinle[ad] = f; },
    getElementById: k => og[k] ??= oge(), createElement: oge },
    Kabuk: { oku: k => kayit[k] || "", yaz: (k, d) => { kayit[k] = d; }, bul: (...x) => { aranan = x; }, git: ip => { gidilen = ip; }, basaDon: () => { gidilen = "bas"; }, davet: () => davet, davetYanit: e => yanit.push(e) }, location: { hash: "" } });
  vm.runInContext(kod, c); c.bulundu(liste);
  return og.liste?.cocuk;
}
const bas = (l, ad) => l.find(d => d.textContent === ad).onclick();
bas(ac([A, B]), "A"); esit(gidilen, A.ip); kayit.anahtar = "aa"; kayit.uzak = "ua"; kayit.son_kip = "ka";
ac([A, B]); esit([gidilen, aranan[1]], [A.ip, "A"]);                               // olağan açılış: kendiliğinden bağlanır
let l = ac([A, B], true); esit([gidilen, aranan[1], kayit.sec, og.ac.hidden], [null, "?", "", true]);      // değiştir: sorar
bas(l, "B"); esit([gidilen, kayit.anahtar, kayit.uzak, kayit.son_kip], [B.ip, "", "", ""]);     // A'nın anahtarı B'ye gitmez
kayit.anahtar = "bb"; bas(ac([A, B], true), "A"); esit([kayit.anahtar, kayit.uzak, kayit.son_kip], ["aa", "ua", "ka"]);      // geri dönüş: kod istemez
bas(ac([{ ...A, ip: "10.0.0.9" }], true), "B"); esit([gidilen, kayit.anahtar, JSON.parse(kayit.pc).mac], ["bas", "bb", "M2"]);      // kapalı olan da seçilir
l = ac([]); esit([gidilen, og.ac.hidden, l.map(d => d.textContent)], [null, false, ["A"]]);       // B kapalı: uyandırma B'yi, liste A'yı gösterir
bas(ac([{ ...B, ad: "Yeni" }]), "Yeni"); esit([kayit.anahtar, Object.keys(JSON.parse(kayit.pcler))], ["bb", ["A"]]);      // adı değişen bilgisayar
kayit.anahtar = ""; bas(ac([A], true), "A"); esit([kayit.anahtar, kayit.pcler], ["aa", "{}"]);     // eşleşmesi kalkan listede kalmaz
for (const k in kayit) delete kayit[k];                // ilk bağlanma: önce arar, sonra neye bakılacağını yazar; bulunan seçilir
ac([]); esit([og.halka, og.kontrol.hidden, og.secim.hidden], ["ara", true, true]);
an += 5000; c.bulundu([]); esit([og.halka, og.kontrol.hidden, og.secim.hidden, og.ara.className], ["yok", false, false, "ana"]);
c.bulundu([A]); esit([og.halka, og.kontrol.hidden, og.liste.cocuk.length, gidilen], ["bulundu", true, 1, null]);
c.document.getElementById("ip").focus = () => {}; og.elle.onclick(); c.bulundu([]); esit([og.form.hidden, og.secim.hidden, og.baslik.textContent], [false, true, "IP adresini yaz"]);      // yazarken ekran değişmez
c.ara(); og.ip.value = "10.0.0.2"; og.form.onsubmit({ preventDefault() {} });
c.bulundu([]); esit([og.halka, aranan[0]], ["ara", "10.0.0.2"]);      // süren eski aramanın yanıtı "bulunamadı" saydırmaz
c.bulundu([B]); esit(gidilen, B.ip);
// bulunamadıkça arama ve halka seyrekleşir; dokununca ya da ekrana dönünce hemen aranır ve hızlanır
const tur = ms => { an += ms; aranan = null; c.ara(); const soruldu = aranan !== null; c.bulundu([]); return [soruldu, bekle, yavas]; };
ac([]); esit([bekle, yavas], [1000, false]);
esit([tur(59000), tur(1000), tur(299000), tur(1000)], [[true, 1000, false], [true, 5000, true], [true, 5000, true], [true, 15000, true]]);
aranan = null; dinle.pointerdown(); esit([aranan !== null, yavas], [true, false]);
aranan = null; dinle.pointerdown(); c.ara(); esit(aranan, null);                     // süren arama varken ikincisi başlamaz
c.bulundu([]); esit([bekle, yavas], [1000, false]);
dinle.pointerdown(); esit(aranan, null);                                              // hızlıyken dokunuş sıradaki turu öne almaz
tur(400000); esit(yavas, true); c.document.hidden = true; bekle = 0; tur(1); esit(bekle, 0);      // arkadayken yeni tur kurulmaz
c.document.hidden = false; aranan = null; dinle.visibilitychange(); esit(aranan !== null, true); c.bulundu([]); esit([bekle, yavas], [1000, false]);
// ev dışında okutulan QR: sorulmadan aranmaz ve bağlanılmaz; eklenince eski bilgisayarın kaydı saklanır, olmazsa hiçbir şey değişmez
for (const k in kayit) delete kayit[k];
bas(ac([A], true), "A"); kayit.anahtar = "aa"; davet = "https://x.trycloudflare.com";
ac([A]); esit([gidilen, aranan, og.davet.hidden, og.secim.hidden, yanit], [null, null, false, true, []]);
og["davet-evet"].onclick(); esit([yanit, gidilen, og.davet.hidden], [[true], null, true]);
c.eslesti({ hata: "Kod yanlış" }); esit([gidilen, kayit.anahtar, JSON.parse(kayit.pc).ad, og.secim.hidden], [null, "aa", "A", false]);
ac([A]); og["davet-evet"].onclick(); c.eslesti({ ad: "C", mac: "M3", ip: davet, uzak: true, anahtar: "cc" });
esit([gidilen, kayit.anahtar, JSON.parse(kayit.pc), JSON.parse(kayit.pcler).A.anahtar], [davet, "cc", { ad: "C", mac: "M3", ip: "" }, "aa"]);
ac([A]); og["davet-hayir"].onclick(); esit([yanit.pop(), aranan !== null], [false, true]);
"""
import shutil, subprocess
if shutil.which("node"):
    _s = subprocess.run(["node", "-e", _DENE, _os.path.join(_KOK, "android", "assets", "index.html")], capture_output=True, text=True, encoding="utf-8")
    assert _s.returncode == 0, _s.stderr
    # kod ekranı: altıncı hanede yollar, yanlışta boşalır, doğruda anahtarı saklar ve kumandayı açar
    _DENE = r"""
const vm = require("vm"), esit = require("assert").deepStrictEqual;
const js = require("fs").readFileSync(process.argv[1], "utf8"), kod = js.slice(js.indexOf("// ---- eşleşme: 6 haneli kod"), js.indexOf("// ---- çizim ----"));
const og = {}, giden = [], uzak = process.argv[2] === "uzak"; let dogru = false, halka, anahtar = null, acildi = 0;
const oge = (o = {}) => Object.assign({ append() {}, setAttribute() {}, replaceChildren() {} }, o);
const c = vm.createContext({ $: k => og[k] ??= oge(), el: (e, o) => oge(o), document: { addEventListener(ad, f) { c.tusla = f; } }, ULASILMIYOR: "yok", desteYon() {},
  UZAK: uzak, android: true, location: { host: "x.trycloudflare.com" }, PC_DEGISIR: false, pcDegistir() {}, halkaKur: () => ({ yaz(d, n) { halka = [d, n]; } }), anahtarYaz: a => { anahtar = a; }, baslat: () => acildi++, setTimeout: f => f(),
  fetch: async (y, i) => { giden.push(JSON.parse(i.body).kod); return { ok: dogru, json: async () => dogru ? { anahtar: "k" } : { hata: "Kod yanlış" } }; } });
vm.runInContext(kod, c);
const yaz = (...t) => { for (const key of t) c.tusla({ key }); };
(async () => {
  if (uzak) {                            // ev dışı: elle kod yok; QR'daki kod önce uygulamaya önerilir, tarayıcıda istenince kullanılır
    c.davetEkrani("Ab-_567890123456"); yaz(..."123456");
    esit([og["kod-giris"].hidden, og.davet.hidden, og["davet-ac"].href, giden], [true, false, "intent://x.trycloudflare.com/Ab-_567890123456#Intent;scheme=rgbstudio;package=com.rgbstudio.kumanda;end", []]);
    dogru = true; og["davet-tarayici"].onclick(); await new Promise(setImmediate);
    return esit([giden, anahtar, acildi], [["Ab-_567890123456"], "k", 1]);
  }
  c.kodEkrani(); yaz("1", "2", "Backspace", "a", "3"); esit(halka, ["kod", 2]);
  c.kodEkrani(); esit(halka, ["kod", 2]);                                  // yoklama yeniden açarsa haneler kalır
  yaz("4", "5", "6", "7", "8"); esit(giden, ["134567"]);                   // yanıt beklerken basılan sayılmaz
  await new Promise(setImmediate); esit([halka, anahtar, acildi], [["yanlis", 0], null, 0]);
  dogru = true; yaz(..."987654"); await new Promise(setImmediate);
  esit([giden[1], halka[0], anahtar, acildi], ["987654", "bagli", "k", 1]);
})().catch(e => { console.error(e); process.exit(1); });
"""
    for _yer in ("ev", "uzak"):
        _s = subprocess.run(["node", "-e", _DENE, _os.path.join(_sd, "telefon.js"), _yer], capture_output=True, text=True, encoding="utf-8")
        assert _s.returncode == 0, _s.stderr
    # uygulamanın güncellemesi (2.7): yeni sürüm kendiliğinden bir kez, düğmeyle her seferinde sorulur; onaysız yüklenmez
    _DENE = r"""
const vm = require("vm"), esit = require("assert").deepStrictEqual;
const kod = require("fs").readFileSync(process.argv[1], "utf8").match(/async function surumDenetle[\s\S]*?\n}\r?\n/)[0];
const kayit = {}, og = {}; let sunulan = 10, evet = false, soru = 0, yukle = 0;
const c = vm.createContext({ AbortSignal, ULASILMIYOR: "yok", $: k => og[k] ??= { click() { yukle++; } }, pencere: async () => (soru++, evet),
  fetch: async () => { if (!sunulan) throw new Error(); return { text: async () => `const KABUK_SURUM = ${sunulan};` }; },
  KABUK: { surum: () => 10, oku: k => kayit[k] || "", yaz: (k, d) => { kayit[k] = d; } } });
vm.runInContext(kod, c);
(async () => {
  const dene = async (elle) => { await c.surumDenetle(elle); return [og["surum-yazi"].textContent, og["yeni-surum"].hidden, soru, yukle]; };
  esit(await dene(true), ["Sürüm 2.7 · güncel", true, 0, 0]);
  sunulan = 11; esit(await dene(), ["Sürüm 2.7 · yeni sürüm: 2.8", false, 1, 0]); esit((await dene())[2], 1);
  evet = true; esit((await dene(true)).slice(2), [2, 1]);
  sunulan = 24; esit((await dene()).slice(2), [3, 2]); esit((await dene())[0], "Sürüm 2.7 · yeni sürüm: 3.00");
  sunulan = 0; esit((await dene(true))[0], "yok");
  og["surum-yazi"].textContent = ""; esit((await dene())[0], "Sürüm 2.7");       // açılışta ulaşılamadı: yüklü sürüm yine yazar
})().catch(e => { console.error(e); process.exit(1); });
"""
    _s = subprocess.run(["node", "-e", _DENE, _os.path.join(_sd, "telefon.js")], capture_output=True, text=True, encoding="utf-8")
    assert _s.returncode == 0, _s.stderr

    # bilgisayar güncellenince açık kalan sayfa kendini bir kez yeniler; yarım iş ya da ek ekran varken bekler
    _DENE = r"""
const vm = require("vm"), esit = require("assert").deepStrictEqual;
const kod = require("fs").readFileSync(process.argv[1], "utf8").match(/let sayfaSurum[\s\S]*?\n}\r?\n/)[0];
let mesgul = null, yeni = 0;
const c = vm.createContext({ ekEkranAcik: false, document: { querySelector: () => mesgul }, location: { reload() { yeni++; } } });
vm.runInContext(kod, c);
const dene = (s) => { c.sayfaTazele(s); return yeni; };
esit([dene("14.90"), dene("14.90")], [0, 0]);
mesgul = {}; esit(dene("14.95"), 0); mesgul = null; c.ekEkranAcik = true; esit(dene("14.95"), 0);
c.ekEkranAcik = false; esit(dene("14.95"), 1);
"""
    _s = subprocess.run(["node", "-e", _DENE, _os.path.join(_sd, "telefon.js")], capture_output=True, text=True, encoding="utf-8")
    assert _s.returncode == 0, _s.stderr

    # ek ekran telefonu yan çevirir: altında tuş ızgarası açılmaz (ekranı karartırdı); bitince açılır, kapanma nedeni şeritte okunur
    _DENE = r"""
const vm = require("vm"), oku = require("fs").readFileSync, esit = require("assert").deepStrictEqual;
const bolum = (ad, bas, son) => { const s = oku(process.argv[1] + "/" + ad, "utf8"); const a = s.indexOf(bas), b = s.indexOf(son, a); if (a < 0 || b < 0) throw new Error(ad + ": bölüm yok: " + bas); return s.slice(a, b); };
const og = {}, serit = []; let acilan = 0;
const c = vm.createContext({ $: (k) => og[k] ??= { hidden: k === "kod-ekran", classList: { toggle() {} }, setAttribute() {} }, UZAK: false, anahtar: "a", hataBitis: 0, desteAcik: false,
  KABUK: { surum: () => 12, ekEkran: () => { acilan++; } }, serit: (y) => serit.push(y), deste: { yatay: true }, uyandir() {}, desteCiz() {}, sesYokla() {}, EKRAN: 0, sayfaGecis: (o, ad, f) => f(),
  document: { body: { classList: { toggle() {} } } }, matchMedia: () => ({ matches: true, addEventListener() {} }), screen: { orientation: { type: "portrait-primary", addEventListener() {} } } });
c.window = c;
vm.runInContext(bolum("telefon.js", "// ---- telefonu bilgisayarın ek ekranı yap", "// ---- ses: çıkış cihazı"), c);
vm.runInContext(bolum("deste.js", "// ---- açılış: telefon yatayken", "let desteOkunuyor"), c);
const cevir = (yon) => { c.screen.orientation.type = yon + "-primary"; c.desteYon(); return c.desteAcik; };
esit(cevir("landscape"), true); esit(cevir("portrait"), false);
og["ek-ekran-ac"].onclick(); esit(acilan, 1);
esit(cevir("landscape"), false); esit(og.deste.hidden, true);
c.ekEkranBitti("koptu"); esit([c.desteAcik, og["ek-ekran-yazi"].textContent, serit], [true, "koptu", ["koptu"]]);
cevir("portrait"); og["ek-ekran-ac"].onclick(); c.ekEkranBitti(""); esit([c.desteAcik, serit.length], [false, 1]);      // geri tuşuyla kapandı
cevir("landscape"); og["ek-ekran-ac"].onclick(); esit(c.desteAcik, false); c.ekEkranBitti(""); esit(c.desteAcik, true);      // ızgaradaki düğmeyle açıldı: ızgara hemen çekilir, bitince döner
// kamera: yayın sürerken ızgaradaki aynı düğme sormadan kapatır
const giden = [], sinif = new Set(), kd = og["deste-kamera"] = { setAttribute() {}, classList: { toggle: (s, v) => v ? sinif.add(s) : sinif.delete(s), contains: (s) => sinif.has(s) } };
c.KABUK.kamera = (y) => { giden.push(y); c.kameraDurum(y, ""); }; c.document.querySelectorAll = () => []; c.localStorage = { getItem: () => null, setItem() {} };
c.el = () => ({ replaceChildren() {} }); c.desteSira = () => {}; let sorulan = 0; c.pencere = async () => { sorulan++; return true; };
vm.runInContext(bolum("telefon.js", "// ---- telefonu bilgisayarın kamerası yap", "// ---- telefonu bilgisayarın ek ekranı yap"), c);
vm.runInContext(bolum("deste.js", "// ---- alt satırdaki geçişler", "// ---- açılış: telefon yatayken"), c);
(async () => {
  await kd.onclick(); esit([giden, kd.textContent, sorulan], [["on"], "Kamera ✕", 1]);
  await kd.onclick(); esit([giden, kd.textContent, sorulan], [["on", ""], "Kamera", 1]);
})().catch(e => { console.error(e); process.exit(1); });
"""
    _s = subprocess.run(["node", "-e", _DENE, _sd], capture_output=True, text=True, encoding="utf-8")
    assert _s.returncode == 0, _s.stderr

    # kaydırıcı: önceki yanıt gelmeden yenisi gitmez, son değer her zaman en son ve bir kez gider
    _DENE = r"""
const vm = require("vm"), esit = require("assert").deepStrictEqual;
const kod = require("fs").readFileSync(process.argv[1], "utf8").match(/function kaydirici[\s\S]*?\n}\r?\n/)[0];
const c = vm.createContext({ performance, setTimeout, clearTimeout, dolu() {}, surukleme: false });
vm.runInContext(kod, c);
const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const olay = {}, g = { value: 0, addEventListener: (o, f) => { olay[o] = f; } }, giden = []; let yolda = 0, sure = 150;
  c.kaydirici(g, async (d, bitti) => { esit(yolda++, 0); giden.push([d, bitti]); await bekle(sure); yolda--; });
  const cek = async (n) => { for (let i = 1; i <= n; i++) { g.value = i; g.oninput(); await bekle(10); } };
  await cek(30); olay.pointerup(); olay.change(); esit(c.surukleme, false); await bekle(500);
  esit(giden.at(-1), [30, true]); esit(giden.filter((x) => x[1]).length, 1); esit(giden.length <= 5, true);      // yavaş ağ: birikmez
  giden.length = 0; sure = 1; await cek(30); olay.pointerup(); await bekle(100);
  esit(giden.at(-1), [30, true]); esit(giden.length >= 4 && giden.length <= 16, true);      // hızlı ağ: sık ama sınırlı
})().catch(e => { console.error(e); process.exit(1); });
"""
    _s = subprocess.run(["node", "-e", _DENE, _os.path.join(_sd, "telefon.js")], capture_output=True, text=True, encoding="utf-8")
    assert _s.returncode == 0, _s.stderr

# --- ev dışı (13.23): ayrı kapı; eşleşme yok, bilgisayarın adı ve her komut anahtar ister; gerisi evdeki gibi; tünel o kapıya bağlanır
import studio.uzak as _uz, hmac as _hm
class _SahteTunel:
    adres = durum = ""
    def __init__(self, port, notu): self.port, self.notu, self.acik = port, notu, True
    def kapat(self): self.acik = False
_gercek, _tm.Tunel = _tm.Tunel, _SahteTunel
t.uzak_ac({"konu": "k", "anahtar": "a"}); t.uzak_ac({}); _tun, _ev = t.tunel, URL
URL = f"http://127.0.0.1:{_tun.port}"
assert _tun.port != t.port and _tun.notu["konu"] == "k"
assert ist("/adres", yontem="GET")[0] == 401 and ist("/adres", anahtar=A, yontem="GET")[1]["ad"] == _tm.socket.gethostname()
_kod = t.kod_uret(); assert ist("/esles", {"kod": _kod})[0] == 403 and t._kod == _kod and t._kod_deneme == 0
# ev dışından ilk eşleşme: yalnızca QR'daki uzun kod, yalnızca tünel kapısında, bir kez; yanlış denemeler onu iptal ettirmez
_kod = t.kod_uret(uzak=True); assert re.fullmatch(r"[\w-]{16}", _kod)
URL = _ev; assert ist("/esles", {"kod": _kod})[0] == 403; URL = f"http://127.0.0.1:{_tun.port}"
for _ in range(6): assert ist("/esles", {"kod": "123456"})[0] == 403
_d, _j = ist("/esles", {"kod": _kod, "ad": "Dış"}); assert _d == 200 and _j["ad"] == _tm.socket.gethostname() and "mac" in _j and t.anahtarin_adi(_j["anahtar"]) == "Dış"
assert ist("/esles", {"kod": _kod})[0] == 403; t.unut("Dış")
_kod = t.kod_uret(uzak=True); t._kod_bitis = 0; assert ist("/esles", {"kod": _kod})[0] == 403
assert ist("/api/guc", [True])[0] == 401 and ist("/api/guc", [True], A) == (200, True) and ist("/")[0] == 200
_k = socket.create_connection(("127.0.0.1", _tun.port), timeout=5); _k.sendall(b"GET /telefon.css HTTP/1.1\r\nHost: x\r\n\r\n" * 2); _y = b""
try:
    while _p := _k.recv(65536): _y += _p
except ConnectionError: pass
assert _y.count(b" 200 OK") == 1                       # tünelde bağlantı açık kalmaz: ziyaretçiler aynı bağlantıyı paylaşabilir
K.medya = lambda s, i: i; assert ist("/api/medya", ["oynat"], A) == (200, "oynat") and ist("/api/girdi", [[1]], A) == (200, [1])      # evdeki her iş tünelden de çalışır
_k, _b = kanal(_tun.port); assert _b.startswith(b"HTTP/1.1 101"); K.girdi = lambda s, o: _gelen.append(o); _gelen.clear()
_k.sendall(cerceve(A) + cerceve([["g", 5, 6]])); _bekle(lambda: _gelen); assert _gelen == [[["g", 5, 6]]]; _k.close(); K.girdi = _eski_girdi
# kamera ve ek ekran tünelden WebSocket ile: aynı baytlar ikili iletilerde (Baglanti.java)
def _ws(yol, anahtar):
    k = socket.create_connection(("127.0.0.1", _tun.port), 5); f = k.makefile("rb")
    k.sendall(f"GET {yol} HTTP/1.1\r\nHost: x\r\nX-Anahtar: {anahtar}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n\r\n".encode())
    kod = int(f.readline().split()[1])
    while f.readline() not in (b"\r\n", b""): pass
    return k, f, kod
def _iki(ham, tur=2):
    n = len(ham); boy = bytes([0x80 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)
    return bytes([0x80 | tur]) + boy + b"wxyz" + bytes(b ^ b"wxyz"[i % 4] for i, b in enumerate(ham))
def _al(f):
    b = f.read(2); assert b[0] == 0x82 and b[1] < 128, b
    return f.read(b[1] if b[1] < 126 else int.from_bytes(f.read(2 if b[1] == 126 else 8), "big"))
assert _ws("/kamera", "yanlis")[2] == _ws("/ekran?en=1080&boy=2400", "yanlis")[2] == 401 and not _kam.yayin
_k, _f, _kod = _ws("/kamera", A); assert _kod == 101 and _kam.yayin == "Telefon"
for _j in (b"abc", bytes(range(256)) * 300):           # başlık ve kare ayrı iletilerde, arada ping; 64 KB üstü de
    _k.sendall(_iki(len(_j).to_bytes(4, "big") + b"\2") + _iki(b"", 9) + _iki(_j)); assert _al(_f) == b"\1"; _bekle(lambda: _bel.kareler[-1] == (_j, 2))
_k.sendall(_iki(b"", 8)); _bekle(lambda: not _kam.yayin); _k.close()
ek.ekrani_ac = lambda en, boy: ""
_k, _f, _kod = _ws("/ekran?en=1080&boy=2400", A); assert _kod == 101 and _ek.yayin == "Telefon" and _ek._uzak
assert [_al(_f)[4:] for _ in range(2)] == [b"\0%d" % (_ek.tur * 10 ** 6 + i) for i in range(2)]
K._fare_izni = lambda s: None; _girdi2 = []; K.girdi = lambda s, o: _girdi2.append(o)
_h = json.dumps([["t", 3]]).encode(); _k.sendall(_iki(b"\0\0") + _iki(len(_h).to_bytes(2, "big") + _h)); _bekle(lambda: _girdi2); assert _girdi2 == [[["t", 3]]]
_k.close(); _f.close(); _bekle(lambda: not _ek.yayin); K.girdi = _eski_girdi
assert ek._komut(1, 2, True)[-5:] == ["1", "2", "30", "4000000", "300"] and ek._komut(1, 2)[-3:] == ["60", "12000000", "600"]      # evin yükleme hızı dar
URL = _ev; t.uzak_kapat(); assert not _tun.acik and t.tunel is None and ist("/api/guc", [True], A)[0] == 200
import types
# --- pano ve dosya aktarımı (aktarim.py): izin, dosya adı, aynı ad, boyut sınırı, yarım kalan yükleme, indirme adresi
from studio import aktarim as _ak
for _ad, _olan in (("foto.jpg", "foto.jpg"), ("..\\..\\Startup\\a.exe", "a.exe"), ("../../b.txt", "b.txt"), ("C:\\Windows\\c.ini", "c.ini"), ("C:d.txt", "C_d.txt"),
                   ("CON", "_CON"), ("nul.txt", "_nul.txt"), ("com1.a.b", "_com1.a.b"), ("LPT¹", "_LPT¹"), ("a.txt:gizli", "a.txt_gizli"), ("a.exe. . ", "a.exe"), ("", "dosya"), ("..", "dosya"), ("/", "dosya"),
                   ("foto\u202egpj.exe", "fotogpj.exe"), ("a\x00\r\nb.txt", "ab.txt"), ('<>|?*".txt', "______.txt"), ("Şule ığ.pdf", "Şule ığ.pdf")):
    assert _ak.temiz_ad(_ad) == _olan, (_ad, _ak.temiz_ad(_ad))
for _ad in ("x" * 400 + ".jpg", "a." + "y" * 400, "x" * 119 + " .jpg", "😀" * 300): assert 0 < len(_ak.temiz_ad(_ad).encode("utf-16-le")) // 2 <= 150
assert _ak.temiz_ad("x" * 400 + ".jpg").endswith("x.jpg")

_kl = _os.path.join(tempfile.mkdtemp(prefix="rgb_aktarim_"), "RGB Studio"); _ak.klasor = lambda: _kl
_izin = [False]
def _aktarim_izni(s):
    if not _izin[0]: raise PermissionError("izin verilmedi")
K._aktarim_izni, K._aktarim, _geldi = _aktarim_izni, _ak.Aktarim(), []
K._dosya_geldi = lambda s, ad: _geldi.append(ad)
def _iste(yol, govde=None, **b):
    try: a = urllib.request.urlopen(urllib.request.Request(URL + yol, data=govde, headers={k.replace("_", "-"): v for k, v in b.items()}), timeout=10)
    except urllib.error.HTTPError as e: a = e
    return a.status, a.headers, a.read()
def _yolla(ad, ham, anahtar=A):
    return _iste("/dosya", ham, **({"X_Anahtar": anahtar} if anahtar else {}), X_Dosya_Adi=urllib.request.quote(ad))[::2]
_var = lambda: sorted(_os.listdir(_kl)) if _os.path.isdir(_kl) else []
assert _yolla("a.txt", b"x", None)[0] == _yolla("a.txt", b"x", "yanlis")[0] == 401 and _yolla("a.txt", b"x")[0] == 403 and not _var() and not _geldi      # izinsiz: hiçbir şey yazılmaz
_izin[0] = True; _ham = bytes(range(256)) * 3000
assert [json.loads(_yolla("..\\foto.jpg", x)[1]) for x in (_ham, b"iki", b"")] == [{"ad": x} for x in _geldi] and _geldi == ["foto.jpg", "foto (2).jpg", "foto (3).jpg"]
assert open(_os.path.join(_kl, "foto.jpg"), "rb").read() == _ham and open(_os.path.join(_kl, "foto (2).jpg"), "rb").read() == b"iki" and len(_var()) == 3
# boyut sınırı: evde ve tünelde ayrı; boyu yazmayan ya da eksik gelen istek dosya bırakmaz
_s1, _s2 = _ak.SINIR, _ak.UZAK_SINIR; assert (_s1, _s2) == (2 * 10 ** 9, 90 * 10 ** 6); _ak.SINIR, _ak.UZAK_SINIR = 1000, 100
assert _yolla("b", b"x" * 1000)[0] == 200 and _yolla("b", b"x" * 1001)[0] == 413 and len(_var()) == 4
_bos, _ak.shutil.disk_usage = _ak.shutil.disk_usage, lambda y: types.SimpleNamespace(free=10); assert _yolla("c", b"x" * 100)[0] == 507; _ak.shutil.disk_usage = _bos
for _b in ("", "Content-Length: abc\r\n", "Content-Length: -1\r\n"): assert ham_ist("/dosya", _b, anahtar=A) == 400, _b
def _yarim():                                          # başlığı ve gövdenin yarısını yollar
    k = socket.create_connection(("127.0.0.1", t.port), timeout=5)
    k.sendall(f"POST /dosya HTTP/1.1\r\nX-Anahtar: {A}\r\nX-Dosya-Adi: yarim\r\nContent-Length: 800\r\n\r\n".encode() + b"x" * 400); _bekle(lambda: len(_var()) == 5); return k
_k = _yarim(); _k.close(); _bekle(lambda: len(_var()) == 4)
_pb, _ak.PARCA = _ak.PARCA, 100; _k = _yarim(); _izin[0] = False; _k.sendall(b"x" * 100); assert b" 403 " in _k.recv(100); _k.close(); _bekle(lambda: len(_var()) == 4)      # izin aktarım sürerken kapandı
_izin[0], _ak.PARCA = True, _pb
# indirme: yalnızca bilgisayarda seçilen dosya, süreli adresle; adresteki ad başlığa kaçışlı yazılır
_yol = _os.path.join(_os.path.dirname(_kl), "Şarkı 1.txt"); open(_yol, "wb").write(b"q" * 900)
K._aktarim.ver(_yol); K._aktarim.ver(_yol); (_v,) = K._aktarim.liste(); assert _v["ad"] == "Şarkı 1.txt" and _v["boy"] == 900 and _yol not in json.dumps(_v)
_adr = K._aktarim.bilet(_v["id"], t.anahtarin_adi(A)); assert re.fullmatch(r"/indir/[\w-]{32}", _adr)
for _ in range(2):                                     # uygulama adresi tarayıcıya devreder: aynı adres iki kez istenir
    _c, _h, _g = _iste(_adr); assert _c == 200 and _g == b"q" * 900 and _h["Content-Disposition"] == "attachment; filename*=UTF-8''%C5%9Eark%C4%B1%201.txt" and _h["Content-Type"] == "application/octet-stream"
assert _iste("/indir/yok")[0] == _iste("/indir/")[0] == 404
_izin[0] = False; assert _iste(_adr)[0] == 403; _izin[0] = True
_z, _ak.time.time = _ak.time.time, lambda: _z() + 200; assert _iste(_adr)[0] == 404; _ak.time.time = _z
_adr = K._aktarim.bilet(_v["id"], "Silinmiş telefon"); assert _iste(_adr)[0] == 404
_adr = K._aktarim.bilet(_v["id"], t.anahtarin_adi(A)); open(_yol, "ab").write(b"q" * 200); assert _iste(_adr)[0] == 413      # seçildikten sonra büyüdü
_os.truncate(_yol, 900); t.uzak_ac({}); _ev, URL = URL, f"http://127.0.0.1:{t.tunel.port}"
_izin[0] = False; assert _iste(_adr)[0] == 403 and _yolla("t", b"x")[0] == 403; _izin[0] = True
assert _iste(_adr)[0] == 413 and _yolla("t", b"x" * 100)[0] == 200 and _yolla("t", b"x" * 101)[0] == 413 and _yolla("t", b"x", None)[0] == 401      # tünelin kendi sınırı
URL = _ev; t.uzak_kapat(); K._aktarim.birak(_v["id"]); assert _iste(_adr)[0] == 404 and K._aktarim.liste() == []
for _f in (lambda: K._aktarim.bilet(_v["id"], t.anahtarin_adi(A)), lambda: K._aktarim.bilet(["x"], "Telefon"), lambda: K._aktarim.ver(_kl)):
    try: _f(); assert False
    except ValueError: pass
_ak.SINIR, _ak.UZAK_SINIR = _s1, _s2
# Windows panosu gerçekten: ayrı pencere istasyonunda, kullanıcının panosuna dokunmadan
_pano_kodu = """
import ctypes, sys; sys.path.insert(0, sys.argv[1])
u = ctypes.WinDLL("user32", use_last_error=True); P = ctypes.c_void_p
u.CreateWindowStationW.restype = u.CreateDesktopW.restype = P; u.CreateWindowStationW.argtypes = (ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_uint, P)
u.CreateDesktopW.argtypes = (ctypes.c_wchar_p, P, P, ctypes.c_uint, ctypes.c_uint, P); u.SetProcessWindowStation.argtypes = u.SetThreadDesktop.argtypes = (P,)
w = u.CreateWindowStationW(None, 0, 0x37F, None); assert w and u.SetProcessWindowStation(w), ctypes.get_last_error()
d = u.CreateDesktopW("pano", None, None, 0, 0x1FF, None); assert d and u.SetThreadDesktop(d), ctypes.get_last_error()
from studio import aktarim as a
u.GetProcessWindowStation.restype = P; u.GetUserObjectInformationW.argtypes = (P, ctypes.c_int, P, ctypes.c_uint, P); ad = ctypes.create_unicode_buffer(200)
assert u.GetUserObjectInformationW(u.GetProcessWindowStation(), 2, ad, 400, None) and ad.value != "WinSta0"
a._pano(lambda u, k: u.EmptyClipboard()); assert a.pano_oku() == ""      # istasyon testler arasında açık kalabilir
for y in ("Şule ığ 😀\\niki\\r\\nüç", "x" * 30000, "kısa"): a.pano_yaz(y); assert a.pano_oku() == y.replace("\\r\\n", "\\n")
"""
import subprocess as _sp2
_s = _sp2.run([sys.executable, "-c", _pano_kodu, _os.path.join(_KOK, "program", "dosyalar")], capture_output=True, text=True, timeout=60); assert _s.returncode == 0, _s.stderr

_tm.Tunel = _gercek
# tünelin sınanma aralığı: adres çıkana kadar 4, yolundayken 60, ulaşılamayınca (internet yokken de) 20 saniye
_yanit, _net, _bekleme = iter([False, True, True, False, False, True]), iter([True, True, False]), []
class _Dur:
    bitti = False
    def is_set(self): return self.bitti
    def wait(self, sn): _bekleme.append(sn); self.bitti = len(_bekleme) == 7       # ilki DNS beklemesi, sonra altı sınama
_tn = _uz.Tunel.__new__(_uz.Tunel); _tn.port, _tn._dur = 1, _Dur()
_tn._ulasiliyor, _tn._internet, _tn._yaz = lambda a: next(_yanit), lambda: next(_net), lambda a: True
_asil = _uz.subprocess
_uz.subprocess = types.SimpleNamespace(DEVNULL=0, PIPE=0, Popen=lambda *a, **k: types.SimpleNamespace(
    stderr=["https://a-b.trycloudflare.com", "Registered tunnel connection"], poll=lambda: None, kill=lambda: None))
try: assert _tn._bir("x") and _bekleme == [8, 4, 60, 60, 20, 20, 60], _bekleme
finally: _uz.subprocess = _asil
# telefonun doğruladığı not: biçim ve imza Denetim.notuCoz ile aynı (DenetimTest.java bu yazıyı çözer)
assert _uz.imzala("https://ornek-deneme.trycloudflare.com", 1700000000, "deneme-anahtari") in open(_os.path.join(_KOK, "android/test/DenetimTest.java"), encoding="utf-8").read()
_n = _uz.imzala("https://a-b.trycloudflare.com", 1700000000.9, "gizli").split("|")
assert _n[:2] == ["https://a-b.trycloudflare.com", "1700000000"] and _n[2] == _hm.new(b"gizli", "|".join(_n[:2]).encode(), hashlib.sha256).hexdigest()
assert _uz._ADRES.search("|  https://x-y-1.trycloudflare.com  |")[0] == "https://x-y-1.trycloudflare.com" and not _uz._ADRES.search("https://api.trycloudflare.com/tunnel")
_y = _uz.yeni_not(); assert _y != _uz.yeni_not() and len(_y["konu"]) > 32 and len(_y["anahtar"]) == 64

# --- kapatılan özellik (Sistem > Özellikler): nedeni telefona yazıyla döner
def _kapali(kid): raise PermissionError("Bu özellik kapalı: Sistem > Özellikler")
K.tel_kip_ac = lambda s, kid: _kapali(kid)
assert ist("/api/tel_kip_ac", ["oyun"], A) == (500, {"hata": "Bu özellik kapalı: Sistem > Özellikler"})

# --- unut
t.unut("Telefon")
assert ist("/api/durum", [], A)[0] == 401 and t.telefonlar() == []

# --- yerel adres, UDP ile bulma
import ipaddress
assert isinstance(ipaddress.ip_address(r.yerel_ip()), ipaddress.IPv4Address)
def udp(veri, bekle):
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    u.settimeout(bekle)
    u.sendto(veri, ("127.0.0.1", t.port))
    try:
        return u.recvfrom(256)[0]
    except OSError:                                   # zaman aşımı ya da (kapalı port) ICMP reddi
        return None
    finally:
        u.close()
y = udp(b"rgbstudio?", 2)
assert y is not None and y.startswith(b"rgbstudio!")
assert udp(b"baska", 0.3) is None

# --- port dolu, çift durdurma
assert isinstance(r.Telefon(K(), {}, kaydet, host="127.0.0.1", port=t.port).baslat(), str)
t.durdur(); t.durdur()
assert udp(b"rgbstudio?", 0.3) is None
print("TELEFON TESTİ OK")

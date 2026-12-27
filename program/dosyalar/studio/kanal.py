"""OpenRGB SDK ile ham konuşma: cihazları okuyan istemci (Istemci) ve her cihaza kare yollayan ayrı bağlantı (Lane): en yeni
kare kazanır, ping ile teyit. Rival 3 OpenRGB'ye uğramadan sürülür (RivalLane).

Bağlı olduğu modüller: dpi, kayit (ikisi de yalnızca RivalLane için)
"""

import re
import socket
import struct
import threading
import time
from types import SimpleNamespace

from .dpi import Hid
from .kayit import write_log


# ----------------------------------------------------------------------------
# Cihaz kanalları: her cihaz OpenRGB'ye KENDİ bağlantısıyla, en son kareyi gönderir.
# Gönderdikten sonra OpenRGB'nin işlediğini teyit eder (ping) -> kuyruk birikmez, gecikme olmaz.
# Yavaş bir cihaz (RAM, bazı ekran kartları) diğerlerini bekletmez.
# ----------------------------------------------------------------------------
PKT_COUNT, PKT_DATA, PKT_SURUM, PKT_NAME, PKT_RESIZE, PKT_UPDATELEDS, PKT_CUSTOM, PKT_MODE = 0, 1, 40, 50, 1000, 1050, 1100, 1101


def _recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("OpenRGB bağlantıyı kapattı")
        buf += chunk
    return bytes(buf)


def _send_pkt(sock, dev, pkt, data=b""):
    sock.sendall(b"ORGB" + struct.pack("<III", dev, pkt, len(data)) + data)


def _sor(sock, dev, soru, data=b""):
    """Paketi yollar, aynı türden cevabın içeriğini verir; araya giren bildirimler (cihaz listesi değişti) atlanır."""
    _send_pkt(sock, dev, soru, data)
    while True:
        hdr = _recv_exact(sock, 16)
        if hdr[:4] != b"ORGB":
            raise ConnectionError("OpenRGB'den beklenmeyen cevap")
        _, pkt, size = struct.unpack("<III", hdr[4:])
        icerik = _recv_exact(sock, size)
        if pkt == soru:
            return icerik


CIHAZ_TURLERI = ("MOTHERBOARD", "DRAM", "GPU", "COOLER", "LEDSTRIP", "KEYBOARD", "MOUSE", "MOUSEMAT", "HEADSET", "HEADSET_STAND", "GAMEPAD",
                 "LIGHT", "SPEAKER", "VIRTUAL", "STORAGE", "CASE", "MICROPHONE", "ACCESSORY", "KEYPAD",
                 "KEYBOARD")          # 19: OpenRGB'nin LAPTOP türü; dizüstünün klavye ışığı
BOLGE_TURLERI = ("SINGLE", "LINEAR", "MATRIX", "LINEAR_LOOP", "MATRIX_LOOP_X", "MATRIX_LOOP_Y", "SEGMENTED")


def _tur(turler, no):
    return turler[no] if 0 <= no < len(turler) else "UNKNOWN"


class _Okuyucu:
    def __init__(self, veri):
        self.veri, self.yer = veri, 0

    def al(self, bicim):
        d = struct.unpack_from("<" + bicim, self.veri, self.yer)
        self.yer += struct.calcsize("<" + bicim)
        return d if len(d) > 1 else d[0]

    def yazi(self):
        return self.al(f"{self.al('H')}s").decode("utf-8", "replace").rstrip("\0")


class Bolge:
    """OpenRGB bölgesi: name, type, leds (her birinde name), matrix_map (satırlar; boş yer None) ya da None."""

    def __init__(self, istemci, dev, no, o):
        self._istemci, self._dev, self._no = istemci, dev, no
        self.name = o.yazi()
        tur, _, _, self._adet, matris = o.al("iIIIH")
        self.type, self.matrix_map, self.leds = _tur(BOLGE_TURLERI, tur), None, []
        if matris:
            boy, en = o.al("II")
            self.matrix_map = [[None if v == 0xFFFFFFFF else v for v in struct.unpack(f"<{en}I", o.al(f"{4 * en}s"))] for _ in range(boy)]
        if istemci.surum >= 4:
            for _ in range(o.al("H")):          # bölümler: kullanılmıyor
                o.yazi(), o.al("iII")

    def resize(self, n):
        self._istemci.yolla(self._dev, PKT_RESIZE, struct.pack("<ii", self._no, n))


class Cihaz:
    """OpenRGB cihazı: id, name, type, metadata.location, modes (her birinde name), zones, leds, colors [(r, g, b)]."""

    def __init__(self, istemci, no, veri):
        self._istemci, self.id, o = istemci, no, _Okuyucu(veri)
        self.type = _tur(CIHAZ_TURLERI, o.al("Ii")[1])
        self.name = o.yazi()
        for _ in range(4 if istemci.surum >= 1 else 3):          # üretici, açıklama, sürüm, seri no
            o.yazi()
        self.metadata = SimpleNamespace(location=o.yazi())
        adet, self._etkin = o.al("Hi")
        self.modes = []
        for _ in range(adet):
            bas, ad = o.yer, o.yazi()
            o.al("12I" if istemci.surum >= 3 else "9I")
            o.al(f"{4 * o.al('H')}s")
            self.modes.append(SimpleNamespace(name=ad, ham=veri[bas:o.yer]))
        self.zones = [Bolge(istemci, no, i, o) for i in range(o.al("H"))]
        self.leds = [SimpleNamespace(name=o.yazi(), deger=o.al("I")) for _ in range(o.al("H"))]
        renk = o.al(f"{4 * o.al('H')}s")
        self.colors = [tuple(renk[i:i + 3]) for i in range(0, len(renk), 4)]
        i = 0
        for z in self.zones:
            z.leds, i = self.leds[i:i + z._adet], i + z._adet

    def set_custom_mode(self):
        """Tek tek LED yazılan mod. OpenRGB ilk komutta modu yalnızca seçer; donanıma etkin mod geri yollanınca yazılır."""
        self._istemci.yolla(self.id, PKT_CUSTOM)
        yeni = self._istemci.cihaz(self.id)
        if 0 <= yeni._etkin < len(yeni.modes):
            ham = yeni.modes[yeni._etkin].ham
            self._istemci.yolla(self.id, PKT_MODE, struct.pack("<Ii", 8 + len(ham), yeni._etkin) + ham)


class Istemci:
    """Cihazları okur (devices); update() yeniden okur. Tek iş parçacığı kullanır; bağlantı koparsa OSError fırlar."""

    def __init__(self, host, port, ad):
        self.surum, self.devices = 0, []
        self.sock = socket.create_connection((host, int(port)), 1)
        try:
            try:
                self.surum = min(4, struct.unpack("<I", _sor(self.sock, 0, PKT_SURUM, struct.pack("<I", 4)))[0])
            except TimeoutError:
                pass                            # çok eski OpenRGB bu soruyu bilmez: sürüm 0
            self.sock.settimeout(10)
            self.yolla(0, PKT_NAME, ad.encode() + b"\0")
            self.update()
        except BaseException:
            self.disconnect()
            raise

    def yolla(self, dev, pkt, data=b""):
        _send_pkt(self.sock, dev, pkt, data)

    def cihaz(self, no):
        return Cihaz(self, no, _sor(self.sock, no, PKT_DATA, struct.pack("<I", self.surum)))

    def update(self):
        self.devices = [self.cihaz(i) for i in range(struct.unpack("<I", _sor(self.sock, 0, PKT_COUNT))[0])]

    def disconnect(self):
        self.sock.close()


def pack_leds(colors):
    return struct.pack("<IH", 6 + 4 * len(colors), len(colors)) + bytes([v for r, g, b in colors for v in (r, g, b, 0)])


class Lane(threading.Thread):
    def __init__(self, host, port, dev_index, min_interval=0.0):
        super().__init__(daemon=True)
        self.host, self.port, self.dev = host, int(port), dev_index
        self.min_interval = min_interval
        self.slot = None
        self.ev = threading.Event()
        self.alive = True
        self.error = None
        self.sent = 0

    def push(self, colors):
        self.slot = colors
        self.ev.set()

    def stop(self):
        self.alive = False
        self.ev.set()

    def run(self):
        sock = None
        last = 0.0
        try:
            sock = socket.create_connection((self.host, self.port), 3)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.settimeout(5)
            _send_pkt(sock, 0, PKT_NAME, f"RGB Studio kanal {self.dev}".encode() + b"\0")
            while self.alive:
                if not self.ev.wait(1.0):
                    continue
                self.ev.clear()
                wait = self.min_interval - (time.perf_counter() - last)
                if wait > 0:
                    time.sleep(wait)
                colors = self.slot
                if colors is None or not self.alive:
                    continue
                _send_pkt(sock, self.dev, PKT_UPDATELEDS, pack_leds(colors))
                last = time.perf_counter()
                _sor(sock, 0, PKT_COUNT)             # OpenRGB kareyi işleyene kadar bekler
                self.sent += 1
        except Exception as e:
            if self.alive:
                self.error = e
        finally:
            if sock is not None:
                try:
                    sock.close()
                except Exception:
                    pass


def rival3_yolu(dev):
    """Cihaz SteelSeries Rival 3 (kablolu) ise ışık arayüzünün HID yolu, değilse None. OpenRGB yolu "HID: ..." diye verir."""
    yer = str(getattr(getattr(dev, "metadata", None), "location", "") or "")
    return yer[5:] if re.match(r"HID: .*vid_1038&pid_(184c|1824)&mi_03", yer, re.I) else None


class RivalLane(Lane):
    """Rival 3'ün ışıklarını doğrudan USB'den yazar. OpenRGB her karede 5 paketi beklemeden yollar, farenin yazılımı
    kilitlenip son renkte kalır (OpenRGB #6103); burada paketler arasında ARA kadar beklenir. Bölgeler sırayla, hep en yeni
    kareden yazılır; hepsi aynı renkse tek paket yeter. Kalıcı belleğe kaydetmez."""
    ARA = 0.05                          # denenmiş aralık; daha kısası denenmedi
    MOD_ARALIK = 3.0                    # "sabit renk" modu ara ara yeniden yazılır: başka program değiştirmiş olabilir

    def __init__(self, path, bolgeler):
        super().__init__("", 0, path)
        self.bolgeler = bolgeler        # LED sırasıyla farenin bölge numaraları (1–4)

    def run(self):
        hid, son, yazili, sira, mod, bildirildi = None, None, {}, 0, 0.0, False
        while self.alive:
            kare = self.slot
            if kare is not son:
                if kare == son:         # aynı kare yeniden istendi: hepsi baştan yazılır
                    yazili.clear()
                son = kare
            fark = [z for z, c in zip(self.bolgeler, kare or ()) if yazili.get(z) != c]
            if not fark:
                self.ev.wait(1.0)
                self.ev.clear()
                continue
            try:
                if hid is None:
                    hid, mod = Hid(self.dev, "SteelSeries Rival 3"), 0.0
                if not mod or time.perf_counter() - mod > self.MOD_ARALIK:
                    hid.yaz(bytes((0, 6, 0, 4)))
                    mod = time.perf_counter()
                else:
                    if len(fark) > 1 and len(set(kare)) == 1:
                        sira, yeni = 0, self.bolgeler          # 0: bütün bölgeler
                    else:
                        sira = min(fark, key=lambda z: (z - sira - 1) % 4)
                        yeni = (sira,)
                    renk = kare[self.bolgeler.index(yeni[0])]
                    hid.yaz(bytes((0, 5, 0, sira, *renk, 100)))
                    yazili.update(dict.fromkeys(yeni, renk))
                    self.sent += 1
                bildirildi = False
                time.sleep(self.ARA)
            except OSError as e:        # fare çıkarıldı: takılınca aynı yoldan sürer, öteki cihazların bağlantısı kopmaz
                if not bildirildi:
                    bildirildi = True
                    write_log(str(e), "Rival 3")
                if hid is not None:
                    hid.kapat()
                hid = None
                yazili.clear()
                time.sleep(1.0)
        if hid is not None:
            hid.kapat()

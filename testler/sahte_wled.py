"""Sahte WLED: /json/info, mDNS cevabı ve E1.31 alıcısı. Gerçeği gibi 2,5 sn veri gelmezse kendi efektine döner.
Tek başına (`python testler/sahte_wled.py 127.0.0.1`) gerçek OpenRGB'ye karşı elle denemek için durumunu yazar."""
import http.server, json, socket, struct, sys, threading, time


class SahteWLED:
    def __init__(self, ip="127.0.0.1", led=200, http_kapi=0, kapi=0, mdns_kapi=0, ad="Masa şeridi"):
        self.ip, self.led, self.ad, self.kapi, self.mdns_kapi = ip, led, ad, kapi, mdns_kapi
        self.renk, self.son, self.paket, self.zaman, self.u = [None] * led, -9.0, 0, [], None
        govde = lambda: json.dumps({"name": self.ad, "brand": "WLED", "leds": {"count": self.led}}).encode()
        class Cevap(http.server.BaseHTTPRequestHandler):
            def do_GET(s):
                s.send_response(200 if s.path == "/json/info" else 404); s.end_headers(); s.wfile.write(govde())
            def log_message(s, *a): pass
        self.web = http.server.ThreadingHTTPServer((ip, http_kapi), Cevap)
        self.http_kapi = self.web.server_address[1]
        threading.Thread(target=self.web.serve_forever, daemon=True).start()
        self.ac()

    def ac(self):
        """Ağa (yeniden) girer; ilk seçilen kapılar değişmez."""
        self.u, self.m = (socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(2))
        self.u.bind((self.ip, self.kapi)); self.m.bind((self.ip, self.mdns_kapi))
        self.kapi, self.mdns_kapi = self.u.getsockname()[1], self.m.getsockname()[1]
        threading.Thread(target=self._isik, args=(self.u,), daemon=True).start()
        threading.Thread(target=self._mdns, args=(self.m,), daemon=True).start()

    def kop(self):
        self.u.close(); self.m.close()

    @property
    def canli(self):
        """Program sürüyor mu; değilse WLED kendi efektindedir."""
        return time.monotonic() - self.son < 2.5

    def _isik(self, u):
        while True:
            try: d = u.recv(2048)
            except ConnectionResetError: continue
            except OSError: return
            evren, n = struct.unpack_from(">H", d, 113)[0], struct.unpack_from(">H", d, 123)[0] - 1
            if d[4:13] != b"ASC-E1.17" or d[125]: continue
            for i in range(n // 3):
                yer = (evren - 1) * 170 + i
                if yer < self.led: self.renk[yer] = tuple(d[126 + 3 * i:129 + 3 * i])
            self.son = time.monotonic(); self.paket += 1
            if evren == 1: self.zaman.append(self.son)

    def _mdns(self, m):
        while True:
            try: d, kim = m.recvfrom(2048)
            except ConnectionResetError: continue
            except OSError: return
            if b"\x05_wled\x04_tcp\x05local\0" in d: m.sendto(b"cevap", kim)


def e131(evren, veri):
    """OpenRGB'nin yolladığı paket (libe131 düzeni; yalnızca WLED'in baktığı alanlar dolu)."""
    d = bytearray(126)
    d[4:13] = b"ASC-E1.17"
    struct.pack_into(">H", d, 113, evren); struct.pack_into(">H", d, 123, len(veri) + 1)
    return bytes(d) + veri


if __name__ == "__main__":
    w = SahteWLED(sys.argv[1], http_kapi=80, kapi=5568)
    while True:
        n = len(w.zaman); time.sleep(1)
        print("canlı" if w.canli else "kendi efekti", len(w.zaman) - n, "kare/sn", w.renk[0], w.renk[-1], flush=True)

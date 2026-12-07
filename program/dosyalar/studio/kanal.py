"""OpenRGB SDK ile ham konuşma: her cihaz için ayrı bağlantı (Lane), en yeni kare kazanır, ping ile teyit.

Bağlı olduğu modüller: yok
"""

import socket
import struct
import threading
import time


# ----------------------------------------------------------------------------
# Cihaz kanalları: her cihaz OpenRGB'ye KENDİ bağlantısıyla, en son kareyi gönderir.
# Gönderdikten sonra OpenRGB'nin işlediğini teyit eder (ping) -> kuyruk birikmez, gecikme olmaz.
# Yavaş bir cihaz (RAM, bazı ekran kartları) diğerlerini bekletmez.
# ----------------------------------------------------------------------------
PKT_COUNT, PKT_NAME, PKT_UPDATELEDS = 0, 50, 1050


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


def _ping(sock):
    """OpenRGB önceki paketleri işleyene kadar bekler."""
    _send_pkt(sock, 0, PKT_COUNT)
    while True:
        hdr = _recv_exact(sock, 16)
        if hdr[:4] != b"ORGB":
            raise ConnectionError("OpenRGB'den beklenmeyen cevap")
        _, pkt, size = struct.unpack("<III", hdr[4:])
        if size:
            _recv_exact(sock, size)
        if pkt == PKT_COUNT:
            return


def pack_leds(colors):
    body = bytearray(struct.pack("<H", len(colors)))
    for r, g, b in colors:
        body += bytes((r, g, b, 0))
    return struct.pack("<I", len(body) + 4) + bytes(body)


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
                _ping(sock)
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


def rgb_of(c):
    return (int(getattr(c, "red", getattr(c, "r", 0))), int(getattr(c, "green", getattr(c, "g", 0))),
            int(getattr(c, "blue", getattr(c, "b", 0))))

import socket, struct, threading, time
class FakeOpenRGB:
    """Gerçek SDK protokolüyle paket alan sahte sunucu. delays: {dev_index: saniye} donanım yazma süresi."""
    def __init__(self, delays=None):
        self.delays = delays or {}
        self.log = []            # (zaman, dev, renkler)
        self.lock = threading.Lock()
        self.srv = socket.socket(); self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", 0)); self.srv.listen(16)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()
    def _accept(self):
        while True:
            try: c,_ = self.srv.accept()
            except OSError: return
            threading.Thread(target=self._client, args=(c,), daemon=True).start()
    def _rx(self, c, n):
        b=b""
        while len(b)<n:
            x=c.recv(n-len(b))
            if not x: raise ConnectionError
            b+=x
        return b
    def _client(self, c):
        try:
            while True:
                h=self._rx(c,16); assert h[:4]==b"ORGB"
                dev,pkt,size=struct.unpack("<III",h[4:])
                data=self._rx(c,size) if size else b""
                if pkt==1050:
                    total,n=struct.unpack("<IH",data[:6]); assert total==len(data)
                    cols=[tuple(data[6+4*i:9+4*i]) for i in range(n)]
                    time.sleep(self.delays.get(dev,0.002))       # donanıma yazma süresi
                    with self.lock: self.log.append((time.perf_counter(),dev,cols))
                elif pkt==0:
                    c.sendall(b"ORGB"+struct.pack("<III",0,0,4)+struct.pack("<I",4))
        except Exception:
            c.close()
    def last_color(self, dev):
        with self.lock:
            for t,d,cols in reversed(self.log):
                if d==dev: return t, cols
        return None, None

"""WLED şeritleri: ağda bulma ve OpenRGB'nin E1.31 cihaz listesine ekleme / silme. Işığı OpenRGB sürer (kanal.Lane); burada yalnızca kurulum var.
DDP değil E1.31: OpenRGB'nin DDP'si son rengi hep yineler, RGB Studio kapanınca WLED kendi ayarına dönemezdi.

Bağlı olduğu modüller: telefon (bu bilgisayarın ağ adresleri)
"""

import ipaddress
import json
import os
import select
import shutil
import socket
import struct
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from .telefon import adresler

AYAR = os.path.join(os.environ.get("APPDATA", ""), "OpenRGB", "OpenRGB.json")
KAPI = 80
MDNS = ("224.0.0.251", 5353)
EVREN = 510                 # bir evrende 170 LED: WLED'in varsayılan "Multi RGB" düzeni
EN_COK = 9 * 170            # WLED art arda 9 evren dinler
_SORU = struct.pack(">6H", 0, 0, 1, 0, 0, 0) + b"\x05_wled\x04_tcp\x05local\0" + struct.pack(">2H", 12, 0x8001)      # PTR, cevap doğrudan bize


def _ip(ip):
    """Yerel ağdaki IPv4 adresi (düzgün yazılmış); değilse ValueError."""
    a = ipaddress.IPv4Address(str(ip).strip())
    if not a.is_private:
        raise ValueError(ip)
    return str(a)


def bilgi(ip):
    """WLED'in kendisinden {ip, ad, led}; WLED değilse ya da cevap vermiyorsa None."""
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://{_ip(ip)}:{KAPI}/json/info", timeout=3) as y:
            v = json.loads(y.read(65536))
        led = int(v["leds"]["count"])
        if v.get("brand", "WLED") != "WLED" or led < 1:
            return None
        return {"ip": _ip(ip), "ad": str(v.get("name") or "WLED").strip()[:40] or "WLED", "led": min(led, EN_COK)}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def bul(sure=2.0):
    """Ağdaki WLED'ler (mDNS). Cevabın içi okunmaz: gönderen adrese `bilgi` ile sorulur."""
    soketler, bulunan = [], set()
    try:
        for yerel in adresler():                 # her ağ kartından ayrı sorulur
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            soketler.append(s)
            try:
                s.bind((yerel, 0))
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(yerel))
                s.sendto(_SORU, MDNS)
            except OSError:                      # kablosu çekili kart
                soketler.remove(s)
                s.close()
        son = time.monotonic() + sure
        while soketler and (kalan := son - time.monotonic()) > 0:
            for s in select.select(soketler, [], [], kalan)[0]:
                try:
                    bulunan.add(s.recvfrom(9000)[1][0])
                except OSError:
                    pass
    finally:
        for s in soketler:
            s.close()
    with ThreadPoolExecutor(8) as havuz:
        return sorted(filter(None, havuz.map(bilgi, bulunan)), key=lambda w: ipaddress.IPv4Address(w["ip"]))


def _oku():
    """OpenRGB'nin ayarları; dosya yoksa boş. Bozuksa ValueError (üstüne yazılmaz)."""
    try:
        with open(AYAR, encoding="utf-8") as f:
            v = json.load(f)
    except FileNotFoundError:
        return {}
    if not isinstance(v, dict):
        raise ValueError("OpenRGB.json")
    return v


def _liste(v):
    return [d for d in (v.get("E131Devices") or {}).get("devices") or [] if isinstance(d, dict)]


def ekli():
    """OpenRGB'ye kayıtlı E1.31 cihazları: [{ip, ad, led}]."""
    try:
        return [{"ip": d.get("ip", ""), "ad": d.get("name", ""), "led": d.get("num_leds", 0)} for d in _liste(_oku())]
    except (OSError, ValueError, AttributeError):
        return []


def yaz(ip, w=None):
    """ip'nin kaydını w ({ip, ad, led}) ile değiştirir; w yoksa siler. OpenRGB kapalıyken çağrılır: ayarını yalnızca açılırken okur."""
    v = _oku()
    kalan = [d for d in _liste(v) if d.get("ip") != ip]
    if w:
        kalan.append({"name": w["ad"], "ip": w["ip"], "num_leds": w["led"], "start_universe": 1, "start_channel": 1, "universe_size": EVREN})
        ayiklar = (v.get("Detectors") or {}).get("detectors")
        if isinstance(ayiklar, dict):
            ayiklar["E1.31"] = True              # OpenRGB'de kapatılmışsa cihaz hiç görünmezdi
    v["E131Devices"] = {**(v.get("E131Devices") or {}), "devices": kalan}
    os.makedirs(os.path.dirname(AYAR), exist_ok=True)
    with open(AYAR + ".tmp", "w", encoding="utf-8") as f:
        f.write(json.dumps(v, ensure_ascii=False, indent=4))
        f.flush()
        os.fsync(f.fileno())
    if os.path.exists(AYAR):
        shutil.copy2(AYAR, AYAR + ".yedek")
    os.replace(AYAR + ".tmp", AYAR)

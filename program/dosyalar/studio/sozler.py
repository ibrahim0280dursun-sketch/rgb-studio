"""Çalan şarkının sözleri: LRCLIB'den (lrclib.net; ücretsiz, hesap istemez). Yalnızca telefondaki müzik widget'ında
sözler açıksa çağrılır: siteye şarkının adı ve sanatçısı gider. Diske yazılmaz, son şarkılar bellekte kalır.

Bağlı olduğu modüller: yok
"""
import functools
import json
import re
import urllib.parse
import urllib.request

ADRES = "https://lrclib.net/api/search?"
SURE_FARKI = 3                         # sn; bundan çok ayrılan kaydın zamanları bu parçaya uymaz
SINIR = 4 << 20                        # bayt
_EK = re.compile(r"\s*[(\[][^)\]]*(?:official|video|audio|lyric|visuali[sz]er|klip|clip|remaster|feat|ft\.|live|canlı|\bhd\b|\b4k\b)[^)\]]*[)\]]", re.I)
_ZAMAN = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")


def sade(ad, sanatci):
    """(ad, sanatçı): tarayıcıdaki videoların "Sanatçı - Şarkı (Official Video)" gibi adları sadeleşir."""
    ad = re.split(r"\s+-\s+[^-]*remaster", _EK.sub("", ad), flags=re.I)[0].strip()
    sanatci = re.sub(r"\s+-\s+Topic$|VEVO$", "", sanatci).strip()
    if " - " in ad:
        bas, son = (p.strip() for p in ad.split(" - ", 1))
        if not sanatci or bas.casefold().replace(" ", "") == sanatci.casefold().replace(" ", ""):
            ad, sanatci = son, bas
    return ad, sanatci


def satirlar(kayit, sure):
    """LRCLIB kaydından [[saniye | None, satır]]; zamanlar süre tutuyorsa kullanılır."""
    if kayit.get("syncedLyrics") and (not sure or abs((kayit.get("duration") or 0) - sure) <= SURE_FARKI):
        l = []
        for satir in kayit["syncedLyrics"].splitlines():
            yazi = _ZAMAN.sub("", satir).strip()
            l += [[round(int(d) * 60 + float(s), 2), yazi] for d, s in _ZAMAN.findall(satir)]      # nakaratta bir satırın birden çok zamanı olabilir
        if l:
            return sorted(l, key=lambda x: x[0])
    return [[None, s.strip()] for s in (kayit.get("plainLyrics") or "").strip().splitlines()]


def _ara(**soru):
    istek = urllib.request.Request(ADRES + urllib.parse.urlencode(soru), headers={"User-Agent": "Mozilla/5.0"})
    # en çok iki istek: telefon yanıtı 8 sn bekler
    with urllib.request.urlopen(istek, timeout=3.5) as y:
        return [k for k in json.loads(y.read(SINIR)) if k.get("syncedLyrics") or k.get("plainLyrics")]


@functools.lru_cache(32)               # hata saklanmaz: bağlantı gelince yeniden denenir
def bul(ad, sanatci, sure=0):
    """Sözler; bulunamazsa []. İnternet yoksa OSError."""
    ad, sanatci = sade(ad, sanatci)
    if not ad:
        return []
    kayitlar = _ara(track_name=ad, **({"artist_name": sanatci} if sanatci else {}))
    if not kayitlar and " - " in ad:   # kanal adı sanatçı değil: başlığın kendisi "Sanatçı - Şarkı"
        kayitlar = _ara(q=ad.replace(" - ", " "))
    # sanatçı bilinmiyorsa aynı adlı başka şarkı gelebilir: süresi de tutmalı
    if not sanatci:
        kayitlar = [k for k in kayitlar if sure and abs((k.get("duration") or 0) - sure) <= SURE_FARKI]
    if not kayitlar:
        return []
    return satirlar(min(kayitlar, key=lambda k: (abs((k.get("duration") or 0) - sure) > SURE_FARKI if sure else False, not k.get("syncedLyrics"),
                                                 abs((k.get("duration") or 0) - sure) if sure else 0)), sure)

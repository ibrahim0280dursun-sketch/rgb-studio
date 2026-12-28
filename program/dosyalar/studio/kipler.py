"""Modlar sayfası (bilgisayarda ve telefonda tek liste): ışıklar + masaüstü rengi + açılacaklar, tek dokunuşla.
Kodda "kip" denir: "mod" ışık efektinin anahtarıdır (modlar.py). Aynı kipe yeniden dokununca önceki ışık ve duvar kağıdı döner.

Ayar "kipler": [{"id", "ad", "isik": "ayni" | "kisik" | "kapali" | "sema:<ad>", "duvar": [ekran sırasıyla "#rrggbb" | "#rrggbbaa" | None], "ac": [{"ad", "ac", "ekran"}],
  "parlak": {monitörün anahtarı: %} (monitor.py; eski kiplerde yok), "eq": "" | ekolayzır ayarının adı (eski kiplerde yok), "oto": {"exe": ["oyun.exe"], "bas": "23:00", "bit": "07:00"}}]   (oto: kendiliğinden açılma; eski kiplerde yok)
Ayar "kip_onceki": şemalı / kısık kip açıkken önceki ışıklar; program kip açıkken kapanırsa sonraki açılışta geri yüklenir ("kip_eq": ekolayzırınki, Kopru._kip_eq; "kip_parlak": ekranların önceki parlaklığı).

Kendiliğinden açılma (Sistem > Özellikler'deki "oto_program" ve "oto_saat" açıksa): Kopru._kip_izle üç saniyede bir oto_bak() çağırır. Program çalışırken ya da saat aralığındayken kip açılır, bitince
kapanır; program saatten önce gelir. Elle açılan kipe dokunulmaz, elle kapatılan kip koşulu bitip yeniden başlayana dek açılmaz.
Kendiliğinden açılan kip "ac" listesini açmaz: öne gelen pencere oyunu böler.

Bağlı olduğu modüller: ayarlar, ekolayzir, ekranda, monitor, ozellikler, sahne, surec, zemin
"""

import os
import re
import threading
import time
import uuid

from . import ekolayzir, ekranda, ozellikler
from .ayarlar import tr_key
from .monitor import MONITOR
from .sahne import pct_from_speed
from .surec import surecler
from .zemin import Zemin

EN_COK = 8                                 # bir kipte en çok kaç ekran / açılacak
KISIK = 25                                 # "Kısık" ışığın parlaklığı (%)
SAAT = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
BEKLE_SN = 15                              # sıradaki, öncekinin penceresi yerleşince (en geç bu kadar sonra) açılır


def calisanlar():
    """Çalışan programların adları ("oyun.exe")."""
    return {p.ad.lower() for p in surecler()}


def saatinde(oto, simdi):
    """simdi ("HH:MM") aralıkta mı? 23:00 - 07:00 geceyi aşar."""
    bas, bit = oto["bas"], oto["bit"]
    return bool(bas) and (bas <= simdi < bit if bas < bit else simdi >= bas or simdi < bit)


class Kipler:
    def __init__(self, app, ekran, eq):
        """eq(ad): ekolayzır ayarını uygular; eq(None): öncekine döner."""
        self._app, self._ekran, self._zemin, self._kilit = app, ekran, Zemin(), threading.Lock()
        self._acik = self._guc = None      # açık kipin kimliği; ondan önce ışıklar açık mıydı (None: kip ışığa dokunmadı)
        self._oto = None                   # kendiliğinden açılan kip (açıksa)
        self._red = set()                  # kullanıcının kapattıkları: koşulları bitene dek kendiliğinden açılmaz
        self._eq = eq
        self._isik_don()
        self._parlak_don()
        eq(None)

    def durum(self):
        return {"liste": self._app.s["kipler"], "acik": self._acik}

    def _bul(self, kid):
        k = next((k for k in self._app.s["kipler"] if k["id"] == kid), None)
        if not k:
            raise ValueError("Bu mod silinmiş")
        return k

    def acacak_mi(self, kid):
        """Dokununca uygulama ya da site açılacak mı (telefonda ayrı izin ister)?"""
        return kid != self._acik and bool(self._bul(kid)["ac"])

    def degistir(self, kid):
        with self._kilit:
            if kid == self._acik:
                self._red.add(kid)
                return self._kapat()
            k = self._bul(kid)
            self._sema(k)                  # şeması silinmişse açık kip bozulmadan hata versin
            if self._oto:
                self._red.add(self._oto)
            self._kapat()
            self._uygula(k)
        if k["ac"]:
            threading.Thread(target=self._ac, args=(k,), name="kip", daemon=True).start()

    def oto_bak(self, simdi=None):
        """Koşullara göre kip açar / kapatır; bir şey değiştiyse True."""
        with self._kilit:
            liste = [(k["id"], k["oto"]) for k in self._app.s["kipler"] if k.get("oto")]
            program, saat = (ozellikler.acik(self._app.s, x) for x in ozellikler.OTOMATIK)
            adlar = calisanlar() if program and any(o["exe"] for _, o in liste) else set()
            simdi = simdi or time.strftime("%H:%M")
            uyan = [i for i, o in liste if adlar.intersection(o["exe"])]
            uyan += [i for i, o in liste if saat and saatinde(o, simdi) and i not in uyan]
            self._red &= set(uyan)
            if self._acik and not self._oto:         # elle açıldı
                return False
            hedef = next((i for i in uyan if i not in self._red), None)
            if hedef == self._acik:
                return False
            if hedef:
                k = self._bul(hedef)
                try:
                    self._sema(k)
                except ValueError:                   # şeması silinmiş: üç saniyede bir yeniden denenmesin
                    self._red.add(hedef)
                    raise
            self._kapat()
            if hedef:
                self._uygula(k)
                self._oto = hedef
            return True

    def kapat(self):
        """Açık kip varsa kapatır (Modlar özelliği kapatılıyor)."""
        with self._kilit:
            self._kapat()

    def _sema(self, k):
        if not k["isik"].startswith("sema:"):
            return None
        s = next((p for p in self._app.layout_presets if p["name"] == k["isik"][5:]), None)
        if not s:
            raise ValueError(f"\"{k['isik'][5:]}\" şeması artık yok. Modu düzenleyip başka ışık seç.")
        return s

    def _uygula(self, k):
        a, sema = self._app, self._sema(k)
        if k["isik"] != "ayni":
            self._guc = a.power
            if sema:
                a.s["kip_onceki"] = {**a._preset_data(), "zone_bright": dict(a.zone_bright), "ortak_hiz": a.ortak_hiz, "genel": a._current_settings()}
                a._apply_preset(sema)
            elif k["isik"] == "kisik":
                a.s["kip_onceki"] = {"parlaklik": a.bright_pct, "zone_bright": dict(a.zone_bright)}
                a._parlaklik_ver(KISIK, en_cok=True)
            if k["isik"] != "kisik":       # kapalı ışık kısılınca yanmasın
                self._gucu_yaz(bool(sema))
        self._zemin.goster(k["duvar"])
        self._parlak_ver(k.get("parlak"))
        self._acik = k["id"]
        if k.get("eq"):
            self._eq(k["eq"])

    def _kapat(self):
        if self._acik is None:
            return
        self._acik = self._oto = None
        self._zemin.goster([])
        self._parlak_don()
        self._isik_don()
        self._eq(None)
        if self._guc is not None:
            self._gucu_yaz(self._guc)
            self._guc = None

    def _parlak_ver(self, parlak):
        if not parlak or not ozellikler.acik(self._app.s, "parlaklik"):
            return
        MONITOR.oku()                      # monitörün kendi düğmesiyle değişmiş olabilir: döneceği değer taze olsun
        onceki = {m["k"]: m["v"] for m in MONITOR.durum() if m["k"] in parlak and m["v"] is not None}      # okunamayana dokunulmaz: geri alınamazdı
        self._app.s["kip_parlak"] = onceki
        MONITOR.ayarla({i: parlak[i] for i in onceki})

    def parlak_don(self):
        """Açık kip sürerken ekranları önceki parlaklığına döndürür (Ekran parlaklığı özelliği kapatılıyor)."""
        with self._kilit:
            self._parlak_don()

    def _parlak_don(self):
        onceki, self._app.s["kip_parlak"] = self._app.s.get("kip_parlak"), None
        if onceki:
            MONITOR.ayarla(onceki)

    def _gucu_yaz(self, acik):
        with self._app.lock:
            self._app.power = acik
        self._app.wake.set()

    def _isik_don(self):
        a, p = self._app, self._app.s.get("kip_onceki")
        if not p:
            return
        a.s["kip_onceki"] = None
        if "parlaklik" in p:               # kısılmıştı: o arada değişen efekt ve renkler kalır
            a.zone_bright = dict(p.get("zone_bright") or {})
            return a._set_sliders(bright=p["parlaklik"])
        a._apply_preset(p)
        g = p["genel"]
        a.palette = [{"rgb": tuple(c["rgb"]), "on": c["on"]} for c in g["palette"]]
        a._sync_palette()
        a._set_sliders(pct_from_speed(g["speed"]), g["brightness"], g["intensity"])

    def _ac(self, k):
        for x in k["ac"]:
            if self._acik != k["id"]:      # bu arada kapatıldı
                return
            self._ekran.ac(x["ac"], x["ekran"], BEKLE_SN)

    def kaydet(self, kip):
        """Yeni ya da var olan kip; sayfadan ve telefondan gelir, her alan doğrulanır."""
        with self._kilit:
            s = self._app.s
            eski = next((k for k in s["kipler"] if k["id"] == kip.get("id")), None)
            yeni = self._temiz(kip, eski)
            self._sema(yeni)
            s["kipler"] = [yeni if k is eski else k for k in s["kipler"]] if eski else [*s["kipler"], yeni]
            if eski and yeni["id"] == self._acik:      # açık olan düzenlendi: yeni hâli hemen görünsün
                oto = self._oto
                self._kapat()
                self._uygula(yeni)
                self._oto = oto

    def _temiz(self, kip, eski):
        ad, isik, duvar, ac = str(kip.get("ad") or "").strip()[:40], str(kip.get("isik")), kip.get("duvar") or [], kip.get("ac") or []
        if not ad:
            raise ValueError("Moda bir ad ver")
        if isik not in ("ayni", "kisik", "kapali") and not isik.startswith("sema:"):
            raise ValueError("Işık seçimi geçersiz")
        if len(duvar) > EN_COK or len(ac) > EN_COK:
            raise ValueError(f"Bir modda en çok {EN_COK} açılacak olabilir")
        if any(r is not None and not re.fullmatch(r"#[0-9a-f]{6}([0-9a-f]{2})?", str(r)) for r in duvar):
            raise ValueError("Duvar kağıdı rengi geçersiz")
        parlak = kip.get("parlak") or {}
        if not isinstance(parlak, dict) or len(parlak) > EN_COK or any(not isinstance(v, int) or not 0 <= v <= 100 or len(i) > 200 for i, v in parlak.items()):
            raise ValueError("Ekran parlaklığı geçersiz")
        eq = str(kip.get("eq") or "")
        if eq and not ekolayzir.bul(self._app.s["eq"], eq):
            raise ValueError(f"\"{eq}\" ekolayzır ayarı artık yok. Başka ayar seç.")
        bilinen = {x["ac"] for x in (eski or {}).get("ac", [])}
        temiz = []
        for x in ac:
            hedef, ekran = str(x["ac"]), int(x["ekran"])
            if not (hedef in bilinen or ekranda.ADRES.fullmatch(hedef) or any(u["ac"] == hedef for u in ekranda.uygulamalar())):
                raise ValueError("Bu adres ya da uygulama eklenemez")
            temiz.append({"ad": str(x["ad"]).strip()[:40], "ac": hedef, "ekran": max(0, min(EN_COK - 1, ekran))})
        oto = kip.get("oto") or {}
        exe = sorted({os.path.basename(str(x)).strip().lower() for x in oto.get("exe") or []} - {""})
        bas, bit = str(oto.get("bas") or ""), str(oto.get("bit") or "")
        if len(exe) > EN_COK or any(not x.endswith(".exe") for x in exe):
            raise ValueError(f"Otomatik için en çok {EN_COK} program (.exe) seçilebilir")
        if (bas or bit) and not (SAAT.fullmatch(bas) and SAAT.fullmatch(bit) and bas != bit):
            raise ValueError("Otomatik için başlangıç ve bitiş saatini yaz; ikisi aynı olamaz")
        return {"id": eski["id"] if eski else uuid.uuid4().hex[:8], "ad": ad, "isik": isik, "duvar": list(duvar), "parlak": dict(parlak), "ac": temiz, "eq": eq,
                "oto": {"exe": exe, "bas": bas, "bit": bit}}

    def sil(self, kid):
        with self._kilit:
            if kid == self._acik:
                self._kapat()
            self._app.s["kipler"] = [k for k in self._app.s["kipler"] if k["id"] != kid]

    def sema_ad(self, eski, yeni):
        """Şemanın adı değişti: onu kullanan kipler de izlesin."""
        self._app.s["kipler"] = [{**k, "isik": "sema:" + yeni} if k["isik"] == "sema:" + eski else k for k in self._app.s["kipler"]]

    def eq_silindi(self, ad):
        """Ekolayzır ayarı silindi: onu kullanan kipler ekolayzıra dokunmasın."""
        self._app.s["kipler"] = [{**k, "eq": ""} if tr_key(k.get("eq") or "") == tr_key(ad) else k for k in self._app.s["kipler"]]

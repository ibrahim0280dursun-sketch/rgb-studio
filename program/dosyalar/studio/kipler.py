"""Modlar sayfası (bilgisayarda ve telefonda tek liste): ışıklar + masaüstü rengi + açılacaklar, tek dokunuşla.
Kodda "kip" denir: "mod" ışık efektinin anahtarıdır (modlar.py). Aynı kipe yeniden dokununca önceki ışık ve duvar kağıdı döner.

Ayar "kipler": [{"id", "ad", "isik": "ayni" | "kapali" | "sema:<ad>", "duvar": [ekran sırasıyla "#rrggbb" | None], "ac": [{"ad", "ac", "ekran"}]}]
Ayar "kip_onceki": şemalı kip açıkken önceki ışıklar; program kip açıkken kapanırsa sonraki açılışta geri yüklenir.

Bağlı olduğu modüller: ekranda, sahne, zemin
"""

import re
import threading
import uuid

from . import ekranda
from .sahne import pct_from_speed
from .zemin import Zemin

EN_COK = 8                                 # bir kipte en çok kaç ekran / açılacak
BEKLE_SN = 15                              # sıradaki, öncekinin penceresi yerleşince (en geç bu kadar sonra) açılır


class Kipler:
    def __init__(self, app, ekran):
        self._app, self._ekran, self._zemin, self._kilit = app, ekran, Zemin(), threading.Lock()
        self._acik = self._guc = None      # açık kipin kimliği; ondan önce ışıklar açık mıydı (None: kip ışığa dokunmadı)
        self._isik_don()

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
                return self._kapat()
            k = self._bul(kid)
            self._sema(k)                  # şeması silinmişse açık kip bozulmadan hata versin
            self._kapat()
            self._uygula(k)
        if k["ac"]:
            threading.Thread(target=self._ac, args=(k,), name="kip", daemon=True).start()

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
                a.s["kip_onceki"] = {**a._preset_data(), "genel": a._current_settings()}
                a._apply_preset(sema)
            self._gucu_yaz(bool(sema))
        self._zemin.goster(k["duvar"])
        self._acik = k["id"]

    def _kapat(self):
        if self._acik is None:
            return
        self._acik = None
        self._zemin.goster([])
        self._isik_don()
        if self._guc is not None:
            self._gucu_yaz(self._guc)
            self._guc = None

    def _gucu_yaz(self, acik):
        with self._app.lock:
            self._app.power = acik
        self._app.wake.set()

    def _isik_don(self):
        a, p = self._app, self._app.s.get("kip_onceki")
        if not p:
            return
        a.s["kip_onceki"] = None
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
                self._kapat()
                self._uygula(yeni)

    def _temiz(self, kip, eski):
        ad, isik, duvar, ac = str(kip.get("ad") or "").strip()[:40], str(kip.get("isik")), kip.get("duvar") or [], kip.get("ac") or []
        if not ad:
            raise ValueError("Moda bir ad ver")
        if isik not in ("ayni", "kapali") and not isik.startswith("sema:"):
            raise ValueError("Işık seçimi geçersiz")
        if len(duvar) > EN_COK or len(ac) > EN_COK:
            raise ValueError(f"Bir modda en çok {EN_COK} açılacak olabilir")
        if any(r is not None and not re.fullmatch(r"#[0-9a-f]{6}", str(r)) for r in duvar):
            raise ValueError("Duvar kağıdı rengi geçersiz")
        bilinen = {x["ac"] for x in (eski or {}).get("ac", [])}
        temiz = []
        for x in ac:
            hedef, ekran = str(x["ac"]), int(x["ekran"])
            if not (hedef in bilinen or ekranda.ADRES.fullmatch(hedef) or any(u["ac"] == hedef for u in ekranda.uygulamalar())):
                raise ValueError("Bu adres ya da uygulama eklenemez")
            temiz.append({"ad": str(x["ad"]).strip()[:40], "ac": hedef, "ekran": max(0, min(EN_COK - 1, ekran))})
        return {"id": eski["id"] if eski else uuid.uuid4().hex[:8], "ad": ad, "isik": isik, "duvar": list(duvar), "ac": temiz}

    def sil(self, kid):
        with self._kilit:
            if kid == self._acik:
                self._kapat()
            self._app.s["kipler"] = [k for k in self._app.s["kipler"] if k["id"] != kid]

    def sema_ad(self, eski, yeni):
        """Şemanın adı değişti: onu kullanan kipler de izlesin."""
        self._app.s["kipler"] = [{**k, "isik": "sema:" + yeni} if k["isik"] == "sema:" + eski else k for k in self._app.s["kipler"]]

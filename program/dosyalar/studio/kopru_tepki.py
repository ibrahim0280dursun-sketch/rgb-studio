"""Kopru'nun Işıklar sayfasındaki Tepkiler (tuş / tık tepkileri, kısayollar, kilit tuşları) ve Mod sekmeleri (ısı uyarısı, oyun ışığı, bildirim ışığı).
Kopru mixin'i: kurallar kopru.py'nin başında, alanlar `Kopru.__init__`'te.

Bağlı olduğu modüller: ayarlar, isi, kopru_isik, oyun_isik, ozellikler, tepkiler
"""

from . import ozellikler
from .ayarlar import to_hex
from .isi import ISI, KAYNAKLAR
from .kopru_isik import _renkler, _rgb
from .oyun_isik import OYUN, oyun_ayari, OYUN_TEPKILERI
from .tepkiler import clean_react_time, hotkey_label, INPUT, KB_REACTIONS, MOUSE_REACTIONS


class KopruTepki:
    # ---- tepkiler, kısayollar, kilit tuşları ----
    def tepki(self, tur, secenek):
        if secenek in (KB_REACTIONS if tur == "kb" else MOUSE_REACTIONS):
            self._app._set_reaction("kb" if tur == "kb" else "ms", secenek)
        return self._isik()

    def tepki_isik(self, tur, renk):
        """Tuş ışığı tepkisinin rengi ("kb" klavye, "ms" fare); renk boşsa program tepki renklerinden kendisi seçer."""
        a, tur = self._app, "kb" if tur == "kb" else "ms"
        c = next((tuple(x["rgb"]) for x in _renkler([{"rgb": renk, "on": True}])), None) if renk else None
        with a.lock:
            a.react_light = {**a.react_light, tur: c}
        return self._isik()

    def tepki_sure(self, tur, saniye):
        """Tuş ışığının süresi ("kb" klavye, "ms" fare; sn); 0: türün kendi süresi."""
        a, tur = self._app, "kb" if tur == "kb" else "ms"
        with a.lock:
            a.react_time = clean_react_time({**a.react_time, tur: saniye})
        return self._isik()

    def renk_gecis(self, k):
        self._app._set_color_switch("random" if k == "random" else "list")
        return self._isik()

    def tepki_renkleri(self, liste):
        a = self._app
        cols = [c["rgb"] for c in _renkler(liste)] or [(255, 0, 0)]
        with a.lock:
            a.react_colors = cols
        self._kaydet()
        return [{"rgb": to_hex(c), "on": True} for c in cols]

    def kisayol_basla(self):
        """Kısayol penceresi açıldı: tuşlar dinlenmeye başlar (kisayol_durum ile okunur)."""
        INPUT.start()
        INPUT.diag.clear()
        INPUT.diag_on = True
        INPUT.start_capture()

    def kisayol_durum(self):
        cap = INPUT.capture
        keys = sorted(cap) if cap else []
        return {"tuslar": keys, "etiket": hotkey_label(keys) if keys else "", "bitti": bool(INPUT.capture_done),
                "olaylar": [f"{src:5} {text}" for _, src, text in list(INPUT.diag)[-6:]], "hata": INPUT.error or ""}

    def kisayol_bitir(self):
        INPUT.stop_capture()
        INPUT.diag_on = False

    def kisayol_kaydet(self, tuslar, eylem, index=None):
        a = self._app
        if not tuslar and index is not None and 0 <= index < len(a.hotkeys):
            tuslar = list(a.hotkeys[index]["keys"])           # yalnızca eylem değişti
        if not tuslar or not a._add_hotkey(list(tuslar), eylem, index):
            return {"hata": "Önce tuşlara bas."}
        self.kisayol_bitir()
        return self._isik()

    def kisayol_sil(self, i):
        self._app._remove_hotkey(int(i))
        return self._isik()

    def kisayol_tani(self):
        return self._app._save_key_diag()

    def _oyun_yaz(self, **degis):
        """Oyun ışığı ayarını tamamlayıp saklar ve uygular (`_ozellik_kilit` içinde çağrılır). Dönüş: hata metni ya da ""."""
        s, ayar = self._app.s, {**oyun_ayari(self._app.s), **degis}
        s["oyun_isik"] = {k: ayar[k] for k in ("acik", "anahtar")}
        s["oyun_tepki"] = {k: ayar[k] for k in (*dict(OYUN_TEPKILERI), "haric")}
        return OYUN.uygula({**ayar, "acik": ozellikler.calisir(s, "oyun")}, self._app.wake)

    def oyun_isik(self, anahtar, acik):
        """Oyun ışıklarını ("acik") ya da tepkilerinden birini açar / kapatır."""
        if anahtar == "acik" or anahtar in dict(OYUN_TEPKILERI):
            with self._ozellik_kilit:
                self._oyun_yaz(**{anahtar: bool(acik)})
            self._kaydet()
        return self._isik()

    def kilit(self, anahtar, acik):
        a = self._app
        if anahtar in ("caps", "num", "scroll"):
            with a.lock:
                a.lock_keys[anahtar] = bool(acik)
        elif anahtar == "yanip":
            with a.lock:
                a.lock_flash = bool(acik)
        a._update_lock_info()
        a.wake.set()
        return self._isik()

    def kilit_renk(self, renk, yanip=False):
        a = self._app
        rgb = _rgb(renk)
        with a.lock:
            if yanip:
                a.lock_flash_color = rgb
            else:
                a.lock_color = rgb
        a._update_lock_info()
        return self._isik()

    # ---- bildirim ışığı (bildirim.py; özelliğin kendisi: ozellik("bildirim", ...)) ----
    def _bildirim(self):
        a = self._app
        return {"acik": a.s["bildirim_isik"]["acik"], "hata": a.bildirimler.hata}

    def bildirim_ac(self, acik):
        self._app._bildirim_ayarla(lambda v: v.update(acik=bool(acik)))
        self._app.wake.set()
        return self._isik()

    def bildirim_uygulama(self, k, acik, renk):
        renk = to_hex(_rgb(renk))

        def degis(v):
            for u in v["uygulamalar"]:
                if u["k"] == k:
                    u.update(acik=bool(acik), renk=renk)
        self._app._bildirim_ayarla(degis)
        return self._isik()

    # ---- hangi olayda hangi cihaz yanar (Mod sekmesi ve sahnedeki şerit) ----
    def _mod_olaylari(self, oyun):
        """{mod: [{"k", "ad", "acik", "cihazlar": ışığı yanacak bölgeler, ...}]}. Isı ve oyunda çıkarılanlar saklanır (yeni takılan cihaz da
        yansın), bildirimde seçilenler. oyun: oyun_ayari()."""
        a = self._app
        with a.lock:
            hepsi = [t["id"] for t in a.scene_ui]
        kalan = lambda haric: [z for z in hepsi if z not in haric]
        return {"isi": [{"k": k, "ad": KAYNAKLAR[k], "acik": u["acik"], "derece": u["derece"], "cihazlar": kalan(u["haric"])} for k, u in ISI.ayar["uyarilar"].items()],
                "oyun": [{"k": k, "ad": ad, "acik": oyun[k], "cihazlar": kalan(oyun["haric"][k])} for k, ad in OYUN_TEPKILERI],
                "bildirim": [{**u, "cihazlar": [z for z in hepsi if z in a._bildirim_bolgeleri(u)]} for u in a.s["bildirim_isik"]["uygulamalar"]]}

    def mod_cihaz(self, mod, idler, ekle, olay=None):
        """Cihazları moda ("isi" / "oyun" / "bildirim") ekler ya da moddan çıkarır; olay verilirse (kaynak, tepki, uygulama) yalnızca onda."""
        a, idler = self._app, {str(z) for z in idler}
        yeni = lambda eski, kat: sorted(set(eski) | idler if kat else set(eski) - idler)
        secili = lambda k: olay in (None, k)
        if mod == "isi":
            return self.isi_ayar("uyarilar", {k: {**u, "haric": yeni(u["haric"], not ekle)} if secili(k) else u for k, u in ISI.ayar["uyarilar"].items()})
        if mod == "oyun":
            with self._ozellik_kilit:
                self._oyun_yaz(haric={k: yeni(h, not ekle) if secili(k) else h for k, h in oyun_ayari(a.s)["haric"].items()})
        elif mod == "bildirim":
            def degis(v):
                for u in v["uygulamalar"]:
                    if secili(u["k"]):
                        u["cihazlar"] = yeni(a._bildirim_bolgeleri(u), ekle)
            a._bildirim_ayarla(degis)
        return self._isik()

    def isi_kaynak(self, kaynak, acik, derece):
        """Isı uyarısının bir kaynağı ("CPU" / "Ekran kartı"): açık mı, kaç derecede."""
        u = ISI.ayar["uyarilar"]
        return self.isi_ayar("uyarilar", {**u, kaynak: {**u[kaynak], "acik": bool(acik), "derece": derece}})

    def mod_rengi(self, mod, renk):
        """Modun işaret rengi (başlığındaki nokta ve sahnedeki şerit); boşsa ilk rengi."""
        if mod in ("isi", "oyun", "bildirim"):
            s = self._app.s
            s["mod_renk"] = {**{k: r for k, r in s["mod_renk"].items() if k != mod}, **({mod: to_hex(_rgb(renk))} if renk else {})}
        return self._isik()

    def kilit_goster(self):
        return len(self._app._show_lock_leds())

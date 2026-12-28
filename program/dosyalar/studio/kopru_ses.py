"""Kopru'nun Ses sayfası, ekolayzır kartı ve ses düzeyleri.
Kopru mixin'i: kurallar kopru.py'nin başında, alanlar `Kopru.__init__`'te.

Bağlı olduğu modüller: ayarlar, coklu_cikis, ekolayzir, medya, ozellikler, ses, ses_cikis, ses_duzey, ses_eklenti, sozler, tuslar
"""
import hashlib

from . import ayarlar
from .ayarlar import tr_key
from .ekolayzir import bant_temizle, BANTLAR, bul, DUZ, guc_temizle, HAZIR
from .ses import AUDIO, com_init
from . import medya, ses_duzey, ses_eklenti, sozler
from .coklu_cikis import COKLU
from .ses_cikis import (audio_birlikte, audio_forget, audio_hide, audio_move, audio_rows, default_mic_id, default_speaker_id, ek_cikislar, list_mics,
                        list_speakers, OUTPUTS, PIL_ESIK, sanal, set_default_mic, set_default_speaker)
from .tuslar import send_key
from .ozellikler import KAPALI

# eklentinin durumu (ses_eklenti.durum): (yazı, sorun mu, düğme)
EQ_DURUM = {
    "bekliyor": ("Kuruldu. Bilgisayarı yeniden başlatınca çalışmaya başlar.", False, ""),
    "kapandi": ("Eklenti, Windows'un ses motoru çöktüğü için devreden çıkarıldı. Sesin olduğu gibi çalar.", True, "Yeniden dene"),
    "takisiz": ("Ekolayzır bu ses çıkışına takılı değil.", True, "Çıkışa tak"),
    "eski": ("Eklentinin yeni sürümü var. Yenileyene kadar ses eskisi gibi çalar, Ses gücü çalışmaz.", False, "Yenile"),
}


class KopruSes:
    # ================= Ses sayfası =================
    def ses(self):
        a = self._app
        eq = a.s["eq"]["cihaz"]
        rows = audio_rows(a.s, OUTPUTS.view)
        if a.s["eq"]["cihaz"] is not eq:
            ses_eklenti.yaz(a.s)
        if rows is not None:
            rows["otomatik"], rows["mikrofon"] = bool(a.s.get("audio_auto")), bool(a.s.get("audio_mic", True))
            rows["pil_uyari"] = a.s.get("pil_uyari")
            for d in rows["shown"]:
                d["pil"] = OUTPUTS.pil_yazi(d["name"]) if d["active"] else ""
                if d["state"] == "together" and d["id"] in COKLU.acilmayan:
                    d["state"] = "failed"
        return rows

    def ses_tara(self):
        """Yenile düğmesi: ses cihazlarını 3 sn'lik taramayı beklemeden yeniden okur, artık olmayanları listeden siler."""
        com_init()
        try:
            OUTPUTS.step()
        except Exception as e:
            return {"hata": f"Ses cihazları okunamadı: {e}"}
        self.ses()                                  # önce: yeni kimlik alan cihaz eskisinin sırasını devralsın
        audio_forget(self._app.s, OUTPUTS.view["active"])
        return self._kaydet_ses()

    def ses_tasi(self, dev, adim):
        audio_move(self._app.s, dev, int(adim))
        return self._kaydet_ses()

    def ses_gizle(self, dev, gizle):
        audio_hide(self._app.s, dev, bool(gizle))
        return self._kaydet_ses()

    def _ana_cikis(self, dev):
        set_default_speaker(dev)
        AUDIO.rebind = True             # şarkı modu yeni cihazı dinlesin
        if OUTPUTS.view:
            OUTPUTS.view = {**OUTPUTS.view, "cur": dev}      # 3 sn'lik taramayı bekleme
        self._app.uiq.put(("audio", None))

    def _birlikte(self, dev, ac):
        self._ses_izni()
        yeni = audio_birlikte(self._app.s, dev, bool(ac), {"active": list_speakers(), "cur": default_speaker_id()})
        if yeni:
            self._ana_cikis(yeni)
        self._app.uiq.put(("audio", None))
        self._kaydet()

    def ses_birlikte(self, dev, ac):
        """Ses sayfası: çıkışı aynı anda çalanlara ekler / çıkarır; varsayılan çıkarılırsa sıradaki çalan varsayılan olur."""
        try:
            self._birlikte(dev, ac)
        except (ValueError, PermissionError) as e:
            return {"hata": str(e)}
        return self.ses()

    def tel_birlikte(self, dev, ac):
        """Telefondan: ses_birlikte gibi."""
        self._birlikte(dev, ac)
        return self.ses_durum()

    def ses_otomatik(self, acik):
        self._app.s["audio_auto"] = bool(acik)
        OUTPUTS.refresh()
        return self._kaydet_ses()

    def pil_uyari(self, esik):
        """Kulaklığın pili bu %'ye inince klavye ışığı uyarır; 0: kapalı."""
        if esik in PIL_ESIK:
            self._app.s["pil_uyari"] = esik
            OUTPUTS.refresh()
        return self._kaydet_ses()

    def _kaydet_ses(self):
        self._kaydet()
        return self.ses()

    # ---- ekolayzır: Ses sayfasındaki kart (ekolayzir.py). Ayardaki listeler değiştirilmez, yenisi atanır ----
    def _eq_hedef(self):
        """Windows'un varsayılan ses çıkışı, son adımın gördüğü (cihaz taraması yapmaz); yoksa None."""
        return (OUTPUTS.view or {}).get("cur")

    def eq(self, hata=""):
        s, eq, hedef = self._app.s, self._app.s["eq"], self._eq_hedef()
        ad = (OUTPUTS.view or {}).get("active", {}).get(hedef) or (s.get("audio_names") or {}).get(hedef, hedef)
        durum = ses_eklenti.durum(hedef)
        acik = eq["acik"] and durum != "yok"         # eklenti dışarıdan kaldırılmış olabilir (Sesi onar)
        yazi, sorun, dugme = EQ_DURUM.get(durum, ("", False, "")) if acik else ("", False, "")
        if acik and durum == "takili" and not hata and not ses_eklenti.isliyor():
            try:
                if ses_duzey.caliyor():
                    yazi, sorun = "Ses çalıyor ama ekolayzırdan geçmiyor. Bilgisayarı yeniden başlat; düzelmezse eklentiyi kaldır.", True
            except OSError:
                pass                                # çıkış o an değişiyor
        return {"acik": acik, "guc": eq["guc"].get(hedef, 0), "kurulu": durum != "yok", "takili": durum in ("takili", "eski", "bekliyor"),
                "yazi": hata or yazi, "sorun": bool(hata) or sorun, "dugme": dugme,
                "hedef": {"id": hedef, "ad": ad} if hedef else None, "bant": list(eq["cihaz"].get(hedef, DUZ)), "bantlar": list(BANTLAR),
                "hazir": [{"ad": a, "bant": list(b)} for a, b in HAZIR.items()], "benim": eq["benim"]}

    def _eq_yaz(self, bitti=True):
        """Değişen ayarı eklentiye, bitti ise diske de yazar; dönüş: eq()."""
        if bitti:
            self._kaydet()
        return self.eq(ses_eklenti.yaz(self._app.s, self._eq_hedef()))

    def eq_kur(self):
        """Eklentiyi kurar ya da yeniler, bağlı ve gizli olmayan çıkışlara takar, ekolayzırı açar. Onayı sayfa sorar."""
        s, hedef = self._app.s, self._eq_hedef()
        if not self._acik("ses"):
            return {"hata": KAPALI}
        if not hedef:
            return {"hata": "Ses çıkışı bulunamadı"}
        gizli = s.get("audio_hidden") or []
        hata = ses_eklenti.engel() or ses_eklenti.calistir("kur", [hedef, *(i for i in OUTPUTS.view["active"] if i != hedef and i not in gizli)])
        if hata:
            return {"hata": hata}
        s["eq"]["acik"] = True
        return self._eq_yaz()

    def eq_kaldir(self):
        if hata := ses_eklenti.calistir("onar"):
            return {"hata": hata}
        self._app.s["eq"]["acik"] = False
        return self._eq_yaz()

    def eq_ac(self, acik):
        if acik and not self._acik("ses"):
            return {"hata": KAPALI}
        if acik and not ses_eklenti.kurulu():
            return {"hata": "Ekolayzır eklentisi kurulu değil"}
        self._app.s["eq"]["acik"] = bool(acik)
        return self._eq_yaz()

    def eq_bant(self, bant, bitti=True, hedef=None):
        """O anki çıkışın ayarı. Sürüklerken bitti=False: ayar dosyasına yazılmaz.
        hedef: sayfanın gösterdiği çıkış; ses bu arada başkasına geçtiyse hiçbir şey değişmez, güncel durum döner."""
        b, eq, simdiki = bant_temizle(bant), self._app.s["eq"], self._eq_hedef()
        if b is None or hedef is not None and not (isinstance(hedef, str) and hedef):
            return {"hata": "Ekolayzır ayarı geçersiz"}
        if hedef and hedef != simdiki:
            return self.eq()
        if not simdiki:
            return {"hata": "Ses çıkışı bulunamadı"}
        eq["cihaz"] = {**eq["cihaz"], simdiki: b}
        return self._eq_yaz(bitti)

    def eq_guc(self, guc, bitti=True, hedef=None):
        """Ses gücü (dB, -12..12): o anki çıkışın bütün sesi. bitti ve hedef: eq_bant gibi."""
        g, eq, simdiki = guc_temizle(guc), self._app.s["eq"], self._eq_hedef()
        if g is None:
            return {"hata": "Ses gücü geçersiz"}
        if hedef and hedef != simdiki:
            return self.eq()
        if not simdiki:
            return {"hata": "Ses çıkışı bulunamadı"}
        eq["guc"] = {**eq["guc"], simdiki: g}
        return self._eq_yaz(bitti)

    def eq_canli(self):
        """Çalan sesin bantlardaki düzeyi (dB, 0 en yüksek); yalnızca sayfa sordukça dinlenir. Dinlenemiyorsa boş liste."""
        return AUDIO.canli(BANTLAR) if self._acik("ses") else []

    def eq_kaydet(self, ad, bant=None):
        """Ayarı adıyla saklar; aynı ad kendi ayarının üstüne yazar.
        bant: düğmeye basıldığında ekranda duran bantlar (ad sorulurken çıkış değişebilir); yoksa o anki hedefinki."""
        ad, eq, hedef = ad.strip() if isinstance(ad, str) else "", self._app.s["eq"], self._eq_hedef()
        if not 1 <= len(ad) <= 30:
            return {"hata": "Ayara 1-30 harflik bir ad ver"}
        b = bant_temizle(bant)
        if bant is not None and b is None:
            return {"hata": "Ekolayzır ayarı geçersiz"}
        anahtar = tr_key(ad)                        # Türkçe büyük / küçük harf ayrımı yok
        if any(tr_key(h) == anahtar for h in HAZIR):
            return {"hata": "Bu ad hazır ayarlarda var."}
        if not hedef:
            return {"hata": "Ses çıkışı bulunamadı"}
        yeni, benim = {"ad": ad, "bant": b if b is not None else list(eq["cihaz"].get(hedef, DUZ))}, eq["benim"]
        eq["benim"] = ([yeni if tr_key(k["ad"]) == anahtar else k for k in benim] if any(tr_key(k["ad"]) == anahtar for k in benim)
                       else [*benim, yeni])
        self._kaydet()
        return self.eq()

    def eq_sil(self, ad):
        eq = self._app.s["eq"]
        if any(k["ad"] == ad for k in eq["benim"]):
            eq["benim"] = [k for k in eq["benim"] if k["ad"] != ad]
            self._kipler.eq_silindi(ad)
            self._kaydet()
        return self.eq()

    def _kip_eq(self, ad):
        """Açılan modun ekolayzır ayarını o anki çıkışa uygular; ad None: mod kapandı, önceki ayar döner.
        Mod açıkken elle değiştirilen bantlar ve elle kapatılan ekolayzır olduğu gibi kalır."""
        s, eq = self._app.s, self._app.s["eq"]
        if ad is None:
            o = s.get("kip_eq")
            if not o:
                return
            s["kip_eq"] = None
            if eq["cihaz"].get(o["dev"]) != o["yazilan"]:
                return
            cihaz = {d: b for d, b in eq["cihaz"].items() if d != o["dev"]}
            eq["cihaz"] = cihaz if o["bant"] is None else {**cihaz, o["dev"]: o["bant"]}
            eq["acik"] = eq["acik"] and o["acik"]
        else:
            k, hedef = bul(eq, ad), self._eq_hedef()
            if not (k and hedef and self._acik("ses") and ses_eklenti.kurulu()):
                return
            s["kip_eq"] = {"dev": hedef, "bant": eq["cihaz"].get(hedef), "acik": eq["acik"], "yazilan": k["bant"]}
            eq["cihaz"], eq["acik"] = {**eq["cihaz"], hedef: k["bant"]}, True
        ses_eklenti.yaz(s, self._eq_hedef())

    def _tel_eq(self):
        """Telefondaki ekolayzır bölümü; eklenti kurulu değilse None."""
        if not ses_eklenti.kurulu():
            return None
        eq, hedef = self._app.s["eq"], self._eq_hedef()
        bant = eq["cihaz"].get(hedef, DUZ)
        ayarlar = [*HAZIR.items(), *((k["ad"], k["bant"]) for k in eq["benim"])]
        return {"acik": eq["acik"], "secili": next((ad for ad, b in ayarlar if b == bant), "") if eq["acik"] else None, "ayarlar": [ad for ad, _ in ayarlar],
                "yazi": EQ_DURUM.get(ses_eklenti.durum(hedef), ("",))[0] if eq["acik"] else ""}

    def tel_eq(self, ad):
        """Telefondan: ayarı uygular ve ekolayzırı açar; ad None: kapatır. Eklenti telefondan kurulmaz."""
        self._ses_izni()
        if ad is not None:
            k = bul(self._app.s["eq"], str(ad))
            if not k:
                raise ValueError("Bu ekolayzır ayarı silinmiş")
            v = self.eq_bant(k["bant"])
            if v.get("hata"):
                raise ValueError(v["hata"])
        v = self.eq_ac(ad is not None)
        if v.get("hata"):
            raise ValueError(v["hata"])
        return self.ses_durum()

    # ---- ses düzeyleri: Ses sayfası ve telefondaki Ses bölümü (ses_duzey.py) ----
    def _ses_izni(self):
        if not self._acik("ses"):
            raise PermissionError(KAPALI)
        com_init()

    def ses_durum(self):
        """Ses çıkışları (Ses sayfasında gizlenenler hariç), ses girişleri, ana ses ve uygulamaların sesi."""
        self._ses_izni()
        gizli, simdiki, giris = self._app.s.get("audio_hidden") or [], default_speaker_id(), default_mic_id()
        cikislar = OUTPUTS.view["active"] if OUTPUTS.view and not OUTPUTS.error else {}      # izleyici 3 sn'de bir zaten okuyor
        if simdiki not in cikislar:                 # izleyici çalışmıyor ya da ses yeni takılan cihaza geçti
            cikislar = list_speakers()
        calan = [simdiki, *ek_cikislar(self._app.s, {"active": cikislar, "cur": simdiki})]
        return {"cihazlar": [{"id": i, "ad": ad, "secili": i == simdiki, "birlikte": i in calan, "eklenir": i == simdiki or not sanal(i),
                              "pil": OUTPUTS.pil_yazi(ad)}
                             for i, ad in cikislar.items() if i not in gizli or i == simdiki], "eq": self._tel_eq(), "piller": OUTPUTS.piller(),
                "girisler": [{"id": i, "ad": ad, "secili": i == giris} for i, ad in list_mics().items()], **ses_duzey.durum()}

    def ses_ayar(self, k, duzey=None, sessiz=None):
        """k: ses_duzey anahtarı ya da (birden çok uygulamayı ayarlayan kaydırıcı) anahtar listesi."""
        self._ses_izni()
        return any([ses_duzey.ayarla(x, duzey, sessiz) for x in (k[:40] if isinstance(k, list) else [k])])

    def ses_cihaz(self, dev):
        """Ses çıkışını elle seçer; otomatik geçiş açıksa cihazlar değişene kadar bu seçim kalır (OutputSwitch.step)."""
        self._ses_izni()
        if dev not in list_speakers():
            raise ValueError("Bu ses çıkışı artık bağlı değil")
        self._ana_cikis(dev)
        return self.ses_durum()

    def ses_giris(self, dev):
        """Ses girişini (mikrofon) elle seçer."""
        self._ses_izni()
        if dev not in list_mics():
            raise ValueError("Bu ses girişi artık bağlı değil")
        set_default_mic(dev)
        return self.ses_durum()

    def calan(self, elde=""):
        """Telefondaki müzik widget'ı: çalan parça ya da None. Resmi telefondakiyle (elde: kapak_no) aynıysa yeniden gitmez: `kapak` None."""
        self._ses_izni()
        c = medya.calan()
        if c and c.get("kapak"):
            c["kapak_no"] = hashlib.md5(c["kapak"].encode()).hexdigest()[:12]
            if c["kapak_no"] == elde:
                c["kapak"] = None
        return c

    def sozler(self, ad, sanatci, sure=0):
        """Telefondaki müzik widget'ı: çalan parçanın sözleri [[saniye | None, satır]]; bulunamazsa []."""
        self._ses_izni()
        return sozler.bul(str(ad)[:200], str(sanatci)[:200], float(sure or 0))

    def medya(self, is_):
        """Telefondan: o an çalan uygulamaya komut (tuşlardaki medya eylemiyle aynı yol)."""
        self._ses_izni()
        send_key({"onceki": "vk:B1", "oynat": "vk:B3", "sonraki": "vk:B0", "ses_ac": "vk:AF", "ses_kis": "vk:AE"}[is_], True)
        return True

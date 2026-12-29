"""Kopru'nun Görev çubuğu sayfası, renk uyumu ve temalar.
Kopru mixin'i: kurallar kopru.py'nin başında, alanlar `Kopru.__init__`'te.

Bağlı olduğu modüller: ayarlar, duvar_studio, gorev_cubugu, kayit, ozellikler, renk_uyumu, tema, yazitipi
"""

import json
import os
import subprocess
import time
import webbrowser

from . import ayarlar, gorev_cubugu, renk_uyumu, yazitipi
from .ayarlar import tr_key
from .duvar_studio import ekran, kutuphane, proje
from .duvar_studio.proje import we_ayari
from .kayit import gunluk
from .tema import BUILTIN_THEMES, dugme_temizle, EGRILER, TASARIMLAR, theme_from_text, theme_full, THEME_KEYS, theme_to_code
from .ozellikler import KAPALI


class KopruGorunum:
    # ================= Görev çubuğu sayfası (gorev_cubugu.py) =================
    def gorev(self):
        """Renk uyumu boyadıysa sayfa yine kullanıcının kendi renklerini gösterir ("uyum": True)."""
        with self._renk_kilit:
            d, asil = gorev_cubugu.durum(), self._app.s.get("renk_gorev")
        if d["ayar"] and asil:
            d["ayar"] = gorev_cubugu.boya(d["ayar"], None, asil)
        return {**d, "uyum": bool(asil)}

    def gorev_yaz(self, ayar):
        s = self._app.s
        try:
            with self._renk_kilit:
                if s.get("renk_gorev") is None:
                    gorev_cubugu.yaz(ayar)
                else:
                    yeni = gorev_cubugu.temizle(ayar, gorev_cubugu.boya(gorev_cubugu.oku(), None, s["renk_gorev"]))
                    s["renk_gorev"] = gorev_cubugu.renkler(yeni)
                    self._kaydet()
                    gorev_cubugu.degistir(gorev_cubugu.boya(yeni, self._renk_vurgu(), s["renk_gorev"]))
        except (OSError, ValueError) as e:
            return {"hata": f"Görev çubuğu ayarı yazılamadı: {e}"}
        return {}

    def gorev_calistir(self, ac):
        if not self._acik("gorev"):
            return {"hata": KAPALI}
        try:
            (gorev_cubugu.baslat if ac else gorev_cubugu.kapat)()
        except Exception as e:
            return {"hata": f"TranslucentTB {'açılamadı' if ac else 'kapatılamadı'}: {e}"}
        self._app.s["ttb_auto"] = bool(ac)
        self._kaydet()
        self._renk_uygula()
        for _ in range(50):                     # sayfa yeni durumu görsün (en çok 5 sn)
            if gorev_cubugu.durum()["acik"] == bool(ac):
                return {}
            time.sleep(0.1)
        return {"hata": "TranslucentTB açılmadı. Windows 11 gerekir; Microsoft Store'daki uygulamaları güncelleyip yeniden dene." if ac
                else "TranslucentTB kapanmadı."}

    def gorev_belge(self, ne):
        """TranslucentTB'nin lisans metni ("lisans") ya da kaynak kodu sayfası."""
        if ne == "lisans":
            subprocess.Popen(["notepad.exe", gorev_cubugu.LISANS])
        else:
            webbrowser.open(gorev_cubugu.KAYNAK)

    # ================= Renk uyumu (Tema sayfası; renk_uyumu.py) =================
    def _renk_kaynagi(self):
        return self._app.s.get("renk_kaynak") if self._acik("renk") else ""

    def _renk_vurgu(self):
        """Görev çubuğunun boyanacağı renk; uyum kapalıysa ya da duvar kağıdı renksizse None."""
        s, kaynak = self._app.s, self._renk_kaynagi()
        if not kaynak or kaynak == "duvar" and not s.get("renk_son"):
            return None
        t = theme_full(self._app._theme_colors(s.get("theme", "Mor")))
        return (renk_uyumu.uyarla(t, s["renk_son"]) if kaynak == "duvar" else t)["accent"][:7]

    def renk_uyumu(self):
        s, kaynak = self._app.s, self._app.s.get("renk_kaynak") or ""
        return {"kaynak": kaynak, "acik": self._acik("renk"), "we": bool(kutuphane.we_klasoru()),
                "renk": (self._renk_vurgu() or "") if kaynak == "duvar" else "", "gorev": bool(s.get("ttb_auto")) and self._acik("gorev")}

    def renk_kaynak(self, k):
        if k not in ("", "duvar", "tema"):
            return {"hata": "Bilinmeyen renk kaynağı."}
        self._app.s["renk_kaynak"] = k
        self._kaydet()
        self._renk_uygula()
        return {"gorunum": self._gorunum(), **self.renk_uyumu(), **({"hata": self._renk_hata} if self._renk_hata else {})}

    def _renk_uygula(self):
        """Duvar kağıdının rengini okur, görev çubuğunu boyar ya da geri alır. Dönüş: duvar kağıdının rengi değişti mi (sayfaya haber verilir).
        Okunamazsa (Wallpaper Engine o an yazıyor) son renk kalır, _renk_izle yeniden dener."""
        s, onceki, okundu = self._app.s, self._app.s.get("renk_son"), True
        with self._renk_kilit:
            duvardan = self._renk_kaynagi() == "duvar"
            if duvardan:
                we = kutuphane.we_klasoru()
                ayar = we_ayari(we) if we else {}
                okundu = ayar is not None
                if okundu:
                    self._renk_klasor = renk_uyumu.acik_duvar(ayar, renk_uyumu.ana_sira())
                    renk = renk_uyumu.duvar_rengi(self._renk_klasor)
                    s["renk_son"] = list(renk) if renk else None
            degisti = duvardan and s.get("renk_son") != onceki
            try:
                self._renk_boya(self._renk_vurgu())
                self._renk_hata = ""
            except (OSError, ValueError) as e:
                self._renk_bozuk = isinstance(e, ValueError)
                self._renk_hata = f"Görev çubuğunun rengi değiştirilemedi: {e}"
            if degisti:
                self._kaydet()
                self._app.uiq.put(("gorunum", None))
            if not okundu or self._renk_hata:
                self._renk_iz = None
        return degisti

    def _renk_boya(self, renk):
        s, eski = self._app.s, self._app.s.get("renk_gorev")
        if not os.path.isfile(gorev_cubugu.yol()) or renk is None and eski is None:
            return
        ayar = gorev_cubugu.oku()
        asil = {**gorev_cubugu.renkler(ayar), **(eski or {})}
        if asil != eski:                         # boyamadan önce diske: program tam o anda kapansa da asıl renkler kaybolmaz
            s["renk_gorev"] = asil
            self._kaydet()
            try:                                 # save_settings hatayı yutar, kapanırken hiç yazmaz: gerçekten yazıldı mı
                with open(ayarlar.SETTINGS_FILE, encoding="utf-8") as f:
                    yazildi = json.load(f).get("renk_gorev") == asil
            except (OSError, ValueError):
                yazildi = False
            if not yazildi:
                s["renk_gorev"] = eski
                raise OSError("ayarlar diske yazılamadı")
        gorev_cubugu.degistir(gorev_cubugu.boya(ayar, renk, asil))
        if renk is None:
            s["renk_gorev"] = None
            self._kaydet()

    def _renk_izi(self):
        """Duvar kağıdı değişince değişen şey: kaynak ve ilgili dosyaların tarihi."""
        def tarih(*yol):
            try:
                return os.stat(os.path.join(*yol)).st_mtime_ns
            except OSError:
                return 0
        kaynak = self._renk_kaynagi()
        if kaynak != "duvar":
            return kaynak, 0
        return (kaynak, tarih(kutuphane.we_klasoru(), "config.json"),
                *(tarih(self._renk_klasor or "", ad) for ad in ("project.json", "tasarim.js")))

    def _renk_bak(self):
        iz = self._renk_izi()
        if iz == self._renk_iz:
            return
        self._renk_iz = iz
        self._renk_uygula()
        if self._renk_iz and (yeni := self._renk_izi())[:2] == iz[:2]:       # duvar kağıdı değiştiyse artık onun dosyaları izlenir
            self._renk_iz = yeni

    def _duzen_bak(self):
        """Ekran takılıp çıkarılınca (yalnızca sayı değişince: oyunun çözünürlüğü sayılmaz) masaüstündeki bizimse yeni düzene uyanına geçer.
        Uyan yoksa duvar kağıdı kalır: cizim.js onu yeni masaüstünü örtecek kadar büyütür. Değişmedikçe hangisinin açık olduğunu dizilişiyle hatırlar."""
        s, iz, onceki = self._app.s, ekran.iz(), self._duzen_iz
        self._duzen_iz = iz
        if iz != onceki or not iz[0] or not s["duvar_oto"] or not self._acik("duvar"):       # değişiklikler peş peşe gelir: bir tur aynı kalsın
            return
        we, sayi, d = kutuphane.we_klasoru(), iz[0], s["duvar_duzen"]
        if not we:
            return
        simdi, degisti = (iz, os.path.getmtime(os.path.join(we, "config.json"))), d.get("son", sayi) != sayi
        if not degisti and simdi == self._duzen_son or degisti and not proje.acik_mi():      # Wallpaper Engine açılınca bakılır
            return
        ayar, ekranlar = we_ayari(we), ekran.ekranlar()
        if ayar is None or len(ekranlar) != sayi:
            return                               # tam o anda yazılıyor ya da değişiyor: yeniden denenir
        self._duzen_son = simdi
        acik, dizilis = renk_uyumu.acik_duvar(ayar, ekran.ana_sira()), ekran.anahtar(ekranlar)
        acik_sayi, yeni = proje.ozet(acik)[0], {**d, "son": sayi}
        if acik_sayi == sayi:
            yeni[dizilis] = os.path.basename(acik)
        elif degisti and acik_sayi and (sayi == 1 or ayar.get("layout") == 1) and (hedef := proje.uygun(ekranlar, acik, d.get(dizilis))):
            proje.uygula(hedef)
            yeni[dizilis] = os.path.basename(hedef)
            gunluk(f"Duvar kağıdı: {sayi} ekranlı düzene geçildi ({yeni[dizilis]})")
        if yeni != d:
            s["duvar_duzen"] = yeni
            self._kaydet()

    def _renk_izle(self):
        """3 sn'de bir masaüstündeki duvar kağıdına bakar: renk uyumu ve ekran sayısına uyan düzen (pencere.run başlatır)."""
        son = {}
        while self._app.running:
            for ad, bak in (("Renk uyumu", self._renk_bak), ("Duvar kağıdı düzeni", self._duzen_bak)):
                try:
                    bak()
                except Exception as e:
                    if str(e) != son.get(ad):    # aynı hata üç saniyede bir yazılmasın
                        son[ad] = str(e)
                        gunluk(f"{ad}: {e}")
            time.sleep(3)

    # ================= Tema sayfası =================
    def temalar(self):
        a = self._app
        tile = lambda n, c, mine: {"ad": n, "t": theme_full(c), "benim": mine}
        return {"secili": a.s.get("theme", "Mor"), "anahtarlar": [list(k) for k in THEME_KEYS if k[0] != "heading"],
                "temalar": [tile(n, BUILTIN_THEMES[n], False) for n in sorted(BUILTIN_THEMES, key=tr_key)] +
                           [tile(t["name"], t["colors"], True) for t in sorted(a.user_themes, key=lambda t: tr_key(t["name"]))],
                "fontlar": yazitipi.liste(), "tek_kalinlik": yazitipi.tek_kalinlik(), "egriler": EGRILER, "font_dosyalari": yazitipi.dosyalar(), "tasarimlar": {tur: self._dugmeler(tur) for tur in TASARIMLAR}}

    def _dugmeler(self, tur="kendi"):
        """Kullanıcının eklediği tasarımlar; tur: tema.TASARIMLAR (düğme, yatay ya da dikey kaydırıcı)."""
        kayitli = self._app.s.get(TASARIMLAR[tur])
        return [d for d in map(dugme_temizle, kayitli if isinstance(kayitli, list) else []) if d]

    def _dugme_yaz(self, eski, yeni, tur="kendi"):
        """Listedeki tasarımı değiştirir (eski None: ekler, yeni None: siler); onu kullanan temalar da değişir."""
        a = self._app
        liste = [d for d in self._dugmeler(tur) if d["ad"] != eski] + ([yeni] if yeni else [])
        a.s[TASARIMLAR[tur]] = sorted(liste, key=lambda d: tr_key(d["ad"]))
        for t in a.user_themes if eski else ():
            for o in (t["colors"], t["colors"].get("mobil") or {}):
                if (o.get(tur) or {}).get("ad") == eski:
                    o[tur] = yeni
        self._kaydet()

    def dugme_kaydet(self, eski, ad, html, css, tur="kendi"):
        """Tema sayfası > Kendi düğmelerim / kaydırıcılarım: {"dugme"} ya da {"hata"}."""
        d = dugme_temizle({"ad": str(ad or "").strip(), "html": html, "css": css})
        if not d:
            return {"hata": "Ad, HTML ve CSS alanlarını doldur (ad en çok 40, HTML 4.000, CSS 20.000 karakter)."}
        oteki = [x["ad"] for x in self._dugmeler(tur) if x["ad"] != eski]
        if d["ad"] in oteki:
            return {"hata": "Bu adla bir tasarımın zaten var, başka bir ad seç."}
        if len(oteki) >= 50:
            return {"hata": "En çok 50 tasarım eklenebilir."}
        self._dugme_yaz(eski, d, tur)
        return {"dugme": d}

    def dugme_sil(self, ad, tur="kendi"):
        self._dugme_yaz(ad, None, tur)

    def tema_uygula(self, ad):
        self._app._apply_theme_name(ad)
        self._renk_uygula()
        return self._gorunum()

    def tema_onizle(self, tema):
        """Kaydetmeden CSS değerleri (kaydırıcı sürüklenirken)."""
        return self._gorunum(tema or {})

    def tema_kaydet(self, eski, ad, tema):
        """Kendi temasını yazar (eski None: yeni tema) ve uygular; yeni görünüm ya da {"hata"}."""
        a = self._app
        ad = str(ad or "").strip()[:40]
        if not ad:
            return {"hata": "Temaya bir ad ver."}
        if ad in BUILTIN_THEMES or any(t["name"] == ad and t["name"] != eski for t in a.user_themes):
            return {"hata": "Bu adla bir tema zaten var, başka bir ad seç."}
        a._save_user_theme(eski, ad, theme_full(tema))
        return self.tema_uygula(ad)

    def tema_sil(self, ad):
        self._app._remove_user_theme(ad)
        self._kaydet()
        self._renk_uygula()
        return self._gorunum()

    def font_ekle(self):
        """Yazı tipi dosyası seçtirip programa ekler: {"ad"}, {"hata"} ya da None (vazgeçildi)."""
        path = self._dosya(turler=("Yazı tipi (*.ttf;*.otf;*.woff;*.woff2)",))
        if not path:
            return None
        try:
            return {"ad": yazitipi.ekle(path), "tek_kalinlik": yazitipi.tek_kalinlik()}
        except (OSError, ValueError) as e:
            return {"hata": f"Yazı tipi eklenemedi: {e}"}

    def tema_kod(self, ad):
        return theme_to_code(ad, self._app._theme_colors(ad))

    def tema_ice(self, metin):
        """Paylaşım kodundan / dosya içeriğinden tema ekler: {"ad"} ya da {"hata"}."""
        a = self._app
        try:
            name, cols = theme_from_text(metin)
        except ValueError as e:
            return {"hata": f"Tema eklenemedi: {e}"}
        used = set(BUILTIN_THEMES) | {t["name"] for t in a.user_themes}
        base, k = name, 2
        while name in used:
            name, k = f"{base} {k}", k + 1
        for tur in TASARIMLAR:
            ilk = cols[tur]
            for o in (cols, cols["mobil"]):
                d, liste = o.get(tur), self._dugmeler(tur)
                if d and d == ilk and o is not cols:
                    o[tur] = cols[tur]           # telefonunki de aynı tasarım: ikinci kez eklenmez
                elif d and d not in liste:       # temanın tasarımı listeye de girer; aynı adla başkası varsa numara alır
                    adlar, temel, k = {x["ad"] for x in liste}, d["ad"], 2
                    while d["ad"] in adlar:
                        d, k = {**d, "ad": f"{temel[:36]} {k}"}, k + 1
                    o[tur] = d
                    self._dugme_yaz(None, d, tur)
        a.user_themes.append({"name": name, "colors": dict(cols)})
        self._kaydet()
        return {"ad": name}

    def tema_dosyadan(self):
        path = self._dosya(turler=("RGB Studio teması (*.json)", "Hepsi (*.*)"))
        if not path:
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return self.tema_ice(f.read(200000))
        except OSError as e:
            return {"hata": f"Dosya okunamadı: {e}"}

    def tema_dosyaya(self, ad):
        safe = "".join(ch for ch in ad if ch.isalnum() or ch in " -_").strip() or "tema"
        path = self._dosya(kaydet=True, ad=f"{safe}.rgbtema.json", turler=("RGB Studio teması (*.json)",))
        if not path:
            return None
        import base64
        data = base64.urlsafe_b64decode(self.tema_kod(ad).split(":", 1)[1]).decode("utf-8")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(data)
        except OSError as e:
            return {"hata": f"Tema kaydedilemedi: {e}"}
        return {"yol": path}

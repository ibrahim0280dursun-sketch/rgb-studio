"""App'in Sunucu (OpenRGB) sayfası: durum, başlat/durdur, öncelik ve çakışan programlar, başlatma modu.

Bağlı olduğu modüller: ayarlar, parcaciklar, sistem, tema
"""

try:
    import tkinter as tk
    from tkinter import ttk, colorchooser, messagebox, filedialog
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import tr_key
from .tema import ACC, ACC_H, CARD, CARD2, FONT, GREEN, LINE, MUTED, PINK, TXT
from .parcaciklar import auto_wrap, flat_button, FlowFrame, make_card, purple_check, ScrollFrame
from .sistem import ORGB_MODES, server_up


class SunucuSayfasi:
    # ================= Sunucu (OpenRGB) sayfası =================
    def _build_server_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        inner = sf.inner
        inner.columnconfigure(0, weight=1)

        c, ci = make_card(inner, "Durum")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.srv_state = tk.Label(ci, text="Kontrol ediliyor…", bg=CARD, fg=MUTED, font=("Segoe UI Semibold", 17),
                                  anchor="w")
        self.srv_state.pack(fill="x")
        self.srv_detail = tk.Label(ci, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.srv_detail.pack(fill="x", pady=(4, 10))
        auto_wrap(self.srv_detail, ci)
        bf = FlowFrame(ci)
        bf.pack(fill="x")
        flat_button(bf, "▶  Başlat", self._start_openrgb_user, padx=14, pady=6)
        flat_button(bf, "■  Durdur", self._stop_openrgb_user, bg=CARD2, hover=LINE, fg=TXT, padx=14, pady=6)
        flat_button(bf, "⟲  Yeniden başlat", self._restart_openrgb, bg=CARD2, hover=LINE, fg=TXT, padx=14, pady=6)

        c, ci = make_card(inner, "Işık önceliği ve çakışan programlar")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        self.prio_var = tk.BooleanVar(value=self.s.get("priority_mode", True))
        purple_check(ci, self.prio_var, self._set_priority_mode,
                     "Işıkta öncelik RGB Studio'da olsun (başka program renk yazarsa hemen geri al)").pack(anchor="w")
        self.autoclose_var = tk.BooleanVar(value=self.s.get("auto_close_conflicts", False))
        purple_check(ci, self.autoclose_var,
                     lambda: self.s.__setitem__("auto_close_conflicts", bool(self.autoclose_var.get())),
                     "Çakışan ışık programlarını otomatik kapat (açılır açılmaz)").pack(anchor="w", pady=(6, 0))
        lbl = tk.Label(ci, text="RGB Fusion, SteelSeries GG gibi programlar da aynı cihazlara renk yazar; ikisi "
                                "birden yazınca ışıklar 'sapıtır'. Öncelik açıkken RGB Studio yüksek öncelikle çalışır, "
                                "cihazları düzenli olarak yeniden kendi moduna alır ve renkleri saniyede 10 kez tekrar "
                                "yazar. Hiç titreme olmaması için en kesin çözüm diğer programı kapatmaktır.",
                       bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x", pady=(8, 10))
        auto_wrap(lbl, ci)
        self.conf_box = tk.Frame(ci, bg=CARD)
        self.conf_box.pack(fill="x")
        self._conf_key = None

        c, ci = make_card(inner, "Başlatma")
        c.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        tk.Label(ci, text="OpenRGB nasıl çalışsın", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
        mf = FlowFrame(ci)
        mf.pack(fill="x", pady=(6, 10))
        self.orgb_mode_btns = {}
        for m in ORGB_MODES:
            self.orgb_mode_btns[m] = flat_button(mf, m, lambda m=m: self._set_orgb_mode(m), bg=CARD2, hover=LINE,
                                                 fg=TXT, padx=12, pady=5)
        self._paint_orgb_mode()
        self.orgb_watch_var = tk.BooleanVar(value=self.s.get("orgb_watch", True))
        purple_check(ci, self.orgb_watch_var, lambda: self.s.__setitem__("orgb_watch", bool(self.orgb_watch_var.get())),
                     "Kapanırsa, cevap vermezse ya da hiç cihaz bulamazsa otomatik yeniden başlat").pack(anchor="w")
        lbl = tk.Label(ci, text="Görünmez modda OpenRGB'nin penceresi ve tepsi simgesi olmaz; her şeyi buradan "
                                "yönetirsin. Mod değişikliği OpenRGB yeniden başlatılınca geçerli olur.",
                       bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x", pady=(8, 0))
        auto_wrap(lbl, ci)

        c, ci = make_card(inner, "OpenRGB konumu")
        c.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        self.srv_path = tk.Label(ci, text="", bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left")
        self.srv_path.pack(fill="x")
        auto_wrap(self.srv_path, ci)
        flat_button(ci, "Konumu değiştir", self._locate_openrgb, bg=CARD2, hover=LINE, fg=TXT, padx=12,
                    pady=5).pack(anchor="w", pady=(8, 0))

        c, ci = make_card(inner, "OpenRGB'nin bulduğu cihazlar")
        c.grid(row=4, column=0, sticky="ew", pady=(0, 16))
        self.srv_devs = tk.Label(ci, text="", bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left")
        self.srv_devs.pack(fill="x")
        auto_wrap(self.srv_devs, ci)

        c, ci = make_card(inner, "OpenRGB neden ayrı bir program")
        c.grid(row=5, column=0, sticky="ew")
        lbl = tk.Label(ci, text=(
            "OpenRGB açık kaynak ama C++ ile yazılmış büyük bir program; donanıma (USB, SMBus) yönetici sürücüleriyle "
            "erişiyor. Onu bu Python uygulamasının içine derleyip gömmek pratik değil ve her OpenRGB güncellemesinde "
            "bozulur. Bunun yerine RGB Studio onu arka planda kendisi yönetiyor: bulur, başlatır, izler, gerekirse "
            "yeniden başlatır ve istersen tamamen görünmez çalıştırır. Kullanıcı olarak OpenRGB ile hiç uğraşmazsın."),
            bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x")
        auto_wrap(lbl, ci)

    def _set_priority_mode(self):
        self.s["priority_mode"] = bool(self.prio_var.get())
        self.wake.set()

    def _set_orgb_mode(self, m):
        self.s["orgb_mode"] = m
        self._paint_orgb_mode()
        if server_up(self.s["host"], self.s["port"]) and messagebox.askyesno(
                "RGB Studio", "Yeni başlatma şekli için OpenRGB şimdi yeniden başlatılsın mı?"):
            self._restart_openrgb()

    def _paint_orgb_mode(self):
        cur = self.s.get("orgb_mode", ORGB_MODES[1])
        for m, b in self.orgb_mode_btns.items():
            b.base_bg = ACC if m == cur else CARD2
            b.configure(bg=b.base_bg)

    def _update_server_page(self):
        st = self.orgb_state
        if self.orgb_user_stopped and not st.get("up"):
            text, col = "■  Durduruldu", MUTED
        elif st.get("up") and self.connected:
            text, col = f"●  Çalışıyor  ·  {self.dev_count} cihaz", GREEN
        elif st.get("up"):
            text, col = "●  Sunucu açık, bağlanılıyor…", ACC_H
        elif st.get("procs"):
            text, col = "●  OpenRGB açık ama sunucusu cevap vermiyor", PINK
        else:
            text, col = "●  Kapalı", PINK
        self.srv_state.configure(text=text, fg=col)
        watch = "açık" if self.s.get("orgb_watch", True) else "kapalı"
        self.srv_detail.configure(text=f"Adres {self.s['host']}:{self.s['port']}   ·   İşlem: "
                                       f"{st.get('pid') or '–'}   ·   Otomatik izleme: {watch}   ·   "
                                       f"Başlatma: {self.s.get('orgb_mode', ORGB_MODES[1])}")
        self.srv_path.configure(text=self.s.get("openrgb_path") or "Henüz bulunamadı. 'Konumu değiştir' ile OpenRGB.exe'yi seç.")
        devs = {}
        for z in self.zone_info:
            devs.setdefault(z["dev"], []).append(z["zone"])
        self.srv_devs.configure(text="\n".join(f"•  {d}   ({len(zs)} bölge)" for d, zs in
                                               sorted(devs.items(), key=lambda kv: tr_key(kv[0])))
                                or "Cihaz yok.")
        self._render_conflicts()

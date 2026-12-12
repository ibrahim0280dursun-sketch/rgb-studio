"""App'in Sistem sayfası: temalar ve tema düzenleyici, açılışta başlatma, tepsi, ikon, kısayol, paketler.

Bağlı olduğu modüller: ayarlar, ikon, parcaciklar, sistem, tema
"""

import os

try:
    import tkinter as tk
    from tkinter import messagebox, filedialog
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import APP_VERSION, save_settings, to_hex, tr_key
from .tema import (theme_full, theme_solid, DANGER, SUCCESS, _mixhex, ACC, BUILTIN_THEMES, CARD, CARD2, FONT, FONT_B, FONT_S, GREEN,
                   hex_to_rgb, MUTED,
    PINK, THEME_KEYS, THEME_OPTS, theme_from_text, theme_to_code, TXT)
from .parcaciklar import (set_button_bg, text_width_chars, auto_wrap, ButtonGrid, flat_button, FlowFrame, make_card, modal, pick_color, popup_menu,
                          purple_check, purple_scale, ScrollFrame)
from .yerlesim import FPS_CHOICES
from .sistem import autostart_enabled, missing_packages, relaunch, set_autostart
from .ikon import apply_window_icon, create_shortcut, icon_for_shortcut, load_icon_image


class SistemSayfasi:
    # ================= Sistem sayfası =================
    def _build_system_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        self.sys_inner = sf.inner
        self.sys_inner.columnconfigure(0, weight=1)

    def _render_system(self):
        inner = self.sys_inner
        for w in inner.winfo_children():
            w.destroy()

        self._account_card(inner).grid(row=0, column=0, sticky="ew", pady=(0, 16))   # Project Ads taslağı
        self._developer_card(inner).grid(row=99, column=0, sticky="ew", pady=(16, 0))

        c, ci = make_card(inner, "Tema")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        tabs = FlowFrame(ci)
        tabs.pack(fill="x", pady=(0, 10))
        tab = getattr(self, "theme_tab", "builtin")
        for key, text in (("builtin", "Hazır temalar"), ("mine", f"Temalarım ({len(self.user_themes)})")):
            flat_button(tabs, text, lambda k=key: self._set_theme_tab(k), bg=ACC if tab == key else CARD2)
        flat_button(tabs, "＋  Yeni tema oluştur", lambda: self._theme_editor(None), bg=CARD2)
        flat_button(tabs, "⇪  Paylaş", lambda: self._theme_share_menu(self.s.get("theme", "Mor")), bg=CARD2)
        flat_button(tabs, "⇩  İçe aktar", self._theme_import_menu, bg=CARD2)
        grid = FlowFrame(ci, gap=10)
        grid.pack(fill="x")
        items = [(n, BUILTIN_THEMES[n], False) for n in sorted(BUILTIN_THEMES, key=tr_key)] if tab == "builtin" else \
            [(t["name"], theme_full(t["colors"]), True) for t in sorted(self.user_themes, key=lambda t: tr_key(t["name"]))]
        if not items:
            tk.Label(grid, text="Henüz kendi temanı oluşturmadın. '＋ Yeni tema oluştur' ile başla.", bg=CARD, fg=MUTED,
                     font=FONT)
        current = self.s.get("theme", "Mor")
        for name, cols, mine in items:
            self._theme_tile(grid, name, cols, mine, name == current)
        grid.schedule()
        tabs.schedule()

        c, ci = make_card(inner, "Başlangıç")
        c.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        auto_var = tk.BooleanVar(value=autostart_enabled())

        def toggle_auto():
            ok, msg = set_autostart(auto_var.get())
            if not ok:
                messagebox.showerror("RGB Studio", f"Ayarlanamadı:\n{msg}")
            auto_var.set(autostart_enabled())

        purple_check(ci, auto_var, toggle_auto, "Windows açılınca otomatik başlat (Görev Yöneticisi > Başlangıç "
                                                "uygulamaları listesinde 'RGB Studio' olarak görünür)").pack(anchor="w")
        tray_var = tk.BooleanVar(value=self.s.get("keep_in_tray", True))
        purple_check(ci, tray_var, lambda: self.s.__setitem__("keep_in_tray", tray_var.get()),
                     "Pencereyi kapatınca arka planda (sistem tepsisinde) çalışsın").pack(anchor="w", pady=(6, 0))
        upd_var = tk.BooleanVar(value=self.s.get("auto_update", True))
        purple_check(ci, upd_var, lambda: self.s.__setitem__("auto_update", upd_var.get()),
                     f"Açılışta yeni sürümü denetle, varsa kendiliğinden kur (şu anki sürüm {APP_VERSION})"
                     ).pack(anchor="w", pady=(6, 0))
        new_var = tk.BooleanVar(value=False)
        purple_check(ci, new_var, self._try_new_ui, "Yeni arayüze geç (bütün sayfalar hazır; "
                                                   "program yeniden açılır)").pack(anchor="w", pady=(6, 0))
        uf = tk.Frame(ci, bg=CARD)
        uf.pack(fill="x", pady=(10, 0))
        self.upd_btn = flat_button(uf, "⟳  Güncellemeleri şimdi denetle", self._check_updates_now, bg=CARD2)
        self.upd_btn.pack(side="left")
        self.upd_lbl = tk.Label(uf, text=f"Şu anki sürüm: {APP_VERSION}", bg=CARD, fg=MUTED, font=FONT, anchor="w")
        self.upd_lbl.pack(side="left", padx=(12, 0))
        if self.tray is None:
            tk.Label(ci, text="Sistem tepsisi için pystray ve pillow paketleri gerekli.", bg=CARD, fg=PINK,
                     font=FONT).pack(anchor="w", pady=(4, 0))

        c, ci = make_card(inner, "İkon ve kısayol")
        c.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        lbl = tk.Label(ci, text=("Özel ikon: " + self.s["icon"]) if self.s.get("icon") else "Yerleşik RGB Studio ikonu",
                       bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x")
        auto_wrap(lbl, ci)
        fr = FlowFrame(ci)
        fr.pack(fill="x", pady=(8, 0))
        flat_button(fr, "İkonu değiştir", self._change_icon, bg=CARD2)
        flat_button(fr, "Varsayılan ikon", lambda: self._set_icon(""), bg=CARD2)
        flat_button(fr, "Masaüstüne kısayol oluştur", self._make_shortcut, bg=CARD2)

        c, ci = make_card(inner, "Kare hızı")
        c.grid(row=4, column=0, sticky="ew", pady=(0, 16))
        lbl = tk.Label(ci, text="Işıkların saniyede kaç kez yenileneceği. Yüksek değer daha akıcıdır ama işlemciyi daha "
                                "çok kullanır; cihaz ya da OpenRGB yetişemezse gerçek hız düşük kalır (Cihazlar "
                                "sayfasında her cihazın yanında yazar).", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                       justify="left")
        lbl.pack(fill="x")
        auto_wrap(lbl, ci)
        fr = FlowFrame(ci)
        fr.pack(fill="x", pady=(8, 0))
        self.fps_btns = {n: flat_button(fr, f"{n} FPS", lambda n=n: self._set_fps(n),
                                        bg=ACC if n == self.fps else CARD2) for n in FPS_CHOICES}

        c, ci = make_card(inner, "Paketler")
        c.grid(row=5, column=0, sticky="ew")
        missing = missing_packages()
        if missing:
            lbl = tk.Label(ci, text="Eksik: " + ", ".join(missing), bg=CARD, fg=PINK, font=FONT, anchor="w",
                           justify="left")
            lbl.pack(fill="x")
            auto_wrap(lbl, ci)
            flat_button(ci, "Eksik paketleri kur", lambda: self._install_deps(missing)).pack(anchor="w", pady=(8, 0))
        else:
            tk.Label(ci, text="Hepsi kurulu ✓", bg=CARD, fg=GREEN, font=FONT).pack(anchor="w")

        c, ci = make_card(inner, "Sistem simgesi menüsü")
        c.grid(row=6, column=0, sticky="ew", pady=(16, 0))
        tk.Label(ci, text="Saatin yanındaki simgeye sağ tıklayınca görünecekler ('Göster' ve 'Çıkış' her zaman var):",
                 bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left").pack(fill="x", pady=(0, 6))
        on = list(self.s.get("tray_items", self.TRAY_DEFAULT))
        tf = FlowFrame(ci)
        tf.pack(fill="x")
        for key, text in self.TRAY_ITEMS:
            v = tk.BooleanVar(value=key in on)
            kt = tk.Frame(tf, bg=CARD2, padx=12, pady=6)
            purple_check(kt, v, lambda k=key, v=v: self._set_tray_item(k, v.get()), text, bg=CARD2).pack(side="left")
        tf.schedule()

        c, ci = make_card(inner, "Sıfırlama")
        c.grid(row=7, column=0, sticky="ew", pady=(16, 0))
        tk.Label(ci, text="Bütün ayarlar (renkler, modların, yerleşim, gruplar, fanlar, tema) ilk kurulumdaki hâline "
                          "döner ve program yeniden başlar.", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                 justify="left").pack(fill="x")
        flat_button(ci, "⟲  Bütün ayarları sıfırla", self._reset_all_settings, bg=DANGER).pack(anchor="w", pady=(8, 0))
        lbl = tk.Label(ci, text="Programı kaldır: RGB Studio kapanır ve kaldırma penceresi açılır. Kurulumun yüklediği "
                                "her şey (kısayollar, Windows açılışında başlatma, RGB Studio.exe, istersen OpenRGB, "
                                "PawnIO, Python paketleri ve program klasörü) kurulumun tersi sırayla kaldırılır.",
                       bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x", pady=(14, 0))
        auto_wrap(lbl, ci)
        flat_button(ci, "🗑  Programı kaldır", self._uninstall, bg=DANGER).pack(anchor="w", pady=(8, 0))

    def _try_new_ui(self):
        """Programı yeni (HTML) arayüzle yeniden açar; oradan 'Eski arayüze dön' ile geri gelinir."""
        self.s["new_ui"] = True
        self._save_now()
        relaunch(["--restarted"])
        self._quit()

    def _set_fps(self, n):
        self.fps = self.s["fps"] = n          # motor bir sonraki karede okur
        for k, b in self.fps_btns.items():
            set_button_bg(b, ACC if k == n else CARD2)
        self._schedule_save()

    def _set_tray_item(self, key, on):
        items = [k for k, _ in self.TRAY_ITEMS if k in self.s.get("tray_items", self.TRAY_DEFAULT)]
        if on and key not in items:
            items.append(key)
        elif not on and key in items:
            items.remove(key)
        self.s["tray_items"] = [k for k, _ in self.TRAY_ITEMS if k in items]
        self._refresh_tray()

    def _check_updates_now(self):
        """Sistem > 'Güncellemeleri şimdi denetle': GitHub'daki son sürüme bakar (arka planda).
        Yeni sürüm varsa notlarını 'Güncelle ve yeniden başlat' düğmesiyle gösterir."""
        import threading
        from . import guncelleme
        if getattr(self, "upd_lbl", None) is not None:
            self.upd_lbl.configure(text="Denetleniyor…")

        def work():
            try:
                self.uiq.put(("update_check", guncelleme.check_latest()))
            except Exception as e:
                self.uiq.put(("update_check", f"Denetlenemedi: {e}"))

        threading.Thread(target=work, daemon=True).start()

    def _update_checked(self, res):
        lbl = getattr(self, "upd_lbl", None)
        if isinstance(res, tuple):
            ver, url, notes = res
            text = f"Yeni sürüm var: {ver} (şu an {APP_VERSION})"
            self._show_release_notes(ver, notes, url)
        elif isinstance(res, str):
            text = res
        else:
            text = f"En güncel sürümü kullanıyorsun ({APP_VERSION}) ✓"
        if lbl is not None and lbl.winfo_exists():
            lbl.configure(text=text)
        return text

    def _uninstall(self):
        """Kaldir.bat'ı açar ve programı kapatır (kaldırma açık programı da kapatır)."""
        from .ayarlar import APP_DIR
        bat = os.path.join(APP_DIR, "Kaldir.bat")
        if not os.path.isfile(bat):
            messagebox.showerror("RGB Studio", "Kaldir.bat bulunamadı. Programı güncelleyip tekrar dene.")
            return False
        if not messagebox.askyesno("RGB Studio", "RGB Studio kaldırılsın mı? Program kapanacak ve kaldırma "
                                                 "penceresi açılacak; orada her adımı tek tek sorar."):
            return False
        try:
            os.startfile(bat)
        except Exception as e:
            messagebox.showerror("RGB Studio", f"Kaldırma başlatılamadı: {e}")
            return False
        self._quit()
        return True

    def _reset_all_settings(self):
        if not messagebox.askyesno("RGB Studio", "Bütün ayarlar silinip ilk hâline dönsün mü? Program yeniden "
                                                 "başlayacak. Bu geri alınamaz."):
            return False
        from . import ayarlar
        self._settings_reset = True          # kapanışta eski ayarlar yeniden yazılmasın
        for p in (ayarlar.SETTINGS_FILE, ayarlar.SETTINGS_FILE + ".yedek", ayarlar.SETTINGS_FILE + ".tmp"):
            try:
                os.remove(p)
            except OSError:
                pass
        relaunch(["--restarted"])
        self._quit()
        return True

    # ---- PROJECT ADS TASLAĞI: hesap / destek ekranı (henüz çalışmıyor, yalnızca görünüm) ----
    def _account_card(self, parent):
        c, ci = make_card(parent, "Hesap ve destek")
        tk.Label(c.head, text="PROJECT ADS TASLAĞI · YAKINDA", bg=ACC, fg="#ffffff", font=FONT_S, padx=8,
                 pady=2).pack(side="right")
        row = tk.Frame(ci, bg=CARD)
        row.pack(fill="x")
        av = tk.Canvas(row, width=64, height=64, bg=CARD, highlightthickness=0)
        av.create_oval(2, 2, 62, 62, fill=CARD2, outline=ACC, width=2)
        av.create_text(32, 33, text="M", fill=TXT, font=("Segoe UI Semibold", 22))
        av.pack(side="left")
        info = tk.Frame(row, bg=CARD)
        info.pack(side="left", fill="x", expand=True, padx=(16, 0))
        tk.Label(info, text="Misafir", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 15), anchor="w").pack(fill="x")
        sub = tk.Label(info, text="Giriş yapınca ayarların, modların ve temaların bütün bilgisayarlarında aynı olur. "
                                  "Destekçiler reklam görmez.", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                       justify="left")
        sub.pack(fill="x", pady=(2, 0))
        auto_wrap(sub, info, margin=10)
        stats = ButtonGrid(ci, cols=3)
        stats.pack(fill="x", pady=(14, 0))
        for big, small in ((str(len(getattr(self, "custom_modes", []))), "kendi modun"),
                           (str(len(self.user_themes)), "kendi teman"), ("Ücretsiz", "sürüm")):
            f = tk.Frame(stats, bg=CARD2, padx=12, pady=8)
            tk.Label(f, text=big, bg=CARD2, fg=ACC, font=("Segoe UI Semibold", 15)).pack()
            tk.Label(f, text=small, bg=CARD2, fg=MUTED, font=FONT_S).pack()
            stats.add(f)
        bg_ = ButtonGrid(ci, cols=2)
        bg_.pack(fill="x", pady=(14, 0))
        soon = lambda what: messagebox.showinfo("RGB Studio", f"{what} Project Ads ile gelecek. Bu ekran şimdilik taslak.")
        bg_.add(flat_button(bg_, "Giriş yap", lambda: soon("Giriş")))
        bg_.add(flat_button(bg_, "Hesap oluştur", lambda: soon("Hesap oluşturma"), bg=CARD2))
        bg_.add(flat_button(bg_, "♥  Destek ol", self._open_support, bg=SUCCESS))
        bg_.add(flat_button(bg_, "Reklamları kaldır", lambda: self._key_entry.focus_set(), bg=CARD2))
        # destekçi anahtarı: girilince reklamlar gizlenir (TASLAK: şimdilik her anahtar kabul edilir)
        kf = tk.Frame(ci, bg=CARD)
        kf.pack(fill="x", pady=(14, 0))
        kf.columnconfigure(1, weight=1)
        tk.Label(kf, text="Destekçi anahtarı", bg=CARD, fg=TXT, font=FONT).grid(row=0, column=0, sticky="w")
        self._key_var = tk.StringVar(value=self.s.get("license_key", ""))
        self._key_entry = tk.Entry(kf, textvariable=self._key_var, bg=CARD2, fg=TXT, insertbackground=TXT,
                                   relief="flat", font=FONT)
        self._key_entry.grid(row=0, column=1, sticky="ew", padx=10, ipady=5)
        has = bool(self.s.get("license_key"))
        flat_button(kf, "Kaldır" if has else "Uygula", (lambda: self._set_license_key("")) if has else
                    (lambda: self._set_license_key(self._key_var.get())), bg=DANGER if has else SUCCESS,
                    size="small").grid(row=0, column=2)
        note = tk.Label(ci, text=("✓ Destekçi anahtarı girildi: reklamlar gizli." if has else
                                  "Destek olanlara gönderilen anahtarı buraya yapıştır; reklamlar kalkar. "
                                  "(Taslak: şimdilik her anahtar kabul edilir, doğrulama Project Ads ile gelecek.)"),
                        bg=CARD, fg=GREEN if has else MUTED, font=FONT_S, anchor="w", justify="left")
        note.pack(fill="x", pady=(6, 0))
        auto_wrap(note, ci)
        return c

    SUPPORT_URL = "https://github.com/sponsors"     # TASLAK: İbrahim'in Sponsors sayfası açılınca değişecek

    def _open_support(self):
        import webbrowser
        if messagebox.askyesno("RGB Studio", "Destek sayfası (GitHub Sponsors) açılsın mı?\n\nTaslak: henüz "
                                             "RGB Studio'nun kendi destek sayfası yok, genel sayfa açılır."):
            webbrowser.open(self.SUPPORT_URL)

    def _set_license_key(self, key):
        self.s["license_key"] = str(key or "").strip()
        save_settings(self.s)
        self.root.after(10, self._rebuild_ui)       # reklam alanları yeniden kurulurken gizlenir / görünür
        return self.s["license_key"]

    # ---- Geliştirici: reklam alanlarını canlıya çıkmadan önce test et ----
    def _developer_card(self, parent):
        c, ci = make_card(parent, "Geliştirici")
        on = bool(self.s.get("dev_ads"))
        lbl = tk.Label(ci, text="Reklam alanlarını test etmek için: açınca "
                                "örnek reklam kartları görünür (kenar menüde ve sayfanın altında; gerçek reklam yok, internete bağlanmaz).",
                       bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x")
        auto_wrap(lbl, ci)
        flat_button(ci, "🛠  Reklam alanlarını gizle" if on else "🛠  Reklam alanlarını göster",
                    self._toggle_dev_ads, bg=ACC if on else CARD2).pack(anchor="w", pady=(10, 0))
        return c

    def _toggle_dev_ads(self):
        self.s["dev_ads"] = not self.s.get("dev_ads")
        save_settings(self.s)
        self.root.after(10, self._rebuild_ui)       # reklam alanları arayüz kurulurken eklenir
        return self.s["dev_ads"]

    def _set_theme_tab(self, key):
        self.theme_tab = key
        self._render_system()

    def _theme_tile(self, parent, name, cols, mine, current):
        cols = theme_solid(cols)
        tile = tk.Frame(parent, bg=cols["card"], padx=12, pady=10, highlightthickness=2,
                        highlightbackground=cols["accent"] if current else cols["line"])
        tk.Label(tile, text=name, bg=cols["card"], fg=cols["text"], font=FONT_B, anchor="w").pack(fill="x")
        sw = tk.Frame(tile, bg=cols["card"])
        sw.pack(fill="x", pady=8)
        for k, _ in THEME_KEYS:
            tk.Label(sw, text="", bg=cols[k], width=3, height=1, bd=0, highlightthickness=1,
                     highlightbackground=cols["line"]).pack(side="left", padx=1)
        bf = tk.Frame(tile, bg=cols["card"])
        bf.pack(fill="x")
        w = text_width_chars(["Uygula", "Kullanılıyor"])      # iki durumda da aynı boyda düğme
        if current:      # tıklanmaz; çerçevesi temanın vurgu renginde
            flat_button(bf, "Kullanılıyor", lambda: None, bg=cols["card"], fg=cols["accent"], hover=cols["card"],
                        outline=cols["accent"], size="small", width=w).pack(side="left")
        else:
            flat_button(bf, "Uygula", lambda n=name: self._apply_theme_name(n), bg=cols["accent"],
                        hover=cols["accent"], outline=cols["accent"], size="small", width=w).pack(side="left")
        if mine:
            flat_button(bf, "✎", lambda n=name: self._theme_editor(n), bg=cols["surface"], hover=cols["line"],
                        fg=cols["text"], size="small").pack(side="left", padx=(6, 0))
            flat_button(bf, "🗑", lambda n=name: self._delete_theme(n), bg=cols["surface"], hover=cols["line"],
                        fg=cols["text"], size="small").pack(side="left", padx=(6, 0))
            flat_button(bf, "⇪", lambda n=name: self._theme_share_menu(n), bg=cols["surface"], hover=cols["line"],
                        fg=cols["text"], size="small").pack(side="left", padx=(6, 0))
        return tile

    def _theme_editor(self, name):
        """10 renkli palet ile tema oluştur / düzenle (canlı önizlemeli)."""
        old = next((t for t in self.user_themes if t["name"] == name), None)
        full = theme_full(old["colors"] if old else self._theme_colors(self.s.get("theme", "Mor")))
        cols = theme_solid(full)
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        win.title("Tema oluştur" if not old else "Temayı düzenle")
        win.transient(self.root)
        win.resizable(False, False)
        tk.Label(win, text="Temanın adı", bg=CARD, fg=TXT, font=FONT, anchor="w").pack(fill="x")
        nvar = tk.StringVar(value=name or f"Temam {len(self.user_themes) + 1}")
        tk.Entry(win, textvariable=nvar, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT,
                 width=32).pack(fill="x", pady=(4, 12), ipady=5)
        body = tk.Frame(win, bg=CARD)
        body.pack(fill="x")
        rows = tk.Frame(body, bg=CARD)
        rows.grid(row=0, column=0, sticky="n")
        prev = tk.Frame(body, bg=CARD)
        prev.grid(row=0, column=1, sticky="n", padx=(20, 0))
        btns = {}

        def draw_preview():
            for w in prev.winfo_children():
                w.destroy()
            outer = tk.Frame(prev, bg=cols["bg"], padx=12, pady=12)
            outer.pack()
            tk.Label(outer, text="Önizleme", bg=cols["bg"], fg=cols["text"], font=FONT_B).pack(anchor="w")
            card_ = tk.Frame(outer, bg=cols["card"], padx=12, pady=10, highlightthickness=1,
                             highlightbackground=cols["line"])
            card_.pack(fill="x", pady=(8, 0))
            tk.Label(card_, text="KART BAŞLIĞI", bg=cols["card"], fg=_mixhex(cols["text"], cols["card"], 0.42),
                     font=FONT_S).pack(anchor="w")
            tk.Label(card_, text="Örnek yazı", bg=cols["card"], fg=cols["text"], font=FONT).pack(anchor="w", pady=4)
            row_ = tk.Frame(card_, bg=cols["surface"], padx=8, pady=6)
            row_.pack(fill="x")
            tk.Label(row_, text="Cihaz satırı", bg=cols["surface"], fg=cols["text"], font=FONT).pack(side="left")
            for k in ("danger", "success", "accent"):      # düğmeler: çerçeve, üzerine gelme ve tıklama denenebilir
                base = cols[k]
                box = tk.Frame(row_, bg=_mixhex(base, "#ffffff", 0.35), padx=cols["outline"], pady=cols["outline"])
                box.pack(side="right", padx=(4, 0))
                lb = tk.Label(box, text=" Düğme ", bg=base, fg="#ffffff", font=FONT_S, cursor="hand2")
                lb.pack()
                hov = _mixhex(base, "#ffffff", cols["hover"] / 100)
                prs = _mixhex(base, "#000000", cols["press"] / 100)
                lb.bind("<Enter>", lambda e, l=lb, c=hov: l.configure(bg=c))
                lb.bind("<Leave>", lambda e, l=lb, c=base: l.configure(bg=c))
                lb.bind("<ButtonPress-1>", lambda e, l=lb, c=prs: l.configure(bg=c))
                lb.bind("<ButtonRelease-1>", lambda e, l=lb, c=hov: l.configure(bg=c))

        def pick(k):
            res = pick_color(self.root, hex_to_rgb(cols[k]), dict(THEME_KEYS)[k])
            if res:
                cols[k] = to_hex(res)
                btns[k].configure(bg=cols[k], activebackground=cols[k])
                draw_preview()

        for i, (k, label) in enumerate(THEME_KEYS):
            tk.Label(rows, text=label, bg=CARD, fg=TXT, font=FONT, width=14, anchor="w").grid(row=i, column=0, pady=4)
            btns[k] = tk.Button(rows, text="", bg=cols[k], activebackground=cols[k], width=8, relief="flat", bd=0,
                                cursor="hand2", command=lambda k=k: pick(k))
            btns[k].grid(row=i, column=1, pady=4, ipady=4)
        draw_preview()

        anim = tk.Frame(win, bg=CARD)          # düğme animasyonu ve çerçevesi (temayla saklanır)
        anim.pack(fill="x", pady=(14, 0))
        anim.columnconfigure(1, weight=1)
        tk.Label(anim, text="DÜĞME ANİMASYONU VE ÇERÇEVESİ", bg=CARD, fg=MUTED, font=FONT_S,
                 anchor="w").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self._theme_opt_vars = {}
        for i, (k, label, lo, hi, _d) in enumerate(THEME_OPTS, start=1):
            v = tk.IntVar(value=int(cols[k]))
            self._theme_opt_vars[k] = v
            tk.Label(anim, text=label, bg=CARD, fg=TXT, font=FONT, anchor="w").grid(row=i, column=0, sticky="w",
                                                                                   pady=4)
            val = tk.Label(anim, text=str(v.get()), bg=CARD, fg=ACC, font=FONT_B, width=4, anchor="e")
            val.grid(row=i, column=2, sticky="e")

            def changed(k=k, v=v, val=val):
                cols[k] = int(v.get())
                val.configure(text=str(cols[k]))
                draw_preview()

            purple_scale(anim, v, lo, hi, 1, changed).grid(row=i, column=1, sticky="ew", padx=10)

        def save(apply_now):
            nm = str(nvar.get() or "").strip()
            if not nm:
                return
            if nm in BUILTIN_THEMES or any(t["name"] == nm and t is not old for t in self.user_themes):
                messagebox.showerror("RGB Studio", "Bu adla bir tema zaten var, başka bir ad seç.")
                return
            # değişmeyen renklerin şeffaflığı (yalnızca yeni arayüzde ayarlanır) korunur
            self._save_user_theme(name, nm, {k: full[k] if str(full[k])[:7] == v else v for k, v in cols.items()})
            win.destroy()
            if apply_now:
                self._apply_theme_name(nm)
            else:
                self._render_system()

        bf = tk.Frame(win, bg=CARD)
        bf.pack(fill="x", pady=(16, 0))
        flat_button(bf, "Kaydet ve uygula", lambda: save(True), bg=SUCCESS).pack(side="right")
        flat_button(bf, "Kaydet", lambda: save(False), bg=SUCCESS).pack(side="right", padx=8)
        flat_button(bf, "Vazgeç", win.destroy, bg=DANGER).pack(side="right")
        modal(win)
        return win

    # ---- tema paylaşma: dosya (.json) ya da tek satırlık kod (panoya) ----
    def _theme_share_menu(self, name):
        items = [(f"“{name}” teması", None), None,
                 ("Dosyaya kaydet…", lambda: self._export_theme_file(name)),
                 ("Paylaşım kodunu kopyala", lambda: self._copy_theme_code(name))]
        return self._menu_at(items)

    def _theme_import_menu(self):
        items = [("Dosyadan…", self._import_theme_file),
                 ("Kopyaladığım paylaşım kodundan", self._import_theme_clipboard)]
        return self._menu_at(items)

    def _menu_at(self, items):
        """Menü farenin olduğu yerde açılır."""
        try:
            x, y = self.root.winfo_pointerxy()
        except Exception:
            x = y = 0
        return popup_menu(self.root, items, x, y)

    def _export_theme_file(self, name, path=None):
        if path is None:
            safe = "".join(ch for ch in name if ch.isalnum() or ch in " -_").strip() or "tema"
            path = filedialog.asksaveasfilename(title="Temayı kaydet", defaultextension=".json",
                                                initialfile=f"{safe}.rgbtema.json",
                                                filetypes=[("RGB Studio teması", "*.json"), ("Hepsi", "*.*")])
        if not path:
            return None
        import base64
        code = theme_to_code(name, self._theme_colors(name))
        data = base64.urlsafe_b64decode(code.split(":", 1)[1]).decode("utf-8")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(data)
        except OSError as e:
            messagebox.showerror("RGB Studio", f"Tema kaydedilemedi:\n{e}")
            return None
        return path

    def _copy_theme_code(self, name):
        code = theme_to_code(name, self._theme_colors(name))
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(code)
        except Exception:
            pass
        messagebox.showinfo("RGB Studio", f"“{name}” temasının paylaşım kodu kopyalandı. Arkadaşın Sistem > Tema > "
                                          "İçe aktar > Kopyaladığım paylaşım kodundan ile ekleyebilir.")
        return code

    def _import_theme_file(self, path=None):
        if path is None:
            path = filedialog.askopenfilename(title="Tema dosyası seç",
                                              filetypes=[("RGB Studio teması", "*.json"), ("Hepsi", "*.*")])
        if not path:
            return None
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read(200000)
        except OSError as e:
            messagebox.showerror("RGB Studio", f"Dosya okunamadı:\n{e}")
            return None
        return self._import_theme_text(text)

    def _import_theme_clipboard(self):
        try:
            text = self.root.clipboard_get()
        except Exception:
            text = ""
        return self._import_theme_text(text)

    def _import_theme_text(self, text):
        try:
            name, cols = theme_from_text(text)
        except ValueError as e:
            messagebox.showerror("RGB Studio", f"Tema eklenemedi: {e}")
            return None
        used = set(BUILTIN_THEMES) | {t["name"] for t in self.user_themes}
        base, k = name, 2
        while name in used:
            name, k = f"{base} {k}", k + 1
        self.user_themes.append({"name": name, "colors": dict(cols)})
        self.s["user_themes"] = self.user_themes
        self.theme_tab = "mine"
        self._render_system()
        return name

    def _save_user_theme(self, old_name, name, cols):
        t = next((t for t in self.user_themes if t["name"] == old_name), None)
        if t:
            t.update({"name": name, "colors": dict(cols)})
            if self.s.get("theme") == old_name:
                self.s["theme"] = name
        else:
            self.user_themes.append({"name": name, "colors": dict(cols)})
        self.s["user_themes"] = self.user_themes
        self.theme_tab = "mine"

    def _delete_theme(self, name):
        if not messagebox.askyesno("RGB Studio", f"'{name}' teması silinsin mi?"):
            return
        self._remove_user_theme(name)

    def _remove_user_theme(self, name):
        self.user_themes = [t for t in self.user_themes if t["name"] != name]
        self.s["user_themes"] = self.user_themes
        if self.s.get("theme") == name:
            self._apply_theme_name("Mor")
        else:
            self._render_system()

    def _change_icon(self):
        path = filedialog.askopenfilename(title="İkon seç", filetypes=[("Resim / ikon", "*.png *.ico"), ("Hepsi", "*.*")])
        if path:
            self._set_icon(os.path.normpath(path))

    def _set_icon(self, path):
        self.s["icon"] = path
        save_settings(self.s)
        apply_window_icon(self.root, path)
        if self.tray is not None:
            try:
                self.tray.icon = load_icon_image(path)
            except Exception:
                pass
        self._render_system()

    def _make_shortcut(self):
        ok, msg = create_shortcut(icon_for_shortcut(self.s.get("icon", "")))
        if ok:
            messagebox.showinfo("RGB Studio", "Masaüstüne 'RGB Studio' kısayolu oluşturuldu.")
        else:
            messagebox.showerror("RGB Studio", f"Kısayol oluşturulamadı:\n{msg}")

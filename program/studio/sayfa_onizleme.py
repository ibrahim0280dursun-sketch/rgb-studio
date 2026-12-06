"""App'in Önizleme sayfası ve mod yönetimi (mod anahtarları 'b:<ad>[|Bas/Tiz]' ya da 'c:<id>',
favoriler, kendi modların, mod düzenleyici).

Bağlı olduğu modüller: ayarlar, efektler, parcaciklar, sahne, sarki_modlari, ses, tema
"""

import time

try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:  # sadece efekt testleri için
    tk = None

from .efektler import EFFECTS, color_badge
from .ses import FOCUS, THR_STEPS
from .sarki_modlari import ALL_EFFECTS, MUSIC_EFFECTS
from .ayarlar import tr_key
from .tema import BG, DANGER, SUCCESS, ACC, ACC_H, CARD, CARD2, LINE, FONT, FONT_B, FONT_S, MUTED, PINK, TXT
from .parcaciklar import ask_text, auto_wrap, ButtonGrid, modal, ModernScrollbar, tab_panel, flat_button, make_card, ModernScale, PaletteEditor, ScrollFrame,\
    set_button_bg
from .sahne import pct_from_speed, SceneView, SLIDER_INFO, speed_from_pct


class OnizlemeSayfasi:
    # ================= Önizleme sayfası =================
    def _build_preview_page(self, pg):
        # Yerleşim sayfasıyla aynı düzen: solda sekmeli panel, sağda önizleme
        pg.columnconfigure(1, weight=1)
        pg.rowconfigure(0, weight=1)
        pc, pi = make_card(pg, "Önizleme")
        pc.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        self.preview_view = SceneView(self, pi, selectable=True)
        self.hint = tk.Label(pi, text="", bg=CARD, fg=PINK, font=FONT, anchor="w", justify="left")
        self.hint.pack(fill="x", pady=(8, 0))
        auto_wrap(self.hint, pi)

        panel, self.pv_tabbar, side, self.pv_tab_btns = tab_panel(pg, self.PV_TABS, self._pv_tab)
        panel.grid(row=0, column=0, sticky="ns")      # sekmeler panelin başlık şeridinde
        self.pv_tabs = {}

        # --- Modlar sekmesi (liste kendi kaydırma çubuğuyla boyu doldurur) ---
        mt = tk.Frame(side, bg=BG)
        mt.grid(row=0, column=0, sticky="nsew")
        mt.columnconfigure(0, weight=1)
        mt.rowconfigure(0, weight=1)
        self.pv_tabs["mod"] = mt
        mc, mi = make_card(mt, "Modlar")
        mc.grid(row=0, column=0, sticky="nsew")
        mi.rowconfigure(1, weight=1)
        mi.columnconfigure(0, weight=1)
        self.pv_mode_hint = tk.Label(mi, text="", bg=CARD, fg=ACC_H, font=FONT, anchor="w", justify="left")
        self.pv_mode_hint.grid(row=0, column=0, columnspan=2, sticky="ew")
        auto_wrap(self.pv_mode_hint, mi)
        self.listbox = tk.Listbox(mi, width=20, bg=CARD, fg=TXT, font=FONT, bd=0, highlightthickness=0,
                                  selectbackground=ACC, selectforeground="#ffffff", activestyle="none",
                                  exportselection=False)
        sb = ModernScrollbar(mi, command=self.listbox.yview, bg=CARD)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.grid(row=1, column=0, sticky="nsew")
        sb.grid(row=1, column=1, sticky="ns")
        self.listbox.bind("<<ListboxSelect>>", lambda e: self._on_effect())
        tools = ButtonGrid(mi, cols=3)            # üstte tam genişlikte yeni mod, altında eşit üç düğme
        tools.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        tools.add(flat_button(tools, "＋  Yeni mod olarak kaydet", self._save_as_new_mode, bg=SUCCESS), span=3)
        self.fav_btn = tools.add(flat_button(tools, "☆  Favori", self._toggle_favorite, bg=CARD2, size="small"))
        self.edit_btn = tools.add(flat_button(tools, "✎  Düzenle", self._edit_mode, bg=CARD2, size="small"))
        self.del_btn = tools.add(flat_button(tools, "🗑  Sil", self._delete_mode, bg=CARD2, size="small"))
        legend = tk.Label(mi, text="● 1 renk / ●● 2 renk / ●●● palet: mod renklerini Ayarlar'daki paletten alır ve "
                                   "'Renk değiştir' ile değişir. İşaretsiz modlar kendi renklerini kullanır.",
                          bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        legend.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        auto_wrap(legend, mi)
        self.list_map = []
        self._sel_index = None
        self._fill_mode_list()

        # --- Seçim ve gruplar sekmesi: cihaza / gruba özel mod ---
        sfx = ScrollFrame(side, fill=True)
        sfx.grid(row=0, column=0, sticky="nsew")
        sfx.inner.columnconfigure(0, weight=1)
        self.pv_tabs["secim"] = sfx
        sc, si = make_card(sfx.inner, "Seçili cihazlar")
        sc.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        self.pv_info = tk.Label(si, text="", bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left")
        self.pv_info.pack(fill="x")
        auto_wrap(self.pv_info, si)
        bf = ButtonGrid(si)
        bf.pack(fill="x", pady=(8, 0))
        bf.add(flat_button(bf, "Tümünü seç", lambda: self._pv_select(set(self._pv_visible())), bg=CARD2))
        bf.add(flat_button(bf, "Seçimi kaldır", lambda: self._pv_select(set()), bg=CARD2))
        bf.add(flat_button(bf, "▣  Grupla", self._pv_group, bg=CARD2))
        bf.add(flat_button(bf, "Gruptan çıkar", self._pv_ungroup, bg=DANGER))
        bf.add(flat_button(bf, "⟲  Seçililer genel moda dönsün", self._pv_reset_selected, bg=CARD2), span=2)
        gc, gi = make_card(sfx.inner, "Gruplar")
        gc.grid(row=1, column=0, sticky="nsew")
        sfx.inner.rowconfigure(1, weight=1)
        self.pv_groups_box = tk.Frame(gi, bg=CARD)
        self.pv_groups_box.pack(fill="x")

        # --- Şemalar sekmesi ---
        sfx2 = ScrollFrame(side, fill=True)
        sfx2.grid(row=0, column=0, sticky="nsew")
        sfx2.inner.columnconfigure(0, weight=1)
        self.pv_tabs["sema"] = sfx2
        prc, pri = make_card(sfx2.inner, "Kayıtlı şemalar")
        prc.grid(row=0, column=0, sticky="nsew")
        sfx2.inner.rowconfigure(0, weight=1)
        flat_button(pri, "＋  Şu anki önizlemeyi kaydet", self._pv_save_preset, bg=SUCCESS).pack(anchor="w")
        self.pv_presets_box = tk.Frame(pri, bg=CARD)
        self.pv_presets_box.pack(fill="x", pady=(8, 0))
        self._pv_refresh()
        self._pv_tab(getattr(self, "pv_tab", "mod"))

    PV_TABS = (("mod", "Modlar"), ("secim", "Seçim"), ("sema", "Şemalar"))

    def _pv_tab(self, key):
        """Sağ panel sekmesi (Yerleşim sayfasındaki gibi: gizle/göster yerine öne al)."""
        self.pv_tab = key
        self.pv_tabs[key].tkraise()
        counts = {"secim": len(self.preview_multi), "sema": len(self.preview_presets)}
        for k, text in self.PV_TABS:
            b = self.pv_tab_btns[k]
            set_button_bg(b, ACC if k == key else CARD2)
            b.configure(text=f"{text} ({counts[k]})" if counts.get(k) else text)
        self.pv_tabbar.schedule()

    # ---- mod anahtarları: "b:<hazır mod>" / "c:<kendi mod no>" ----
    def _custom(self, key):
        if key and key.startswith("c:"):
            return next((m for m in self.custom_modes if m["id"] == key[2:]), None)
        return None

    @staticmethod
    def _split_builtin(key):
        """'b:Ad|Bas' -> ('Ad', 'Bas');  'b:Ad' -> ('Ad', '')"""
        body = key[2:]
        name, _, var = body.partition("|")
        return name, var

    def _mode_cls(self, key):
        by_name = {e.name: e for e in ALL_EFFECTS}
        if key and key.startswith("b:"):
            name, var = self._split_builtin(key)
            cls = by_name.get(name)
            if var and (var not in FOCUS or not getattr(cls, "needs_audio", False)):
                return None
            return cls
        m = self._custom(key)
        return by_name.get(m["base"]) if m else None

    def _mode_name(self, key):
        m = self._custom(key)
        if m:
            return m["name"]
        if not key:
            return ""
        name, var = self._split_builtin(key)
        return f"{name} ({var.lower()})" if var else name

    def _mode_audio(self, key):
        """Şarkı modu ses ayarları: odak (Tümü/Bas/Tiz), duyarlılık, vuruş eşiği."""
        m = self._custom(key)
        if m:
            return {"focus": m.get("focus", "Tümü") if m.get("focus") in FOCUS else "Tümü",
                    "sens": float(m.get("sens", 1.0)), "thr": float(m.get("thr", 1.5))}
        var = self._split_builtin(key)[1] if key and key.startswith("b:") else ""
        return {"focus": var or "Tümü", "sens": 1.0, "thr": 1.5}

    def _mode_sections(self):
        fav = [k for k in self.favorites if self._mode_cls(k) is not None]
        light = ["b:" + e.name for e in sorted(EFFECTS, key=lambda e: tr_key(e.name))]
        mine = ["c:" + m["id"] for m in sorted(self.custom_modes, key=lambda m: tr_key(m["name"]))]
        music = ["b:" + e.name + suf for e in sorted(MUSIC_EFFECTS, key=lambda e: tr_key(e.name))
                 for suf in ("", "|Bas", "|Tiz")]          # her şarkı modunun bas ve tiz sürümü
        secs = []
        if fav:
            secs.append(("★  FAVORİLER", fav))
        secs.append(("IŞIK MODLARI", light))
        if mine:
            secs.append(("✦  MODLARIM", mine))
        secs.append(("♪  ŞARKI MODLARI", music))
        return secs

    def _fill_mode_list(self):
        """Listeyi yeniden doldurur; kaydırma konumu ve tıklanan satır yerinde kalır."""
        lb = self.listbox
        try:
            top = lb.yview()[0]
        except Exception:
            top = 0.0
        clicked = self._sel_index
        lb.delete(0, "end")
        self.list_map = []
        favs = set(self.favorites)
        for title, keys in self._mode_sections():
            if self.list_map:
                lb.insert("end", "")
                self.list_map.append(None)
            lb.insert("end", title)
            lb.itemconfigure("end", fg=MUTED, selectbackground=CARD, selectforeground=MUTED)
            self.list_map.append(None)
            target = self._target_key()
            for k in keys:
                active = k == target
                badge = color_badge(self._mode_cls(k))       # 12.10: kaç renk kullanır
                text = (("  ▶  " if active else "      ") + self._mode_name(k) + ("   ★" if k in favs else "")
                        + ("     " + badge if badge else ""))
                lb.insert("end", text)
                if active:
                    lb.itemconfigure("end", fg=ACC_H)
                self.list_map.append(k)
        target = self._target_key()
        if clicked is None or clicked >= len(self.list_map) or self.list_map[clicked] != target:
            clicked = self.list_map.index(target) if target in self.list_map else None
            if clicked is not None and self._sel_index is None:
                top = None                                  # ilk açılış: aktif mod görünsün
        self._sel_index = clicked
        lb.selection_clear(0, "end")
        if clicked is not None:
            lb.selection_set(clicked)
        if top is None and clicked is not None:
            lb.see(clicked)
        elif top is not None:
            lb.yview_moveto(top)
        self._update_mode_ui()

    def _target_key(self):
        """Modlar listesinin üzerinde çalıştığı mod. Önizlemede cihaz seçiliyse seçililerin ortak modu (hepsi
        aynı değilse None), değilse genel mod. Favori / Yeni mod / Düzenle / Sil bu modla çalışır.
        (12.3'e kadar hep genel modu kullanıyordu: cihaz seçiliyken liste 'donmuş' gibi görünüyordu.)"""
        if getattr(self, "preview_multi", None):
            ks = {self.zone_modes.get(z, self.mode_key) for z in self.preview_multi}
            return ks.pop() if len(ks) == 1 else None
        return self.mode_key

    def _update_mode_ui(self):
        cls = self._mode_cls(self.mode_key)
        mine = self._custom(self.mode_key) is not None
        icon = "♪" if getattr(cls, "needs_audio", False) else ("✦" if mine else "●")
        extra = f"   (temel: {cls.name})" if mine and cls else ""
        self.mode_badge.configure(text=f"{icon}  Aktif mod:  {self._mode_name(self.mode_key)}{extra}")
        tk_ = self._target_key()
        mine = self._custom(tk_) is not None
        fav = tk_ in self.favorites
        self.fav_btn.configure(text="★  Favori" if fav else "☆  Favori")    # favoriyse vurgu renginde
        set_button_bg(self.fav_btn, ACC if fav else CARD2)
        for b in (self.edit_btn, self.del_btn):
            set_button_bg(b, (DANGER if b is self.del_btn else CARD2) if mine else CARD)
            if not mine:
                b.configure(fg=MUTED)

    def _on_effect(self):
        sel = self.listbox.curselection()
        if not sel or self.list_map[sel[0]] is None:
            self.listbox.selection_clear(0, "end")
            if self._sel_index is not None:
                self.listbox.selection_set(self._sel_index)
            return
        self._sel_index = sel[0]
        self._apply_mode(self.list_map[sel[0]])

    def _apply_mode(self, key):
        cls = self._mode_cls(key)
        if cls is None:
            return
        if self.preview_multi:                  # önizlemede cihaz seçiliyse mod yalnızca seçililere
            for z in self.preview_multi:
                if key == self.mode_key:
                    self.zone_modes.pop(z, None)
                else:
                    self.zone_modes[z] = key
            self._sync_zone_ov()
            self._pv_refresh()
            return
        self.mode_key = key
        self.s["mode"] = key
        self.s["effect"] = cls.name
        m = self._custom(key)
        if m:                                   # kendi modun: kendi renkleri, hızı, parlaklığı ve yoğunluğu
            self.palette = [{"rgb": tuple(c["rgb"]), "on": bool(c.get("on", True))} for c in m["palette"]] or self.palette
            self._sync_palette()
            self._render_palette()
            self.speed_var.set(pct_from_speed(m.get("speed", 1.0)))
            self.intensity_var.set(int(m.get("intensity", 100)))
            if "brightness" in m:
                self.bright_var.set(int(m["brightness"]))
            self._on_sliders()
        au = self._mode_audio(key)
        with self.lock:
            self.effect_cls = cls
            self.params.focus, self.params.sens, self.params.thr = au["focus"], au["sens"], au["thr"]
            self.instances = {}
        self._fill_mode_list()
        self.wake.set()

    def _next_mode(self):
        cur = self._mode_cls(self.mode_key)
        group = getattr(cur, "needs_audio", False)
        order = [k for _, keys in self._mode_sections()[1 if self.favorites else 0:] for k in keys]
        keys = [k for k in order if getattr(self._mode_cls(k), "needs_audio", False) == group]
        if not keys:
            return
        nxt = keys[(keys.index(self.mode_key) + 1) % len(keys)] if self.mode_key in keys else keys[0]
        self._sel_index = None
        self._apply_mode(nxt)

    def _toggle_favorite(self):
        key = self._target_key()
        if key is None:
            return
        if key in self.favorites:
            self.favorites.remove(key)
        else:
            self.favorites.append(key)
        self.s["favorites"] = list(self.favorites)
        self._sel_index = None
        self._fill_mode_list()
        if hasattr(self, "_refresh_tray"):
            self._refresh_tray()                 # tepsi menüsündeki favori modlar

    def _current_settings(self):
        return {"palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in self.palette],
                "speed": round(self.params.speed, 3), "intensity": int(round(self.intensity * 100)),
                "brightness": int(self.bright_pct)}

    def _unique_mode_name(self, name, skip_id=None):
        names = {m["name"] for m in self.custom_modes if m["id"] != skip_id} | {e.name for e in ALL_EFFECTS}
        base, k = name, 2
        while name in names:
            name, k = f"{base} {k}", k + 1
        return name

    def _save_as_new_mode(self):
        """Seçili moddan yola çıkan yeni mod: kendi düzenleyicisinde renk, hız, parlaklık, yoğunluk (ve şarkı
        modunda bas/tiz, duyarlılık, hassasiyet) ayarlanıp kaydedilir."""
        key = self._target_key()
        cls = self._mode_cls(key)
        if cls is None:
            messagebox.showinfo("RGB Studio", "Seçili cihazların modları farklı. Önce listeden bir mod seç.")
            return
        m = self._custom(key)
        if m:                                    # kendi modundan yola çıkıyorsa onun ayarları
            data = {k: m[k] for k in ("palette", "speed", "intensity", "brightness") if k in m}
        else:
            data = self._current_settings()
        data.update(self._mode_audio(key))
        self._mode_editor(None, cls.name, f"{self._mode_name(key)} (benim)", data)

    def _edit_mode(self):
        m = self._custom(self._target_key())
        if not m:
            messagebox.showinfo("RGB Studio", "Hazır modlar değiştirilemez. Bu modu düzenlemek için önce "
                                              "'Yeni mod olarak kaydet' ile kendi modunu oluştur.")
            return
        data = {k: m[k] for k in ("palette", "speed", "intensity", "brightness", "focus", "sens", "thr") if k in m}
        data.setdefault("brightness", int(self.bright_pct))
        self._mode_editor(m, m["base"], m["name"], data)

    def _mode_editor(self, m, base, name, data):
        """Modun KENDİ ayarları: Ayarlar sayfasındaki değerlerden bağımsızdır."""
        old = getattr(self, "_mode_win", None)
        try:
            if old is not None and old.winfo_exists():   # aynı anda tek düzenleyici: eskisi kapanır
                old.destroy()
        except Exception:
            pass
        cls = {e.name: e for e in ALL_EFFECTS}.get(base)
        music = bool(getattr(cls, "needs_audio", False))
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        self._mode_win = win
        win.title("Modu düzenle" if m else "Yeni mod")
        win.transient(self.root)
        win.minsize(520, 0)
        tk.Label(win, text=("♪  " if music else "●  ") + f"Temel mod: {base}", bg=CARD, fg=MUTED, font=FONT,
                 anchor="w").pack(fill="x")
        tk.Label(win, text="Modun adı", bg=CARD, fg=TXT, font=FONT, anchor="w").pack(fill="x", pady=(10, 0))
        nvar = tk.StringVar(value=name)
        tk.Entry(win, textvariable=nvar, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT,
                 width=40).pack(fill="x", pady=(4, 12), ipady=6)

        tk.Label(win, text="RENK PALETİ  (⠿ ile sürükleyerek sırala)", bg=CARD, fg=MUTED, font=FONT_S,
                 anchor="w").pack(fill="x", pady=(0, 6))
        items = [{"rgb": tuple(c["rgb"]), "on": bool(c.get("on", True))} for c in data.get("palette") or []] or \
            [{"rgb": (139, 92, 246), "on": True}]
        pe = PaletteEditor(win, win, items, buttons_below=True)
        pe.pack(fill="x", pady=(0, 12))

        grid = tk.Frame(win, bg=CARD)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        info = tk.Label(win, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left", wraplength=480)
        vars_ = {}

        def row(r, key, label, val, lo, hi, fmt, text):
            v = tk.IntVar(value=int(val))
            vars_[key] = v
            tk.Label(grid, text=label, bg=CARD, fg=MUTED, font=FONT, width=11, anchor="w").grid(row=r, column=0,
                                                                                               sticky="w", pady=6)
            lbl = tk.Label(grid, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=7, anchor="e")

            def changed():
                lbl.configure(text=fmt(v.get()))
                info.configure(text=text)

            sc = ModernScale(grid, v, lo, hi, changed)
            sc.grid(row=r, column=1, sticky="ew", padx=10)
            sc.bind("<Enter>", lambda e: info.configure(text=text), add="+")
            lbl.grid(row=r, column=2, sticky="e")
            lbl.configure(text=fmt(v.get()))
            return sc

        pct = lambda x: f"%{x}"
        row(0, "speed", "Hız", pct_from_speed(data.get("speed", 1.0)), 1, 100, pct, SLIDER_INFO["speed"])
        row(1, "brightness", "Parlaklık", data.get("brightness", 100), 0, 100, pct, SLIDER_INFO["bright"])
        row(2, "intensity", "Yoğunluk", data.get("intensity", 100), 1, 100, pct, SLIDER_INFO["intensity"])
        focus = {"v": data.get("focus", "Tümü") if data.get("focus") in FOCUS else "Tümü"}
        if music:
            row(3, "sens", "Duyarlılık", int(round(float(data.get("sens", 1.0)) * 100)), 25, 300, pct,
                "Duyarlılık: sesin ışığa ne kadar güçlü yansıdığı. Sessiz çalan şarkıda artır, ışıklar hep tavanda "
                "kalıyorsa azalt. %100 = normal.")
            thr = float(data.get("thr", 1.5))
            k = min(range(len(THR_STEPS)), key=lambda i: abs(THR_STEPS[i] - thr))
            row(4, "thr", "Hassasiyet", len(THR_STEPS) - k, 1, len(THR_STEPS),
                lambda x: f"{x}/{len(THR_STEPS)}",
                "Hassasiyet: vuruşun ne kadar kolay yakalandığı. Yüksek değer küçük vuruşları da yakalar (daha çok "
                "yanıp söner), düşük değer yalnızca belirgin vuruşlarda tepki verir.")
            ff = tk.Frame(win, bg=CARD)
            ff.pack(fill="x", pady=(10, 0))
            tk.Label(ff, text="Tepki veren ses", bg=CARD, fg=MUTED, font=FONT, width=11, anchor="w").pack(side="left")
            fbtns = {}

            def set_focus(f):
                focus["v"] = f
                info.configure(text="Tümü: bütün ses.  Bas: davul ve bas (vuruşlar).  Tiz: zil, vokal ve "
                                    "yüksek sesler.")
                for k2, b in fbtns.items():
                    set_button_bg(b, ACC if k2 == f else CARD2)

            for f in FOCUS:
                fbtns[f] = flat_button(ff, f, lambda f=f: set_focus(f), bg=CARD2)
                fbtns[f].pack(side="left", padx=(8, 0))
            set_focus(focus["v"])
        info.pack(fill="x", pady=(10, 0))
        info.configure(text="Bu ayarlar sadece bu moda aittir; Ayarlar sayfasındaki değerleri değiştirmez.")

        def save():
            nm = str(nvar.get() or "").strip()
            if not nm:
                return
            out = {"palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in pe.items],
                   "speed": round(speed_from_pct(vars_["speed"].get()), 3),
                   "brightness": int(vars_["brightness"].get()), "intensity": int(vars_["intensity"].get())}
            if music:
                out.update({"focus": focus["v"], "sens": round(vars_["sens"].get() / 100, 2),
                            "thr": THR_STEPS[len(THR_STEPS) - int(vars_["thr"].get())]})
            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()
            self._mode_win = None
            # pencere tamamen kapandıktan sonra uygula (yakalama ve odak ana pencereye dönsün)
            if m:
                self.root.after(1, lambda: self._update_custom_mode(m["id"], nm, out))
            else:
                self.root.after(1, lambda: self._add_custom_mode(nm, base, out))

        btns = tk.Frame(win, bg=CARD)
        btns.pack(fill="x", pady=(16, 0))
        flat_button(btns, "Kaydet", save, bg=SUCCESS).pack(side="right")
        flat_button(btns, "Vazgeç", win.destroy, bg=DANGER).pack(side="right", padx=8)
        modal(win)
        return win

    def _add_custom_mode(self, name, base, data=None):
        m = {"id": f"{int(time.time() * 1000):x}", "name": self._unique_mode_name(name), "base": base}
        m.update(data if isinstance(data, dict) else self._current_settings())
        self.custom_modes.append(m)
        self.s["custom_modes"] = self.custom_modes
        self._sel_index = None
        self._apply_mode("c:" + m["id"])
        return m

    def _update_custom_mode(self, mid, name, data):
        """data: modun yeni ayarları (dict), True = şu anki ayarlar, False/None = sadece ad."""
        m = next((x for x in self.custom_modes if x["id"] == mid), None)
        if not m:
            return
        if name:
            m["name"] = self._unique_mode_name(name, skip_id=mid)
        if isinstance(data, dict):
            m.update(data)
        elif data:
            m.update(self._current_settings())
        self.s["custom_modes"] = self.custom_modes
        if "c:" + mid in self.zone_modes.values():
            self._sync_zone_ov()                     # cihaza özel olarak kullanılıyorsa yeni ayarları motora ver
        if self.mode_key == "c:" + mid and isinstance(data, dict):
            multi, self.preview_multi = self.preview_multi, set()   # genel mod: seçili cihazlara dokunma
            self._apply_mode(self.mode_key)          # aktif mod düzenlendiyse hemen uygula
            self.preview_multi = multi
        self._fill_mode_list()

    def _delete_mode(self):
        m = self._custom(self._target_key())
        if not m:
            messagebox.showinfo("RGB Studio", "Sadece kendi oluşturduğun modlar silinebilir.")
            return
        if not messagebox.askyesno("RGB Studio", f"'{m['name']}' modu silinsin mi?"):
            return
        self._remove_custom_mode(m["id"])

    def _remove_custom_mode(self, mid):
        m = next((x for x in self.custom_modes if x["id"] == mid), None)
        if not m:
            return
        self.custom_modes.remove(m)
        key = "c:" + mid
        if key in self.favorites:
            self.favorites.remove(key)
        self.s["custom_modes"], self.s["favorites"] = self.custom_modes, list(self.favorites)
        self._sel_index = None
        self._sync_zone_ov()                     # bu modu kullanan cihazlar genel moda döner
        if self.mode_key == key:
            multi, self.preview_multi = self.preview_multi, set()
            self._apply_mode("b:" + m["base"])
            self.preview_multi = multi
        self._pv_refresh()
        self._fill_mode_list()

    # ================= Önizleme: cihaza / gruba özel mod, gruplar, şemalar =================
    def _mode_own(self, key):
        """Kendi modun renkleri, hızı, parlaklığı ve yoğunluğu (cihaza özel modda motor bunları kullanır);
        hazır modlarda None (genel ayarlar geçerli)."""
        m = self._custom(key)
        if not m:
            return None
        on = [tuple(c["rgb"]) for c in m.get("palette") or [] if c.get("on", True)] or \
            [tuple(c["rgb"]) for c in (m.get("palette") or [])[:1]]
        return {"colors": on or None, "speed": float(m.get("speed", 1.0)),
                "brightness": int(m.get("brightness", 100)) / 100, "intensity": max(1, int(m.get("intensity", 100))) / 100}

    def _sync_zone_ov(self):
        """zone_modes'u motorun okuyacağı biçime çevirir:
        {bölge: (anahtar, sınıf, odak, duyarlılık, eşik, kendi ayarları ya da None)}."""
        ov = {}
        for z, k in list(self.zone_modes.items()):
            cls = self._mode_cls(k)
            if cls is None:
                self.zone_modes.pop(z, None)
                continue
            au = self._mode_audio(k)
            ov[z] = (k, cls, au["focus"], au["sens"], au["thr"], self._mode_own(k))
        with self.lock:
            self.zone_ov = ov
        self.s["zone_modes"] = dict(self.zone_modes)
        self.wake.set()

    def _pv_visible(self):
        hidden = set(self.s.get("hidden_zones") or [])
        return [z["zid"] for z in getattr(self, "zone_info", []) if z["zid"] not in hidden]

    def _pv_group_of(self, zid):
        return next((g for g in self.preview_groups if zid in g["members"]), None)

    def _pv_select(self, ids):
        self.preview_multi = set(ids)
        self._pv_refresh()

    def _pv_toggle(self, zid):
        """Bir cihazı seçer / bırakır; gruptaysa bütün grup birlikte."""
        g = self._pv_group_of(zid)
        ids = set(g["members"]) if g else {zid}
        if zid in self.preview_multi:
            self.preview_multi -= ids
        else:
            self.preview_multi |= ids
        self._pv_refresh()

    def _pv_menu_items(self):
        """Önizleme tuvalinde sağ tuş menüsü: seçililere mod ata, grupla / grubu çöz, genel moda döndür."""
        sel = sorted(self.preview_multi)
        n = len(sel)
        has = (lambda f: f) if sel else (lambda f: None)
        grouped = any(self._pv_group_of(z) for z in sel)
        modes = [(t.strip(), [(self._mode_name(k), lambda k=k: self._apply_mode(k)) for k in keys])
                 for t, keys in self._mode_sections()]
        return [
            (f"{n} cihaz seçili" if sel else "Cihaz seçili değil (bütün cihazlar)", None),
            None,
            ("Mod ata", modes),
            ("⟲  Genel moda dönsün", has(self._pv_reset_selected)),
            None,
            ("▣  Grup bağla", self._pv_group if n >= 2 else None),
            ("Grubu çöz", self._pv_ungroup if grouped else None),
            None,
            ("Seçimi temizle", has(lambda: self._pv_select(set()))),
        ]

    def _pv_reset_selected(self):
        for z in self.preview_multi:
            self.zone_modes.pop(z, None)
        self._sync_zone_ov()
        self._pv_refresh()

    def _pv_group(self):
        ids = sorted(self.preview_multi)
        if len(ids) < 2:
            messagebox.showinfo("RGB Studio", "Gruplamak için önizlemede en az iki cihaz seç (kutudaki seçim "
                                              "kutucuğuna tıkla).")
            return
        used = {g["name"] for g in self.preview_groups}
        k = 1
        while f"Grup {k}" in used:
            k += 1
        for g in self.preview_groups:                       # bir cihaz tek bir grupta olur
            g["members"] = [m for m in g["members"] if m not in ids]
        self.preview_groups = [g for g in self.preview_groups if len(g["members"]) > 1]
        self.preview_groups.append({"id": f"p{int(time.time() * 1000):x}", "name": f"Grup {k}", "members": ids})
        self._pv_store()

    def _pv_ungroup(self, gid=None):
        for g in self.preview_groups:
            if gid is not None:
                if g["id"] == gid:
                    g["members"] = []
            else:
                g["members"] = [m for m in g["members"] if m not in self.preview_multi]
        self.preview_groups = [g for g in self.preview_groups if len(g["members"]) > 1]
        self._pv_store()

    def _pv_rename_group(self, gid):
        g = next((g for g in self.preview_groups if g["id"] == gid), None)
        if not g:
            return
        name = ask_text(self.root, "Grubun adı", "Yeni ad:", g["name"])
        if name and name.strip():
            g["name"] = name.strip()
            self._pv_store()

    def _pv_store(self):
        self.s["preview_groups"] = self.preview_groups
        self._mirror_groups("preview")
        self.preview_view.invalidate()
        self._pv_refresh()

    def _pv_save_preset(self):
        name = ask_text(self.root, "Şemayı kaydet", "Şemanın adı:", f"Şema {len(self.preview_presets) + 1}")
        if not name or not name.strip():
            return
        name = name.strip()
        if self._shared():                 # ortak şema: yerleşim, akış ve yön de kaydedilir
            self._store_preset(name)
            return
        self.preview_presets = [p for p in self.preview_presets if p["name"] != name]
        self.preview_presets.append({"name": name, "mode": self.mode_key, "zone_modes": dict(self.zone_modes),
                                     "groups": [dict(g, members=list(g["members"])) for g in self.preview_groups]})
        self.s["preview_presets"] = self.preview_presets
        self._pv_refresh()

    def _pv_apply_preset(self, name):
        p = next((p for p in self.preview_presets if p["name"] == name), None)
        if not p:
            return
        if self._shared() and "layout" in p and not getattr(self, "_loading_shared", False):
            self._loading_shared = True
            try:
                self._load_preset(name)              # ortak şema: yerleşim de yüklenir
            finally:
                self._loading_shared = False
        self.preview_multi = set()
        self.zone_modes = dict(p.get("zone_modes") or {})
        self.preview_groups = [dict(g, members=list(g["members"])) for g in (p.get("groups") or [])]
        self.s["preview_groups"] = self.preview_groups
        if self._mode_cls(p.get("mode")):
            self._sel_index = None
            self._apply_mode(p["mode"])
        self._sync_zone_ov()
        self._pv_store()

    def _pv_delete_preset(self, name):
        self.preview_presets = [p for p in self.preview_presets if p["name"] != name]
        self.s["preview_presets"] = self.preview_presets
        if self._shared():
            self.layout_presets = [p for p in self.layout_presets if p["name"] != name]
            self._mirror_presets("preview")
        self._pv_refresh()

    def _pv_refresh(self):
        """Seçim bilgisini, grup listesini ve şema listesini yeniden yazar."""
        if not hasattr(self, "pv_info"):
            return
        names = {z["zid"]: z["title"] for z in getattr(self, "zone_info", [])}
        n = len(self.preview_multi)
        if n:
            txt = (f"{n} cihaz seçili. Modlar sekmesinde bir moda tıklarsan yalnızca seçili cihazlara uygulanır "
                   f"(genel modu seçmek onları genel moda döndürür). Sağ tıklayınca hızlı menü açılır.")
        else:
            txt = ("Önizlemede cihazların sol üstündeki kutucuğa tıkla, fareyle alan çiz ya da Ctrl+A ile hepsini "
                   "seç (sağ tuşu basılı tutup alan çizince hızlı menü açılır). Seçili cihaz yokken Modlar listesi bütün cihazların genel modunu değiştirir.")
        own = len(self.zone_modes)
        if own:
            txt += f"\nKendi modu olan cihaz: {own}."
        self.pv_info.configure(text=txt)
        self.pv_mode_hint.configure(text=(f"{n} cihaz seçili: seçtiğin mod yalnızca onlara uygulanır." if n
                                          else "Seçili cihaz yok: mod bütün cihazlara uygulanır."))
        self.pv_mode_hint.grid_configure(pady=(0, 8))
        if hasattr(self, "pv_tab_btns"):
            self._pv_tab(getattr(self, "pv_tab", "mod"))
        for w in self.pv_groups_box.winfo_children():
            w.destroy()
        if not self.preview_groups:              # Yerleşim'deki gibi bilgi yazısı (boş kalmasın)
            info = tk.Label(self.pv_groups_box, text="Henüz grup yok. Önizlemede birden fazla cihaz seçip "
                            "'Grupla'ya bas (ya da sağ tıklayıp 'Grup bağla'). Gruptaki cihazlar birlikte seçilir ve "
                            "aynı modu alır.", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
            info.pack(fill="x")
            auto_wrap(info, self.pv_groups_box)
        for g in self.preview_groups:
            row = tk.Frame(self.pv_groups_box, bg=CARD2, padx=12, pady=6)
            row.pack(fill="x", pady=2)
            members = ", ".join(names.get(m, m) for m in g["members"])
            mk = {self.zone_modes.get(m) for m in g["members"]}
            mode = self._mode_name(next(iter(mk))) if len(mk) == 1 and None not in mk else "genel mod"
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=f"▣ {g['name']}  ·  {mode}", bg=CARD2, fg=TXT, font=FONT_B,
                     anchor="w").grid(row=0, column=0, sticky="w")
            ml = tk.Label(row, text=members, bg=CARD2, fg=MUTED, font=FONT, anchor="w", justify="left")
            ml.grid(row=1, column=0, sticky="w")
            bb = tk.Frame(row, bg=CARD2)
            bb.grid(row=0, column=1, rowspan=2, sticky="e")
            flat_button(bb, "Çöz", lambda gid=g["id"]: self._pv_ungroup(gid), bg=DANGER, size="small").pack(side="right")
            flat_button(bb, "✎", lambda gid=g["id"]: self._pv_rename_group(gid), bg=LINE,
                        size="small").pack(side="right", padx=(0, 6))
            flat_button(bb, "Seç", lambda g=g: self._pv_select(set(g["members"])), bg=LINE,
                        size="small").pack(side="right", padx=(0, 6))
        for w in self.pv_presets_box.winfo_children():
            w.destroy()
        if not self.preview_presets:
            tk.Label(self.pv_presets_box, text="Henüz şema yok.", bg=CARD, fg=MUTED, font=FONT,
                     anchor="w").pack(fill="x")
        for p in self.preview_presets:
            row = tk.Frame(self.pv_presets_box, bg=CARD2, padx=12, pady=6)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=p["name"], bg=CARD2, fg=TXT, font=FONT_B, anchor="w").pack(side="left")
            flat_button(row, "Sil", lambda n=p["name"]: self._pv_delete_preset(n), bg=DANGER,
                        size="small").pack(side="right")
            flat_button(row, "Uygula", lambda n=p["name"]: self._pv_apply_preset(n), bg=SUCCESS,
                        size="small").pack(side="right", padx=(0, 6))
        self.preview_view.invalidate()
        if hasattr(self, "listbox"):
            self._sel_index = None
            self._fill_mode_list()               # ▶ işareti ve düğmeler seçili cihazların moduna göre

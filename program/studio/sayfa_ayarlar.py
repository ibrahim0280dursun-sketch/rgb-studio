"""App'in Ayarlar sayfası: renk paleti, hız/parlaklık/yoğunluk, klavye-fare tepkileri, kilit tuşları,
efekt akışı ve yönü, ışıkları aç/kapat.

Bağlı olduğu modüller: ayarlar, parcaciklar, sahne, tema, tepkiler, yerlesim
"""

try:
    import tkinter as tk
except ImportError:  # sadece efekt testleri için
    tk = None

from .tepkiler import HOTKEY_ACTIONS, hotkey_label, INPUT, KB_REACTIONS, lock_led_index, MOUSE_REACTIONS
from .ayarlar import to_hex
from .kayit import LOG_DIR
from .tema import ACC, ACC_H, CARD, CARD2, DANGER, FONT, FONT_B, LINE, MUTED, PINK, SUCCESS, TXT
from .parcaciklar import (auto_wrap, flat_button, FlowFrame, make_card, modal, PaletteEditor, pick_color, purple_check,
    purple_scale, ScrollFrame, set_button_bg, text_width_chars)
from .yerlesim import DIRECTIONS
from .sahne import (bright_from_pct, pct_from_speed, set_slider_max, SLIDER_INFO, SLIDER_MAX,
    SLIDER_MAX_DEFAULT, SLIDER_MAX_LIMITS, speed_from_pct)


class AyarlarSayfasi:
    # ================= Ayarlar sayfası =================
    def _build_settings_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        inner = sf.inner
        inner.columnconfigure(0, weight=1)

        c, ci = make_card(inner, "Renk paleti")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        lbl = tk.Label(ci, text="Tikli renkler efektlerde kullanılır. Renge tıklayarak değiştir, ✕ ile sil, "
                                "istediğin kadar renk ekle. Sırayı değiştirmek için rengi ⠿ tutamağından tutup "
                                "başka bir rengin üstüne sürükle.", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                       justify="left")
        lbl.pack(fill="x", pady=(0, 10))
        auto_wrap(lbl, ci)
        self.pal_editor = PaletteEditor(ci, self.root, self.palette, on_change=self._sync_palette)
        self.pal_editor.pack(fill="x")
        self.palette_flow = self.pal_editor.flow

        c, ci = make_card(inner, "Hız, parlaklık ve yoğunluk")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        flat_button(c.head, "⚙  %100 değerleri", self._slider_max_dialog, bg=LINE, size="small").pack(side="right")
        ci.columnconfigure(1, weight=1)
        self.speed_var = tk.IntVar(value=pct_from_speed(self.params.speed))
        self.bright_var = tk.IntVar(value=int(self.bright_pct))
        self.intensity_var = tk.IntVar(value=int(round(self.intensity * 100)))
        self.speed_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        self.bright_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        self.intensity_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        for r, (key, name, var, lo, lbl2) in enumerate((("speed", "Hız", self.speed_var, 1, self.speed_lbl),
                                                        ("bright", "Parlaklık", self.bright_var, 0, self.bright_lbl),
                                                        ("intensity", "Yoğunluk", self.intensity_var, 1,
                                                         self.intensity_lbl))):
            tk.Label(ci, text=name, bg=CARD, fg=MUTED, font=FONT, width=10, anchor="w").grid(row=r, column=0, sticky="w", pady=8)
            sc = purple_scale(ci, var, lo, 100, 1, lambda k=key: self._on_sliders(src=k))
            sc.grid(row=r, column=1, sticky="ew", padx=10)
            sc.bind("<Enter>", lambda e, k=key: self._slider_info(k), add="+")
            lbl2.grid(row=r, column=2, sticky="e")
        self.slider_info_lbl = tk.Label(ci, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.slider_info_lbl.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        auto_wrap(self.slider_info_lbl, ci)
        self._slider_info("speed")
        self._on_sliders(apply=False)

        c, ci = make_card(inner, "Klavye ve fare tepkileri")
        c.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        self.react_btns = {}
        rw = text_width_chars(list(KB_REACTIONS) + list(MOUSE_REACTIONS))   # bütün tepki düğmeleri eşit genişlikte
        for key, label, options in (("kb", "Klavyede tuşa basınca", KB_REACTIONS), ("ms", "Fareyle tıklayınca", MOUSE_REACTIONS)):
            tk.Label(ci, text=label, bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
            fr = FlowFrame(ci)
            fr.pack(fill="x", pady=(6, 12))
            self.react_btns[key] = {}
            for o in options:
                self.react_btns[key][o] = flat_button(fr, o, lambda k=key, o=o: self._set_reaction(k, o), bg=CARD2,
                                                      width=rw)
        tk.Label(ci, text="'Renk değiştir' (tepki ya da kısayol) şu renklere geçsin", bg=CARD, fg=MUTED, font=FONT,
                 anchor="w", justify="left").pack(fill="x")
        fr = FlowFrame(ci)
        fr.pack(fill="x", pady=(6, 12))
        self.color_switch_btns = {k: flat_button(fr, t, lambda k=k: self._set_color_switch(k), bg=CARD2, width=rw)
                                  for k, t in (("list", "Atadığım renkler"), ("random", "Rastgele renk"))}
        tk.Label(ci, text="Tepki renkleri ('Atadığım renkler' seçiliyse sırayla bunlara geçer; tuş dalgası da bu renkte "
                          "olur)", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left").pack(fill="x")
        self.react_items = [{"rgb": tuple(c), "on": True} for c in self.react_colors]
        self.react_editor = PaletteEditor(ci, self.root, self.react_items, on_change=self._react_changed, tick=False,
                                          add_text="＋  Renk", title="Tepki rengi", reset=False)
        self.react_editor.pack(fill="x", pady=(6, 12))
        self.react_flow = self.react_editor.flow
        info = tk.Label(ci, text="Tuş ışığı (dalga): basılan tuştan bir ışık dalgası çıkar ve Yerleşim sayfasındaki "
                                 "gerçek mesafelere göre kasa fanlarına, fareye, bütün cihazlara yayılır.  "
                                 "Tuş ışığı (sadece tuş): yalnızca basılan tuş / tıklanan fare düğmesi yanıp söner.  "
                                 "Tuş ışığı (tüm fare): tıklayınca farenin bütün ışıkları yanıp söner.",
                        bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        info.pack(fill="x")
        auto_wrap(info, ci)
        self.react_hint = tk.Label(ci, text="", bg=CARD, fg=PINK, font=FONT, anchor="w")
        self.react_hint.pack(fill="x", pady=(6, 0))
        self._paint_reactions()

        # kısayol tuşları (12.9): bir ya da birkaç tuşa (aynı anda) basınca mod / renk değişir
        tk.Label(ci, text="Kısayol tuşları (bir ya da aynı anda birkaç klavye tuşu / fare düğmesi; program "
                          "arka plandayken de çalışır)", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                 justify="left").pack(fill="x", pady=(14, 6))
        self.hotkey_box = tk.Frame(ci, bg=CARD)
        self.hotkey_box.pack(fill="x")
        flat_button(ci, "＋  Kısayol ekle", self._hotkey_dialog, bg=SUCCESS).pack(anchor="w", pady=(8, 0))
        self._render_hotkeys()

        c, ci = make_card(inner, "Kilit tuşları (klavye)")
        self._lock_ci = ci
        c.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        tk.Label(ci, text="Açıkken o tuş seçtiğin renkte yanık kalsın (program arka plandayken de):", bg=CARD, fg=MUTED, font=FONT,
                 anchor="w").pack(fill="x", pady=(0, 6))
        lf = FlowFrame(ci)
        lf.pack(fill="x")
        self.lock_vars = {}
        for key, text in (("caps", "Caps Lock"), ("num", "Num Lock"), ("scroll", "Scroll Lock")):
            v = tk.BooleanVar(value=bool(self.lock_keys.get(key)))
            self.lock_vars[key] = v
            kt = tk.Frame(lf, bg=CARD2, padx=12, pady=6, highlightthickness=2, highlightbackground=CARD2)
            purple_check(kt, v, lambda k=key: self._set_lock(k), text, bg=CARD2).pack(side="left")
        tile = tk.Frame(lf, bg=CARD2, padx=12, pady=6, highlightthickness=2, highlightbackground=CARD2)
        tk.Label(tile, text="Renk", bg=CARD2, fg=TXT, font=FONT).pack(side="left", padx=(0, 8))
        self.lock_btn = tk.Button(tile, text="", bg=to_hex(self.lock_color), activebackground=to_hex(self.lock_color),
                                  width=4, relief="flat", bd=0, cursor="hand2", command=self._pick_lock_color)
        self.lock_btn.pack(side="left", ipady=6)
        c, ci = make_card(inner, "Gruplar ve şemalar")
        c.grid(row=4, column=0, sticky="ew", pady=(0, 16))
        self.split_var = tk.BooleanVar(value=bool(getattr(self, "split_groups", False)))
        purple_check(ci, self.split_var, lambda: self._set_split_groups(self.split_var.get()),
                     "Önizleme ve Yerleşim grup / şemalarını ayır").pack(anchor="w")
        lbl = tk.Label(ci, text="Kapalıyken iki sayfa aynı grupları ve şemaları kullanır: birinde kurduğun grup "
                                "öbüründe de görünür, şema yerleşimi ve modları birlikte kaydeder / yükler. Açarsan "
                                "her sayfanın grupları ve şemaları ayrı tutulur.", bg=CARD, fg=MUTED, font=FONT,
                       anchor="w", justify="left")
        lbl.pack(fill="x", pady=(6, 0))
        auto_wrap(lbl, ci)
        ci = self._lock_ci
        ff = FlowFrame(ci)
        ff.pack(fill="x", pady=(8, 0))
        self.lock_flash_var = tk.BooleanVar(value=self.lock_flash)
        kt = tk.Frame(ff, bg=CARD2, padx=12, pady=6, highlightthickness=2, highlightbackground=CARD2)
        purple_check(kt, self.lock_flash_var, self._set_lock_flash, "Açılıp kapanınca yanıp sönsün",
                     bg=CARD2).pack(side="left")
        tile = tk.Frame(ff, bg=CARD2, padx=12, pady=6, highlightthickness=2, highlightbackground=CARD2)
        tk.Label(tile, text="Yanıp sönme rengi", bg=CARD2, fg=TXT, font=FONT).pack(side="left", padx=(0, 8))
        self.lock_flash_btn = tk.Button(tile, text="", bg=to_hex(self.lock_flash_color),
                                        activebackground=to_hex(self.lock_flash_color), width=4, relief="flat", bd=0,
                                        cursor="hand2", command=self._pick_lock_flash_color)
        self.lock_flash_btn.pack(side="left", ipady=6)
        self.lock_info = tk.Label(ci, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.lock_info.pack(fill="x", pady=(6, 0))
        auto_wrap(self.lock_info, ci)
        flat_button(ci, "Klavyede göster", self._show_lock_leds, bg=CARD2, size="small").pack(anchor="w", pady=(6, 0))
        self._update_lock_info()

    def _show_lock_leds(self, step=0):
        """Bulunan kilit LED'lerini cihazda sırayla 1,5 sn beyaz yakar (diğer LED'ler söner)."""
        found = list(getattr(self, "_lock_found", []))
        if not found:
            self._update_lock_info()
            found = list(getattr(self, "_lock_found", []))
        with self.lock:
            self.led_probe = found[step] if step < len(found) else None
        self.wake.set()
        if step < len(found):
            self.root.after(1500, lambda: self._show_lock_leds(step + 1))
        return found

    def _update_lock_info(self):
        """Kilit tuşu LED'i bulunan cihazları yazar; hiç yoksa LED adlarını loga yazar (sorunu bulmak için)."""
        lbl = getattr(self, "lock_info", None)
        if lbl is None or not lbl.winfo_exists():
            return
        info = list(getattr(self, "zone_info", None) or [])
        found, self._lock_found = [], []
        for z in info:
            lmap = z.get("lock_leds")
            if lmap is None:
                lmap = {k: [i] for k in ("caps", "num", "scroll")
                        for i in [lock_led_index(z.get("keys") or {}, k)] if i is not None}
            hit = []
            for k, t in (("caps", "Caps"), ("num", "Num"), ("scroll", "Scroll")):
                if lmap.get(k):
                    hit.append(f"{t} (LED {', '.join(str(i) for i in lmap[k])})")
                    self._lock_found += [(z["zid"], i) for i in lmap[k]]
            if hit:
                found.append(f"{z.get('title') or z.get('dev')}: {', '.join(hit)}")
        dark = max(self.lock_color) < 200
        if found:
            lbl.config(text="Kilit LED'i bulunan: " + "; ".join(found) + (
                "\nSeçtiğin renk koyu: klavyede sönük görünebilir, daha parlak bir renk seç." if dark else "")
                + "\n'Klavyede göster' bu LED'leri sırayla beyaz yakar: yanan tuş kilit tuşu değilse bana bildir.")
        elif info:
            lbl.config(text="Cihazlarında Caps / Num / Scroll Lock LED'i bulunamadı."
                       + (" Klavyenin LED adları loglar klasörüne yazıldı." if any(
                           z.get("dtype") in ("KEYBOARD", "KEYPAD") for z in info) else ""))
            kbs = [z for z in info if z.get("dtype") in ("KEYBOARD", "KEYPAD")]
            if kbs and any(self.lock_keys.values()) and not getattr(self, "_lock_logged", False):
                self._lock_logged = True
                try:
                    from .kayit import write_log
                    write_log("Kilit tuşu LED'i bulunamadı. LED adları:\n" + "\n".join(
                        f"{z.get('dev')} / {z.get('zone')} [{z.get('dtype')}]: {sorted(z.get('keys') or {})[:200]}"
                        for z in kbs[:6]), "kilit tuşları")
                except Exception:
                    pass
        else:
            lbl.config(text="")

    # ---- palet ----
    def _render_palette(self):
        self.pal_editor.set_items(self.palette)

    def _palette_move(self, src, dst):
        self.pal_editor.set_items(self.palette)
        self.pal_editor.move(src, dst)

    def _sync_palette(self, save=True):
        if not self.palette:
            self.palette = [{"rgb": (139, 92, 246), "on": True}]
        if not any(p["on"] for p in self.palette):
            self.palette[0]["on"] = True
        on = [tuple(p["rgb"]) for p in self.palette if p["on"]]
        with self.lock:
            self.color_seq = None           # palet elle değişti: Renk değiştir'in renkleri bırakılır
            self.hue_shift = {}
            self.params.colors = list(on)
            self.params.c1 = on[0]
            self.params.c2 = on[1] if len(on) > 1 else on[0]
        if save:
            self.s["palette"] = [{"rgb": list(p["rgb"]), "on": p["on"]} for p in self.palette]
        self.wake.set()

    def _palette_toggle(self, i, on):
        if i >= len(self.palette):
            return
        self.palette[i]["on"] = on
        forced = not any(p["on"] for p in self.palette)
        self._sync_palette()
        if forced:
            self._render_palette()

    def _palette_pick(self, i):
        res = pick_color(self.root, self.palette[i]["rgb"], "Rengi değiştir")
        if res:
            self.palette[i]["rgb"] = tuple(res)
            self._sync_palette()
            self._render_palette()

    def _palette_add(self):
        res = pick_color(self.root, (139, 92, 246), "Yeni renk")
        if res:
            self.palette.append({"rgb": tuple(res), "on": True})
            self._sync_palette()
            self._render_palette()

    def _palette_remove(self, i):
        if len(self.palette) > 1 and i < len(self.palette):
            del self.palette[i]
            self._sync_palette()
            self._render_palette()

    # ---- tepki renkleri ve kilit tuşları ----
    def _render_react_colors(self):
        self.react_items[:] = [{"rgb": tuple(c), "on": True} for c in self.react_colors]
        self.react_editor.set_items(self.react_items)

    def _react_changed(self):
        """Düzenleyicide (ekle / sil / değiştir / sürükle) değişince tepki renklerini güncelle."""
        with self.lock:
            self.react_colors = [tuple(p["rgb"]) for p in self.react_items]
        self.s["react_colors"] = [list(c) for c in self.react_colors]

    def _react_move(self, src, dst):
        self.react_editor.move(src, dst)

    def _save_react_colors(self):
        with self.lock:
            self.react_colors = [tuple(c) for c in self.react_colors]
        self.s["react_colors"] = [list(c) for c in self.react_colors]
        self._render_react_colors()

    def _react_pick(self, i):
        res = pick_color(self.root, self.react_colors[i], "Tepki rengi")
        if res:
            self.react_colors[i] = tuple(res)
            self._save_react_colors()

    def _react_add(self):
        res = pick_color(self.root, (255, 255, 255), "Yeni tepki rengi")
        if res:
            self.react_colors.append(tuple(res))
            self._save_react_colors()

    def _react_remove(self, i):
        if len(self.react_colors) > 1 and i < len(self.react_colors):
            del self.react_colors[i]
            self._save_react_colors()

    def _set_lock(self, key):
        with self.lock:
            self.lock_keys[key] = bool(self.lock_vars[key].get())
        self.s["lock_keys"] = dict(self.lock_keys)
        self._update_lock_info()
        self.wake.set()

    def _set_lock_flash(self):
        with self.lock:
            self.lock_flash = bool(self.lock_flash_var.get())
        self.s["lock_flash"] = self.lock_flash

    def _pick_lock_flash_color(self):
        res = pick_color(self.root, self.lock_flash_color, "Yanıp sönme rengi")
        if res:
            with self.lock:
                self.lock_flash_color = tuple(res)
            self.s["lock_flash_color"] = list(res)
            self.lock_flash_btn.configure(bg=to_hex(res), activebackground=to_hex(res))

    def _pick_lock_color(self):
        res = pick_color(self.root, self.lock_color, "Kilit tuşu rengi")
        if res:
            with self.lock:
                self.lock_color = tuple(res)
            self.s["lock_color"] = list(res)
            self._update_lock_info()
            self.lock_btn.configure(bg=to_hex(res), activebackground=to_hex(res))

    # ---- kaydırıcıların %100 değeri ----
    SLIDER_MAX_ROWS = (("speed_ms", "Hız", "ms",
                        "%100 hızda efektin bir turu kaç milisaniye sürsün. Küçük sayı = daha hızlı. %1 hız bunun "
                        "30 katı yavaştır."),
                       ("bright", "Parlaklık", "%",
                        "%100 parlaklık LED'lerin gerçek gücünün yüzde kaçı olsun. Işıklar çok parlaksa düşür."),
                       ("intensity_ms", "Yoğunluk", "ms",
                        "%100 yoğunlukta LED'in sönme süresi (milisaniye). 0 = anında geçiş; büyüdükçe en "
                        "yüksek yoğunlukta da kısa bir iz kalır."))

    def _slider_max_dialog(self):
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        win.title("Kaydırıcıların %100 değeri")
        win.transient(self.root)
        win.resizable(False, False)
        tk.Label(win, text="Kaydırıcı %100'deyken arka planda kullanılan değer:", bg=CARD, fg=TXT, font=FONT_B,
                 anchor="w").pack(fill="x", pady=(0, 10))
        vars_ = {}
        for key, name, unit, info in self.SLIDER_MAX_ROWS:
            lo, hi = SLIDER_MAX_LIMITS[key]
            row = tk.Frame(win, bg=CARD2, padx=12, pady=8)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=name, bg=CARD2, fg=TXT, font=FONT_B, width=10, anchor="w").grid(row=0, column=0,
                                                                                            sticky="w")
            v = tk.StringVar(value=str(SLIDER_MAX[key]))
            vars_[key] = v
            tk.Spinbox(row, from_=lo, to=hi, textvariable=v, width=7, bg=CARD, fg=TXT, buttonbackground=LINE,
                       insertbackground=TXT, relief="flat", font=FONT, increment=10 if hi > 100 else 5,
                       justify="right").grid(row=0, column=1, sticky="w", ipady=3)
            tk.Label(row, text=f"{unit}   (varsayılan {SLIDER_MAX_DEFAULT[key]}, {lo}-{hi})", bg=CARD2, fg=MUTED,
                     font=FONT).grid(row=0, column=2, sticky="w", padx=(8, 0))
            tk.Label(row, text=info, bg=CARD2, fg=MUTED, font=FONT, anchor="w", justify="left",
                     wraplength=440).grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))

        def apply(vals):
            self._set_slider_max(vals)
            win.destroy()

        def read():
            out = {}
            for k, v in vars_.items():
                try:
                    out[k] = float(str(v.get()).replace(",", "."))
                except ValueError:
                    out[k] = SLIDER_MAX[k]
            return out

        btns = tk.Frame(win, bg=CARD)
        btns.pack(fill="x", pady=(12, 0))
        flat_button(btns, "⟲  Varsayılan", lambda: apply(dict(SLIDER_MAX_DEFAULT)), bg=CARD2).pack(side="left")
        flat_button(btns, "Kaydet", lambda: apply(read()), bg=SUCCESS).pack(side="right")
        flat_button(btns, "Vazgeç", win.destroy, bg=DANGER).pack(side="right", padx=8)
        win.grab_set()
        return win

    def _set_slider_max(self, vals):
        """%100 değerlerini değiştirir. Hız kaydırıcısı aynı yüzdede kalır (yeni hız o yüzdeden hesaplanır)."""
        with self.lock:
            self.s["slider_max"] = set_slider_max(vals)
        self._on_sliders()

    # ---- hız / parlaklık / yoğunluk / akış / tepkiler ----
    def _slider_info(self, key):
        self.slider_info_lbl.configure(text=SLIDER_INFO[key])

    def _on_sliders(self, apply=True, src=None):
        if src:
            self._slider_info(src)
        sp, br, it = int(self.speed_var.get()), int(self.bright_var.get()), int(self.intensity_var.get())
        self.speed_lbl.configure(text=f"%{sp}")
        self.bright_lbl.configure(text=f"%{br}")
        self.intensity_lbl.configure(text=f"%{it}")
        if apply:
            with self.lock:
                self.params.speed = speed_from_pct(sp)
                self.bright_pct = br
                self.brightness = bright_from_pct(br)
                self.intensity = max(1, it) / 100
            self.s["intensity"] = it
            self.wake.set()

    def _set_flow(self, f):
        with self.lock:
            self.flow = f
            self.instances = {}
        self.s["flow"] = f
        self._paint_flow()
        self.wake.set()

    def _group_of(self, zid):
        return next((g for g in self.layout_groups if zid in g["members"]), None)

    def _effective_dir(self, zid):
        g = self._group_of(zid)
        d = (g.get("dir") if g else (self.layout.get(zid) or {}).get("dir"))
        return d if d in DIRECTIONS else self.direction

    def _set_direction(self, d):
        sel = [z for z in self.layout_multi if z in self.layout]
        with self.lock:
            if sel:                      # seçili cihazlar (ya da grupları) kendi yönünü alır
                for zid in sel:
                    g = self._group_of(zid)
                    if g:
                        g["dir"] = d
                    else:
                        self.layout[zid]["dir"] = d
                self.layout_ver += 1
            else:
                self.direction = d
            self.instances = {}
        if sel:
            self.s["layout"], self.s["layout_groups"] = self.layout, self.layout_groups
            self._render_groups()
        else:
            self.s["direction"] = d
        self._paint_flow()
        self.wake.set()

    def _clear_dir_override(self):
        with self.lock:
            for zid in self.layout_multi:
                g = self._group_of(zid)
                if g:
                    g.pop("dir", None)
                if zid in self.layout:
                    self.layout[zid].pop("dir", None)
            self.layout_ver += 1
            self.instances = {}
        self.s["layout"], self.s["layout_groups"] = self.layout, self.layout_groups
        self._render_groups()
        self._paint_flow()
        self.wake.set()

    def _paint_flow(self):
        for f, b in self.flow_btns.items():
            set_button_bg(b, ACC if f == self.flow else CARD2)
        sel = [z for z in self.layout_multi if z in self.layout]
        dirs = {self._effective_dir(z) for z in sel} if sel else {self.direction}
        cur = next(iter(dirs)) if len(dirs) == 1 else None
        for d, b in self.dir_btns.items():
            set_button_bg(b, ACC if d == cur else CARD2)
        if hasattr(self, "dir_title"):
            if sel:
                txt = f"Başlangıç ve yön  —  seçili {len(sel)} cihaz" + ("" if cur else "  (farklı yönler)")
                if self.flow == "Birleşik":
                    txt += "\nBirleşik akışta bütün cihazlar tek şerittir; cihaz yönleri 'Ayrı ayrı'da geçerli."
            else:
                txt = "Başlangıç ve yön  —  bütün cihazlar"
            self.dir_title.configure(text=txt, fg=ACC_H if sel else MUTED)
            overridden = any((self.layout.get(z) or {}).get("dir") or (self._group_of(z) or {}).get("dir")
                             for z in sel)
            if overridden:
                self.dir_reset_btn.pack(anchor="w", pady=(0, 10), before=self.flow_info_lbl)
            else:
                self.dir_reset_btn.pack_forget()

    # ---- kısayol tuşları ----
    def _render_hotkeys(self):
        box = getattr(self, "hotkey_box", None)
        if box is None or not box.winfo_exists():
            return
        for w in box.winfo_children():
            w.destroy()
        names = dict(HOTKEY_ACTIONS)
        if not self.hotkeys:
            tk.Label(box, text="Henüz kısayol yok.", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
        for i, h in enumerate(self.hotkeys):
            row = tk.Frame(box, bg=CARD2, padx=12, pady=8)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=hotkey_label(h["keys"]), bg=CARD2, fg=TXT, font=FONT_B, anchor="w").pack(side="left")
            tk.Label(row, text="  →  " + names.get(h.get("action"), "?"), bg=CARD2, fg=MUTED, font=FONT,
                     anchor="w").pack(side="left")
            flat_button(row, "Sil", lambda i=i: self._remove_hotkey(i), bg=DANGER, size="small").pack(side="right")
            flat_button(row, "✎  Düzenle", lambda i=i: self._hotkey_dialog(i), bg=LINE,
                        size="small").pack(side="right", padx=(0, 8))

    def _store_hotkeys(self):
        self.s["hotkeys"] = [dict(h) for h in self.hotkeys]
        INPUT.set_hotkeys(self.hotkeys)
        self.wake.set()
        self._render_hotkeys()

    def _add_hotkey(self, keys, action, index=None):
        """Kısayol ekler; index verilirse o satırı değiştirir (Düzenle, 12.11)."""
        keys = sorted(set(keys))
        if not keys or action not in dict(HOTKEY_ACTIONS):
            return False
        new = {"keys": keys, "action": action}
        old = self.hotkeys[index] if index is not None and 0 <= index < len(self.hotkeys) else None
        self.hotkeys = [h for h in self.hotkeys if h is old or sorted(h["keys"]) != keys]   # aynı tuşlar: yenisi geçerli
        if old is not None:
            self.hotkeys[self.hotkeys.index(old)] = new
        else:
            self.hotkeys.append(new)
        self._store_hotkeys()
        return True

    def _remove_hotkey(self, i):
        if 0 <= i < len(self.hotkeys):
            del self.hotkeys[i]
            self._store_hotkeys()

    def _hotkey_dialog(self, index=None):
        """Kısayol ekle: eylemi seç, tuşlara (aynı anda) basıp bırak, kaydet. Tuşlar genel kancadan okunur:
        klavye tuşları ve fare düğmeleri (sağ, orta, yan düğmeler; sol tık pencere için kullanıldığından olmaz)."""
        INPUT.start()
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        edit = self.hotkeys[index] if index is not None and 0 <= index < len(self.hotkeys) else None
        win.title("Kısayolu düzenle" if edit else "Kısayol ekle")
        win.transient(self.root)
        st = {"action": edit["action"] if edit else "mode", "keys": []}
        INPUT.diag.clear()
        INPUT.diag_on = True
        tk.Label(win, text="Ne yapsın?", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
        af = tk.Frame(win, bg=CARD)
        af.pack(fill="x", pady=(6, 14))
        abtn = {}

        def paint():
            for k, b in abtn.items():
                set_button_bg(b, ACC if st["action"] == k else CARD2)

        def pick(k):
            st["action"] = k
            paint()

        for k, text in HOTKEY_ACTIONS:
            abtn[k] = flat_button(af, text, lambda k=k: pick(k), bg=CARD2)
            abtn[k].pack(side="left", padx=(0, 8))
        tk.Label(win, text="Tuşlara aynı anda bas ve bırak (klavye ya da fare düğmesi):", bg=CARD, fg=MUTED,
                 font=FONT, anchor="w").pack(fill="x")
        keys_lbl = tk.Label(win, text="Bekleniyor…", bg=CARD2, fg=TXT, font=("Segoe UI Semibold", 13), padx=14,
                            pady=12, anchor="w", width=28)
        keys_lbl.pack(fill="x", pady=(6, 0))
        if INPUT.error:
            tk.Label(win, text=INPUT.error, bg=CARD, fg=PINK, font=FONT, anchor="w").pack(fill="x", pady=(6, 0))
        tip = tk.Label(win, text="Fareni yan / ek tuşları burada görünmüyorsa: farenin DPI tuşu gibi bazı tuşları "
                                 "Windows'a hiç ulaşmaz, fare kendi içinde işler. Farenin yazılımında (ör. SteelSeries "
                                 "GG > fare > Düğmeler) o tuşa kullanmadığın bir klavye tuşu ya da birleşimi ata (ör. "
                                 "F13 ya da Ctrl + Alt + F12), sonra burada o tuşa bas.", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left",
                       wraplength=420)
        tip.pack(fill="x", pady=(8, 0))
        # tanı (12.11): Windows'tan hangi olayın geldiğini gösterir (kanca, Raw Input, cihazın HID raporu)
        tk.Label(win, text="Gelen olaylar (tuşa basınca hiçbir şey çıkmıyorsa o tuş Windows'a ulaşmıyor):", bg=CARD,
                 fg=MUTED, font=FONT, anchor="w").pack(fill="x", pady=(10, 0))
        diag_lbl = tk.Label(win, text="", bg=CARD2, fg=MUTED, font=("Consolas", 9), anchor="nw", justify="left",
                            padx=8, pady=6, height=6, width=60)
        diag_lbl.pack(fill="x", pady=(4, 0))
        bf = tk.Frame(win, bg=CARD)
        bf.pack(fill="x", pady=(16, 0))

        def again():
            st["keys"] = []
            INPUT.start_capture()
            keys_lbl.configure(text="Bekleniyor…")

        def close():
            INPUT.stop_capture()
            INPUT.diag_on = False
            win.destroy()

        def save_diag():
            path = self._save_key_diag()
            diag_lbl.configure(text=f"Kaydedildi: {path}")

        def save():
            if not st["keys"] and edit:
                st["keys"] = list(edit["keys"])           # yalnızca eylem değişti
            if st["keys"] and self._add_hotkey(st["keys"], st["action"], index if edit else None):
                close()
            else:
                keys_lbl.configure(text="Önce tuşlara bas.")

        def poll():
            if not win.winfo_exists():
                return
            cap = INPUT.capture
            if cap is not None and cap:
                st["keys"] = sorted(cap)
                keys_lbl.configure(text=hotkey_label(st["keys"]) + ("" if INPUT.capture_done else "  …"))
            lines = [f"{src:5} {text}" for _, src, text in list(INPUT.diag)[-6:]]
            if lines and not diag_lbl.cget("text").startswith("Kaydedildi"):
                diag_lbl.configure(text="\n".join(lines))
            win.after(80, poll)

        flat_button(bf, "Kaydet", save, bg=SUCCESS).pack(side="right")
        flat_button(bf, "Vazgeç", close, bg=DANGER).pack(side="right", padx=8)
        flat_button(bf, "⟲  Yeniden kaydet", again, bg=CARD2).pack(side="left")
        flat_button(bf, "Tanı kaydı", save_diag, bg=CARD2).pack(side="left", padx=8)
        win.protocol("WM_DELETE_WINDOW", close)
        paint()
        again()
        if edit:
            keys_lbl.configure(text=hotkey_label(edit["keys"]) + "   (değiştirmek için yeni tuşlara bas)")
        poll()
        modal(win)
        self._hotkey_win = {"win": win, "save": save, "pick": pick, "close": close, "state": st}
        return win

    def _save_key_diag(self):
        """Kısayol penceresinde görülen olayları ve giriş cihazlarını loglar/tus_tani_*.txt'ye yazar (12.11)."""
        import os
        import time as _t
        from .ham_girdi import RAW
        os.makedirs(LOG_DIR, exist_ok=True)
        path = os.path.join(LOG_DIR, _t.strftime("tus_tani_%Y-%m-%d_%H-%M-%S.txt"))
        lines = [f"pynput: {'açık' if INPUT.started else 'kapalı'} {INPUT.error or ''}",
                 f"Raw Input: {'açık' if RAW.started else 'kapalı'} {RAW.error or ''}", "Cihazlar:"]
        lines += [f"  {t} {v:04X}:{p:04X} sayfa {pg:04X} kullanım {us:04X}" for t, v, p, pg, us in RAW.devices]
        lines += ["Olaylar:"] + [f"  {_t.strftime('%H:%M:%S', _t.localtime(ts))} {src} {text}"
                                 for ts, src, text in INPUT.diag]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return path

    def _set_reaction(self, key, option):
        with self.lock:
            if key == "kb":
                self.react_kb = option
            else:
                self.react_ms = option
        self.s["react_kb" if key == "kb" else "react_ms"] = option
        self._paint_reactions()

    def _set_color_switch(self, key):
        with self.lock:
            self.color_switch = key
        self.s["color_switch"] = key
        self._paint_reactions()

    def _paint_reactions(self):
        for k, b in getattr(self, "color_switch_btns", {}).items():
            set_button_bg(b, ACC if k == self.color_switch else CARD2)
        current = {"kb": self.react_kb, "ms": self.react_ms}
        for key, btns in self.react_btns.items():
            for o, b in btns.items():
                set_button_bg(b, ACC if o == current[key] else CARD2)

    def _toggle_power(self):
        with self.lock:
            self.power = not self.power
            on = self.power
        set_button_bg(self.power_btn, ACC if on else CARD2)
        narrow = bool(self.s.get("sidebar_collapsed"))
        self.power_btn.configure(text="⏻" if narrow else ("⏻  Işıklar açık" if on else "⏻  Işıklar kapalı"),
                                 bg=self.power_btn.base_bg)
        self.wake.set()

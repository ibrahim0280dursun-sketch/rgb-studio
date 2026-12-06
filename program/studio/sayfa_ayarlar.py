"""App'in Ayarlar sayfası: renk paleti, hız/parlaklık/yoğunluk, klavye-fare tepkileri, kilit tuşları,
efekt akışı ve yönü, ışıkları aç/kapat.

Bağlı olduğu modüller: ayarlar, parcaciklar, sahne, tema, tepkiler, yerlesim
"""

try:
    import tkinter as tk
    from tkinter import ttk, colorchooser, messagebox, filedialog
except ImportError:  # sadece efekt testleri için
    tk = None

from .tepkiler import KB_REACTIONS, MOUSE_REACTIONS
from .ayarlar import to_hex
from .tema import ACC, ACC_H, CARD, CARD2, FONT, FONT_B, LINE, MUTED, PINK, TXT
from .parcaciklar import (auto_wrap, flat_button, FlowFrame, make_card, PaletteEditor, pick_color, purple_check,
    purple_scale, ScrollFrame)
from .yerlesim import DIRECTIONS
from .sahne import pct_from_speed, SLIDER_INFO, speed_from_pct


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
        ci.columnconfigure(1, weight=1)
        self.speed_var = tk.IntVar(value=pct_from_speed(self.params.speed))
        self.bright_var = tk.IntVar(value=int(round(self.brightness * 100)))
        self.intensity_var = tk.IntVar(value=int(round(self.intensity * 100)))
        self.speed_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        self.bright_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        self.intensity_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        for r, (key, name, var, lo, lbl2) in enumerate((("speed", "Hız", self.speed_var, 1, self.speed_lbl),
                                                        ("bright", "Parlaklık", self.bright_var, 0, self.bright_lbl),
                                                        ("intensity", "Yoğunluk", self.intensity_var, 1,
                                                         self.intensity_lbl))):
            tk.Label(ci, text=name, bg=CARD, fg=MUTED, font=FONT, width=10, anchor="w").grid(row=r, column=0, sticky="w", pady=8)
            sc = purple_scale(ci, var, lo, 100, 1, lambda k=key: self._on_sliders(src=k), length=200)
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
        for key, label, options in (("kb", "Klavyede tuşa basınca", KB_REACTIONS), ("ms", "Fareyle tıklayınca", MOUSE_REACTIONS)):
            tk.Label(ci, text=label, bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
            fr = FlowFrame(ci)
            fr.pack(fill="x", pady=(6, 12))
            self.react_btns[key] = {}
            for o in options:
                self.react_btns[key][o] = flat_button(fr, o, lambda k=key, o=o: self._set_reaction(k, o), bg=CARD2,
                                                      hover=LINE, fg=TXT, padx=12, pady=5)
        tk.Label(ci, text="Tepki renkleri ('Renk değiştir' sırayla bunlara geçer; tuş dalgası da bu renkte olur)",
                 bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left").pack(fill="x")
        self.react_items = [{"rgb": tuple(c), "on": True} for c in self.react_colors]
        self.react_editor = PaletteEditor(ci, self.root, self.react_items, on_change=self._react_changed, tick=False,
                                          add_text="＋  Renk", title="Tepki rengi")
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

        c, ci = make_card(inner, "Kilit tuşları (klavye)")
        c.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        tk.Label(ci, text="Açıkken o tuş seçtiğin renkte yanık kalsın:", bg=CARD, fg=MUTED, font=FONT,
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
        self.wake.set()

    def _pick_lock_color(self):
        res = pick_color(self.root, self.lock_color, "Kilit tuşu rengi")
        if res:
            with self.lock:
                self.lock_color = tuple(res)
            self.s["lock_color"] = list(res)
            self.lock_btn.configure(bg=to_hex(res), activebackground=to_hex(res))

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
                self.brightness = br / 100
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
            b.base_bg = ACC if f == self.flow else CARD2
            b.configure(bg=b.base_bg)
        sel = [z for z in self.layout_multi if z in self.layout]
        dirs = {self._effective_dir(z) for z in sel} if sel else {self.direction}
        cur = next(iter(dirs)) if len(dirs) == 1 else None
        for d, b in self.dir_btns.items():
            b.base_bg = ACC if d == cur else CARD2
            b.configure(bg=b.base_bg)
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

    def _set_reaction(self, key, option):
        with self.lock:
            if key == "kb":
                self.react_kb = option
            else:
                self.react_ms = option
        self.s["react_kb" if key == "kb" else "react_ms"] = option
        self._paint_reactions()

    def _paint_reactions(self):
        current = {"kb": self.react_kb, "ms": self.react_ms}
        for key, btns in self.react_btns.items():
            for o, b in btns.items():
                b.base_bg = ACC if o == current[key] else CARD2
                b.configure(bg=b.base_bg)

    def _toggle_power(self):
        with self.lock:
            self.power = not self.power
            on = self.power
        self.power_btn.base_bg = ACC if on else CARD2
        narrow = bool(self.s.get("sidebar_collapsed"))
        self.power_btn.configure(text="⏻" if narrow else ("⏻  Işıklar açık" if on else "⏻  Işıklar kapalı"),
                                 bg=self.power_btn.base_bg)
        self.wake.set()

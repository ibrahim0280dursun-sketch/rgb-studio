"""App'in Yerleşim sayfası: sürükleme, çoklu seçim, gruplar, LED yerleşimi penceresi (_led_editor),
kayıtlı şemalar, döndür/ters çevir/büyüt, merkez noktası.

Bağlı olduğu modüller: ayarlar, parcaciklar, sahne, tema, yerlesim
"""

import json
import math
import time

try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import save_settings, tr_key
from .tema import (DANGER, SUCCESS, _mixhex, ACC, ACC_H, CANVAS_BG, CARD, CARD2, FONT, FONT_B, FONT_S, GRID1, GRID2, GRID3,
                   LINE, MUTED, TXT)
from .parcaciklar import ask_text, auto_wrap, ButtonGrid, flat_button, tab_panel, FlowFrame, make_card, purple_check, ScrollFrame, set_button_bg
from .yerlesim import (box4, DIRECTIONS, fan_layout, FLOWS, led_positions, mouse_template, ring_template, SCENE_H,
    SCENE_W)
from .sahne import SceneView


class YerlesimSayfasi:
    # ================= Yerleşim sayfası =================
    def _build_layout_page(self, pg):
        # Önizleme sayfasıyla aynı düzen: solda sekmeli panel, sağda tuval
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(1, weight=1)
        c, ci = make_card(pg, "Cihazları gerçek yerlerine göre sürükle")
        c.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        self.layout_view = SceneView(self, ci, editable=True)

        panel, self.lay_tabbar, side, self.lay_tab_btns = tab_panel(
            pg, (("ayar", "Ayarlar"), ("grup", "Seçim"), ("sema", "Şemalar")), self._lay_tab)
        panel.grid(row=0, column=0, sticky="ns")      # sekmeler panelin başlık şeridinde
        self.lay_tabs = {}
        for key in ("ayar", "grup", "sema"):
            sfx = ScrollFrame(side, fill=True)        # son kart panelin altına kadar uzar (Önizleme gibi)
            sfx.grid(row=0, column=0, sticky="nsew")
            sfx.inner.columnconfigure(0, weight=1)
            self.lay_tabs[key] = sfx
        inner = self.lay_tabs["ayar"].inner

        fc, fi = make_card(inner, "Efekt akışı")
        fc.grid(row=0, column=0, sticky="nsew")
        inner.rowconfigure(0, weight=1)
        self.flow_btns = {}
        ff = ButtonGrid(fi)                        # her satırda iki eşit düğme
        ff.pack(fill="x", pady=(0, 10))
        for f in FLOWS:
            self.flow_btns[f] = ff.add(flat_button(ff, f, lambda f=f: self._set_flow(f), bg=CARD2))
        self.dir_title = tk.Label(fi, text="Başlangıç ve yön", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                                  justify="left")
        self.dir_title.pack(fill="x")
        auto_wrap(self.dir_title, fi)
        self.dir_btns = {}
        df = ButtonGrid(fi)
        df.pack(fill="x", pady=(6, 10))
        for d in DIRECTIONS:
            self.dir_btns[d] = df.add(flat_button(df, d, lambda d=d: self._set_direction(d), bg=CARD2))
        self.dir_reset_btn = flat_button(fi, "⟲  Seçililer genel yöne dönsün", self._clear_dir_override, bg=CARD2)
        info = tk.Label(fi, text="Ayrı ayrı: her cihaz efekti kendi içinde, seçtiğin yönde oynatır (tek sıra LED'lerde "
                                 "merkez = LED sayısının yarısı). Cihaz seçiliyken başlangıç ve yön sadece seçili "
                                 "cihazlara (ya da gruplarına) uygulanır.\nBirleşik: bütün cihazlar tek şerit gibidir; "
                                 "merkez, ızgaradaki MERKEZ noktasıdır (fareyle tutup istediğin yere sürükleyebilirsin; "
                                 "ışık merkeze en yakın LED'den başlar).", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.flow_info_lbl = info
        info.pack(fill="x")
        auto_wrap(info, fi)
        self._paint_flow()

        gi = self.lay_tabs["grup"].inner         # Seçim sekmesi: seçili cihazlar ve gruplar (Önizleme gibi)
        tc, ti = make_card(gi, "Seçili cihazlar")
        tc.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        self.layout_sel_lbl = tk.Label(ti, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.layout_sel_lbl.pack(fill="x")
        auto_wrap(self.layout_sel_lbl, ti)
        tf = ButtonGrid(ti)
        tf.pack(fill="x", pady=(8, 0))
        for text, act in (("↕  Döndür", "rotate"), ("⇄  Ters çevir", "reverse"), ("＋  Büyüt", "grow"),
                          ("－  Küçült", "shrink")):
            tf.add(flat_button(tf, text, lambda a=act: self._layout_tool(a), bg=CARD2))
        tf.add(flat_button(tf, "⟲  Varsayılan yerleşim", lambda: self._layout_tool("reset"), bg=CARD2), span=2)
        gf = ButtonGrid(ti)
        gf.pack(fill="x", pady=(8, 0))
        gf.add(flat_button(gf, "▣  Grupla", self._group_selected))
        gf.add(flat_button(gf, "Gruptan çıkar", self._ungroup_selected, bg=CARD2))
        gf.add(flat_button(gf, "⚙  LED yerleşimi", lambda: self._led_editor(self.layout_sel), bg=CARD2))
        gf.add(flat_button(gf, "Seçimi temizle", lambda: self._layout_select(set()), bg=CARD2))
        hint = tk.Label(ti, text="Ctrl basılıyken tıklayarak ya da kutunun köşesindeki seçim kutucuğuyla birden fazla "
                                 "cihaz seç. Seçilileri birlikte sürükleyebilir, döndürebilir, gruplayabilirsin. "
                                 "Kutudaki ⚙ simgesi LED'lerin yerini ayarlama penceresini açar. Sağ tuşu basılı tutup alan "
                                 "seçebilir, sağ tıklayarak seçililer için hızlı menüyü açabilirsin.",
                        bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        hint.pack(fill="x", pady=(10, 0))
        auto_wrap(hint, ti)

        gc, self.group_box = make_card(gi, "Gruplar")
        gc.grid(row=1, column=0, sticky="nsew")
        gi.rowconfigure(1, weight=1)

        pc, pi = make_card(self.lay_tabs["sema"].inner, "Kayıtlı şemalar")
        pc.grid(row=0, column=0, sticky="nsew")
        self.lay_tabs["sema"].inner.rowconfigure(0, weight=1)
        flat_button(pi, "＋  Şu anki yerleşimi kaydet", self._save_preset, bg=SUCCESS).pack(anchor="w", pady=(0, 10))
        self.preset_box = tk.Frame(pi, bg=CARD)
        self.preset_box.pack(fill="x")
        self.layout_presets = [dict(p) for p in (self.s.get("layout_presets") or [])]
        self._render_presets()
        self._render_groups()
        self._lay_tab(getattr(self, "lay_tab", "ayar"))
        self._layout_select(set(self.layout_multi))

    # ---- sağ panel sekmeleri ----
    def _lay_tab(self, key):
        self.lay_tab = key
        # sekmeler aynı hücrede üst üste durur; sadece öne alınır (gizle/göster yapılmaz: Windows'ta
        # içinde pencere taşıyan tuvallerin sık sık gizlenip gösterilmesi Tk'yi çökertebiliyor)
        self.lay_tabs[key].tkraise()
        counts = {"grup": len(self.layout_multi), "sema": len(getattr(self, "layout_presets", []))}
        for k, b in self.lay_tab_btns.items():
            base = {"ayar": "Ayarlar", "grup": "Seçim", "sema": "Şemalar"}[k]
            set_button_bg(b, ACC if k == key else CARD2)
            b.configure(text=f"{base} ({counts[k]})" if k in counts else base, 
                        fg="#ffffff" if k == key else TXT)
        self.lay_tabbar.schedule()

    # ---- gruplar ----
    def _save_groups(self):
        with self.lock:
            # boş kalan grupları at, olmayan cihazları temizle
            self.layout_groups = [g for g in self.layout_groups if g["members"]]
            self.layout_ver += 1
            self.instances = {}
        self.s["layout_groups"] = self.layout_groups
        self._mirror_groups("layout")
        self._render_groups()
        self._paint_flow()
        self.layout_view.invalidate()
        self.wake.set()

    # ---- ortak gruplar / şemalar (Ayarlar'da "ayır" kapalıyken Önizleme ile Yerleşim aynı listeyi kullanır) ----
    def _shared(self):
        return not getattr(self, "split_groups", False)

    def _mirror_groups(self, src):
        """Ortaksa bir sayfanın gruplarını öbürüne kopyalar (Yerleşim'e özel 'dir' alanı korunur)."""
        if not self._shared():
            return
        if src == "layout":
            self.preview_groups = [{"id": g["id"], "name": g["name"], "members": list(g["members"])}
                                   for g in self.layout_groups if len(g["members"]) > 1]
            self.s["preview_groups"] = self.preview_groups
            if hasattr(self, "preview_view"):
                self.preview_view.invalidate()
            self._pv_refresh()
        else:
            old = {g["id"]: g for g in self.layout_groups}
            with self.lock:
                self.layout_groups = [dict({k: v for k, v in old.get(g["id"], {}).items() if k == "dir"},
                                           id=g["id"], name=g["name"], members=list(g["members"]))
                                      for g in self.preview_groups]
                self.layout_ver += 1
                self.instances = {}
            self.s["layout_groups"] = self.layout_groups
            self._render_groups()
            if hasattr(self, "layout_view"):
                self.layout_view.invalidate()
            self.wake.set()

    def _mirror_presets(self, src):
        """Ortaksa iki şema listesini aynı yapar: aynı adlı şemanın Yerleşim ve Önizleme bilgileri birleşir."""
        if not self._shared():
            return
        a, b = (self.layout_presets, self.preview_presets) if src == "layout" else \
            (self.preview_presets, self.layout_presets)
        other = {p["name"]: p for p in b}
        merged = [dict(other.get(p["name"], {}), **p) for p in a]
        self.layout_presets = merged
        self.preview_presets = [dict(p) for p in merged]
        self.s["layout_presets"], self.s["preview_presets"] = self.layout_presets, self.preview_presets
        if hasattr(self, "preset_box"):
            self._render_presets()
        self._pv_refresh()

    def _merge_shared(self):
        """Ayrı tutulmuş listeleri birleştirir (açılışta ve 'ayır' kapatılınca). Yerleşim grupları esastır;
        Önizleme'deki, onlarla çakışmayan gruplar eklenir. Şemalar ada göre birleşir."""
        if getattr(self, "layout_presets", None) is None:      # açılışta sayfa henüz kurulmadı
            self.layout_presets = [dict(p) for p in (self.s.get("layout_presets") or [])]
        used = {m for g in self.layout_groups for m in g["members"]}
        ids = {g["id"] for g in self.layout_groups}
        for g in self.preview_groups:
            if g["id"] not in ids and not used & set(g["members"]) and len(g["members"]) > 1:
                self.layout_groups.append({"id": g["id"], "name": g["name"], "members": list(g["members"])})
                used |= set(g["members"])
        self.preview_groups = [{"id": g["id"], "name": g["name"], "members": list(g["members"])}
                               for g in self.layout_groups if len(g["members"]) > 1]
        names = {}
        for p in list(self.preview_presets) + list(self.layout_presets):
            names[p["name"]] = dict(names.get(p["name"], {}), **p)
        self.layout_presets = list(names.values())
        self.preview_presets = [dict(p) for p in self.layout_presets]
        self.s.update({"layout_groups": self.layout_groups, "preview_groups": self.preview_groups,
                       "layout_presets": self.layout_presets, "preview_presets": self.preview_presets})

    def _set_split_groups(self, on):
        self.split_groups = bool(on)
        self.s["split_groups"] = self.split_groups
        if not self.split_groups:
            with self.lock:
                self._merge_shared()
                self.layout_ver += 1
                self.instances = {}
            self._render_groups()
            if hasattr(self, "preset_box"):
                self._render_presets()
            self._pv_refresh()
            for v in ("preview_view", "layout_view"):
                if hasattr(self, v):
                    getattr(self, v).invalidate()
            self.wake.set()

    def _group_selected(self):
        ids = sorted(z for z in self.layout_multi if z in self.layout)
        if len(ids) < 2:
            messagebox.showinfo("RGB Studio", "Gruplamak için en az iki cihaz seç (Ctrl + tıklama ya da kutudaki "
                                              "seçim kutucuğu).")
            return
        used = {g["name"] for g in self.layout_groups}
        k = 1
        while f"Grup {k}" in used:
            k += 1
        # ad sormadan hemen oluştur (adı Gruplar sekmesinden değiştirilebilir)
        self.root.after(1, lambda: self._make_group(f"Grup {k}", ids))

    def _make_group(self, name, ids):
        dirs = {self._effective_dir(z) for z in ids}
        with self.lock:
            for g in self.layout_groups:                       # bir cihaz tek bir grupta olur
                g["members"] = [m for m in g["members"] if m not in ids]
            g = {"id": f"g{int(time.time() * 1000):x}", "name": name, "members": list(ids)}
            if len(dirs) == 1 and next(iter(dirs)) != self.direction:
                g["dir"] = next(iter(dirs))
            self.layout_groups.append(g)
        self._save_groups()
        self._lay_tab(self.lay_tab)
        return g

    def _ungroup_selected(self):
        with self.lock:
            for g in self.layout_groups:
                g["members"] = [m for m in g["members"] if m not in self.layout_multi]
        self._save_groups()
        self._lay_tab(self.lay_tab)

    def _delete_group(self, gid):
        with self.lock:
            self.layout_groups = [g for g in self.layout_groups if g["id"] != gid]
        self._save_groups()
        self._lay_tab(self.lay_tab)

    def _rename_group(self, gid):
        g = next((g for g in self.layout_groups if g["id"] == gid), None)
        if not g:
            return
        name = ask_text(self.root, "Grubun adı", "Yeni ad:", g["name"])
        if name:
            g["name"] = name
            self._save_groups()

    def _select_group(self, gid):
        g = next((g for g in self.layout_groups if g["id"] == gid), None)
        if g:
            self._layout_select(set(g["members"]))
            self._lay_tab("ayar")

    def _render_groups(self):
        box = getattr(self, "group_box", None)
        if box is None:
            return
        for w in box.winfo_children():
            w.destroy()
        if not self.layout_groups:
            lbl = tk.Label(box, text="Henüz grup yok. Yerleşimde birden fazla cihaz seçip 'Grupla'ya bas. Gruptaki "
                                     "cihazlarda efekt tek şerit gibi, grubun başlangıç ve yönüyle akar.",
                           bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
            lbl.pack(fill="x")
            auto_wrap(lbl, box)
            return
        for g in sorted(self.layout_groups, key=lambda g: tr_key(g["name"])):
            row = tk.Frame(box, bg=CARD2, padx=12, pady=10)
            row.pack(fill="x", pady=4)
            tk.Label(row, text="▣  " + g["name"], bg=CARD2, fg=TXT, font=FONT_B, anchor="w").pack(fill="x")
            members = sorted((self._zone_title(m) for m in g["members"]), key=tr_key)
            d = g.get("dir") if g.get("dir") in DIRECTIONS else f"genel ({self.direction.lower()})"
            info = tk.Label(row, text="\n".join("•  " + m for m in members) + f"\nYön: {d}", bg=CARD2, fg=MUTED,
                            font=FONT, anchor="w", justify="left")
            info.pack(fill="x", pady=(4, 6))
            auto_wrap(info, row)
            bf = FlowFrame(row, bg=CARD2)
            bf.pack(fill="x")
            flat_button(bf, "Seç", lambda i=g["id"]: self._select_group(i), size="small")
            flat_button(bf, "Ad değiştir", lambda i=g["id"]: self._rename_group(i), bg=LINE,
                        size="small")
            flat_button(bf, "Dağıt", lambda i=g["id"]: self._delete_group(i), bg=LINE,
                        size="small")

    # ---- LED yerleşimi (cihazın LED'lerini elle konumlandırma) ----
    def _set_custom_pos(self, zid, frac):
        with self.lock:
            b = self.layout.get(zid)
            if b is None:
                return
            if frac:
                b["custom_pos"] = [[round(fx, 4), round(fy, 4)] for fx, fy in frac]
            else:
                b.pop("custom_pos", None)
            self.layout_ver += 1
        self.s["layout"] = self.layout
        self.layout_view.invalidate()
        self.wake.set()

    def _led_editor(self, zid):
        if not zid or zid not in self.layout:
            messagebox.showinfo("RGB Studio", "Önce yerleşimde bir cihaz seç.")
            return
        tg = next((t for t in self.scene_ui if t["id"] == zid), None)
        if tg is None:
            return
        n = len(tg["pos"])
        fan_circles = list(tg.get("circles") or [])
        z = next((z for z in self.zone_info if z["zid"] == zid), {})
        names = {i: k for k, i in (z.get("keys") or {}).items()}
        box = self.layout[zid]
        orig = json.loads(json.dumps(box.get("custom_pos"))) if box.get("custom_pos") else None
        bx, by, bw, bh = box4(box)
        frac = [((px - bx) / bw if bw else 0.5, (py - by) / bh if bh else 0.5) for px, py in tg["pos"]]
        frac = [[max(0.0, min(1.0, fx)), max(0.0, min(1.0, fy))] for fx, fy in frac]

        win = tk.Toplevel(self.root, bg=CARD, padx=20, pady=16)
        win.title("LED yerleşimi")
        win.transient(self.root)
        tk.Label(win, text="LED yerleşimi  ·  " + self._zone_title(zid), bg=CARD, fg=TXT,
                 font=("Segoe UI Semibold", 14), anchor="w").pack(fill="x")
        note = tk.Label(win, text="Noktaları cihazdaki gerçek yerlerine sürükle. Bir LED'e tıklayınca cihazda o LED "
                                  "beyaz yanar (hangisi olduğunu görürsün), diğerleri söner.", bg=CARD, fg=MUTED,
                        font=FONT, anchor="w", justify="left", wraplength=640)
        note.pack(fill="x", pady=(4, 10))
        body = tk.Frame(win, bg=CARD)
        body.pack(fill="both", expand=True)
        S = 420
        k_ = S / max(bw, bh)
        # grafik kâğıdı: 16 px'lik KARE hücreler, her iki yönde çift sayıda; alan hücrelere tam bölünür ve
        # merkez çizgisi bir ızgara çizgisine denk gelir (12.8: kenarlarda yarım hücre kalıyordu)
        CELL = 16
        gx = 2 * max(5, int(round(max(160, bw * k_) / (2 * CELL))))
        gy = 2 * max(5, int(round(max(160, bh * k_) / (2 * CELL))))
        cw, ch = gx * CELL, gy * CELL
        cv = tk.Canvas(body, width=cw + 40, height=ch + 40, bg=CANVAS_BG, highlightthickness=0)
        cv.grid(row=0, column=0, sticky="n")
        side = tk.Frame(body, bg=CARD)
        side.grid(row=0, column=1, sticky="ns", padx=(16, 0))
        lb = tk.Listbox(side, width=26, height=14, bg=CARD2, fg=TXT, font=FONT, bd=0, highlightthickness=0,
                        selectbackground=ACC, selectforeground="#ffffff", activestyle="none", exportselection=False)
        lb.pack(fill="y", expand=True)
        for i in range(n):
            lb.insert("end", f"{i + 1:>2}  ·  {names.get(i, 'LED ' + str(i + 1))}")
        st = {"sel": None, "drag": None}
        X0, Y0 = 20, 20
        # her 4 karede belirgin çizgi (merkezden sayılır); LED'ler çizgilerin kesiştiği yere yapışır
        snap_var = tk.BooleanVar(value=self.s.get("led_snap", True))
        purple_check(side, snap_var, lambda: self.s.__setitem__("led_snap", bool(snap_var.get())),
                     "Çizgilere yapıştır (Shift: serbest)").pack(anchor="w", pady=(8, 0))

        def to_canvas(fx, fy):
            return X0 + fx * cw, Y0 + fy * ch

        def draw():
            cv.delete("all")
            cv.create_rectangle(X0, Y0, X0 + cw, Y0 + ch, outline="", fill=_mixhex(CANVAS_BG, CARD, 0.5))
            for k in range(1, gx):
                x = X0 + k * cw / gx
                cv.create_line(x, Y0, x, Y0 + ch, fill=GRID2 if (k - gx // 2) % 4 == 0 else GRID1)
            for k in range(1, gy):
                y = Y0 + k * ch / gy
                cv.create_line(X0, y, X0 + cw, y, fill=GRID2 if (k - gy // 2) % 4 == 0 else GRID1)
            cv.create_rectangle(X0, Y0, X0 + cw, Y0 + ch, outline=LINE, width=2)
            for fcx, fcy, fR in fan_circles:            # fan çerçeveleri (yol gösterici)
                ax, ay = to_canvas((fcx - bx) / bw, (fcy - by) / bh)
                rx, ry = fR * 1.12 / bw * cw, fR * 1.12 / bh * ch
                cv.create_oval(ax - rx, ay - ry, ax + rx, ay + ry, outline=LINE, width=2)
                rx2, ry2 = fR * 0.5 / bw * cw, fR * 0.5 / bh * ch
                cv.create_oval(ax - rx2, ay - ry2, ax + rx2, ay + ry2, outline=LINE, dash=(3, 3))
            mx, my = X0 + cw / 2, Y0 + ch / 2          # kutunun ortası: "merkezden dışa" buradan başlar
            cv.create_line(mx, Y0, mx, Y0 + ch, fill=GRID3, dash=(4, 4))
            cv.create_line(X0, my, X0 + cw, my, fill=GRID3, dash=(4, 4))
            cv.create_oval(mx - 5, my - 5, mx + 5, my + 5, outline=ACC_H, width=2)
            r = max(9, min(16, 0.4 * min(cw, ch) / max(2, math.sqrt(n))))
            for i, (fx, fy) in enumerate(frac):
                x, y = to_canvas(fx, fy)
                on = i == st["sel"]
                cv.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff" if on else ACC, outline=ACC_H, width=2,
                               tags=("led", f"l{i}"))
                cv.create_text(x, y, text=str(i + 1), fill="#000000" if on else "#ffffff", font=FONT_S,
                               tags=("led", f"l{i}"))

        def select(i):
            st["sel"] = i
            with self.lock:
                self.led_probe = (zid, i) if i is not None else None
            self.wake.set()
            lb.selection_clear(0, "end")
            if i is not None:
                lb.selection_set(i)
                lb.see(i)
            draw()

        def nearest(ex, ey):
            best, bd = None, 1e9
            for i, (fx, fy) in enumerate(frac):
                x, y = to_canvas(fx, fy)
                d = math.hypot(ex - x, ey - y)
                if d < bd:
                    best, bd = i, d
            return best if bd <= 22 else None

        def press(e):
            i = nearest(e.x, e.y)
            if i is not None:
                select(i)
                st["drag"] = i

        def motion(e):
            i = st["drag"]
            if i is None:
                return
            fx, fy = max(0.0, min(1.0, (e.x - X0) / cw)), max(0.0, min(1.0, (e.y - Y0) / ch))
            if snap_var.get() and not (getattr(e, "state", 0) & 0x0001):     # Shift basılı değilse yapıştır
                fx, fy = round(fx * gx) / gx, round(fy * gy) / gy
            frac[i] = [fx, fy]
            draw()

        def release(e):
            if st["drag"] is not None:
                st["drag"] = None
                self._set_custom_pos(zid, frac)          # canlı uygula

        cv.bind("<Button-1>", press)
        cv.bind("<B1-Motion>", motion)
        cv.bind("<ButtonRelease-1>", release)
        lb.bind("<<ListboxSelect>>", lambda e: select(lb.curselection()[0]) if lb.curselection() else None)

        def template(kind):
            if kind == "line":
                self._set_custom_pos(zid, None)
                plain = dict(box, custom_pos=None)
                fcfg = (self.zone_cfg.get(zid) or {}).get("fan") or {}
                if fan_circles and fcfg.get("on"):      # fan: ayardaki halka düzenine dön
                    pos = fan_layout(n, plain, fcfg)[0]
                else:
                    pos = led_positions(n, z.get("mat"), plain)
                new = [((px - bx) / bw, (py - by) / bh) for px, py in pos]
            elif kind == "mouse":
                new = mouse_template(n)
            else:
                new = ring_template(n)
            frac[:] = [[fx, fy] for fx, fy in new]
            if kind != "line":
                self._set_custom_pos(zid, frac)
            draw()

        tf = FlowFrame(win)
        tf.pack(fill="x", pady=(12, 0))
        tk.Label(tf, text="Şablon:", bg=CARD, fg=MUTED, font=FONT)
        flat_button(tf, "Fan ayarına göre (varsayılan)" if fan_circles else "Tek sıra (varsayılan)",
                    lambda: template("line"), bg=CARD2)
        flat_button(tf, "Fare: üst · sağ · alt · sol", lambda: template("mouse"), bg=CARD2)
        flat_button(tf, "Halka", lambda: template("ring"), bg=CARD2)

        def close(save):
            nonlocal orig
            with self.lock:
                self.led_probe = None
            if save is None:                       # Uygula: kaydet, pencere açık kalsın
                orig = json.loads(json.dumps(self.layout[zid].get("custom_pos"))) \
                    if self.layout[zid].get("custom_pos") else None
                save_settings(self.s)
                return
            if not save:
                self._set_custom_pos(zid, orig)
            else:
                save_settings(self.s)
            self.wake.set()
            win.destroy()

        bf = tk.Frame(win, bg=CARD)
        bf.pack(fill="x", pady=(14, 0))
        flat_button(bf, "Kaydet", lambda: close(True), bg=SUCCESS).pack(side="right")
        flat_button(bf, "Uygula", lambda: close(None), bg=SUCCESS).pack(side="right", padx=8)
        flat_button(bf, "Vazgeç", lambda: close(False), bg=DANGER).pack(side="right")
        win.protocol("WM_DELETE_WINDOW", lambda: close(False))
        draw()
        win.grab_set()
        self._led_win = {"win": win, "frac": frac, "select": select, "template": template, "close": close,
                         "press": press, "motion": motion, "release": release, "to_canvas": to_canvas}
        return win

    # ---- kayıtlı şemalar ----
    def _render_presets(self):
        for w in self.preset_box.winfo_children():
            w.destroy()
        items = sorted(self.layout_presets, key=lambda p: (not p.get("fav"), tr_key(p["name"])))
        if not items:
            tk.Label(self.preset_box, text="Henüz kayıtlı şema yok.", bg=CARD, fg=MUTED, font=FONT,
                     anchor="w").pack(fill="x")
        for p in items:
            name = p["name"]
            row = tk.Frame(self.preset_box, bg=CARD2, padx=10, pady=8)
            row.pack(fill="x", pady=3)
            row.columnconfigure(1, weight=1)
            star = tk.Label(row, text="★" if p.get("fav") else "☆", bg=CARD2, fg=ACC_H if p.get("fav") else MUTED,
                            font=FONT_B, cursor="hand2")
            star.grid(row=0, column=0, padx=(0, 8))
            star.bind("<Button-1>", lambda e, n=name: self._fav_preset(n))
            tk.Label(row, text=name, bg=CARD2, fg=TXT, font=FONT_B, anchor="w").grid(row=0, column=1, sticky="w")
            bf = FlowFrame(row, bg=CARD2)
            bf.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
            flat_button(bf, "Yükle", lambda n=name: self._load_preset(n), bg=ACC, size="small")
            flat_button(bf, "Ad değiştir", lambda n=name: self._rename_preset(n), bg=LINE, size="small")
            flat_button(bf, "Sil", lambda n=name: self._delete_preset(n), bg=DANGER, size="small")

    def _save_presets(self):
        self.s["layout_presets"] = self.layout_presets
        self._mirror_presets("layout")
        self._render_presets()
        if hasattr(self, "lay_tab_btns"):
            self._lay_tab(self.lay_tab)

    def _save_preset(self):
        name = ask_text(self.root, "Şemayı kaydet", "Şu anki yerleşim, akış ve yön bu adla kaydedilecek:",
                        f"Şema {len(self.layout_presets) + 1}")
        if name:
            self._store_preset(name)

    def _store_preset(self, name):
        with self.lock:
            data = {"name": name, "layout": json.loads(json.dumps(self.layout)), "flow": self.flow,
                    "direction": self.direction, "center": list(self.layout_center),
                    "groups": json.loads(json.dumps(self.layout_groups))}
        if self._shared():                 # ortak şema: Önizleme'nin modları da kaydedilir
            data.update({"mode": self.mode_key, "zone_modes": dict(self.zone_modes)})
        old = next((p for p in self.layout_presets if p["name"] == name), None)
        if old:
            old.update(data)
        else:
            data["fav"] = False
            self.layout_presets.append(data)
        self._save_presets()

    def _load_preset(self, name):
        p = next((p for p in self.layout_presets if p["name"] == name), None)
        if not p:
            return
        with self.lock:
            if "layout" in p:                  # yalnızca Önizleme'de kaydedilmiş ortak şemada yerleşim yok
                self.layout = json.loads(json.dumps(p.get("layout") or {}))
            if p.get("flow") in FLOWS:
                self.flow = p["flow"]
            if p.get("direction") in DIRECTIONS:
                self.direction = p["direction"]
            if p.get("center"):
                self.layout_center = (float(p["center"][0]), float(p["center"][1]))
            if "groups" in p:
                self.layout_groups = json.loads(json.dumps(p.get("groups") or []))
            self.layout_ver += 1
            self.instances = {}
        self.s.update({"layout": self.layout, "flow": self.flow, "direction": self.direction,
                       "layout_center": list(self.layout_center), "layout_groups": self.layout_groups})
        self._render_groups()
        self._paint_flow()
        self.layout_view.invalidate()
        if self._shared() and not getattr(self, "_loading_shared", False) and "zone_modes" in p:
            self._loading_shared = True
            try:
                self._pv_apply_preset(name)          # ortak şema: modlar da yüklenir
            finally:
                self._loading_shared = False
        self._set_status(f"'{name}' şeması yüklendi", "ok")
        self.wake.set()

    def _rename_preset(self, name):
        new = ask_text(self.root, "Şemanın adı", "Yeni ad:", name)
        if new and new != name:
            if any(p["name"] == new for p in self.layout_presets):
                messagebox.showerror("RGB Studio", "Bu adla bir şema zaten var.")
                return
            for p in self.layout_presets:
                if p["name"] == name:
                    p["name"] = new
            self._save_presets()

    def _delete_preset(self, name):
        if messagebox.askyesno("RGB Studio", f"'{name}' şeması silinsin mi?"):
            self.layout_presets = [p for p in self.layout_presets if p["name"] != name]
            if self._shared():
                self.preview_presets = [p for p in self.preview_presets if p["name"] != name]
            self._save_presets()

    def _fav_preset(self, name):
        for p in self.layout_presets:
            if p["name"] == name:
                p["fav"] = not p.get("fav")
        self._save_presets()

    def _zone_title(self, zid):
        z = next((z for z in self.zone_info if z["zid"] == zid), None)
        return f"{z['title']}  ›  {z['zone']}" if z else zid

    def _layout_selected(self, zid):
        self._layout_select({zid} if zid else set())

    def _layout_select(self, ids):
        """Yerleşimde seçili cihazlar (Ctrl ya da seçim kutucuğu ile birden fazla)."""
        self.layout_multi = set(ids)
        self.layout_sel = next(iter(sorted(self.layout_multi)), None) if len(self.layout_multi) == 1 else \
            (self.layout_sel if self.layout_sel in self.layout_multi else next(iter(sorted(self.layout_multi)), None))
        n = len(self.layout_multi)
        if n == 0:
            txt, col = "Düzenlemek için bir cihaza tıkla.", MUTED
        elif n == 1:
            txt, col = "Seçili: " + self._zone_title(self.layout_sel), ACC_H
        else:
            names = sorted((self._zone_title(z) for z in self.layout_multi), key=tr_key)
            txt, col = f"{n} cihaz seçili:\n" + "\n".join("•  " + x for x in names), ACC_H
        if hasattr(self, "layout_sel_lbl"):
            self.layout_sel_lbl.configure(text=txt, fg=col)
            self._paint_flow()
        if hasattr(self, "layout_view"):
            self.layout_view.invalidate()
        if hasattr(self, "lay_tab_btns") and hasattr(self, "lay_tabs"):
            self._lay_tab(getattr(self, "lay_tab", "ayar"))      # sekme adındaki seçili sayısı

    def _layout_toggle(self, zid):
        sel = set(self.layout_multi)
        sel.symmetric_difference_update({zid})
        self._layout_select(sel)

    def _move_box(self, zid, dx, dy):
        self._move_boxes([zid], dx, dy)

    def _move_boxes(self, ids, dx, dy):
        with self.lock:
            boxes = [self.layout[z] for z in ids if z in self.layout]
            if boxes:            # hep birlikte taşınır; alan dışına taşan olmasın diye ortak sınır
                dx = max(dx, max(-b["x"] for b in boxes))
                dx = min(dx, min(SCENE_W - b["w"] - b["x"] for b in boxes))
                dy = max(dy, max(-b["y"] for b in boxes))
                dy = min(dy, min(SCENE_H - b["h"] - b["y"] for b in boxes))
                for b in boxes:
                    b["x"] += dx
                    b["y"] += dy
                self.layout_ver += 1
        self.s["layout"] = self.layout
        self.layout_view.invalidate()
        self.wake.set()

    def _layout_menu_items(self):
        """Yerleşim tuvalinde sağ tuş menüsü: Ayarlar ve Seçim sekmelerindeki işler seçililere hızlıca."""
        sel = sorted(z for z in self.layout_multi if z in self.layout)
        dirs = {self._effective_dir(z) for z in sel} if sel else {self.direction}
        cur = next(iter(dirs)) if len(dirs) == 1 else None
        n = len(sel)
        has = (lambda f: f) if sel else (lambda f: None)
        return [
            (f"{n} cihaz seçili" if sel else "Cihaz seçili değil (genel ayar)", None),
            None,
            ("Başlangıç ve yön", [(("✓  " if d == cur else "      ") + d, lambda d=d: self._set_direction(d))
                                  for d in DIRECTIONS]),
            ("⟲  Genel yöne dönsün", has(self._clear_dir_override)),
            ("Efekt akışı", [(("✓  " if f == self.flow else "      ") + f, lambda f=f: self._set_flow(f))
                             for f in FLOWS]),
            None,
            ("↕  Döndür", has(lambda: self._layout_tool("rotate"))),
            ("⇄  Ters çevir", has(lambda: self._layout_tool("reverse"))),
            ("＋  Büyüt", has(lambda: self._layout_tool("grow"))),
            ("－  Küçült", has(lambda: self._layout_tool("shrink"))),
            None,
            ("▣  Grupla", self._group_selected if n >= 2 else None),
            ("Gruptan çıkar", has(self._ungroup_selected)),
            ("⚙  LED yerleşimi", (lambda: self._led_editor(sel[0])) if n == 1 else None),
            ("Seçimi temizle", has(lambda: self._layout_select(set()))),
        ]

    def _layout_tool(self, action):
        with self.lock:
            if action == "reset":
                self.layout = {}
            else:
                boxes = [self.layout[z] for z in sorted(self.layout_multi) if z in self.layout]
                if not boxes:
                    return
                for b in boxes:
                    cp = b.get("custom_pos")
                    if action == "rotate":
                        b["vertical"] = not b.get("vertical", False)
                        b["rot"] = not b.get("rot", False)
                        cx, cy = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2      # kendi merkezi etrafında döner
                        b["w"], b["h"] = b["h"], b["w"]
                        b["x"], b["y"] = cx - b["w"] / 2, cy - b["h"] / 2
                        if cp:                       # elle yerleştirilen LED'ler de 90° döner
                            b["custom_pos"] = [[1 - fy, fx] for fx, fy in cp]
                    elif action == "reverse":
                        b["rev"] = not b.get("rev", False)
                        if cp:                       # elle yerleştirilenler yatayda aynalanır
                            b["custom_pos"] = [[1 - fx, fy] for fx, fy in cp]
                    elif action in ("grow", "shrink"):
                        k = 1.2 if action == "grow" else 1 / 1.2
                        b["w"] = max(30.0, min(SCENE_W, b["w"] * k))
                        b["h"] = max(30.0, min(SCENE_H, b["h"] * k))
                    b["x"] = max(0.0, min(SCENE_W - b["w"], b["x"]))
                    b["y"] = max(0.0, min(SCENE_H - b["h"], b["y"]))
            self.layout_ver += 1
        self.s["layout"] = self.layout
        self.layout_view.invalidate()
        self.preview_view.invalidate()
        self.wake.set()
        # motor yeni konumları hesaplayınca çizimi hemen yenile (önizleme ışıkları kutuyla birlikte döner)
        self.root.after(80, self.layout_view.invalidate)
        self.root.after(80, self.preview_view.invalidate)

    def _move_center(self, x, y):
        with self.lock:
            self.layout_center = (max(0.0, min(SCENE_W, x)), max(0.0, min(SCENE_H, y)))
            self.layout_ver += 1
            self.instances = {}
        self.s["layout_center"] = list(self.layout_center)
        self.layout_view.invalidate()
        self.wake.set()

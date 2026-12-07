"""App'in Cihazlar sayfası: bölge listesi, seçme/gizleme, yeni cihazların otomatik seçilmesi
ve bölge ayarı penceresi (_zone_dialog: renk sırası, parlaklık, LED sayısı, ARGB fan halkası).

Bağlı olduğu modüller: ayarlar, parcaciklar, tema, yerlesim
"""

import json

try:
    import tkinter as tk
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import AUTO_FAN_LEDS, ORDERS, save_settings, TEST_LEDS, to_hex, tr_key
from .tema import DANGER, SUCCESS, ACC, ACC_H, BG, CARD, CARD2, FONT, FONT_B, FONT_S, GREEN, LINE, MUTED, TXT
from .parcaciklar import _button_outline, auto_wrap, draw_tick, flat_button, FlowFrame, make_card, purple_check, purple_scale, ScrollFrame, set_button_bg
from .yerlesim import FAN_RINGS


class CihazlarSayfasi:
    # ================= Cihazlar sayfası =================
    def _build_devices_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        self.dev_inner = sf.inner
        self.dev_inner.columnconfigure(0, weight=1)
        self._render_devices()

    def _render_devices(self):
        """Cihaz listesini kurar. 12.12: yalnızca LED sayısı / renk sırası gibi yazılar değiştiyse (ör. Ayarla
        penceresinde test için LED sayısı değişince cihazlar yeniden taranır) satırlar yerinde güncellenir; liste
        gerçekten değiştiyse yeni liste görünmeden kurulup eskisiyle bir anda değiştirilir (ekranda gidip gelme olmaz)."""
        hidden = set(self.s.get("hidden_zones") or [])
        key = (tuple((z["zid"], z["title"], z["dev"], z["zone"], z["group"]) for z in self.zone_info or []),
               tuple(sorted(hidden)), bool(getattr(self, "dev_hidden_open", False)), tuple(sorted(self.fans)))
        rows = getattr(self, "_dev_info", {})
        if key == getattr(self, "_dev_key", None) and rows and all(l.winfo_exists() for l, _ in rows.values()):
            for z in self.zone_info:
                lbl, is_hidden = rows.get(z["zid"], (None, False))
                if lbl is not None:
                    text = f"{z['n']} LED" if is_hidden else self._dev_info_text(z)
                    if lbl.cget("text") != text:
                        lbl.configure(text=text)
            return
        self._dev_key = key
        self._dev_info = {}
        old = list(self.dev_inner.winfo_children())
        holder = tk.Frame(self.dev_inner, bg=BG)
        holder.columnconfigure(0, weight=1)
        self._fill_devices(holder, hidden)
        holder.grid(row=0, column=0, sticky="nsew")
        for w in old:
            w.destroy()

    def _fill_devices(self, root, hidden):
        if not self.zone_info:
            tk.Label(root, text="Cihaz yok. OpenRGB açılıyor olabilir; birkaç saniye bekle.",
                     bg=BG, fg=MUTED, font=FONT).grid(row=0, column=0, sticky="w", pady=8)
            return
        shown = [z for z in self.zone_info if z["zid"] not in hidden]
        hid = sorted([z for z in self.zone_info if z["zid"] in hidden],
                     key=lambda z: (tr_key(z["title"]), tr_key(z["zone"])))
        r = 0
        for group in sorted({z["group"] for z in shown}, key=tr_key):
            zones = sorted([z for z in shown if z["group"] == group],
                           key=lambda z: (tr_key(z["title"]), tr_key(z["zone"])))
            card, ci = make_card(root, group)     # her grup bir panel: başlık şeridi + cihaz satırları
            card.grid(row=r, column=0, sticky="ew", pady=(14 if r else 0, 0))
            ci.columnconfigure(0, weight=1)
            ids = [z["zid"] for z in zones]
            flat_button(card.head, "Hiçbiri", lambda ids=ids: self._select_many(ids, False), bg=LINE,
                        size="small").pack(side="right")
            flat_button(card.head, "Tümünü seç", lambda ids=ids: self._select_many(ids, True), bg=LINE,
                        size="small").pack(side="right", padx=4)
            r += 1
            for i, z in enumerate(zones):
                self._device_row(i, z, parent=ci)
        # gizlenen cihazlar: Fan sayfasındaki gibi açılır / kapanır panel
        open_ = getattr(self, "dev_hidden_open", False)
        flat_button(root, f"{'▾' if open_ else '▸'}  GİZLİ CİHAZLAR ({len(hid)})",
                    self._toggle_dev_hidden, bg=CARD2,
                    anchor="w").grid(row=r, column=0, sticky="ew", pady=(12, 0))
        r += 1
        if open_:
            if not hid:
                tk.Label(root, text="Gizli cihaz yok.", bg=BG, fg=MUTED, font=FONT,
                         anchor="w").grid(row=r, column=0, sticky="w", pady=(6, 0))
            for z in hid:
                self._device_row(r, z, hidden=True, parent=root)
                r += 1

    def _toggle_dev_hidden(self):
        self.dev_hidden_open = not getattr(self, "dev_hidden_open", False)
        self._render_devices()

    def _hide_zone(self, zid, hide):
        """Cihazı listeden gizler / geri getirir. Sadece görünüm: ışığı açık/kapalı durumu değişmez."""
        lst = [x for x in (self.s.get("hidden_zones") or []) if x != zid]
        if hide:
            lst.append(zid)
        self.s["hidden_zones"] = lst
        self._render_devices()

    def _device_row(self, r, z, hidden=False, parent=None):
        zid = z["zid"]
        row = tk.Frame(parent or self.dev_inner, bg=CARD2, padx=14, pady=8 if hidden else 9)
        row.grid(row=r, column=0, sticky="ew", pady=3)
        if hidden:                         # gizliler: sade satır + Göster (Fan sayfasıyla aynı)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=f"{z['title']}  ›  {z['zone']}", bg=CARD2, fg=MUTED, font=FONT_B,
                     anchor="w").grid(row=0, column=0, sticky="w")
            lbl = tk.Label(row, text=f"{z['n']} LED", bg=CARD2, fg=MUTED, font=FONT, anchor="e")
            lbl.grid(row=0, column=1, sticky="e", padx=10)
            self._dev_info[zid] = (lbl, True)
            flat_button(row, "👁  Göster", lambda: self._hide_zone(zid, False), bg=LINE,
                        size="small").grid(row=0, column=2)
            return
        row.columnconfigure(2, weight=1)
        var = tk.BooleanVar(value=zid in self.sel)
        chk = purple_check(row, var, lambda: self._toggle_zone(zid, var.get()), bg=CARD2)
        chk.grid(row=0, column=0, rowspan=2, sticky="n")
        title = ("🌀  " if zid in self.fans else "") + z["title"]
        tl = tk.Label(row, text=title, bg=CARD2, fg=TXT, font=FONT_B, anchor="w", pady=0)
        tl.grid(row=0, column=1, sticky="w", padx=(10, 12))
        sub = tk.Label(row, text=f"{z['dev']}  ›  {z['zone']}", bg=CARD2, fg=MUTED, font=FONT, anchor="w",
                       justify="left", pady=0)
        sub.grid(row=1, column=1, columnspan=2, sticky="w", padx=(10, 12))
        # kare, iki satırın toplam yüksekliğinde: üstü başlığın üstüyle, altı alt yazının altıyla hizalı
        chk.set_size(tl.winfo_reqheight() + sub.winfo_reqheight())
        row.bind("<Configure>", lambda e, l=sub: l.configure(wraplength=max(150, e.width - 330)), add="+")
        info = tk.Label(row, text=self._dev_info_text(z), bg=CARD2, fg=ACC_H if zid in self.fans else MUTED,
                        font=FONT, anchor="e")
        info.grid(row=0, column=3, rowspan=2, sticky="e", padx=12)
        self._dev_info[zid] = (info, False)
        flat_button(row, "Ayarla", lambda z=z: self._zone_dialog(z), bg=LINE, size="small").grid(row=0, column=4, rowspan=2)
        flat_button(row, "Gizle", lambda: self._hide_zone(zid, True), bg=DANGER, size="small").grid(row=0, column=5, rowspan=2, padx=(6, 0))

    def _dev_info_text(self, z):
        zid = z["zid"]
        zc = self.zone_cfg.get(zid, {})
        nled = f"{z['n']} LED" if z["n"] else "LED yok"
        if zc.get("vleds") and zc["vleds"] != z["n"] and not (z["hi"] > z["lo"]):
            nled += f" (görünen {zc['vleds']})"
        parts = [nled, f"Renk: {self.color_order.get(zid, 'RGB')}"]
        if (zc.get("fan") or {}).get("on"):
            parts.append(f"{zc['fan'].get('count', 3)} fan halkası")
        b = zc.get("bright", 100)
        if b != 100:
            parts.append(f"Parlaklık %{b}")
        fps = getattr(self, "dev_fps", {}).get(z.get("dev_index"))
        if fps is not None:           # gerçekte gönderilen kare (hedef 144; cihaz / OpenRGB yetişemezse düşük kalır)
            parts.append(f"{fps} kare/sn")
        return "  ·  ".join(parts)

    def _toggle_zone(self, zid, on):
        with self.lock:
            (self.sel.add if on else self.sel.discard)(zid)
        self.wake.set()

    def _select_many(self, ids, on):
        with self.lock:
            for zid in ids:
                (self.sel.add if on else self.sel.discard)(zid)
        self._dev_key = None                 # onay kutuları yeniden kurulsun
        self._render_devices()
        self.wake.set()

    def _on_devices(self, info):
        known = set(self.s.get("known") or [])
        with self.lock:
            for z in info:
                zid = z["zid"]
                if zid not in known:                 # yeni cihaz (RAM, ekran kartı vb.) -> otomatik aktif
                    self.sel.add(zid)
                    if z["fan_ok"] and z["fan_hint"]:
                        self.fans.add(zid)
                    known.add(zid)
            ok_ids = {z["zid"] for z in info if z["fan_ok"]}
            all_ids = {z["zid"] for z in info}
            self.fans = {f for f in self.fans if f in ok_ids or f not in all_ids}
            self.zone_info = info
        self.s["known"] = sorted(known)
        self._update_lock_info()
        self._render_devices()

    def _zone_dialog(self, z):
        zid = z["zid"]
        orig_n = z["n"]
        resizable = z["hi"] > z["lo"]
        start_leds = orig_n or AUTO_FAN_LEDS
        if resizable and orig_n < TEST_LEDS:
            self.cmds.put(("resize", zid, min(TEST_LEDS, z["hi"])))
        with self.lock:
            self.test = {"zid": zid, "leds": start_leds}
            orig_cfg = json.loads(json.dumps(self.zone_cfg.get(zid, {})))
        self.wake.set()

        win = tk.Toplevel(self.root, bg=CARD)
        win.title("Bölge ayarı")
        win.transient(self.root)
        win.geometry("660x720")
        win.minsize(520, 420)
        win.rowconfigure(0, weight=1)
        win.columnconfigure(0, weight=1)
        sf = ScrollFrame(win, bg=CARD)
        sf.grid(row=0, column=0, sticky="nsew", padx=(24, 8), pady=(18, 0))
        body = sf.inner

        def head(text):
            tk.Label(body, text=text, bg=CARD, fg=MUTED, font=FONT_S, anchor="w").pack(fill="x", pady=(14, 4))

        def note(text):
            lbl = tk.Label(body, text=text, bg=CARD, fg=TXT, font=FONT, justify="left", anchor="w")
            lbl.pack(fill="x", pady=(0, 6))
            auto_wrap(lbl, body, 30)

        tk.Label(body, text=f"{z['title']}  ›  {z['zone']}", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 14),
                 anchor="w").pack(fill="x")
        tk.Label(body, text=z["dev"], bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")

        fan_var = tk.BooleanVar(value=zid in self.fans)
        if z["fan_ok"]:
            purple_check(body, fan_var, None, "Bu girişe fan bağlı").pack(anchor="w", pady=(12, 4))
        rev_var = tk.BooleanVar(value=self.layout.get(zid, {}).get("rev", False))
        purple_check(body, rev_var, None, "Işık yönünü ters çevir").pack(anchor="w", pady=(4, 0))

        head("RENK SIRASI")
        note("Aşağıdan bir test rengi seç: bölge o renkte yanmalı. Başka renk görüyorsan sırayı değiştir; "
             "kırmızı, yeşil ve mavinin üçü de doğru görünene kadar dene.")
        test_row = tk.Frame(body, bg=CARD)
        test_row.pack(fill="x", pady=(0, 8))
        test_btns = {}
        TEST_COLORS = (("Kırmızı", (255, 0, 0)), ("Yeşil", (0, 255, 0)), ("Mavi", (0, 0, 255)))

        test_sel = {"v": None}

        def hover_test(name, inside):
            if test_sel["v"] != name:
                tile, sq, lbl = test_btns[name]
                bg = LINE if inside else CARD2
                tile.configure(bg=bg)
                lbl.configure(bg=bg)

        def paint_test(sel):
            """Seçili test rengi: kutu vurgu renginde, renk karesinde ✓ (diğerleri boş kare)."""
            test_sel["v"] = sel
            for k, (tile, sq, lbl) in test_btns.items():
                on = k == sel
                bg = ACC if on else CARD2
                ol = ACC_H if on else _button_outline(CARD2)
                tile.configure(bg=bg, highlightbackground=ol, highlightcolor=ol)
                lbl.configure(bg=bg, fg="#ffffff" if on else TXT)
                sq.delete("all")
                if on:
                    draw_tick(sq, 0, 0, 20)

        def set_test_color(name):
            rgb = dict(TEST_COLORS)[name]
            with self.lock:
                if self.test is None:
                    self.test = {"zid": zid, "leds": int(leds.get())}
                self.test["rgb"] = rgb
            paint_test(name)
            self.wake.set()

        for i, (name, rgb) in enumerate(TEST_COLORS):
            tile = tk.Frame(test_row, bg=CARD2, padx=10, pady=6, cursor="hand2", highlightthickness=3)
            sq = tk.Canvas(tile, width=20, height=20, bg=to_hex(rgb), highlightthickness=0, bd=0, cursor="hand2")
            sq.pack(side="left", padx=(0, 8))
            lbl = tk.Label(tile, text=name, bg=CARD2, fg=TXT, font=FONT_B, width=7, anchor="w", cursor="hand2")
            lbl.pack(side="left")
            for w in (tile, sq, lbl):
                w.bind("<Button-1>", lambda e, n=name: set_test_color(n))
            tile.bind("<Enter>", lambda e, n=name: hover_test(n, True))
            tile.bind("<Leave>", lambda e, n=name: hover_test(n, False))
            tile.grid(row=0, column=i, padx=(0, 6))
            test_btns[name] = (tile, sq, lbl)
        paint_test("Kırmızı")
        win.test_color = set_test_color          # testler için
        order_row = tk.Frame(body, bg=CARD)          # sabit dizilim: düğmeler kaymaz
        order_row.pack(fill="x")
        orig_order = self.color_order.get(zid, "RGB")
        buttons = {}

        def set_order(o):
            with self.lock:
                if o == "RGB":
                    self.color_order.pop(zid, None)
                else:
                    self.color_order[zid] = o
            for k, b in buttons.items():
                set_button_bg(b, ACC if k == o else CARD2)
            self.wake.set()

        for i, o in enumerate(ORDERS):
            buttons[o] = flat_button(order_row, o, lambda o=o: set_order(o), bg=CARD2, width=6)
            buttons[o].grid(row=0, column=i, padx=(0, 6))
        set_order(orig_order)

        def slider(var, lo, hi, on_change, fmt="{}"):
            row = tk.Frame(body, bg=CARD)
            row.pack(fill="x")
            row.columnconfigure(0, weight=1)
            lbl = tk.Label(row, text=fmt.format(var.get()), bg=CARD, fg=ACC_H, font=FONT_B, width=12)

            def changed():
                lbl.configure(text=fmt.format(var.get()))
                on_change()

            sc = purple_scale(row, var, lo, hi, 1, changed)
            sc.grid(row=0, column=0, sticky="ew")
            lbl.grid(row=0, column=1, padx=8)
            sc.value_lbl = lbl
            return sc

        head("BU BÖLGENİN PARLAKLIĞI")
        bvar = tk.IntVar(value=self.zone_cfg.get(zid, {}).get("bright", 100))
        slider(bvar, 0, 100, lambda: None, "%{}")

        # ---- LED sayısı ----
        leds = tk.IntVar(value=start_leds)
        vleds = tk.IntVar(value=int(self.zone_cfg.get(zid, {}).get("vleds") or orig_n or 1))
        if resizable:
            head("LED SAYISI")
            note("Kaydırıcıyı son fanın son LED'i de kırmızı yanana kadar çek. Fazlası zarar vermez.")

            def on_leds():
                with self.lock:
                    if self.test is None:                 # Uygula'dan sonra kaydırınca test yeniden açılır
                        self.test = {"zid": zid, "leds": int(leds.get())}
                    self.test["leds"] = int(leds.get())
                self.wake.set()

            slider(leds, 1, min(TEST_LEDS, z["hi"]), lambda: (on_leds(), fan_refresh()))
        elif not z["mat"]:
            head("LED SAYISI (GÖRÜNEN)")
            note(f"Bu bölgenin LED sayısı donanımda sabit ({orig_n}). Buradaki sayı, efektin kaç LED üzerinden "
                 "hesaplanacağını ve önizlemede kaç nokta görüneceğini belirler. Tek renkli 12V girişlerde "
                 "(LED_C) fan halkası çizmek için kullanışlıdır.")
            slider(vleds, 1, 120, lambda: (self._zone_live(zid, vleds=int(vleds.get())), fan_refresh()))

        # ---- ARGB fan halkası ----
        fan_cfg = dict(self.zone_cfg.get(zid, {}).get("fan") or {})
        fan_cfg.setdefault("on", False)
        fan_cfg.setdefault("count", 3)
        fan_cfg.setdefault("ring", FAN_RINGS[0])
        fan_cfg.setdefault("inner", 0.4)
        fan_cfg.setdefault("start", -90)
        fan_cfg.setdefault("cw", True)
        fan_cfg.setdefault("order", "Sıralı")
        fan_cfg.setdefault("first", "İç")
        fan_ui = {}

        def total_leds():
            if resizable:
                return max(1, int(leds.get()))
            return max(1, int(vleds.get()) if not z["mat"] else orig_n)

        def fan_refresh():
            """Halka türüne göre iç halka ayarını aç/kapat; aralığı fan başına LED sayısına göre güncelle."""
            sc = fan_ui.get("inner_sc")
            if sc is None:
                return
            per = max(2, total_leds() // max(1, int(fan_ui["cnt"].get())))
            both = fan_cfg.get("ring") == "İç + dış"
            sc.set_range(1, per - 1)
            sc.set_enabled(both)
            v = int(fan_ui["inner"].get())
            sc.value_lbl.configure(text=f"{v} / {per} LED" if both else "—", fg=ACC_H if both else MUTED)
            fan_ui["inner_lbl"].configure(fg=MUTED if both else LINE)
            for key in ("order", "first"):
                fan_ui[key + "_lbl"].configure(fg=MUTED if both else LINE)
                for val, b in fan_ui[key + "_btns"].items():
                    sel = fan_cfg.get(key) == val
                    set_button_bg(b, (ACC if sel else CARD2) if both else CARD)
                    b.configure(state="normal" if both else "disabled",
                                fg="#ffffff" if (sel and both) else (TXT if both else LINE))

        if z["fan_ok"] and not z["mat"]:
            head("ARGB FAN ŞEKLİ")
            note("Açıkken bu girişin LED'leri düz şerit yerine fan halkaları olarak yerleşir (Önizleme ve "
                 "Yerleşim'de yuvarlak görünür). Efektler halkaların gerçek konumuna göre akar.")
            on_var = tk.BooleanVar(value=fan_cfg["on"])
            cnt = tk.IntVar(value=int(fan_cfg["count"]))
            per0 = max(2, total_leds() // max(1, int(fan_cfg["count"])))
            inner = tk.IntVar(value=int(fan_cfg.get("inner_leds") or
                                        max(1, min(per0 - 1, round(per0 * float(fan_cfg["inner"]))))))
            ang = tk.IntVar(value=int(float(fan_cfg["start"]) + 90) % 360)
            fan_ui.update(cnt=cnt, inner=inner)

            def push():
                per = max(2, total_leds() // max(1, int(cnt.get())))
                k = max(1, min(per - 1, int(inner.get())))
                fan_cfg.update({"on": bool(on_var.get()), "count": int(cnt.get()), "inner_leds": k,
                                "order": fan_cfg.get("order", "Sıralı"), "first": fan_cfg.get("first", "İç"),
                                "inner": round(k / per, 3), "start": int(ang.get()) - 90})
                self._zone_live(zid, fan=dict(fan_cfg))
                fan_refresh()

            purple_check(body, on_var, push, "ARGB fan halkası olarak göster").pack(anchor="w", pady=(2, 8))
            tk.Label(body, text="Fan sayısı", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
            slider(cnt, 1, 8, push)
            tk.Label(body, text="LED'lerin konumu", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x", pady=(8, 2))
            ring_row = FlowFrame(body)
            ring_row.pack(fill="x")
            ring_btns = {}

            def set_ring(r):
                fan_cfg["ring"] = r
                for k, b in ring_btns.items():
                    set_button_bg(b, ACC if k == r else CARD2)
                push()

            for r in sorted(FAN_RINGS, key=tr_key):
                ring_btns[r] = flat_button(ring_row, r, lambda r=r: set_ring(r), bg=CARD2)
            fan_ui["inner_lbl"] = tk.Label(body, text="İç halkadaki LED sayısı (fan başına, sadece 'İç + dış' "
                                                      "seçiliyken)", bg=CARD, fg=MUTED, font=FONT, anchor="w")
            fan_ui["inner_lbl"].pack(fill="x", pady=(8, 2))
            fan_ui["inner_sc"] = slider(inner, 1, max(1, per0 - 1), push, "{}")

            def choice_row(key, title, values, hint):
                fan_ui[key + "_lbl"] = tk.Label(body, text=title, bg=CARD, fg=MUTED, font=FONT, anchor="w")
                fan_ui[key + "_lbl"].pack(fill="x", pady=(8, 2))
                row_ = FlowFrame(body)
                row_.pack(fill="x")
                fan_ui[key + "_btns"] = {}

                def pick(v, key=key):
                    fan_cfg[key] = v
                    push()

                for v in values:
                    fan_ui[key + "_btns"][v] = flat_button(row_, v + hint.get(v, ""), lambda v=v: pick(v), bg=CARD2)

            choice_row("order", "İç ve dış halkadaki LED sırası (sadece 'İç + dış' seçiliyken)", ("Sıralı", "Ardışık"),
                       {"Sıralı": "  (önce bir halka, sonra öteki)", "Ardışık": "  (1-3-5 bir halka, 2-4-6 öteki)"})
            choice_row("first", "İlk LED hangi halkada", ("İç", "Dış"), {"İç": " halka", "Dış": " halka"})
            tk.Label(body, text="İlk LED'in yeri (0° = üst, saat yönünde)", bg=CARD, fg=MUTED, font=FONT,
                     anchor="w").pack(fill="x", pady=(8, 2))
            slider(ang, 0, 359, push, "{}°")
            tk.Label(body, text="LED sırası", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x", pady=(8, 2))
            dir_row = FlowFrame(body)
            dir_row.pack(fill="x")
            cw_btns = {}

            def set_cw(v):
                fan_cfg["cw"] = v
                for k, b in cw_btns.items():
                    set_button_bg(b, ACC if k == v else CARD2)
                push()

            for v, text in ((True, "Saat yönünde"), (False, "Saat yönünün tersine")):
                cw_btns[v] = flat_button(dir_row, text, lambda v=v: set_cw(v), bg=CARD2)
            for k, b in ring_btns.items():
                set_button_bg(b, ACC if k == fan_cfg["ring"] else CARD2)
            for k, b in cw_btns.items():
                set_button_bg(b, ACC if k == fan_cfg["cw"] else CARD2)
            fan_refresh()

        def commit():
            """Ayarları kaydeder (pencere açık kalır); Vazgeç artık bu noktaya döner."""
            nonlocal orig_cfg, orig_order, orig_n
            with self.lock:
                if z["fan_ok"]:
                    (self.fans.add if fan_var.get() else self.fans.discard)(zid)
                cfg = self.zone_cfg.setdefault(zid, {})
                cfg["bright"] = int(bvar.get())
                if not resizable and not z["mat"]:
                    cfg["vleds"] = int(vleds.get())
                if zid in self.layout:
                    self.layout[zid]["rev"] = bool(rev_var.get())
                self.layout_ver += 1
                orig_cfg = json.loads(json.dumps(self.zone_cfg.get(zid, {})))
                orig_order = self.color_order.get(zid, "RGB")
            if resizable:
                orig_n = int(leds.get())
            self.s["zone_cfg"] = self.zone_cfg
            save_settings(self.s)
            self.wake.set()

        def apply_now():
            """Kaydeder, LED sayısını donanıma yazar ve testi kapatır: cihaz hemen gerçek efekti gösterir."""
            commit()
            if resizable:
                self.cmds.put(("resize", zid, max(int(leds.get()), z["lo"])))
            with self.lock:
                self.test = None
            paint_test(None)
            self.wake.set()
            try:
                applied.configure(text="✓ Uygulandı (test rengi için bir renge bas)")
                win.after(1800, lambda: applied.winfo_exists() and applied.configure(text=""))
            except Exception:
                pass

        def close(save):
            if save:
                commit()
            with self.lock:
                self.test = None
                if save:
                    if z["fan_ok"]:
                        (self.fans.add if fan_var.get() else self.fans.discard)(zid)
                    cfg = self.zone_cfg.setdefault(zid, {})
                    cfg["bright"] = int(bvar.get())
                    if not resizable and not z["mat"]:
                        cfg["vleds"] = int(vleds.get())
                    if zid in self.layout:
                        self.layout[zid]["rev"] = bool(rev_var.get())
                else:
                    if orig_cfg:
                        self.zone_cfg[zid] = orig_cfg
                    else:
                        self.zone_cfg.pop(zid, None)
                self.layout_ver += 1
            if not save:
                set_order(orig_order)
            self.s["zone_cfg"] = self.zone_cfg
            if resizable:
                target = int(leds.get()) if save else orig_n
                self.cmds.put(("resize", zid, max(target, z["lo"])))
            win.destroy()
            self._render_devices()
            self.wake.set()

        btns = tk.Frame(win, bg=CARD)
        btns.grid(row=1, column=0, sticky="ew", padx=24, pady=16)
        flat_button(btns, "Kaydet", lambda: close(True), bg=SUCCESS).pack(side="right")
        flat_button(btns, "Uygula", apply_now, bg=SUCCESS).pack(side="right", padx=8)
        flat_button(btns, "Vazgeç", lambda: close(False), bg=DANGER).pack(side="right")
        applied = tk.Label(btns, text="", bg=CARD, fg=GREEN, font=FONT_B)
        applied.pack(side="left")
        win.protocol("WM_DELETE_WINDOW", lambda: close(False))
        win.grab_set()

    def _zone_live(self, zid, **kw):
        """Bölge ayarını pencere açıkken canlı uygula (önizlemede hemen görünsün)."""
        with self.lock:
            self.zone_cfg.setdefault(zid, {}).update(kw)
            self.layout_ver += 1
        self.wake.set()

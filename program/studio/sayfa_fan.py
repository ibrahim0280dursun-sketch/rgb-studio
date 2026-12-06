"""App'in Fan sayfası: sıcaklıklar, fan satırları, modlar (BIOS / Sabit / Sıcaklığa göre / Özel eğri).

Bağlı olduğu modüller: ayarlar, fan, parcaciklar, sistem, tema
"""

try:
    import tkinter as tk
    from tkinter import ttk, colorchooser, messagebox, filedialog
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import tr_key
from .tema import ACC, ACC_H, CANVAS_BG, CARD, CARD2, FONT, FONT_B, FONT_S, GRID1, LINE, MUTED, PINK, TXT
from .parcaciklar import auto_wrap, flat_button, FlowFrame, make_card, purple_scale, ScrollFrame
from .fan import CUSTOM_CURVE, FAN, FAN_MODES, FAN_PRESETS, PANIC_TEMP, temp_icon
from .sistem import restart_as_admin


class FanSayfasi:
    # ================= Fan sayfası =================
    def _build_fan_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        inner = sf.inner
        inner.columnconfigure(0, weight=1)
        c, ci = make_card(inner, "Sıcaklıklar")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.temp_lbl = tk.Label(ci, text="Okunuyor…", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 15), anchor="w",
                                 justify="left")
        self.temp_lbl.pack(fill="x")
        auto_wrap(self.temp_lbl, ci)
        c, ci = make_card(inner, "Bilgi")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        info = tk.Label(ci, text=(
            "BIOS: fanı anakart yönetir.  Sabit: seçtiğin yüzdede döner.  Sıcaklığa göre: işlemci fanları CPU'ya, "
            "ekran kartı fanları ekran kartı sıcaklığına göre hızlanır.  Özel eğri: her sıcaklık için istediğin "
            "RPM'i sen girersin, hangi parçanın sıcaklığına bakılacağını da fan başına seçersin; program fanın "
            "ölçülen devrini hedefe doğru adım adım ayarlar."
            f"\nGüvenlik: {int(PANIC_TEMP)}°C'de ilgili fanlar "
            "%100 olur; kasa fanı %20, CPU ve ekran kartı fanı %30, pompa %50 altına inmez. Program kapanınca fanlar "
            "BIOS'a geri döner.\n\nHub'a bağlı fanlar (Asiahorse vb.): hub fanları SATA'dan besler; anakart sadece "
            "hub'ın 4 pinli PWM kablosunun takılı olduğu SYS_FAN girişini görür. O kablo takılıysa o girişte hub'daki "
            "fanlardan birinin RPM'i görünür ve verdiğin hız bütün hub fanlarına uygulanır. Kablo takılı değilse "
            "RPM 0 görünür; donanım bu bilgiyi anakarta göndermediği için hiçbir program okuyamaz."),
            bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        info.pack(fill="x")
        auto_wrap(info, ci)
        c, ci = make_card(inner, "Fanlar")
        c.grid(row=2, column=0, sticky="ew")
        self.fan_msg = tk.Frame(ci, bg=CARD)
        self.fan_msg.pack(fill="x")
        self.fan_list = tk.Frame(ci, bg=CARD)
        self.fan_list.pack(fill="x")
        self.fan_list.columnconfigure(0, weight=1)
        # gizlenen fanlar: açılıp kapanan panel
        self.hidden_open = False
        self.hidden_btn = flat_button(ci, "▸  Gizli fanlar (0)", self._toggle_hidden_panel, bg=CARD2, hover=LINE,
                                      fg=TXT, padx=12, pady=6, anchor="w")
        self.hidden_btn.pack(fill="x", pady=(12, 0))
        self.hidden_list = tk.Frame(ci, bg=CARD)
        self.hidden_list.columnconfigure(0, weight=1)
        self._fan_err_shown = None

    def _toggle_hidden_panel(self):
        self.hidden_open = not self.hidden_open
        if self.hidden_open:
            self.hidden_list.pack(fill="x", pady=(6, 0))
        else:
            self.hidden_list.pack_forget()
        self._paint_hidden_btn()

    def _paint_hidden_btn(self):
        k = len([n for n in self.s.get("hidden_fans", []) if any(f["name"] == n for f in self._last_fans)])
        self.hidden_btn.configure(text=f"{'▾' if self.hidden_open else '▸'}  Gizli fanlar ({k})")

    def _hide_fan(self, name, hide):
        hidden = self.s.setdefault("hidden_fans", [])
        if hide and name not in hidden:
            hidden.append(name)
        elif not hide and name in hidden:
            hidden.remove(name)
        self.fan_names = ()
        self._update_fan_page()

    def _fan_message(self, err):
        if err == self._fan_err_shown:
            return
        self._fan_err_shown = err
        for w in self.fan_msg.winfo_children():
            w.destroy()
        if not err:
            return
        if err == "admin":
            tk.Label(self.fan_msg, text="Fan hızını değiştirmek için program yönetici olarak çalışmalı.", bg=CARD,
                     fg=PINK, font=FONT).pack(anchor="w", pady=(0, 8))
            flat_button(self.fan_msg, "Yönetici olarak yeniden başlat", self._restart_admin).pack(anchor="w", pady=(0, 12))
        else:
            lbl = tk.Label(self.fan_msg, text=err, bg=CARD, fg=PINK, font=FONT, anchor="w", justify="left")
            lbl.pack(fill="x", pady=(0, 12))
            auto_wrap(lbl, self.fan_msg)

    def _fan_title(self, name):
        return self.s.setdefault("fan_names", {}).get(name, name)

    def _build_fan_rows(self, fans):
        for box in (self.fan_list, self.hidden_list):
            for w in box.winfo_children():
                w.destroy()
        self.fan_rows = {}
        self._last_fans = list(fans)
        saved = self.s.setdefault("fan_cfg", {})
        hidden = set(self.s.get("hidden_fans", []))
        order = sorted(fans, key=lambda f: tr_key(self._fan_title(f["name"])))
        for r, f in enumerate([f for f in order if f["name"] in hidden]):     # gizliler: sade satır + Göster
            name = f["name"]
            FAN.set_cfg(name, **saved.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"}))
            row = tk.Frame(self.hidden_list, bg=CARD2, padx=14, pady=8)
            row.grid(row=r, column=0, sticky="ew", pady=3)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=self._fan_title(name), bg=CARD2, fg=MUTED, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            rpm = tk.Label(row, text="", bg=CARD2, fg=MUTED, font=FONT, anchor="e")
            rpm.grid(row=0, column=1, sticky="e", padx=10)
            flat_button(row, "👁  Göster", lambda n=name: self._hide_fan(n, False), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=3).grid(row=0, column=2)
            self.fan_rows[name] = {"rpm": rpm, "mode_btns": {}, "extra": None, "cfg": saved[name]}
        self._paint_hidden_btn()
        shown = [f for f in order if f["name"] not in hidden]
        if not shown and fans:
            tk.Label(self.fan_list, text="Bütün fanlar gizli. Aşağıdaki panelden geri gösterebilirsin.", bg=CARD,
                     fg=MUTED, font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
        for r, f in enumerate(shown):
            name = f["name"]
            cfg = saved.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"})
            FAN.set_cfg(name, **cfg)
            row = tk.Frame(self.fan_list, bg=CARD2, padx=14, pady=10)
            row.grid(row=r, column=0, sticky="ew", pady=4)
            row.columnconfigure(0, weight=1)
            top = tk.Frame(row, bg=CARD2)
            top.grid(row=0, column=0, sticky="ew")
            top.columnconfigure(0, weight=1)
            title = self._fan_title(name) + ("" if self._fan_title(name) == name else f"   ({name})")
            tk.Label(top, text=title, bg=CARD2, fg=TXT, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            rpm = tk.Label(top, text="", bg=CARD2, fg=ACC_H, font=FONT, anchor="e")
            rpm.grid(row=0, column=1, sticky="e", padx=10)
            flat_button(top, "✎  Adlandır", lambda n=name: self._rename_fan(n), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=3).grid(row=0, column=2)
            flat_button(top, "Gizle", lambda n=name: self._hide_fan(n, True), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=3).grid(row=0, column=3, padx=(6, 0))
            modes = FlowFrame(row, bg=CARD2)
            modes.grid(row=1, column=0, sticky="ew", pady=(8, 0))
            extra = tk.Frame(row, bg=CARD2)
            extra.grid(row=2, column=0, sticky="ew", pady=(6, 0))
            rr = {"rpm": rpm, "mode_btns": {}, "extra": extra, "cfg": cfg}
            self.fan_rows[name] = rr
            if not f["can_control"]:
                tk.Label(modes, text="Bu fan sadece okunabiliyor", bg=CARD2, fg=MUTED, font=FONT)
                modes.schedule()
                continue
            for m in FAN_MODES:
                rr["mode_btns"][m] = flat_button(modes, m, lambda n=name, m=m: self._set_fan_mode(n, m), bg=LINE,
                                                 hover=ACC, fg=TXT, padx=12, pady=4)
            self._paint_fan_row(name)

    def _paint_fan_row(self, name):
        r = self.fan_rows[name]
        cfg = r["cfg"]
        for m, b in r["mode_btns"].items():
            b.base_bg = ACC if m == cfg["mode"] else LINE
            b.configure(bg=b.base_bg)
        for w in r["extra"].winfo_children():
            w.destroy()
        if cfg["mode"] == "Sabit":
            r["extra"].columnconfigure(0, weight=1)
            var = tk.IntVar(value=int(cfg["pct"]))
            lbl = tk.Label(r["extra"], text=f"%{int(cfg['pct'])}", bg=CARD2, fg=ACC_H, font=FONT_B, width=5)

            def on_pct(n=name, v=var, l=lbl):
                self._set_fan(n, pct=int(v.get()))
                l.configure(text=f"%{int(v.get())}")

            purple_scale(r["extra"], var, 0, 100, 1, on_pct, length=200, bg=CARD2).grid(row=0, column=0, sticky="ew")
            lbl.grid(row=0, column=1, padx=8)
        elif cfg["mode"] == "Sıcaklığa göre":
            pf = FlowFrame(r["extra"], bg=CARD2)
            pf.pack(fill="x")
            for p in sorted(FAN_PRESETS, key=tr_key):
                flat_button(pf, p, lambda n=name, p=p: (self._set_fan(n, preset=p), self._paint_fan_row(n)),
                            bg=ACC if p == cfg["preset"] else LINE, hover=ACC_H, fg=TXT, padx=12, pady=4)
            pf.schedule()
        elif cfg["mode"] == "Özel eğri":
            self._paint_custom_curve(name, r["extra"], cfg)

    def _paint_custom_curve(self, name, box, cfg):
        """Özel eğri: sıcaklık kaynağı + (°C -> RPM) noktaları + küçük grafik."""
        kind = next((f.get("kind") for f in self._last_fans if f["name"] == name), "case")
        if not cfg.get("source"):
            cfg["source"] = "Ekran kartı" if kind == "gpu" else "CPU"
        if not cfg.get("points"):
            cfg["points"] = [list(p) for p in CUSTOM_CURVE]
        temps = getattr(self, "_last_temps", {}) or {}
        sources = sorted(set(temps) | {"CPU", "Ekran kartı", "Anakart"} | {cfg["source"]}, key=tr_key)
        tk.Label(box, text="Sıcaklık kaynağı", bg=CARD2, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
        sf = FlowFrame(box, bg=CARD2)
        sf.pack(fill="x", pady=(4, 8))
        for src in sources:
            label = (temp_icon(src) + "  " if temp_icon(src) else "") + src
            if src in temps:
                label += f"  {temps[src]:.0f}°C"
            flat_button(sf, label, lambda src=src: (self._set_fan(name, source=src), self._paint_fan_row(name)),
                        bg=ACC if src == cfg["source"] else LINE, hover=ACC_H, fg=TXT, padx=10, pady=4)
        sf.schedule()
        body = tk.Frame(box, bg=CARD2)
        body.pack(fill="x")
        pts_box = tk.Frame(body, bg=CARD2)
        pts_box.grid(row=0, column=0, sticky="nw")
        graph = tk.Canvas(body, width=280, height=130, bg=CANVAS_BG, highlightthickness=0)
        graph.grid(row=0, column=1, sticky="nw", padx=(18, 0))
        tk.Label(pts_box, text="Sıcaklık (°C)    Fan hızı (RPM)", bg=CARD2, fg=MUTED, font=FONT_S,
                 anchor="w").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 4))
        pts = sorted([list(map(int, p)) for p in cfg["points"]], key=lambda p: p[0])

        def store():
            clean = sorted({int(t): int(v) for t, v in pts}.items())
            self._set_fan(name, points=[list(p) for p in clean])
            draw()

        def commit(i, tv, rv):
            try:
                t = max(0, min(110, int(float(str(tv.get()).replace(",", ".")))))
                v = max(0, min(6000, int(float(str(rv.get()).replace(",", ".")))))
            except ValueError:
                tv.set(str(pts[i][0]))
                rv.set(str(pts[i][1]))
                return
            pts[i] = [t, v]
            store()

        for i, (t, v) in enumerate(pts):
            tv, rv = tk.StringVar(value=str(t)), tk.StringVar(value=str(v))
            for col, var in ((0, tv), (1, rv)):
                e = tk.Entry(pts_box, textvariable=var, width=7, bg=CARD, fg=TXT, insertbackground=TXT,
                             relief="flat", font=FONT, justify="center")
                e.grid(row=i + 1, column=col, padx=(0, 8), pady=2, ipady=3)
                e.bind("<Return>", lambda ev, i=i, tv=tv, rv=rv: commit(i, tv, rv))
                e.bind("<FocusOut>", lambda ev, i=i, tv=tv, rv=rv: commit(i, tv, rv))
            tk.Label(pts_box, text="°C → RPM", bg=CARD2, fg=MUTED, font=FONT_S).grid(row=i + 1, column=2)
            if len(pts) > 2:
                flat_button(pts_box, "✕", lambda i=i: (pts.pop(i), store(), self._paint_fan_row(name)), bg=CARD2,
                            hover=LINE, fg=MUTED, padx=6, pady=1).grid(row=i + 1, column=3, padx=(6, 0))

        def add_point():
            t = min(110, (pts[-1][0] + 5) if pts else 40)
            v = pts[-1][1] if pts else 1000
            pts.append([t, v])
            store()
            self._paint_fan_row(name)

        if len(pts) < 10:
            flat_button(pts_box, "＋  Nokta ekle", add_point, bg=LINE, hover=ACC, fg=TXT, padx=10, pady=3).grid(
                row=len(pts) + 1, column=0, columnspan=4, sticky="w", pady=(6, 0))

        def draw():
            graph.delete("all")
            W, H, P = 280, 130, 26
            data = sorted({int(t): int(v) for t, v in pts}.items())
            tmin, tmax = 20, 100
            vmax = max(1000, max((v for _, v in data), default=1000) * 1.1)
            X = lambda t: P + (W - P - 8) * (max(tmin, min(tmax, t)) - tmin) / (tmax - tmin)
            Y = lambda v: H - 16 - (H - 26) * v / vmax
            for t in range(tmin, tmax + 1, 20):
                graph.create_line(X(t), 8, X(t), H - 16, fill=GRID1)
                graph.create_text(X(t), H - 4, text=f"{t}°", fill=MUTED, font=FONT_S, anchor="s")
            graph.create_text(4, 8, text=f"{int(vmax)}", fill=MUTED, font=FONT_S, anchor="nw")
            if data:
                line = [(X(tmin), Y(data[0][1]))] + [(X(t), Y(v)) for t, v in data] + [(X(tmax), Y(data[-1][1]))]
                graph.create_line(*[c for p in line for c in p], fill=ACC, width=2)
                for t, v in data:
                    graph.create_oval(X(t) - 3, Y(v) - 3, X(t) + 3, Y(v) + 3, fill="#ffffff", outline=ACC)
            cur = temps.get(cfg.get("source"))
            if cur is not None:
                graph.create_line(X(cur), 8, X(cur), H - 16, fill=PINK, dash=(4, 3))

        draw()

    def _set_fan_mode(self, name, mode):
        self._set_fan(name, mode=mode)
        self._paint_fan_row(name)

    def _set_fan(self, name, **kw):
        self.fan_rows[name]["cfg"].update(kw)
        FAN.set_cfg(name, **kw)

    def _rename_fan(self, name):
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        win.title("Fanı adlandır")
        win.transient(self.root)
        tk.Label(win, text=f"{name} için yeni ad (ör. Asiahorse hub, Ön fanlar):", bg=CARD, fg=TXT, font=FONT).pack(anchor="w")
        var = tk.StringVar(value=self._fan_title(name))
        ent = tk.Entry(win, textvariable=var, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT, width=34)
        ent.pack(fill="x", pady=10, ipady=6)

        def save():
            new = str(var.get() or "").strip()
            names = self.s.setdefault("fan_names", {})
            if new and new != name:
                names[name] = new
            else:
                names.pop(name, None)
            self.fan_names = ()
            win.destroy()

        flat_button(win, "Kaydet", save).pack(anchor="e")
        win.grab_set()

    def _update_fan_page(self):
        fans, temps, err = FAN.snapshot()
        self._fan_message(err)
        key = tuple((f["name"], f["can_control"]) for f in fans) + \
            (tuple(sorted(self.s.get("hidden_fans", []))), tuple(sorted(self.s.get("fan_names", {}).items())))
        if key != self.fan_names:
            self.fan_names = key
            self._build_fan_rows(fans)
        for f in fans:
            r = self.fan_rows.get(f["name"])
            if r is None:
                continue
            txt = "– RPM" if f["rpm"] is None else f"{int(f['rpm'])} RPM"
            if f.get("rpm_target") is not None and f.get("target") is not None:
                txt += f"  →  hedef {int(f['rpm_target'])} RPM  ·  %{int(f['target'])}"
            elif f.get("target") is not None:
                txt += f"  ·  %{int(f['target'])}"
            r["rpm"].configure(text=txt)
        if temps:
            self._last_temps = dict(temps)
            main = {k: v for k, v in temps.items() if not k.startswith("💾")}
            disks = {k: v for k, v in temps.items() if k.startswith("💾")}
            hot = any(v >= PANIC_TEMP for v in main.values())
            lines = [f"{temp_icon(k)}  {k}   {v:.0f}°C" for k, v in sorted(main.items(), key=lambda kv: tr_key(kv[0]))]
            lines += [f"{k}   {v:.0f}°C" for k, v in sorted(disks.items(), key=lambda kv: tr_key(kv[0]))]
            self.temp_lbl.configure(text="\n".join(lines), fg=PINK if hot else TXT)

    def _restart_admin(self):
        try:
            ok = restart_as_admin()
        except Exception:
            ok = False
        if not ok:
            messagebox.showerror("RGB Studio", "Yönetici olarak başlatılamadı (onay verilmedi).")
            return
        self._quit()

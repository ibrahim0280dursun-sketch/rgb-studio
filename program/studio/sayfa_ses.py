"""App'in Ses sayfası: ses çıkışlarının öncelik sırası, gizleme, otomatik geçiş.

Bağlı olduğu modüller: parcaciklar, ses_cikis, tema
"""

try:
    import tkinter as tk
except ImportError:  # sadece efekt testleri için
    tk = None

from .tema import CARD, CARD2, DANGER, FONT, FONT_B, GREEN, LINE, MUTED, TXT
from .parcaciklar import auto_wrap, flat_button, make_card, purple_check, ScrollFrame
from .ses_cikis import OUTPUTS


class SesSayfasi:
    # ================= Ses sayfası =================
    def _build_audio_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        inner = sf.inner
        inner.columnconfigure(0, weight=1)

        c, ci = make_card(inner, "Otomatik geçiş")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.audio_auto_var = tk.BooleanVar(value=bool(self.s.get("audio_auto")))
        purple_check(ci, self.audio_auto_var, self._set_audio_auto,
                     "Ses, aşağıdaki sırada kullanılabilir olan ilk cihazdan çıksın").pack(anchor="w")
        lbl = tk.Label(ci, text="Bir cihaz açılınca, kapanınca, takılınca ya da çıkarılınca ses listedeki en üst "
                                "kullanılabilir cihaza geçer. Kulaklığı en üste koyarsan açtığında ses ona gelir, "
                                "kapattığında sıradaki cihaza döner. Arada Windows'tan elle başka cihaz seçersen bir "
                                "sonraki değişikliğe kadar ona dokunulmaz. Kablosuz kulaklığın açık / kapalı olduğu "
                                "şimdilik yalnızca Arctis Nova 4'te anlaşılır; SteelSeries GG'nin açık olması gerekmez.",
                       bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x", pady=(8, 0))
        auto_wrap(lbl, ci)

        c, ci = make_card(inner, "Ses çıkışları (öncelik sırası)")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        self.audio_list = tk.Frame(ci, bg=CARD)
        self.audio_list.pack(fill="x")
        self.audio_list.columnconfigure(0, weight=1)

        c, ci = make_card(inner, "Gizlenen cihazlar")
        c.grid(row=2, column=0, sticky="ew")
        self.audio_hidden_list = tk.Frame(ci, bg=CARD)
        self.audio_hidden_list.pack(fill="x")
        self.audio_hidden_list.columnconfigure(0, weight=1)
        self._audio_key = None
        self._render_audio()

    def _set_audio_auto(self):
        self.s["audio_auto"] = bool(self.audio_auto_var.get())
        OUTPUTS.refresh()

    def _audio_changed(self):
        OUTPUTS.refresh()
        self.root.after(10, self._render_audio)     # tıklanan düğme kendi komutu içinde silinmesin

    def _audio_move(self, dev, step):
        """Cihazı görünen listede bir yukarı (-1) / aşağı (+1) taşır."""
        order = list(self.s.get("audio_order") or [])
        hidden = self.s.get("audio_hidden") or []
        shown = [i for i in order if i not in hidden]
        k = shown.index(dev) + step
        if 0 <= k < len(shown):
            a, b = order.index(dev), order.index(shown[k])
            order[a], order[b] = order[b], order[a]
            self.s["audio_order"] = order
            self._audio_changed()

    def _audio_hide(self, dev, hide):
        hidden = [i for i in (self.s.get("audio_hidden") or []) if i != dev]
        self.s["audio_hidden"] = hidden + [dev] if hide else hidden
        self._audio_changed()

    def _render_audio(self):
        v = OUTPUTS.view
        if v is None:
            if self._audio_key != "bos":
                self._audio_key = "bos"
                tk.Label(self.audio_list, text="Ses cihazları okunuyor…" if OUTPUTS.started else
                         "Ses çıkışı geçişi yalnızca Windows'ta çalışır.", bg=CARD, fg=MUTED, font=FONT,
                         anchor="w").grid(row=0, column=0, sticky="w")
            return
        active = v["active"]
        # yeni görülen cihazlar listenin sonuna eklenir; adlar, cihaz çıkarılınca da gösterebilmek için saklanır
        names = dict(self.s.get("audio_names") or {})
        names.update(active)
        order = list(self.s.get("audio_order") or [])
        order += [i for i in active if i not in order]
        hidden = list(self.s.get("audio_hidden") or [])
        self.s["audio_names"], self.s["audio_order"] = names, order
        key = (tuple(order), tuple(hidden), tuple(sorted(names.items())), tuple(sorted(active)), v["cur"],
               v["head"], v["head_on"])
        if key == self._audio_key:
            return
        self._audio_key = key
        for box in (self.audio_list, self.audio_hidden_list):
            for w in box.winfo_children():
                w.destroy()

        shown = [i for i in order if i not in hidden]
        for r, dev in enumerate(shown):
            if dev == v["cur"]:
                state, color = "●  Şu an kullanılan", GREEN
            elif dev not in active:
                state, color = "Bağlı değil", MUTED
            elif dev == v["head"] and not v["head_on"]:
                state, color = "Kapalı", MUTED
            else:
                state, color = "Hazır", TXT
            row = tk.Frame(self.audio_list, bg=CARD2, padx=14, pady=8)
            row.grid(row=r, column=0, sticky="ew", pady=3)
            row.columnconfigure(1, weight=1)
            tk.Label(row, text=f"{r + 1}.", bg=CARD2, fg=MUTED, font=FONT_B, width=3, anchor="w").grid(row=0, column=0)
            tk.Label(row, text=names.get(dev, dev), bg=CARD2, fg=TXT if dev in active else MUTED, font=FONT_B,
                     anchor="w").grid(row=0, column=1, sticky="w")
            tk.Label(row, text=state, bg=CARD2, fg=color, font=FONT, anchor="e").grid(row=0, column=2, padx=10)
            flat_button(row, "▲", lambda d=dev: self._audio_move(d, -1), bg=LINE, size="small").grid(row=0, column=3)
            flat_button(row, "▼", lambda d=dev: self._audio_move(d, 1), bg=LINE,
                        size="small").grid(row=0, column=4, padx=6)
            flat_button(row, "Gizle", lambda d=dev: self._audio_hide(d, True), bg=DANGER,
                        size="small").grid(row=0, column=5)
        if not shown:
            tk.Label(self.audio_list, text="Listede cihaz yok.", bg=CARD, fg=MUTED, font=FONT,
                     anchor="w").grid(row=0, column=0, sticky="w")

        gone = [i for i in hidden if i in names]
        for r, dev in enumerate(gone):
            row = tk.Frame(self.audio_hidden_list, bg=CARD2, padx=14, pady=8)
            row.grid(row=r, column=0, sticky="ew", pady=3)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=names[dev], bg=CARD2, fg=MUTED, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            flat_button(row, "👁  Göster", lambda d=dev: self._audio_hide(d, False), bg=LINE,
                        size="small").grid(row=0, column=1)
        if not gone:
            tk.Label(self.audio_hidden_list, text="Gizlenen cihaz yok. Gizlenen cihaza otomatik geçilmez.", bg=CARD,
                     fg=MUTED, font=FONT, anchor="w").grid(row=0, column=0, sticky="w")

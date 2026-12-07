"""App'in Ses sayfası: ses çıkışlarının öncelik sırası, gizleme, otomatik geçiş.

Bağlı olduğu modüller: parcaciklar, ses_cikis, tema
"""

try:
    import tkinter as tk
except ImportError:  # sadece efekt testleri için
    tk = None

from .tema import CARD, CARD2, DANGER, FONT, FONT_B, GREEN, LINE, MUTED, TXT
from .parcaciklar import auto_wrap, flat_button, make_card, purple_check, ScrollFrame
from .ses_cikis import audio_hide, audio_move, audio_rows, OUTPUTS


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

    def _audio_move(self, dev, step):
        if audio_move(self.s, dev, step):
            self.root.after(10, self._render_audio)     # tıklanan düğme kendi komutu içinde silinmesin

    def _audio_hide(self, dev, hide):
        audio_hide(self.s, dev, hide)
        self.root.after(10, self._render_audio)

    STATES = {"current": "●  Şu an kullanılan", "missing": "Bağlı değil", "off": "Kapalı", "ready": "Hazır"}

    def _render_audio(self):
        rows = audio_rows(self.s, OUTPUTS.view)
        if rows is None:
            if self._audio_key != "bos":
                self._audio_key = "bos"
                tk.Label(self.audio_list, text="Ses cihazları okunuyor…" if OUTPUTS.started else
                         "Ses çıkışı geçişi yalnızca Windows'ta çalışır.", bg=CARD, fg=MUTED, font=FONT,
                         anchor="w").grid(row=0, column=0, sticky="w")
            return
        key = repr(rows)
        if key == self._audio_key:
            return
        self._audio_key = key
        for box in (self.audio_list, self.audio_hidden_list):
            for w in box.winfo_children():
                w.destroy()

        colors = {"current": GREEN, "missing": MUTED, "off": MUTED, "ready": TXT}
        for r, d in enumerate(rows["shown"]):
            dev = d["id"]
            row = tk.Frame(self.audio_list, bg=CARD2, padx=14, pady=8)
            row.grid(row=r, column=0, sticky="ew", pady=3)
            row.columnconfigure(1, weight=1)
            tk.Label(row, text=f"{r + 1}.", bg=CARD2, fg=MUTED, font=FONT_B, width=3, anchor="w").grid(row=0, column=0)
            tk.Label(row, text=d["name"], bg=CARD2, fg=TXT if d["active"] else MUTED, font=FONT_B,
                     anchor="w").grid(row=0, column=1, sticky="w")
            tk.Label(row, text=self.STATES[d["state"]], bg=CARD2, fg=colors[d["state"]], font=FONT,
                     anchor="e").grid(row=0, column=2, padx=10)
            flat_button(row, "▲", lambda d=dev: self._audio_move(d, -1), bg=LINE, size="small").grid(row=0, column=3)
            flat_button(row, "▼", lambda d=dev: self._audio_move(d, 1), bg=LINE,
                        size="small").grid(row=0, column=4, padx=6)
            flat_button(row, "Gizle", lambda d=dev: self._audio_hide(d, True), bg=DANGER,
                        size="small").grid(row=0, column=5)
        if not rows["shown"]:
            tk.Label(self.audio_list, text="Listede cihaz yok.", bg=CARD, fg=MUTED, font=FONT,
                     anchor="w").grid(row=0, column=0, sticky="w")

        for r, d in enumerate(rows["hidden"]):
            row = tk.Frame(self.audio_hidden_list, bg=CARD2, padx=14, pady=8)
            row.grid(row=r, column=0, sticky="ew", pady=3)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=d["name"], bg=CARD2, fg=MUTED, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            flat_button(row, "👁  Göster", lambda d=d["id"]: self._audio_hide(d, False), bg=LINE,
                        size="small").grid(row=0, column=1)
        if not rows["hidden"]:
            tk.Label(self.audio_hidden_list, text="Gizlenen cihaz yok. Gizlenen cihaza otomatik geçilmez.", bg=CARD,
                     fg=MUTED, font=FONT, anchor="w").grid(row=0, column=0, sticky="w")

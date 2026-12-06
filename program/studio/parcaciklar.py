"""Arayüz parçacıkları: flat_button / set_button_bg (tek düğme biçimi), make_card, ModernScale, TickCheck, ScrollFrame, FlowFrame,
auto_wrap, ColorPicker / pick_color, ask_text, PaletteEditor.

Bağlı olduğu modüller: ayarlar, tema
"""

import colorsys

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import to_hex
from .tema import _mixhex, ACC, ACC_H, BG, CARD, CARD2, DANGER, SUCCESS, FONT, FONT_B, FONT_S, LINE, MUTED, TXT


# Düğme boyutları (yatay, dikey iç boşluk). Bütün sayfalar bunları kullanır; tek tek padx/pady verilmez.
BUTTON_SIZES = {"normal": (14, 6), "small": (10, 4), "menu": (18, 10)}
SLIDER_LENGTH = 240          # bütün kaydırıcıların uzunluğu
BUTTON_OUTLINE = 3           # bütün düğmelerin dış çizgisi (px)


def _button_fg(bg, muted=False):
    """Yazı rengi zeminden çıkar: vurgu / kızıl / yeşil zeminde beyaz, diğerlerinde tema yazı rengi."""
    if bg in (ACC, DANGER, SUCCESS):
        return "#ffffff"
    return MUTED if muted else TXT


def _button_hover(bg):
    """Üzerine gelince bir ton açık: vurgu → vurgu açığı, kart → kart2 → çizgi → vurguya doğru."""
    if bg == ACC:
        return ACC_H
    if bg in (DANGER, SUCCESS):
        return _mixhex(bg, "#ffffff", 0.18)
    if bg == LINE:
        return _mixhex(LINE, ACC, 0.35)
    return CARD2 if bg == CARD else LINE


def flat_button(parent, text, cmd, bg=None, size="normal", muted=False, hover=None, fg=None, **kw):
    """Uygulamanın tek düğmesi. bg verilmezse vurgu renginde ana düğme; bg=CARD2 ikincil düğme;
    bg=DANGER sil / vazgeç / gizle / kapat, bg=SUCCESS kaydet / onayla / uygula.
    Yazı ve üzerine gelince rengi zeminden çıkar (fg / hover yalnızca tema önizlemesi gibi özel yerler için)."""
    bg = bg or ACC
    padx, pady = BUTTON_SIZES[size]
    ol = _button_outline(bg)
    opts = {"padx": padx, "pady": pady, "highlightthickness": 0 if size == "menu" else BUTTON_OUTLINE,
            "highlightbackground": ol,
            "highlightcolor": ol}
    opts.update(kw)
    b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg or _button_fg(bg, muted),
                  activebackground=hover or _button_hover(bg), activeforeground=fg or _button_fg(bg, muted),
                  relief="flat", bd=0, font=FONT_B, cursor="hand2", **opts)
    b.base_bg, b.hover_bg, b.fixed_fg, b.muted = bg, hover, fg, muted
    b.bind("<Enter>", lambda e: b.configure(bg=b.hover_bg or _button_hover(b.base_bg)))
    b.bind("<Leave>", lambda e: b.configure(bg=b.base_bg))
    return b


def _button_outline(bg):
    """Düğmenin 3 px dış çizgisi: zeminden bir ton açık, böylece düğme olduğu her zeminde belli olur."""
    if bg in (ACC, DANGER, SUCCESS):
        return _mixhex(bg, "#ffffff", 0.28)
    return _mixhex(bg, ACC, 0.45)


def text_width_chars(texts, font=None):
    """Metinlerin en genişini sığdıran düğme genişliği (Tk'nin 'karakter' biriminde: '0' genişliği)."""
    try:
        import tkinter.font as tkfont
        f = tkfont.Font(font=font or FONT_B)
        return max(1, -(-max(f.measure(t) for t in texts) // max(1, f.measure("0"))))
    except Exception:
        return max(len(t) for t in texts)


def set_button_bg(b, bg):
    """Seçili / seçili değil gibi durum değişince düğmenin zeminini ve ona uyan yazı rengini birlikte değiştirir."""
    b.base_bg = bg
    fg = getattr(b, "fixed_fg", None) or _button_fg(bg, getattr(b, "muted", False))
    ol = _button_outline(bg)
    b.configure(bg=bg, fg=fg, activebackground=_button_hover(bg), activeforeground=fg, highlightbackground=ol,
                highlightcolor=ol)


class ModernScale(tk.Canvas if tk else object):
    """Tuval tabanlı kaydırıcı: tema renginde ray, vurgu renginde dolu kısım, her temada görünen BEYAZ tutamak."""
    PAD, H = 11, 26

    def __init__(self, parent, var, frm, to, cmd=None, length=None, bg=None, res=1):
        length = length or SLIDER_LENGTH
        bg = bg or CARD
        super().__init__(parent, width=length, height=self.H, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.var, self.lo, self.hi, self.cmd, self.res = var, frm, to, cmd, res
        self.enabled = True
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        try:
            var.trace_add("write", lambda *a: self.redraw())
        except Exception:
            pass
        self.redraw()

    def set_range(self, frm, to):
        self.lo, self.hi = frm, max(frm, to)
        v = max(self.lo, min(self.hi, self.var.get()))
        if v != self.var.get():
            self.var.set(v)
        self.redraw()

    def set_enabled(self, on):
        self.enabled = bool(on)
        self.configure(cursor="hand2" if on else "arrow")
        self.redraw()

    def _frac(self):
        span = (self.hi - self.lo) or 1
        try:
            return max(0.0, min(1.0, (float(self.var.get()) - self.lo) / span))
        except (TypeError, ValueError):
            return 0.0

    TH, HW = 8, 6           # ray yarı yüksekliği, tutamak yarı genişliği

    def _span(self, w):
        """Tutamağın ortasının gidebileceği aralık: tutamak rayın çerçevesinin İÇİNDE kalır."""
        return self.PAD + self.HW + 2, w - self.PAD - self.HW - 2

    def redraw(self):
        """Köşeli kaydırıcı: çerçeveli dikdörtgen ray, dolu kısım vurgu renginde, kare tutamak rayın içinde."""
        try:
            w = max(int(self.winfo_width()), 60)
        except Exception:
            w = 240
        self.delete("all")
        y, p, th, hw = self.H / 2, self.PAD, self.TH, self.HW
        a, b = self._span(w)
        x = a + (b - a) * self._frac()
        on_col = ACC if self.enabled else LINE
        self.create_rectangle(p, y - th, w - p, y + th, fill=CARD2, outline=LINE)
        self.create_rectangle(p + 1, y - th + 1, x, y + th - 1, fill=on_col, outline="")
        self.create_rectangle(x - hw, y - th + 2, x + hw, y + th - 2, fill="#ffffff" if self.enabled else MUTED,
                              outline=_mixhex(on_col, "#000000", 0.3), width=1)

    def _drag(self, e):
        if not self.enabled:
            return
        w = max(int(self.winfo_width()), 60)
        a, b = self._span(w)
        frac = max(0.0, min(1.0, (e.x - a) / max(1, b - a)))
        v = self.lo + frac * (self.hi - self.lo)
        v = round(v / self.res) * self.res
        v = int(v) if float(self.res).is_integer() else round(v, 4)
        if v != self.var.get():
            self.var.set(v)
            self.redraw()
            if self.cmd:
                self.cmd()


def purple_scale(parent, var, frm, to, res, cmd, length=None, bg=None):
    return ModernScale(parent, var, frm, to, cmd, length, bg, res)


def _line_height(font, default=20):
    try:
        import tkinter.font as tkfont
        return int(tkfont.Font(font=font).metrics("linespace"))
    except Exception:
        return default


class TickCheck(tk.Frame if tk else object):
    """Onay kutusu: kare, yanındaki yazının yüksekliğinde (üstü ve altı yazıyla hizalı).
    İşaretliyken vurgu renginde kare içinde beyaz ✓. İki satırlık yazının yanında set_size(yükseklik) ile büyütülür."""

    def __init__(self, parent, var, cmd, text="", bg=None, size=None):
        bg = bg or CARD
        super().__init__(parent, bg=bg, cursor="hand2")
        self.var, self.cmd = var, cmd
        self.holder = tk.Frame(self, bg=bg, width=20, height=20)
        self.holder.pack_propagate(False)
        self.holder.pack(side="left")
        self.box = tk.Label(self.holder, text="", font=("Segoe UI Semibold", 10), bd=0, cursor="hand2")
        self.box.pack(fill="both", expand=True)
        widgets = [self, self.holder, self.box]
        if text:
            lbl = tk.Label(self, text=text, bg=bg, fg=TXT, font=FONT, cursor="hand2", anchor="w", justify="left",
                           pady=0)
            lbl.pack(side="left", padx=(8, 0))
            widgets.append(lbl)
        for w in widgets:
            w.bind("<Button-1>", self._click)
        self.set_size(size or _line_height(FONT))
        self.paint()

    def set_size(self, px):
        """Kareyi px × px yapar; ✓ işareti karenin boyuna göre büyür."""
        px = max(14, int(px))
        self.holder.configure(width=px, height=px)
        self.box.configure(font=("Segoe UI Semibold", -max(9, int(px * 0.62))))

    def paint(self):
        on = bool(self.var.get())
        self.box.configure(text="✓" if on else "", bg=ACC if on else LINE, fg="#ffffff")

    def _click(self, e=None):
        self.var.set(not bool(self.var.get()))
        self.paint()
        if self.cmd:
            self.cmd()


def purple_check(parent, var, cmd, text="", bg=None, size=None):
    return TickCheck(parent, var, cmd, text, bg, size)


class ScrollFrame(tk.Frame if tk else object):
    """İçeriği taşarsa kaydırılabilen alan (fare tekerleği ile)."""

    def __init__(self, parent, bg=None):
        bg = bg or BG
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.sb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.sb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.inner.bind("<Configure>", lambda e: self._fit())
        self.canvas.bind("<Configure>", lambda e: (self.canvas.itemconfigure(self._win, width=e.width), self._fit()))
        self.canvas.scroll_owner = self

    def _fit(self):
        """Kaydırma alanı en az görünür alan kadar: içerik kısaysa yukarı/aşağı kaymaz, üstte boşluk kalmaz."""
        try:
            ch = self.canvas.winfo_height()
            ih = self.inner.winfo_reqheight()
            cw = self.canvas.winfo_width()
            self.canvas.configure(scrollregion=(0, 0, cw, max(ih, ch)))
            if ih <= ch:
                self.canvas.yview_moveto(0)
        except Exception:
            pass

    def can_scroll(self):
        try:
            return self.inner.winfo_reqheight() > self.canvas.winfo_height()
        except Exception:
            return True


class FlowFrame(tk.Frame if tk else object):
    """Düğmeleri yan yana dizer; sığmayanlar alt satıra geçer (pencere daralınca üst üste binmez)."""

    def __init__(self, parent, bg=None, gap=8, equal_height=True):
        bg = bg or CARD
        super().__init__(parent, bg=bg, height=1)
        self.gap = gap
        self.equal_height = equal_height      # True: aynı satırdaki öğeler aynı yükseklikte
        self.flow_width = 0          # DİKKAT: tkinter '_w' adını kendisi kullanır, ona dokunma
        self.bind("<Configure>", self._on_conf)

    _busy = False          # bütün FlowFrame'ler için: yerleşim sırasında iç içe yerleşim başlatılmaz

    def _on_conf(self, e):
        if e.width != self.flow_width:
            self.flow_width = e.width
            self.schedule()          # hemen değil, Tk boşta kalınca (iç içe çağrı / sonsuz döngü olmasın)

    def schedule(self):
        """Yeni eklenen öğelerin boyutu Tk boşta kalınca hesaplanır: yerleşimi o ana ertele."""
        if not getattr(self, "_pending", False):
            self._pending = True
            self.after_idle(self._run_pending)

    def _run_pending(self):
        self._pending = False
        self.relayout()

    def _run_retry(self):
        self._retry = False
        self.relayout()

    def relayout(self):
        if FlowFrame._busy:
            # başka bir yerleşim sürüyor (onun update_idletasks'ı içindeyiz). after_idle KULLANMA: Tk onu aynı
            # update_idletasks içinde hemen tekrar çalıştırır ve arayüz sonsuz döngüde donar. Zamanlayıcı kullan.
            if not getattr(self, "_retry", False):
                self._retry = True
                self.after(15, self._run_retry)
            return
        try:
            if not self.winfo_exists():      # tema değişince eski arayüz silinmiş olabilir
                return
        except Exception:
            return
        FlowFrame._busy = True
        try:
            self._relayout()
        finally:
            FlowFrame._busy = False

    def _relayout(self):
        try:
            self.update_idletasks()          # çocukların gerçek boyutu hesaplansın (yoksa genişlik 1 gelir)
        except Exception:
            pass
        width = self.flow_width or self.winfo_width()
        if width <= 1:                       # henüz ekrana yerleşmedi: kısa aralıkla birkaç kez dene
            self._tries = getattr(self, "_tries", 0) + 1
            if self._tries < 20:
                self.after(50, self.relayout)
            return
        self._tries = 0
        rows, cur, x = [], [], 0
        for w in self.winfo_children():
            ww, hh = w.winfo_reqwidth(), w.winfo_reqheight()
            if x > 0 and x + ww > width:
                rows.append(cur)
                cur, x = [], 0
            cur.append((w, x, ww, hh))
            x += ww + self.gap
        if cur:
            rows.append(cur)
        y = 0
        for row in rows:
            rowh = max(hh for _, _, _, hh in row)
            for w, x, ww, hh in row:
                if self.equal_height:
                    w.place(x=x, y=y, height=rowh)
                else:
                    w.place(x=x, y=y)
            y += rowh + self.gap
        new_h = max(1, y - self.gap if rows else 1)
        if new_h != getattr(self, "_last_h", None):      # aynı yükseklik: tekrar ayarlama (titreme döngüsü olmasın)
            self._last_h = new_h
            self.configure(height=new_h)


def auto_wrap(label, container, margin=20):
    """Etiketin satır genişliğini kapsayıcısına göre ayarlar (taşan yazı alta kayar).
    Kapsayıcı başına TEK bağlantı kurulur; silinmiş etiketler listeden kendiliğinden çıkar. (Eskiden her yeniden
    çizimde yeni bağlantı ekleniyor, silinmiş etiketlere ulaşmaya çalışıp binlerce hata yazıyordu.)"""
    targets = getattr(container, "_wrap_targets", None)
    if targets is None:
        targets = container._wrap_targets = []

        def on_conf(e, c=container):
            alive = []
            for lbl, m in c._wrap_targets:
                try:
                    if lbl.winfo_exists():
                        lbl.configure(wraplength=max(120, e.width - m))
                        alive.append((lbl, m))
                except Exception:
                    pass
            c._wrap_targets[:] = alive

        container.bind("<Configure>", on_conf, add="+")
    targets[:] = [(lbl, m) for lbl, m in targets if lbl is not label]
    targets.append((label, margin))
    try:
        w = container.winfo_width()
        if w > 1:
            label.configure(wraplength=max(120, w - margin))
    except Exception:
        pass


def panel_head_bg():
    """Panel başlığı şeridinin rengi: kart rengine biraz vurgu karışmış hâli (her temada görünür)."""
    return _mixhex(CARD, ACC, 0.22)


def panel_header(parent, title):
    """Panel başlığı: arka planlı şerit ve içinde büyük harfli başlık. Şeride düğme eklenecekse bg=LINE ver."""
    hb = panel_head_bg()
    head = tk.Frame(parent, bg=hb, padx=20, pady=8)
    tk.Label(head, text=title.upper(), bg=hb, fg=TXT, font=FONT_B, anchor="w").pack(side="left")
    return head


def make_card(parent, title, bg=None):
    bg = bg or CARD
    outer = tk.Frame(parent, bg=bg, highlightthickness=1, highlightbackground=LINE)
    outer.head = panel_header(outer, title)          # başlık şeridine düğme eklemek için (bg=LINE)
    outer.head.pack(fill="x")
    inner = tk.Frame(outer, bg=bg, padx=20, pady=14)
    inner.pack(fill="both", expand=True)
    return outer, inner


PRESET_COLORS = ["#ff0000", "#ff4d00", "#ff9900", "#ffd000", "#ffff00", "#aaff00", "#00ff00", "#00ff88",
                 "#00ffd5", "#00ccff", "#0077ff", "#0000ff", "#5500ff", "#8b5cf6", "#aa00ff", "#d946ef",
                 "#ff00cc", "#ff0077", "#ffffff", "#ffd8a8", "#a8d8ff", "#7a7a7a", "#3a2a5a", "#000000"]


def hex_to_tuple(h):
    h = str(h).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class ColorPicker:
    """Koyu temalı renk seçici: doygunluk/parlaklık karesi, ton çubuğu, hazır renkler, HEX ve RGB."""
    SV = 180

    def __init__(self, root, initial=(139, 92, 246), title="Renk seç"):
        self.result = None
        r, g, b = [x / 255 for x in initial]
        self.h, self.s, self.v = colorsys.rgb_to_hsv(r, g, b)
        self.SV = ColorPicker.SV
        self.win = win = tk.Toplevel(root, bg=CARD, padx=22, pady=18)
        win.title(title)
        win.transient(root)
        win.resizable(True, True)
        tk.Label(win, text=title, bg=CARD, fg=TXT, font=("Segoe UI Semibold", 14), anchor="w").pack(fill="x", pady=(0, 12))
        top = tk.Frame(win, bg=CARD)
        top.pack()
        S = self.SV
        self.sv = tk.Canvas(top, width=S, height=S, highlightthickness=0, bg=CARD, cursor="crosshair")
        self.sv.grid(row=0, column=0)
        self.hue = tk.Canvas(top, width=22, height=S, highlightthickness=0, bg=CARD, cursor="hand2")
        self.hue.grid(row=0, column=1, padx=(12, 0))
        right = tk.Frame(top, bg=CARD, width=150, height=S)      # sabit alan: HEX/RGB yazısı boyutu değiştirmez
        right.grid(row=0, column=2, sticky="n", padx=(18, 0))
        right.pack_propagate(False)
        self.right = right
        self.swatch = tk.Label(right, text="", bg="#000000", width=12, height=3, bd=0)
        self.swatch.pack(fill="x")
        tk.Label(right, text="HEX", bg=CARD, fg=MUTED, font=FONT_S, anchor="w").pack(fill="x", pady=(12, 2))
        self.hexvar = tk.StringVar(value="")
        ent = tk.Entry(right, textvariable=self.hexvar, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat",
                       font=FONT_B, width=10, justify="center")
        ent.pack(fill="x", ipady=4)
        ent.bind("<Return>", lambda e: self._from_hex())
        ent.bind("<FocusOut>", lambda e: self._from_hex())
        self.rgb_lbl = tk.Label(right, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", width=16)
        self.rgb_lbl.pack(fill="x", pady=(8, 0))
        tk.Label(win, text="HAZIR RENKLER", bg=CARD, fg=MUTED, font=FONT_S, anchor="w").pack(fill="x", pady=(14, 6))
        grid = tk.Frame(win, bg=CARD)
        grid.pack(anchor="w")
        for i, hx in enumerate(PRESET_COLORS):
            tk.Button(grid, text="", bg=hx, activebackground=hx, width=3, relief="flat", bd=0, cursor="hand2",
                      command=lambda hx=hx: self._set_rgb(hex_to_tuple(hx))).grid(row=i // 12, column=i % 12, padx=2, pady=2, ipady=4)
        btns = tk.Frame(win, bg=CARD)
        btns.pack(fill="x", pady=(16, 0))
        flat_button(btns, "Tamam", self._ok, bg=SUCCESS).pack(side="right")
        flat_button(btns, "Vazgeç", win.destroy, bg=DANGER).pack(side="right", padx=8)
        self._make_images()
        for ev in ("<Button-1>", "<B1-Motion>"):
            self.sv.bind(ev, self._on_sv)
            self.hue.bind(ev, self._on_hue)
        self._refresh()
        self._base = None
        self._resize_job = None
        win.bind("<Configure>", self._on_win_configure)
        win.grab_set()

    def _make_images(self):
        S = self.SV
        self.sv.delete("all")
        self.hue.delete("all")
        self._hue_img = tk.PhotoImage(width=22, height=S)
        rows = []
        for y in range(S):
            rr, gg, bb = colorsys.hsv_to_rgb(y / (S - 1), 1, 1)
            hx = "#%02x%02x%02x" % (int(rr * 255), int(gg * 255), int(bb * 255))
            rows.append("{" + " ".join([hx] * 22) + "}")
        self._hue_img.put(" ".join(rows))
        self.hue.create_image(0, 0, image=self._hue_img, anchor="nw")
        self._sv_img = tk.PhotoImage(width=S, height=S)
        self.sv.create_image(0, 0, image=self._sv_img, anchor="nw")
        self._sv_mark = self.sv.create_oval(0, 0, 0, 0, outline="#ffffff", width=2)
        self._hue_mark = self.hue.create_rectangle(0, 0, 22, 0, outline="#ffffff", width=2)
        self._drawn_h = None

    def _on_win_configure(self, e):
        if e.widget is not self.win:
            return
        if self._base is None:                     # ilk açılış boyutu = %100
            self._base = (max(1, e.width), max(1, e.height))
            return
        if self._resize_job is not None:
            try:
                self.win.after_cancel(self._resize_job)
            except Exception:
                pass
        self._resize_job = self.win.after(120, lambda: self.resize_to(e.width, e.height))

    def resize_to(self, w, h):
        """Pencere boyutu değişince renk alanı oranlı büyür / küçülür; HEX alanı sabit kalır."""
        self._resize_job = None
        try:
            if not self.win.winfo_exists():        # pencere bu arada kapandıysa
                return
        except Exception:
            return
        bw, bh = self._base or (w, h)
        k = min(w / bw, h / bh)
        S = int(max(120, min(520, ColorPicker.SV * k)))
        if S == self.SV:
            return
        self.SV = S
        self.sv.configure(width=S, height=S)
        self.hue.configure(height=S)
        self.right.configure(height=S)
        self._make_images()
        self._refresh()

    def _render_sv(self):
        S = self.SV
        rows = []
        for y in range(S):
            v = 1 - y / (S - 1)
            row = []
            for x in range(0, S, 2):
                rr, gg, bb = colorsys.hsv_to_rgb(self.h, x / (S - 1), v)
                hx = "#%02x%02x%02x" % (int(rr * 255), int(gg * 255), int(bb * 255))
                row.append(hx)
                row.append(hx)
            rows.append("{" + " ".join(row[:S]) + "}")
        self._sv_img.put(" ".join(rows))
        self._drawn_h = self.h

    def _refresh(self):
        S = self.SV
        if self._drawn_h != self.h:
            self._render_sv()
        x, y = self.s * (S - 1), (1 - self.v) * (S - 1)
        self.sv.coords(self._sv_mark, x - 6, y - 6, x + 6, y + 6)
        hy = self.h * (S - 1)
        self.hue.coords(self._hue_mark, 1, hy - 2, 21, hy + 2)
        rgb = self.rgb()
        self.swatch.configure(bg=to_hex(rgb))
        self.hexvar.set(to_hex(rgb).upper())
        self.rgb_lbl.configure(text=f"R {rgb[0]}   G {rgb[1]}   B {rgb[2]}")

    def rgb(self):
        rr, gg, bb = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        return (int(round(rr * 255)), int(round(gg * 255)), int(round(bb * 255)))

    def _set_rgb(self, rgb):
        self.h, self.s, self.v = colorsys.rgb_to_hsv(*[c / 255 for c in rgb])
        self._refresh()

    def _on_sv(self, e):
        S = self.SV
        self.s = max(0.0, min(1.0, e.x / (S - 1)))
        self.v = max(0.0, min(1.0, 1 - e.y / (S - 1)))
        self._refresh()

    def _on_hue(self, e):
        self.h = max(0.0, min(0.999, e.y / (self.SV - 1)))
        self._refresh()

    def _from_hex(self):
        try:
            self._set_rgb(hex_to_tuple(self.hexvar.get()))
        except ValueError:
            self._refresh()

    def _ok(self):
        self._from_hex()
        self.result = self.rgb()
        self.win.destroy()


def pick_color(root, initial=(139, 92, 246), title="Renk seç"):
    """Koyu renk seçiciyi açar, seçilen (r, g, b) ya da vazgeçilirse None döner."""
    p = ColorPicker(root, initial, title)
    root.wait_window(p.win)
    return p.result


def ask_text(root, title, prompt, initial=""):
    """Koyu temalı tek satırlık metin sorusu. Vazgeçilirse None."""
    res = {"v": None}
    win = tk.Toplevel(root, bg=CARD, padx=24, pady=20)
    win.title(title)
    win.transient(root)
    win.resizable(False, False)
    tk.Label(win, text=prompt, bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left").pack(fill="x")
    var = tk.StringVar(value=initial)
    ent = tk.Entry(win, textvariable=var, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT, width=36)
    ent.pack(fill="x", pady=10, ipady=6)
    ent.focus_set()

    def ok(e=None):
        res["v"] = str(var.get() or "").strip() or None
        win.destroy()

    ent.bind("<Return>", ok)
    btns = tk.Frame(win, bg=CARD)
    btns.pack(fill="x")
    flat_button(btns, "Kaydet", ok, bg=SUCCESS).pack(side="right")
    flat_button(btns, "Vazgeç", win.destroy, bg=DANGER).pack(side="right", padx=8)
    win.grab_set()
    root.wait_window(win)
    return res["v"]


class PaletteEditor(tk.Frame if tk else object):
    """Renk paleti düzenleyici. Her renk yan yana eşit kareler: ⠿ sürükle - ✓ seç - renk - ✕ sil
    (tick=False ise seç karesi yok). ＋ ekle, ⟲ sıfırla (tek beyaz renk).
    items = [{"rgb": (r,g,b), "on": bool}] listesi yerinde değiştirilir."""
    SQ = 34          # karelerin kenarı (px)

    def __init__(self, parent, root, items, on_change=None, bg=None, max_items=16, tick=True,
                 add_text="＋  Renk ekle", title="Rengi değiştir", reset=True, buttons_below=False):
        bg = bg or CARD
        super().__init__(parent, bg=bg)
        self.root_win, self.items, self.on_change, self.max_items = root, items, on_change, max_items
        self.tick, self.add_text, self.title, self.reset_btn = tick, add_text, title, reset
        self.flow = FlowFrame(self, bg=bg, equal_height=True)
        self.flow.pack(fill="x")
        self.tiles = []
        self._drag_from = None
        self.below = None
        if buttons_below:              # ekle / sıfırla renklerin altında sabit satırda (renk eklenince kaymaz)
            self.below = tk.Frame(self, bg=bg)
            self.below.pack(fill="x", pady=(6, 0))
            self.add_tile = self._button_tile(self.below, self.add_text, self._add, SUCCESS)
            self.add_tile.pack(side="left", padx=(0, 6))
            if self.reset_btn:
                self._button_tile(self.below, "⟲  Sıfırla", self.reset, DANGER).pack(side="left")
        self.render()

    def _button_tile(self, parent, text, cmd, bg):
        """Renk karesiyle aynı yükseklikte düğme: renklerin durduğu çerçeveyle aynı çerçevenin içinde."""
        tile = tk.Frame(parent, bg=CARD2, padx=6, pady=6, highlightthickness=2, highlightbackground=CARD2)
        try:
            import tkinter.font as tkfont
            w = tkfont.Font(font=FONT_B).measure(text) + 2 * BUTTON_SIZES["normal"][0] + 2 * BUTTON_OUTLINE
        except Exception:
            w = 8 * len(text) + 40
        hold = tk.Frame(tile, bg=CARD2, width=w, height=self.SQ)
        hold.pack_propagate(False)
        hold.pack()
        b = flat_button(hold, text, cmd, bg=bg, pady=0)
        b.pack(fill="both", expand=True)
        tile.button = b
        return tile

    def set_items(self, items):
        self.items = items
        self.render()

    def _changed(self, rerender=True):
        if not any(p["on"] for p in self.items) and self.items:
            self.items[0]["on"] = True
            rerender = True
        if self.on_change:
            self.on_change()
        if rerender:
            self.render()

    def _square(self, tile, bg):
        """Sabit boyutlu kare yuva (içine konan parça kareyi doldurur)."""
        sq = tk.Frame(tile, bg=bg, width=self.SQ, height=self.SQ)
        sq.pack_propagate(False)
        sq.pack(side="left", padx=(0, 4))
        return sq

    def render(self):
        for w in self.flow.winfo_children():
            w.destroy()
        self.tiles = []
        for i, p in enumerate(self.items):
            tile = tk.Frame(self.flow, bg=CARD2, padx=6, pady=6, highlightthickness=2, highlightbackground=CARD2)
            handle = tk.Label(self._square(tile, LINE), text="⠿", bg=LINE, fg=TXT, font=("Segoe UI Semibold", 13),
                              cursor="fleur")
            handle.pack(fill="both", expand=True)
            handle.bind("<Button-1>", lambda e, i=i: self._drag_start(i))
            handle.bind("<B1-Motion>", self._drag_move)
            handle.bind("<ButtonRelease-1>", self._drag_end)
            if self.tick:
                var = tk.BooleanVar(value=p["on"])
                TickCheck(self._square(tile, CARD2), var, lambda i=i, v=var: self._toggle(i, v.get()), bg=CARD2,
                          size=self.SQ).pack(fill="both", expand=True)
            hx = to_hex(p["rgb"])
            tk.Button(self._square(tile, hx), text="", bg=hx, activebackground=hx, relief="flat", bd=0,
                      cursor="hand2", highlightthickness=0,
                      command=lambda i=i: self._pick(i)).pack(fill="both", expand=True)
            last = self._square(tile, CARD2)
            last.pack_configure(padx=0)
            if len(self.items) > 1:
                flat_button(last, "✕", lambda i=i: self.remove(i), bg=DANGER, size="small").pack(fill="both",
                                                                                              expand=True)
            self.tiles.append(tile)
        if self.below is not None:
            self.add_tile.button.configure(state="normal" if len(self.items) < self.max_items else "disabled")
        else:
            if len(self.items) < self.max_items:
                self._button_tile(self.flow, self.add_text, self._add, SUCCESS)
            if self.reset_btn:
                self._button_tile(self.flow, "⟲  Sıfırla", self.reset, DANGER)
        self.flow.schedule()

    def reset(self):
        """Paleti tek renge (beyaz) indirir."""
        self.items[:] = [{"rgb": (255, 255, 255), "on": True}]
        self._changed()

    # --- düzenleme ---
    def _toggle(self, i, on):
        if i < len(self.items):
            self.items[i]["on"] = bool(on)
            self._changed(rerender=False)

    def _pick(self, i):
        res = pick_color(self.root_win, self.items[i]["rgb"], self.title)
        if res:
            self.items[i]["rgb"] = tuple(res)
            self._changed()

    def _add(self):
        res = pick_color(self.root_win, (139, 92, 246), "Yeni renk")
        if res:
            self.items.append({"rgb": tuple(res), "on": True})
            self._changed()

    def remove(self, i):
        if len(self.items) > 1 and i < len(self.items):
            del self.items[i]
            self._changed()

    def move(self, src, dst):
        """src sıradaki rengi dst sırasına taşır."""
        n = len(self.items)
        if not (0 <= src < n) or src == dst:
            return
        dst = max(0, min(n - 1, dst))
        item = self.items.pop(src)
        self.items.insert(dst, item)
        self._changed()

    # --- sürükle bırak ---
    def _tile_at(self, x_root, y_root):
        try:
            w = self.winfo_containing(x_root, y_root)
        except Exception:
            w = None
        while w is not None:
            if w in self.tiles:
                return self.tiles.index(w)
            w = getattr(w, "master", None)
        return None

    def _drag_start(self, i):
        self._drag_from = i
        self._mark(None)

    def _mark(self, idx):
        for k, t in enumerate(self.tiles):
            col = ACC if k == idx else (ACC_H if k == self._drag_from else CARD2)
            try:
                t.configure(highlightbackground=col)
            except Exception:
                pass

    def _drag_move(self, e):
        if self._drag_from is not None:
            self._mark(self._tile_at(e.x_root, e.y_root))

    def _drag_end(self, e):
        src, self._drag_from = self._drag_from, None
        dst = self._tile_at(e.x_root, e.y_root)
        self._mark(None)
        if src is not None and dst is not None and dst != src:
            self.move(src, dst)

"""Arayüz parçacıkları: flat_button / set_button_bg (tek düğme biçimi), make_card, ModernScale, TickCheck, ScrollFrame, FlowFrame,
auto_wrap, ColorPicker / pick_color, ask_text, PaletteEditor.

Bağlı olduğu modüller: ayarlar, tema
"""

import colorsys

try:
    import tkinter as tk
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import to_hex
from . import tema as _tema
from .tema import _mixhex, ACC, ACC_H, BG, CARD, CARD2, DANGER, SUCCESS, FONT, FONT_B, FONT_S, LINE, MUTED, TXT


# Düğme boyutları (yatay, dikey iç boşluk). Bütün sayfalar bunları kullanır; tek tek padx/pady verilmez.
BUTTON_SIZES = {"normal": (14, 6), "small": (10, 4), "menu": (18, 10)}
SLIDER_LENGTH = 240          # bütün kaydırıcıların uzunluğu


def _button_fg(bg, muted=False):
    """Yazı rengi zeminden çıkar: vurgu / kızıl / yeşil zeminde beyaz, diğerlerinde tema yazı rengi."""
    if bg in (ACC, DANGER, SUCCESS):
        return "#ffffff"
    return MUTED if muted else TXT


def _button_hover(bg):
    """Üzerine gelince bir ton açık (temanın 'hover' yüzdesi kadar)."""
    k = _tema.HOVER_PCT / 100
    if bg == ACC:
        return _mixhex(ACC, ACC_H, min(1.0, k / 0.18)) if k else ACC
    if bg in (DANGER, SUCCESS):
        return _mixhex(bg, "#ffffff", k)
    if bg == LINE:
        return _mixhex(LINE, ACC, min(1.0, k * 2))
    if bg == CARD:
        return _mixhex(CARD, CARD2, min(1.0, k / 0.18))
    if bg == CARD2:
        return _mixhex(CARD2, LINE, min(1.0, k / 0.18))
    return _mixhex(bg, "#ffffff", k)


def _button_press(bg):
    """Tıklanınca kısa bir an koyulaşır (temanın 'press' yüzdesi)."""
    return _mixhex(bg, "#000000", _tema.PRESS_PCT / 100)


def _button_outline(bg):
    """Düğmenin dış çizgisi: zeminden belirgin biçimde açık; düğmenin sınırı her zeminde görünür."""
    if bg in (ACC, DANGER, SUCCESS):
        return _mixhex(bg, "#ffffff", 0.35)
    return _mixhex(bg, ACC_H, 0.55)


def fade_bg(w, target, ms=None, attr="bg"):
    """Rengi yumuşak geçişle değiştirir (temanın animasyon süresi; 0 ise hemen)."""
    ms = _tema.ANIM_MS if ms is None else ms
    job = getattr(w, "_fade_job", None)
    if job:
        try:
            w.after_cancel(job)
        except Exception:
            pass
    w._fade_job = None
    try:
        start = str(w.cget(attr))
    except Exception:
        start = ""
    if ms <= 0 or len(start) != 7 or not start.startswith("#") or not str(target).startswith("#"):
        w.configure(**{attr: target})
        return
    steps = max(2, int(ms // 16))

    def step(i):
        try:
            if not w.winfo_exists():
                return
            w.configure(**{attr: target if i >= steps else _mixhex(start, target, i / steps)})
            w._fade_job = w.after(16, lambda: step(i + 1)) if i < steps else None
        except Exception:
            pass
    step(1)


class _BoxButton(tk.Button if tk else object):
    """Dış çerçevesi ayrı bir kutu (Frame) olan düğme: Windows'ta tk.Button'ın kendi çerçevesi (highlight)
    görünmüyor, bu yüzden düğme çerçeve renginde bir kutunun içinde durur. pack / grid / place kutuya gider."""

    def destroy(self):
        box = self.__dict__.pop("_box", None)
        super().destroy()
        try:
            if box is not None and box.winfo_exists():
                box.destroy()
        except Exception:
            pass


def _to_box(name):
    def f(self, *a, **k):
        box = self.__dict__.get("_box")
        if box is not None:
            return getattr(box, name)(*a, **k)
        return getattr(tk.Button, name)(self, *a, **k)
    return f


if tk:
    for _n in ("pack", "grid", "place", "pack_forget", "grid_forget", "place_forget", "grid_remove", "pack_configure",
               "grid_configure", "place_configure", "lift", "tkraise", "lower"):
        setattr(_BoxButton, _n, _to_box(_n))


def flat_button(parent, text, cmd, bg=None, size="normal", muted=False, hover=None, fg=None, outline=None, **kw):
    """Uygulamanın tek düğmesi. bg verilmezse vurgu renginde ana düğme; bg=CARD2 ikincil düğme;
    bg=DANGER sil / vazgeç / gizle / kapat, bg=SUCCESS kaydet / onayla / uygula.
    Yazı ve üzerine gelince rengi zeminden çıkar (fg / hover / outline yalnızca tema önizlemesi gibi özel yerler için).
    Çerçeve kalınlığı ve üzerine gelme / tıklama animasyonu temadan gelir (tema.OUTLINE_PX, ANIM_MS, HOVER_PCT,
    PRESS_PCT). Dönen düğmenin pack / grid / place çağrıları çerçeve kutusuna uygulanır."""
    bg = bg or ACC
    padx, pady = BUTTON_SIZES[size]
    px = 0 if size == "menu" else _tema.OUTLINE_PX
    box = tk.Frame(parent, bg=outline or _button_outline(bg), padx=px, pady=px)
    opts = {"padx": padx, "pady": pady}
    opts.update({k: v for k, v in kw.items() if k not in ("highlightthickness", "highlightbackground", "highlightcolor")})
    fgc = fg or _button_fg(bg, muted)
    b = _BoxButton(box, text=text, command=cmd, bg=bg, fg=fgc, activebackground=_button_press(bg),
                   activeforeground=fgc, relief="flat", bd=0, font=FONT_B, cursor="hand2", highlightthickness=0,
                   **opts)
    tk.Button.pack(b, fill="both", expand=True)
    b.__dict__["_box"] = box
    b.base_bg, b.hover_bg, b.fixed_fg, b.muted, b.fixed_outline = bg, hover, fg, muted, outline
    b.bind("<Enter>", lambda e: fade_bg(b, b.hover_bg or _button_hover(b.base_bg)))
    b.bind("<Leave>", lambda e: fade_bg(b, b.base_bg))
    b.bind("<ButtonPress-1>", lambda e: fade_bg(b, _button_press(b.base_bg), ms=0), add="+")
    b.bind("<ButtonRelease-1>", lambda e: fade_bg(b, b.hover_bg or _button_hover(b.base_bg)), add="+")
    return b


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
    b.configure(fg=fg, activebackground=_button_press(bg), activeforeground=fg)
    fade_bg(b, bg)                                    # seçili / seçili değil geçişi de yumuşak
    box = b.__dict__.get("_box")
    if box is not None and not getattr(b, "fixed_outline", None):
        fade_bg(box, _button_outline(bg))


class ModernScale(tk.Canvas if tk else object):
    """Tuval tabanlı kaydırıcı: tema renginde ray, vurgu renginde dolu kısım, her temada görünen BEYAZ tutamak."""
    PAD, H = 0, 26          # PAD 0: ray üstündeki yazının en solundan başlar (12.4)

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
        # ray; dolu kısım tutamağın sağ kenarına kadar gider, tutamak dolu kısmın İÇİNDE durur
        # (en büyük değerde de rayın sonunu geçmez: rayla tek parça görünür)
        self.create_rectangle(p, y - th, w - p - 1, y + th, fill=CARD2, outline=LINE)
        self.create_rectangle(p + 1, y - th + 1, x + hw + 1, y + th - 1, fill=on_col, outline="")
        self.create_rectangle(x - hw + 1, y - th + 3, x + hw - 1, y + th - 3, fill="#ffffff" if self.enabled else MUTED,
                              outline="")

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


def draw_tick(cv, x, y, size, color="#ffffff", tags=()):
    """Çizgiyle onay işareti (yazı tipindeki ✓ yerine): her boyda keskin, yuvarlak uçlu, kalın."""
    pts = [(0.24, 0.53), (0.43, 0.71), (0.77, 0.31)]
    w = max(2.0, size * 0.13)
    return cv.create_line(*[c for px, py in pts for c in (x + px * size, y + py * size)], fill=color, width=w,
                          capstyle="round", joinstyle="round", tags=tags)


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
        self.box = tk.Canvas(self.holder, bd=0, highlightthickness=0, cursor="hand2", bg=LINE)
        self.box.pack(fill="both", expand=True)
        self.box.bind("<Configure>", lambda e: self.paint())
        self.px, self.on = 20, False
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
        self.px = max(14, int(px))
        self.holder.configure(width=self.px, height=self.px)
        self.paint()

    def paint(self, anim=False):
        self.on = on = bool(self.var.get())
        if anim:
            fade_bg(self.box, ACC if on else LINE)       # açma / kapama: renk yumuşak geçer
        else:
            self.box.configure(bg=ACC if on else LINE)
        self.box.delete("all")
        if on:
            draw_tick(self.box, 0, 0, self.px)

    def _click(self, e=None):
        self.var.set(not bool(self.var.get()))
        self.paint(anim=True)
        if self.cmd:
            self.cmd()


def purple_check(parent, var, cmd, text="", bg=None, size=None):
    return TickCheck(parent, var, cmd, text, bg, size)


class ModernScrollbar(tk.Canvas if tk else object):
    """İnce, temaya uyan dikey kaydırma çubuğu (ttk çubuğunun ortasındaki farklı renkli tutamak yok).
    ttk.Scrollbar ile aynı kullanım: command=widget.yview, widget'a yscrollcommand=sb.set."""

    W = 10

    def __init__(self, parent, command=None, bg=None):
        super().__init__(parent, width=self.W, bg=bg or BG, highlightthickness=0, bd=0)
        self.command, self.first, self.last, self.hover, self._grab = command, 0.0, 1.0, False, None
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", lambda e: setattr(self, "_grab", None))

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self._draw()

    def _set_hover(self, on):
        self.hover = on
        self._draw()

    def _h(self):
        try:
            return max(1, self.winfo_height())
        except Exception:
            return 1

    def _draw(self):
        try:
            self.delete("all")
        except Exception:
            return
        if self.last - self.first >= 0.999:          # her şey görünüyor: yalnızca ince ray
            self.create_rectangle(4, 0, self.W - 4, self._h(), fill=LINE, outline="")
            return
        h = self._h()
        y0, y1 = self.first * h, max(self.first * h + 24, self.last * h)
        self.create_rectangle(4, 0, self.W - 4, h, fill=LINE, outline="")
        self.create_rectangle(1, y0, self.W - 1, min(h, y1), fill=ACC if self.hover or self._grab is not None else
                              _mixhex(LINE, ACC, 0.55), outline="")

    def _press(self, e):
        h = self._h()
        if self.first * h <= e.y <= self.last * h:
            self._grab = e.y / h - self.first
        elif self.command:
            self.command("scroll", -1 if e.y < self.first * h else 1, "pages")
        self._draw()

    def _drag(self, e):
        if self._grab is not None and self.command:
            self.command("moveto", max(0.0, e.y / self._h() - self._grab))


class ScrollFrame(tk.Frame if tk else object):
    """İçeriği taşarsa kaydırılabilen alan (fare tekerleği ile). Kaydırma çubuğu yalnızca içerik taşınca görünür.
    fill=True: içerik kısaysa iç alan görünür yüksekliğe uzar (ağırlıklı satırdaki kart alta kadar iner,
    Önizleme'nin Modlar sekmesi gibi). Hangi satırın uzayacağını sayfa inner.rowconfigure(..., weight=1) ile seçer."""

    def __init__(self, parent, bg=None, fill=False):
        bg = bg or BG
        super().__init__(parent, bg=bg)
        self.fill = fill
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.sb = ModernScrollbar(self, command=self.canvas.yview, bg=bg)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.sb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.sb.grid(row=0, column=1, sticky="ns")
        self.sb.grid_remove()                     # taşma olunca _fit gösterir
        self._sb_on = False
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.inner.bind("<Configure>", lambda e: self._fit())
        self.canvas.bind("<Configure>", lambda e: (self.canvas.itemconfigure(self._win, width=e.width), self._fit()))
        self.canvas.scroll_owner = self

    def _fit(self):
        """Kaydırma alanı en az görünür alan kadar: içerik kısaysa yukarı/aşağı kaymaz, üstte boşluk kalmaz.
        Çubuk yalnızca taşınca görünür; o anki genişliğe göre karar verildiği için gidip gelmez
        (çubuk açılınca alan daralır, içerik uzar, yine taşar; kapanınca genişler, yine sığar)."""
        try:
            ch = self.canvas.winfo_height()
            ih = self.inner.winfo_reqheight()
            cw = self.canvas.winfo_width()
            over = ih > ch > 1
            if over != self._sb_on:
                self._sb_on = over
                if over:
                    self.sb.grid()
                else:
                    self.sb.grid_remove()
            if self.fill:
                self.canvas.itemconfigure(self._win, height=max(ih, ch))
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


def auto_wrap(label, container, margin=44):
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


def modal(win):
    """Pencereyi kalıcı (modal) yapar, öne getirir. Kapanınca yakalamayı (grab) açıldığı andaki pencereye geri
    verir: iç içe pencerelerde (mod düzenleyici → renk seçici) alttaki pencere kilitsiz kalmaz."""
    try:
        prev = win.grab_current()
    except Exception:
        prev = None
    for f in ("lift", "focus_set"):
        try:
            getattr(win, f)()
        except Exception:
            pass
    win.grab_set()

    def restore(e=None):
        if e is not None and getattr(e, "widget", win) is not win:
            return
        try:
            if prev is not None and prev is not win and prev.winfo_exists():
                prev.grab_set()
        except Exception:
            pass

    try:
        win.bind("<Destroy>", restore, add="+")
    except Exception:
        pass
    return win


class ButtonGrid(tk.Frame if tk else object):
    """Düğmeleri eşit genişlikte sütunlara dizer (ör. her satırda iki). Düğme bu çerçeveye flat_button ile
    yaratılır, sonra add(düğme, span) ile yerleştirilir; span sütun kadar yer kaplar."""

    def __init__(self, parent, cols=2, bg=None, gap=8):
        super().__init__(parent, bg=bg or CARD)
        self.cols, self.gap, self.n = cols, gap, 0
        for c in range(cols):
            self.columnconfigure(c, weight=1, uniform="esit")

    def add(self, b, span=1):
        r, c = divmod(self.n, self.cols)
        if c + span > self.cols:
            r, c = r + 1, 0
        g = self.gap // 2
        b.grid(row=r, column=c, columnspan=span, sticky="ew", padx=(0 if c == 0 else g, 0 if c + span == self.cols else g),
               pady=(0 if r == 0 else self.gap, 0))
        self.n = r * self.cols + c + span
        return b

    def schedule(self):
        """FlowFrame ile aynı arayüz (yeniden dizme gerekmez)."""


def tab_panel(parent, tabs, on_select, width=360):
    """Sekmeli yan panel: sekme düğmeleri panelin başlık şeridinde, eşit genişlikte; içerik altta.
    Döndürür: (panel, şerit, gövde, {anahtar: düğme}). Gövdede sekmeler row=0, column=0 hücresinde üst üste durur."""
    panel = tk.Frame(parent, bg=BG, width=width, highlightthickness=1, highlightbackground=LINE)
    panel.grid_propagate(False)
    panel.columnconfigure(0, weight=1)
    panel.rowconfigure(1, weight=1)
    hb = panel_head_bg()
    strip = ButtonGrid(panel, cols=len(tabs), bg=hb, gap=6)
    strip.configure(padx=10, pady=10)
    strip.grid(row=0, column=0, sticky="ew")
    btns = {}
    for key, text in tabs:
        btns[key] = strip.add(flat_button(strip, text, lambda k=key: on_select(k), bg=CARD2, size="small"))
    body = tk.Frame(panel, bg=BG)              # içerik panele tam oturur (iç boşluk yok)
    body.grid(row=1, column=0, sticky="nsew")
    body.columnconfigure(0, weight=1)
    body.rowconfigure(0, weight=1)
    return panel, strip, body, btns


def popup_menu(root, items, x, y):
    """Sağ tuş menüsü. items: (yazı, komut) | (yazı, [alt öğeler]) | None (ayraç). Komut None ise soluk.
    Menü temanın renklerini kullanır; tk.Menu yoksa (testler) yalnızca öğeleri döndürür."""
    if not tk or not hasattr(tk, "Menu"):
        return items

    def build(parent, its):
        m = tk.Menu(parent, tearoff=0, bg=CARD, fg=TXT, activebackground=ACC, activeforeground="#ffffff",
                    disabledforeground=MUTED, font=FONT, bd=1, relief="flat")
        for it in its:
            if it is None:
                m.add_separator()
            elif isinstance(it[1], (list, tuple)):
                m.add_cascade(label=it[0], menu=build(m, it[1]))
            else:
                m.add_command(label=it[0], command=it[1], state="normal" if it[1] else "disabled")
        return m

    menu = build(root, items)
    try:
        menu.tk_popup(x, y)
    finally:
        menu.grab_release()
    return items


def panel_head_bg():
    """Panel başlığı şeridinin rengi: kart rengine biraz vurgu karışmış hâli (her temada görünür)."""
    return _mixhex(CARD, ACC, 0.22)


def tr_upper(text):
    """Türkçe büyük harf: i → İ, ı → I ("Gizli cihazlar" → "GİZLİ CİHAZLAR"; str.upper() "GIZLI" yapar)."""
    return str(text).replace("i", "İ").replace("ı", "I").upper()


def panel_header(parent, title):
    """Panel başlığı: arka planlı şerit ve içinde büyük harfli başlık. Şeride düğme eklenecekse bg=LINE ver."""
    hb = panel_head_bg()
    head = tk.Frame(parent, bg=hb, padx=20, pady=8)
    tk.Label(head, text=tr_upper(title), bg=hb, fg=TXT, font=FONT_B, anchor="w").pack(side="left")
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
    PAD = 7                                        # kare çevresindeki pay: halka köşede de tam görünür, köşeye tıklanır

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
        S, P = self.SV, self.PAD
        self.sv = tk.Canvas(top, width=S + 2 * P, height=S + 2 * P, highlightthickness=0, bg=CARD, cursor="crosshair")
        self.sv.grid(row=0, column=0)
        self.hue = tk.Canvas(top, width=22, height=S, highlightthickness=0, bg=CARD, cursor="hand2")
        self.hue.grid(row=0, column=1, padx=(12 - P, 0))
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
        win.update_idletasks()
        self._base = (win.winfo_reqwidth(), win.winfo_reqheight())     # %100 = içeriğin istediği boyut
        self._resize_job = None
        win.bind("<Configure>", self._on_win_configure)
        modal(win)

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
        self.sv.create_image(self.PAD, self.PAD, image=self._sv_img, anchor="nw")
        self._sv_mark = self.sv.create_oval(0, 0, 0, 0, outline="#ffffff", width=2)
        self._hue_mark = self.hue.create_rectangle(0, 0, 22, 0, outline="#ffffff", width=2)
        self._drawn_h = None

    def _on_win_configure(self, e):
        if e.widget is not self.win:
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
        # Oran değil piksel farkı: kare büyüyünce pencere de aynı kadar büyür, yani kendi kendini büyütmez.
        bw, bh = self._base
        S = int(max(120, min(520, ColorPicker.SV + min(w - bw, h - bh))))
        if S == self.SV:
            return
        self.SV = S
        self.sv.configure(width=S + 2 * self.PAD, height=S + 2 * self.PAD)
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
        x, y = self.s * (S - 1) + self.PAD, (1 - self.v) * (S - 1) + self.PAD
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
        h, sat, v = colorsys.rgb_to_hsv(*[c / 255 for c in rgb])
        if sat > 1e-6 and v > 1e-6:          # gri / siyahta ton yoktur: önceki ton korunur (kırmızıya atlamaz)
            self.h = h
        self.s, self.v = sat, v
        self._refresh()

    def _on_sv(self, e):
        """Fare karenin dışına çıksa da seçim kenarda kalır (değerler 0..1 arasına sıkıştırılır)."""
        S = self.SV
        self.s = max(0.0, min(1.0, (e.x - self.PAD) / (S - 1)))
        self.v = max(0.0, min(1.0, 1 - (e.y - self.PAD) / (S - 1)))
        self._refresh()
        return "break"

    def _on_hue(self, e):
        self.h = max(0.0, min(0.999, e.y / (self.SV - 1)))
        self._refresh()
        return "break"

    def _from_hex(self):
        """HEX kutusu. Yalnızca yazı ELLE değiştirildiyse uygulanır: eskiden kutu odağı kaybedince (fare karenin
        dışına çıkınca da) renk HEX'ten geri hesaplanıyor, ton / doygunluk kayıp seçim 'saçmalıyordu' (12.8)."""
        try:
            rgb = hex_to_tuple(self.hexvar.get())
        except ValueError:
            self._refresh()
            return
        if rgb != self.rgb():
            self._set_rgb(rgb)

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
    modal(win)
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
            w = tkfont.Font(font=FONT_B).measure(text) + 2 * BUTTON_SIZES["normal"][0] + 2 * _tema.OUTLINE_PX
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

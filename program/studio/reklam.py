"""Reklam alanları (Project Ads hazırlığı, şimdilik yalnızca TEST): Sistem > Geliştirici > "Reklam alanlarını göster"
açıkken kenar menüde ve sayfa başlığının altında örnek reklam kartları görünür. Gerçek reklamlar ileride
GitHub'daki bir JSON'dan gelecek; destekçi anahtarı (license_key) varsa gizlenecek. Kart biçimi aynı kalır:
{"title", "text", "image" (isteğe bağlı), "link"}. Açılır pencere ve izleme YOK.

Bağlı olduğu modüller: parcaciklar, tema
"""

import webbrowser

try:
    import tkinter as tk
except ImportError:  # sadece efekt testleri için
    tk = None

from .tema import CARD2, FONT, FONT_B, FONT_S, LINE, MUTED, TXT
from .parcaciklar import auto_wrap, flat_button

TEST_ADS = [
    {"title": "Örnek reklam: geniş alan", "text": "Bu bir deneme kartıdır. Canlı reklamlar burada, sayfanın "
     "altında görünecek.", "image": "", "link": "https://github.com/ibrahim0280dursun-sketch/rgb-studio"},
    {"title": "Örnek reklam: menü", "text": "Kenar menüdeki küçük alan.", "image": "",
     "link": "https://github.com/ibrahim0280dursun-sketch/rgb-studio"},
]


def ads_enabled(settings):
    """Şimdilik yalnızca geliştirici testi; ileride destekçi anahtarı varsa da kapalı olacak."""
    return bool(settings.get("dev_ads")) and not settings.get("license_key")


def ad_card(parent, ad, wide=True, bg=None):
    """Sabit reklam kartı: 'REKLAM' etiketi, başlık, kısa yazı, bağlantı düğmesi."""
    bg = bg or CARD2
    card = tk.Frame(parent, bg=bg, highlightthickness=1, highlightbackground=LINE, padx=14, pady=10)
    top = tk.Frame(card, bg=bg)
    top.pack(fill="x")
    tk.Label(top, text="REKLAM · TEST", bg=LINE, fg=MUTED, font=FONT_S, padx=6).pack(side="left")
    title = tk.Label(top if wide else card, text=ad.get("title", ""), bg=bg, fg=TXT, font=FONT_B, anchor="w",
                     justify="left")
    if wide:
        title.pack(side="left", padx=(8, 0))
    else:                                       # dar alanda başlık kendi satırında
        title.pack(fill="x", pady=(6, 0))
        auto_wrap(title, card, margin=30)
    body = tk.Frame(card, bg=bg)
    body.pack(fill="x", pady=(6, 0))
    txt = tk.Label(body, text=ad.get("text", ""), bg=bg, fg=MUTED, font=FONT, anchor="w", justify="left")
    if wide:
        flat_button(body, "Aç", lambda: _open(ad), size="small").pack(side="right", padx=(10, 0))
        txt.pack(side="left", fill="x", expand=True)
    else:
        txt.pack(fill="x")
        flat_button(body, "Aç", lambda: _open(ad), size="small").pack(anchor="w", pady=(6, 0))
    auto_wrap(txt, card, margin=120 if wide else 30)
    return card


def _open(ad):
    if ad.get("link"):
        try:
            webbrowser.open(ad["link"])
        except Exception:
            pass


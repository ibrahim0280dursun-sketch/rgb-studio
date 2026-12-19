"""Reklam alanları (Project Ads hazırlığı, şimdilik yalnızca TEST): Sistem > Geliştirici > "Reklam alanlarını göster"
açıkken kenar menüde ve sayfa başlığının altında örnek reklam kartları görünür. Gerçek reklamlar ileride
GitHub'daki bir JSON'dan gelecek; destekçi anahtarı (license_key) varsa gizlenecek. Kart biçimi aynı kalır:
{"title", "text", "image" (isteğe bağlı), "link"}. Açılır pencere ve izleme YOK.

Bağlı olduğu modüller: yok
"""

TEST_ADS = [
    {"title": "Örnek reklam: geniş alan", "text": "Bu bir deneme kartıdır. Canlı reklamlar burada, sayfanın "
     "altında görünecek.", "image": "", "link": "https://github.com/ibrahim0280dursun-sketch/rgb-studio"},
    {"title": "Örnek reklam: menü", "text": "Kenar menüdeki küçük alan.", "image": "",
     "link": "https://github.com/ibrahim0280dursun-sketch/rgb-studio"},
]


def ads_enabled(settings):
    """Şimdilik yalnızca geliştirici testi; ileride destekçi anahtarı varsa da kapalı olacak."""
    return bool(settings.get("dev_ads")) and not settings.get("license_key")

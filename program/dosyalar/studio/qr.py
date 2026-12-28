"""Metinden QR kodu (telefon kumandasının adresi); kitaplık istemez.

Bağlı olduğu modüller: yok
"""


def qr(metin):
    """Metnin QR kodu: 29 (53 bayta kadar) ya da 37 satır, her biri o kadar karakterlik "0" / "1" (1 = koyu).
    shortcut: yalnızca sürüm 3-L ve 5-L (tünel adresi), maske 0, en çok 106 bayt; daha uzun metin gerekirse kitaplık."""
    veri = metin.encode()
    N, boy, hata = (29, 55, 15) if len(veri) <= 53 else (37, 108, 26)      # kenar, veri ve hata düzeltme baytları
    if len(veri) > boy - 2:
        raise ValueError("QR için metin çok uzun")
    bit = "0100" + f"{len(veri):08b}" + "".join(f"{b:08b}" for b in veri) + "0000"
    kod = [int(bit[i:i + 8].ljust(8, "0"), 2) for i in range(0, len(bit), 8)]
    kod += [(0xEC, 0x11)[i % 2] for i in range(boy - len(kod))]
    us, log = [1] * 255, [0] * 256                     # GF(256), x^8 + x^4 + x^3 + x^2 + 1
    for i in range(1, 255):
        us[i] = us[i - 1] * 2 ^ (0x11D if us[i - 1] & 0x80 else 0)
        log[us[i]] = i
    carp = lambda a, b: us[(log[a] + log[b]) % 255] if a and b else 0
    uretec = [1]                                       # (x - a^0)(x - a^1)...
    for i in range(hata):
        uretec = [a ^ b for a, b in zip(uretec + [0], [0] + [carp(u, us[i]) for u in uretec])]
    kalan = [0] * hata
    for b in kod:
        carpan = b ^ kalan[0]
        kalan = [k ^ carp(u, carpan) for k, u in zip(kalan[1:] + [0], uretec[1:])]
    bitler = "".join(f"{b:08b}" for b in kod + kalan)
    m = [[None] * N for _ in range(N)]                 # None: veri modülü (henüz boş)
    def kare(y0, x0, n, desen):
        for y in range(n):
            for x in range(n):
                if 0 <= y0 + y < N and 0 <= x0 + x < N:
                    m[y0 + y][x0 + x] = desen(y, x)
    for y0, x0 in ((-1, -1), (-1, N - 8), (N - 8, -1)):      # bulucu + beyaz ayırıcı
        kare(y0, x0, 9, lambda y, x: int(max(abs(y - 4), abs(x - 4)) in (0, 1, 3)))
    kare(N - 9, N - 9, 5, lambda y, x: int(max(abs(y - 2), abs(x - 2)) != 1))      # hizalama
    for i in range(8, N - 8):                          # zamanlama
        m[6][i] = m[i][6] = int(i % 2 == 0)
    bicim = 0b111011111000100                          # L düzeyi + maske 0 (BCH'li, hazır değer)
    b = lambda i: bicim >> i & 1
    for i in range(15):
        y, x = (i, 8) if i < 6 else (7, 8) if i == 6 else (8, 8) if i == 7 else (8, 7) if i == 8 else (8, 14 - i)
        m[y][x] = b(i)
        if i < 8:
            m[8][N - 1 - i] = b(i)
        else:
            m[N - 15 + i][8] = b(i)
    m[N - 8][8] = 1
    i, sag = 0, N - 1
    while sag >= 1:                                    # sağ alttan zikzak, ikişer sütun
        if sag == 6:
            sag = 5
        for d in range(N):
            y = N - 1 - d if (sag + 1) & 2 == 0 else d
            for x in (sag, sag - 1):
                if m[y][x] is None:
                    m[y][x] = (int(bitler[i]) if i < len(bitler) else 0) ^ ((x + y) % 2 == 0)
                    i += 1
        sag -= 2
    return ["".join(str(int(h)) for h in satir) for satir in m]

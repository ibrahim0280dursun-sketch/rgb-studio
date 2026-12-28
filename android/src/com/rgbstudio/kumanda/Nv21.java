package com.rgbstudio.kumanda;

import java.nio.ByteBuffer;

/** Kamera karesinin JPEG'e hazırlanışı. Android'e bağlı değildir: android/test/DenetimTest.java bilgisayarda dener. */
class Nv21 {
    /** YUV_420_888 düzlemlerini kare'ye NV21 olarak yazar; satır ve örnek aralığı telefondan telefona değişir (parlaklıkta örnek aralığı hep 1). */
    static void cevir(ByteBuffer y, int ySatir, ByteBuffer u, ByteBuffer v, int satir, int adim, int w, int h, byte[] kare) {
        for (int i = 0; i < h; i++) {
            y.position(i * ySatir);
            y.get(kare, i * w, w);
        }
        int n = (w / 2 - 1) * adim + 1;
        byte[] us = new byte[n], vs = new byte[n];
        for (int i = 0, o = w * h; i < h / 2; i++) {
            u.position(i * satir);
            u.get(us, 0, n);
            v.position(i * satir);
            if (adim == 2) {
                v.get(kare, o, n);                     // V'ler yerine oturur, aradaki baytların üstüne U yazılır
                for (int x = 0; x < n; x += 2) kare[o + x + 1] = us[x];
                o += n + 1;
            } else {
                v.get(vs, 0, n);
                for (int x = 0; x < n; x += adim) {
                    kare[o++] = vs[x];
                    kare[o++] = us[x];
                }
            }
        }
    }
}

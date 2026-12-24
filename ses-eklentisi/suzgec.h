// Ekolayzırın ses hesabı: 10 ana bant, aralarında 9 dar bant + ön kısma + sınırlayıcı. Eğri egri_ornek.h ile sınanır.
// Bantlar SVF (durum değişkenli) süzgeç: alışılmış biquad ile aynı eğri, ama ayar çalarken değişince cızırdamaz.
// Windows'a ve COM'a bağlı değil. isle() ses iş parçacığında çalışır: bellek ayırma, kilit ve dosya yok; gecikme eklemez.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <emmintrin.h>

class Suzgec {
public:
    static constexpr int BANT = 19, EN_COK_KANAL = 8;
    static constexpr double EN_COK_DB = 12, BANTLAR[BANT] = {31, 44, 62, 88, 125, 177, 250, 354, 500, 707,
                                                            1000, 1414, 2000, 2828, 4000, 5657, 8000, 11314, 16000};

    // Biçim belli olunca (ses iş parçacığı dışında). false: desteklenmiyor, ses olduğu gibi geçmeli.
    bool kur(double hiz_, uint32_t kanal_) {
        if (!(hiz_ >= 8000 && hiz_ <= 768000) || kanal_ < 1 || kanal_ > EN_COK_KANAL) return false;
        hiz = hiz_;
        kanal = (int)kanal_;
        adim_boy = std::clamp((int)(hiz / 1000), 8, PARCA);     // ~1 ms: ayar değişirken katsayılar bu aralıkla yenilenir
        birak = std::exp(-1 / (hiz * .3));
        for (int b = 0; b < BANT; b++) {
            g[b] = BANTLAR[b] < hiz * .45 ? std::tan(PI * BANTLAR[b] / hiz) : 0;        // 0: düşük hızda sığmayan bant, etkisiz
        }
        const double ust = std::min(20000., hiz * .49);
        for (int i = 0; i < IZGARA; i++) {
            fr[i] = std::tan(PI * 20 * std::pow(ust / 20, i / (IZGARA - 1.)) / hiz);
        }
        std::fill_n(hedef, BANT + 1, 0.);
        atla();
        return true;
    }

    void hedefle(const float* db, bool yukselt) {
        double yeni[BANT + 1];
        for (int b = 0; b < BANT; b++) yeni[b] = std::isfinite(db[b]) ? std::clamp((double)db[b], -EN_COK_DB, EN_COK_DB) : 0;
        yeni[BANT] = yukselt ? 0 : -tepe_db(yeni);
        if (!std::memcmp(yeni, hedef, sizeof hedef)) return;
        std::copy_n(yeni, BANT + 1, hedef);
        kalan = GECIS;
        duz = false;
    }

    // Geçiş beklemeden hedefe gelir ve geçmişi siler: yalnızca ses akmıyorken.
    void atla() {
        std::memset(z, 0, sizeof z);
        zarf = 0;
        ic = kalan = 0;
        std::copy_n(hedef, BANT + 1, simdi);
        katsayi();
        for (Bant& q : k) { q.m0 = q.m; q.dm = 0; }
        kazanc = kazanc_son;
        duz = sifir();
    }

    bool etkisiz() const { return duz; }        // bütün bantlar 0: ses bit bit aynı geçer

    // kare: bir kanaldaki örnek sayısı; gir nullptr ise sessizlik; gir == cik olabilir. Dönüş: çıkan en yüksek örnek.
    float isle(const float* gir, float* cik, uint32_t kare) {
        const unsigned eski = _mm_getcsr();
        _mm_setcsr(eski | 0x8040);              // çok küçük sayılar 0 sayılsın: sessizlikte işlemciyi yavaşlatır
        float enc = 0;
        while (kare) {
            const int n = (int)std::min<uint32_t>(kare, adim_boy - ic);
            if (!ic) ilerle();
            enc = std::max(enc, parca(gir, cik, n));
            ic = (ic + n) % adim_boy;
            if (gir) gir += (size_t)n * kanal;
            cik += (size_t)n * kanal;
            kare -= n;
        }
        _mm_setcsr(eski);
        return enc;
    }

private:
    static constexpr double PI = 3.14159265358979323846;
    static constexpr double q_su(int b) { return b % 2 ? 2 : 1.41; }     // tek sıradakiler ara bant
    static constexpr int PARCA = 768, IZGARA = 256;
    static constexpr int GECIS = 50;                    // adım (~ms): yeni ayara geçiş
    struct Bant { double a1, a2, a3, m, m0, dm; };      // m: bandın sese kattığı pay; adım içinde m0'dan m'ye doğrusal gider

    double hiz = 0, birak = 0, g[BANT] = {}, fr[IZGARA] = {};
    double simdi[BANT + 1] = {}, hedef[BANT + 1] = {};  // bantlar ve ön kısma, dB
    double z[EN_COK_KANAL][BANT][2] = {}, zarf = 0, kazanc = 1, kazanc_son = 1;
    double ara[EN_COK_KANAL][PARCA];
    Bant k[BANT] = {};
    int kanal = 0, adim_boy = 48, ic = 0, kalan = 0;
    bool duz = true;

    bool sifir() const { return std::all_of(simdi, simdi + BANT + 1, [](double d) { return d == 0; }); }
    void katsayi() {
        for (int b = 0; b < BANT; b++) {
            const double a = std::pow(10, simdi[b] / 40), s = 1 / (q_su(b) * a);
            k[b].a1 = 1 / (1 + g[b] * (g[b] + s));
            k[b].a2 = g[b] * k[b].a1;
            k[b].a3 = g[b] * k[b].a2;
            k[b].m = s * (a * a - 1);
        }
        kazanc_son = std::pow(10, simdi[BANT] / 20);
    }
    double tepe_db(const double* db) const {            // eğrinin en yüksek noktası, en az 0
        double carpim[IZGARA];
        std::fill_n(carpim, IZGARA, 1.);
        for (int b = 0; b < BANT; b++) {
            if (db[b] == 0 || g[b] == 0) continue;
            const double a = std::pow(10, db[b] / 40), Q = q_su(b);
            for (int i = 0; i < IZGARA; i++) {
                const double r = fr[i] / g[b], u = 1 - r * r, ust = a * r / Q, alt = r / (a * Q);
                carpim[i] *= (u * u + ust * ust) / (u * u + alt * alt);
            }
        }
        return 10 * std::log10(std::max(1., *std::max_element(carpim, carpim + IZGARA)));
    }

    void ilerle() {                                     // her adımın başında
        kazanc = kazanc_son;
        for (Bant& q : k) q.m0 = q.m;
        if (kalan > 0) {
            for (int i = 0; i <= BANT; i++) simdi[i] = kalan == 1 ? hedef[i] : simdi[i] + (hedef[i] - simdi[i]) / kalan;
            kalan--;
            katsayi();
        } else if (zarf <= 1 && sifir()) atla();        // düze dönüldü, sınırlayıcı da bıraktı
        for (Bant& q : k) q.dm = (q.m - q.m0) / adim_boy;
    }

    float parca(const float* gir, float* cik, int n) {
        for (int c = 0; c < kanal; c++) {
            double* x = ara[c];
            for (int i = 0; i < n; i++) {
                const double kaz = kazanc + (kazanc_son - kazanc) * (ic + i + 1) / adim_boy;
                const float o = gir ? gir[(size_t)i * kanal + c] : 0;
                x[i] = std::isfinite(o) ? std::clamp((double)o, -4., 4.) * kaz : 0;       // tek bozuk örnek süzgeci kalıcı bozmasın
            }
            for (int b = 0; b < BANT; b++) {
                const Bant q = k[b];
                if (q.m0 == 0 && q.m == 0) {        // 0'daki bant sese bir şey katmaz: hesaplanmaz
                    z[c][b][0] = z[c][b][1] = 0;
                    continue;
                }
                double z1 = z[c][b][0], z2 = z[c][b][1];
                for (int i = 0; i < n; i++) {
                    const double f = x[i] - z2, v1 = q.a1 * z1 + q.a2 * f, v2 = z2 + q.a2 * z1 + q.a3 * f;
                    z1 = 2 * v1 - z1;
                    z2 = 2 * v2 - z2;
                    x[i] += (q.m0 + q.dm * (ic + i + 1)) * v1;
                }
                z[c][b][0] = z1;
                z[c][b][1] = z2;
            }
        }
        // Sınırlayıcı: bütün kanallara aynı kazanç; tepe 1'i aşınca anında kısar, 0,3 sn'de bırakır
        double enc = 0;
        for (int i = 0; i < n; i++) {
            double t = 0;
            for (int c = 0; c < kanal; c++) t = std::max(t, std::fabs(ara[c][i]));
            zarf = std::max(t, zarf * birak);
            const double kis = zarf > 1 ? 1 / zarf : 1;
            for (int c = 0; c < kanal; c++) cik[(size_t)i * kanal + c] = (float)(ara[c][i] * kis);
            enc = std::max(enc, t * kis);
        }
        return (float)enc;
    }
};

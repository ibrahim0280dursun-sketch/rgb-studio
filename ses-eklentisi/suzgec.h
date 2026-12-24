// Ekolayzırın ses hesabı: 10 bant + ön kısma + sınırlayıcı. Eğri studio/ekolayzir.py `_yanit` ile aynıdır (egri_ornek.h ile sınanır).
// Windows'a ve COM'a bağlı değil. isle() ses iş parçacığında çalışır: bellek ayırma, kilit ve dosya yok; gecikme eklemez.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <emmintrin.h>

class Suzgec {
public:
    static constexpr int BANT = 10, EN_COK_KANAL = 8;
    static constexpr double EN_COK_DB = 12, BANTLAR[BANT] = {31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000};

    // Biçim belli olunca (ses iş parçacığı dışında). false: desteklenmiyor, ses olduğu gibi geçmeli.
    bool kur(double hiz_, uint32_t kanal_) {
        if (!(hiz_ >= 8000 && hiz_ <= 768000) || kanal_ < 1 || kanal_ > EN_COK_KANAL) return false;
        hiz = hiz_;
        kanal = (int)kanal_;
        adim_boy = std::clamp((int)(hiz / 1000), 8, PARCA);     // ~1 ms: ayar değişirken katsayılar bu aralıkla yenilenir
        birak = std::exp(-1 / (hiz * .3));
        for (int b = 0; b < BANT; b++) {
            const double w = 2 * PI * BANTLAR[b] / hiz;
            kos[b] = std::cos(w);
            alfa[b] = BANTLAR[b] < hiz * .45 ? std::sin(w) / (2 * 1.41) : 0;        // düşük hızda sığmayan bant: etkisiz
        }
        const double ust = std::min(20000., hiz * .49);
        for (int i = 0; i < IZGARA; i++) {
            const double s = std::sin(PI * 20 * std::pow(ust / 20, i / (IZGARA - 1.)) / hiz);
            fi[i] = s * s;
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
    }

    // Geçiş beklemeden hedefe gelir ve geçmişi siler: yalnızca ses akmıyorken.
    void atla() {
        std::memset(z, 0, sizeof z);
        zarf = 0;
        ic = 0;
        kalan = -BEKLE;
        std::copy_n(hedef, BANT + 1, simdi);
        katsayi();
        kazanc = kazanc_son = std::pow(10, simdi[BANT] / 20);
        duz = std::all_of(simdi, simdi + BANT + 1, [](double d) { return d == 0; });
    }

    bool etkisiz() const { return duz && kalan <= -BEKLE; }    // bütün bantlar 0: ses bit bit aynı geçer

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
    static constexpr int PARCA = 768, IZGARA = 256;
    static constexpr int GECIS = 50, BEKLE = 200;       // adım (~ms): yeni ayara geçiş; düze dönünce süzgecin kuyruğu sönsün
    struct Katsayi { double b0, b1, b2, a1, a2; };

    double hiz = 0, birak = 0, kos[BANT], alfa[BANT], fi[IZGARA];
    double simdi[BANT + 1], hedef[BANT + 1];            // bantlar ve ön kısma, dB
    double z[EN_COK_KANAL][BANT][2], zarf = 0, kazanc = 1, kazanc_son = 1;
    double ara[EN_COK_KANAL][PARCA];
    Katsayi k[BANT];
    int kanal = 0, adim_boy = 48, ic = 0, kalan = 0;
    bool duz = true;

    Katsayi bant(int b, double db) const {              // RBJ peaking
        const double a = std::pow(10, db / 40), p = alfa[b] * a, q = alfa[b] / a, o = 1 / (1 + q);
        return {(1 + p) * o, -2 * kos[b] * o, (1 - p) * o, -2 * kos[b] * o, (1 - q) * o};
    }
    void katsayi() {
        for (int b = 0; b < BANT; b++) k[b] = bant(b, simdi[b]);
    }
    double tepe_db(const double* db) const {            // eğrinin en yüksek noktası, en az 0
        double carpim[IZGARA];
        std::fill_n(carpim, IZGARA, 1.);
        for (int b = 0; b < BANT; b++) {
            if (db[b] == 0) continue;
            const Katsayi c = bant(b, db[b]);
            const auto guc = [](double x0, double x1, double x2, double f) {
                const double t = x0 + x1 + x2;
                return t * t - 4 * (x0 * x1 + 4 * x0 * x2 + x1 * x2) * f + 16 * x0 * x2 * f * f;
            };
            for (int i = 0; i < IZGARA; i++) carpim[i] *= guc(c.b0, c.b1, c.b2, fi[i]) / guc(1, c.a1, c.a2, fi[i]);
        }
        return 10 * std::log10(std::max(1., *std::max_element(carpim, carpim + IZGARA)));
    }

    void ilerle() {                                     // her adımın başında
        kazanc = kazanc_son;
        if (kalan > 0) {
            for (int i = 0; i <= BANT; i++) simdi[i] = kalan == 1 ? hedef[i] : simdi[i] + (hedef[i] - simdi[i]) / kalan;
            katsayi();
            kazanc_son = std::pow(10, simdi[BANT] / 20);
            duz = false;
            if (--kalan == 0) duz = std::all_of(simdi, simdi + BANT + 1, [](double d) { return d == 0; });
        } else if (duz && kalan > -BEKLE && --kalan == -BEKLE) {
            if (zarf > 1) kalan++;                      // sınırlayıcı hâlâ kısıyorsa bırakmasını bekle
            else atla();
        }
    }

    float parca(const float* gir, float* cik, int n) {
        for (int c = 0; c < kanal; c++) {
            double* x = ara[c];
            for (int i = 0; i < n; i++) {
                const double g = kazanc + (kazanc_son - kazanc) * (ic + i + 1) / adim_boy;
                const float o = gir ? gir[(size_t)i * kanal + c] : 0;
                x[i] = std::isfinite(o) ? std::clamp((double)o, -4., 4.) * g : 0;       // tek bozuk örnek süzgeci kalıcı bozmasın
            }
            for (int b = 0; b < BANT; b++) {
                const Katsayi q = k[b];
                double z1 = z[c][b][0], z2 = z[c][b][1];
                for (int i = 0; i < n; i++) {
                    const double g = x[i], y = q.b0 * g + z1;
                    z1 = q.b1 * g - q.a1 * y + z2;
                    z2 = q.b2 * g - q.a2 * y;
                    x[i] = y;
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
            const double g = zarf > 1 ? 1 / zarf : 1;
            for (int c = 0; c < kanal; c++) cik[(size_t)i * kanal + c] = (float)(ara[c][i] * g);
            enc = std::max(enc, t * g);
        }
        return (float)enc;
    }
};

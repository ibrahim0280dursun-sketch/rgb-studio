// Ekolayzırın ses hesabı: 10 ana bant, aralarında 9 dar bant + ses gücü + sınırlayıcı. Eğri egri_ornek.h ile sınanır.
// Bantlar SVF (durum değişkenli) süzgeç: alışılmış biquad ile aynı eğri, ama ayar çalarken değişince cızırdamaz.
// Windows'a ve COM'a bağlı değil. isle() ses iş parçacığında çalışır: bellek ayırma, kilit ve dosya yok; sınırlayıcı 1,5 ms ileriye bakar, ses o kadar gecikir.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <emmintrin.h>
#include <numeric>

class Suzgec {
public:
    static constexpr int BANT = 19, EN_COK_KANAL = 8;
    static constexpr double EN_COK_DB = 24, EN_COK_GUC = 12, ILERI = .0015, BANTLAR[BANT] = {31, 44, 62, 88, 125, 177, 250, 354, 500, 707,
                                                            1000, 1414, 2000, 2828, 4000, 5657, 8000, 11314, 16000};

    // Biçim belli olunca (ses iş parçacığı dışında). false: desteklenmiyor, ses olduğu gibi geçmeli.
    bool kur(double hiz_, uint32_t kanal_) {
        if (!(hiz_ >= 8000 && hiz_ <= 768000) || kanal_ < 1 || kanal_ > EN_COK_KANAL) return false;
        hiz = hiz_;
        kanal = (int)kanal_;
        adim_boy = std::clamp((int)(hiz / 1000), 8, PARCA);     // ~1 ms: ayar değişirken katsayılar bu aralıkla yenilenir
        birak = std::exp(-1 / (hiz * .1));
        yavasla = 1 - std::exp(-1 / (hiz * .4));
        ileri = (int)std::lround(hiz * ILERI);                     // 12 .. EN_COK_ILERI
        for (int b = 0; b < BANT; b++) {
            g[b] = BANTLAR[b] < hiz * .45 ? std::tan(PI * BANTLAR[b] / hiz) : 0;        // 0: düşük hızda sığmayan bant, etkisiz
        }
        std::fill_n(hedef, BANT + 1, 0.);
        atla();
        return true;
    }

    // db: bantların süzgeç kazancı (ekolayzir.filtre); guc: bütün sesin kazancı, dB
    void hedefle(const float* db, float guc) {
        double yeni[BANT + 1];
        for (int b = 0; b < BANT; b++) yeni[b] = std::isfinite(db[b]) ? std::clamp((double)db[b], -EN_COK_DB, EN_COK_DB) : 0;
        yeni[BANT] = std::isfinite(guc) ? std::clamp((double)guc, -EN_COK_GUC, EN_COK_GUC) : 0;
        if (!std::memcmp(yeni, hedef, sizeof hedef)) return;
        std::copy_n(yeni, BANT + 1, hedef);
        kalan = GECIS;
        duz = false;
    }

    // Geçiş beklemeden hedefe gelir ve geçmişi siler: yalnızca ses akmıyorken.
    void atla() {
        std::memset(z, 0, sizeof z);
        std::memset(gecmis, 0, sizeof gecmis);
        std::fill_n(kis, EN_COK_ILERI, 1.);
        zarf = 0;
        yavas = 1;
        ic = kalan = yer = kuy_bas = kuy_boy = 0;
        std::copy_n(hedef, BANT + 1, simdi);
        katsayi();
        for (Bant& q : k) { q.m0 = q.m; q.dm = 0; }
        kazanc = kazanc_son;
        duz = sifir();
        karis = duz ? 0 : 1;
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
    static constexpr int PARCA = 768, EN_COK_ILERI = 1152;
    static constexpr int GECIS = 50;                    // adım (~ms): yeni ayara geçiş
    struct Bant { double a1, a2, a3, m, m0, dm; };      // m: bandın sese kattığı pay; adım içinde m0'dan m'ye doğrusal gider

    double hiz = 0, birak = 0, yavasla = 0, g[BANT] = {};
    double simdi[BANT + 1] = {}, hedef[BANT + 1] = {};  // bantlar ve ses gücü, dB
    double z[EN_COK_KANAL][BANT][2] = {}, zarf = 0, yavas = 1, kazanc = 1, kazanc_son = 1;
    double ara[EN_COK_KANAL][PARCA];
    // Sınırlayıcının ileri bakışı: halkalar ileri örnek uzunluğunda; kuyruk: son örneklerin tepeleri, büyükten küçüğe (yeri ve değeri)
    double gecmis[EN_COK_ILERI][EN_COK_KANAL] = {}, kis[EN_COK_ILERI] = {}, kis_top = 0, tepeler[EN_COK_ILERI] = {};
    int tepe_yer[EN_COK_ILERI] = {}, ileri = 72, yer = 0, kuy_bas = 0, kuy_boy = 0;
    double karis = 0;                                   // 0: ses gecikmesiz, 1: gecikmeli; açılıp kapanırken yumuşak geçer
    Bant k[BANT] = {};
    double dkaris = 0;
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

    void ilerle() {                                     // her adımın başında
        kazanc = kazanc_son;
        for (Bant& q : k) q.m0 = q.m;
        if (kalan > 0) {
            for (int i = 0; i <= BANT; i++) simdi[i] = kalan == 1 ? hedef[i] : simdi[i] + (hedef[i] - simdi[i]) / kalan;
            kalan--;
            katsayi();
        }
        // düze dönüldü ve sınırlayıcı da bıraktı: gecikme yumuşakça kalkar, sonra ses bit bit aynı geçer
        const bool bitti = !kalan && zarf <= 1 && yavas < 1.001 && sifir();
        if (bitti && karis <= 0) atla();
        dkaris = (bitti ? -1. : 1.) / (GECIS * adim_boy);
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
        // Sınırlayıcı: bütün kanallara aynı kazanç. Tepeyi 1,5 ms önceden görür, kazancı o sürede yumuşakça indirir (cızırtısız);
        // tek vuruştan 0,1 sn'de, sürekli yüksek sesten 0,4 sn'de bırakır (ses dalgalanmasın)
        double enc = 0;
        for (int i = 0; i < n; i++) {
            if (!yer) kis_top = std::accumulate(kis, kis + ileri, 0.);      // yuvarlama hatası birikmesin
            double t = 0;
            for (int c = 0; c < kanal; c++) t = std::max(t, std::fabs(ara[c][i]));
            if (kuy_boy && tepe_yer[kuy_bas] == yer) { kuy_bas = (kuy_bas + 1) % ileri; kuy_boy--; }       // pencereden çıktı
            while (kuy_boy && tepeler[(kuy_bas + kuy_boy - 1) % ileri] <= t) kuy_boy--;
            const int son = (kuy_bas + kuy_boy++) % ileri;
            tepeler[son] = t;
            tepe_yer[son] = yer;
            zarf = std::max(tepeler[kuy_bas], zarf * birak);
            yavas += yavasla * (std::max(zarf, 1.) - yavas);
            const double yeni = 1 / std::max({zarf, yavas, 1.});
            kis_top += yeni - kis[yer];
            kis[yer] = yeni;
            const double kaz = kis_top / ileri;
            const int eski = yer + 1 == ileri ? 0 : yer + 1;        // ileri - 1 örnek önce yazılan
            for (int c = 0; c < kanal; c++) {
                const double simdiki = ara[c][i];
                gecmis[yer][c] = simdiki;
                const double o = std::clamp((simdiki + (gecmis[eski][c] - simdiki) * karis) * kaz, -1., 1.);
                cik[(size_t)i * kanal + c] = (float)o;
                enc = std::max(enc, std::fabs(o));
            }
            karis = std::clamp(karis + dkaris, 0., 1.);
            yer = eski;
        }
        return (float)enc;
    }
};

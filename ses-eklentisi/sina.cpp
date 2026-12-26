// Eklentiyi audiodg olmadan sınar: COM birleştirme, biçim, kilit, eğri, sınırlayıcı, ayar dosyası ve çökme sayacı. Ses aygıtına dokunmaz.
#include "eklenti.h"
#include <mmreg.h>
#include <audioenginebaseapo.h>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <xmmintrin.h>
#include <complex>
#include <vector>
#include "egri_ornek.h"

static int hata = 0;
#define BAK(k) do { if (!(k)) { ++hata; printf("KALDI satir %d: %s\n", __LINE__, #k); } } while (0)

struct Tur final : IAudioMediaType {        // yığında durur, sayacı yalnızca denetim için
    UNCOMPRESSEDAUDIOFORMAT f{}; LONG n = 1;
    Tur(DWORD tur, DWORD bayt, DWORD kanal, float hiz) {
        f.guidFormatType = {tur, 0x0000, 0x0010, {0x80, 0x00, 0x00, 0xaa, 0x00, 0x38, 0x9b, 0x71}};
        f.dwSamplesPerFrame = kanal; f.dwBytesPerSampleContainer = bayt; f.dwValidBitsPerSample = bayt * 8; f.fFramesPerSecond = hiz;
    }
    STDMETHODIMP QueryInterface(REFIID, void**) override { return E_NOINTERFACE; }
    STDMETHODIMP_(ULONG) AddRef() override { return ++n; }
    STDMETHODIMP_(ULONG) Release() override { return --n; }
    STDMETHODIMP IsCompressedFormat(BOOL* b) override { *b = FALSE; return S_OK; }
    STDMETHODIMP IsEqual(IAudioMediaType*, DWORD*) override { return E_NOTIMPL; }
    STDMETHODIMP_(const WAVEFORMATEX*) GetAudioFormat() override { return nullptr; }
    STDMETHODIMP GetUncompressedAudioFormat(UNCOMPRESSEDAUDIOFORMAT* p) override { *p = f; return S_OK; }
};

struct Dis final : IUnknown {               // audiodg'nin sarmalayıcısı gibi: eklentiyi içine alır
    IUnknown* ic = nullptr; LONG n = 1; int derinlik = 0;
    STDMETHODIMP QueryInterface(REFIID iid, void** pp) override {
        if (iid == __uuidof(IUnknown)) { *pp = this; AddRef(); return S_OK; }
        if (++derinlik > 5) { printf("KALDI: sonsuz QueryInterface\n"); ExitProcess(1); }
        HRESULT h = ic->QueryInterface(iid, pp);
        --derinlik;
        return h;
    }
    STDMETHODIMP_(ULONG) AddRef() override { return ++n; }
    STDMETHODIMP_(ULONG) Release() override { return --n; }
};

constexpr GUID CIKIS = {0xb0baf6b2, 0x1335, 0x4dfe, {0x82, 0xf0, 0x56, 0xe2, 0xbd, 0x38, 0x38, 0x86}};

struct Oz final : IPropertyStore {          // Windows'un verdiği çıkış özellikleri
    const wchar_t* kimlik;
    explicit Oz(const wchar_t* k) : kimlik(k) {}
    STDMETHODIMP QueryInterface(REFIID, void**) override { return E_NOINTERFACE; }
    STDMETHODIMP_(ULONG) AddRef() override { return 2; }
    STDMETHODIMP_(ULONG) Release() override { return 1; }
    STDMETHODIMP GetCount(DWORD*) override { return E_NOTIMPL; }
    STDMETHODIMP GetAt(DWORD, PROPERTYKEY*) override { return E_NOTIMPL; }
    STDMETHODIMP GetValue(REFPROPERTYKEY k, PROPVARIANT* v) override {
        if (!kimlik || k.pid != 4 || k.fmtid.Data1 != 0x1da5d803) return E_FAIL;
        v->pwszVal = static_cast<wchar_t*>(CoTaskMemAlloc(100));
        lstrcpyW(v->pwszVal, kimlik);
        v->vt = VT_LPWSTR;
        return S_OK;
    }
    STDMETHODIMP SetValue(REFPROPERTYKEY, REFPROPVARIANT) override { return E_NOTIMPL; }
    STDMETHODIMP Commit() override { return E_NOTIMPL; }
};

struct Akis {                               // bir çıkışta çalan ses: audiodg'nin yaptığı gibi kurar, bloklarla işletir
    static constexpr UINT32 BLOK = 480;
    IAudioProcessingObject* apo = nullptr; IAudioProcessingObjectRT* rt = nullptr; IAudioProcessingObjectConfiguration* ay = nullptr;
    Tur tur; UINT32 kanal; UINT32 bayrak = BUFFER_VALID;     // son çıkanın türü
    Akis(IClassFactory* fab, DWORD k = 2, float hiz = 48000, const wchar_t* kimlik = L"{b0baf6b2-1335-4dfe-82f0-56e2bd383886}") : tur(3, 4, k, hiz), kanal(k) {
        BAK(fab->CreateInstance(nullptr, __uuidof(IAudioProcessingObject), (void**)&apo) == S_OK);
        BAK(apo->QueryInterface(__uuidof(IAudioProcessingObjectRT), (void**)&rt) == S_OK && apo->QueryInterface(__uuidof(IAudioProcessingObjectConfiguration), (void**)&ay) == S_OK);
        Oz oz(kimlik);
        APOInitSystemEffects b{};
        b.APOInit.cbSize = sizeof b; b.APOInit.clsid = EKLENTI_CLSID; b.pAPOEndpointProperties = &oz;
        BAK(apo->Initialize(sizeof b, (BYTE*)&b) == S_OK);
        APO_CONNECTION_DESCRIPTOR d{}, *pd = &d;
        d.Type = APO_CONNECTION_BUFFER_TYPE_EXTERNAL; d.u32MaxFrameCount = BLOK; d.pFormat = &tur; d.u32Signature = APO_CONNECTION_DESCRIPTOR_SIGNATURE;
        BAK(ay->LockForProcess(1, &pd, 1, &pd) == S_OK);
    }
    ~Akis() { BAK(ay->UnlockForProcess() == S_OK); rt->Release(); ay->Release(); BAK(apo->Release() == 0); }
    std::vector<float> isle(const std::vector<float>& x, bool sessiz = false) {
        std::vector<float> y(x.size());
        for (size_t i = 0; i < x.size(); i += size_t(BLOK) * kanal) {
            APO_CONNECTION_PROPERTY g{}, c{}, *pg = &g, *pc = &c;
            g.pBuffer = (UINT_PTR)&x[i]; c.pBuffer = (UINT_PTR)&y[i]; g.u32BufferFlags = sessiz ? BUFFER_SILENT : BUFFER_VALID;
            g.u32ValidFrameCount = (UINT32)((x.size() - i) / kanal < BLOK ? (x.size() - i) / kanal : BLOK);
            g.u32Signature = c.u32Signature = APO_CONNECTION_PROPERTY_SIGNATURE;
            rt->APOProcess(1, &pg, 1, &pc);
            bayrak = c.u32BufferFlags;
        }
        return y;
    }
};

static Durum* g_d = nullptr;                // eklentinin gördüğü dosyaların aynısı
static Ayar* g_a = nullptr;
template <class T> static T* esle(const wchar_t* yol) {
    HANDLE d = CreateFileW(yol, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, 0, nullptr);
    HANDLE e = CreateFileMappingW(d, nullptr, PAGE_READWRITE, 0, sizeof(T), nullptr);
    CloseHandle(d);
    return static_cast<T*>(MapViewOfFile(e, FILE_MAP_WRITE | FILE_MAP_READ, 0, 0, sizeof(T)));
}
static void ayar_yaz(const float* bant, float guc, bool acik = true, const float* ara = nullptr) {
    InterlockedIncrement(&g_a->sira);
    g_a->imza = AYAR_IMZA; g_a->adet = 2;
    g_a->cikislar[0] = {};                  // aranan ikinci sırada
    g_a->cikislar[0].cikis.Data1 = 1;
    g_a->cikislar[1].cikis = CIKIS;
    g_a->cikislar[1].acik = acik;
    for (float& b : g_a->cikislar[1].bant) b = 9;       // eski eklentinin alanları okunmamalı
    g_a->yeni = 1; g_a->guc[0] = 5; g_a->guc[1] = guc;
    for (int i = 0; i < 19; i++) { g_a->suzgec[0][i] = 7; g_a->suzgec[1][i] = i % 2 ? (ara ? ara[i / 2] : 0) : bant[i / 2]; }
    InterlockedIncrement(&g_a->sira);
}
static std::vector<float> ton(double hz, double genlik, int kare, DWORD kanal = 2, double hiz = 48000) {
    std::vector<float> x((size_t)kare * kanal);
    for (int i = 0; i < kare; i++) for (DWORD c = 0; c < kanal; c++) x[(size_t)i * kanal + c] = (float)(genlik / (c + 1) * std::sin(2 * 3.14159265358979 * hz * i / hiz));
    return x;
}
static double tepe(const std::vector<float>& x, size_t bas = 0) {
    double t = 0;
    for (size_t i = bas; i < x.size(); i++) t = std::fabs(x[i]) > t || !std::isfinite(x[i]) ? std::fabs(x[i]) : t;
    return t;
}

static void ses_sina(IClassFactory* fab) {
    const float full[10] = {12, 12, 12, 12, 12, 12, 12, 12, 12, 12}, sifir[10] = {}, bas[10] = {6, 5, 4, 2}, bin[10] = {0, 0, 0, 0, 0, 6};
    // Eğri: çok küçük bir darbenin yanıtı, Python'daki değerlerle
    double fark = 0;
    for (const Ornek& o : ORNEK) for (float guc : {0.f, -5.f}) {
        ayar_yaz(o.bant, guc, true, o.ara);
        Akis a(fab);
        std::vector<float> x(32768 * 2);
        x[0] = x[1] = .01f;
        const auto y = a.isle(x);
        for (int n = 0; n < NOKTA; n++) {
            std::complex<double> h = 0, w = 1, adim = std::polar(1., -2 * 3.14159265358979 * FREKANS[n] / 48000);
            for (size_t i = 0; i < y.size(); i += 2, w *= adim) h += (double)y[i] * w;
            fark = std::fmax(fark, std::fabs(20 * std::log10(std::abs(h) / .01) - (o.db[n] + guc)));
        }
    }
    printf("Egri farki en cok %.4f dB\n", fark);
    BAK(fark < .2);
    // Başka hızlar: 1000 Hz'de 6 dB
    for (float hiz : {16000.f, 44100.f, 96000.f, 192000.f, 384000.f}) {
        ayar_yaz(bin, 0);
        Akis a(fab, 2, hiz);
        const auto y = a.isle(ton(1000, .1, (int)hiz, 2, hiz));
        BAK(std::fabs(20 * std::log10(tepe(y, y.size() / 2) / .1) - 6) < .1);
    }
    // Sınırlayıcı: en yüksek ayarda tam ses 1'i aşmaz, kanallar arası oran korunur; 8 kanal da olur
    ayar_yaz(full, 12);
    for (DWORD k : {1u, 2u, 6u, 8u}) {
        Akis a(fab, k);
        const auto y = a.isle(ton(1000, 1, 48000, k));
        BAK(tepe(y) <= 1 && tepe(y, y.size() / 2) > .95);
        if (k > 1) for (size_t i = 0; i < y.size(); i += k) if (std::fabs(y[i] - 2 * y[i + 1]) > 1e-5) { BAK(!"kanal orani"); break; }
    }
    // Sınırlayıcı ses birden yükselince de yumuşak kısar: çıkan sesin eğimi köşe yapmaz
    {
        ayar_yaz(sifir, 12);
        Akis a(fab, 1);
        auto x = ton(100, 1, 48000, 1);
        for (size_t i = 0; i < x.size(); i++) x[i] *= (float)(.5 - .5 * std::cos(2 * 3.14159265358979 * 4 * i / 48000));      // yükselip alçalan ses
        const auto y = a.isle(x);
        double kose = 0;
        for (size_t i = 2; i < y.size(); i++) kose = std::fmax(kose, std::fabs(y[i] - 2. * y[i - 1] + y[i - 2]));
        printf("Sinirlayicinin en keskin kosesi %.4f\n", kose);
        BAK(kose < .002 && tepe(y) <= 1 && tepe(y) > .95);        // ileri bakmayan sınırlayıcıda ~0,008
    }
    ayar_yaz(full, -12);
    {
        Akis a(fab);
        const auto y = a.isle(ton(1000, 1, 48000));
        BAK(tepe(y) <= 1 && tepe(y, y.size() / 2) > .8);
        BAK(std::fabs(y[0]) < 1e-6 && std::fabs(y[60 * 2]) < 1e-6 && std::fabs(y[80 * 2]) > 1e-3);       // 1,5 ms gecikme
        // Bozuk örnekler sonrasını bozmaz
        auto x = ton(1000, .1, 48000);
        x[100] = NAN; x[101] = INFINITY; x[102] = 1e30f; x[103] = -INFINITY;
        const auto z = a.isle(x);
        BAK(tepe(z) <= 1);
        BAK(tepe(z, z.size() / 2) > .05);
        // Sessizlik: kuyruk biter, "sessiz" bildirilir
        const auto s = a.isle(std::vector<float>(48000 * 2 * 2), true);
        BAK(a.bayrak == BUFFER_SILENT && tepe(s, s.size() - 2000) == 0);
    }
    // Yerinde (giriş ile çıkış aynı tampon): ayrı tamponla aynı sonuç
    {
        ayar_yaz(bas, 0);
        Akis a(fab), b(fab);
        auto p = ton(300, .4, Akis::BLOK);
        const auto beklenen = a.isle(p);
        APO_CONNECTION_PROPERTY g{}, *pg = &g;
        g.pBuffer = (UINT_PTR)p.data(); g.u32ValidFrameCount = Akis::BLOK; g.u32BufferFlags = BUFFER_VALID; g.u32Signature = APO_CONNECTION_PROPERTY_SIGNATURE;
        const auto once = p;
        b.rt->APOProcess(1, &pg, 1, &pg);
        BAK(p == beklenen && p != once);
    }
    // İşlerken bellek hatası: ses olduğu gibi geçer, işlemci ayarı geri gelir
    {
        ayar_yaz(full, 12);
        Akis a(fab);
        const size_t boy = Akis::BLOK * 2 * sizeof(float);
        auto* s = static_cast<float*>(VirtualAlloc(nullptr, boy, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE));
        const auto p = ton(300, .1, Akis::BLOK);
        std::vector<float> y(p.size());
        memcpy(s, p.data(), boy);
        DWORD eski;
        VirtualProtect(s, boy, PAGE_READWRITE | PAGE_GUARD, &eski);       // yalnızca ilk okuma hata verir
        APO_CONNECTION_PROPERTY g{}, c{}, *pg = &g, *pc = &c;
        g.pBuffer = (UINT_PTR)s; c.pBuffer = (UINT_PTR)y.data(); g.u32ValidFrameCount = Akis::BLOK; g.u32BufferFlags = BUFFER_VALID;
        const unsigned kip = _mm_getcsr();
        a.rt->APOProcess(1, &pg, 1, &pc);
        BAK(g_d->hata == 1 && y == p && _mm_getcsr() == kip && c.u32BufferFlags == BUFFER_VALID);
        BAK(a.isle(p) == p);
        g_d->hata = 0;
        VirtualFree(s, 0, MEM_RELEASE);
    }
    // Düz, kapalı ya da listede olmayan çıkış: bit bit aynı
    const auto x = ton(440, .9, 48000);
    ayar_yaz(sifir, 0);
    { Akis a(fab); BAK(a.isle(x) == x); }
    ayar_yaz(sifir, 0, true, full);
    { Akis a(fab); BAK(a.isle(x) != x); }
    ayar_yaz(sifir, 3);
    { Akis a(fab); BAK(a.isle(x) != x); }
    ayar_yaz(full, 12, false, full);
    { Akis a(fab); BAK(a.isle(x) == x); }
    ayar_yaz(full, 0, false);
    { Akis a(fab); BAK(a.isle(x) == x); }
    ayar_yaz(full, 0);
    { Akis a(fab, 2, 48000, L"{00000000-1335-4dfe-82f0-56e2bd383886}"); BAK(a.isle(x) == x); }
    { const LONG n = g_d->kimliksiz; Akis a(fab, 2, 48000, nullptr); BAK(a.isle(x) == x && g_d->kimliksiz == n + 1); }
    { Akis a(fab, 9); const auto b = ton(440, .5, 4800, 9); BAK(a.isle(b) == b); }
    { g_a->yeni = 0; Akis a(fab); BAK(a.isle(x) == x); g_a->yeni = 1; }
    { g_a->imza = 5; Akis a(fab); BAK(a.isle(x) == x); }
    // Bozuk ayar: sayı olmayan ve aşırı bantlar sınırlanır
    {
        const float bozuk[10] = {NAN, INFINITY, 0, 0, 0, 1e9f, 0, 0, 0, 0};
        ayar_yaz(bozuk, NAN);
        Akis a(fab);
        const auto y = a.isle(ton(1000, .01, 48000));
        BAK(std::fabs(20 * std::log10(tepe(y, y.size() / 2) / .01) - 24) < .2);
        g_a->adet = 2000000000;             // dizinin dışına çıkılmaz
        InterlockedAdd(&g_a->sira, 2);
        BAK(tepe(a.isle(ton(1000, .01, 48000))) < .2);
        g_a->adet = -5;
        InterlockedAdd(&g_a->sira, 2);
        for (int i = 0; i < 5; i++) a.isle(x);          // sınırlayıcı bırakana kadar
        BAK(a.isle(x) == x);
    }
    // Çalarken ayar değişir: tık yok, yeni eğriye varır, kapatılınca yeniden bit bit aynı
    {
        ayar_yaz(bas, -6);
        Akis a(fab);
        const auto t = ton(100, .05, 4800);     // tam 10 dalga: parçalar birleşince kesintisiz; sınırlayıcı devreye girmez
        a.isle(ton(100, .05, 48000));
        std::vector<float> y;
        auto cal = [&](int kac) { while (kac--) { const auto p = a.isle(t); y.insert(y.end(), p.begin(), p.end()); } };
        cal(1); ayar_yaz(full, 0, true, bas); cal(5);
        InterlockedIncrement(&g_a->sira);       // yarıda kalmış yazma: eski ayar sürer
        g_a->cikislar[1].acik = 0;
        cal(1);
        BAK(tepe(y, y.size() - 4800) > .25);
        InterlockedIncrement(&g_a->sira);
        cal(8);
        double sicrama = 0;
        for (size_t i = 4; i < y.size(); i += 2) sicrama = std::fmax(sicrama, std::fabs(y[i] - 2. * y[i - 2] + y[i - 4]));
        printf("Ayar degisirken en buyuk sicrama %.6f\n", sicrama);
        BAK(sicrama < .001);                    // basamaklı geçişte ~0,015 olur
        BAK(!memcmp(&y[y.size() - t.size()], t.data(), t.size() * 4));
    }
    // Hız: 8 kanalda bile gerçek zamanın küçük bir parçası
    {
        ayar_yaz(full, 12, true, full);
        Akis a(fab, 8);
        const auto b = ton(1000, .5, 48000 * 5, 8);
        LARGE_INTEGER f, t0, t1;
        QueryPerformanceFrequency(&f); QueryPerformanceCounter(&t0);
        a.isle(b);
        QueryPerformanceCounter(&t1);
        const double oran = (double)(t1.QuadPart - t0.QuadPart) / (double)f.QuadPart / 5;
        printf("8 kanal: gercek zamanin %%%.2f'i\n", oran * 100);
        BAK(oran < .1);
    }
}

// Çökme sayacı: ses akarken ölen süreçler. Dördüncüsü ses işlemez.
static void cokme_sina(IClassFactory* fab) {
    const float full[10] = {12, 12, 12, 12, 12, 12, 12, 12, 12, 12};
    const auto x = ton(440, .05, 4800);
    ayar_yaz(full, 0);
    BAK(g_d->deneme == 0 && g_d->kapali == 0);
    {   // aynı anda açılan çok sayıda çıkış çökme sayılmaz
        std::vector<Akis*> cok;
        for (int i = 0; i < 6; i++) cok.push_back(new Akis(fab));
        BAK(g_d->deneme == 1 && !g_d->kapali && cok[5]->isle(x) != x);
        for (auto* a : cok) delete a;
        BAK(g_d->deneme == 0);
    }
    {   // kilit açılmadan bırakılan nesne sayacı artmış bırakmaz
        Akis* a = new Akis(fab);
        BAK(g_d->deneme == 1);
        a->rt->Release(); a->ay->Release();
        BAK(a->apo->Release() == 0 && g_d->deneme == 0);
        ::operator delete(a);                   // ~Akis kilidi açmaya kalkmasın
    }
    auto col = [] {
        wchar_t yol[MAX_PATH], komut[MAX_PATH + 20];
        GetModuleFileNameW(nullptr, yol, MAX_PATH);
        wsprintfW(komut, L"\"%s\" cok", yol);
        STARTUPINFOW s{sizeof s}; PROCESS_INFORMATION p{}; DWORD kod = 0;
        BAK(CreateProcessW(yol, komut, nullptr, nullptr, FALSE, 0, nullptr, nullptr, &s, &p));
        WaitForSingleObject(p.hProcess, 20000);
        GetExitCodeProcess(p.hProcess, &kod);
        CloseHandle(p.hProcess); CloseHandle(p.hThread);
        return kod;
    };
    BAK(col() == 42 && g_d->deneme == 1);
    BAK(col() == 42 && g_d->deneme == 2);
    { Akis a(fab); BAK(a.isle(ton(440, .05, 48000 * 11)) != x && g_d->deneme == 0); }      // 10 sn sorunsuz: silinir
    for (int i = 0; i < 3; i++) BAK(col() == 42);
    BAK(g_d->deneme == 3 && !g_d->kapali);
    { Akis a(fab); BAK(a.isle(x) == x && g_d->kapali == 1); }
    { Akis a(fab); BAK(a.isle(x) == x); }
    g_d->deneme = g_d->kapali = 0;              // RGB Studio "yeniden dene" deyince
    { Akis a(fab); BAK(a.isle(x) != x); }
    BAK(g_d->deneme == 0 && g_d->hata == 0);
}

static void bos_dosya(const wchar_t* yol) {
    if (HANDLE d = CreateFileW(yol, GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, 0, nullptr); d != INVALID_HANDLE_VALUE) {
        char bos[4096] = {}; DWORD y;
        WriteFile(d, bos, sizeof bos, &y, nullptr);
        CloseHandle(d);
    }
}

int main(int sayi, char**) {
    const bool cocuk = sayi > 1;                // cokme_sina'nın süreci: ses akarken ölür
    if (!cocuk) { bos_dosya(DURUM_YOLU); bos_dosya(AYAR_YOLU); }
    HMODULE m = LoadLibraryW(L"eklenti.dll");
    BAK(m);
    if (!m) return 1;
    auto al = reinterpret_cast<HRESULT(STDAPICALLTYPE*)(REFCLSID, REFIID, void**)>(GetProcAddress(m, "DllGetClassObject"));
    auto bosal = reinterpret_cast<HRESULT(STDAPICALLTYPE*)()>(GetProcAddress(m, "DllCanUnloadNow"));
    BAK(al && bosal);
    IClassFactory* fab = nullptr;
    BAK(al(__uuidof(IUnknown), __uuidof(IClassFactory), (void**)&fab) == CLASS_E_CLASSNOTAVAILABLE);
    BAK(al(EKLENTI_CLSID, __uuidof(IClassFactory), (void**)&fab) == S_OK);

    if (cocuk) {
        Akis* a = new Akis(fab);
        a->isle(ton(440, .05, 4800));
        TerminateProcess(GetCurrentProcess(), 42);
    }

    const IID iidler[] = {__uuidof(IAudioProcessingObject), __uuidof(IAudioProcessingObjectRT),
                          __uuidof(IAudioProcessingObjectConfiguration), __uuidof(IAudioSystemEffects)};
    // Birleştirme: her arayüzün IUnknown'u dıştaki, sayaç dıştakinde
    {
        Dis dis; void* p = nullptr;
        BAK(fab->CreateInstance(&dis, __uuidof(IAudioProcessingObject), &p) == CLASS_E_NOAGGREGATION && !p);
        BAK(fab->CreateInstance(&dis, __uuidof(IUnknown), (void**)&dis.ic) == S_OK && dis.ic != &dis && dis.n == 1);
        for (auto& iid : iidler) {
            IUnknown *u = nullptr, *k = nullptr, *t = nullptr;
            BAK(dis.QueryInterface(iid, (void**)&u) == S_OK && dis.n == 2);
            BAK(u->QueryInterface(__uuidof(IUnknown), (void**)&k) == S_OK && k == &dis);
            for (auto& j : iidler) { BAK(u->QueryInterface(j, (void**)&t) == S_OK); t->Release(); }
            BAK(u->QueryInterface(__uuidof(IClassFactory), (void**)&t) == E_NOINTERFACE && !t);
            k->Release(); u->Release();
            BAK(dis.n == 1);
        }
        BAK(bosal() == S_FALSE);
        BAK(dis.ic->Release() == 0);
        BAK(bosal() == S_FALSE);        // fabrika hâlâ elimizde
    }
    // Tek başına
    IAudioProcessingObject* apo = nullptr; IAudioProcessingObjectRT* rt = nullptr; IAudioProcessingObjectConfiguration* ay = nullptr;
    BAK(fab->CreateInstance(nullptr, iidler[0], (void**)&apo) == S_OK);
    BAK(apo->QueryInterface(iidler[1], (void**)&rt) == S_OK && apo->QueryInterface(iidler[2], (void**)&ay) == S_OK);
    APO_REG_PROPERTIES* oz = nullptr;
    BAK(apo->GetRegistrationProperties(&oz) == S_OK && oz->clsid == EKLENTI_CLSID && oz->iidAPOInterfaceList[0] == iidler[0] && oz->Flags == APO_FLAG_DEFAULT);
    CoTaskMemFree(oz);

    Tur f48(3, 4, 2, 48000), f44(3, 4, 2, 44100), f8(3, 4, 8, 48000), pcm(1, 2, 2, 48000), *hepsi[] = {&f48, &f44, &f8, &pcm};
    IAudioMediaType* o = nullptr;
    BAK(apo->IsInputFormatSupported(nullptr, &f44, &o) == S_OK && o == &f44); o->Release();
    BAK(apo->IsInputFormatSupported(&f48, &f48, &o) == S_OK && o == &f48); o->Release();
    BAK(apo->IsOutputFormatSupported(&f48, &f8, &o) == S_FALSE && o == &f48); o->Release();
    BAK(apo->IsInputFormatSupported(&f48, &pcm, &o) == S_FALSE && o == &f48); o->Release();
    BAK(FAILED(apo->IsInputFormatSupported(nullptr, &pcm, &o)) && !o);

    alignas(16) float a[960 * 2], b[960 * 2];
    APO_CONNECTION_DESCRIPTOR dg{}, dc{}, *pdg = &dg, *pdc = &dc;
    dg.Type = dc.Type = APO_CONNECTION_BUFFER_TYPE_EXTERNAL; dg.pBuffer = (UINT_PTR)a; dc.pBuffer = (UINT_PTR)b;
    dg.u32MaxFrameCount = dc.u32MaxFrameCount = 960; dg.pFormat = dc.pFormat = &f48;
    dg.u32Signature = dc.u32Signature = APO_CONNECTION_DESCRIPTOR_SIGNATURE;
    BAK(FAILED(ay->LockForProcess(1, &pdg, 1, &pdc)));      // Initialize'dan önce
    BAK(apo->Initialize(0, nullptr) == S_OK && FAILED(apo->Initialize(0, nullptr)));
    dc.pFormat = &f44; BAK(FAILED(ay->LockForProcess(1, &pdg, 1, &pdc))); dc.pFormat = &f48;
    BAK(ay->LockForProcess(1, &pdg, 1, &pdc) == S_OK && FAILED(ay->LockForProcess(1, &pdg, 1, &pdc)));

    APO_CONNECTION_PROPERTY g{}, c{}, *pg = &g, *pc = &c;
    g.pBuffer = (UINT_PTR)a; c.pBuffer = (UINT_PTR)b; g.u32ValidFrameCount = 480; g.u32BufferFlags = BUFFER_VALID;
    g.u32Signature = c.u32Signature = APO_CONNECTION_PROPERTY_SIGNATURE;
    for (int i = 0; i < 960 * 2; i++) { a[i] = (float)i * .001f - .5f; b[i] = 7; }
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(!memcmp(a, b, 480 * 8) && b[960] == 7 && c.u32ValidFrameCount == 480 && c.u32BufferFlags == BUFFER_VALID);
    g.u32ValidFrameCount = 5000;                            // kilitlenenden büyük: tampon taşmaz
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(c.u32ValidFrameCount == 960 && !memcmp(a, b, sizeof a));
    g.u32ValidFrameCount = 480;
    for (float& x : b) x = 7;
    g.u32BufferFlags = BUFFER_SILENT;
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(b[0] == 0 && b[959] == 0 && b[960] == 7 && c.u32BufferFlags == BUFFER_SILENT);
    g.u32BufferFlags = BUFFER_VALID; c.pBuffer = g.pBuffer;     // yerinde
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(a[0] == -.5f && c.u32BufferFlags == BUFFER_VALID);
    BAK(ay->UnlockForProcess() == S_OK && FAILED(ay->UnlockForProcess()));

    Durum d{}; DWORD y = 0;
    HANDLE dos = CreateFileW(DURUM_YOLU, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, 0, nullptr);
    BAK(dos != INVALID_HANDLE_VALUE && ReadFile(dos, &d, sizeof d, &y, nullptr) && y == sizeof d);
    CloseHandle(dos);
    BAK(d.yuklenen == 1 && d.kurulan == 2 && d.hazirlanan == 1 && d.kilitlenen == 1 && d.blok == 4 && d.sesli == 3 && d.hiz == 48000 && d.kanal == 2);
    BAK(d.surec == (LONG)GetCurrentProcessId());

    rt->Release(); ay->Release();
    BAK(apo->Release() == 0);
    for (auto* t : hepsi) BAK(t->n == 1);       // biçim başvuruları sızmıyor
    g_d = esle<Durum>(DURUM_YOLU);
    g_a = esle<Ayar>(AYAR_YOLU);
    BAK(g_d && g_a);
    if (g_d && g_a) { ses_sina(fab); cokme_sina(fab); }
    fab->Release();
    BAK(bosal() == S_OK);
    BAK(FreeLibrary(m));
    printf(hata ? "%d denetim kaldi\n" : "Eklenti: butun denetimler gecti\n", hata);
    return hata != 0;
}

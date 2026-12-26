// RGB Studio ses eklentisi (APO): takılı olduğu çıkışın sesini ayar dosyasındaki bantlarla işler (hesap: suzgec.h).
// Ayar yoksa, çıkış listede değilse ya da eklenti kendini kapattıysa ses bit bit aynı geçer.
// audiodg.exe içinde çalışır: burada bir çökme bilgisayarın bütün sesini keser. Ses iş parçacığında (APOProcess)
// dosya, kilit ve bellek ayırma yok. Tasarım: docs/superpowers/specs/2026-12-24-ses-eklentisi-design.md
#define NOMINMAX
#include <windows.h>
#include <mmreg.h>
#include <audioenginebaseapo.h>
#include <new>
#include "eklenti.h"
#include "suzgec.h"

static const GUID FLOAT_TUR = {0x00000003, 0x0000, 0x0010, {0x80, 0x00, 0x00, 0xaa, 0x00, 0x38, 0x9b, 0x71}};   // IEEE_FLOAT

static volatile LONG g_nesne = 0;       // yaşayan nesneler + LockServer
static Durum* g_durum = nullptr;        // yoksa çökmeler sayılamaz: ses işlenmez, olduğu gibi geçer
static const Ayar* g_ayar = nullptr;
static const PROPERTYKEY CIKIS_KIMLIGI = {{0x1da5d803, 0xd492, 0x4edd, {0x8c, 0x23, 0xe0, 0xc0, 0xff, 0xee, 0x7f, 0x0e}}, 4};       // PKEY_AudioEndpoint_GUID

static void say(LONG Durum::*alan) {
    if (g_durum) InterlockedIncrement(&(g_durum->*alan));
}

template <class T> static T* esle(const wchar_t* yol, bool yaz) {
    HANDLE dosya = CreateFileW(yol, yaz ? GENERIC_READ | GENERIC_WRITE : GENERIC_READ,
                               FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (dosya == INVALID_HANDLE_VALUE) return nullptr;
    T* p = nullptr;
    LARGE_INTEGER boy;
    if (GetFileSizeEx(dosya, &boy) && boy.QuadPart >= (LONGLONG)sizeof(T)) {      // kısa dosya eşlenirse erişim çöker
        if (HANDLE es = CreateFileMappingW(dosya, nullptr, yaz ? PAGE_READWRITE : PAGE_READONLY, 0, sizeof(T), nullptr)) {
            p = static_cast<T*>(MapViewOfFile(es, yaz ? FILE_MAP_READ | FILE_MAP_WRITE : FILE_MAP_READ, 0, 0, sizeof(T)));
            CloseHandle(es);            // görünüm açık kaldıkça eşleme de yaşar
        }
    }
    CloseHandle(dosya);
    return p;
}

// Çökme sayacı: riskli iş başlarken artar, sorunsuz bitince azalır; süreç arada çökerse artmış kalır.
// Süreç başına bir kez sayılır: aynı anda açılan birkaç çıkış çökme sanılmasın.
// İki sayaç kilitsiz: çok dar bir anda bir fazla sayılabilir, o da yalnızca daha erken kapatır.
static volatile LONG g_riskli = 0;
static bool dene() {
    if (!g_durum || g_durum->kapali) return false;
    if (InterlockedIncrement(&g_riskli) == 1 && InterlockedIncrement(&g_durum->deneme) > 3) {
        g_durum->kapali = 1;
        InterlockedDecrement(&g_riskli);
        return false;
    }
    return true;
}
static void denendi(bool saglam = false) {      // saglam: ses uzunca işlendi, eski çökmeler de silinir
    const LONG kalan = InterlockedDecrement(&g_riskli);
    if (saglam) InterlockedExchange(&g_durum->deneme, kalan ? 1 : 0);
    else if (!kalan && g_durum->deneme > 0) InterlockedDecrement(&g_durum->deneme);
}

// Windows nesneyi başka bir nesnenin parçası olarak kurabilir (COM birleştirme): bütün arayüzler dıştakine sorar,
// yalnızca Ic kendi sayacını tutar. İkisi karışırsa audiodg sonsuz döngüye girip çöker.
class Eklenti final : public IAudioProcessingObject, public IAudioProcessingObjectRT,
                      public IAudioProcessingObjectConfiguration, public IAudioSystemEffects {
    struct Ic final : IUnknown {
        Eklenti* sahip = nullptr;
        volatile LONG sayac = 1;
        STDMETHODIMP QueryInterface(REFIID iid, void** pp) override { return sahip->bul(iid, pp); }
        STDMETHODIMP_(ULONG) AddRef() override { return InterlockedIncrement(&sayac); }
        STDMETHODIMP_(ULONG) Release() override {
            LONG n = InterlockedDecrement(&sayac);
            if (!n) delete sahip;
            return n;
        }
    } ic;
    IUnknown* dis;                      // başvurusu tutulmaz (COM kuralı): dıştaki nesne bizi içeriyor
    bool hazir = false, kilitli = false;
    UINT32 kanal = 0, en_cok = 0;       // en_cok: tampona sığan kare
    GUID cikis{};
    Suzgec suzgec;
    bool isler = false;                 // false: ses olduğu gibi geçer
    LONG sira = -1;                     // uygulanan ayarın sırası
    UINT64 sayilan = 0;                 // çökme sayacı silinene kadar işlenecek kare (0: silindi)

    void kimlik_oku(IPropertyStore* oz) {
        PROPVARIANT v;
        PropVariantInit(&v);
        if (!oz || FAILED(oz->GetValue(CIKIS_KIMLIGI, &v)) || v.vt != VT_LPWSTR || !v.pwszVal || FAILED(CLSIDFromString(v.pwszVal, &cikis))) {
            cikis = GUID{};
            say(&Durum::kimliksiz);
        }
        PropVariantClear(&v);
    }

    // Yeni ayar varsa süzgece verir. Yarıda yazılmış ayar atlanır, bir sonraki blokta yeniden bakılır.
    void ayar_bak() {
        const LONG s = ReadAcquire(&g_ayar->sira);
        if (s == sira || (s & 1)) return;
        AyarCikis a{};                  // listede yoksa: kapalı
        float bant[Suzgec::BANT] = {}, guc = 0;
        if (g_ayar->imza == AYAR_IMZA && g_ayar->yeni == 1) {
            const LONG n = std::min<LONG>(ReadNoFence(&g_ayar->adet), ARRAYSIZE(g_ayar->cikislar));
            for (LONG i = 0; i < n; i++)
                if (!memcmp(&g_ayar->cikislar[i].cikis, &cikis, sizeof cikis)) {
                    a = g_ayar->cikislar[i];
                    guc = g_ayar->guc[i];
                    memcpy(bant, g_ayar->suzgec[i], sizeof bant);
                    break;
                }
        }
        MemoryBarrier();
        if (ReadAcquire(&g_ayar->sira) != s) return;
        if (!a.acik) { ZeroMemory(bant, sizeof bant); guc = 0; }
        suzgec.hedefle(bant, guc);
        sira = s;
    }

    bool ayar_oku() {                   // dosya okunamazsa false (disk hatası audiodg'yi çökertmesin)
        __try {
            ayar_bak();
            return true;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            say(&Durum::hata);
            return false;
        }
    }

    // Dönüş: çıkan tamponun türü
    APO_BUFFER_FLAGS isle(const APO_CONNECTION_PROPERTY& gir, float* cik, UINT32 kare) {
        ayar_bak();
        const float* g = gir.u32BufferFlags == BUFFER_VALID ? reinterpret_cast<const float*>(gir.pBuffer) : nullptr;
        if (suzgec.etkisiz()) return gecir(gir, cik, kare);
        const float tepe = suzgec.isle(g, cik, kare);
        if (g || tepe > 1e-6f) return BUFFER_VALID;
        suzgec.atla();                  // sessizlikte kuyruk da bitti: aygıt uyuyabilsin
        ZeroMemory(cik, size_t(kare) * kanal * sizeof(float));
        return BUFFER_SILENT;
    }
    APO_BUFFER_FLAGS gecir(const APO_CONNECTION_PROPERTY& gir, float* cik, UINT32 kare) {
        const size_t bayt = size_t(kare) * kanal * sizeof(float);
        if (gir.u32BufferFlags == BUFFER_SILENT) ZeroMemory(cik, bayt);
        else if (reinterpret_cast<const float*>(gir.pBuffer) != cik) memcpy(cik, reinterpret_cast<const void*>(gir.pBuffer), bayt);
        return gir.u32BufferFlags;
    }
    // Bellek hatasında (ör. ayar dosyası okunamadı) ses kesilmesin: bundan sonra olduğu gibi geçer
    APO_BUFFER_FLAGS guvenli(const APO_CONNECTION_PROPERTY& gir, float* cik, UINT32 kare) {
        const unsigned kip = _mm_getcsr();
        __try {
            return isle(gir, cik, kare);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            _mm_setcsr(kip);
            isler = false;
            say(&Durum::hata);
            return gecir(gir, cik, kare);
        }
    }

    HRESULT bul(REFIID iid, void** pp) {
        if (!pp) return E_POINTER;
        *pp = nullptr;
        if (iid == __uuidof(IUnknown)) *pp = static_cast<IUnknown*>(&ic);
        else if (iid == __uuidof(IAudioProcessingObject)) *pp = static_cast<IAudioProcessingObject*>(this);
        else if (iid == __uuidof(IAudioProcessingObjectRT)) *pp = static_cast<IAudioProcessingObjectRT*>(this);
        else if (iid == __uuidof(IAudioProcessingObjectConfiguration)) *pp = static_cast<IAudioProcessingObjectConfiguration*>(this);
        else if (iid == __uuidof(IAudioSystemEffects)) *pp = static_cast<IAudioSystemEffects*>(this);
        else return E_NOINTERFACE;
        static_cast<IUnknown*>(*pp)->AddRef();
        return S_OK;
    }

    static bool bicim(IAudioMediaType* t, UNCOMPRESSEDAUDIOFORMAT& f) {
        return t && SUCCEEDED(t->GetUncompressedAudioFormat(&f)) && f.guidFormatType == FLOAT_TUR &&
               f.dwBytesPerSampleContainer == 4 && f.dwValidBitsPerSample == 32 && f.dwSamplesPerFrame >= 1 && f.fFramesPerSecond > 0;
    }

    // Yalnızca 32 bit kayan nokta; giriş ile çıkış aynı biçimde olmalı (hız ve kanal sayısı çevrilmez)
    static HRESULT uyar_mi(IAudioMediaType* karsi, IAudioMediaType* istenen, IAudioMediaType** olur) {
        if (!istenen || !olur) return E_POINTER;
        *olur = nullptr;
        UNCOMPRESSEDAUDIOFORMAT i{}, k{};
        const bool karsi_var = karsi && bicim(karsi, k);
        if (karsi && !karsi_var) return APOERR_FORMAT_NOT_SUPPORTED;
        if (bicim(istenen, i) && (!karsi_var || (i.dwSamplesPerFrame == k.dwSamplesPerFrame && i.fFramesPerSecond == k.fFramesPerSecond))) {
            *olur = istenen;
            istenen->AddRef();
            return S_OK;
        }
        if (!karsi_var) return APOERR_FORMAT_NOT_SUPPORTED;
        *olur = karsi;                  // önerilen: öteki uçla aynı
        karsi->AddRef();
        return S_FALSE;
    }

public:
    explicit Eklenti(IUnknown* dista) : dis(dista) {
        ic.sahip = this;
        if (!dis) dis = &ic;
        InterlockedIncrement(&g_nesne);
        say(&Durum::kurulan);
    }
    ~Eklenti() {
        if (sayilan) denendi();         // kilit açılmadan bırakıldı
        InterlockedDecrement(&g_nesne);
    }
    IUnknown* icteki() { return &ic; }

    STDMETHODIMP QueryInterface(REFIID iid, void** pp) override { return dis->QueryInterface(iid, pp); }
    STDMETHODIMP_(ULONG) AddRef() override { return dis->AddRef(); }
    STDMETHODIMP_(ULONG) Release() override { return dis->Release(); }

    STDMETHODIMP Reset() override { return S_OK; }
    STDMETHODIMP GetLatency(HNSTIME* t) override {
        if (!t) return E_POINTER;
        *t = HNSTIME(Suzgec::ILERI * 1e7);      // ekolayzır düzken 0, ama Windows bunu bir kez sorar
        return S_OK;
    }
    STDMETHODIMP GetRegistrationProperties(APO_REG_PROPERTIES** pp) override {
        if (!pp) return E_POINTER;
        auto* p = static_cast<APO_REG_PROPERTIES*>(CoTaskMemAlloc(sizeof(APO_REG_PROPERTIES)));
        *pp = p;
        if (!p) return E_OUTOFMEMORY;
        ZeroMemory(p, sizeof *p);
        p->clsid = EKLENTI_CLSID;
        p->Flags = APO_FLAG_DEFAULT;    // ses_eklentisi.ps1 kayda aynı değerleri yazar
        lstrcpynW(p->szFriendlyName, EKLENTI_ADI, ARRAYSIZE(p->szFriendlyName));
        lstrcpynW(p->szCopyrightInfo, EKLENTI_ADI, ARRAYSIZE(p->szCopyrightInfo));
        p->u32MajorVersion = 1;
        p->u32MinInputConnections = p->u32MaxInputConnections = p->u32MinOutputConnections = p->u32MaxOutputConnections = 1;
        p->u32MaxInstances = 0xffffffff;
        p->u32NumAPOInterfaces = 1;
        p->iidAPOInterfaceList[0] = __uuidof(IAudioProcessingObject);
        return S_OK;
    }
    STDMETHODIMP Initialize(UINT32 boy, BYTE* veri) override {
        if (!veri != !boy) return E_INVALIDARG;
        if (hazir) return APOERR_ALREADY_INITIALIZED;
        const auto* b = reinterpret_cast<const APOInitSystemEffects*>(veri);
        if (veri && boy >= FIELD_OFFSET(APOInitSystemEffects, pAPOSystemEffectsProperties) && b->APOInit.cbSize >= FIELD_OFFSET(APOInitSystemEffects, pAPOSystemEffectsProperties) && dene()) {
            kimlik_oku(b->pAPOEndpointProperties);
            denendi();
        }
        hazir = true;
        say(&Durum::hazirlanan);
        return S_OK;
    }
    STDMETHODIMP IsInputFormatSupported(IAudioMediaType* karsi, IAudioMediaType* istenen, IAudioMediaType** olur) override { return uyar_mi(karsi, istenen, olur); }
    STDMETHODIMP IsOutputFormatSupported(IAudioMediaType* giris, IAudioMediaType* istenen, IAudioMediaType** olur) override { return uyar_mi(giris, istenen, olur); }
    STDMETHODIMP GetInputChannelCount(UINT32* n) override {
        if (!n) return E_POINTER;
        *n = kanal;
        return S_OK;
    }

    STDMETHODIMP LockForProcess(UINT32 ng, APO_CONNECTION_DESCRIPTOR** g, UINT32 nc, APO_CONNECTION_DESCRIPTOR** c) override {
        if (!hazir) return APOERR_NOT_INITIALIZED;
        if (kilitli) return APOERR_APO_LOCKED;
        if (ng != 1 || nc != 1 || !g || !c || !g[0] || !c[0]) return APOERR_NUM_CONNECTIONS_INVALID;
        UNCOMPRESSEDAUDIOFORMAT fg{}, fc{};
        if (!bicim(g[0]->pFormat, fg) || !bicim(c[0]->pFormat, fc) || fg.dwSamplesPerFrame != fc.dwSamplesPerFrame ||
            fg.fFramesPerSecond != fc.fFramesPerSecond) return APOERR_FORMAT_NOT_SUPPORTED;
        kanal = fg.dwSamplesPerFrame;
        en_cok = std::min(g[0]->u32MaxFrameCount, c[0]->u32MaxFrameCount);
        isler = g_ayar && cikis != GUID{} && suzgec.kur(fg.fFramesPerSecond, kanal) && dene();
        if (isler) {
            sayilan = UINT64(fg.fFramesPerSecond) * 10;
            sira = -1;
            isler = ayar_oku();
            suzgec.atla();
        }
        kilitli = true;
        if (g_durum) {
            g_durum->kanal = (LONG)kanal;
            g_durum->hiz = (LONG)fg.fFramesPerSecond;
        }
        say(&Durum::kilitlenen);
        return S_OK;
    }
    STDMETHODIMP UnlockForProcess() override {
        if (!kilitli) return APOERR_ALREADY_UNLOCKED;
        kilitli = false;
        if (sayilan) denendi();
        sayilan = 0;
        return S_OK;
    }

    STDMETHODIMP_(UINT32) CalcInputFrames(UINT32 n) override { return n; }
    STDMETHODIMP_(UINT32) CalcOutputFrames(UINT32 n) override { return n; }
    STDMETHODIMP_(void) APOProcess(UINT32 ng, APO_CONNECTION_PROPERTY** g, UINT32 nc, APO_CONNECTION_PROPERTY** c) override {
        if (!kilitli || ng != 1 || nc != 1) return;
        const APO_CONNECTION_PROPERTY& gir = *g[0];
        APO_CONNECTION_PROPERTY& cik = *c[0];
        const UINT32 kare = std::min(gir.u32ValidFrameCount, en_cok);
        const UINT32 tur = gir.u32BufferFlags;      // girişle çıkış aynı yapı olabilir
        float* ses = reinterpret_cast<float*>(cik.pBuffer);
        if (tur == BUFFER_INVALID) cik.u32BufferFlags = BUFFER_INVALID;
        else cik.u32BufferFlags = isler ? guvenli(gir, ses, kare) : gecir(gir, ses, kare);
        cik.u32ValidFrameCount = kare;
        if (sayilan && !(sayilan -= std::min(sayilan, (UINT64)kare))) denendi(true);      // 10 sn sorunsuz
        if (g_durum) {
            InterlockedIncrement(&g_durum->blok);
            if (tur == BUFFER_VALID) InterlockedIncrement(&g_durum->sesli);
            g_durum->son = GetTickCount();
        }
    }
};

struct Fabrika final : IClassFactory {      // tek ve durağan: başvurusu varken DLL boşaltılmaz
    STDMETHODIMP QueryInterface(REFIID iid, void** pp) override {
        if (!pp) return E_POINTER;
        *pp = iid == __uuidof(IUnknown) || iid == __uuidof(IClassFactory) ? this : nullptr;
        if (!*pp) return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    STDMETHODIMP_(ULONG) AddRef() override { return InterlockedIncrement(&g_nesne); }
    STDMETHODIMP_(ULONG) Release() override { return InterlockedDecrement(&g_nesne); }
    STDMETHODIMP CreateInstance(IUnknown* dista, REFIID iid, void** pp) override {
        if (!pp) return E_POINTER;
        *pp = nullptr;
        if (dista && iid != __uuidof(IUnknown)) return CLASS_E_NOAGGREGATION;
        auto* e = new (std::nothrow) Eklenti(dista);
        if (!e) return E_OUTOFMEMORY;
        HRESULT h = e->icteki()->QueryInterface(iid, pp);
        e->icteki()->Release();
        return h;
    }
    STDMETHODIMP LockServer(BOOL b) override {
        b ? InterlockedIncrement(&g_nesne) : InterlockedDecrement(&g_nesne);
        return S_OK;
    }
} g_fabrika;

STDAPI DllGetClassObject(REFCLSID clsid, REFIID iid, void** pp) {
    if (!pp) return E_POINTER;
    *pp = nullptr;
    return clsid == EKLENTI_CLSID ? g_fabrika.QueryInterface(iid, pp) : CLASS_E_CLASSNOTAVAILABLE;
}

STDAPI DllCanUnloadNow() { return g_nesne ? S_FALSE : S_OK; }

BOOL APIENTRY DllMain(HMODULE m, DWORD neden, void* kapanis) {
    if (neden == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(m);
        g_durum = esle<Durum>(DURUM_YOLU, true);
        g_ayar = esle<const Ayar>(AYAR_YOLU, false);
        if (g_durum) g_durum->surec = (LONG)GetCurrentProcessId();
        say(&Durum::yuklenen);
    } else if (neden == DLL_PROCESS_DETACH && !kapanis) {
        if (g_durum) UnmapViewOfFile(g_durum);
        if (g_ayar) UnmapViewOfFile(g_ayar);
    }
    return TRUE;
}
